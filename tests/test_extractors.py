import pytest

from app.extractors import candidate_to_hit, extract_dimensions, extract_gdt_candidates, extract_gdt_dimensions, extract_tolerances
from app.gdt_symbols import load_gdt_symbols
from app.models import SegmentationRegion, TextBox


def box(text: str) -> TextBox:
    return TextBox(page=1, text=text, confidence=0.98, bbox=[0, 0, 100, 20])


def positioned_box(text: str, bbox: list[float]) -> TextBox:
    return TextBox(page=1, text=text, confidence=0.98, bbox=bbox)


def test_extract_dimensions() -> None:
    hits = extract_dimensions([box("孔 Φ12.5 深 8mm, R3, 45°")])

    assert [hit.text for hit in hits] == ["Φ12.5", "R3", "45°", "8mm"]
    assert hits[0].value == "12.5"


def test_extracts_high_confidence_plain_number_from_body_as_linear_candidate() -> None:
    hits = extract_gdt_dimensions(
        [TextBox(page=1, text="12", confidence=0.91, bbox=[20, 30, 38, 42], block="body")]
    )

    assert [(hit.text, hit.category, hit.annotation_type) for hit in hits] == [
        ("12", "linear", "linear")
    ]


@pytest.mark.parametrize("block", ["header", "title_block", "metadata"])
def test_does_not_promote_plain_number_outside_body(block: str) -> None:
    hits = extract_gdt_dimensions(
        [TextBox(page=1, text="12", confidence=0.91, bbox=[20, 30, 38, 42], block=block)]
    )

    assert hits == []


def test_does_not_promote_low_confidence_plain_number() -> None:
    hits = extract_gdt_dimensions(
        [TextBox(page=1, text="12", confidence=0.59, bbox=[20, 30, 38, 42], block="body")]
    )

    assert hits == []


def test_promotes_plain_number_near_upper_edge_of_title_block() -> None:
    hits = extract_gdt_dimensions(
        [
            TextBox(page=1, text="35", confidence=0.99, bbox=[70, 74, 82, 82], block="title_block"),
            TextBox(page=1, text="Drawing", confidence=0.99, bbox=[70, 92, 100, 100], block="title_block"),
        ]
    )

    assert [(hit.text, hit.category) for hit in hits] == [("35", "linear")]


def test_does_not_promote_plain_number_deep_inside_title_block() -> None:
    hits = extract_gdt_dimensions(
        [
            TextBox(page=1, text="35", confidence=0.99, bbox=[70, 86, 82, 94], block="title_block"),
            TextBox(page=1, text="Drawing", confidence=0.99, bbox=[70, 92, 100, 100], block="title_block"),
        ]
    )

    assert hits == []


def test_extract_plus_minus_tolerance() -> None:
    hits = extract_tolerances([box("12.5±0.02")])

    assert len(hits) == 1
    assert hits[0].kind == "±"
    assert hits[0].nominal == "12.5"
    assert hits[0].upper == "0.02"


def test_recovers_omitted_diameter_prefix_from_tight_ocr_bbox() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("7±0.2", [254, 95, 289, 107]),
            positioned_box("7±0.2", [644, 93, 691, 107]),
            positioned_box("7±0.2", [970, 136, 1018, 150]),
        ]
    )

    assert [(hit.text, hit.category) for hit in hits] == [
        ("7±0.2", "linear_tolerance"),
        ("Φ7±0.2", "diameter_tolerance"),
        ("Φ7±0.2", "diameter_tolerance"),
    ]


def test_preserves_common_diameter_and_radius_prefixes_with_tolerance() -> None:
    cases = (
        ("Φ7±0.2", "Φ7±0.2", "diameter_tolerance"),
        ("φ7±0.2", "φ7±0.2", "diameter_tolerance"),
        ("Ø7±0.2", "Ø7±0.2", "diameter_tolerance"),
        ("⌀7±0.2", "⌀7±0.2", "diameter_tolerance"),
        ("R1.28±0.03", "R1.28±0.03", "radius_tolerance"),
    )

    for source, expected_text, expected_category in cases:
        hits = extract_gdt_dimensions([box(source)])
        assert len(hits) == 1
        hit = hits[0]
        assert hit.text == expected_text
        assert hit.category == expected_category


def test_recovers_pdf_diameter_alias_and_stacked_zero_tolerance() -> None:
    hits = extract_gdt_dimensions(
        [
            box("O 95.25 0-0.127"),
            box("O 85.09 ±0.076"),
            box("O 69.85 ±0.127"),
        ]
    )

    assert sorted(
        (hit.text, hit.category, hit.nominal, hit.upper, hit.lower) for hit in hits
    ) == sorted(
        [
            ("Φ95.25 +0/-0.127", "diameter_tolerance", "95.25", "0", "-0.127"),
            ("Φ85.09 ±0.076", "diameter_tolerance", "85.09", "0.076", "-0.076"),
            ("Φ69.85 ±0.127", "diameter_tolerance", "69.85", "0.127", "-0.127"),
        ]
    )


def test_merges_vertical_diameter_with_stacked_positive_deviations() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("+0.045", [1396, 1749, 1422, 1820]),
            positioned_box("018.31+0.035", [1415, 1748, 1450, 1916]),
        ]
    )

    assert len(hits) == 1
    hit = hits[0]
    assert hit.text == "⌀18.31 +0.045/+0.035"
    assert hit.category == "diameter_tolerance"
    assert hit.nominal == "18.31"
    assert hit.upper == "0.045"
    assert hit.lower == "0.035"
    assert hit.bbox == [1396, 1748, 1450, 1916]


def test_does_not_merge_horizontal_text_as_vertical_stacked_deviation() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("+0.045", [100, 10, 160, 30]),
            positioned_box("018.31+0.035", [100, 32, 240, 52]),
        ]
    )

    assert not any(hit.text == "⌀18.31 +0.045/+0.035" for hit in hits)


def test_merges_vertical_linear_dimension_with_two_positive_deviations() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("+0.02", [4271, 1606, 4300, 1666]),
            positioned_box("4+01", [4292, 1622, 4329, 1687]),
        ]
    )

    assert len(hits) == 1
    assert hits[0].text == "4 +0.02/+0.1"
    assert hits[0].category == "limit_dimension"
    assert hits[0].nominal == "4"
    assert hits[0].upper == "+0.02"
    assert hits[0].lower == "+0.1"


def test_extract_angle_with_plus_minus_tolerance() -> None:
    candidates = [candidate for candidate in extract_gdt_candidates([box("60°±0.25")]) if candidate.status == "selected"]

    assert len(candidates) == 1
    assert candidates[0].text == "60°±0.25°"
    assert candidates[0].category == "angle_tolerance"
    assert candidates[0].nominal == "60"
    assert candidates[0].upper == "0.25"
    assert candidates[0].lower == "-0.25"
    assert candidates[0].unit == "deg"


def test_counted_standard_angle_restores_ocr_omitted_degree_and_quantity() -> None:
    hits = extract_gdt_dimensions([box("2×45")])

    assert len(hits) == 1
    assert hits[0].text == "2×45°"
    assert hits[0].category == "angle"
    assert hits[0].quantity == 2
    assert hits[0].nominal == "45"
    assert hits[0].unit == "deg"


def test_counted_explicit_angle_does_not_create_duplicate_candidate() -> None:
    hits = extract_gdt_dimensions([box("2×45°")])

    assert len(hits) == 1
    assert hits[0].text == "2×45°"
    assert hits[0].quantity == 2


def test_counted_nonstandard_value_remains_linear_dimension() -> None:
    hits = extract_gdt_dimensions([box("3×12.5")])

    assert len(hits) == 1
    assert hits[0].text == "3×12.5"
    assert hits[0].category == "linear"
    assert hits[0].quantity == 3
    assert hits[0].unit is None


def test_count_prefix_populates_quantity_for_each_multiplication_symbol() -> None:
    cases = (("2×1", 2, "1"), ("3X12.5", 3, "12.5"), ("4x8", 4, "8"))

    for text, quantity, nominal in cases:
        hit = extract_gdt_dimensions([box(text)])[0]
        assert hit.quantity == quantity
        assert hit.nominal == nominal


def test_counted_dimension_restores_ocr_omitted_plus_minus() -> None:
    hits = extract_gdt_dimensions([box("2X80.2")])

    assert len(hits) == 1
    assert hits[0].text == "2×8±0.2"
    assert hits[0].category == "linear_tolerance"
    assert hits[0].quantity == 2
    assert hits[0].nominal == "8"
    assert hits[0].upper == "0.2"
    assert hits[0].lower == "-0.2"


def test_counted_decimal_without_omitted_tolerance_pattern_stays_nominal() -> None:
    hit = extract_gdt_dimensions([box("2X8.2")])[0]

    assert hit.text == "2X8.2"
    assert hit.quantity == 2
    assert hit.nominal == "8.2"
    assert hit.upper is None


def test_angle_tolerance_restores_trailing_degree_symbol_when_ocr_omits_it() -> None:
    hit = extract_gdt_dimensions([box("60°±0.25")])[0]

    assert hit.text == "60°±0.25°"
    assert hit.source_text == "60°±0.25"


def test_complete_angle_tolerance_is_one_annotation() -> None:
    hits = extract_gdt_dimensions([box("10°±1°")])

    assert len(hits) == 1
    assert hits[0].text == "10°±1°"
    assert hits[0].category == "angle_tolerance"
    assert hits[0].nominal == "10"
    assert hits[0].upper == "1"
    assert hits[0].lower == "-1"
    assert hits[0].unit == "deg"


def test_extract_fit_and_geometric_tolerance() -> None:
    hits = extract_tolerances([box("轴承位 H7 平面度 0.03")])

    assert {hit.kind for hit in hits} == {"fit", "geometric"}


def test_extracts_nominal_dimension_from_fit_combination() -> None:
    hits = extract_gdt_dimensions([box("57,65 (H11)"), box("90H8")])

    assert {(hit.text, hit.category, hit.nominal, hit.properties.get("fit_type")) for hit in hits} == {
        ("57,65H11", "linear", "57.65", "H11"),
        ("90H8", "linear", "90", "H8"),
    }


def test_recovers_diameter_in_fit_callouts() -> None:
    hits = extract_gdt_dimensions([box("038H12"), box("2x8.80H8")])

    assert {(hit.text, hit.category, hit.quantity, hit.nominal) for hit in hits} == {
        ("Φ38H12", "diameter", None, "38"),
        ("2×Φ8.80H8", "diameter", 2, "8.80"),
    }


def test_extracts_fit_tolerance_attached_to_nominal_dimension() -> None:
    hits = extract_tolerances([box("90H8")])

    assert [(hit.text, hit.kind, hit.nominal) for hit in hits] == [("H8", "fit", "90")]


def test_does_not_split_vertical_fit_combination_without_reading_direction() -> None:
    item = positioned_box("090(m7)", [100, 100, 120, 180])

    assert not any(hit.category == "linear" for hit in extract_gdt_dimensions([item]))
    assert [(hit.text, hit.kind) for hit in extract_tolerances([item])] == [("m7", "fit")]


def test_extracts_surface_roughness_callout_with_symbol_area() -> None:
    hit = extract_gdt_dimensions([positioned_box("Ra3.2", [100, 100, 130, 120])])[0]

    assert hit.text == "Ra 3.2"
    assert hit.category == "surface_roughness"
    assert hit.properties == {"roughness_parameter": "Ra", "roughness_unit": "µm"}
    assert hit.bbox[0] < 100


def test_extracts_counted_metric_thread_without_consuming_roughness() -> None:
    hits = extract_gdt_dimensions([box("4xM10-6H10/Ra12.3")])

    thread = next(hit for hit in hits if hit.category == "thread")
    roughness = next(hit for hit in hits if hit.category == "surface_roughness")
    assert thread.text == "4xM10-6H10"
    assert thread.quantity == 4
    assert thread.nominal == "10"
    assert thread.properties == {"thread_type": "M", "thread_tolerance": "6H", "hole_depth": "10"}
    assert roughness.nominal == "12.3"


def test_extract_gdt_dimensions_filters_coordinates() -> None:
    hits = extract_gdt_dimensions(
        [
            box("X-460.53 Y-623.74 Z-601.52"),
            box("7±0.2"),
            box("2X8 ±0.2"),
            box("0.5 A B"),
        ]
    )

    assert [hit.bubble_number for hit in hits] == [1, 2, 3]
    assert {hit.text for hit in hits} == {"7±0.2", "2X8 ±0.2", "0.5 A B"}
    assert {hit.category for hit in hits} == {"linear_tolerance", "geometric_tolerance"}


def test_extract_geometric_frame_ocr_variants() -> None:
    hits = extract_gdt_dimensions(
        [
            box("①0.3MA"),
            box(".200AC"),
            box(".010@AC"),
            box("1MABC"),
            box("SECTIONA-A"),
        ]
    )

    assert {hit.text for hit in hits} == {".200AC", ".010@AC", "1MABC"}
    assert {hit.text: hit.category for hit in hits} == {
        ".200AC": "geometric_tolerance",
        ".010@AC": "position",
        "1MABC": "geometric_tolerance",
    }


def test_extract_standard_gdt_symbols_from_config() -> None:
    hits = extract_gdt_dimensions(
        [
            box("⌖0.03ABC"),
            box("⟂0.02A"),
            box("⏥0.01"),
            box("∥0.05A"),
        ]
    )

    assert {hit.text for hit in hits} == {"⌖0.03ABC", "⟂0.02A", "⏥0.01", "∥0.05A"}
    assert {hit.text: hit.category for hit in hits} == {
        "⌖0.03ABC": "position",
        "⟂0.02A": "perpendicularity",
        "⏥0.01": "flatness",
        "∥0.05A": "parallelism",
    }
    assert {hit.gdt_symbol for hit in hits} == {"⌖", "⟂", "⏥", "∥"}


def test_every_configured_control_symbol_maps_to_its_tolerance_category() -> None:
    for definition in load_gdt_symbols():
        if definition.kind != "control":
            continue
        symbol = definition.symbols[0]
        hits = extract_gdt_dimensions([box(f"{symbol}0.02A")])

        assert any(
            hit.category == definition.key and hit.gdt_symbol == symbol
            for hit in hits
        ), definition.key


def test_parallelism_slash_ocr_alias_is_restored() -> None:
    hits = extract_gdt_dimensions([positioned_box("/.100A", [397, 115, 436, 129])])

    assert len(hits) == 1
    assert hits[0].text == "∥.100A"
    assert hits[0].category == "parallelism"
    assert hits[0].gdt_symbol == "∥"
    assert hits[0].nominal == "0.100"
    assert hits[0].datums == "A"


def test_stacked_parallelism_omitted_symbol_is_restored() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box(".020", [414, 216, 429, 224]),
            positioned_box("050A", [412, 228, 433, 237]),
        ]
    )

    parallelism = next(hit for hit in hits if hit.source_text == "050A")
    assert parallelism.text == "∥050A"
    assert parallelism.category == "parallelism"
    assert parallelism.gdt_symbol == "∥"
    assert parallelism.nominal == "0.050"
    assert parallelism.datums == "A"


def test_stacked_parallelism_rule_does_not_use_large_dimension_as_evidence() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("31.600", [280, 129, 316, 140]),
            positioned_box(".100B", [280, 140, 321, 154]),
        ]
    )

    lower = next(hit for hit in hits if hit.source_text == ".100B")
    assert lower.gdt_symbol is None
    assert not lower.text.startswith("∥")


def test_extract_position_frame_merges_detached_symbol_cell() -> None:
    hits = extract_gdt_dimensions(
        [positioned_box("0.5MAB", [268, 113, 340, 128])],
        segmentation_regions_by_page={
            1: [SegmentationRegion(kind="dimension_box", bbox=[252, 116, 264, 128])]
        },
    )

    assert len(hits) == 1
    assert hits[0].text == "⌖|0.5Ⓜ|A|B|"
    assert hits[0].category == "position"
    assert hits[0].gdt_symbol == "⌖"
    assert hits[0].modifier == "Ⓜ"
    assert hits[0].datums == "A B"
    assert hits[0].bbox == [252, 113, 340, 128]


def test_extract_position_frame_restores_single_datum_diameter_zone_and_mmc() -> None:
    hits = extract_gdt_dimensions(
        [positioned_box("0.3A", [618, 111, 700, 125])],
        segmentation_regions_by_page={
            1: [SegmentationRegion(kind="dimension_box", bbox=[616, 112, 634, 129])]
        },
    )

    assert len(hits) == 1
    assert hits[0].text == "⌖|⌀0.3Ⓜ|A|"
    assert hits[0].category == "position"
    assert hits[0].annotation_type == "geometric_tolerance"
    assert hits[0].gdt_symbol == "⌖"
    assert hits[0].modifier == "Ⓜ"
    assert hits[0].datums == "A"
    assert hits[0].bbox == [616, 111, 700, 129]


def test_narrow_single_datum_frame_does_not_invent_diameter_zone_or_mmc() -> None:
    hits = extract_gdt_dimensions(
        [positioned_box("0.3A", [640, 111, 682, 125])],
        segmentation_regions_by_page={
            1: [SegmentationRegion(kind="dimension_box", bbox=[622, 111, 638, 126])]
        },
    )

    assert len(hits) == 1
    assert hits[0].text == "0.3A"
    assert hits[0].category == "geometric_tolerance"


def test_extract_position_frame_normalizes_diamond_ocr_alias() -> None:
    hits = extract_gdt_dimensions([positioned_box("◆0.5MAB", [248, 113, 340, 128])])

    assert len(hits) == 1
    assert hits[0].text == "⌖|0.5Ⓜ|A|B|"
    assert hits[0].bbox == [248, 113, 340, 128]


def test_extract_geometric_frame_does_not_infer_position_without_adjacent_cell() -> None:
    hits = extract_gdt_dimensions([positioned_box("0.5MAB", [268, 113, 340, 128])])

    assert len(hits) == 1
    assert hits[0].text == "0.5MAB"
    assert hits[0].category == "geometric_tolerance"


def test_candidate_angle_is_preserved_in_final_hit() -> None:
    candidate = extract_gdt_candidates([box("7.95±0.04")])[0]
    candidate.angle = -60

    assert candidate_to_hit(candidate).angle == -60


def test_extract_position_frame_restores_mmc_misread_as_zero() -> None:
    hits = extract_gdt_dimensions(
        [positioned_box("10ABC", [310, 528, 398, 544])],
        segmentation_regions_by_page={
            1: [SegmentationRegion(kind="dimension_box", bbox=[310, 529, 327, 546])]
        },
    )

    assert len(hits) == 1
    assert hits[0].text == "⌖|1Ⓜ|A|B|C|"
    assert hits[0].bbox == [310, 528, 398, 546]


def test_extract_position_frame_restores_omitted_mmc() -> None:
    hits = extract_gdt_dimensions(
        [positioned_box("1ABC", [738, 522, 826, 538])],
        segmentation_regions_by_page={
            1: [SegmentationRegion(kind="dimension_box", bbox=[741, 526, 753, 538])]
        },
    )

    assert len(hits) == 1
    assert hits[0].text == "⌖|1Ⓜ|A|B|C|"
    assert hits[0].bbox == [738, 522, 826, 538]


def test_extract_position_frame_restores_i_o_ocr_confusion() -> None:
    hits = extract_gdt_dimensions(
        [positioned_box("IOABC", [964, 154, 1054, 170])],
        segmentation_regions_by_page={
            1: [SegmentationRegion(kind="dimension_box", bbox=[965, 155, 982, 172])]
        },
    )

    assert len(hits) == 1
    assert hits[0].text == "⌖|1Ⓜ|A|B|C|"
    assert hits[0].category == "position"
    assert hits[0].nominal == "1"
    assert hits[0].modifier == "Ⓜ"
    assert hits[0].datums == "A B C"
    assert hits[0].bbox == [964, 154, 1054, 172]


@pytest.mark.parametrize("datum_chain", ["A-B", "A-B-C", "C-E-D-F"])
def test_extract_line_profile_with_common_datum_chain(datum_chain: str) -> None:
    hits = extract_gdt_dimensions([positioned_box(f"⌒0.03{datum_chain}", [100, 100, 260, 120])])

    assert len(hits) == 1
    assert hits[0].category == "profile_line"
    assert hits[0].annotation_type == "geometric_tolerance"
    assert hits[0].gdt_symbol == "⌒"
    assert hits[0].nominal == "0.03"
    assert hits[0].datums == datum_chain


def test_extracts_every_configured_gdt_control_symbol() -> None:
    for definition in load_gdt_symbols():
        if definition.kind != "control":
            continue
        symbol = definition.symbols[0]
        hits = extract_gdt_dimensions([positioned_box(f"{symbol}0.03A", [100, 100, 260, 120])])

        assert len(hits) == 1, definition.key
        assert hits[0].category == definition.key
        assert hits[0].gdt_symbol == symbol


def test_circled_bubble_numbers_are_not_gdt_symbol_hints() -> None:
    hits = extract_gdt_dimensions([box("①0.3MA"), box("② 12"), box("③")])

    assert not any(hit.text.startswith(("①", "②", "③")) for hit in hits)


def test_gdt_symbol_config_does_not_treat_thread_size_as_geometric_frame() -> None:
    hits = extract_gdt_dimensions([box("M10")])

    assert [(hit.text, hit.category, hit.nominal) for hit in hits] == [("M10", "thread", "10")]


def test_extract_geometric_frame_decimal_and_datum_confusions() -> None:
    hits = extract_gdt_dimensions(
        [
            box("200AC"),
            box("100A"),
            box("010@AC"),
            box(".1008"),
        ]
    )

    assert {hit.text for hit in hits} == {"200AC", "100A", "010@AC", ".1008"}
    assert {hit.nominal for hit in hits} == {"0.200", "0.100", "0.010"}


def test_extract_detached_diameter_symbol_with_adjacent_value() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("6Xφ", [245, 88, 267, 99]),
            positioned_box("10.500", [266, 92, 295, 102]),
            positioned_box(".200AC", [273, 101, 321, 117]),
        ]
    )

    diameter = next(hit for hit in hits if hit.category == "diameter")
    assert diameter.text == "6Xφ10.500"
    assert diameter.quantity == 6
    assert diameter.nominal == "10.500"
    assert diameter.bbox == [245, 88, 295, 102]


def test_counted_radius_and_diameter_tolerances_do_not_create_duplicate_subdimensions() -> None:
    cases = {
        "3X R5±0.2": "radius_tolerance",
        "3X Φ5±0.2": "diameter_tolerance",
        "3X 5±0.2": "linear_tolerance",
    }

    for text, expected_category in cases.items():
        hits = extract_gdt_dimensions([box(text)])

        assert len(hits) == 1
        assert hits[0].category == expected_category
        assert hits[0].quantity == 3


def test_merges_stacked_limit_values_and_thru_note_into_one_hole_feature() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("6X", [245, 90, 255, 97]),
            positioned_box("0", [258, 90, 264, 98]),
            positioned_box("10.800", [267, 86, 292, 93]),
            positioned_box("10.500", [268, 94, 292, 102]),
            positioned_box("THRU EQL SP", [296, 88, 347, 98]),
            positioned_box("⌖.200AC", [275, 102, 320, 116]),
        ]
    )

    hole = hits[0]
    assert hole.text == "6×⌀10.800/10.500 THRU EQL SP"
    assert hole.category == "hole"
    assert hole.annotation_type == "hole"
    assert hole.quantity == 6
    assert hole.nominal == "10.650"
    assert hole.upper == "0.150"
    assert hole.lower == "-0.150"
    assert hole.properties == {
        "hole_type": "plain",
        "hole_depth_type": "thru",
        "limit_upper": "10.800",
        "limit_lower": "10.500",
        "hole_note": "THRU EQL SP",
    }
    assert hole.bbox == [245, 86, 347, 102]
    assert not any(hit.text in {"10.800", "10.500"} for hit in hits)
    assert next(hit for hit in hits if hit.category == "position").bubble_number == 2


def test_recovers_omitted_diameter_symbol_before_inline_thru_note() -> None:
    hits = extract_gdt_dimensions([positioned_box("20.000THRU", [52, 325, 111, 335])])

    assert len(hits) == 1
    assert hits[0].text == "⌀20.000 THRU"
    assert hits[0].category == "hole"
    assert hits[0].annotation_type == "hole"
    assert hits[0].nominal == "20.000"
    assert hits[0].unit == "mm"
    assert hits[0].properties == {
        "hole_type": "plain",
        "hole_depth_type": "thru",
        "hole_note": "THRU",
    }


def test_does_not_merge_a_distant_thru_note_with_stacked_values() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("6X", [245, 190, 255, 197]),
            positioned_box("0", [258, 190, 264, 198]),
            positioned_box("10.800", [267, 186, 292, 193]),
            positioned_box("10.500", [268, 194, 292, 202]),
            positioned_box("THRU EQL SP", [296, 88, 347, 98]),
        ]
    )

    assert not any(hit.category == "hole" for hit in hits)


def test_gdt_bubble_numbers_order_rows_top_to_bottom_left_to_right() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("8±0.2", [200, 100, 250, 116]),
            positioned_box("7±0.2", [40, 106, 90, 122]),
            positioned_box("6±0.2", [60, 180, 110, 196]),
        ]
    )

    assert [(hit.bubble_number, hit.text) for hit in hits] == [
        (1, "7±0.2"),
        (2, "8±0.2"),
        (3, "6±0.2"),
    ]


def test_extract_plain_precision_dimensions_and_infer_diameter() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("31.600", [280, 129, 316, 140]),
            positioned_box(".100B", [280, 140, 321, 154]),
            positioned_box("44.4509.400", [43, 336, 112, 347]),
            positioned_box("6Xφ", [245, 88, 267, 99]),
            positioned_box("10.500", [266, 92, 295, 102]),
        ]
    )

    assert any(hit.text == "31.600" and hit.category == "diameter" for hit in hits)
    assert any(hit.text == "44.450" and hit.category == "linear" for hit in hits)
    assert any(hit.text == "9.400" and hit.category == "linear" for hit in hits)
    assert any(hit.text == "6Xφ10.500" and hit.category == "diameter" and hit.quantity == 6 for hit in hits)
    assert not any(hit.text == "10.500" and hit.category == "linear" for hit in hits)


def test_extracts_numbered_engineering_notes_anchored_by_notes_header() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("4. UNSPECIFIED TOLERANCES ARE 0.5", [44, 474, 196, 483]),
            positioned_box("3. ROUNDS AND FILLETS ARE R4 UNLESS OTHERWISE STATED", [43, 484, 291, 494]),
            positioned_box("2. UNLESS OTHERWISE STATED, ALL DIMENSIONS ARE IN MILLIMETERS", [43, 494, 329, 504]),
            positioned_box("1. INTERPRET DRAWING IAW ASME Y14.5-2009", [44, 505, 237, 515]),
            positioned_box("NOTES:", [45, 515, 75, 525]),
            positioned_box("84.000", [80, 383, 114, 392]),
        ]
    )
    notes = [hit for hit in hits if hit.annotation_type == "note"]

    assert [hit.text for hit in notes] == [
        "4. UNSPECIFIED TOLERANCES ARE 0.5",
        "3. ROUNDS AND FILLETS ARE R4 UNLESS OTHERWISE STATED",
        "2. UNLESS OTHERWISE STATED, ALL DIMENSIONS ARE IN MILLIMETERS",
        "1. INTERPRET DRAWING IAW ASME Y14.5-2009",
    ]
    assert all(hit.category == "process_note" for hit in notes)
    assert all(hit.nominal == hit.text for hit in notes)
    assert any(hit.text == "84.000" and hit.category == "linear" for hit in hits)


def test_does_not_promote_isolated_numbered_text_to_engineering_note() -> None:
    hits = extract_gdt_dimensions([positioned_box("1. INTERPRET DRAWING IAW ASME Y14.5-2009", [44, 505, 237, 515])])

    assert not any(hit.annotation_type == "note" for hit in hits)


def test_does_not_use_title_block_notes_label_as_engineering_note_anchor() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("1. HEAT TREAT", [44, 505, 120, 515]),
            TextBox(page=1, text="NOTES:", confidence=0.98, bbox=[45, 515, 75, 525], block="title_block"),
        ]
    )

    assert not any(hit.annotation_type == "note" for hit in hits)


def test_gdt_candidates_include_scores_and_reasons() -> None:
    candidates = extract_gdt_candidates([box(".200AC")])

    assert candidates[0].status == "selected"
    assert candidates[0].score >= 90
    assert candidates[0].reasons == ["匹配紧凑形位公差框"]


def test_gdt_candidates_explain_rejected_plain_precision() -> None:
    candidates = extract_gdt_candidates([box("AREA 31.600")])

    rejected = next(candidate for candidate in candidates if candidate.status == "rejected")
    assert rejected.category == "plain_precision_context_rejected"
    assert rejected.reasons




def test_geometric_frame_bbox_is_not_forced_horizontal() -> None:
    hits = extract_gdt_dimensions([positioned_box(".100AC", [100, 100, 112, 170])])

    hit = hits[0]
    width = hit.bbox[2] - hit.bbox[0]
    height = hit.bbox[3] - hit.bbox[1]
    assert hit.category == "geometric_tolerance"
    assert height > width


def test_decimal_comma_inside_symbol_tokens_keeps_fraction() -> None:
    hits = extract_gdt_dimensions([box("R10,00"), box("45,0°"), box("2xR0,15")])

    texts = {hit.text for hit in hits}
    assert "R10.00" in texts
    assert "45.0°" in texts
    assert any(hit.nominal == "0.15" and hit.text.endswith("R0.15") for hit in hits)


def test_leading_zero_or_q_misread_as_diameter_is_repaired() -> None:
    hits = extract_gdt_dimensions([box("042"), box("Q15"), box("2x04.80"), box("021,5±0,1")])

    by_nominal = {hit.nominal: hit for hit in hits}
    assert by_nominal["42"].category.startswith("diameter")
    assert by_nominal["15"].category.startswith("diameter")
    assert by_nominal["4.80"].category.startswith("diameter")
    assert by_nominal["4.80"].quantity == 2
    assert by_nominal["21.5"].category.startswith("diameter")


def test_ref_suffix_is_reference_dimension_not_gdt_frame() -> None:
    hits = extract_gdt_dimensions([box("70REF"), box("I00REF")])

    assert {hit.nominal for hit in hits} == {"70", "100"}
    assert all("geometric" not in hit.category for hit in hits)


def test_percent_sign_misread_for_degree() -> None:
    hits = extract_gdt_dimensions([box("45%")])

    assert [(hit.category, hit.nominal) for hit in hits] == [("angle", "45")]


def test_bare_metric_thread_with_pitch_and_tolerance() -> None:
    hits = extract_gdt_dimensions([box("M8x1.25-6H")])

    assert len(hits) == 1
    assert hits[0].category == "thread"
    assert hits[0].nominal == "8"
    assert hits[0].properties["thread_pitch"] == "1.25"
    assert hits[0].properties["thread_tolerance"] == "6H"


def test_merges_vertical_main_size_with_stacked_signed_deviations() -> None:
    # Vertical (rotated 90° CCW) text: deviations sit "after" the size (above it), upper on the left.
    hits = extract_gdt_dimensions(
        [
            positioned_box("+0.03", [240, 1149, 289, 1286]),
            positioned_box("-0.03", [286, 1147, 341, 1290]),
            positioned_box("35.36", [283, 1274, 340, 1423]),
        ]
    )

    assert [(hit.text, hit.nominal, hit.upper, hit.lower) for hit in hits] == [
        ("35.36 +0.03/-0.03", "35.36", "+0.03", "-0.03")
    ]


def test_merges_horizontal_size_with_stacked_plus_and_zero() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("2xΦ4.80", [1146, 2045, 1252, 2086]),
            positioned_box("+0.1", [1277, 2016, 1333, 2056]),
            positioned_box("0", [1297, 2066, 1315, 2100]),
        ]
    )

    assert len(hits) == 1
    hit = hits[0]
    assert hit.text == "2×Φ4.80 +0.1/0"
    assert hit.category == "diameter_tolerance"
    assert (hit.quantity, hit.nominal, hit.upper, hit.lower) == (2, "4.80", "+0.1", "0")


def test_merges_stacked_limit_sizes_but_not_dimension_chain() -> None:
    limit_hits = extract_gdt_dimensions(
        [
            positioned_box("16.00", [900, 1721, 960, 1799]),
            positioned_box("15.50", [965, 1721, 1020, 1799]),
        ]
    )
    chain_hits = extract_gdt_dimensions(
        [
            positioned_box("175,00", [2160, 876, 2285, 930]),
            positioned_box("160,10", [2160, 959, 2288, 1011]),
        ]
    )

    assert [(hit.text, hit.category, hit.upper, hit.lower) for hit in limit_hits] == [
        ("16.00/15.50", "limit_dimension", "16.00", "15.50")
    ]
    assert {hit.text for hit in chain_hits} == {"175.00", "160.10"}


@pytest.mark.parametrize("rotate", [False, True])
def test_ignores_perpendicular_read_of_stacked_limit_leading_digits(rotate: bool) -> None:
    boxes = [
        ("6.15", [1871, 1657, 1979, 1708]),
        ("6.00", [1874, 1706, 1980, 1756]),
        ("66", [1876, 1659, 1912, 1752]),
        ("66", [1815, 1659, 1851, 1752]),
    ]

    def make_box(text: str, bbox: list[int]) -> TextBox:
        if rotate:
            x1, y1, x2, y2 = bbox
            bbox = [y1, 3000 - x2, y2, 3000 - x1]
        return TextBox(page=1, text=text, confidence=0.98, bbox=bbox, block="body")

    items = [make_box(text, bbox) for text, bbox in boxes]
    candidates = extract_gdt_candidates(items)

    assert [(hit.text, hit.upper, hit.lower) for hit in candidates if hit.category == "limit_dimension"] == [
        ("6.15/6.00", "6.15", "6.00"),
    ]
    assert [(hit.text, hit.bbox) for hit in candidates if hit.status == "selected" and hit.category == "linear"] == [
        ("66", items[3].bbox),
    ]
    assert [hit.bbox for hit in candidates if hit.category == "stacked_limit_fragment" and hit.status == "rejected"] == [
        items[2].bbox,
    ]


def test_dedupe_drops_same_text_at_nearly_same_place() -> None:
    from app.extractors import dedupe_gdt_dimensions
    from app.models import GdtDimensionHit

    def hit(bbox: list[float]) -> GdtDimensionHit:
        return GdtDimensionHit(
            bubble_number=1, page=1, text="Φ 18.00", category="diameter", bbox=bbox, source_text="Φ 18,00"
        )

    unique = dedupe_gdt_dimensions([hit([3925, 1668, 4316, 1717]), hit([3928, 1666, 4316, 1717]), hit([100, 100, 200, 140])])

    assert len(unique) == 2


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("35.36 +0.03 -0.03", ("35.36 +0.03/-0.03", "linear_tolerance")),
        ("⌀16,5 +0,1 0", ("Φ16.5 +0.1/0", "diameter_tolerance")),
        ("2x⌀19,9 0 -0,1", ("2×Φ19.9 0/-0.1", "diameter_tolerance")),
        ("35.00 0.00 -0.20", ("35.00 0/-0.20", "linear_tolerance")),
        ("50.6 -0.02 +0.02", ("50.6 +0.02/-0.02", "linear_tolerance")),
        ("16.00 15.50", ("16.00/15.50", "limit_dimension")),
        ("25.400 25.476", ("25.476/25.400", "limit_dimension")),
        ("∅21,5±0,1", ("⌀21.5±0.1", "diameter_tolerance")),
    ],
)
def test_inline_stacked_tolerance_from_annotation_level_reading(text, expected):
    candidates = extract_gdt_candidates([TextBox(page=1, text=text, bbox=[100, 100, 300, 140], confidence=0.95)])
    assert [(c.text, c.category) for c in candidates if c.status == "selected"] == [expected]


@pytest.mark.parametrize("text", ["12 20 30", "175.00 160.10", "16.0 15.50"])
def test_inline_stack_rejects_chains_and_mismatched_limits(text):
    candidates = extract_gdt_candidates([TextBox(page=1, text=text, bbox=[100, 100, 300, 140], confidence=0.95)])
    assert not [c for c in candidates if c.status == "selected" and c.category in {"limit_dimension", "linear_tolerance"}]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("⌀38H12", ("Φ38H12", "diameter")),
        ("⌀38 H12", ("Φ38H12", "diameter")),
        ("2x⌀8,80 H8", ("2×Φ8,80H8", "diameter")),
        ("20H7", ("20H7", "linear")),
    ],
)
def test_fit_callout_keeps_diameter_and_count_without_duplicate_plain_size(text, expected):
    candidates = extract_gdt_candidates([TextBox(page=1, text=text, bbox=[0, 0, 200, 40], confidence=0.9)])
    assert [(c.text, c.category) for c in candidates if c.status == "selected"] == [expected]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("35.00 -0.20", "35.00 ?/-0.20"),
        ("384.05 +0.254", "384.05 +0.254/?"),
    ],
)
def test_inline_single_deviation_is_kept_for_review(text, expected):
    candidates = [c for c in extract_gdt_candidates([TextBox(page=1, text=text, bbox=[0, 0, 200, 40], confidence=0.9)]) if c.status == "selected"]
    assert [(c.text, c.score) for c in candidates] == [(expected, 74)]


def test_inline_single_deviation_rejects_implausible_size():
    candidates = extract_gdt_candidates([TextBox(page=1, text="12 -3", bbox=[0, 0, 200, 40], confidence=0.9)])
    assert not [c for c in candidates if c.status == "selected" and "?" in c.text]


def test_dedupe_drops_same_label_nested_inside_another_box():
    from app.extractors import dedupe_gdt_dimensions
    from app.models import GdtDimensionHit

    outer = GdtDimensionHit(page=1, bubble_number=1, text="⌀60", category="diameter", bbox=[1372, 1103, 1429, 1175], source_text="⌀60")
    inner = GdtDimensionHit(page=1, bubble_number=2, text="⌀60", category="diameter", bbox=[1387, 1117, 1415, 1150], source_text="⌀60")
    assert dedupe_gdt_dimensions([outer, inner]) == [outer]


def test_strips_ocr_arrows_dashes_and_spaced_q_diameter_aliases() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("5 ←", [10, 10, 40, 26]),
            positioned_box("25—", [10, 50, 50, 66]),
            positioned_box("20一", [10, 90, 50, 106]),
            positioned_box("-Q30", [10, 130, 60, 146]),
            positioned_box("Q 5", [10, 170, 50, 186]),
        ]
    )

    assert [(hit.text, hit.category) for hit in hits] == [
        ("5", "linear"),
        ("25", "linear"),
        ("20", "linear"),
        ("Φ30", "diameter"),
        ("Φ5", "diameter"),
    ]


def test_extracts_chamfer_and_bolt_circle_hole_pattern_callouts() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("4X C0.8", [10, 10, 90, 26]),
            positioned_box("10×C0,5", [10, 50, 90, 66]),
            positioned_box("4X5THRUEQSP0N60B.C.", [10, 90, 210, 106]),
            positioned_box("-4X5THRUEQSPON64B.C.", [10, 130, 210, 146]),
            positioned_box("4×⌀5 EQUALLY SPACED ON ⌀60 PCD", [10, 170, 260, 186]),
        ]
    )

    assert [(hit.text, hit.category, hit.quantity) for hit in hits] == [
        ("4×C0.8", "chamfer", 4),
        ("10×C0.5", "chamfer", 10),
        ("4X5THRUEQSP0N60B.C.", "hole", 4),
        ("4X5THRUEQSPON64B.C.", "hole", 4),
        ("4×⌀5 EQUALLY SPACED ON ⌀60 PCD", "hole", 4),
    ]


def test_strips_leading_dashes_before_chamfer_thru_and_emdash_numbers_and_extracts_height_callouts() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("—12—→", [10, 10, 60, 26]),
            positioned_box("-2XC1", [10, 50, 70, 66]),
            positioned_box("-2X C 0.8", [10, 90, 90, 106]),
            positioned_box("-50THRU", [10, 130, 90, 146]),
            positioned_box("H 6,03", [10, 170, 70, 186]),
            positioned_box("H4", [10, 210, 50, 226]),
            positioned_box("H30", [10, 250, 60, 266]),
            positioned_box("H8", [10, 290, 50, 306]),
        ]
    )

    assert [(hit.text, hit.category) for hit in hits] == [
        ("12", "linear"),
        ("2×C1", "chamfer"),
        ("2×C0.8", "chamfer"),
        ("⌀50 THRU", "hole"),
        ("H 6.03", "linear"),
        ("H 4", "linear"),
        ("H 30", "linear"),
    ]


def test_extracts_eskd_fits_rz_roughness_reference_asterisk_thickness_and_spotface() -> None:
    hits = extract_gdt_dimensions(
        [
            positioned_box("6Js9", [10, 10, 60, 28]),
            positioned_box("45H7（+0,025)", [10, 50, 32, 160]),  # vertical fit with paren tol
            positioned_box("Rz 40", [10, 180, 70, 198]),
            positioned_box("71*", [10, 220, 50, 238]),
            positioned_box("s3", [10, 260, 40, 278]),
            positioned_box("⌀10 ⌀68 SF ⊥ 1", [10, 300, 180, 318]),
        ]
    )

    assert [(hit.text, hit.category) for hit in hits] == [
        ("6Js9", "linear"),
        ("45H7(+0,025)", "linear"),
        ("Rz 40", "surface_roughness"),
        ("71*", "linear"),
        ("s3", "linear"),
        ("⌀10 ⌀68 SF ⊥ 1", "hole"),
    ]
