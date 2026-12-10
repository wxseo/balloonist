import json
from pathlib import Path
from urllib.error import HTTPError

import pytest
from PIL import Image

from app.model_recognition import (
    DetectedRegion,
    CropTransform,
    ModelUnavailableError,
    RoboflowRegionDetector,
    fuse_model_and_legacy,
    load_model_manifest,
    normalize_detector_output,
    normalize_roboflow_output,
    expand_polygon_for_crop,
    is_plausible_engineering_text,
    map_crop_text_items_to_page,
    polygon_iou,
    polygon_orientation,
    recognize_detected_regions,
    rectify_polygon_crop,
    remove_long_lines,
)
from app.models import GdtDimensionHit, OcrOptions, TextBox


def test_normalizes_rotated_and_horizontal_detector_boxes() -> None:
    output = {
        "boxes": [
            {"label": "dimension_callout", "score": 0.9, "coordinate": [1, 2, 11, 2, 11, 8, 1, 8]},
            {"label": "dimension_callout", "score": 0.8, "coordinate": [20, 30, 50, 40]},
            {"label": "other", "score": 0.99, "coordinate": [1, 1, 2, 2]},
        ]
    }

    regions = normalize_detector_output(output, threshold=0.5)

    assert len(regions) == 2
    assert regions[0].polygon == [[1.0, 2.0], [11.0, 2.0], [11.0, 8.0], [1.0, 8.0]]
    assert regions[1].bbox == [20.0, 30.0, 50.0, 40.0]


def test_normalizes_paddlex_nested_serialized_result() -> None:
    regions = normalize_detector_output(
        {"res": "{'boxes': [{'label': 'dimension_callout', 'score': 0.9, 'coordinate': [1, 2, 11, 2, 11, 8, 1, 8]}]}"},
        threshold=0.5,
    )

    assert len(regions) == 1


def test_roboflow_detector_uses_bearer_auth_and_keeps_cross_class_overlap(tmp_path: Path) -> None:
    image_path = tmp_path / "page.png"
    image_path.write_bytes(b"image-bytes")
    captured = {}

    def transport(request, timeout):
        captured["url"] = request.full_url
        captured["authorization"] = request.get_header("Authorization")
        captured["timeout"] = timeout
        return json.dumps(
            {
                "predictions": [
                    {"class": "dimension", "confidence": 0.91, "x": 50, "y": 30, "width": 40, "height": 20},
                    {"class": "Notes", "confidence": 0.88, "x": 50, "y": 30, "width": 40, "height": 20},
                    {"class": "logo", "confidence": 0.99, "x": 10, "y": 10, "width": 5, "height": 5},
                ]
            }
        ).encode()

    detector = RoboflowRegionDetector(api_key="secret-key", transport=transport)
    regions = detector.predict(image_path)

    assert [region.label for region in regions] == ["dimension_callout", "note"]
    assert regions[0].bbox == [30.0, 20.0, 70.0, 40.0]
    assert captured["authorization"] == "Bearer secret-key"
    assert "secret-key" not in captured["url"]
    assert detector.last_diagnostics["ignored_class_counts"] == {"logo": 1}


def test_roboflow_errors_do_not_expose_api_key(tmp_path: Path) -> None:
    image_path = tmp_path / "page.png"
    image_path.write_bytes(b"image")

    def transport(request, timeout):
        raise HTTPError(request.full_url, 403, "forbidden", {}, None)

    detector = RoboflowRegionDetector(api_key="super-secret", transport=transport)
    with pytest.raises(RuntimeError) as error:
        detector.predict(image_path)

    assert "403" in str(error.value)
    assert "super-secret" not in str(error.value)


def test_normalize_roboflow_rejects_malformed_and_low_confidence_predictions() -> None:
    regions, diagnostics = normalize_roboflow_output(
        {
            "predictions": [
                {"class": "Notes", "confidence": 0.2, "x": 5, "y": 5, "width": 5, "height": 5},
                {"class": "dimension", "confidence": 0.9, "x": "bad"},
            ]
        },
        threshold=0.5,
    )

    assert regions == []
    assert diagnostics["rejected_prediction_count"] == 2


def test_expands_detector_crop_without_crossing_page_bounds() -> None:
    expanded = expand_polygon_for_crop(
        [[2, 5], [22, 5], [22, 25], [2, 25]],
        image_width=100,
        image_height=80,
        padding_ratio=0.2,
        minimum_padding=6,
    )

    assert expanded == [[0.0, 0.0], [28.0, 0.0], [28.0, 31.0], [0.0, 31.0]]


def test_engineering_text_validation_rejects_confident_garbage() -> None:
    assert is_plausible_engineering_text("50.6+0.02/0")
    assert is_plausible_engineering_text("⌀20H7")
    assert is_plausible_engineering_text("⊥0.02A")
    assert not is_plausible_engineering_text("Z00+0909")
    assert not is_plausible_engineering_text("")


def test_rectifies_rotated_region_to_horizontal_crop() -> None:
    image = Image.new("RGB", (100, 100), "white")
    crop, orientation = rectify_polygon_crop(image, [[20, 20], [80, 40], [70, 70], [10, 50]], scale=1.0)

    assert crop.width > crop.height
    assert 15 < orientation < 25

    vertical_crop, vertical_orientation = rectify_polygon_crop(
        image,
        [[40, 10], [55, 10], [55, 90], [40, 90]],
        scale=1.0,
    )
    assert vertical_crop.width > vertical_crop.height
    assert vertical_orientation == 90


def test_maps_rotated_crop_ocr_box_back_to_page_coordinates() -> None:
    transform = CropTransform(
        polygon=[(40, 10), (55, 10), (55, 90), (40, 90)],
        output_width=80,
        output_height=15,
        rotated=True,
    )

    mapped = map_crop_text_items_to_page(
        [TextBox(page=1, text="20", confidence=0.9, bbox=[0, 0, 80, 15])],
        transform,
        page=1,
    )

    assert mapped[0].bbox == [40.0, 10.0, 55.0, 90.0]


def test_removes_long_lines_from_ocr_crop() -> None:
    image = Image.new("RGB", (120, 50), "white")
    for x in range(5, 115):
        image.putpixel((x, 40), (0, 0, 0))

    cleaned = remove_long_lines(image)

    assert cleaned.getpixel((60, 40)) == (255, 255, 255)


def test_vector_pdf_text_is_used_inside_detected_region(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("app.model_recognition.PILOT_REVIEW_ONLY", False)
    image_path = tmp_path / "page.png"
    Image.new("RGB", (200, 100), "white").save(image_path)
    regions = [DetectedRegion(polygon=[[10, 10], [100, 10], [100, 50], [10, 50]], score=0.95)]
    text_items = [TextBox(page=1, text="⌀20 H7", confidence=0.98, bbox=[20, 20, 80, 40])]

    items, diagnostics = recognize_detected_regions(
        image_path,
        1,
        regions,
        text_items,
        OcrOptions(provider="mock"),
        model_version="test-v1",
    )

    assert diagnostics["parsed"] == 1
    assert diagnostics["unparsed"] == 0
    assert len(diagnostics["diagnostic_regions"]["detector"]) == 1
    assert len(diagnostics["diagnostic_regions"]["success"]) == 1
    assert diagnostics["diagnostic_regions"]["failed"] == []
    assert items[0].normalized_text == "⌀20H7"
    assert items[0].subtype == "fit"
    assert items[0].review_status is None


def test_unparsed_detected_region_is_kept_for_review(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("app.model_recognition.PILOT_REVIEW_ONLY", False)
    image_path = tmp_path / "page.png"
    Image.new("RGB", (200, 100), "white").save(image_path)
    regions = [DetectedRegion(polygon=[[10, 10], [100, 10], [100, 50], [10, 50]], score=0.95)]
    text_items = [TextBox(page=1, text="无法解析", confidence=0.9, bbox=[20, 20, 80, 40])]

    items, diagnostics = recognize_detected_regions(
        image_path,
        1,
        regions,
        text_items,
        OcrOptions(provider="mock"),
        model_version="test-v1",
    )

    assert diagnostics["parsed"] == 0
    assert diagnostics["unparsed"] == 1
    assert len(diagnostics["diagnostic_regions"]["failed"]) == 1
    assert items[0].review_status is None
    assert items[0].evidence["parser_error"]


def test_note_region_splits_numbered_vector_lines_and_filters_heading(tmp_path: Path) -> None:
    image_path = tmp_path / "page.png"
    Image.new("RGB", (300, 180), "white").save(image_path)
    region = DetectedRegion(
        polygon=[[10, 10], [280, 10], [280, 160], [10, 160]],
        score=0.95,
        label="note",
    )
    text_items = [
        TextBox(page=1, text="NOTES:", confidence=0.99, bbox=[20, 20, 100, 35]),
        TextBox(page=1, text="1. REMOVE ALL BURRS", confidence=0.96, bbox=[20, 45, 220, 62]),
        TextBox(page=1, text="BEFORE COATING", confidence=0.94, bbox=[35, 64, 210, 80]),
        TextBox(page=1, text="2) CHECK DATUM A", confidence=0.92, bbox=[20, 90, 220, 108]),
    ]

    items, diagnostics = recognize_detected_regions(
        image_path,
        1,
        [region],
        text_items,
        OcrOptions(provider="mock"),
        model_version="eng-drawing-ukrvj/2",
    )

    assert [item.type for item in items] == ["note", "note"]
    assert items[0].raw_text == "1. REMOVE ALL BURRS BEFORE COATING"
    assert items[0].subtype == "process_note"
    assert items[1].subtype == "inspection_note"
    assert items[0].bbox == [20.0, 45.0, 220.0, 80.0]
    assert len(items[0].evidence["ocr_lines"]) == 2
    assert diagnostics["notes"] == 2
    assert diagnostics["note_splits"] == 1


def test_manifest_requires_local_model_and_validates_hash(tmp_path: Path) -> None:
    with pytest.raises(ModelUnavailableError, match="未找到本地检测模型"):
        load_model_manifest(tmp_path / "missing")

    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "weights.bin").write_bytes(b"weights")
    (model_dir / "model_manifest.json").write_text(
        json.dumps(
            {
                "model_name": "PP-YOLOE-R-L",
                "model_version": "v1",
                "classes": ["dimension_callout"],
                "files": {"weights.bin": "bad-hash"},
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ModelUnavailableError, match="校验失败"):
        load_model_manifest(model_dir)


def test_model_legacy_conflict_is_retained_for_review() -> None:
    from app.characteristics import parse_characteristic_text

    item = parse_characteristic_text(
        "20",
        page=1,
        bbox=[10, 10, 50, 30],
        detector_confidence=0.95,
        ocr_confidence=0.95,
    )
    legacy = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="25",
        category="linear",
        nominal="25",
        bbox=[12, 10, 52, 30],
        source_text="25",
    )

    fused = fuse_model_and_legacy([item], [legacy])

    assert len(fused) == 1
    assert fused[0].review_status is None
    assert fused[0].evidence["legacy_conflict"] == "25"


def test_equivalent_numeric_text_does_not_create_model_legacy_conflict() -> None:
    from app.characteristics import parse_characteristic_text

    item = parse_characteristic_text(
        "20.0",
        page=1,
        bbox=[10, 10, 50, 30],
        detector_confidence=0.95,
        ocr_confidence=0.95,
    )
    legacy = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="20",
        category="linear",
        nominal="20",
        bbox=[10, 10, 50, 30],
        source_text="20",
    )

    fused = fuse_model_and_legacy([item], [legacy])

    assert fused[0].review_status is None
    assert "legacy_conflict" not in fused[0].evidence


def test_equivalent_note_text_fuses_but_conflicting_note_needs_review() -> None:
    from app.characteristics import parse_note_characteristic

    item = parse_note_characteristic(
        "1. REMOVE ALL BURRS",
        page=1,
        bbox=[10, 10, 150, 30],
        detector_confidence=0.95,
        ocr_confidence=0.95,
    )
    equivalent = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="1.  REMOVE ALL BURRS",
        category="process_note",
        annotation_type="note",
        bbox=[10, 10, 150, 30],
        source_text="1. REMOVE ALL BURRS",
    )

    fused = fuse_model_and_legacy([item], [equivalent])
    assert len(fused) == 1
    assert "legacy_conflict" not in fused[0].evidence

    conflicting = equivalent.model_copy(update={"text": "1. APPLY RED PAINT", "source_text": "1. APPLY RED PAINT"})
    conflicted = fuse_model_and_legacy([item], [conflicting])
    assert conflicted[0].review_status is None
    assert conflicted[0].evidence["legacy_conflict"] == "1. APPLY RED PAINT"


def test_polygon_iou_does_not_merge_crossing_rotated_boxes_from_aabb_only() -> None:
    horizontal = [[0, 40], [100, 40], [100, 50], [0, 50]]
    vertical = [[45, 0], [55, 0], [55, 100], [45, 100]]

    assert polygon_iou(horizontal, vertical) < 0.1
    assert polygon_orientation(vertical) == 90
