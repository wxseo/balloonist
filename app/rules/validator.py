"""Layer 3 deterministic logical consistency validator & non-inspection filter."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from statistics import median
from typing import Any


# Detects lookalike letters (O, l, I) mixed inside numeric tokens, e.g. "2O.5", "10.0l", "I2.5"
DIGIT_LETTER_CONTAMINATION_RE = re.compile(
    r"(?:\d[OlI](?:[\d.]|$)|(?:^|[\s⌀ØΦ±+-])[OlI]\d|\.\d*[OlI])"
)


@dataclass
class ValidationOutcome:
    passed: bool
    warnings: list[str] = field(default_factory=list)


def validate_single_characteristic(
    raw_text: str,
    *,
    nominal: float | None = None,
    upper_tol: float | None = None,
    lower_tol: float | None = None,
    upper_limit: float | None = None,
    lower_limit: float | None = None,
    category: str = "linear",
    page_median_nominal: float | None = None,
) -> ValidationOutcome:
    """Run deterministic engineering sanity checks; failures flag the item red."""
    warnings: list[str] = []

    # 1. Upper/lower tolerance ordering
    if upper_tol is not None and lower_tol is not None and upper_tol < lower_tol:
        warnings.append(f"tolerance_inverted: upper_tol ({upper_tol}) < lower_tol ({lower_tol})")

    # 2. Max/min limit ordering
    if upper_limit is not None and lower_limit is not None and upper_limit < lower_limit:
        warnings.append(f"limit_inverted: upper_limit ({upper_limit}) < lower_limit ({lower_limit})")

    # 3. Lookalike letter contamination inside numbers (O / l / I)
    if category != "note" and DIGIT_LETTER_CONTAMINATION_RE.search(raw_text or ""):
        warnings.append("ocr_letter_in_number: 检测到数字串中混入疑似字母 O/l/I")

    # 4. Missing decimal point / magnitude anomaly check
    if nominal is not None and category in {"linear", "diameter", "radius"}:
        if upper_tol is not None and nominal > 0 and abs(upper_tol) > max(5.0, nominal * 0.5):
            warnings.append(f"tolerance_magnitude_anomaly: 公差 {upper_tol} 相对名义值 {nominal} 异常偏大（疑似漏小数点）")
        if (
            page_median_nominal is not None
            and page_median_nominal >= 1.0
            and nominal >= page_median_nominal * 25.0
            and nominal >= 500.0
            and "." not in (raw_text or "")
        ):
            warnings.append(
                f"decimal_point_suspected_missing: 数值 {nominal} 远超同图量级中位数 {page_median_nominal:.1f}（疑似漏识别小数点）"
            )

    return ValidationOutcome(passed=len(warnings) == 0, warnings=warnings)


def compute_page_median_nominal(items: list[dict[str, Any]]) -> float | None:
    nominals = [
        float(item["parsed"]["nominal"])
        for item in items
        if item.get("category") in {"linear", "diameter", "radius"}
        and item.get("parsed", {}).get("nominal") is not None
        and float(item["parsed"]["nominal"]) > 0
    ]
    if len(nominals) < 3:
        return None
    return float(median(nominals))


def filter_non_inspection_items(
    items: list[dict[str, Any]],
    *,
    exclude_reference: bool = False,
    exclude_basic: bool = False,
) -> list[dict[str, Any]]:
    """Apply project-level toggles to exclude reference (25.0) or basic dimensions."""
    result: list[dict[str, Any]] = []
    for item in items:
        if exclude_reference and item.get("is_reference"):
            continue
        if exclude_basic and item.get("is_basic"):
            continue
        result.append(item)
    return result


def expand_quantity_sub_balloons(
    items: list[dict[str, Any]],
    *,
    expand_quantity: bool = False,
) -> list[dict[str, Any]]:
    """Optionally expand qty > 1 characteristics into sub-balloons (e.g. 12.1, 12.2, 12.3, 12.4)."""
    if not expand_quantity:
        return items
    expanded: list[dict[str, Any]] = []
    for item in items:
        qty = int(item.get("parsed", {}).get("quantity") or 1)
        if qty <= 1:
            expanded.append(item)
            continue
        base_num = str(item.get("balloon_number") or "")
        for idx in range(1, qty + 1):
            clone = {
                **item,
                "sub_balloon": f"{base_num}.{idx}" if base_num else str(idx),
            }
            expanded.append(clone)
    return expanded
