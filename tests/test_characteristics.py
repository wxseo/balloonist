import pytest

from app.characteristics import (
    characteristics_from_gdt,
    fused_confidence,
    gdt_from_characteristics,
    normalize_note_text,
    parse_characteristic_text,
    parse_note_characteristic,
)
from app.models import GdtDimensionHit
from app.models import OcrOptions
from app.ocr_providers import PaddleOcrProvider


def parse(text: str):
    return parse_characteristic_text(
        text,
        page=1,
        bbox=[10, 20, 80, 40],
        detector_confidence=0.9,
        ocr_confidence=0.8,
        model_version="dimension-callout-v1",
    )


def test_parses_five_core_characteristic_types() -> None:
    assert parse("25").subtype == "linear"
    assert parse("Ø20").subtype == "diameter"
    assert parse("R8").subtype == "radius"

    tolerance = parse("18.3±0.03")
    assert tolerance.subtype == "tolerance"
    assert (tolerance.nominal, tolerance.upper, tolerance.lower) == ("18.3", "+0.03", "-0.03")

    fit = parse("20H7")
    assert fit.subtype == "fit"
    assert fit.evidence["fit_class"] == "H7"

    asymmetric = parse("20+0.02-0.01")
    assert (asymmetric.upper, asymmetric.lower) == ("+0.02", "-0.01")

    zero_lower = parse("20+0.02/0")
    assert (zero_lower.upper, zero_lower.lower) == ("+0.02", "0")


def test_normalizes_symbols_and_marks_low_confidence_for_review() -> None:
    item = parse_characteristic_text(
        " Φ 12，5 ",
        page=2,
        bbox=[1, 2, 3, 4],
        detector_confidence=0.4,
        ocr_confidence=0.4,
    )

    assert item.normalized_text == "⌀12.5"
    assert item.review_status is None
    assert fused_confidence(0.9, 0.8, parsed=True) == 0.865


def test_characteristic_and_legacy_hit_round_trip_preserves_model_metadata() -> None:
    item = parse("20H7")
    item.bubble_number = 3

    hit = gdt_from_characteristics([item])[0]
    restored = characteristics_from_gdt([hit])[0]

    assert hit.properties["characteristic_id"] == item.id
    assert hit.properties["model_version"] == "dimension-callout-v1"
    assert restored.id == item.id
    assert restored.subtype == "fit"
    assert restored.polygon == item.polygon


@pytest.mark.parametrize(
    ("score", "expected"),
    [("", None), ("  ", None), (None, None), ("unknown", None), ("NaN", None), (0, 0.0), ("0.81234567", 0.81234567)],
)
def test_legacy_hit_preserves_only_numeric_confidence_scores(score, expected) -> None:
    hit = GdtDimensionHit(
        bubble_number=29,
        page=1,
        text="3 X12.5",
        category="linear",
        source_text="3 X12.5",
        properties={
            "detector_confidence": score,
            "ocr_confidence": score,
            "confidence": score,
            "review_status": "confirmed",
        },
    )

    item = characteristics_from_gdt([hit])[0]

    assert (item.detector_confidence, item.ocr_confidence, item.confidence) == (expected, expected, expected)
    assert item.review_status == "confirmed"


def test_old_manual_hit_becomes_confirmed_characteristic() -> None:
    hit = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="R5",
        category="radius",
        bbox=[1, 2, 3, 4],
        source_text="R5",
        manual=True,
    )

    item = characteristics_from_gdt([hit])[0]

    assert item.source == "manual"
    assert item.review_status == "confirmed"


def test_note_characteristic_round_trip_preserves_type_and_line_evidence() -> None:
    item = parse_note_characteristic(
        "1. REMOVE ALL BURRS",
        page=1,
        bbox=[10, 20, 100, 40],
        detector_confidence=0.95,
        ocr_confidence=0.9,
        model_version="eng-drawing-ukrvj/2",
        evidence={"ocr_lines": [{"page": 1, "text": "1. REMOVE ALL BURRS", "bbox": [10, 20, 100, 40]}]},
    )
    item.bubble_number = 4

    hit = gdt_from_characteristics([item])[0]
    restored = characteristics_from_gdt([hit])[0]

    assert item.type == "note"
    assert item.subtype == "process_note"
    assert hit.annotation_type == "note"
    assert hit.category == "process_note"
    assert hit.properties["ocr_lines"][0]["text"] == "1. REMOVE ALL BURRS"
    assert restored.type == "note"
    assert restored.subtype == "process_note"
    assert restored.nominal is None
    assert normalize_note_text("  A   B\n C ") == "A B\nC"


def test_uncategorized_note_is_kept_for_review_and_heading_is_ignored() -> None:
    item = parse_note_characteristic(
        "HANDLE WITH CARE",
        page=1,
        bbox=[1, 2, 100, 20],
        detector_confidence=0.95,
        ocr_confidence=0.95,
    )

    assert item.type == "note"
    assert item.subtype == "other"
    assert item.review_status is None
    assert parse_note_characteristic("NOTES:", page=1, bbox=[1, 2, 3, 4]) is None


def test_out_of_scope_legacy_hit_stays_only_in_legacy_api() -> None:
    hit = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="Ra 3.2",
        category="roughness",
        bbox=[1, 2, 3, 4],
        source_text="Ra 3.2",
    )

    geometric = GdtDimensionHit(
        bubble_number=2,
        page=1,
        text="⌖ ⌀0.1 A",
        category="geometric_tolerance",
        bbox=[5, 6, 7, 8],
        source_text="⌖ ⌀0.1 A",
    )

    assert characteristics_from_gdt([hit, geometric]) == []


def test_region_ocr_can_explicitly_select_ppocr_server_models() -> None:
    kwargs = PaddleOcrProvider._model_kwargs(
        OcrOptions(provider="local_paddle", ocr_version="PP-OCRv5", device="cpu", model_profile="server")
    )

    assert kwargs["text_detection_model_name"] == "PP-OCRv5_server_det"
    assert kwargs["text_recognition_model_name"] == "PP-OCRv5_server_rec"
