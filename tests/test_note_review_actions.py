from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_note_split_and_merge_controls_are_wired() -> None:
    markup = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'id="annotation-split-note"' in markup
    assert 'id="annotation-merge-notes"' in markup
    assert 'id="context-merge-next-note-btn"' in markup
    assert 'id="note-split-modal"' in markup
    assert "function confirmNoteSplit()" in script
    assert "function mergeSelectedNotes()" in script
    assert "function mergeNextNoteFromContextMenu()" in script
    assert 'review_status: "confirmed"' in script
    assert "captureAnnotationHistory();" in script
    assert "scheduleAnnotationStateSave();" in script


def test_note_actions_preserve_line_geometry_and_enforce_same_page_merge() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'getAnnotationProperty(hit, "ocr_lines", [])' in script
    assert 'new Set(hits.map((hit) => hit.page)).size !== 1' in script
    assert "function nextNoteOnSamePage(hit)" in script
    assert "candidate.page === hit.page && isNoteAnnotation(candidate)" in script
    assert 'annotation_type: "note"' in script
    assert "unionAnnotationBbox(readingOrder)" in script
