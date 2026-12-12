import pytest
"""Phase 2 tests: Layout white-masking + Protected Areas, oriented OBB detection, local ⌀ recovery, FCF 14-class GD&T, and VLM assistant."""

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.gdt_vision import GDT_SYMBOL_FONT_PATH, recover_local_diameter_symbols
from app.models import SegmentationRegion, TextBox
from app.segmentation import create_white_masked_work_copy, detect_frame_region
from app.vision.gdt_fcf_pipeline import classify_14_gdt_symbol, recognize_fcf_regions
from app.vision.oriented_detection import detect_tilted_text_obbs, extract_oriented_crop, normalize_reading_angle
from app.vision.vlm_assistant import extract_title_block_metadata, targeted_conflict_revisit


def test_double_frame_detects_innermost_border_and_white_masks_tables_fcf_and_protected_areas(tmp_path):
    img = np.full((800, 1200, 3), 255, dtype=np.uint8)
    # Double outer drawing frame
    cv2.rectangle(img, (20, 20), (1180, 780), (0, 0, 0), 3)
    cv2.rectangle(img, (60, 50), (1140, 750), (0, 0, 0), 3)
    # Paint dark ink inside a table, an FCF, a user Protected Area, and a clean part area
    cv2.rectangle(img, (800, 600), (1120, 740), (0, 0, 0), -1)  # table
    cv2.rectangle(img, (300, 200), (420, 240), (0, 0, 0), -1)   # fcf
    cv2.rectangle(img, (100, 500), (260, 650), (0, 0, 0), -1)   # protected area
    cv2.rectangle(img, (500, 350), (540, 370), (0, 0, 0), -1)   # valid dimension region
    src = tmp_path / "double_frame.png"
    cv2.imwrite(str(src), img)

    frame = detect_frame_region(img)
    assert frame is not None
    # Must pick the innermost border (~60, 50, 1140, 750), not outer (~20, 20)
    assert frame.bbox[0] >= 55 and frame.bbox[1] >= 45
    assert frame.bbox[2] <= 1145 and frame.bbox[3] <= 755

    regions = [
        frame,
        SegmentationRegion(kind="table", bbox=[800, 600, 1120, 740]),
        SegmentationRegion(kind="gdt_frame", bbox=[300, 200, 420, 240]),
    ]
    protected = [{"page": 1, "polygon": [[100, 500], [260, 500], [260, 650], [100, 650]]}]
    masked_path, stats = create_white_masked_work_copy(
        src, regions, tmp_path / "masked.png", protected_areas=protected
    )
    assert stats["masked_regions"] >= 2
    assert stats["protected_areas"] == 1

    masked = cv2.imread(str(masked_path))
    # Table, FCF, Protected Area, and outer border margin are white-masked
    assert tuple(masked[650, 950]) == (255, 255, 255)
    assert tuple(masked[220, 360]) == (255, 255, 255)
    assert tuple(masked[550, 180]) == (255, 255, 255)
    assert tuple(masked[20, 20]) == (255, 255, 255)
    # Clean part dimension region remains intact
    assert tuple(masked[360, 520]) == (0, 0, 0)


def test_oriented_detection_normalizes_angle_and_detects_tilted_callout(tmp_path):
    angle, w, h = normalize_reading_angle(135.0, 20.0, 80.0)
    assert -90.0 <= angle < 90.0
    assert w == 80.0 and h == 20.0

    # Render a 35-degree tilted dimension text onto white canvas
    canvas = Image.new("RGB", (600, 400), "white")
    txt_layer = Image.new("RGBA", (220, 60), (255, 255, 255, 0))
    draw = ImageDraw.Draw(txt_layer)
    draw.rectangle((10, 18, 40, 42), fill=(0, 0, 0, 255))
    draw.rectangle((50, 18, 80, 42), fill=(0, 0, 0, 255))
    draw.rectangle((90, 18, 120, 42), fill=(0, 0, 0, 255))
    draw.rectangle((130, 18, 160, 42), fill=(0, 0, 0, 255))
    rotated = txt_layer.rotate(35, expand=True, fillcolor=(255, 255, 255, 0))
    canvas.paste(rotated, (180, 100), rotated)
    path = tmp_path / "tilted.png"
    canvas.save(path)

    obbs = detect_tilted_text_obbs(path, min_tilt_deg=15.0)
    assert len(obbs) >= 1
    assert 20.0 <= abs(obbs[0].angle_deg) <= 50.0
    crop = extract_oriented_crop(cv2.imread(str(path)), obbs[0])
    assert crop.width > crop.height


def test_local_left_perimeter_diameter_symbol_recovery(tmp_path):
    from app.gdt_symbols import load_gdt_symbols
    diam_glyph = next(s.font_glyph for s in load_gdt_symbols() if s.key == "diameter_symbol")
    # Render a Y14.5 diameter glyph immediately to the left of a horizontal numeric box
    img = Image.new("L", (400, 120), 255)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 44)
    draw.text((80, 32), diam_glyph, font=font, fill=0)
    draw.text((132, 42), "25.00", fill=0)
    page_path = tmp_path / "diam.png"
    img.convert("RGB").save(page_path)

    boxes = [TextBox(page=1, text="25.00", confidence=0.95, bbox=[124.0, 36.0, 220.0, 82.0])]
    recovered = recover_local_diameter_symbols(boxes, {1: page_path}, distance_threshold=0.09)
    assert recovered[0].text == "⌀25.00"
    assert recovered[0].bbox[0] < 124.0


@pytest.mark.parametrize("has_symbol", [False, True])
def test_counted_tilted_dimension_recovers_only_a_visible_diameter_symbol(tmp_path, has_symbol):
    from app.gdt_symbols import load_gdt_symbols

    glyph = next(symbol.font_glyph for symbol in load_gdt_symbols() if symbol.key == "diameter_symbol")
    font = ImageFont.load_default(size=42)
    symbol_font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 47)
    image = Image.new("L", (460, 460), 255)
    draw = ImageDraw.Draw(image)
    draw.text((70, 175), "4x", font=font, fill=0)
    if has_symbol:
        draw.text((130, 165), glyph, font=symbol_font, fill=0)
    value = "6.60" if has_symbol else "8.60"
    draw.text((177 if has_symbol else 130, 175), f"{value} -0.10", font=font, fill=0)
    draw.line((63, 224, 388, 224), fill=0, width=3)

    transform = cv2.getRotationMatrix2D((230, 230), 45, 1)
    rotated = cv2.warpAffine(np.asarray(image), transform, image.size, borderValue=255)
    corners = cv2.transform(
        np.array([[[62.0, 161.0], [389.0, 161.0], [389.0, 227.0], [62.0, 227.0]]]),
        transform,
    )[0]
    bbox = [*corners.min(axis=0), *corners.max(axis=0)]
    page = tmp_path / "counted-tilted.png"
    cv2.imwrite(str(page), rotated)
    item = TextBox(page=1, text=f"4x  {value} -0.10", bbox=bbox)

    recovered = recover_local_diameter_symbols([item], {1: page})

    assert recovered[0].text == f"4x  {'⌀' if has_symbol else ''}{value} -0.10"
    assert recovered[0].bbox == item.bbox


def test_fcf_14_class_gdt_symbol_classifier_and_cell_pipeline(tmp_path):
    from app.gdt_symbols import load_gdt_symbols
    flat_glyph = next(s.font_glyph for s in load_gdt_symbols() if s.key == "flatness")
    # Render a clean 3-cell FCF box: [ ⏥ | 0.05 | A ] with unclipped symbol padding
    img = Image.new("RGB", (360, 110), "white")
    draw = ImageDraw.Draw(img)
    draw.rectangle((20, 20, 290, 82), outline="black", width=2)
    draw.line((94, 20, 94, 82), fill="black", width=2)
    draw.line((210, 20, 210, 82), fill="black", width=2)
    gdt_font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 34)
    draw.text((34, 30), flat_glyph, font=gdt_font, fill="black")
    draw.text((112, 42), "0.05", fill="black")
    draw.text((240, 42), "A", fill="black")
    img_path = tmp_path / "fcf.png"
    img.save(img_path)

    # Verify direct 14-class symbol classification
    cell0 = np.asarray(img.crop((24, 24, 90, 78)).convert("L"))
    _, cell0_bin = cv2.threshold(cell0, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cls = classify_14_gdt_symbol(cell0_bin)
    assert cls.symbol == "⏥"
    assert cls.category == "flatness"
    assert cls.confidence >= 0.70

    # Verify end-to-end FCF region pipeline
    regions = [SegmentationRegion(kind="gdt_frame", bbox=[20, 20, 290, 82])]
    hits = recognize_fcf_regions(img_path, regions, page=1, provider_name="rapidocr")
    assert len(hits) == 1
    assert hits[0].gdt_symbol == "⏥"
    assert hits[0].properties["source_route"] == "fcf_cell_track"


def test_normalize_fcf_tolerance_cell_preserves_plain_decimals_and_fixes_diameter_misreads():
    from app.vision.gdt_fcf_pipeline import _normalize_fcf_tolerance_cell

    assert _normalize_fcf_tolerance_cell("0.5") == "0.5"
    assert _normalize_fcf_tolerance_cell("0,2") == "0,2"
    assert _normalize_fcf_tolerance_cell("0.05") == "0.05"
    assert _normalize_fcf_tolerance_cell("Q0.2") == "⌀0.2"
    assert _normalize_fcf_tolerance_cell("O 0.5") == "⌀0.5"
    assert _normalize_fcf_tolerance_cell("&0,2") == "⌀0,2"
    assert _normalize_fcf_tolerance_cell("00.2") == "⌀0.2"
    assert _normalize_fcf_tolerance_cell("∅0.1") == "⌀0.1"


def test_vlm_assistant_title_block_and_conflict_revisit(tmp_path):
    page_path = tmp_path / "drawing.png"
    Image.new("RGB", (800, 600), "white").save(page_path)

    def mock_title_transport(url, payload, headers, timeout):
        assert url.endswith("/chat/completions")
        return json.dumps(
            {
                "material": "SUS304",
                "general_tolerance_standard": "ISO 2768-mK",
                "part_number": "P-9001",
                "part_name": "End Plate",
                "revision": "B",
                "surface_finish": "Ra 1.6",
            }
        )

    meta = extract_title_block_metadata(page_path, [440, 420, 790, 590], transport=mock_title_transport)
    assert meta["material"] == "SUS304"
    assert meta["general_tolerance_standard"] == "ISO 2768-mK"
    assert meta["part_number"] == "P-9001"

    def mock_revisit_transport(url, payload, headers, timeout):
        return json.dumps({"text": "20.00 +0.05/-0.02", "confidence": 0.96})

    red_char = {
        "page_index": 0,
        "raw_text": "20.00 +0.01/+0.05",
        "geometry": {"bbox": [100, 100, 220, 140]},
        "quality_gate": {"gate_status": "red", "rule_check_passed": False},
    }
    res = targeted_conflict_revisit(page_path, red_char, transport=mock_revisit_transport)
    assert res["revisited"] is True
    assert res["resolved"] is True
    assert res["method"] == "vlm_targeted_revisit"
    assert res["revised_text"] == "20.00 +0.05/-0.02"


def test_vlm_assistant_uses_configured_endpoint_and_survives_network_errors(tmp_path, monkeypatch):
    from urllib.error import URLError

    page_path = tmp_path / "drawing.png"
    Image.new("RGB", (800, 600), "white").save(page_path)
    monkeypatch.setattr("app.vision.vlm_assistant.VLM_BASE_URL", "http://127.0.0.1:8090/v1")
    monkeypatch.setattr("app.vision.vlm_assistant.VLM_MODEL", "local-qwen")
    seen = []

    def transport(url, payload, headers, timeout):
        seen.append((url, payload["model"]))
        raise URLError("connection refused")

    assert extract_title_block_metadata(page_path, [440, 420, 790, 590], transport=transport) == {}
    red_char = {"raw_text": "20.00", "geometry": {"bbox": [100, 100, 220, 140]}}
    res = targeted_conflict_revisit(page_path, red_char, transport=transport)
    assert res.get("resolved") is not True
    # The configured endpoint wins over the built-in placeholder ("http://local-vlm/v1").
    assert seen and all(url == "http://127.0.0.1:8090/v1/chat/completions" and model == "local-qwen" for url, model in seen)
