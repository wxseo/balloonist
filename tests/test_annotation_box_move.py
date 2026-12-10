from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
TRANSLATIONS = (ROOT / "static" / "i18n.js").read_text(encoding="utf-8")


def test_active_annotation_box_can_be_dragged_to_move() -> None:
    assert "function startCanvasAnnotationMoveDrag(" in SCRIPT
    assert "String(hit.bubble_number) === String(activeAnnotationResizeNumber)" in SCRIPT
    assert "Math.hypot(dx, dy) < 3" in SCRIPT
    assert "hit.bbox = displayRectToBbox(movedRect" in SCRIPT
    assert "finalizeAnnotationChange(hit.bubble_number);" in SCRIPT


def test_annotation_move_is_bounded_and_undoable() -> None:
    assert "displayWidth - startRect.width" in SCRIPT
    assert "displayHeight - startRect.height" in SCRIPT
    assert "captureAnnotationHistory();" in SCRIPT


def test_annotation_move_hint_is_localized() -> None:
    assert '"tooltip.moveActions": "拖动标注框移动位置"' in TRANSLATIONS
    assert '"tooltip.moveActions": "Drag the annotation box to move it"' in TRANSLATIONS
