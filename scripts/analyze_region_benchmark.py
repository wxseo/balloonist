from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import html
import json
from pathlib import Path
import sys
from typing import Iterable

from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.benchmarking import bbox_iou, polygon_to_bbox
from app.symbol_benchmarking import SymbolDetectionItem, load_symbol_predictions


DEFAULT_DATASET_DIR = REPOSITORY_ROOT / "benchmarks" / "data" / "roboflow-technical-drawing-regions"
DEFAULT_PREDICTIONS_DIR = (
    REPOSITORY_ROOT / "benchmarks" / "predictions" / "roboflow-technical-drawing-regions"
)
DEFAULT_REPORTS_ROOT = REPOSITORY_ROOT / "benchmarks" / "reports"
TEXT_REGION_CATEGORIES = {
    "dimension_region",
    "gdt_region",
    "note",
    "part_type",
    "surface_roughness",
    "thread_callout",
    "tolerance_region",
}
REASON_LABELS = {
    "timeout": "OCR processing timeout",
    "category_mismatch": "localized but classified as another category",
    "bbox_mismatch": "same-category prediction overlaps but IoU is below threshold",
    "annotation_granularity": "prediction text lies inside a much broader ground-truth region",
    "rule_filtered": "OCR text exists but was rejected or not extracted",
    "ocr_not_detected": "no overlapping OCR text box",
    "region_not_proposed": "no matching non-text region proposal",
    "evidence_unavailable": "pipeline evidence workbook is unavailable",
}
REASON_COLORS = {
    "timeout": "#7f8c8d",
    "category_mismatch": "#8e44ad",
    "bbox_mismatch": "#2980b9",
    "annotation_granularity": "#16a085",
    "rule_filtered": "#d35400",
    "ocr_not_detected": "#c0392b",
    "region_not_proposed": "#c0392b",
    "evidence_unavailable": "#7f8c8d",
}
CATEGORY_SHORT = {
    "dimension_region": "DIM",
    "gdt_region": "GDT",
    "note": "NOTE",
    "part_type": "PART",
    "surface_roughness": "ROUGH",
    "table": "TABLE",
    "thread_callout": "THREAD",
    "tolerance_region": "TOL",
}
REASON_SHORT = {
    "timeout": "TIMEOUT",
    "category_mismatch": "CAT",
    "bbox_mismatch": "BOX",
    "annotation_granularity": "SCOPE",
    "rule_filtered": "RULE",
    "ocr_not_detected": "OCR",
    "region_not_proposed": "REGION",
    "evidence_unavailable": "NO-EVID",
}


@dataclass(frozen=True)
class EvidenceBox:
    bbox: tuple[float, float, float, float]
    text: str
    status: str | None = None
    category: str | None = None
    reason: str | None = None


def main() -> None:
    parser = argparse.ArgumentParser(description="Visualize and classify region-benchmark errors.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--predictions-dir", type=Path, default=DEFAULT_PREDICTIONS_DIR)
    parser.add_argument("--reports-root", type=Path, default=DEFAULT_REPORTS_ROOT)
    parser.add_argument("--provider", default="local_paddle")
    parser.add_argument("--split", choices=("development", "test", "all"), default="test")
    parser.add_argument("--iou-threshold", type=float, default=0.5)
    args = parser.parse_args()

    summary = analyze_region_benchmark(
        dataset_dir=args.dataset_dir,
        predictions_dir=args.predictions_dir / args.provider,
        reports_root=args.reports_root,
        provider=args.provider,
        split=args.split,
        iou_threshold=args.iou_threshold,
    )
    print(
        f"Analyzed {summary['sample_count']} samples / {summary['truth_count']} truth regions; "
        f"TP={summary['true_positive_count']}, FN={summary['false_negative_count']}, "
        f"FP={summary['false_positive_count']}. Gallery: {summary['gallery_path']}"
    )


def analyze_region_benchmark(
    *,
    dataset_dir: Path,
    predictions_dir: Path,
    reports_root: Path,
    provider: str,
    split: str,
    iou_threshold: float,
) -> dict[str, object]:
    analysis_dir = dataset_dir / "analysis" / provider / split
    overlay_dir = analysis_dir / "overlays"
    overlay_dir.mkdir(parents=True, exist_ok=True)
    reports_root.mkdir(parents=True, exist_ok=True)

    reason_counts: Counter[str] = Counter()
    reason_detail_counts: Counter[str] = Counter()
    category_reason_counts: dict[str, Counter[str]] = defaultdict(Counter)
    category_truth_counts: Counter[str] = Counter()
    sample_reports = []
    total_truth = total_predictions = total_tp = total_fp = 0

    for truth_path in sorted((dataset_dir / "ground_truth").glob("*.json")):
        truth_payload = json.loads(truth_path.read_text(encoding="utf-8"))
        if split != "all" and truth_payload.get("benchmark_split") != split:
            continue
        sample_id = str(truth_payload["sample_id"])
        truth_items = _load_truth_items(truth_payload)
        prediction_path = predictions_dir / f"{sample_id}.json"
        prediction_payload = (
            json.loads(prediction_path.read_text(encoding="utf-8"))
            if prediction_path.exists()
            else {"predictions": [], "processing_error": "prediction file missing"}
        )
        predictions = load_symbol_predictions(prediction_path, sample_id) if prediction_path.exists() else []
        processing_error = str(prediction_payload.get("processing_error") or "")

        matches, unmatched_truth, unmatched_predictions = _match_items(
            truth_items,
            predictions,
            iou_threshold=iou_threshold,
            require_category=True,
        )
        category_mismatches, remaining_truth, remaining_predictions = _match_index_sets(
            truth_items,
            predictions,
            unmatched_truth,
            unmatched_predictions,
            iou_threshold=iou_threshold,
            require_category=False,
            require_different_category=True,
        )
        workbook_path = (
            REPOSITORY_ROOT
            / "data"
            / "outputs"
            / f"benchmark-technical-drawing-regions-{provider}-{sample_id}"
            / "drawing_ocr.xlsx"
        )
        ocr_boxes, candidate_boxes = _load_pipeline_evidence(workbook_path)

        truth_status: dict[int, str] = {truth_index: "true_positive" for truth_index, _ in matches}
        truth_details: dict[int, str] = {}
        for truth_index, prediction_index in category_mismatches:
            truth_status[truth_index] = "category_mismatch"
            truth_details[truth_index] = predictions[prediction_index].category

        for truth_index in remaining_truth:
            truth = truth_items[truth_index]
            reason, detail = _classify_miss(
                truth,
                predictions,
                processing_error=processing_error,
                workbook_exists=workbook_path.exists(),
                ocr_boxes=ocr_boxes,
                candidate_boxes=candidate_boxes,
                iou_threshold=iou_threshold,
            )
            truth_status[truth_index] = reason
            truth_details[truth_index] = detail

        sample_reason_counts = Counter(
            status for status in truth_status.values() if status != "true_positive"
        )
        for truth_index, truth in enumerate(truth_items):
            category_truth_counts[truth.category] += 1
            status = truth_status[truth_index]
            if status != "true_positive":
                reason_counts[status] += 1
                category_reason_counts[truth.category][status] += 1
                reason_detail_counts[_reason_detail_group(status, truth_details.get(truth_index, ""))] += 1

        overlay_path = overlay_dir / f"{sample_id}.jpg"
        _render_overlay(
            dataset_dir / str(truth_payload["image"]),
            overlay_path,
            truth_items,
            predictions,
            matches,
            truth_status,
            truth_details,
            remaining_predictions,
            processing_error,
        )
        sample_report = {
            "sample_id": sample_id,
            "source_split": truth_payload.get("split"),
            "image": truth_payload["image"],
            "overlay": str(overlay_path.relative_to(analysis_dir)),
            "truth_count": len(truth_items),
            "prediction_count": len(predictions),
            "true_positive_count": len(matches),
            "false_negative_count": len(truth_items) - len(matches),
            "false_positive_count": len(predictions) - len(matches),
            "processing_error": processing_error or None,
            "reason_counts": dict(sorted(sample_reason_counts.items())),
            "errors": [
                {
                    "truth_id": truth_items[index].item_id,
                    "category": truth_items[index].category,
                    "bbox": list(truth_items[index].bbox),
                    "reason": truth_status[index],
                    "detail": truth_details.get(index, ""),
                }
                for index in range(len(truth_items))
                if truth_status[index] != "true_positive"
            ],
        }
        sample_reports.append(sample_report)
        total_truth += len(truth_items)
        total_predictions += len(predictions)
        total_tp += len(matches)
        total_fp += len(predictions) - len(matches)

    summary = {
        "schema_version": "1.0",
        "dataset": dataset_dir.name,
        "provider": provider,
        "split": split,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "iou_threshold": iou_threshold,
        "method_note": (
            "Failure reasons are evidence-based heuristics using predictions, OCR Raw, and GD&T Candidates. "
            "They identify the failing pipeline stage but are not additional human annotations."
        ),
        "sample_count": len(sample_reports),
        "truth_count": total_truth,
        "prediction_count": total_predictions,
        "true_positive_count": total_tp,
        "false_negative_count": total_truth - total_tp,
        "false_positive_count": total_fp,
        "reason_counts": dict(sorted(reason_counts.items())),
        "reason_detail_counts": dict(sorted(reason_detail_counts.items())),
        "category_truth_counts": dict(sorted(category_truth_counts.items())),
        "category_reason_counts": {
            category: dict(sorted(counts.items()))
            for category, counts in sorted(category_reason_counts.items())
        },
        "samples": sample_reports,
    }
    summary_path = analysis_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    gallery_path = analysis_dir / "index.html"
    gallery_path.write_text(_render_gallery(summary), encoding="utf-8")
    summary["gallery_path"] = str(gallery_path)

    report_base = reports_root / f"{dataset_dir.name}-{split}-{provider}-error-analysis"
    report_base.with_suffix(".json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    report_base.with_suffix(".md").write_text(_render_markdown(summary), encoding="utf-8")
    return summary


def _load_truth_items(payload: dict[str, object]) -> list[SymbolDetectionItem]:
    sample_id = str(payload["sample_id"])
    return [
        SymbolDetectionItem(
            item_id=str(annotation.get("id") or f"truth-{index}"),
            sample_id=sample_id,
            category=str(annotation["category"]),
            bbox=polygon_to_bbox(annotation.get("polygon") or []),
        )
        for index, annotation in enumerate(payload.get("annotations", []), start=1)
    ]


def _match_items(
    truth: list[SymbolDetectionItem],
    predictions: list[SymbolDetectionItem],
    *,
    iou_threshold: float,
    require_category: bool,
) -> tuple[list[tuple[int, int]], set[int], set[int]]:
    return _match_index_sets(
        truth,
        predictions,
        set(range(len(truth))),
        set(range(len(predictions))),
        iou_threshold=iou_threshold,
        require_category=require_category,
    )


def _match_index_sets(
    truth: list[SymbolDetectionItem],
    predictions: list[SymbolDetectionItem],
    truth_indexes: set[int],
    prediction_indexes: set[int],
    *,
    iou_threshold: float,
    require_category: bool,
    require_different_category: bool = False,
) -> tuple[list[tuple[int, int]], set[int], set[int]]:
    candidates = []
    for truth_index in truth_indexes:
        for prediction_index in prediction_indexes:
            expected = truth[truth_index]
            actual = predictions[prediction_index]
            if require_category and expected.category != actual.category:
                continue
            if require_different_category and expected.category == actual.category:
                continue
            overlap = bbox_iou(expected.bbox, actual.bbox)
            if overlap >= iou_threshold:
                candidates.append((overlap, truth_index, prediction_index))
    matches = []
    matched_truth: set[int] = set()
    matched_predictions: set[int] = set()
    for _, truth_index, prediction_index in sorted(candidates, reverse=True):
        if truth_index in matched_truth or prediction_index in matched_predictions:
            continue
        matched_truth.add(truth_index)
        matched_predictions.add(prediction_index)
        matches.append((truth_index, prediction_index))
    return matches, truth_indexes - matched_truth, prediction_indexes - matched_predictions


def _classify_miss(
    truth: SymbolDetectionItem,
    predictions: list[SymbolDetectionItem],
    *,
    processing_error: str,
    workbook_exists: bool,
    ocr_boxes: list[EvidenceBox],
    candidate_boxes: list[EvidenceBox],
    iou_threshold: float,
) -> tuple[str, str]:
    if processing_error:
        return "timeout", processing_error
    same_category = [item for item in predictions if item.category == truth.category]
    best_iou = max((bbox_iou(truth.bbox, item.bbox) for item in same_category), default=0.0)
    if best_iou >= 0.05 and best_iou < iou_threshold:
        return "bbox_mismatch", f"best same-category IoU={best_iou:.3f}"
    if any(_point_inside(_bbox_center(item.bbox), truth.bbox) for item in same_category):
        return "annotation_granularity", f"prediction center inside broader truth region; best IoU={best_iou:.3f}"
    if not workbook_exists:
        return "evidence_unavailable", "pipeline workbook missing"
    if truth.category not in TEXT_REGION_CATEGORIES:
        return "region_not_proposed", "no matching layout proposal"

    overlapping_ocr = [box for box in ocr_boxes if _evidence_overlaps_truth(box.bbox, truth.bbox)]
    if not overlapping_ocr:
        return "ocr_not_detected", "no OCR Raw box overlaps the ground-truth region"
    rejected = [
        box
        for box in candidate_boxes
        if box.status == "rejected"
        and _candidate_relevant_to_truth(box.category or "", truth.category)
        and _evidence_overlaps_truth(box.bbox, truth.bbox)
    ]
    if rejected:
        descriptions = ", ".join(
            f"{box.category}: {box.text} ({box.reason})" for box in rejected[:3]
        )
        return "rule_filtered", f"rejected relevant candidate: {descriptions}"
    texts = ", ".join(box.text for box in overlapping_ocr[:3])
    return "rule_filtered", f"OCR text not converted to a region: {texts}"


def _reason_detail_group(reason: str, detail: str) -> str:
    if reason == "rule_filtered":
        return (
            "rule_rejected_candidate"
            if detail.startswith("rejected relevant candidate:")
            else "rule_no_candidate"
        )
    return reason


def _candidate_relevant_to_truth(candidate_category: str, truth_category: str) -> bool:
    normalized = candidate_category.lower()
    if truth_category == "dimension_region":
        return any(
            token in normalized
            for token in ("dimension", "diameter", "radius", "angle", "coordinate_noise", "precision")
        )
    if truth_category == "gdt_region":
        return normalized in {"weak_geometric_frame", "weak_datum_chain", "geometric_tolerance"}
    if truth_category == "note":
        return "note" in normalized or normalized == "skipped_text"
    if truth_category == "surface_roughness":
        return "rough" in normalized
    if truth_category == "thread_callout":
        return "thread" in normalized
    if truth_category == "tolerance_region":
        return "tolerance" in normalized or "precision" in normalized
    return False


def _load_pipeline_evidence(path: Path) -> tuple[list[EvidenceBox], list[EvidenceBox]]:
    if not path.exists():
        return [], []
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        ocr_boxes = [
            EvidenceBox(bbox=_parse_bbox(row[4]), text=str(row[2] or ""))
            for row in _sheet_rows(workbook, "OCR Raw")
            if len(row) >= 5 and _parse_bbox(row[4]) is not None
        ]
        candidate_boxes = [
            EvidenceBox(
                bbox=_parse_bbox(row[15]),
                text=str(row[3] or ""),
                status=str(row[0] or ""),
                category=str(row[4] or ""),
                reason=str(row[7] or ""),
            )
            for row in _sheet_rows(workbook, "GD&T Candidates")
            if len(row) >= 16 and _parse_bbox(row[15]) is not None
        ]
        return ocr_boxes, candidate_boxes
    finally:
        workbook.close()


def _sheet_rows(workbook, name: str) -> Iterable[tuple[object, ...]]:
    if name not in workbook.sheetnames:
        return []
    return list(workbook[name].iter_rows(min_row=2, values_only=True))


def _parse_bbox(value: object) -> tuple[float, float, float, float] | None:
    try:
        coordinates = [float(item.strip()) for item in str(value or "").split(",")]
    except ValueError:
        return None
    if len(coordinates) != 4:
        return None
    left, top, right, bottom = coordinates
    return min(left, right), min(top, bottom), max(left, right), max(top, bottom)


def _evidence_overlaps_truth(
    evidence: tuple[float, float, float, float],
    truth: tuple[float, float, float, float],
) -> bool:
    intersection = _intersection_area(evidence, truth)
    truth_area = max(1.0, (truth[2] - truth[0]) * (truth[3] - truth[1]))
    evidence_center = ((evidence[0] + evidence[2]) / 2, (evidence[1] + evidence[3]) / 2)
    return intersection / truth_area >= 0.2 or _point_inside(evidence_center, truth)


def _intersection_area(
    first: tuple[float, float, float, float],
    second: tuple[float, float, float, float],
) -> float:
    return max(0.0, min(first[2], second[2]) - max(first[0], second[0])) * max(
        0.0, min(first[3], second[3]) - max(first[1], second[1])
    )


def _point_inside(point: tuple[float, float], bbox: tuple[float, float, float, float]) -> bool:
    return bbox[0] <= point[0] <= bbox[2] and bbox[1] <= point[1] <= bbox[3]


def _bbox_center(bbox: tuple[float, float, float, float]) -> tuple[float, float]:
    return (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2


def _render_overlay(
    source_path: Path,
    destination: Path,
    truth: list[SymbolDetectionItem],
    predictions: list[SymbolDetectionItem],
    matches: list[tuple[int, int]],
    truth_status: dict[int, str],
    truth_details: dict[int, str],
    unmatched_predictions: set[int],
    processing_error: str,
) -> None:
    with Image.open(source_path) as source:
        image = source.convert("RGB")
    scale = 2
    image = image.resize((image.width * scale, image.height * scale))
    draw = ImageDraw.Draw(image)
    font = _load_font(14)
    matched_prediction_indexes = {prediction_index for _, prediction_index in matches}
    for truth_index, item in enumerate(truth):
        status = truth_status[truth_index]
        color = "#16a085" if status == "true_positive" else REASON_COLORS[status]
        bbox = tuple(value * scale for value in item.bbox)
        draw.rectangle(bbox, outline=color, width=3)
        category = CATEGORY_SHORT.get(item.category, item.category)
        label = f"GT {category} | {'TP' if status == 'true_positive' else 'FN-' + REASON_SHORT[status]}"
        if status == "category_mismatch" and truth_details.get(truth_index):
            predicted = CATEGORY_SHORT.get(truth_details[truth_index], truth_details[truth_index])
            label += f"→{predicted}"
        _draw_label(draw, bbox[0], bbox[1], label, color, font)
    for prediction_index, item in enumerate(predictions):
        if prediction_index in matched_prediction_indexes:
            continue
        bbox = tuple(value * scale for value in item.bbox)
        draw.rectangle(bbox, outline="#f39c12", width=2)
        category = CATEGORY_SHORT.get(item.category, item.category)
        _draw_label(draw, bbox[0], bbox[3], f"FP {category}", "#f39c12", font)
    if processing_error:
        _draw_label(draw, 8, 8, f"PROCESSING ERROR: {processing_error}", "#7f8c8d", font)
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, quality=88)


def _load_font(size: int):
    for path in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _draw_label(draw, x: float, y: float, text: str, color: str, font) -> None:
    left, top, right, bottom = draw.textbbox((x, y), text, font=font)
    draw.rectangle((left, top, right + 4, bottom + 3), fill=color)
    draw.text((x + 2, y + 1), text, fill="white", font=font)


def _render_markdown(summary: dict[str, object]) -> str:
    lines = [
        f"# {summary['dataset']} error analysis",
        "",
        f"- Provider / split: `{summary['provider']}` / `{summary['split']}`",
        f"- Samples / truth / predictions: {summary['sample_count']} / {summary['truth_count']} / "
        f"{summary['prediction_count']}",
        f"- TP / FN / FP: {summary['true_positive_count']} / {summary['false_negative_count']} / "
        f"{summary['false_positive_count']}",
        "- Reason classification uses prediction, OCR Raw, and candidate evidence; it is diagnostic, not new human ground truth.",
        "",
        "## False-negative reasons",
        "",
        "| Reason | Count | Share of FN | Meaning |",
        "|---|---:|---:|---|",
    ]
    false_negatives = int(summary["false_negative_count"])
    for reason, count in sorted(summary["reason_counts"].items(), key=lambda item: (-item[1], item[0])):
        share = count / false_negatives if false_negatives else 0
        lines.append(f"| `{reason}` | {count} | {share:.1%} | {REASON_LABELS[reason]} |")
    lines.extend(
        [
            "",
            "Rule-filter detail: "
            f"relevant rejected candidates = {summary['reason_detail_counts'].get('rule_rejected_candidate', 0)}, "
            f"OCR boxes with no relevant candidate = {summary['reason_detail_counts'].get('rule_no_candidate', 0)}.",
        ]
    )
    categories = sorted(summary["category_truth_counts"])
    reasons = sorted(summary["reason_counts"], key=lambda item: (-summary["reason_counts"][item], item))
    lines.extend(
        [
            "",
            "## Category × reason",
            "",
            "| Category | Truth | " + " | ".join(reasons) + " |",
            "|---|---:|" + "---:|" * len(reasons),
        ]
    )
    category_reasons = summary["category_reason_counts"]
    for category in categories:
        counts = category_reasons.get(category, {})
        lines.append(
            f"| {category} | {summary['category_truth_counts'][category]} | "
            + " | ".join(str(counts.get(reason, 0)) for reason in reasons)
            + " |"
        )
    lines.extend(
        [
            "",
            "## Samples with most false negatives",
            "",
            "| Sample | Truth | TP | FN | FP | Processing error |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    worst_samples = sorted(
        summary["samples"],
        key=lambda item: (-item["false_negative_count"], item["sample_id"]),
    )[:10]
    for sample in worst_samples:
        lines.append(
            f"| `{sample['sample_id']}` | {sample['truth_count']} | {sample['true_positive_count']} | "
            f"{sample['false_negative_count']} | {sample['false_positive_count']} | "
            f"{sample.get('processing_error') or ''} |"
        )
    lines.append("")
    return "\n".join(lines)


def _render_gallery(summary: dict[str, object]) -> str:
    reason_rows = "".join(
        f"<li><code>{html.escape(reason)}</code>: {count} — {html.escape(REASON_LABELS[reason])}</li>"
        for reason, count in sorted(summary["reason_counts"].items(), key=lambda item: (-item[1], item[0]))
    )
    cards = []
    for sample in sorted(summary["samples"], key=lambda item: (-item["false_negative_count"], item["sample_id"])):
        reasons = ", ".join(f"{key}={value}" for key, value in sample["reason_counts"].items())
        cards.append(
            "<article>"
            f"<h2>{html.escape(sample['sample_id'])}</h2>"
            f"<p>TP {sample['true_positive_count']} · FN {sample['false_negative_count']} · "
            f"FP {sample['false_positive_count']} · {html.escape(reasons)}</p>"
            f"<a href=\"{html.escape(sample['overlay'])}\"><img src=\"{html.escape(sample['overlay'])}\"></a>"
            "</article>"
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Region benchmark error gallery</title>
<style>
body{{font:14px system-ui,sans-serif;margin:24px;background:#f4f6f8;color:#18212b}}
header{{max-width:1000px;margin:auto auto 24px}} main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:18px}}
article{{background:white;border-radius:12px;padding:14px;box-shadow:0 2px 10px #0001;overflow:hidden}}
h2{{font-size:14px;overflow-wrap:anywhere}} img{{width:100%;height:auto;border:1px solid #dfe4ea}}
code{{background:#edf1f5;padding:2px 5px;border-radius:4px}}
</style></head><body><header><h1>Technical drawing region error analysis</h1>
<p>{summary['sample_count']} samples · TP {summary['true_positive_count']} · FN {summary['false_negative_count']} · FP {summary['false_positive_count']}</p>
<ul>{reason_rows}</ul></header><main>{''.join(cards)}</main></body></html>"""


if __name__ == "__main__":
    main()
