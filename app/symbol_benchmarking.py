from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from app.benchmarking import bbox_iou, polygon_to_bbox


ROBOFLOW_SYMBOL_CATEGORIES = frozenset(
    {
        "angularity",
        "circularity",
        "concentricity",
        "cylindricity",
        "flatness",
        "parallelism",
        "perpendicularity",
        "position",
        "profile_of_line",
        "profile_of_surface",
        "straightness",
    }
)


@dataclass(frozen=True)
class SymbolDetectionItem:
    item_id: str
    sample_id: str
    category: str
    bbox: tuple[float, float, float, float]
    score: float = 1.0


def load_symbol_ground_truth(path: Path) -> tuple[dict[str, Any], list[SymbolDetectionItem]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    sample_id = str(payload["sample_id"])
    items = []
    for index, annotation in enumerate(payload.get("annotations", []), start=1):
        items.append(
            SymbolDetectionItem(
                item_id=str(annotation.get("id") or f"truth-{index}"),
                sample_id=sample_id,
                category=str(annotation["category"]),
                bbox=polygon_to_bbox(annotation.get("polygon") or []),
            )
        )
    return payload, items


def load_symbol_predictions(path: Path, sample_id: str) -> list[SymbolDetectionItem]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    items = []
    for index, prediction in enumerate(payload.get("predictions", []), start=1):
        raw_bbox = prediction.get("bbox") or []
        if len(raw_bbox) != 4:
            continue
        left, top, right, bottom = [float(value) for value in raw_bbox]
        items.append(
            SymbolDetectionItem(
                item_id=str(prediction.get("id") or f"prediction-{index}"),
                sample_id=sample_id,
                category=str(prediction["category"]),
                bbox=(min(left, right), min(top, bottom), max(left, right), max(top, bottom)),
                score=min(1.0, max(0.0, float(prediction.get("score", 1.0)))),
            )
        )
    return items


def evaluate_symbol_dataset(
    truth: list[SymbolDetectionItem],
    predictions: list[SymbolDetectionItem],
    *,
    iou_threshold: float = 0.5,
) -> dict[str, Any]:
    if not 0 < iou_threshold <= 1:
        raise ValueError("iou_threshold must be within (0, 1]")
    categories = sorted({item.category for item in truth} | {item.category for item in predictions})
    category_reports = {
        category: _evaluate_symbol_category(
            [item for item in truth if item.category == category],
            [item for item in predictions if item.category == category],
            iou_threshold=iou_threshold,
        )
        for category in categories
    }
    true_positives = sum(report["true_positives"] for report in category_reports.values())
    false_positives = sum(report["false_positives"] for report in category_reports.values())
    false_negatives = sum(report["false_negatives"] for report in category_reports.values())
    average_precisions = [
        report["average_precision"]
        for report in category_reports.values()
        if report["truth_count"] > 0
    ]
    localization = _evaluate_symbol_localization(truth, predictions, iou_threshold=iou_threshold)
    return {
        "truth_count": len(truth),
        "prediction_count": len(predictions),
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": _ratio(true_positives, true_positives + false_positives),
        "recall": _ratio(true_positives, true_positives + false_negatives),
        "f1": _f1(true_positives, false_positives, false_negatives),
        "map_50": round(sum(average_precisions) / len(average_precisions), 6)
        if average_precisions
        else 0.0,
        "localization": localization,
        "categories": category_reports,
    }


def render_symbol_markdown_report(report: dict[str, Any]) -> str:
    overall = report["overall"]
    task_label = str(report.get("task_label") or "feature-control-frame")
    lines = [
        f"# {report['dataset']} {task_label} baseline",
        "",
        f"- Split: `{report['split']}`",
        f"- Prediction source: `{report.get('provider') or 'prediction-files'}`",
        f"- IoU threshold: `{report['iou_threshold']}`",
        f"- Samples: {report['sample_count']}",
        f"- Missing prediction files: {report['missing_prediction_samples']}",
        f"- Processing errors: {report.get('processing_error_count', 0)}",
        f"- Ground-truth regions: {overall['truth_count']}",
        f"- Predictions: {overall['prediction_count']}",
        f"- Precision / recall / F1: {_percent(overall['precision'])} / "
        f"{_percent(overall['recall'])} / {_percent(overall['f1'])}",
        f"- mAP@50: {_percent(overall['map_50'])}",
        f"- Class-agnostic localization precision / recall / F1: "
        f"{_percent(overall['localization']['precision'])} / "
        f"{_percent(overall['localization']['recall'])} / "
        f"{_percent(overall['localization']['f1'])}",
        f"- Category accuracy on localized frames: "
        f"{_percent(overall['localization']['category_accuracy'])}",
        "",
        "| Category | Truth | Predicted | Precision | Recall | F1 | AP@50 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for category, metrics in overall["categories"].items():
        lines.append(
            f"| {category} | {metrics['truth_count']} | {metrics['prediction_count']} | "
            f"{_percent(metrics['precision'])} | {_percent(metrics['recall'])} | "
            f"{_percent(metrics['f1'])} | {_percent(metrics['average_precision'])} |"
        )
    lines.append("")
    return "\n".join(lines)


def _evaluate_symbol_category(
    truth: list[SymbolDetectionItem],
    predictions: list[SymbolDetectionItem],
    *,
    iou_threshold: float,
) -> dict[str, int | float]:
    truth_by_sample: dict[str, list[SymbolDetectionItem]] = {}
    for item in truth:
        truth_by_sample.setdefault(item.sample_id, []).append(item)
    matched_truth: dict[str, set[int]] = {}
    ranked_results: list[int] = []
    for prediction in sorted(predictions, key=lambda item: (-item.score, item.item_id)):
        options = truth_by_sample.get(prediction.sample_id, [])
        matched = matched_truth.setdefault(prediction.sample_id, set())
        candidates = [
            (bbox_iou(expected.bbox, prediction.bbox), index)
            for index, expected in enumerate(options)
            if index not in matched
        ]
        best_overlap, best_index = max(candidates, default=(0.0, -1))
        if best_overlap >= iou_threshold:
            matched.add(best_index)
            ranked_results.append(1)
        else:
            ranked_results.append(0)

    true_positives = sum(ranked_results)
    false_positives = len(predictions) - true_positives
    false_negatives = len(truth) - true_positives
    return {
        "truth_count": len(truth),
        "prediction_count": len(predictions),
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": _ratio(true_positives, len(predictions)),
        "recall": _ratio(true_positives, len(truth)),
        "f1": _f1(true_positives, false_positives, false_negatives),
        "average_precision": _average_precision(ranked_results, len(truth)),
    }


def _evaluate_symbol_localization(
    truth: list[SymbolDetectionItem],
    predictions: list[SymbolDetectionItem],
    *,
    iou_threshold: float,
) -> dict[str, int | float]:
    candidates = []
    for truth_index, expected in enumerate(truth):
        for prediction_index, actual in enumerate(predictions):
            if expected.sample_id != actual.sample_id:
                continue
            overlap = bbox_iou(expected.bbox, actual.bbox)
            if overlap >= iou_threshold:
                candidates.append((overlap, truth_index, prediction_index))
    matched_truth: set[int] = set()
    matched_predictions: set[int] = set()
    category_correct = 0
    for _, truth_index, prediction_index in sorted(candidates, reverse=True):
        if truth_index in matched_truth or prediction_index in matched_predictions:
            continue
        matched_truth.add(truth_index)
        matched_predictions.add(prediction_index)
        if truth[truth_index].category == predictions[prediction_index].category:
            category_correct += 1
    true_positives = len(matched_truth)
    false_positives = len(predictions) - true_positives
    false_negatives = len(truth) - true_positives
    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": _ratio(true_positives, len(predictions)),
        "recall": _ratio(true_positives, len(truth)),
        "f1": _f1(true_positives, false_positives, false_negatives),
        "category_correct": category_correct,
        "category_accuracy": _ratio(category_correct, true_positives),
    }


def _average_precision(ranked_results: list[int], truth_count: int) -> float:
    if truth_count <= 0:
        return 0.0
    true_positives = 0
    false_positives = 0
    recalls = []
    precisions = []
    for result in ranked_results:
        true_positives += result
        false_positives += 1 - result
        recalls.append(true_positives / truth_count)
        precisions.append(true_positives / (true_positives + false_positives))
    recall_curve = [0.0, *recalls, 1.0]
    precision_curve = [0.0, *precisions, 0.0]
    for index in range(len(precision_curve) - 2, -1, -1):
        precision_curve[index] = max(precision_curve[index], precision_curve[index + 1])
    area = sum(
        (recall_curve[index] - recall_curve[index - 1]) * precision_curve[index]
        for index in range(1, len(recall_curve))
        if recall_curve[index] != recall_curve[index - 1]
    )
    return round(area, 6)


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def _f1(true_positives: int, false_positives: int, false_negatives: int) -> float:
    denominator = 2 * true_positives + false_positives + false_negatives
    return round(2 * true_positives / denominator, 6) if denominator else 0.0


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"
