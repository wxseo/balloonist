#!/usr/bin/env python3
"""Evaluate bbox-less public benchmarks:
1. ``nist-gdt-pmi-vlm``: bag-of-normalized-callouts recall against the 150-item NIST FTC validation/test sets.
2. ``ecado-rfq-engineering-drawings``: title-block metadata field accuracy (part_number, material, revision)
   using ``app.vision.vlm_assistant.extract_title_block_metadata`` against a configured local VLM.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image

from app import config
from app.benchmarking import normalize_benchmark_text
from app.models import OcrOptions, ProcessingOptions
from app.pipeline import process_drawing
from app.segmentation import segment_drawing_regions
from app.vision.vlm_assistant import extract_title_block_metadata


def _norm_token(text: str) -> str:
    s = normalize_benchmark_text(text or "")
    s = re.sub(r"\s+", "", s).lower()
    # Normalize leading-zero-omitted inch decimals: ".562" -> "0.562"
    s = re.sub(r"(^|[^\d])\.(\d)", r"\g<1>0.\2", s)
    return s


def _norm_field(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def eval_nist(split: str = "validation", limit: int | None = None) -> dict:
    base = ROOT / "benchmarks/data/nist-gdt-pmi-vlm"
    gt_files = sorted((base / "ground_truth" / split).glob("*.json"))
    if limit:
        gt_files = gt_files[:limit]

    total_gt = 0
    matched_exact = 0
    matched_nominal = 0
    samples = []

    with TemporaryDirectory(prefix="eval-nist-") as tmp:
        import app.pipeline as pm
        import app.schema.characteristic as sm
        pm.OUTPUT_DIR = Path(tmp)
        sm.OUTPUT_DIR = Path(tmp)
        config.OUTPUT_DIR = Path(tmp)

        for gt_path in gt_files:
            data = json.loads(gt_path.read_text(encoding="utf-8"))
            img_path = base / data["image"]
            res = process_drawing(
                img_path,
                img_path.name,
                options=ProcessingOptions(ocr=OcrOptions(provider="rapidocr")),
                job_id=f"nist_{data['sample_id']}",
            )
            pred_norms = [_norm_token(h.text) for h in res.gdt_dimensions]
            pred_nums = {
                m.group(0)
                for p in pred_norms
                for m in re.finditer(r"\d+(?:\.\d+)?", p)
            }
            items = data.get("items") or []
            s_exact = 0
            s_nom = 0
            for it in items:
                target = _norm_token(it.get("target_text_canonical") or it.get("target_text") or "")
                if not target:
                    continue
                total_gt += 1
                if any(target == p or target in p or p in target for p in pred_norms if len(p) >= 2):
                    s_exact += 1
                    s_nom += 1
                else:
                    nums = [m.group(0) for m in re.finditer(r"\d+(?:\.\d+)?", target)]
                    if nums and all(n in pred_nums for n in nums[:2]):
                        s_nom += 1
            matched_exact += s_exact
            matched_nominal += s_nom
            samples.append(
                {
                    "sample_id": data["sample_id"],
                    "truth": len(items),
                    "predicted": len(res.gdt_dimensions),
                    "exact_hits": s_exact,
                    "nominal_hits": s_nom,
                }
            )
            print(f"[NIST] {data['sample_id']}: truth={len(items)} pred={len(res.gdt_dimensions)} exact={s_exact} nom={s_nom}")

    report = {
        "dataset": "nist-gdt-pmi-vlm",
        "split": split,
        "samples": len(samples),
        "total_truth": total_gt,
        "exact_recall": round(matched_exact / max(1, total_gt), 4),
        "nominal_recall": round(matched_nominal / max(1, total_gt), 4),
        "per_sample": samples,
    }
    out = ROOT / f"benchmarks/reports/nist-gdt-pmi-vlm-rapidocr-{split}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"NIST ({split}): exact_recall={report['exact_recall']:.3f}, nominal_recall={report['nominal_recall']:.3f}")
    return report


def eval_ecado(split: str = "validation", limit: int = 10) -> dict:
    base = ROOT / "benchmarks/data/ecado-rfq-engineering-drawings"
    gt_files = sorted((base / "ground_truth" / split).glob("*.json"))[:limit]
    fields = ("part_number", "material", "revision")
    correct = {f: 0 for f in fields}
    totals = {f: 0 for f in fields}
    per_sample = []

    for gt_path in gt_files:
        data = json.loads(gt_path.read_text(encoding="utf-8"))
        img_path = base / data["image"]
        gt_tb = (data.get("gt_parse") or {}).get("title_block") or {}
        with Image.open(img_path) as im:
            w, h = im.size
        regions = segment_drawing_regions(img_path)
        tables = [r.bbox for r in regions if r.kind == "table"]
        # Pick bottom-right title block if segmented, else standard lower-right 45%x30% title-block crop
        if tables:
            tb_bbox = max(tables, key=lambda b: (b[2] + b[3]))
        else:
            tb_bbox = [w * 0.50, h * 0.68, float(w), float(h)]
        pred = extract_title_block_metadata(img_path, tb_bbox)
        row = {"sample_id": data["sample_id"], "gt": {f: gt_tb.get(f) for f in fields}, "pred": {f: pred.get(f) for f in fields}}
        for f in fields:
            gv = _norm_field(str(gt_tb.get(f) or ""))
            if not gv:
                continue
            totals[f] += 1
            pv = _norm_field(str(pred.get(f) or ""))
            if pv and (pv == gv or gv in pv or pv in gv):
                correct[f] += 1
        per_sample.append(row)
        print(f"[eCADO] {data['sample_id']}: gt={row['gt']} -> pred={row['pred']}")

    acc = {f: round(correct[f] / max(1, totals[f]), 4) for f in fields}
    report = {
        "dataset": "ecado-rfq-engineering-drawings",
        "split": split,
        "samples": len(per_sample),
        "field_accuracy": acc,
        "field_counts": {f: {"correct": correct[f], "total": totals[f]} for f in fields},
        "per_sample": per_sample,
    }
    out = ROOT / f"benchmarks/reports/ecado-rfq-titleblock-vlm-{split}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"eCADO title-block ({split}, n={len(per_sample)}): {acc}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=["nist", "ecado", "all"], default="all")
    parser.add_argument("--split", default="validation")
    parser.add_argument("--nist-limit", type=int, default=None)
    parser.add_argument("--ecado-limit", type=int, default=10)
    args = parser.parse_args()
    if args.dataset in {"nist", "all"}:
        eval_nist(split=args.split, limit=args.nist_limit)
    if args.dataset in {"ecado", "all"}:
        eval_ecado(split=args.split, limit=args.ecado_limit)


if __name__ == "__main__":
    main()
