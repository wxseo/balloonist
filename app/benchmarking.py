from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import unicodedata
from typing import Any, Iterable

from app.config import BASE_DIR


SCHEMA_VERSION = "1.0"
IGNORED_CATEGORIES = {"other_info"}


@dataclass(frozen=True)
class EvaluationItem:
    item_id: str
    page: int
    text: str
    bbox: tuple[float, float, float, float]
    category: str = "dimension"


def normalize_benchmark_text(text: str) -> str:
    value = unicodedata.normalize("NFKC", str(text or "")).strip()
    value = value.replace("Ø", "⌀").replace("∅", "⌀").replace("φ", "⌀").replace("Φ", "⌀")
    value = value.replace("×", "x").replace("X", "x").replace("*", "x")
    value = value.replace("−", "-").replace("–", "-").replace("—", "-")
    value = re.sub(r"(?<=\d),(?=\d)", ".", value)
    value = _replace_gdt_control_symbols(value)
    value = value.replace("|", "")
    return re.sub(r"\s+", "", value)


@lru_cache(maxsize=1)
def _gdt_control_symbol_names() -> dict[str, str]:
    """GD&T control symbol -> English key ('cylindricity', 'parallelism', ...).

    Ground truth in the public CAD datasets writes feature control frames as
    ``cylindricity|0.2`` while the pipeline emits the geometric symbol (``⌭``);
    mapping both onto the same name makes the two comparable.
    """
    path = Path(BASE_DIR) / "config" / "gdt_symbols.json"
    names: dict[str, str] = {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return names
    definitions = payload.get("symbols", payload) if isinstance(payload, dict) else payload
    for definition in definitions:
        if not isinstance(definition, dict) or definition.get("kind") != "control":
            continue
        key = str(definition.get("key") or "").strip().lower()
        if not key:
            continue
        for symbol in definition.get("symbols") or []:
            names.setdefault(str(symbol), key)
    return names


def _replace_gdt_control_symbols(text: str) -> str:
    for symbol, name in _gdt_control_symbol_names().items():
        if symbol in text:
            text = text.replace(symbol, name)
    return text


def polygon_to_bbox(points: Iterable[Iterable[float]]) -> tuple[float, float, float, float]:
    coordinates = [(float(point[0]), float(point[1])) for point in points]
    if not coordinates:
        raise ValueError("polygon must contain at least one point")
    xs = [point[0] for point in coordinates]
    ys = [point[1] for point in coordinates]
    return min(xs), min(ys), max(xs), max(ys)


def bbox_iou(
    first: tuple[float, float, float, float],
    second: tuple[float, float, float, float],
) -> float:
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[2], second[2])
    bottom = min(first[3], second[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    first_area = max(0.0, first[2] - first[0]) * max(0.0, first[3] - first[1])
    second_area = max(0.0, second[2] - second[0]) * max(0.0, second[3] - second[1])
    union = first_area + second_area - intersection
    return intersection / union if union > 0 else 0.0


def load_ground_truth(path: Path) -> tuple[dict[str, Any], list[EvaluationItem]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unsupported benchmark schema: {payload.get('schema_version')!r}")
    review_status = payload.get("review_status")
    if review_status is not None and review_status != "reviewed":
        raise ValueError(f"ground truth is not reviewed: {review_status!r}")
    items = []
    for index, annotation in enumerate(payload.get("annotations", []), start=1):
        category = str(annotation.get("category") or "dimension")
        if category in IGNORED_CATEGORIES:
            continue
        points = annotation.get("polygon") or []
        bbox = polygon_to_bbox(points)
        items.append(
            EvaluationItem(
                item_id=str(annotation.get("id") or f"truth-{index}"),
                page=int(annotation.get("page") or 1),
                text=str(annotation.get("text") or ""),
                bbox=bbox,
                category=category,
            )
        )
    return payload, items


def load_predictions(path: Path) -> list[EvaluationItem]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    raw_items = payload.get("gdt_dimensions") or payload.get("predictions") or []
    items = []
    for index, prediction in enumerate(raw_items, start=1):
        raw_bbox = prediction.get("bbox") or []
        if len(raw_bbox) == 4:
            bbox = (
                min(float(raw_bbox[0]), float(raw_bbox[2])),
                min(float(raw_bbox[1]), float(raw_bbox[3])),
                max(float(raw_bbox[0]), float(raw_bbox[2])),
                max(float(raw_bbox[1]), float(raw_bbox[3])),
            )
        elif len(raw_bbox) >= 8 and len(raw_bbox) % 2 == 0:
            bbox = polygon_to_bbox(zip(raw_bbox[0::2], raw_bbox[1::2]))
        else:
            continue
        bbox = rotated_bbox_envelope(bbox, prediction.get("angle"))
        items.append(
            EvaluationItem(
                item_id=str(prediction.get("id") or prediction.get("bubble_number") or f"prediction-{index}"),
                page=int(prediction.get("page") or 1),
                text=str(prediction.get("text") or prediction.get("value") or ""),
                bbox=bbox,
                category=str(prediction.get("category") or "dimension"),
            )
        )
    return items


def rotated_bbox_envelope(
    bbox: tuple[float, float, float, float],
    angle: float | None,
) -> tuple[float, float, float, float]:
    """Axis-aligned envelope of a box stored as unrotated text rect + rotation angle (see app.ocr)."""
    if not angle:
        return bbox
    radians = math.radians(float(angle))
    width, height = bbox[2] - bbox[0], bbox[3] - bbox[1]
    envelope_w = abs(width * math.cos(radians)) + abs(height * math.sin(radians))
    envelope_h = abs(width * math.sin(radians)) + abs(height * math.cos(radians))
    center_x, center_y = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
    return (
        center_x - envelope_w / 2,
        center_y - envelope_h / 2,
        center_x + envelope_w / 2,
        center_y + envelope_h / 2,
    )


def evaluate_items(
    truth: list[EvaluationItem],
    predictions: list[EvaluationItem],
    iou_threshold: float = 0.3,
) -> dict[str, Any]:
    if not 0 < iou_threshold <= 1:
        raise ValueError("iou_threshold must be within (0, 1]")

    candidates = []
    for truth_index, expected in enumerate(truth):
        for prediction_index, actual in enumerate(predictions):
            if expected.page != actual.page:
                continue
            overlap = bbox_iou(expected.bbox, actual.bbox)
            if overlap >= iou_threshold:
                candidates.append((overlap, truth_index, prediction_index))

    matched_truth: set[int] = set()
    matched_predictions: set[int] = set()
    matches = []
    for overlap, truth_index, prediction_index in sorted(candidates, reverse=True):
        if truth_index in matched_truth or prediction_index in matched_predictions:
            continue
        matched_truth.add(truth_index)
        matched_predictions.add(prediction_index)
        expected = truth[truth_index]
        actual = predictions[prediction_index]
        strict_match = expected.text.strip() == actual.text.strip()
        normalized_match = normalize_benchmark_text(expected.text) == normalize_benchmark_text(actual.text)
        matches.append(
            {
                "truth_id": expected.item_id,
                "prediction_id": actual.item_id,
                "page": expected.page,
                "truth_text": expected.text,
                "prediction_text": actual.text,
                "truth_category": expected.category,
                "iou": round(overlap, 6),
                "strict_text_match": strict_match,
                "normalized_text_match": normalized_match,
            }
        )

    true_positives = len(matches)
    false_positives = len(predictions) - true_positives
    false_negatives = len(truth) - true_positives
    strict_matches = sum(1 for match in matches if match["strict_text_match"])
    normalized_matches = sum(1 for match in matches if match["normalized_text_match"])
    mean_iou = sum(match["iou"] for match in matches) / true_positives if true_positives else 0.0

    report = {
        "truth_count": len(truth),
        "prediction_count": len(predictions),
        "detection_true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "detection_precision": _ratio(true_positives, true_positives + false_positives),
        "detection_recall": _ratio(true_positives, true_positives + false_negatives),
        "detection_f1": _f1(true_positives, false_positives, false_negatives),
        "mean_matched_iou": round(mean_iou, 6),
        "strict_text_matches": strict_matches,
        "strict_text_accuracy": _ratio(strict_matches, true_positives),
        "normalized_text_matches": normalized_matches,
        "normalized_text_accuracy": _ratio(normalized_matches, true_positives),
        "end_to_end_precision": _ratio(normalized_matches, len(predictions)),
        "end_to_end_recall": _ratio(normalized_matches, len(truth)),
        "end_to_end_f1": _f1(normalized_matches, len(predictions) - normalized_matches, len(truth) - normalized_matches),
        "matches": sorted(matches, key=lambda match: (match["page"], match["truth_id"])),
        "unmatched_truth": [truth[index].item_id for index in range(len(truth)) if index not in matched_truth],
        "unmatched_predictions": [
            predictions[index].item_id for index in range(len(predictions)) if index not in matched_predictions
        ],
    }
    report["truth_categories"] = _truth_category_metrics(truth, matches)
    return report


def aggregate_reports(sample_reports: list[dict[str, Any]]) -> dict[str, Any]:
    totals = {
        "sample_count": len(sample_reports),
        "truth_count": sum(report["truth_count"] for report in sample_reports),
        "prediction_count": sum(report["prediction_count"] for report in sample_reports),
        "detection_true_positives": sum(report["detection_true_positives"] for report in sample_reports),
        "false_positives": sum(report["false_positives"] for report in sample_reports),
        "false_negatives": sum(report["false_negatives"] for report in sample_reports),
        "strict_text_matches": sum(report["strict_text_matches"] for report in sample_reports),
        "normalized_text_matches": sum(report["normalized_text_matches"] for report in sample_reports),
    }
    matched = totals["detection_true_positives"]
    weighted_iou = sum(report["mean_matched_iou"] * report["detection_true_positives"] for report in sample_reports)
    totals.update(
        {
            "detection_precision": _ratio(matched, totals["prediction_count"]),
            "detection_recall": _ratio(matched, totals["truth_count"]),
            "detection_f1": _f1(matched, totals["false_positives"], totals["false_negatives"]),
            "mean_matched_iou": round(weighted_iou / matched, 6) if matched else 0.0,
            "strict_text_accuracy": _ratio(totals["strict_text_matches"], matched),
            "normalized_text_accuracy": _ratio(totals["normalized_text_matches"], matched),
            "end_to_end_precision": _ratio(totals["normalized_text_matches"], totals["prediction_count"]),
            "end_to_end_recall": _ratio(totals["normalized_text_matches"], totals["truth_count"]),
            "end_to_end_f1": _f1(
                totals["normalized_text_matches"],
                totals["prediction_count"] - totals["normalized_text_matches"],
                totals["truth_count"] - totals["normalized_text_matches"],
            ),
        }
    )
    categories: dict[str, dict[str, int]] = {}
    for report in sample_reports:
        for category, metrics in report.get("truth_categories", {}).items():
            target = categories.setdefault(
                category,
                {"truth_count": 0, "matched_count": 0, "normalized_text_matches": 0},
            )
            for key in target:
                target[key] += int(metrics[key])
    totals["truth_categories"] = {
        category: {
            **metrics,
            "detection_recall": _ratio(metrics["matched_count"], metrics["truth_count"]),
            "end_to_end_recall": _ratio(metrics["normalized_text_matches"], metrics["truth_count"]),
        }
        for category, metrics in sorted(categories.items())
    }
    return totals


def convert_labelme_sample(
    source_payload: dict[str, Any],
    *,
    dataset: str,
    sample_id: str,
    image_path: str,
    image_width: int,
    image_height: int,
) -> dict[str, Any]:
    annotations = []
    for index, shape in enumerate(source_payload.get("shapes", []), start=1):
        label = str(shape.get("label") or "").strip()
        points = [[float(point[0]), float(point[1])] for point in shape.get("points", [])]
        polygon = _expand_rectangle(points, shape.get("shape_type"))
        annotations.append(
            {
                "id": f"{sample_id}:{index:03d}",
                "page": 1,
                "category": "other_info" if label == "other_info" else "dimension",
                "text": label,
                "normalized_text": normalize_benchmark_text(label),
                "polygon": polygon,
                "orientation": _polygon_orientation(polygon),
                "relations": [],
                "attributes": {
                    "source_shape_type": shape.get("shape_type"),
                    "source_label": label,
                },
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset": dataset,
        "sample_id": sample_id,
        "image": image_path,
        "pages": [{"page": 1, "width": image_width, "height": image_height}],
        "annotations": annotations,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    overall = report["overall"]
    lines = [
        f"# {report['dataset']} baseline",
        "",
        f"- OCR provider: `{report['provider']}`",
        f"- IoU threshold: `{report['iou_threshold']}`",
        f"- Samples: {overall['sample_count']}",
        f"- Ground-truth dimensions: {overall['truth_count']}",
        f"- Predictions: {overall['prediction_count']}",
        f"- Detection precision / recall / F1: {_percent(overall['detection_precision'])} / "
        f"{_percent(overall['detection_recall'])} / {_percent(overall['detection_f1'])}",
        f"- Normalized text accuracy on detected items: {_percent(overall['normalized_text_accuracy'])}",
        f"- End-to-end precision / recall / F1: {_percent(overall['end_to_end_precision'])} / "
        f"{_percent(overall['end_to_end_recall'])} / {_percent(overall['end_to_end_f1'])}",
        f"- Mean matched IoU: {overall['mean_matched_iou']:.3f}",
        "",
        "| Sample | Truth | Predicted | Detection F1 | Text accuracy | End-to-end F1 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for sample in report["samples"]:
        lines.append(
            f"| {sample['sample_id']} | {sample['truth_count']} | {sample['prediction_count']} | "
            f"{_percent(sample['detection_f1'])} | {_percent(sample['normalized_text_accuracy'])} | "
            f"{_percent(sample['end_to_end_f1'])} |"
        )
    lines.append("")
    if overall.get("truth_categories"):
        lines.extend(
            [
                "## Recall by ground-truth category",
                "",
                "False-positive precision is reported only at the overall level because an unmatched "
                "prediction has no reliable ground-truth category.",
                "",
                "| Category | Truth | Detected | Detection recall | Text-correct | End-to-end recall |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for category, metrics in overall["truth_categories"].items():
            lines.append(
                f"| {category} | {metrics['truth_count']} | {metrics['matched_count']} | "
                f"{_percent(metrics['detection_recall'])} | {metrics['normalized_text_matches']} | "
                f"{_percent(metrics['end_to_end_recall'])} |"
            )
        lines.append("")
    return "\n".join(lines)


def _truth_category_metrics(
    truth: list[EvaluationItem],
    matches: list[dict[str, Any]],
) -> dict[str, dict[str, int | float]]:
    metrics: dict[str, dict[str, int]] = {}
    for item in truth:
        category = metrics.setdefault(
            item.category,
            {"truth_count": 0, "matched_count": 0, "normalized_text_matches": 0},
        )
        category["truth_count"] += 1
    for match in matches:
        category = metrics[str(match["truth_category"])]
        category["matched_count"] += 1
        if match["normalized_text_match"]:
            category["normalized_text_matches"] += 1
    return {
        category: {
            **values,
            "detection_recall": _ratio(values["matched_count"], values["truth_count"]),
            "end_to_end_recall": _ratio(values["normalized_text_matches"], values["truth_count"]),
        }
        for category, values in sorted(metrics.items())
    }


def _expand_rectangle(points: list[list[float]], shape_type: str | None) -> list[list[float]]:
    if shape_type == "rectangle" and len(points) == 2:
        (x1, y1), (x2, y2) = points
        return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
    if len(points) < 2:
        raise ValueError("benchmark annotation requires at least two points")
    return points


def _polygon_orientation(points: list[list[float]]) -> float:
    if len(points) < 2:
        return 0.0
    angle = math.degrees(math.atan2(points[1][1] - points[0][1], points[1][0] - points[0][0]))
    while angle > 90:
        angle -= 180
    while angle <= -90:
        angle += 180
    return round(angle, 2)


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def _f1(true_positives: int, false_positives: int, false_negatives: int) -> float:
    denominator = 2 * true_positives + false_positives + false_negatives
    return round(2 * true_positives / denominator, 6) if denominator else 0.0


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"
