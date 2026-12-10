from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.symbol_benchmarking import (
    ROBOFLOW_SYMBOL_CATEGORIES,
    evaluate_symbol_dataset,
    load_symbol_ground_truth,
    load_symbol_predictions,
    render_symbol_markdown_report,
)
from app.gdt_symbols import find_gdt_symbol
from app.models import OcrOptions, ProcessingOptions
from app.pipeline import process_drawing


DEFAULT_DATASET_DIR = REPOSITORY_ROOT / "benchmarks" / "data" / "roboflow-gdt-symbols"
DEFAULT_PREDICTIONS_DIR = REPOSITORY_ROOT / "benchmarks" / "predictions" / "roboflow-gdt-symbols"
DEFAULT_REPORTS_ROOT = REPOSITORY_ROOT / "benchmarks" / "reports"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate GD&T feature-control-frame detection and classification.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--predictions-dir", type=Path, default=DEFAULT_PREDICTIONS_DIR)
    parser.add_argument("--reports-root", type=Path, default=DEFAULT_REPORTS_ROOT)
    parser.add_argument("--split", choices=("train", "valid", "test", "all"), default="test")
    parser.add_argument("--iou-threshold", type=float, default=0.5)
    parser.add_argument("--provider", choices=("local_paddle", "cloud_baidu", "cloud_aliyun", "mock"))
    parser.add_argument("--evaluate-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    report = run_symbol_benchmark(
        dataset_dir=args.dataset_dir,
        predictions_dir=args.predictions_dir,
        reports_root=args.reports_root,
        split=args.split,
        iou_threshold=args.iou_threshold,
        provider=args.provider,
        evaluate_only=args.evaluate_only,
        force=args.force,
    )
    overall = report["overall"]
    print(
        f"Evaluated {report['sample_count']} samples: precision={overall['precision']:.3f}, "
        f"recall={overall['recall']:.3f}, F1={overall['f1']:.3f}, mAP@50={overall['map_50']:.3f}"
    )


def run_symbol_benchmark(
    *,
    dataset_dir: Path,
    predictions_dir: Path,
    reports_root: Path,
    split: str,
    iou_threshold: float,
    provider: str | None,
    evaluate_only: bool,
    force: bool,
) -> dict[str, object]:
    truth_dir = dataset_dir / "ground_truth"
    if not truth_dir.exists():
        raise SystemExit(
            "Symbol benchmark data is missing. Run scripts/prepare_benchmark.py "
            "--dataset roboflow-gdt-symbols first."
        )
    prediction_source_dir = predictions_dir / provider if provider else predictions_dir
    prediction_source_dir.mkdir(parents=True, exist_ok=True)
    reports_root.mkdir(parents=True, exist_ok=True)

    truth_items = []
    prediction_items = []
    sample_count = 0
    missing_predictions = 0
    for truth_path in sorted(truth_dir.glob("*.json")):
        payload, sample_truth = load_symbol_ground_truth(truth_path)
        if split != "all" and payload.get("split") != split:
            continue
        sample_count += 1
        truth_items.extend(sample_truth)
        sample_id = str(payload["sample_id"])
        prediction_path = prediction_source_dir / f"{sample_id}.json"
        if provider and not evaluate_only and (force or not prediction_path.exists()):
            image_path = dataset_dir / str(payload["image"])
            print(f"Running {provider} on {sample_id}...", flush=True)
            result = process_drawing(
                image_path,
                image_path.name,
                options=ProcessingOptions(ocr=OcrOptions(provider=provider)),
                job_id=f"benchmark-roboflow-gdt-symbols-{provider}-{sample_id}",
            )
            predictions = []
            for hit in result.gdt_dimensions:
                category = _roboflow_category(hit.category, hit.gdt_symbol)
                if category is None:
                    continue
                predictions.append(
                    {
                        "id": f"bubble-{hit.bubble_number}",
                        "category": category,
                        "score": 1.0,
                        "bbox": hit.bbox,
                        "source_text": hit.source_text,
                    }
                )
            prediction_path.write_text(
                json.dumps({"predictions": predictions}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        if prediction_path.exists():
            prediction_items.extend(load_symbol_predictions(prediction_path, sample_id))
        else:
            missing_predictions += 1
    if sample_count == 0:
        raise SystemExit(f"No ground-truth samples found for split {split!r}.")

    report = {
        "schema_version": "1.0",
        "dataset": dataset_dir.name,
        "split": split,
        "provider": provider,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "iou_threshold": iou_threshold,
        "sample_count": sample_count,
        "missing_prediction_samples": missing_predictions,
        "overall": evaluate_symbol_dataset(
            truth_items,
            prediction_items,
            iou_threshold=iou_threshold,
        ),
    }
    report_suffix = f"-{provider}" if provider else ""
    report_base = reports_root / f"{dataset_dir.name}-{split}{report_suffix}"
    report_base.with_suffix(".json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    report_base.with_suffix(".md").write_text(render_symbol_markdown_report(report), encoding="utf-8")
    return report


def _roboflow_category(category: str, gdt_symbol: str | None) -> str | None:
    source = str(category or "").strip()
    definition = find_gdt_symbol(gdt_symbol)
    key = definition.key if definition is not None else source
    mapped = {
        "inclination": "angularity",
        "profile_line": "profile_of_line",
        "profile_surface": "profile_of_surface",
    }.get(key, key)
    return mapped if mapped in ROBOFLOW_SYMBOL_CATEGORIES else None


if __name__ == "__main__":
    main()
