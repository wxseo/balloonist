import base64
import json
import re
import subprocess
from pathlib import Path

import pypdfium2 as pdfium


ROOT = Path(__file__).resolve().parents[1]


def test_bubble_pdf_export_passes_all_pages_in_page_order() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "const artifacts = [...currentArtifacts].sort((a, b) => a.page - b.page);" in script
    assert "renderEditableBubblePdfBlob(artifacts)" in script


def test_editable_bubble_pdf_builder_creates_multiple_pages() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    start = script.index("function buildEditableBubblePdf(pages)")
    end = script.index("\nfunction pdfHighlightCommand", start)
    builder = script[start:end]
    runner = f"""
function pdfNumber(value) {{
  return Number(value).toFixed(3).replace(/\\.?0+$/, "");
}}
{builder}
const bytes = buildEditableBubblePdf([
  {{ imageBytes: "jpeg-page-1", width: 120, height: 80, overlayContent: "q Q" }},
  {{ imageBytes: "jpeg-page-2", width: 200, height: 150, overlayContent: "q Q" }},
]);
process.stdout.write(Buffer.from(bytes).toString("base64"));
"""
    result = subprocess.run(
        ["node", "-e", runner],
        check=True,
        capture_output=True,
        text=True,
    )
    pdf_bytes = base64.b64decode(result.stdout)

    with pdfium.PdfDocument(pdf_bytes) as document:
        assert len(document) == 2
        assert document.get_page_size(0) == (120, 80)
        assert document.get_page_size(1) == (200, 150)


def test_export_highlights_match_workbench_outline_for_angles_and_polygons() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    helpers = []
    for name in (
        "getAnnotationProperty",
        "annotationProperties",
        "sourceBboxToDisplayRect",
        "highlightRectForHit",
        "bboxPolygon",
        "hitPolygon",
        "highlightOutlineForHit",
        "drawHitOutline",
        "drawExportHighlight",
        "rotatePoint",
        "pdfHighlightCommand",
        "pdfNumber",
    ):
        start = script.index(f"function {name}(")
        helpers.append(script[start : script.index("\n}\n", start) + 2])
    runner = "\n".join(helpers) + """
const assert = require("node:assert/strict");
const bbox = [20, 30, 60, 40];
const polygon = [[22, 35], [53, 21], [58, 31], [26, 46]];
for (const [hit, expected] of [
    [{ bbox }, [[20, 30], [60, 30], [60, 40], [20, 40]]],
    [{ bbox, angle: 45 }, [[29.393, 17.322], [57.678, 45.607], [50.607, 52.678], [22.322, 24.393]]],
    [{ bbox, angle: -90 }, [[35, 55], [35, 15], [45, 15], [45, 55]]],
    [{ bbox, angle: 45, properties: { polygon } }, polygon],
]) {
    function canvasPath(draw) {
        const path = [];
        const record = (x, y) => path.push([Number(pdfNumber(x)), Number(pdfNumber(y))]);
        draw({
            save() {}, restore() {}, beginPath() {}, closePath() {}, fill() {}, stroke() {},
            moveTo: record, lineTo: record,
        });
        return path;
    }
    assert.deepEqual(canvasPath(ctx => drawHitOutline(ctx, hit, 1, 1)), expected);
    assert.deepEqual(canvasPath(ctx => drawExportHighlight(ctx, hit, 1)), expected);
    const pdf = pdfHighlightCommand(highlightOutlineForHit(hit, 1, 1), 100, 1);
    const points = Array.from(pdf.matchAll(/^([-\\d.]+) ([-\\d.]+) [ml]$/gm),
        ([, x, y]) => [Number(x), Number(pdfNumber(100 - Number(y)))]);
    assert.deepEqual(points, expected);
    assert(pdf.includes("h B"));
}
"""
    subprocess.run(["node", "-e", runner], check=True, capture_output=True, text=True)


def test_export_bubble_size_uses_the_canvas_to_drawing_ratio() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    start = script.index("function exportDrawingScale(sourceWidth)")
    end = script.index("\nfunction exportStoredBubbleCenter", start)
    scale_function = script[start:end]
    runner = f"""
const activeCanvasFigure = null;
const document = {{ querySelector: () => ({{ clientWidth: 800 }}) }};
{scale_function}
process.stdout.write(String(exportDrawingScale(2400)));
"""
    result = subprocess.run(
        ["node", "-e", runner],
        check=True,
        capture_output=True,
        text=True,
    )

    assert float(result.stdout) == 3
    assert script.count("automaticBubbleBaseSize(hits, 1 / exportScale, 1 / exportScale)") == 2
    assert script.count("chooseBubblePlacement(targetCenter, width, height, targetRects, placedRects, size)") == 2


def test_bubble_size_tracks_typical_annotation_text_height() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    constants = "\n".join(
        re.search(rf"const {name} = [^;]+;", script).group(0)
        for name in ("AUTO_BUBBLE_SIZE_MIN", "AUTO_BUBBLE_SIZE_MAX", "AUTO_BUBBLE_TEXT_RATIO")
    )
    start = script.index("function medianNumber(values)")
    end = script.index("\nfunction currentDisplayBubbleSize", start)
    sizing_functions = script[start:end]
    runner = f"""
{constants}
function getAnnotationProperty(hit, key, fallback) {{
  return hit?.properties?.[key] ?? hit?.[key] ?? fallback;
}}
function isNoteAnnotation(hit) {{ return hit?.annotation_type === "note"; }}
{sizing_functions}
const small = automaticBubbleBaseSize([{{ bbox: [0, 0, 40, 6], angle: 0 }}], 1, 1);
const normal = automaticBubbleBaseSize([
  {{ bbox: [0, 0, 60, 14], angle: 0 }},
  {{ bbox: [0, 0, 70, 16], angle: 0 }},
  {{ bbox: [0, 0, 80, 18], angle: 0 }},
], 1, 1);
const large = automaticBubbleBaseSize([{{ bbox: [0, 0, 80, 30], angle: 0 }}], 1, 1);
const vertical = automaticBubbleBaseSize([{{ bbox: [0, 0, 7, 100], angle: 90 }}], 1, 1);
const noteLines = automaticBubbleBaseSize([{{
  annotation_type: "note",
  bbox: [0, 0, 300, 80],
  properties: {{ ocr_lines: [{{ bbox: [0, 0, 120, 8] }}, {{ bbox: [0, 12, 120, 20] }}] }},
}}], 1, 1);
process.stdout.write(JSON.stringify({{ small, normal, large, vertical, noteLines, empty: automaticBubbleBaseSize([], 1, 1) }}));
"""
    result = subprocess.run(["node", "-e", runner], check=True, capture_output=True, text=True)
    sizes = json.loads(result.stdout)

    assert sizes == {
        "small": 30,
        "normal": 44.8,
        "large": 56,
        "vertical": 30,
        "noteLines": 30,
        "empty": 48,
    }
