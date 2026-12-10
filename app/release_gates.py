from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


CATEGORY_GATES = {
    "dimension": {"candidate_recall": 0.95, "auto_precision": 0.99},
    "gdt": {"candidate_recall": 0.90, "auto_precision": 0.99},
    "surface_roughness": {"candidate_recall": 0.90, "auto_precision": 0.98},
    "technical_requirement": {"candidate_recall": 0.90, "auto_precision": 0.98},
}
COMMON_GATES = {
    "end_to_end_precision": 0.85,
    "end_to_end_recall": 0.85,
    "end_to_end_f1": 0.85,
    "normalized_text_accuracy": 0.97,
    "auto_coverage": 0.60,
}


def evaluate_category_gate(category: str, metrics: dict[str, float | int]) -> dict[str, object]:
    if category not in CATEGORY_GATES:
        raise ValueError(f"不支持的试点类别：{category}")
    required = {**COMMON_GATES, **CATEGORY_GATES[category]}
    failures = [
        {
            "metric": metric,
            "actual": float(metrics.get(metric, 0.0)),
            "required": threshold,
        }
        for metric, threshold in required.items()
        if float(metrics.get(metric, 0.0)) < threshold
    ]
    test_instances = int(metrics.get("test_instances", 0))
    train_validation_instances = int(metrics.get("train_validation_instances", 0))
    if test_instances < 100:
        failures.append({"metric": "test_instances", "actual": test_instances, "required": 100})
    if train_validation_instances < 500:
        failures.append(
            {"metric": "train_validation_instances", "actual": train_validation_instances, "required": 500}
        )
    return {
        "category": category,
        "release_mode": "category_auto_pass" if not failures else "reviewer_only",
        "passed": not failures,
        "failures": failures,
    }


def evaluate_spatial_gate(metrics: dict[str, float]) -> dict[str, object]:
    failures = []
    if float(metrics.get("anchor_accuracy", 0.0)) < 0.85:
        failures.append({"metric": "anchor_accuracy", "actual": metrics.get("anchor_accuracy", 0.0), "required": 0.85})
    if float(metrics.get("false_association_rate", 1.0)) > 0.02:
        failures.append(
            {
                "metric": "false_association_rate",
                "actual": metrics.get("false_association_rate", 1.0),
                "required_max": 0.02,
            }
        )
    return {"passed": not failures, "failures": failures}


@dataclass(frozen=True)
class CalibrationExample:
    confidence: float
    correct: bool


def select_auto_pass_threshold(
    examples: Iterable[CalibrationExample],
    *,
    minimum_precision: float,
    minimum_coverage: float = 0.60,
) -> dict[str, float | int] | None:
    ranked = sorted(examples, key=lambda example: example.confidence, reverse=True)
    if not ranked:
        return None
    correct = 0
    candidates = []
    for index, example in enumerate(ranked, start=1):
        correct += int(example.correct)
        next_score = ranked[index].confidence if index < len(ranked) else None
        if next_score == example.confidence:
            continue
        precision = correct / index
        coverage = index / len(ranked)
        if precision >= minimum_precision and coverage >= minimum_coverage:
            candidates.append(
                {
                    "threshold": float(example.confidence),
                    "precision": round(precision, 6),
                    "coverage": round(coverage, 6),
                    "passed": index,
                    "total": len(ranked),
                }
            )
    return max(candidates, key=lambda value: (float(value["coverage"]), float(value["precision"]))) if candidates else None
