from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_manual_annotation_mode_has_a_global_exit_banner() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")

    assert 'id="manual-mode-banner"' in html
    assert 'id="manual-mode-exit"' in html
    assert "manual.modeExit" in html


def test_manual_annotation_mode_can_exit_with_escape() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'event.key === "Escape" && manualAnnotationMode' in script
    assert "exitManualAnnotationMode();" in script
    assert 'classList.toggle("manual-annotation-active"' in script


def test_edit_modal_populates_recognized_quantity() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'editQuantity.value = hit.quantity || ""' in script


def test_manual_thru_callout_is_a_hole_not_a_radius_from_the_r_in_thru() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'if (/\\bTHRU\\b/i.test(value)) return "hole";' in script
    assert 'if (/^\\s*(?:\\d+\\s*[xX×]\\s*)?R\\s*\\d/i.test(value)) return "radius";' in script
    assert 'text: `${quantity ? `${quantity}×` : ""}⌀${nominal} ${note}`' in script
    assert 'properties: { hole_type: "plain", hole_depth_type: "thru", hole_note: note }' in script
    assert 'quantity: hit.quantity || null' in script
    assert 'properties: { ...(hit.properties || {}) }' in script
    assert '["radius", "radius_tolerance"].includes(hit.category) && /\\bTHRU\\b/i.test(hit.text || "")' in script
    assert 'hit.text = `⌀${nominal} ${note}`;' in script
    assert 'hit.category = "hole";' in script


def test_edit_modal_labels_generated_annotation_text_in_both_languages() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    translations = (ROOT / "static" / "i18n.js").read_text(encoding="utf-8")

    assert '<label data-i18n="modal.dimensionText">显示标注文本（自动生成）</label>' in html
    assert '"modal.dimensionText": "显示标注文本（自动生成）"' in translations
    assert '"modal.dimensionText": "Displayed Annotation Text (Auto-generated)"' in translations
    assert '/static/i18n.js?v=20261212-workbench-brand-v1' in html
