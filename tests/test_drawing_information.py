from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_canvas_has_drawing_information_button_and_editable_fields() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")

    assert 'id="drawing-info-open"' in html
    assert 'id="drawing-info-modal"' in html
    assert 'id="drawing-info-form"' in html
    for field in (
        "drawing_number",
        "revision",
        "part_name",
        "part_number",
        "company_name",
        "material",
        "material_hardness",
        "document_number",
        "inspection_date",
    ):
        assert f'name="{field}"' in html
    assert 'name="order_number"' not in html


def test_drawing_information_is_persisted_and_saved_state_wins_over_ocr() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "currentDrawingMetadata = extractDrawingMetadataFromOcr(currentOcrItems, currentArtifacts);" in script
    assert 'Object.prototype.hasOwnProperty.call(state, "drawing_metadata")' in script
    assert "currentDrawingMetadata = normalizeDrawingMetadata(state.drawing_metadata);" in script
    assert "drawing_metadata: { ...currentDrawingMetadata }" in script
    assert 'drawingInfoForm?.addEventListener("submit", saveDrawingInfo)' in script


def test_drawing_information_ocr_only_uses_reliable_first_page_title_block_text() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "const DRAWING_METADATA_MIN_OCR_CONFIDENCE = 0.65;" in script
    assert '"page title"' in script
    assert "const DRAWING_METADATA_OCR_NON_VALUE_LABELS = [" in script
    assert '"stafe symbol"' in script
    assert "const DRAWING_METADATA_PREFER_BELOW_FIELDS = new Set([" in script
    assert "function firstPageTitleBlockOcrItems(ocrItems, pageArtifacts)" in script
    assert "Number(item?.page || 1) === 1 && isReliableDrawingMetadataOcrItem(item)" in script
    assert 'if (item.block === "title_block") {' in script
    assert "box.centerX >= pageWidth * 0.5 && box.centerY >= pageHeight * 0.52" in script
    assert "const titleBlockItems = firstPageTitleBlockOcrItems(ocrItems, pageArtifacts);" in script
    assert "metadataNeighborValue(item, titleBlockItems, field)" in script


def test_drawing_information_has_zh_and_en_translations() -> None:
    translations = (ROOT / "static" / "i18n.js").read_text(encoding="utf-8")

    assert translations.count('"drawingInfo.title"') == 2
    assert '"drawingInfo.title": "图纸信息设置"' in translations
    assert '"drawingInfo.title": "Drawing Information"' in translations
    assert '"drawingInfo.save": "保存并应用"' in translations
    assert '"drawingInfo.save": "Save and Apply"' in translations
