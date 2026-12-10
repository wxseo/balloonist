from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.benchmarking import (
    aggregate_reports,
    evaluate_items,
    load_ground_truth,
    load_predictions,
    render_markdown_report,
)
from app.models import OcrOptions, ProcessingOptions
from app.pipeline import process_drawing


DEFAULT_DATASET_DIR = REPOSITORY_ROOT / "benchmarks" / "data" / "edocr2"
DEFAULT_PREDICTIONS_ROOT = REPOSITORY_ROOT / "benchmarks" / "predictions"
DEFAULT_REPORTS_ROOT = REPOSITORY_ROOT / "benchmarks" / "reports"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the drawing OCR pipeline against a prepared benchmark.")
    parser.add_argument(
        "--provider",
        required=True,
        choices=("rapidocr", "local_paddle", "cloud_baidu", "cloud_aliyun", "mock"),
    )
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--predictions-root", type=Path, default=DEFAULT_PREDICTIONS_ROOT)
    parser.add_argument("--reports-root", type=Path, default=DEFAULT_REPORTS_ROOT)
    parser.add_argument("--iou-threshold", type=float, default=0.3)
    parser.add_argument("--evaluate-only", action="store_true")
    parser.add_argument("--force", action="store_true", help="Run OCR again when a prediction file already exists.")
    parser.add_argument("--samples", nargs="*", help="Optional sample IDs to run.")
    parser.add_argument(
        "--split",
        default="all",
        help="Ground-truth split to run: 'all', or a directory name such as 'test' / 'validation'.",
    )
    parser.add_argument("--limit", type=int, default=0, help="Only run the first N samples of the selected split.")
    parser.add_argument("--tag", default="", help="Extra suffix for the report file name.")
    args = parser.parse_args()

    report = run_benchmark(
        dataset_dir=args.dataset_dir,
        provider=args.provider,
        predictions_root=args.predictions_root,
        reports_root=args.reports_root,
        iou_threshold=args.iou_threshold,
        evaluate_only=args.evaluate_only,
        force=args.force,
        selected_samples=set(args.samples or []),
        split=args.split,
        limit=args.limit,
        tag=args.tag,
    )
    overall = report["overall"]
    print(
        f"Evaluated {overall['sample_count']} samples: detection F1={overall['detection_f1']:.3f}, "
        f"normalized text accuracy={overall['normalized_text_accuracy']:.3f}, "
        f"end-to-end F1={overall['end_to_end_f1']:.3f}"
    )


def collect_truth_files(truth_dir: Path, split: str) -> list[Path]:
    """Ground truth may sit flat or in per-split subdirectories (``ground_truth/test/*.json``)."""
    if split and split != "all":
        split_dir = truth_dir / split
        if not split_dir.is_dir():
            raise SystemExit(f"Ground-truth split not found: {split_dir}")
        return sorted(split_dir.glob("*.json"))
    nested = sorted(truth_dir.glob("*/*.json"))
    return nested or sorted(truth_dir.glob("*.json"))


def run_benchmark(
    *,
    dataset_dir: Path,
    provider: str,
    predictions_root: Path,
    reports_root: Path,
    iou_threshold: float,
    evaluate_only: bool,
    force: bool,
    selected_samples: set[str],
    split: str = "all",
    limit: int = 0,
    tag: str = "",
) -> dict[str, object]:
    truth_dir = dataset_dir / "ground_truth"
    if not truth_dir.exists():
        queue_dir = dataset_dir / "annotation_queue"
        if queue_dir.exists():
            raise SystemExit(
                "This dataset has only unreviewed annotation proposals. Review samples and place "
                "approved files in ground_truth before running a baseline."
            )
        raise SystemExit("Benchmark data is missing. Run scripts/prepare_benchmark.py first.")
    prediction_dir = predictions_root / dataset_dir.name / provider
    prediction_dir.mkdir(parents=True, exist_ok=True)
    reports_root.mkdir(parents=True, exist_ok=True)
    truth_files = collect_truth_files(truth_dir, split)
    if limit > 0:
        truth_files = truth_files[:limit]

    sample_reports = []
    for truth_path in truth_files:
        ground_truth_payload, truth_items = load_ground_truth(truth_path)
        sample_id = str(ground_truth_payload["sample_id"])
        if selected_samples and sample_id not in selected_samples:
            continue
        prediction_path = prediction_dir / f"{sample_id}.json"
        if not evaluate_only and (force or not prediction_path.exists()):
            image_path = dataset_dir / str(ground_truth_payload["image"])
            print(f"Running {provider} on {sample_id}...", flush=True)
            result = process_drawing(
                image_path,
                image_path.name,
                options=ProcessingOptions(ocr=OcrOptions(provider=provider)),
                job_id=f"benchmark-{dataset_dir.name}-{provider}-{sample_id}",
            )
            prediction_path.write_text(result.model_dump_json(indent=2) + "\n", encoding="utf-8")
        if not prediction_path.exists():
            print(f"Missing prediction for {sample_id}: {prediction_path}", file=sys.stderr)
            continue
        predictions = load_predictions(prediction_path)
        sample_report = evaluate_items(truth_items, predictions, iou_threshold=iou_threshold)
        sample_report["sample_id"] = sample_id
        sample_reports.append(sample_report)

    if not sample_reports:
        raise SystemExit("No benchmark samples were evaluated.")
    report = {
        "schema_version": "1.0",
        "dataset": dataset_dir.name,
        "provider": provider,
        "split": split,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "iou_threshold": iou_threshold,
        "overall": aggregate_reports(sample_reports),
        "samples": sample_reports,
    }
    suffix = f"-{split}" if split and split != "all" else ""
    suffix += f"-{tag}" if tag else ""
    report_base = reports_root / f"{dataset_dir.name}-{provider}{suffix}"
    report_base.with_suffix(".json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    report_base.with_suffix(".md").write_text(render_markdown_report(report), encoding="utf-8")
    return report


if __name__ == "__main__":
    main()
