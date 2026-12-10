from pathlib import Path

import cv2
import numpy as np

from app.source_analysis import (
    analyze_image_quality,
    classify_source_mode,
    document_source_mode,
    region_native_text_is_complete,
)


def test_source_mode_classification_and_document_rollup() -> None:
    assert classify_source_mode(50, 10) == "vector"
    assert classify_source_mode(4, 0) == "hybrid"
    assert classify_source_mode(0, 0) == "raster"
    assert document_source_mode(["vector", "raster"]) == "hybrid"
    assert document_source_mode(["vector", "vector"]) == "vector"


def test_native_text_completeness_requires_visual_symbols() -> None:
    assert region_native_text_is_complete("⌀20 ±0.1", "dimension_callout")
    assert region_native_text_is_complete("⌖ 0.1 A B", "gdt_frame")
    assert not region_native_text_is_complete("0.1 A B", "gdt_frame")
    assert region_native_text_is_complete("Ra 3.2", "surface_roughness")
    assert not region_native_text_is_complete("3.2", "surface_roughness")


def test_image_quality_reports_sharpness_and_density(tmp_path: Path) -> None:
    image = np.full((120, 200), 255, dtype=np.uint8)
    cv2.putText(image, "20", (30, 75), cv2.FONT_HERSHEY_SIMPLEX, 1.5, 0, 2)
    path = tmp_path / "drawing.png"
    cv2.imwrite(str(path), image)

    quality = analyze_image_quality(path)

    assert quality["readable"] is True
    assert quality["width"] == 200
    assert quality["height"] == 120
    assert 0 < quality["foreground_ratio"] < 0.35
