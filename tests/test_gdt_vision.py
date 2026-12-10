import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.extractors import extract_gdt_dimensions
from app.gdt_symbols import load_gdt_symbols
from app.gdt_vision import (
    GDT_SYMBOL_FONT_PATH,
    classify_control_cell,
    is_vertical_diameter_candidate,
    recover_visual_gdt_symbols,
    visual_control_symbol_templates,
)
from app.models import TextBox


def test_recovers_flatness_symbol_and_seven_ocr_alias(tmp_path) -> None:
    image_path = tmp_path / "flatness.png"
    image = np.full((60, 100), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 20), (70, 40), 0, 1)
    cv2.line(image, (30, 20), (30, 40), 0, 1)
    cv2.polylines(image, [np.array([[15, 29], [25, 29], [22, 34], [12, 34]])], True, 0, 1)
    cv2.imwrite(str(image_path), image)

    items = [TextBox(page=1, text="7.020", bbox=[9, 20, 69, 40])]
    recovered = recover_visual_gdt_symbols(items, {1: image_path})

    assert recovered[0].text == "⏥.020"


def test_flatness_bbox_expands_to_include_the_control_symbol_cell(tmp_path) -> None:
    image_path = tmp_path / "flatness-bbox.png"
    image = np.full((60, 100), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 20), (70, 40), 0, 1)
    cv2.line(image, (30, 20), (30, 40), 0, 1)
    cv2.polylines(image, [np.array([[15, 29], [25, 29], [22, 34], [12, 34]])], True, 0, 1)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text=".020", bbox=[32, 24, 55, 36])],
        {1: image_path},
    )

    assert recovered[0].text == "⏥.020"
    assert recovered[0].bbox[0] <= 10


def test_recovers_perpendicularity_symbol_and_omitted_mmc(tmp_path) -> None:
    image_path = tmp_path / "perpendicularity.png"
    image = np.full((60, 120), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 20), (100, 40), 0, 1)
    cv2.line(image, (30, 20), (30, 40), 0, 1)
    cv2.line(image, (75, 20), (75, 40), 0, 1)
    cv2.line(image, (20, 25), (20, 34), 0, 1)
    cv2.line(image, (15, 34), (25, 34), 0, 1)
    cv2.imwrite(str(image_path), image)

    items = [TextBox(page=1, text="080A", bbox=[32, 24, 94, 36])]
    recovered = recover_visual_gdt_symbols(items, {1: image_path})

    assert recovered[0].text == "⟂080MA"
    assert recovered[0].bbox[0] <= 10


def test_stacked_parallelism_bbox_includes_its_control_symbol_cell(tmp_path) -> None:
    image_path = tmp_path / "stacked-gdt.png"
    image = np.full((70, 110), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 15), (80, 30), 0, 1)
    cv2.line(image, (30, 15), (30, 30), 0, 1)
    cv2.polylines(image, [np.array([[15, 20], [25, 20], [22, 25], [12, 25]])], True, 0, 1)
    cv2.rectangle(image, (10, 30), (90, 45), 0, 1)
    cv2.line(image, (30, 30), (30, 45), 0, 1)
    cv2.line(image, (15, 42), (22, 33), 0, 1)
    cv2.line(image, (20, 42), (27, 33), 0, 1)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [
            TextBox(page=1, text=".020", bbox=[32, 18, 55, 27]),
            TextBox(page=1, text="050A", bbox=[32, 33, 66, 42]),
        ],
        {1: image_path},
    )

    assert recovered[1].text == "∥050A"
    assert recovered[1].bbox[0] <= 10


def test_recovers_standalone_parallelism_with_datum(tmp_path) -> None:
    image_path = tmp_path / "parallelism.png"
    image = np.full((60, 110), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 20), (90, 40), 0, 1)
    cv2.line(image, (30, 20), (30, 40), 0, 1)
    cv2.line(image, (15, 36), (22, 24), 0, 1)
    cv2.line(image, (20, 36), (27, 24), 0, 1)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="0.02A", bbox=[32, 24, 75, 36])],
        {1: image_path},
    )

    assert recovered[0].text == "∥0.02A"


def test_recovers_vertical_concentricity_without_using_distant_geometry(tmp_path) -> None:
    image_path = tmp_path / "vertical-concentricity.png"
    image = np.full((160, 100), 255, dtype=np.uint8)
    cv2.rectangle(image, (20, 10), (59, 140), 0, 1)
    cv2.line(image, (20, 50), (59, 50), 0, 1)
    cv2.line(image, (20, 100), (59, 100), 0, 1)
    cv2.circle(image, (40, 120), 11, 0, 2)
    cv2.circle(image, (40, 120), 6, 0, 2)
    cv2.rectangle(image, (75, 20), (95, 145), 0, 2)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="0.02 A", bbox=[25, 18, 45, 95])],
        {1: image_path},
    )

    assert recovered[0].text == "◎0.02A"
    assert recovered[0].bbox[2] <= 65


def test_recovers_position_symbol_and_control_frame_bbox(tmp_path) -> None:
    image_path = tmp_path / "position.png"
    image = np.full((60, 120), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 20), (105, 40), 0, 1)
    cv2.line(image, (30, 20), (30, 40), 0, 1)
    cv2.line(image, (70, 20), (70, 40), 0, 1)
    cv2.line(image, (88, 20), (88, 40), 0, 1)
    cv2.circle(image, (20, 30), 5, 0, 1)
    cv2.line(image, (13, 30), (27, 30), 0, 3)
    cv2.line(image, (20, 23), (20, 37), 0, 1)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text=".200AC", bbox=[10, 22, 104, 38])],
        {1: image_path},
    )

    assert recovered[0].text == "⌖.200AC"
    assert recovered[0].bbox[0] <= 10


def test_recovers_line_profile_symbol_with_common_datum_chain(tmp_path) -> None:
    image_path = tmp_path / "line-profile.png"
    image = np.full((70, 220), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 20), (205, 50), 0, 1)
    cv2.line(image, (50, 20), (50, 50), 0, 1)
    cv2.line(image, (95, 20), (95, 50), 0, 1)
    cv2.ellipse(image, (30, 41), (11, 14), 180, 0, 180, 0, 2)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="0.03C-E-D-F", bbox=[52, 25, 198, 45])],
        {1: image_path},
    )

    assert recovered[0].text == "⌒0.03C-E-D-F"
    assert recovered[0].bbox[0] <= 10


def test_visual_templates_cover_every_configured_control_symbol() -> None:
    expected = {
        definition.symbols[0]
        for definition in load_gdt_symbols()
        if definition.kind == "control"
    }
    templates = dict(visual_control_symbol_templates())

    assert set(templates) == expected
    for symbol, template in templates.items():
        assert classify_control_cell(template) == symbol


def test_removes_false_control_prefix_without_a_multi_cell_frame(tmp_path) -> None:
    image_path = tmp_path / "plain-dimension.png"
    image = np.full((80, 180), 255, dtype=np.uint8)
    cv2.line(image, (20, 40), (160, 40), 0, 1)
    cv2.line(image, (50, 10), (50, 70), 0, 1)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="⏥480", confidence=0.7, bbox=[20, 10, 160, 70])],
        {1: image_path},
    )

    assert recovered[0].text == "480"


def test_preserves_verified_control_prefix_when_recovery_runs_again(tmp_path) -> None:
    image_path = tmp_path / "already-recovered-gdt.png"
    cv2.imwrite(str(image_path), np.full((80, 360), 255, dtype=np.uint8))

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="⌒0.03C-E-D-F", confidence=0.99, bbox=[10, 10, 340, 60])],
        {1: image_path},
    )

    assert recovered[0].text == "⌒0.03C-E-D-F"


def test_preserves_existing_control_prefix_and_material_modifier(tmp_path) -> None:
    image_path = tmp_path / "already-recovered-modifier.png"
    cv2.imwrite(str(image_path), np.full((80, 240), 255, dtype=np.uint8))

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="⟂080MA", confidence=0.99, bbox=[10, 10, 220, 60])],
        {1: image_path},
    )

    assert recovered[0].text == "⟂080MA"


def test_recovers_control_and_diameter_zone_from_gdt_ocr_alias(tmp_path) -> None:
    image_path = tmp_path / "perpendicular-diameter-zone.png"
    image = np.full((80, 230), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 20), (215, 55), 0, 1)
    cv2.line(image, (50, 20), (50, 55), 0, 1)
    cv2.line(image, (165, 20), (165, 55), 0, 1)
    cv2.line(image, (30, 26), (30, 48), 0, 2)
    cv2.line(image, (20, 47), (40, 47), 0, 2)
    cv2.imwrite(str(image_path), image)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="C0.02B", bbox=[52, 26, 205, 49])],
        {1: image_path},
    )
    hits = extract_gdt_dimensions(recovered)

    assert recovered[0].text == "⟂⌀0.02B"
    assert len(hits) == 1
    assert hits[0].category == "perpendicularity"
    assert hits[0].gdt_symbol == "⟂"
    assert hits[0].datums == "B"
    assert hits[0].properties["gdt_diameter_zone"] is True


def test_recovers_omitted_diameter_prefix_from_vertical_tolerance_text(tmp_path) -> None:
    image_path = tmp_path / "vertical-diameter.png"
    font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 40)
    horizontal = Image.new("L", (260, 70), 255)
    ImageDraw.Draw(horizontal).text((4, 2), "Ø24±0.08", font=font, fill=0)
    content_bbox = horizontal.point(lambda value: 255 - value).getbbox()
    vertical = horizontal.crop(content_bbox).rotate(90, expand=True)
    vertical.save(image_path)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="24±0.08", bbox=[0, 0, vertical.width, vertical.height])],
        {1: image_path},
    )
    hits = extract_gdt_dimensions(recovered)

    assert recovered[0].text == "Φ24±0.08"
    assert [(hit.text, hit.category) for hit in hits] == [("Φ24±0.08", "diameter_tolerance")]


def test_plain_vertical_number_is_eligible_for_diameter_symbol_check() -> None:
    assert is_vertical_diameter_candidate(TextBox(page=1, text="22", bbox=[0, 0, 42, 66]), "22")
    assert not is_vertical_diameter_candidate(TextBox(page=1, text="22", bbox=[0, 0, 41, 42]), "22")


def test_vertical_linear_tolerance_without_diameter_symbol_stays_linear(tmp_path) -> None:
    image_path = tmp_path / "vertical-linear.png"
    font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 40)
    horizontal = Image.new("L", (240, 70), 255)
    ImageDraw.Draw(horizontal).text((4, 2), "24±0.08", font=font, fill=0)
    content_bbox = horizontal.point(lambda value: 255 - value).getbbox()
    vertical = horizontal.crop(content_bbox).rotate(90, expand=True)
    vertical.save(image_path)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="24±0.08", bbox=[0, 0, vertical.width, vertical.height])],
        {1: image_path},
    )

    assert recovered[0].text == "24±0.08"


def test_plain_vertical_number_without_diameter_symbol_stays_linear(tmp_path) -> None:
    image_path = tmp_path / "vertical-plain-linear.png"
    font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 40)
    horizontal = Image.new("L", (100, 70), 255)
    ImageDraw.Draw(horizontal).text((4, 2), "22", font=font, fill=0)
    content_bbox = horizontal.point(lambda value: 255 - value).getbbox()
    vertical = horizontal.crop(content_bbox).rotate(90, expand=True)
    vertical.save(image_path)

    recovered = recover_visual_gdt_symbols(
        [TextBox(page=1, text="22", bbox=[0, 0, vertical.width, vertical.height])],
        {1: image_path},
    )

    assert recovered[0].text == "22"
