import json

from PIL import Image

from app.characteristics import gdt_from_characteristics
from app.model_recognition import (
    DetectedRegion,
    load_model_manifest,
    normalize_detector_label,
    recognize_detected_regions,
)
from app.models import OcrOptions, TextBox


def region(label: str) -> DetectedRegion:
    return DetectedRegion(
        polygon=[[0, 0], [100, 0], [100, 50], [0, 50]],
        score=0.96,
        label=label,
    )


def test_multiclass_label_aliases_and_manifest_are_supported(tmp_path) -> None:
    assert normalize_detector_label("GD&T") == "gdt_frame"
    assert normalize_detector_label("surface finish") == "surface_roughness"
    assert normalize_detector_label("title-block") == "title_block"
    manifest = {
        "model_name": "PP-YOLOE-R-L",
        "model_version": "pilot-v2",
        "classes": [
            "dimension_callout",
            "gdt_frame",
            "surface_roughness",
            "note_block",
            "datum_feature",
            "title_block",
        ],
        "files": {},
    }
    (tmp_path / "model_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    assert load_model_manifest(tmp_path)["model_version"] == "pilot-v2"


def test_roughness_region_becomes_special_review_item_and_title_is_context_only(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.model_recognition.PILOT_REVIEW_ONLY", False)
    image_path = tmp_path / "drawing.png"
    Image.new("RGB", (120, 80), "white").save(image_path)
    roughness_items = [TextBox(page=1, text="Ra 3.2", confidence=0.99, bbox=[10, 10, 80, 30])]

    characteristics, diagnostics = recognize_detected_regions(
        image_path,
        1,
        [region("surface_roughness")],
        roughness_items,
        OcrOptions(provider="mock"),
        model_version="pilot-v2",
    )

    hit = gdt_from_characteristics(characteristics)[0]
    assert hit.category == "surface_roughness"
    assert hit.nominal == "3.2"
    # review_status is unset — annotations await human review.
    assert characteristics[0].review_status is None
    assert diagnostics["parsed"] == 1

    title_items = [TextBox(page=1, text="DWG 123", confidence=0.99, bbox=[10, 10, 80, 30])]
    characteristics, diagnostics = recognize_detected_regions(
        image_path,
        1,
        [region("title_block")],
        title_items,
        OcrOptions(provider="mock"),
        model_version="pilot-v2",
    )
    assert characteristics == []
    assert diagnostics["diagnostic_regions"]["success"][0]["status"] == "context_only"
