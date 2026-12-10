"""ISO 2768-1 (linear/chamfer/angle) & ISO 2768-2 (geometric) deterministic lookup tables."""

from __future__ import annotations

from dataclasses import dataclass
import re


# ISO 2768-1 Table 1: Permissible deviations for linear dimensions (mm)
# (min_exclusive, max_inclusive): {class: +/- tolerance_mm}
ISO_2768_1_LINEAR: tuple[tuple[float, float, dict[str, float | None]], ...] = (
    (0.5, 3.0, {"f": 0.05, "m": 0.1, "c": 0.2, "v": None}),
    (3.0, 6.0, {"f": 0.05, "m": 0.1, "c": 0.3, "v": 0.5}),
    (6.0, 30.0, {"f": 0.1, "m": 0.2, "c": 0.5, "v": 1.0}),
    (30.0, 120.0, {"f": 0.15, "m": 0.3, "c": 0.8, "v": 1.5}),
    (120.0, 400.0, {"f": 0.2, "m": 0.5, "c": 1.2, "v": 2.5}),
    (400.0, 1000.0, {"f": 0.3, "m": 0.8, "c": 2.0, "v": 4.0}),
    (1000.0, 2000.0, {"f": 0.5, "m": 1.2, "c": 3.0, "v": 6.0}),
    (2000.0, 4000.0, {"f": None, "m": 2.0, "c": 4.0, "v": 8.0}),
)

# ISO 2768-1 Table 2: External radii and chamfer heights (mm)
ISO_2768_1_CHAMFER_RADIUS: tuple[tuple[float, float, dict[str, float]], ...] = (
    (0.5, 3.0, {"f": 0.2, "m": 0.2, "c": 0.4, "v": 0.4}),
    (3.0, 6.0, {"f": 0.5, "m": 0.5, "c": 1.0, "v": 1.0}),
    (6.0, float("inf"), {"f": 1.0, "m": 1.0, "c": 2.0, "v": 2.0}),
)

# ISO 2768-1 Table 3: Angular dimensions (degrees, keyed by shorter leg length in mm)
ISO_2768_1_ANGLE_DEG: tuple[tuple[float, float, dict[str, float]], ...] = (
    (0.0, 10.0, {"f": 1.0, "m": 1.0, "c": 1.5, "v": 3.0}),
    (10.0, 50.0, {"f": 0.5, "m": 0.5, "c": 1.0, "v": 2.0}),
    (50.0, 120.0, {"f": round(20 / 60, 4), "m": round(20 / 60, 4), "c": 0.5, "v": 1.0}),
    (120.0, 400.0, {"f": round(10 / 60, 4), "m": round(10 / 60, 4), "c": 0.25, "v": 0.5}),
    (400.0, float("inf"), {"f": round(5 / 60, 4), "m": round(5 / 60, 4), "c": round(10 / 60, 4), "v": round(20 / 60, 4)}),
)

# ISO 2768-2 Table 4: Straightness and flatness (mm)
ISO_2768_2_FLATNESS: tuple[tuple[float, float, dict[str, float]], ...] = (
    (0.0, 10.0, {"H": 0.02, "K": 0.05, "L": 0.1}),
    (10.0, 30.0, {"H": 0.05, "K": 0.1, "L": 0.2}),
    (30.0, 100.0, {"H": 0.1, "K": 0.2, "L": 0.4}),
    (100.0, 300.0, {"H": 0.2, "K": 0.4, "L": 0.8}),
    (300.0, 1000.0, {"H": 0.3, "K": 0.6, "L": 1.2}),
    (1000.0, 3000.0, {"H": 0.4, "K": 0.8, "L": 1.6}),
)

# ISO 2768-2 Table 5: Perpendicularity (mm)
ISO_2768_2_PERPENDICULARITY: tuple[tuple[float, float, dict[str, float]], ...] = (
    (0.0, 100.0, {"H": 0.2, "K": 0.4, "L": 0.6}),
    (100.0, 300.0, {"H": 0.3, "K": 0.6, "L": 1.0}),
    (300.0, 1000.0, {"H": 0.4, "K": 0.8, "L": 1.5}),
    (1000.0, 3000.0, {"H": 0.5, "K": 1.0, "L": 2.0}),
)

# ISO 2768-2 Table 6: Symmetry (mm)
ISO_2768_2_SYMMETRY: tuple[tuple[float, float, dict[str, float]], ...] = (
    (0.0, 100.0, {"H": 0.5, "K": 0.6, "L": 0.6}),
    (100.0, 300.0, {"H": 0.5, "K": 0.6, "L": 1.0}),
    (300.0, 1000.0, {"H": 0.5, "K": 0.8, "L": 1.5}),
    (1000.0, 3000.0, {"H": 0.5, "K": 1.0, "L": 2.0}),
)

# ISO 2768-2 Table 7: Circular runout (mm)
ISO_2768_2_RUNOUT: dict[str, float] = {"H": 0.1, "K": 0.2, "L": 0.5}

ISO_2768_STANDARD_RE = re.compile(
    r"(?:ISO\s*2768|GB/?T\s*1804)\s*[-–—]?\s*(?P<linear>[fmcv])(?P<geom>[HKL])?\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class GeneralToleranceSpec:
    linear_class: str  # f | m | c | v
    geometric_class: str | None = None  # H | K | L
    label: str = ""


def parse_iso2768_standard(text: str | None) -> GeneralToleranceSpec | None:
    """Parse standard designation such as 'ISO 2768-mK', 'ISO 2768-f', or 'GB/T 1804-m'."""
    if not text:
        return None
    raw = str(text).strip()
    match = ISO_2768_STANDARD_RE.search(raw)
    if match:
        linear = match.group("linear").lower()
        geom = match.group("geom").upper() if match.group("geom") else None
        suffix = f"{linear}{geom or ''}"
        return GeneralToleranceSpec(linear_class=linear, geometric_class=geom, label=f"ISO 2768-{suffix}")
    # Also accept shorthand like "mK", "m", "fH"
    short = re.fullmatch(r"([fmcv])([HKL])?", raw)
    if short:
        linear = short.group(1)
        geom = short.group(2)
        return GeneralToleranceSpec(linear_class=linear, geometric_class=geom, label=f"ISO 2768-{linear}{geom or ''}")
    return None


def lookup_iso2768_linear(nominal_mm: float, tolerance_class: str = "m", *, is_chamfer_or_radius: bool = False) -> float | None:
    """Return symmetric +/- tolerance in mm for an untoleranced linear/chamfer/radius dimension."""
    cls = (tolerance_class or "m").strip().lower()
    if cls not in {"f", "m", "c", "v"}:
        return None
    value = abs(float(nominal_mm))
    table = ISO_2768_1_CHAMFER_RADIUS if is_chamfer_or_radius else ISO_2768_1_LINEAR
    for low, high, values in table:
        if low <= value <= high if low == 0.5 else (low < value <= high):
            return values.get(cls)
    return None


def lookup_iso2768_angle(shorter_side_mm: float = 25.0, tolerance_class: str = "m") -> float | None:
    """Return symmetric +/- angular tolerance in degrees per ISO 2768-1 Table 3."""
    cls = (tolerance_class or "m").strip().lower()
    if cls not in {"f", "m", "c", "v"}:
        return None
    length = max(0.0, float(shorter_side_mm))
    for low, high, values in ISO_2768_1_ANGLE_DEG:
        if (low == 0.0 and length <= high) or (low < length <= high):
            return values.get(cls)
    return None


def lookup_iso2768_geometric(
    nominal_mm: float,
    geometric_class: str = "K",
    *,
    feature_type: str = "flatness",
) -> float | None:
    """Return ISO 2768-2 general geometric tolerance in mm."""
    cls = (geometric_class or "K").strip().upper()
    if cls not in {"H", "K", "L"}:
        return None
    if feature_type == "runout":
        return ISO_2768_2_RUNOUT.get(cls)
    table_map = {
        "flatness": ISO_2768_2_FLATNESS,
        "straightness": ISO_2768_2_FLATNESS,
        "perpendicularity": ISO_2768_2_PERPENDICULARITY,
        "symmetry": ISO_2768_2_SYMMETRY,
    }
    table = table_map.get(feature_type, ISO_2768_2_FLATNESS)
    length = abs(float(nominal_mm))
    for low, high, values in table:
        if (low == 0.0 and length <= high) or (low < length <= high):
            return values.get(cls)
    return None
