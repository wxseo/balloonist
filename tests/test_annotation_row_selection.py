from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / "static" / "app.js").read_text(encoding="utf-8")


def test_annotation_row_supports_click_selection() -> None:
    assert 'row.addEventListener("click", (event) =>' in SCRIPT
    assert "selectBubbleFromRow(hit.bubble_number);" in SCRIPT
    assert "toggleAnnotationRowSelection(hit.bubble_number, selectCheckbox.checked);" in SCRIPT


def test_annotation_row_supports_two_second_hover_selection() -> None:
    assert "const ANNOTATION_ROW_HOVER_SELECT_MS = 2000;" in SCRIPT
    assert 'row.matches(":hover") && row.isConnected' in SCRIPT
    assert "window.clearTimeout(annotationRowHoverTimer);" in SCRIPT


def test_selected_annotation_row_can_drag_to_reorder_numbering() -> None:
    assert "row.draggable = rowSelected && !annotationBulkSelectMode;" in SCRIPT
    assert 'row.addEventListener("dragstart", (event) => startAnnotationRowDrag' in SCRIPT
    assert 'row.addEventListener("drop", (event) => dropAnnotationRow' in SCRIPT
    assert "renumberGdtDimensions(currentGdtDimensions);" in SCRIPT
    assert "captureAnnotationHistory();" in SCRIPT
    assert "scheduleAnnotationStateSave();" in SCRIPT
