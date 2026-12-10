from pathlib import Path

from PIL import Image
import pytest

from app.models import DimensionHit, PreprocessOptions, TextBox
from app.pipeline import normalize_bbox_scale, refine_annotation_bbox
from app.preprocess import preprocess_image
from app.preprocess import effective_preprocess_scale_for_size


def test_preprocess_disabled_returns_original(tmp_path: Path) -> None:
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (10, 10), "white").save(image_path)

    output = preprocess_image(image_path, "job", 1, PreprocessOptions(enabled=False))

    assert output == image_path


def test_preprocess_scales_image(tmp_path: Path, monkeypatch) -> None:
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (10, 10), "white").save(image_path)

    monkeypatch.setattr("app.preprocess.OUTPUT_DIR", tmp_path)
    output = preprocess_image(
        image_path,
        "job",
        1,
        PreprocessOptions(enabled=True, scale=2, grayscale=True, autocontrast=True),
    )

    with Image.open(output) as image:
        assert image.size == (20, 20)


def test_effective_scale_caps_requested_scale_by_pixel_budget() -> None:
    """大图请求3x放大时会被自动缩小以满足MAX_OCR_PIXELS限制"""
    scale = effective_preprocess_scale_for_size(5375, 3801, 3)

    # 新行为：允许缩小，所以 scale < 1
    assert scale < 1
    assert round(scale, 2) == 0.44
    # 确保结果像素不超过 MAX_OCR_PIXELS (4M) + 小量浮点误差
    assert 5375 * 3801 * scale * scale <= 4_100_000


def test_normalize_bbox_scale_maps_back_to_original_coordinates() -> None:
    items = [TextBox(page=1, text="A", bbox=[20, 40, 60, 80])]

    normalized = normalize_bbox_scale(items, 2)

    assert normalized[0].bbox == [10, 20, 30, 40]


def test_refine_annotation_bbox_crops_to_matched_text_and_tightens_padding() -> None:
    hit = DimensionHit(
        page=1,
        text="8mm",
        value="8",
        unit="mm",
        bbox=[0, 0, 100, 20],
        source_text="12mm 8mm",
    )

    refine_annotation_bbox(hit)

    assert hit.bbox == pytest.approx([64.375, 0.6, 98.125, 19.4])


def test_refine_annotation_bbox_only_tightens_when_text_is_whole_box() -> None:
    hit = DimensionHit(
        page=1,
        text="R10",
        value="10",
        bbox=[10, 20, 50, 40],
        source_text="R10",
    )

    refine_annotation_bbox(hit)

    assert hit.bbox == pytest.approx([12, 20.6, 48, 39.4])


def test_refine_annotation_bbox_supports_dimension_specific_insets() -> None:
    hit = DimensionHit(
        page=1,
        text="R10",
        value="10",
        bbox=[10, 20, 50, 40],
        source_text="R10",
    )

    refine_annotation_bbox(hit, horizontal_inset_ratio=0.12, vertical_inset_ratio=0.005)

    assert hit.bbox == pytest.approx([14.8, 20.1, 45.2, 39.9])
