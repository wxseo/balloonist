from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_recognition_meta_renders_confidence_without_model_or_review_badge() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    assert "function appendRecognitionMeta" in script
    # The model-version badge has been removed — only the confidence badge is shown.
    assert 'getAnnotationProperty(hit, "model_version"' not in script
    assert ".recognition-badge.model" not in styles
    # The "needs-review" badge and row class have been removed; default is pending human review.
    assert ".recognition-badge.needs-review" not in styles
    assert ".needs-review-row" not in styles
    assert "annotation.needsReview" not in script
    assert "annotation.modelResult" not in script


def test_human_edits_confirm_review_and_preserve_model_evidence() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'properties.review_status = "confirmed"' in script
    assert '"detector_confidence"' in script
    assert '"ocr_confidence"' in script
    assert "function clearStoredPolygon" in script
    assert "markAnnotationConfirmed(hit);" in script