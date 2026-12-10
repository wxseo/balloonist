from app.release_gates import (
    CalibrationExample,
    evaluate_category_gate,
    evaluate_spatial_gate,
    select_auto_pass_threshold,
)


def passing_metrics() -> dict[str, float | int]:
    return {
        "candidate_recall": 0.96,
        "end_to_end_precision": 0.9,
        "end_to_end_recall": 0.9,
        "end_to_end_f1": 0.9,
        "normalized_text_accuracy": 0.98,
        "auto_precision": 0.995,
        "auto_coverage": 0.65,
        "test_instances": 100,
        "train_validation_instances": 500,
    }


def test_category_gate_is_independent_and_defaults_to_review_only() -> None:
    passed = evaluate_category_gate("dimension", passing_metrics())
    failed = evaluate_category_gate("gdt", {**passing_metrics(), "candidate_recall": 0.8})

    assert passed["release_mode"] == "category_auto_pass"
    assert failed["release_mode"] == "reviewer_only"
    assert failed["failures"][0]["metric"] == "candidate_recall"


def test_spatial_gate_enforces_accuracy_and_false_association_ceiling() -> None:
    assert evaluate_spatial_gate({"anchor_accuracy": 0.86, "false_association_rate": 0.01})["passed"]
    assert not evaluate_spatial_gate({"anchor_accuracy": 0.9, "false_association_rate": 0.03})["passed"]


def test_calibration_selects_widest_validation_coverage_that_keeps_precision() -> None:
    examples = [
        CalibrationExample(0.99, True),
        CalibrationExample(0.98, True),
        CalibrationExample(0.97, True),
        CalibrationExample(0.96, True),
        CalibrationExample(0.95, False),
    ]

    selected = select_auto_pass_threshold(examples, minimum_precision=0.8, minimum_coverage=0.6)

    assert selected is not None
    assert selected["threshold"] == 0.95
    assert selected["coverage"] == 1.0
