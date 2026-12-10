from pathlib import Path

from PIL import Image, ImageDraw

from app.models import OcrOptions, TextBox
from app.ocr import (
    dedupe_text_boxes,
    is_vertical_source_box,
    iter_tiles,
    offset_text_boxes,
    prefer_confident_overlapping_text_boxes,
    recognize_vertical_supplement,
    should_run_vertical_ocr,
    transform_rotated_bbox,
    transform_rotated_text_boxes,
)


def test_iter_tiles_covers_edges_with_overlap() -> None:
    tiles = iter_tiles(5375, 3801, tile_size=1800, overlap=240)

    assert tiles[0] == (0, 0, 1800, 1800)
    assert tiles[-1] == (3575, 2001, 5375, 3801)
    assert all(right <= 5375 and bottom <= 3801 for _, _, right, bottom in tiles)
    assert len(tiles) == 12


def test_offset_text_boxes_maps_tile_coordinates_to_page() -> None:
    items = [TextBox(page=1, text="18.3", bbox=[10, 20, 40, 60])]

    shifted = offset_text_boxes(items, 100, 200)

    assert shifted[0].bbox == [110, 220, 140, 260]
    assert items[0].bbox == [10, 20, 40, 60]


def test_dedupe_text_boxes_removes_overlap_duplicates() -> None:
    items = [
        TextBox(page=1, text="18.3", bbox=[100, 100, 160, 130]),
        TextBox(page=1, text="18.3", bbox=[104, 102, 164, 132]),
        TextBox(page=1, text="7.95", bbox=[300, 300, 360, 330]),
    ]

    deduped = dedupe_text_boxes(items)

    assert [item.text for item in deduped] == ["18.3", "7.95"]


def test_transform_rotated_bbox_90_maps_vertical_source_back() -> None:
    bbox = transform_rotated_bbox([10, 40, 90, 60], orig_width=100, orig_height=120, rotation=90)

    assert bbox == [39, 10, 59, 90]
    assert is_vertical_source_box(bbox)


def test_transform_rotated_text_boxes_keeps_text_and_maps_bbox() -> None:
    items = [TextBox(page=1, text="18.3±0.03", bbox=[10, 40, 90, 60])]

    transformed = transform_rotated_text_boxes(items, width=100, height=120, rotation=90)

    assert transformed[0].text == "18.3±0.03"
    assert transformed[0].bbox == [39.0, 10.0, 59.0, 90.0]
    assert items[0].bbox == [10, 40, 90, 60]


def test_vertical_supplement_keeps_only_vertical_source_boxes(tmp_path: Path, monkeypatch) -> None:
    image_path = tmp_path / "page.png"
    Image.new("RGB", (100, 120), "white").save(image_path)

    def fake_recognize(*args, **kwargs):
        return [
            TextBox(page=1, text="vertical", bbox=[10, 40, 90, 60]),
            TextBox(page=1, text="horizontal", bbox=[40, 10, 60, 90]),
        ]

    monkeypatch.setattr("app.ocr.recognize_with_timeout", fake_recognize)

    items = recognize_vertical_supplement(image_path, 1, OcrOptions(), 10)

    assert [item.text for item in items] == ["vertical"]
    assert all(is_vertical_source_box(item.bbox) for item in items)


def test_vertical_supplement_prefers_confident_reading_at_same_position() -> None:
    items = [
        TextBox(page=1, text="00995", confidence=0.98, bbox=[298, 228, 307, 254]),
        TextBox(page=1, text="56.600", confidence=0.997, bbox=[295, 230, 304, 256]),
        TextBox(page=1, text="56.600", confidence=0.995, bbox=[600, 230, 609, 256]),
    ]

    selected = prefer_confident_overlapping_text_boxes(items)

    assert [item.text for item in selected] == ["56.600", "56.600"]
    assert [item.bbox for item in selected] == [[295, 230, 304, 256], [600, 230, 609, 256]]


def test_should_run_vertical_ocr_ignores_blank_image(tmp_path: Path) -> None:
    image_path = tmp_path / "blank.png"
    Image.new("RGB", (240, 180), "white").save(image_path)

    assert should_run_vertical_ocr(image_path) is False


def test_should_run_vertical_ocr_detects_vertical_text_like_regions(tmp_path: Path) -> None:
    image_path = tmp_path / "vertical.png"
    image = Image.new("RGB", (240, 180), "white")
    draw = ImageDraw.Draw(image)
    for x in (60, 140):
        for y in range(35, 105, 14):
            draw.rectangle((x, y, x + 8, y + 7), fill="black")
    image.save(image_path)

    assert should_run_vertical_ocr(image_path) is True


def test_should_run_vertical_ocr_ignores_drawing_lines_around_vertical_text(tmp_path: Path) -> None:
    image_path = tmp_path / "framed-drawing.png"
    image = Image.new("RGB", (360, 240), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((8, 8, 351, 231), outline="black", width=2)
    draw.line((25, 80, 335, 80), fill="black", width=2)
    draw.line((25, 170, 335, 170), fill="black", width=2)
    for x in (70, 270):
        draw.line((x, 30, x, 210), fill="black", width=1)
        for y in range(95, 151, 14):
            draw.rectangle((x + 4, y, x + 11, y + 7), fill="black")
    image.save(image_path)

    assert should_run_vertical_ocr(image_path) is True
