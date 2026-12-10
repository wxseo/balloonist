"""Layer 3 normalized engineering syntax parser (quantity, tolerances, fits, threads, chamfers, roughness)."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
import unicodedata

from app.rules.iso2768 import GeneralToleranceSpec, lookup_iso2768_angle, lookup_iso2768_linear
from app.rules.iso286 import FitToleranceResult, lookup_iso286_fit


NUM_PATTERN = r"(?:\d+(?:\.\d+)?|\.\d+)"
QTY_PREFIX_RE = re.compile(r"^(?P<qty>\d{1,2})\s*[xX×]\s*(?P<rest>.+)$")
REF_PAREN_RE = re.compile(r"^\(\s*(?P<inner>.+?)\s*\)$")
REF_SUFFIX_RE = re.compile(r"\bREF\.?$", re.IGNORECASE)
BASIC_BRACKET_RE = re.compile(r"^\[\s*(?P<inner>.+?)\s*\]$")

CHAMFER_C_RE = re.compile(rf"^C\s*(?P<val>{NUM_PATTERN})(?:\s*±\s*(?P<tol>{NUM_PATTERN}))?$", re.IGNORECASE)
CHAMFER_ANGLE_RE = re.compile(rf"^(?P<val>{NUM_PATTERN})\s*[xX×]\s*(?P<angle>{NUM_PATTERN})\s*°$")
THREAD_RE = re.compile(
    rf"^(?P<prefix>M|Tr|G)\s*(?P<nominal>{NUM_PATTERN})(?:\s*[xX×]\s*(?P<pitch>{NUM_PATTERN}))?(?:\s*[- ]\s*(?P<tol>[1-9][A-Za-z]))?",
    re.IGNORECASE,
)
ROUGHNESS_RE = re.compile(
    rf"^(?P<param>Ra|Rz|Rq|Rt)\s*(?P<val>{NUM_PATTERN})\s*(?P<unit>µm|μm|um|µin|μin|uin)?$",
    re.IGNORECASE,
)
FIT_RE = re.compile(
    rf"^(?P<sym>[⌀ØΦφ])?\s*(?P<nominal>{NUM_PATTERN})\s*(?P<fit>(?:JS|js|[A-Za-z])\d{{1,2}}(?:\s*/\s*(?:js|[a-z])\d{{1,2}})?)$"
)
BILATERAL_RE = re.compile(
    rf"^(?P<sym>[⌀ØΦφRr])?\s*(?P<nominal>{NUM_PATTERN})\s*(?P<unit>mm|in|°)?\s*(?P<u_sign>[+-])(?P<upper>{NUM_PATTERN})\s*/\s*(?P<l_sign>[+-−]?)(?P<lower>{NUM_PATTERN})\s*(?P<unit2>mm|in|°)?$",
    re.IGNORECASE,
)
SYMMETRIC_RE = re.compile(
    rf"^(?P<sym>[⌀ØΦφRr])?\s*(?P<nominal>{NUM_PATTERN})\s*(?P<unit>mm|in|°)?\s*(?:±|\+/-)\s*(?P<tol>{NUM_PATTERN})\s*(?P<unit2>mm|in|°)?$",
    re.IGNORECASE,
)
LIMITS_RE = re.compile(
    rf"^(?P<sym>[⌀ØΦφRr])?\s*(?P<v1>{NUM_PATTERN})\s*[-–—~]\s*(?P<v2>{NUM_PATTERN})\s*(?P<unit>mm|in|°)?$",
    re.IGNORECASE,
)
SIMPLE_DIM_RE = re.compile(
    rf"^(?P<sym>[⌀ØΦφRr])?\s*(?P<nominal>{NUM_PATTERN})\s*(?P<unit>mm|in|°)?$",
    re.IGNORECASE,
)
GDT_SYMBOLS = "⌖⌒⏥⊥⟂∥◎○⌯⌭⌰⏤↗∠⌓"


@dataclass
class ParsedEngineeringSpec:
    category: str = "linear"
    is_reference: bool = False
    is_basic: bool = False
    quantity: int = 1
    symbol: str | None = None
    nominal: float | None = None
    tolerance_type: str = "none"  # none | symmetric | bilateral | unilateral | limits | fit | general
    upper_tol: float | None = None
    lower_tol: float | None = None
    upper_limit: float | None = None
    lower_limit: float | None = None
    fit_code: str | None = None
    fit_detail: FitToleranceResult | None = None
    general_tol_applied: bool = False
    unit: str = "mm"
    gdt_frame: dict | None = None
    syntax_score: float = 0.5
    notes: list[str] = field(default_factory=list)


DECIMAL_COMMA_RE = re.compile(r"(?<=\d),(?=\d)")


def _norm_text(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw or "").strip()
    text = text.translate(str.maketrans({"Ø": "⌀", "Φ": "⌀", "φ": "⌀", "∅": "⌀", "−": "-", "×": "X"}))
    text = DECIMAL_COMMA_RE.sub(".", text)
    return re.sub(r"\s+", " ", text).strip()


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(str(value).replace(",", ".").strip())
    except ValueError:
        return None


def _signed(sign: str, value: str) -> float | None:
    num = _to_float(value)
    if num is None:
        return None
    if sign in {"-", "−"}:
        return -abs(num)
    return abs(num)


def _normalize_unit(unit: str | None, *, default: str = "mm") -> str:
    if not unit:
        return default
    u = unit.strip().lower()
    if u in {"um", "μm", "µm"}:
        return "µm"
    if u in {"uin", "μin", "µin"}:
        return "µin"
    if u in {"deg", "°"}:
        return "°"
    return u


def _symbol_and_category(sym: str | None, unit: str) -> tuple[str | None, str]:
    if sym and sym in {"⌀", "Ø", "Φ", "φ"}:
        return "⌀", "diameter"
    if sym and sym.upper() == "R":
        return "R", "radius"
    if unit == "°":
        return "°", "angle"
    return None, "linear"


def parse_engineering_text(
    raw_text: str,
    *,
    is_basic_box: bool = False,
    general_tolerance: GeneralToleranceSpec | None = None,
    default_unit: str = "mm",
) -> ParsedEngineeringSpec:
    """Parse an engineering callout string into a deterministic structured spec."""
    spec = ParsedEngineeringSpec(is_basic=is_basic_box, unit=default_unit)
    text = _norm_text(raw_text)
    if not text:
        spec.syntax_score = 0.0
        return spec

    # Reference dimension detection: (25.0) or 25.0 REF
    ref_match = REF_PAREN_RE.fullmatch(text)
    if ref_match:
        spec.is_reference = True
        text = ref_match.group("inner").strip()
    elif REF_SUFFIX_RE.search(text):
        spec.is_reference = True
        text = REF_SUFFIX_RE.sub("", text).strip()

    basic_match = BASIC_BRACKET_RE.fullmatch(text)
    if basic_match:
        spec.is_basic = True
        text = basic_match.group("inner").strip()

    # Check chamfer angle BEFORE quantity stripping so "2x45°" is not mistaken for qty=2
    chamfer_ang = CHAMFER_ANGLE_RE.fullmatch(text)
    if chamfer_ang:
        val = _to_float(chamfer_ang.group("val"))
        spec.category = "chamfer"
        spec.symbol = "C"
        spec.nominal = val
        spec.syntax_score = 1.0
        spec.notes.append(f"chamfer_angle={chamfer_ang.group('angle')}°")
        _maybe_apply_general_tol(spec, general_tolerance, is_chamfer_or_radius=True)
        return spec

    # Quantity multiplier prefix (e.g. 4X Ø.250, 2X M8x1.25)
    qty_match = QTY_PREFIX_RE.fullmatch(text)
    if qty_match and not CHAMFER_ANGLE_RE.fullmatch(text):
        spec.quantity = int(qty_match.group("qty"))
        text = qty_match.group("rest").strip()

    # GD&T Feature Control Frame
    if any(ch in text for ch in GDT_SYMBOLS):
        spec.category = "gdt"
        spec.syntax_score = 0.9
        sym = next((ch for ch in text if ch in GDT_SYMBOLS), None)
        num_match = re.search(NUM_PATTERN, text)
        tol_val = _to_float(num_match.group(0)) if num_match else None
        datums = re.findall(r"\b([A-Z](?:-[A-Z])?)\b", text[num_match.end() :] if num_match else "")
        spec.symbol = sym
        spec.nominal = tol_val
        spec.gdt_frame = {
            "symbol": sym,
            "diameter_zone": "⌀" in text,
            "tolerance": tol_val,
            "datums": [d for d in datums if d not in {"M", "L", "P", "T", "S"}],
        }
        return spec

    # Surface roughness
    rough = ROUGHNESS_RE.fullmatch(text)
    if rough:
        spec.category = "surface_roughness"
        spec.symbol = rough.group("param")
        spec.nominal = _to_float(rough.group("val"))
        spec.unit = _normalize_unit(rough.group("unit"), default="µm")
        spec.syntax_score = 1.0
        return spec

    # Thread (M8x1.25-6H)
    thread = THREAD_RE.fullmatch(text)
    if thread:
        spec.category = "thread"
        spec.symbol = thread.group("prefix").upper()
        spec.nominal = _to_float(thread.group("nominal"))
        spec.fit_code = thread.group("tol")
        spec.syntax_score = 1.0
        if thread.group("pitch"):
            spec.notes.append(f"pitch={thread.group('pitch')}")
        return spec

    # Chamfer C2
    chamfer_c = CHAMFER_C_RE.fullmatch(text)
    if chamfer_c:
        spec.category = "chamfer"
        spec.symbol = "C"
        spec.nominal = _to_float(chamfer_c.group("val"))
        if chamfer_c.group("tol"):
            tol = _to_float(chamfer_c.group("tol"))
            spec.tolerance_type = "symmetric"
            spec.upper_tol = tol
            spec.lower_tol = -tol if tol is not None else None
            _populate_limits(spec)
        else:
            _maybe_apply_general_tol(spec, general_tolerance, is_chamfer_or_radius=True)
        spec.syntax_score = 1.0
        return spec

    # ISO 286 Fit (Ø38 H12, 20 H7/f6)
    fit_m = FIT_RE.fullmatch(text)
    if fit_m:
        nom = _to_float(fit_m.group("nominal"))
        fit_code = re.sub(r"\s+", "", fit_m.group("fit"))
        sym, cat = _symbol_and_category(fit_m.group("sym"), default_unit)
        spec.symbol = sym
        spec.category = cat if sym else "fit"
        spec.nominal = nom
        spec.fit_code = fit_code
        spec.tolerance_type = "fit"
        if nom is not None:
            fit_res = lookup_iso286_fit(nom, fit_code)
            if fit_res is not None:
                spec.fit_detail = fit_res
                spec.upper_tol = fit_res.upper_tol
                spec.lower_tol = fit_res.lower_tol
                spec.upper_limit = fit_res.upper_limit
                spec.lower_limit = fit_res.lower_limit
                spec.syntax_score = 1.0
            else:
                spec.syntax_score = 0.75
        return spec

    # Bilateral / Unilateral (+0.05/-0.02 or +0.05/0)
    bi = BILATERAL_RE.fullmatch(text)
    if bi:
        unit = _normalize_unit(bi.group("unit") or bi.group("unit2"), default=default_unit)
        sym, cat = _symbol_and_category(bi.group("sym"), unit)
        upper = _signed(bi.group("u_sign"), bi.group("upper"))
        l_sign = bi.group("l_sign") or "-"
        lower = 0.0 if _to_float(bi.group("lower")) == 0.0 else _signed(l_sign, bi.group("lower"))
        spec.symbol = sym
        spec.category = cat
        spec.unit = unit
        spec.nominal = _to_float(bi.group("nominal"))
        spec.upper_tol = upper
        spec.lower_tol = lower
        spec.tolerance_type = "unilateral" if (upper == 0.0 or lower == 0.0) else "bilateral"
        _populate_limits(spec)
        spec.syntax_score = 1.0
        return spec

    # Symmetric (±0.1)
    sym_m = SYMMETRIC_RE.fullmatch(text)
    if sym_m:
        unit = _normalize_unit(sym_m.group("unit") or sym_m.group("unit2"), default=default_unit)
        sym, cat = _symbol_and_category(sym_m.group("sym"), unit)
        tol = _to_float(sym_m.group("tol"))
        spec.symbol = sym
        spec.category = cat
        spec.unit = unit
        spec.nominal = _to_float(sym_m.group("nominal"))
        spec.tolerance_type = "symmetric"
        spec.upper_tol = tol
        spec.lower_tol = -tol if tol is not None else None
        _populate_limits(spec)
        spec.syntax_score = 1.0
        return spec

    # Direct Limits (19.98-20.05)
    lim_m = LIMITS_RE.fullmatch(text)
    if lim_m:
        unit = _normalize_unit(lim_m.group("unit"), default=default_unit)
        sym, cat = _symbol_and_category(lim_m.group("sym"), unit)
        v1 = _to_float(lim_m.group("v1"))
        v2 = _to_float(lim_m.group("v2"))
        spec.symbol = sym
        spec.category = cat
        spec.unit = unit
        spec.tolerance_type = "limits"
        if v1 is not None and v2 is not None:
            spec.lower_limit = v1
            spec.upper_limit = v2
            spec.nominal = round((v1 + v2) / 2.0, 6)
            spec.upper_tol = round(v2 - spec.nominal, 6)
            spec.lower_tol = round(v1 - spec.nominal, 6)
        spec.syntax_score = 0.95
        return spec

    # Simple untoleranced dimension (Ø20.00, R5, 45°, 120)
    simple = SIMPLE_DIM_RE.fullmatch(text)
    if simple:
        unit = _normalize_unit(simple.group("unit"), default=default_unit)
        sym, cat = _symbol_and_category(simple.group("sym"), unit)
        spec.symbol = sym
        spec.category = cat
        spec.unit = unit
        spec.nominal = _to_float(simple.group("nominal"))
        spec.syntax_score = 0.95
        _maybe_apply_general_tol(spec, general_tolerance, is_chamfer_or_radius=(cat == "radius"))
        return spec

    # Unparsed note / technical requirement
    spec.category = "note"
    spec.syntax_score = 0.55 if any(ch.isdigit() for ch in text) else 0.75
    return spec


def _populate_limits(spec: ParsedEngineeringSpec) -> None:
    if spec.nominal is None:
        return
    if spec.upper_tol is not None:
        spec.upper_limit = round(spec.nominal + spec.upper_tol, 6)
    if spec.lower_tol is not None:
        spec.lower_limit = round(spec.nominal + spec.lower_tol, 6)


def _maybe_apply_general_tol(
    spec: ParsedEngineeringSpec,
    general_tolerance: GeneralToleranceSpec | None,
    *,
    is_chamfer_or_radius: bool = False,
) -> None:
    if general_tolerance is None or spec.nominal is None or spec.is_reference or spec.is_basic:
        return
    if spec.unit == "°":
        tol = lookup_iso2768_angle(25.0, general_tolerance.linear_class)
    else:
        tol = lookup_iso2768_linear(
            spec.nominal,
            general_tolerance.linear_class,
            is_chamfer_or_radius=is_chamfer_or_radius,
        )
    if tol is not None:
        spec.tolerance_type = "general"
        spec.upper_tol = tol
        spec.lower_tol = -tol
        spec.general_tol_applied = True
        _populate_limits(spec)
