import json

import pytest

from app.benchmarking import (
    EvaluationItem,
    aggregate_reports,
    bbox_iou,
    convert_labelme_sample,
    evaluate_items,
    load_ground_truth,
    normalize_benchmark_text,
)


def item(item_id, text, bbox, page=1):
    return EvaluationItem(item_id=item_id, page=page, text=text, bbox=bbox)


def test_normalize_benchmark_text_handles_common_drawing_variants():
    assert normalize_benchmark_text(" Ø21,5 × 2 ") == "⌀21.5x2"
    assert normalize_benchmark_text("φ10−0,02") == "⌀10-0.02"


def test_bbox_iou_returns_expected_overlap():
    assert bbox_iou((0, 0, 10, 10), (5, 0, 15, 10)) == pytest.approx(1 / 3)
    assert bbox_iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0


def test_evaluate_items_matches_each_prediction_once_and_scores_text():
    truth = [
        item("truth-1", "⌀21,5", (0, 0, 100, 20)),
        item("truth-2", "10", (120, 0, 160, 20)),
    ]
    predictions = [
        item("prediction-1", "Ø21.5", (0, 0, 100, 20)),
        item("prediction-2", "11", (120, 0, 160, 20)),
        item("prediction-3", "noise", (200, 0, 240, 20)),
    ]

    report = evaluate_items(truth, predictions)

    assert report["detection_true_positives"] == 2
    assert report["false_positives"] == 1
    assert report["normalized_text_matches"] == 1
    assert report["detection_recall"] == 1
    assert report["end_to_end_recall"] == 0.5


def test_convert_labelme_sample_expands_rectangles_and_ignores_other_info_on_load(tmp_path):
    converted = convert_labelme_sample(
        {
            "shapes": [
                {"label": "10", "shape_type": "rectangle", "points": [[1, 2], [11, 8]]},
                {"label": "other_info", "shape_type": "rectangle", "points": [[20, 2], [30, 8]]},
            ]
        },
        dataset="test",
        sample_id="sample",
        image_path="images/sample.png",
        image_width=100,
        image_height=80,
    )
    path = tmp_path / "sample.json"
    path.write_text(json.dumps(converted), encoding="utf-8")

    payload, items = load_ground_truth(path)

    assert payload["schema_version"] == "1.0"
    assert converted["annotations"][0]["polygon"] == [[1.0, 2.0], [11.0, 2.0], [11.0, 8.0], [1.0, 8.0]]
    assert [evaluation_item.text for evaluation_item in items] == ["10"]


def test_load_ground_truth_rejects_unreviewed_annotations(tmp_path):
    path = tmp_path / "pending.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "review_status": "pending",
                "annotations": [],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="not reviewed"):
        load_ground_truth(path)


def test_aggregate_reports_uses_global_counts():
    first = evaluate_items([item("a", "10", (0, 0, 10, 10))], [item("p", "10", (0, 0, 10, 10))])
    second = evaluate_items([item("b", "20", (0, 0, 10, 10))], [])

    overall = aggregate_reports([first, second])

    assert overall["sample_count"] == 2
    assert overall["truth_count"] == 2
    assert overall["detection_recall"] == 0.5
    assert overall["end_to_end_recall"] == 0.5


def test_evaluate_items_reports_recall_by_truth_category():
    truth = [
        EvaluationItem("dimension", 1, "10", (0, 0, 10, 10), category="dimension"),
        EvaluationItem("gdt", 1, "⌖0.1A", (20, 0, 40, 10), category="gdt_frame"),
    ]
    predictions = [item("prediction", "10", (0, 0, 10, 10))]

    report = evaluate_items(truth, predictions)

    assert report["truth_categories"]["dimension"]["detection_recall"] == 1
    assert report["truth_categories"]["gdt_frame"]["detection_recall"] == 0


def test_load_predictions_uses_envelope_of_rotated_box(tmp_path) -> None:
    path = tmp_path / "prediction.json"
    path.write_text(
        json.dumps({"gdt_dimensions": [{"text": "1x45°", "bbox": [667, 823, 775, 863], "angle": 90}]}),
        encoding="utf-8",
    )

    from app.benchmarking import load_predictions

    (item,) = load_predictions(path)
    assert item.bbox == pytest.approx((701, 789, 741, 897))
