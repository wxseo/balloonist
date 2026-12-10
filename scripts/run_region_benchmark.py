from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.models import GdtDimensionHit, OcrOptions, ProcessingOptions
from app.pipeline import process_drawing
from app.symbol_benchmarking import (
    ROBOFLOW_SYMBOL_CATEGORIES,
    evaluate_symbol_dataset,
    load_symbol_ground_truth,
    load_symbol_predictions,
    render_symbol_markdown_report,
)


DEFAULT_DATASET_DIR = REPOSITORY_ROOT / "benchmarks" / "data" / "roboflow-technical-drawing-regions"
DEFAULT_PREDICTIONS_DIR = (
    REPOSITORY_ROOT / "benchmarks" / "predictions" / "roboflow-technical-drawing-regions"
)
DEFAULT_REPORTS_ROOT = REPOSITORY_ROOT / "benchmarks" / "reports"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate normalized technical-drawing region detection.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--predictions-dir", type=Path, default=DEFAULT_PREDICTIONS_DIR)
    parser.add_argument("--reports-root", type=Path, default=DEFAULT_REPORTS_ROOT)
    parser.add_argument("--split", choices=("development", "test", "all"), default="test")
    parser.add_argument("--sample-id", help="Run or evaluate only one prepared sample ID.")
    parser.add_argument("--iou-threshold", type=float, default=0.5)
    parser.add_argument("--provider", choices=("local_paddle", "cloud_baidu", "cloud_aliyun", "mock"))
    parser.add_argument("--evaluate-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    report = run_region_benchmark(
        dataset_dir=args.dataset_dir,
        predictions_dir=args.predictions_dir,
        reports_root=args.reports_root,
        split=args.split,
        sample_id=args.sample_id,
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


def run_region_benchmark(
    *,
    dataset_dir: Path,
    predictions_dir: Path,
    reports_root: Path,
    split: str,
    sample_id: str | None = None,
    iou_threshold: float,
    provider: str | None,
    evaluate_only: bool,
    force: bool,
) -> dict[str, object]:
    truth_dir = dataset_dir / "ground_truth"
    if not truth_dir.exists():
        raise SystemExit(
            "Region benchmark data is missing. Run scripts/prepare_benchmark.py "
            "--dataset roboflow-technical-drawing-regions first."
        )
    prediction_source_dir = predictions_dir / provider if provider else predictions_dir
    prediction_source_dir.mkdir(parents=True, exist_ok=True)
    reports_root.mkdir(parents=True, exist_ok=True)

    truth_items = []
    prediction_items = []
    sample_count = 0
    missing_predictions = 0
    processing_errors: dict[str, str] = {}
    for truth_path in sorted(truth_dir.glob("*.json")):
        payload, sample_truth = load_symbol_ground_truth(truth_path)
        if split != "all" and payload.get("benchmark_split") != split:
            continue
        if sample_id is not None and payload.get("sample_id") != sample_id:
            continue
        sample_count += 1
        truth_items.extend(sample_truth)
        current_sample_id = str(payload["sample_id"])
        prediction_path = prediction_source_dir / f"{current_sample_id}.json"
        if provider and not evaluate_only and (force or not prediction_path.exists()):
            image_path = dataset_dir / str(payload["image"])
            print(f"Running {provider} on {current_sample_id}...", flush=True)
            try:
                result = process_drawing(
                    image_path,
                    image_path.name,
                    options=ProcessingOptions(
                        ocr=OcrOptions(
                            provider=provider,
                            ocr_version="PP-OCRv5" if provider == "local_paddle" else "PP-OCRv6",
                        )
                    ),
                    job_id=f"benchmark-technical-drawing-regions-{provider}-{current_sample_id}",
                )
                predictions = _region_predictions(result)
                error = None
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                processing_errors[current_sample_id] = error
                predictions = []
                print(f"Failed {current_sample_id}: {error}", flush=True)
            prediction_path.write_text(
                json.dumps(
                    {"predictions": predictions, "processing_error": error},
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        if prediction_path.exists():
            prediction_payload = json.loads(prediction_path.read_text(encoding="utf-8"))
            if prediction_payload.get("processing_error"):
                processing_errors[current_sample_id] = str(prediction_payload["processing_error"])
            prediction_items.extend(load_symbol_predictions(prediction_path, current_sample_id))
        else:
            missing_predictions += 1
    if sample_count == 0:
        raise SystemExit(f"No ground-truth samples found for benchmark split {split!r}.")

    report = {
        "schema_version": "1.0",
        "dataset": dataset_dir.name,
        "task_label": "drawing-region",
        "split": split,
        "sample_id": sample_id,
        "provider": provider,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "iou_threshold": iou_threshold,
        "sample_count": sample_count,
        "missing_prediction_samples": missing_predictions,
        "processing_error_count": len(processing_errors),
        "processing_errors": processing_errors,
        "scope_note": "Bounding-box region detection only; the dataset has no OCR transcription ground truth.",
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
    markdown = render_symbol_markdown_report(report)
    markdown += "\n> This auxiliary benchmark measures bounding-box localization only; it does not measure OCR text accuracy.\n"
    report_base.with_suffix(".md").write_text(markdown, encoding="utf-8")
    return report


def _region_predictions(result) -> list[dict[str, object]]:
    candidates: list[tuple[str, list[float], str]] = []
    for index, hit in enumerate(result.dimensions, start=1):
        candidates.append(("dimension_region", hit.bbox, f"dimension-{index}"))
    for index, hit in enumerate(result.tolerances, start=1):
        candidates.append(("tolerance_region", hit.bbox, f"tolerance-{index}"))
    for index, hit in enumerate(result.gdt_dimensions, start=1):
        candidates.append((_region_category_for_hit(hit), hit.bbox, f"callout-{index}"))
    for page in result.page_artifacts:
        for index, region in enumerate(page.segmentation_regions, start=1):
            category = {
                "table": "table",
                "gdt_frame": "gdt_region",
            }.get(region.kind)
            if category:
                candidates.append((category, region.bbox, f"segment-{page.page}-{index}"))

    predictions = []
    seen: set[tuple[str, tuple[float, ...]]] = set()
    for category, bbox, item_id in candidates:
        if len(bbox) != 4:
            continue
        key = (category, tuple(round(float(value), 1) for value in bbox))
        if key in seen:
            continue
        seen.add(key)
        predictions.append({"id": item_id, "category": category, "score": 1.0, "bbox": bbox})
    return predictions


def _region_category_for_hit(hit: GdtDimensionHit) -> str:
    description = " ".join(
        [
            str(hit.category or ""),
            str(hit.annotation_type or ""),
            " ".join(str(key) for key in hit.properties),
        ]
    ).lower()
    if "rough" in description:
        return "surface_roughness"
    if "thread" in description:
        return "thread_callout"
    if "note" in description:
        return "note"
    if hit.gdt_symbol or hit.category in ROBOFLOW_SYMBOL_CATEGORIES or "geometric" in description:
        return "gdt_region"
    if "tolerance" in description:
        return "tolerance_region"
    return "dimension_region"


if __name__ == "__main__":
    main()
