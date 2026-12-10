"""ISO 286-1 / ISO 286-2 hole & shaft limits and fits calculator (1..500 mm)."""

from __future__ import annotations

from dataclasses import dataclass
import re


# ISO 286 basic size steps (min_exclusive, max_inclusive) in mm
SIZE_STEPS: tuple[tuple[float, float], ...] = (
    (0.0, 3.0),
    (3.0, 6.0),
    (6.0, 10.0),
    (10.0, 18.0),
    (18.0, 30.0),
    (30.0, 50.0),
    (50.0, 80.0),
    (80.0, 120.0),
    (120.0, 180.0),
    (180.0, 250.0),
    (250.0, 315.0),
    (315.0, 400.0),
    (400.0, 500.0),
)

# Standard tolerance grades IT5..IT13 in micrometers (ISO 286-1 Table 1)
IT_GRADES_UM: dict[int, tuple[float, ...]] = {
    5: (4, 5, 6, 8, 9, 11, 13, 15, 18, 20, 23, 25, 27),
    6: (6, 8, 9, 11, 13, 16, 19, 22, 25, 29, 32, 36, 40),
    7: (10, 12, 15, 18, 21, 25, 30, 35, 40, 46, 52, 57, 63),
    8: (14, 18, 22, 27, 33, 39, 46, 54, 63, 72, 81, 89, 97),
    9: (25, 30, 36, 43, 52, 62, 74, 87, 100, 115, 130, 140, 155),
    10: (40, 48, 58, 70, 84, 100, 120, 140, 160, 185, 210, 230, 250),
    11: (60, 75, 90, 110, 130, 160, 190, 220, 250, 290, 320, 360, 400),
    12: (100, 120, 150, 180, 210, 250, 300, 350, 400, 460, 520, 570, 630),
    13: (140, 180, 220, 270, 330, 390, 460, 540, 630, 720, 810, 890, 970),
}

# Shaft upper deviations (es, <= 0) in micrometers for clearance letters c..h
SHAFT_ES_UM: dict[str, tuple[float, ...]] = {
    "c": (-60, -70, -80, -95, -110, -120, -140, -170, -200, -240, -300, -360, -440),
    "d": (-20, -30, -40, -50, -65, -80, -100, -120, -145, -170, -190, -210, -230),
    "e": (-14, -20, -25, -32, -40, -50, -60, -72, -85, -100, -110, -125, -135),
    "f": (-6, -10, -13, -16, -20, -25, -30, -36, -43, -50, -56, -62, -68),
    "g": (-2, -4, -5, -6, -7, -9, -10, -12, -14, -15, -17, -18, -20),
    "h": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
}

# Shaft lower deviations (ei, >= 0) in micrometers for transition/interference letters k..s
# Note: k uses +values for IT4..IT7 and 0 for IT>=8
SHAFT_EI_UM: dict[str, tuple[float, ...]] = {
    "k": (0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 5),
    "m": (2, 4, 6, 7, 8, 9, 11, 13, 15, 17, 20, 21, 23),
    "n": (4, 8, 10, 12, 15, 17, 20, 23, 27, 31, 34, 37, 40),
    "p": (6, 12, 15, 18, 22, 26, 32, 37, 43, 50, 56, 62, 68),
    "r": (10, 15, 19, 23, 28, 34, 41, 51, 63, 77, 94, 108, 126),
    "s": (14, 19, 23, 28, 35, 43, 53, 71, 92, 122, 150, 190, 232),
}

FIT_CODE_RE = re.compile(
    r"^(?P<zone>(?:js|JS|[a-zA-Z]))(?P<grade>\d{1,2})$"
)
PAIR_FIT_RE = re.compile(
    r"(?P<hole>(?:JS|[A-Z])\d{1,2})\s*/\s*(?P<shaft>(?:js|[a-z])\d{1,2})"
)


@dataclass(frozen=True)
class FitToleranceResult:
    fit_code: str
    nominal: float
    upper_tol: float  # mm
    lower_tol: float  # mm
    upper_limit: float  # mm
    lower_limit: float  # mm
    is_hole: bool
    secondary: "FitToleranceResult | None" = None  # shaft part for H7/f6 fits


def _step_index(nominal_mm: float) -> int | None:
    value = abs(float(nominal_mm))
    if value <= 0.0 or value > 500.0:
        return None
    for idx, (low, high) in enumerate(SIZE_STEPS):
        if low < value <= high:
            return idx
    return None


def lookup_iso286_single(nominal_mm: float, fit_code: str) -> FitToleranceResult | None:
    """Compute upper/lower deviations (mm) for a single ISO 286 zone like 'H12', 'H7', 'f6', 'js7'."""
    match = FIT_CODE_RE.fullmatch((fit_code or "").strip())
    if not match:
        return None
    zone = match.group("zone")
    grade = int(match.group("grade"))
    idx = _step_index(nominal_mm)
    if idx is None or grade not in IT_GRADES_UM:
        return None

    it_um = IT_GRADES_UM[grade][idx]
    is_hole = zone[0].isupper()
    z_lower = zone.lower()

    if z_lower == "js":
        es_um = it_um / 2.0
        ei_um = -it_um / 2.0
    elif not is_hole:
        # Shaft
        if z_lower in SHAFT_ES_UM:
            es_um = SHAFT_ES_UM[z_lower][idx]
            ei_um = es_um - it_um
        elif z_lower in SHAFT_EI_UM:
            ei_um = 0.0 if (z_lower == "k" and grade >= 8) else SHAFT_EI_UM[z_lower][idx]
            es_um = ei_um + it_um
        else:
            return None
    else:
        # Hole (general symmetry rule per ISO 286-1: EI = -es for A..H; ES = -ei (+ delta) for K..S)
        if z_lower in SHAFT_ES_UM:
            ei_um = -SHAFT_ES_UM[z_lower][idx]
            es_um = ei_um + it_um
        elif z_lower in SHAFT_EI_UM:
            delta_um = 0.0
            if grade in (6, 7, 8) and (grade - 1) in IT_GRADES_UM and z_lower in {"k", "m", "n", "p", "r", "s"}:
                delta_um = it_um - IT_GRADES_UM[grade - 1][idx]
            es_um = -SHAFT_EI_UM[z_lower][idx] + delta_um
            ei_um = es_um - it_um
        else:
            return None

    upper_mm = round(es_um / 1000.0, 6)
    lower_mm = round(ei_um / 1000.0, 6)
    return FitToleranceResult(
        fit_code=f"{zone}{grade}",
        nominal=float(nominal_mm),
        upper_tol=upper_mm,
        lower_tol=lower_mm,
        upper_limit=round(float(nominal_mm) + upper_mm, 6),
        lower_limit=round(float(nominal_mm) + lower_mm, 6),
        is_hole=is_hole,
    )


def lookup_iso286_fit(nominal_mm: float, fit_expression: str) -> FitToleranceResult | None:
    """Compute ISO 286 limits for single zone ('H12', 'g6') or hole/shaft pair ('H7/f6')."""
    expr = (fit_expression or "").strip()
    pair = PAIR_FIT_RE.fullmatch(expr)
    if pair:
        hole = lookup_iso286_single(nominal_mm, pair.group("hole"))
        shaft = lookup_iso286_single(nominal_mm, pair.group("shaft"))
        if hole is None or shaft is None:
            return None
        return FitToleranceResult(
            fit_code=f"{hole.fit_code}/{shaft.fit_code}",
            nominal=float(nominal_mm),
            upper_tol=hole.upper_tol,
            lower_tol=hole.lower_tol,
            upper_limit=hole.upper_limit,
            lower_limit=hole.lower_limit,
            is_hole=True,
            secondary=shaft,
        )
    return lookup_iso286_single(nominal_mm, expr)
