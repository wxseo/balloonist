from pathlib import Path

from PIL import Image

from app.models import OcrOptions, PreprocessOptions, ProcessingOptions, TextBox
from app.characteristics import parse_note_characteristic
from app.model_recognition import ModelRecognitionOutcome, ModelUnavailableError
from app.ocr_cache import ocr_cache_key, read_cached_ocr, write_cached_ocr
from app.pipeline import adaptive_preprocessing, process_drawing, validate_source_pixels


def test_adaptive_preprocessing_keeps_large_images_at_1x_for_tiled_ocr() -> None:
    """大图保留1x清晰度，依靠fast模式和分块OCR保证稳定性。"""
    options = ProcessingOptions(
        ocr=OcrOptions(use_doc_orientation_classify=True, use_doc_unwarping=True, use_textline_orientation=True),
        preprocess=PreprocessOptions(
            enabled=True,
            scale=2,  # 用户请求2x放大
            grayscale=True,
            autocontrast=True,
            threshold=True,
            sharpen=True,
        ),
    )

    # 20.4M 像素的图
    page_options, mode, notices = adaptive_preprocessing(options, 5375 * 3801, "local_paddle")

    assert page_options.preprocess.scale == 1.0
    assert page_options.preprocess.enabled is False
    assert page_options.preprocess.sharpen is False
    assert page_options.ocr.use_textline_orientation is False
    assert mode == "fast"
    assert notices


def test_adaptive_preprocessing_uses_full_mode_for_small_images() -> None:
    options = ProcessingOptions(preprocess=PreprocessOptions(enabled=True, scale=2, sharpen=True))

    page_options, mode, notices = adaptive_preprocessing(options, 1000 * 1000, "local_paddle")

    assert mode == "full"
    assert notices == []
    assert page_options.preprocess.sharpen is True


def test_validate_source_pixels_allows_images_at_hard_limit() -> None:
    validate_source_pixels(10_000, 5_000)


def test_validate_source_pixels_rejects_images_above_hard_limit() -> None:
    try:
        validate_source_pixels(10_001, 5_000)
    except RuntimeError as exc:
        assert "图纸像素过大" in str(exc)
        assert "50,000,000" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for image above hard pixel limit")


def test_ocr_cache_round_trip(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("app.ocr_cache.CACHE_DIR", tmp_path)
    monkeypatch.setattr("app.config.OCR_CACHE_ENABLED", True)
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (10, 10), "white").save(image_path)
    key = ocr_cache_key(image_path, OcrOptions())
    items = [TextBox(page=1, text="18.3±0.03", confidence=0.99, bbox=[1, 2, 3, 4])]

    assert read_cached_ocr(key) is None

    write_cached_ocr(key, items)
    cached = read_cached_ocr(key)

    assert cached is not None
    assert cached[0].text == "18.3±0.03"
    assert cached[0].bbox == [1, 2, 3, 4]


def test_ocr_cache_can_be_disabled(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("app.ocr_cache.CACHE_DIR", tmp_path)
    monkeypatch.setattr("app.config.OCR_CACHE_ENABLED", False)
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (10, 10), "white").save(image_path)
    key = ocr_cache_key(image_path, OcrOptions())
    items = [TextBox(page=1, text="18.3±0.03", confidence=0.99, bbox=[1, 2, 3, 4])]

    write_cached_ocr(key, items)

    assert not (tmp_path / f"{key}.json").exists()
    assert read_cached_ocr(key) is None


def test_model_mode_records_missing_model_and_falls_back_to_legacy(tmp_path: Path, monkeypatch) -> None:
    image_path = tmp_path / "drawing.png"
    Image.new("RGB", (400, 200), "white").save(image_path)
    monkeypatch.setattr("app.pipeline.OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr("app.pipeline.RECOGNITION_ENGINE", "model")
    monkeypatch.setattr(
        "app.pipeline.recognize_pages_with_model",
        lambda *args, **kwargs: (_ for _ in ()).throw(ModelUnavailableError("未找到本地检测模型")),
    )

    result = process_drawing(
        image_path,
        "drawing.png",
        ProcessingOptions(
            ocr=OcrOptions(provider="mock"),
            preprocess=PreprocessOptions(enabled=False),
        ),
        job_id="fallbacktest",
    )

    engine = result.diagnostics["recognition_engine"]
    assert engine["requested_mode"] == "model"
    assert engine["effective_mode"] == "legacy"
    assert "未找到本地检测模型" in engine["fallback"]
    assert result.gdt_dimensions
    assert result.characteristics


def test_model_mode_skips_full_page_ocr_when_detector_returns_items(tmp_path: Path, monkeypatch) -> None:
    image_path = tmp_path / "drawing.png"
    Image.new("RGB", (400, 200), "white").save(image_path)
    note = parse_note_characteristic(
        "1. REMOVE ALL BURRS",
        page=1,
        bbox=[20, 20, 180, 45],
        detector_confidence=0.95,
        ocr_confidence=0.9,
        model_version="eng-drawing-ukrvj/2",
    )
    monkeypatch.setattr("app.pipeline.OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr("app.pipeline.RECOGNITION_ENGINE", "model")
    monkeypatch.setattr(
        "app.pipeline.recognize_pages_with_model",
        lambda *args, **kwargs: ModelRecognitionOutcome(
            characteristics=[note],
            diagnostics={"pages": [{"page": 1, "ocr_calls": 1}]},
        ),
    )

    def unexpected_full_page_ocr(*args, **kwargs):
        raise AssertionError("full-page OCR should not run")

    monkeypatch.setattr("app.pipeline.recognize_with_timeout", unexpected_full_page_ocr)

    result = process_drawing(
        image_path,
        "drawing.png",
        ProcessingOptions(ocr=OcrOptions(provider="mock")),
        job_id="modelsuccess",
    )

    assert result.diagnostics["recognition_engine"]["effective_mode"] == "model"
    assert result.page_artifacts[0].ocr_strategy == "region-model"
    assert result.gdt_dimensions[0].annotation_type == "note"
    assert result.ocr_items == []


def test_hybrid_mode_keeps_model_and_full_page_legacy_results(tmp_path: Path, monkeypatch) -> None:
    image_path = tmp_path / "drawing.png"
    Image.new("RGB", (400, 200), "white").save(image_path)
    note = parse_note_characteristic(
        "1. REMOVE ALL BURRS",
        page=1,
        bbox=[20, 20, 180, 45],
        detector_confidence=0.95,
        ocr_confidence=0.9,
        model_version="eng-drawing-ukrvj/2",
    )
    monkeypatch.setattr("app.pipeline.OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr("app.pipeline.RECOGNITION_ENGINE", "hybrid")
    monkeypatch.setattr(
        "app.pipeline.recognize_pages_with_model",
        lambda *args, **kwargs: ModelRecognitionOutcome(
            characteristics=[note],
            diagnostics={
                "model_version": "eng-drawing-ukrvj/2",
                "pages": [
                    {
                        "page": 1,
                        "ocr_calls": 1,
                        "diagnostic_regions": {
                            "detector": [],
                            "success": [],
                            "failed": [],
                        },
                    }
                ],
            },
        ),
    )

    result = process_drawing(
        image_path,
        "drawing.png",
        ProcessingOptions(
            ocr=OcrOptions(provider="mock"),
            preprocess=PreprocessOptions(enabled=False),
        ),
        job_id="hybridsuccess",
    )

    assert result.diagnostics["recognition_engine"]["effective_mode"] == "hybrid"
    assert result.ocr_items
    assert any(hit.annotation_type == "note" for hit in result.gdt_dimensions)
    assert any(hit.annotation_type != "note" for hit in result.gdt_dimensions)
    assert result.page_artifacts[0].ocr_strategy.startswith("hybrid+")
