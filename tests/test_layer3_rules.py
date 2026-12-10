"""Phase 1.3 tests: Layer 3 ISO 2768, ISO 286, syntax parser, and deterministic validator."""

import pytest

from app.rules.iso2768 import (
    lookup_iso2768_angle,
    lookup_iso2768_geometric,
    lookup_iso2768_linear,
    parse_iso2768_standard,
)
from app.rules.iso286 import lookup_iso286_fit
from app.rules.parser import parse_engineering_text
from app.rules.validator import (
    expand_quantity_sub_balloons,
    filter_non_inspection_items,
    validate_single_characteristic,
)


def test_iso2768_standard_parsing_and_tables():
    spec = parse_iso2768_standard("未注公差按 ISO 2768-mK 执行")
    assert spec is not None
    assert spec.linear_class == "m"
    assert spec.geometric_class == "K"

    assert lookup_iso2768_linear(2.0, "m") == pytest.approx(0.1)
    assert lookup_iso2768_linear(20.0, "m") == pytest.approx(0.2)
    assert lookup_iso2768_linear(80.0, "f") == pytest.approx(0.15)
    assert lookup_iso2768_linear(2.0, "m", is_chamfer_or_radius=True) == pytest.approx(0.2)
    assert lookup_iso2768_angle(25.0, "m") == pytest.approx(0.5)
    assert lookup_iso2768_geometric(50.0, "K", feature_type="flatness") == pytest.approx(0.2)
    assert lookup_iso2768_geometric(50.0, "K", feature_type="runout") == pytest.approx(0.2)


def test_iso286_hole_and_shaft_fit_calculations():
    # Ø38 H12: (30, 50] IT12 = 250 um -> +0.250 / 0.000
    h12 = lookup_iso286_fit(38.0, "H12")
    assert h12 is not None
    assert h12.upper_tol == pytest.approx(0.250)
    assert h12.lower_tol == pytest.approx(0.0)
    assert h12.upper_limit == pytest.approx(38.250)
    assert h12.lower_limit == pytest.approx(38.0)

    # 20 H7/f6: (18, 30] H7 = +0.021/0, f6 = -0.020/-0.033
    pair = lookup_iso286_fit(20.0, "H7/f6")
    assert pair is not None
    assert pair.upper_tol == pytest.approx(0.021)
    assert pair.lower_tol == pytest.approx(0.0)
    assert pair.secondary is not None
    assert pair.secondary.upper_tol == pytest.approx(-0.020)
    assert pair.secondary.lower_tol == pytest.approx(-0.033)


def test_engineering_parser_normalizes_qty_fits_chamfers_threads_and_general_tol():
    gen_mk = parse_iso2768_standard("ISO 2768-mK")

    p1 = parse_engineering_text("4X Ø.250", default_unit="in")
    assert p1.quantity == 4
    assert p1.category == "diameter"
    assert p1.nominal == pytest.approx(0.25)

    p2 = parse_engineering_text("4X Ø20.00 +0.05/-0.02")
    assert p2.quantity == 4
    assert p2.tolerance_type == "bilateral"
    assert p2.upper_limit == pytest.approx(20.05)
    assert p2.lower_limit == pytest.approx(19.98)

    p3 = parse_engineering_text("25.0", general_tolerance=gen_mk)
    assert p3.general_tol_applied is True
    assert p3.upper_tol == pytest.approx(0.2)
    assert p3.lower_tol == pytest.approx(-0.2)

    p4 = parse_engineering_text("(25.0)", general_tolerance=gen_mk)
    assert p4.is_reference is True
    assert p4.general_tol_applied is False

    p5 = parse_engineering_text("2x45°")
    assert p5.category == "chamfer"
    assert p5.nominal == pytest.approx(2.0)

    p6 = parse_engineering_text("M8x1.25-6H")
    assert p6.category == "thread"
    assert p6.nominal == pytest.approx(8.0)
    assert p6.fit_code == "6H"

    p7 = parse_engineering_text("Ra 32 µin")
    assert p7.category == "surface_roughness"
    assert p7.unit == "µin"

    p8 = parse_engineering_text("R0,50")
    assert p8.category == "radius"
    assert p8.nominal == pytest.approx(0.5)
    assert p8.syntax_score >= 0.90

    p9 = parse_engineering_text("⌀21,5 ±0,1")
    assert p9.category == "diameter"
    assert p9.nominal == pytest.approx(21.5)
    assert p9.upper_limit == pytest.approx(21.6)
    assert p9.lower_limit == pytest.approx(21.4)
    assert p9.syntax_score >= 0.95


def test_validator_intercepts_inverted_tolerance_letter_contamination_and_outliers():
    inv = validate_single_characteristic("20 +0.02/+0.05", nominal=20.0, upper_tol=0.02, lower_tol=0.05)
    assert inv.passed is False
    assert any("tolerance_inverted" in w for w in inv.warnings)

    letter = validate_single_characteristic("2O.50 ±0.1", nominal=20.5)
    assert letter.passed is False
    assert any("ocr_letter_in_number" in w for w in letter.warnings)

    outlier = validate_single_characteristic("2500", nominal=2500.0, page_median_nominal=25.0)
    assert outlier.passed is False
    assert any("decimal_point_suspected_missing" in w for w in outlier.warnings)


def test_non_inspection_filter_and_quantity_sub_balloon_expansion():
    items = [
        {"balloon_number": "1", "is_reference": True, "is_basic": False, "parsed": {"quantity": 1}},
        {"balloon_number": "2", "is_reference": False, "is_basic": True, "parsed": {"quantity": 1}},
        {"balloon_number": "3", "is_reference": False, "is_basic": False, "parsed": {"quantity": 4}},
    ]
    filtered = filter_non_inspection_items(items, exclude_reference=True, exclude_basic=True)
    assert [i["balloon_number"] for i in filtered] == ["3"]

    expanded = expand_quantity_sub_balloons(filtered, expand_quantity=True)
    assert [i["sub_balloon"] for i in expanded] == ["3.1", "3.2", "3.3", "3.4"]
