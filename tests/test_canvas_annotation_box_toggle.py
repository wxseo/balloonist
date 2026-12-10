from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_annotation_box_toggle_targets_current_canvas_overlay() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    assert 'id="toggle-borders"' in html
    assert 'canvas.className = "highlight-canvas"' in script
    assert 'document.body.classList.toggle("hide-borders", !toggleBorders.checked)' in script
    assert ".hide-borders .highlight-canvas" in styles


def test_annotation_box_toggle_label_is_localized() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    translations = (ROOT / "static" / "i18n.js").read_text(encoding="utf-8")

    assert '<span data-i18n="canvas.borders">标注框</span>' in html
    assert '"canvas.borders": "标注框"' in translations
    assert '"canvas.borders": "Annotation Boxes"' in translations
