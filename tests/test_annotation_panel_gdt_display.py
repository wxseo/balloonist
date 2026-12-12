from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_position_tolerance_uses_the_same_control_frame_as_other_gdt_rows() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "appendAnnotationDisplay(dimensionCell, hit);" in script
    assert "function createGdtControlFrame(hit)" in script
    assert "positionTolerancePanelText" not in script


def test_gdt_symbols_use_the_bundled_y145_font() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    config = (ROOT / "static" / "annotation-form-config.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    assert "function appendGdtStyledText" in script
    assert "GDT_FONT_GLYPH_BY_SYMBOL" in config
    assert 'font-family: "Y14.5 Symbols"' in styles
    assert 'url("/static/fonts/Y14.5-2018.ttf")' in styles


def test_annotation_panel_script_cache_version_is_updated() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")

    assert '/static/app.js?v=20261212-rotated-export-v1' in html
    assert '/static/styles.css?v=20261212-export-error-v1' in html


def test_canvas_toolbar_wraps_controls_without_wrapping_button_text() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "workbench-prototype.css").read_text(encoding="utf-8")

    assert '/static/workbench-prototype.css?v=20260822-brand-home-link-v1' in html
    assert "flex-wrap: wrap;" in styles
    assert ".canvas-toolbar > * {\n  flex-shrink: 0;" in styles
    assert ".canvas-toolbar button,\n.canvas-toolbar label,\n.canvas-toolbar span {" in styles
    assert "white-space: nowrap;" in styles


def test_bubble_export_menu_stays_above_canvas_overlays() -> None:
    base_styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
    workbench_styles = (ROOT / "static" / "workbench-prototype.css").read_text(encoding="utf-8")

    assert ".canvas-fixed-controls {\n  position: absolute;\n  inset: 0;\n  z-index: 18;" in base_styles
    assert ".canvas-toolbar {\n  position: relative;\n  z-index: 19;" in workbench_styles


def test_annotation_tool_modals_mount_at_document_root_and_share_the_workbench_shell() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "workbench-prototype.css").read_text(encoding="utf-8")

    assert "[bulkGageModal, bubbleSortModal, categoryFilterModal].forEach((modal) => {" in script
    assert "document.body.append(modal);" in script
    assert ".modal-overlay:is(.bubble-sort-overlay, .bulk-gage-overlay, .category-filter-overlay)" in styles
    assert ".modal-dialog:is(.bubble-sort-dialog, .bulk-gage-dialog, .category-filter-dialog)" in styles
    assert "border-radius: 18px;" in styles


def test_manual_display_text_is_saved_without_bypassing_gdt_control_frames() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'return editDimensionText.value.trim() || buildAnnotationDisplayTextFromForm();' in script
    assert 'properties.display_text_manual = true' in script
    assert 'if (getAnnotationProperty(hit, "display_text_manual", false)) {' in script
    assert script.index("const frame = createGdtControlFrame(hit);") < script.index(
        'if (getAnnotationProperty(hit, "display_text_manual", false)) {'
    )
    assert "appendGdtStyledText(container, hit.text || fallbackText);" not in script
    assert 'editDimensionText.dataset.manual = "false"' in script


def test_manual_gdt_recognition_preserves_compact_datums() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'datums: isGeometricTolerance ? hit.datums || datumsFromText(hit.text) || null : null' in script
    assert 'const compactDatumMatch = source.replace(/\\s+/g, "").match(' in script
    assert 'return [...compactDatums].join(" ")' in script


def test_gdt_common_datum_chain_is_preserved_as_one_frame_cell() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert '([A-Z](?:-[A-Z]){1,3})$/i' in script
    assert 'return commonDatumMatch[1].toUpperCase();' in script


def test_positive_lower_deviation_keeps_its_sign_in_display_text() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'lower.startsWith("+") || lower.startsWith("-")' in script


def test_gdt_editor_symbol_preview_is_removed() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    assert 'id="edit-dimension-preview"' not in html
    assert "renderEditDimensionPreview" not in script
    assert ".annotation-text-preview" not in styles


def test_long_dimension_text_stays_on_one_line() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    assert 'dimensionCell.title = hit.text || "";' in script
    assert ".gdt-table td.dimension-cell {" in styles
    assert "text-overflow: ellipsis;" in styles
    assert "white-space: nowrap;" in styles


def test_gdt_dimension_uses_upper_and_lower_tolerance_columns() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    assert "const expandedGdtDimension = isGdtControlFrameHit(hit);" in script
    assert 'dimensionCell.classList.add("gdt-expanded-dimension");' in script
    assert "dimensionCell.colSpan = 3;" in script
    assert "if (!expandedGdtDimension) {" in script
    assert ".gdt-table td.dimension-cell.gdt-expanded-dimension" in styles
    assert "text-overflow: clip;" in styles


def test_native_gdt_category_select_uses_unicode_symbols() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    assert "return normalizedLabel.startsWith(symbol) ? normalizedLabel : `${symbol} ${normalizedLabel}`;" in script
    assert "const displayGlyph = config?.categoryToFontGlyph" not in script
    assert '#edit-category.gdt-symbol-select {\n  font-family: inherit;' in styles


def test_dimension_symbols_are_visible_in_annotation_panel() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "container.textContent = dimensionPanelNominal(hit)" in script
    assert 'const quantity = Number(hit?.quantity) >= 2 ? `${hit.quantity}×` : ""' in script
    assert 'return `${quantity}${prefix}${hit.nominal}`' in script
    assert 'return `${quantity}R${hit.nominal}`' in script
    assert 'return `${quantity}${hit.nominal}°`' in script
    assert 'return `${quantity}C${hit.nominal}`' in script
    assert 'return `${quantity}[${hit.nominal}${angleUnitSymbol(hit)}]`' in script
    assert 'upperCell.textContent = tolerancePanelText(hit.upper, hit)' in script
    assert 'lowerCell.textContent = tolerancePanelText(hit.lower, hit)' in script
    assert 'return type === "angle" ? "°" : ""' in script


def test_open_drawing_persists_across_page_reload() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "coss-ui.css").read_text(encoding="utf-8")

    assert 'document.body.classList.add("coss-restoring-job");' in html
    assert "body.coss-restoring-job #idle-state" in styles
    assert "function readJobStateFromUrl()" in script
    assert "function syncActiveJobUrl(jobId, pageNumber = null)" in script
    assert "await openHistoryJob(jobId, { initialPage: page, restoreFromUrl: true });" in script


def test_sample_drawing_stays_visible_offers_instant_open_and_respects_engine() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    translations = (ROOT / "static" / "i18n.js").read_text(encoding="utf-8")

    assert 'id="sample-history-confirm-open"' in html
    assert '"sampleHistory.openExisting": "直接打开"' in translations
    assert '"sampleHistory.openExisting": "Open existing"' in translations
    assert "idleSampleButton.hidden = false;" in script
    assert "async function openExistingSampleHistory()" in script
    assert "const sampleRoute = availableOcrProviders.includes(\"qwen3_vl_30b_a3b\")" not in script
