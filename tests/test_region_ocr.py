from PIL import Image
import pytest

from app.extractors import extract_gdt_dimensions
from app.models import OcrOptions, TextBox
from app.region_ocr import (
    merged_region_fragment_items,
    normalized_crop_box,
    recognize_region,
    refine_suspicious_vertical_dimensions,
    region_cache_key,
    region_enhancement_scale,
    region_items_with_merged_fragments,
    region_ocr_attempts,
    suspicious_vertical_dimension_bboxes,
    transform_rotated_bbox,
)


def test_transform_rotated_bbox_90_maps_back_to_page_coordinates() -> None:
    bbox = transform_rotated_bbox(
        [10, 20, 30, 50],
        crop_width=100,
        crop_height=60,
        rotation=90,
        offset_x=200,
        offset_y=300,
    )

    assert bbox == [249.0, 310.0, 279.0, 330.0]


def test_transform_rotated_bbox_270_maps_back_to_page_coordinates() -> None:
    bbox = transform_rotated_bbox(
        [10, 20, 30, 50],
        crop_width=100,
        crop_height=60,
        rotation=270,
        offset_x=200,
        offset_y=300,
    )

    assert bbox == [220.0, 329.0, 250.0, 349.0]


def test_transform_rotated_bbox_maps_scaled_region_back_to_original_coordinates() -> None:
    bbox = transform_rotated_bbox(
        [20, 40, 60, 100],
        crop_width=200,
        crop_height=120,
        rotation=0,
        offset_x=200,
        offset_y=300,
        scale=2,
    )

    assert bbox == [210, 320, 230, 350]


def test_region_enhancement_scale_uses_2x_for_small_crops() -> None:
    assert region_enhancement_scale(600, 400) == 2.0


def test_region_enhancement_scale_respects_pixel_cap() -> None:
    assert region_enhancement_scale(3000, 2000) == 1.0


def test_region_ocr_attempts_try_horizontal_before_vertical_rotations() -> None:
    attempts = region_ocr_attempts(Image.new("RGB", (120, 80), "white"))

    assert [(name, rotations) for name, _, _, rotations in attempts] == [
        ("original", [0]),
        ("enhanced", [0]),
        ("binary", [0]),
        ("original", [90, 270]),
        ("enhanced", [90, 270]),
        ("binary", [90, 270]),
    ]


def test_region_cache_key_changes_when_bbox_changes(tmp_path) -> None:
    image_path = tmp_path / "page-1.png"
    Image.new("RGB", (100, 100), "white").save(image_path)

    first = region_cache_key(image_path, 1, (0, 0, 20, 20), OcrOptions(provider="mock"))
    second = region_cache_key(image_path, 1, (0, 0, 30, 30), OcrOptions(provider="mock"))

    assert first != second


def test_normalized_crop_box_rejects_large_region_in_recognize_region(tmp_path, monkeypatch) -> None:
    output_dir = tmp_path / "outputs"
    pages = output_dir / "job123" / "pages"
    pages.mkdir(parents=True)
    Image.new("RGB", (2000, 1000), "white").save(pages / "page-1.png")
    monkeypatch.setattr("app.region_ocr.OUTPUT_DIR", output_dir)

    with pytest.raises(ValueError, match="框选区域过大"):
        recognize_region("job123", 1, [0, 0, 2000, 1000], OcrOptions(provider="mock"))


def test_stacked_tolerance_region_continues_after_a_plain_dimension_false_positive(tmp_path, monkeypatch) -> None:
    image_path = tmp_path / "page.png"
    Image.new("RGB", (236, 109), "white").save(image_path)
    responses = iter(
        [
            [TextBox(page=1, text="31.600", bbox=[10, 10, 80, 30])],
            [
                TextBox(page=1, text="+0.02", bbox=[4, 14, 33, 74]),
                TextBox(page=1, text="4+01", bbox=[25, 30, 62, 95]),
            ],
        ]
    )
    calls = []

    monkeypatch.setattr("app.region_ocr.page_image_path", lambda job_id, page: image_path)
    monkeypatch.setattr("app.region_ocr.read_cached_ocr", lambda key: None)
    monkeypatch.setattr("app.region_ocr.write_cached_ocr", lambda key, items: None)
    monkeypatch.setattr(
        "app.region_ocr.region_ocr_attempts",
        lambda crop: [("plain", crop, 1.0, [0]), ("stacked", crop, 1.0, [0])],
    )

    def fake_recognize_with_timeout(image_path, page, options, timeout):
        calls.append(image_path)
        return next(responses)

    monkeypatch.setattr("app.region_ocr.recognize_with_timeout", fake_recognize_with_timeout)

    _, hits, _, _ = recognize_region(
        "job123",
        1,
        [0, 0, 236, 109],
        OcrOptions(provider="mock"),
        require_stacked_tolerance=True,
    )

    assert len(calls) == 2
    assert [(hit.text, hit.upper, hit.lower) for hit in hits] == [("4 +0.02/+0.1", "+0.02", "+0.1")]


def test_normalized_crop_box_keeps_bounds(tmp_path) -> None:
    image_path = tmp_path / "page.png"
    Image.new("RGB", (100, 80), "white").save(image_path)

    assert normalized_crop_box(image_path, [-10, -20, 130, 90]) == (0, 0, 100, 80)


def test_region_fragment_items_merge_dimension_pieces_for_parsing() -> None:
    items = [
        TextBox(page=1, text="120", bbox=[10, 10, 36, 22]),
        TextBox(page=1, text="±", bbox=[38, 10, 46, 22]),
        TextBox(page=1, text="1°", bbox=[48, 10, 64, 22]),
    ]

    merged = merged_region_fragment_items(items)

    assert any(item.text == "120±1°" for item in merged)


def test_region_items_with_merged_fragments_keeps_original_and_merged_items() -> None:
    items = [
        TextBox(page=1, text="120", bbox=[10, 10, 36, 22]),
        TextBox(page=1, text="±", bbox=[38, 10, 46, 22]),
        TextBox(page=1, text="1°", bbox=[48, 10, 64, 22]),
    ]

    augmented = region_items_with_merged_fragments(items)

    assert [item.text for item in augmented][:3] == ["120", "±", "1°"]
    assert any(item.text == "120±1°" for item in augmented)


def test_region_items_with_merged_fragments_can_be_extracted_as_dimension() -> None:
    items = [
        TextBox(page=1, text="120", bbox=[10, 10, 36, 22]),
        TextBox(page=1, text="±", bbox=[38, 10, 46, 22]),
        TextBox(page=1, text="1°", bbox=[48, 10, 64, 22]),
    ]

    hits = extract_gdt_dimensions(region_items_with_merged_fragments(items))

    assert any(hit.text == "120±1" for hit in hits)


def test_finds_corrupted_vertical_stacked_tolerance_for_refinement() -> None:
    items = [
        TextBox(page=1, text="18.31#88", bbox=[1390, 1748, 1456, 1917]),
        TextBox(page=1, text="31.600", bbox=[200, 100, 320, 140]),
    ]

    assert suspicious_vertical_dimension_bboxes(items) == [[1390, 1748, 1456, 1917]]


def test_finds_low_confidence_false_gdt_prefix_for_vertical_refinement() -> None:
    items = [TextBox(page=1, text="⏥480", confidence=0.74, bbox=[4267, 1592, 4503, 1701])]

    assert suspicious_vertical_dimension_bboxes(items) == [[4267, 1592, 4503, 1701]]


def test_refines_corrupted_vertical_stacked_tolerance(monkeypatch) -> None:
    original = TextBox(page=1, text="18.31#88", bbox=[1390, 1748, 1456, 1917])
    refined = [
        TextBox(page=1, text="+0.045", bbox=[1396, 1749, 1422, 1820]),
        TextBox(page=1, text="018.31+0.035", bbox=[1415, 1748, 1450, 1916]),
    ]

    def fake_recognize_region(job_id, page, bbox, options, require_stacked_tolerance=False):
        assert require_stacked_tolerance is True
        hits = extract_gdt_dimensions(refined)
        return refined, hits, [90], {"attempts": [{"rotation": 90}]}

    monkeypatch.setattr("app.region_ocr.recognize_region", fake_recognize_region)

    items, regions, attempts = refine_suspicious_vertical_dimensions(
        "job123",
        1,
        [original],
        OcrOptions(provider="mock"),
    )

    assert regions == 1
    assert attempts == 1
    assert [item.text for item in items] == ["+0.045", "018.31+0.035"]
