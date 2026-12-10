"""Layer 4 multi-dimensional confidence fusion & 3-color quality gate (green / yellow / red)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.config import QUALITY_GATE_GREEN_THRESHOLD, QUALITY_GATE_YELLOW_THRESHOLD


CALIBRATION_VERSION = "calibrated-2026-11-v1"

# Spec §5.2 calibrated channel priors (never blindly 1.0 for automatic channels)
CHANNEL_PRIOR_SCORES: dict[str, float] = {
    "manual": 1.0,
    "native_dxf_dimension": 0.98,
    "native_dxf_dimension_override": 0.98,
    "native_dxf_tolerance": 0.98,
    "native_dxf_text": 0.96,
    "native_dwg_dimension": 0.98,
    "native_dwg_dimension_override": 0.98,
    "native_dwg_tolerance": 0.98,
    "native_dwg_text": 0.96,
    "native_step_ap242_pmi": 0.98,
    "native_qif_pmi": 0.98,
    "vector_pdf_text": 0.95,
    "vector_roi_lookup": 0.95,
    "vector_pdf_render_mode_3": 0.90,
    "vector_pdf_shx_comment": 0.90,
    "vector_pdf_shx_comment_heuristic": 0.80,
}

NATIVE_VECTOR_ROUTES = set(CHANNEL_PRIOR_SCORES.keys())


@dataclass
class QualityGateResult:
    ocr_score: float
    syntax_score: float
    rule_check_passed: bool
    combined_confidence: float
    gate_status: str  # green | yellow | red
    validation_warnings: list[str] = field(default_factory=list)
    calibration_version: str = CALIBRATION_VERSION


def channel_prior_score(source_route: str, ocr_score: float | None) -> float:
    """Return channel-specific prior per Spec §5.2 (native CAD 0.98, visible PDF 0.95, SHX heuristic 0.80)."""
    if source_route in CHANNEL_PRIOR_SCORES:
        return CHANNEL_PRIOR_SCORES[source_route]
    if ocr_score is None:
        return 0.78
    return max(0.0, min(1.0, float(ocr_score)))


def compute_quality_gate(
    *,
    source_route: str,
    ocr_score: float | None,
    syntax_score: float,
    rule_check_passed: bool,
    validation_warnings: list[str] | None = None,
    vlm_only: bool = False,
    char_corrected: bool = False,
    green_threshold: float = QUALITY_GATE_GREEN_THRESHOLD,
    yellow_threshold: float = QUALITY_GATE_YELLOW_THRESHOLD,
) -> QualityGateResult:
    """Compute weighted combined confidence with Spec §5.2 hard caps and route into green / yellow / red."""
    warnings = list(validation_warnings or [])
    ch_score = channel_prior_score(source_route, ocr_score)
    syn_score = max(0.0, min(1.0, float(syntax_score)))
    rule_score = 1.0 if rule_check_passed else 0.0

    combined = round(0.55 * ch_score + 0.25 * syn_score + 0.20 * rule_score, 4)

    # Hard confidence caps per Spec §5.2:
    # - Rule failure -> <= 0.45 (always red)
    # - Single-source VLM without geometric/rule cross-check -> <= 0.85 (never auto-green)
    # - Character/dictionary/heuristic correction -> <= 0.85 (requires human confirmation)
    is_heuristic = source_route == "vector_pdf_shx_comment_heuristic"
    is_vlm_route = vlm_only or source_route.startswith("vlm_")
    if is_vlm_route:
        combined = min(combined, 0.85)
    if char_corrected or is_heuristic:
        combined = min(combined, 0.85)

    if not rule_check_passed:
        combined = min(combined, 0.45)
        gate_status = "red"
    elif combined >= green_threshold:
        gate_status = "green"
    elif combined >= yellow_threshold:
        gate_status = "yellow"
    else:
        gate_status = "red"

    return QualityGateResult(
        ocr_score=round(ch_score, 4),
        syntax_score=round(syn_score, 4),
        rule_check_passed=bool(rule_check_passed),
        combined_confidence=round(combined, 4),
        gate_status=gate_status,
        validation_warnings=warnings,
        calibration_version=CALIBRATION_VERSION,
    )


def calibrate_gate_thresholds(
    scored_outcomes: list[tuple[float, bool]],
    *,
    target_green_precision: float = 0.995,
    target_red_error_rate: float = 0.50,
    min_green_samples: int = 10,
) -> dict[str, Any]:
    """Derive green/red thresholds from labeled validation outcomes (Spec §5.2).

    - ``green_threshold``: lowest score whose precision on ``score >= t`` reaches ``target_green_precision``
      (with at least ``min_green_samples`` items). Returns ``None`` when no threshold achieves the target.
    - ``red_threshold``: highest score whose error rate on ``score < t`` is at least ``target_red_error_rate``.
    """
    total = len(scored_outcomes)
    if total == 0:
        return {
            "calibration_version": CALIBRATION_VERSION,
            "total": 0,
            "overall_accuracy": 0.0,
            "target_green_precision": target_green_precision,
            "green_threshold": None,
            "green_precision": 0.0,
            "green_coverage": 0.0,
            "green_count": 0,
            "red_threshold": None,
            "red_error_rate": 0.0,
        }

    overall_correct = sum(1 for _, ok in scored_outcomes if ok)
    unique_scores = sorted({round(float(s), 4) for s, _ in scored_outcomes})

    best_green: dict[str, Any] | None = None
    for t in unique_scores:
        above = [ok for s, ok in scored_outcomes if round(float(s), 4) >= t]
        if len(above) < min_green_samples:
            continue
        prec = sum(1 for ok in above if ok) / len(above)
        if prec >= target_green_precision:
            best_green = {
                "green_threshold": t,
                "green_precision": round(prec, 4),
                "green_coverage": round(len(above) / total, 4),
                "green_count": len(above),
            }
            break  # lowest threshold meeting target maximizes coverage

    best_red_t: float | None = None
    best_red_err = 0.0
    for t in reversed(unique_scores):
        below = [ok for s, ok in scored_outcomes if round(float(s), 4) < t]
        if len(below) < 5:
            continue
        err_rate = sum(1 for ok in below if not ok) / len(below)
        if err_rate >= target_red_error_rate:
            best_red_t = t
            best_red_err = round(err_rate, 4)
            break

    return {
        "calibration_version": CALIBRATION_VERSION,
        "total": total,
        "overall_accuracy": round(overall_correct / total, 4),
        "target_green_precision": target_green_precision,
        "green_threshold": best_green["green_threshold"] if best_green else None,
        "green_precision": best_green["green_precision"] if best_green else 0.0,
        "green_coverage": best_green["green_coverage"] if best_green else 0.0,
        "green_count": best_green["green_count"] if best_green else 0,
        "red_threshold": best_red_t,
        "red_error_rate": best_red_err,
    }


def summarize_quality_gates(items: list[dict[str, Any]]) -> dict[str, int]:
    counts = {"green": 0, "yellow": 0, "red": 0, "unresolved_red": 0, "total": len(items)}
    for item in items:
        gate = (item.get("quality_gate") or {}).get("gate_status") or "yellow"
        if gate in counts:
            counts[gate] += 1
        if is_unresolved_red(item):
            counts["unresolved_red"] += 1
    return counts


def is_unresolved_red(item: dict[str, Any]) -> bool:
    gate_status = (item.get("quality_gate") or {}).get("gate_status")
    if gate_status != "red":
        return False
    review = item.get("review_state") or {}
    if review.get("edited_by_user"):
        return False
    if review.get("status") in {"confirmed", "rejected", "resolved"}:
        return False
    return True


def unresolved_red_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return all red-gated characteristics that have not yet been reviewed/resolved."""
    return [item for item in items if is_unresolved_red(item)]
