import json

from app.symbol_benchmarking import SymbolDetectionItem, evaluate_symbol_dataset


def detection(item_id, sample_id, category, bbox, score=1.0):
    return SymbolDetectionItem(
        item_id=item_id,
        sample_id=sample_id,
        category=category,
        bbox=bbox,
        score=score,
    )


def test_symbol_evaluation_requires_matching_category_and_image():
    truth = [
        detection("truth-position", "sample-a", "position", (0, 0, 10, 10)),
        detection("truth-flatness", "sample-b", "flatness", (0, 0, 10, 10)),
    ]
    predictions = [
        detection("correct", "sample-a", "position", (0, 0, 10, 10), 0.9),
        detection("wrong-category", "sample-b", "position", (0, 0, 10, 10), 0.8),
    ]

    report = evaluate_symbol_dataset(truth, predictions)

    assert report["true_positives"] == 1
    assert report["false_positives"] == 1
    assert report["false_negatives"] == 1
    assert report["categories"]["flatness"]["recall"] == 0
    assert report["categories"]["position"]["precision"] == 0.5
    assert report["localization"]["true_positives"] == 2
    assert report["localization"]["category_accuracy"] == 0.5


def test_symbol_evaluation_calculates_ranked_average_precision():
    truth = [detection("truth", "sample", "position", (0, 0, 10, 10))]
    predictions = [
        detection("false-high-score", "sample", "position", (20, 20, 30, 30), 0.9),
        detection("true-lower-score", "sample", "position", (0, 0, 10, 10), 0.8),
    ]

    report = evaluate_symbol_dataset(truth, predictions)

    assert report["categories"]["position"]["average_precision"] == 0.5
    assert report["map_50"] == 0.5


def test_symbol_prediction_json_shape_is_documented_by_example(tmp_path):
    example = {
        "predictions": [
            {
                "id": "prediction-1",
                "category": "position",
                "score": 0.9,
                "bbox": [1, 2, 11, 12],
            }
        ]
    }
    path = tmp_path / "prediction.json"
    path.write_text(json.dumps(example), encoding="utf-8")

    assert json.loads(path.read_text(encoding="utf-8")) == example
