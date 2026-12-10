#!/usr/bin/env python3
"""Miss attribution for a benchmark report.

Reads a report produced by ``scripts/run_benchmark.py`` together with the
ground truth and the raw pipeline predictions, and buckets every miss into an
actionable category:

* ``ocr_missed``          – no OCR box overlaps the ground-truth box at all.
* ``ocr_text_only``       – an OCR box overlaps the ground truth, but its text
                            never reached the final hit list (dropped by the
                            layout filter, the scoring gate, or the dedupe).
* ``text_mismatch``       – the box was found, but the recognised text differs.
* ``frame_missing``       – the ground truth is a GD&T frame that we never
                            emitted as a frame candidate.
* ``false_positive``      – a prediction that does not match any ground truth.

Usage::

    .venv/bin/python scripts/analyze_benchmark_misses.py \
        --report benchmarks/reports/cadsy-cad-technical-drawings-rapidocr-test.json \
        --dataset-dir benchmarks/data/cadsy-cad-technical-drawings \
        --out benchmarks/reports/cadsy-cad-technical-drawings-rapidocr-test-misses.md
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.benchmarking import (  # noqa: E402
    EvaluationItem,
    bbox_iou,
    load_ground_truth,
    load_predictions,
    polygon_to_bbox,
)


def boxes_overlap(
    first: tuple[float, float, float, float],
    second: tuple[float, float, float, float],
    *,
    min_iou: float = 0.0,
) -> float:
    """Intersection over the smaller box, so a small OCR box inside a wide
    ground-truth box still counts as an overlap."""
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[2], second[2])
    bottom = min(first[3], second[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    if intersection <= 0:
        return 0.0
    if min_iou > 0:
        return bbox_iou(first, second)
    first_area = max(0.0, first[2] - first[0]) * max(0.0, first[3] - first[1])
    second_area = max(0.0, second[2] - second[0]) * max(0.0, second[3] - second[1])
    smaller = min(first_area, second_area)
    return intersection / smaller if smaller > 0 else 0.0


@dataclass
class Miss:
    sample_id: str
    kind: str
    truth_text: str
    truth_bbox: tuple[float, float, float, float]
    detail: str = ""


def ocr_box_for(truth_bbox, ocr_items, *, min_overlap: float = 0.35):
    best = None
    best_score = 0.0
    for item in ocr_items:
        bbox = item.get("bbox") or []
        if len(bbox) != 4:
            continue
        score = boxes_overlap(truth_bbox, tuple(float(v) for v in bbox))
        if score > best_score:
            best_score = score
            best = item
    if best_score < min_overlap:
        return None, best_score
    return best, best_score


def main() -> None:
    parser = argparse.ArgumentParser(description="Attribute benchmark misses to concrete causes.")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--predictions-root", type=Path, default=REPOSITORY_ROOT / "benchmarks" / "predictions")
    parser.add_argument("--provider", default="rapidocr")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--examples", type=int, default=12)
    args = parser.parse_args()

    report = json.loads(args.report.read_text(encoding="utf-8"))
    provider = report.get("provider", args.provider)
    prediction_dir = args.predictions_root / args.dataset_dir.name / provider

    misses: list[Miss] = []
    false_positives: Counter[str] = Counter()
    text_mismatch_pairs: Counter[tuple[str, str]] = Counter()
    sample_stats: list[tuple[str, int, int]] = []

    for sample in report.get("samples", []):
        sample_id = sample["sample_id"]
        truth_path = _truth_path(args.dataset_dir, sample_id)
        _, truth_items = load_ground_truth(truth_path)
        prediction_path = prediction_dir / f"{sample_id}.json"
        payload = json.loads(prediction_path.read_text(encoding="utf-8"))
        predictions = load_predictions(prediction_path)
        ocr_items = payload.get("ocr_items") or []

        matched_truth_ids = {match["truth_id"] for match in sample.get("matches", [])}
        matched_prediction_ids = {match["prediction_id"] for match in sample.get("matches", [])}

        for match in sample.get("matches", []):
            if match["normalized_text_match"]:
                continue
            text_mismatch_pairs[(match["truth_text"], match["prediction_text"])] += 1
            misses.append(
                Miss(
                    sample_id=sample_id,
                    kind="text_mismatch",
                    truth_text=match["truth_text"],
                    truth_bbox=(0, 0, 0, 0),
                    detail=f"→ {match['prediction_text']!r} (IoU {match['iou']:.2f})",
                )
            )

        for item in truth_items:
            if item.item_id in matched_truth_ids:
                continue
            ocr_box, score = ocr_box_for(item.bbox, ocr_items)
            if item.category == "gdt_frame":
                kind = "frame_missing"
                detail = "框格式未识别" if ocr_box else "整框未检出"
            elif ocr_box is None:
                kind = "ocr_missed"
                detail = f"最接近的 OCR 框重合度 {score:.2f}"
            else:
                kind = "ocr_text_only"
                detail = f"OCR 读到 {ocr_box.get('text')!r}，未进入结果"
            misses.append(
                Miss(
                    sample_id=sample_id,
                    kind=kind,
                    truth_text=item.text,
                    truth_bbox=item.bbox,
                    detail=detail,
                )
            )

        for prediction in predictions:
            if prediction.item_id in matched_prediction_ids:
                continue
            false_positives[prediction.text] += 1

        sample_stats.append(
            (sample_id, len([m for m in misses if m.sample_id == sample_id and m.kind == "ocr_missed"]), len([m for m in misses if m.sample_id == sample_id]))
        )

    counts = Counter(miss.kind for miss in misses)
    total_truth = report["overall"]["truth_count"]
    total_predictions = report["overall"]["prediction_count"]

    lines: list[str] = []
    lines.append(f"# 漏检归因：{args.dataset_dir.name} / {provider}")
    lines.append("")
    lines.append(f"- 真值 {total_truth} 项，预测 {total_predictions} 项")
    lines.append(f"- 检测召回 {report['overall']['detection_recall']:.3f}，端到端召回 {report['overall']['end_to_end_recall']:.3f}")
    lines.append("")
    lines.append("| 归因 | 数量 | 占真值 |")
    lines.append("| :--- | ---: | ---: |")
    for kind, count in counts.most_common():
        lines.append(f"| {kind} | {count} | {count / total_truth:.1%} |")
    lines.append("")

    for kind in ("ocr_missed", "ocr_text_only", "frame_missing"):
        bucket = [miss for miss in misses if miss.kind == kind]
        if not bucket:
            continue
        lines.append(f"## {kind}（{len(bucket)}）")
        lines.append("")
        lines.append("| 样本 | 真值文字 | 说明 |")
        lines.append("| :--- | :--- | :--- |")
        for miss in bucket[: args.examples]:
            lines.append(f"| {miss.sample_id} | {miss.truth_text!r} | {miss.detail} |")
        lines.append("")

    if text_mismatch_pairs:
        lines.append("## 文字不一致（检测到但读错）")
        lines.append("")
        lines.append("| 真值 | 预测 | 次数 |")
        lines.append("| :--- | :--- | ---: |")
        for (truth_text, prediction_text), count in text_mismatch_pairs.most_common(args.examples):
            lines.append(f"| {truth_text!r} | {prediction_text!r} | {count} |")
        lines.append("")

    if false_positives:
        lines.append("## 误报（未匹配任何真值）")
        lines.append("")
        lines.append("| 预测文字 | 次数 |")
        lines.append("| :--- | ---: |")
        for text, count in false_positives.most_common(args.examples):
            lines.append(f"| {text!r} | {count} |")
        lines.append("")

    output = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(output, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(output)


def _truth_path(dataset_dir: Path, sample_id: str) -> Path:
    for split_dir in sorted((dataset_dir / "ground_truth").glob("*")):
        candidate = split_dir / f"{sample_id}.json"
        if candidate.exists():
            return candidate
    candidate = dataset_dir / "ground_truth" / f"{sample_id}.json"
    if candidate.exists():
        return candidate
    raise SystemExit(f"Ground truth not found for {sample_id}")


if __name__ == "__main__":
    main()
