"""Channel B: Vector PDF 3-layer text & geometry mining via PyMuPDF.

Extracts and coordinate-deduplicates all three PDF text layers specified in Layer 1:
1. Visible selectable text layer (``vector_pdf_text``)
2. PDF annotation/comment objects (``vector_pdf_shx_comment``, AutoCAD ``PDFSHX=1``)
3. Render Mode 3 invisible hidden text layer (``vector_pdf_render_mode_3``, AutoCAD 2024+ ``PDFSHX=2``)

Also inspects ``page.get_drawings()`` to quantify vector geometry and detect boxed
basic dimensions (理论正确尺寸). Falls back to Channel C when all three text layers
are empty/insufficient (e.g. exploded SHX strokes exported with ``PDFSHX=0``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import re
from typing import Any
import unicodedata

import pymupdf

from app.config import PDF_RENDER_DPI
from app.ingest.dxf_reader import AUTOCAD_GDT_FONT_MAP
from app.models import TextBox
from app.pdf import resolve_page_render_dpis

# A sheet with this many vector paths but fewer numeric strings has its dimensions drawn as outlines.
OUTLINED_TEXT_MIN_DRAWINGS = 1000
OUTLINED_TEXT_MIN_NUMERIC_ITEMS = 5
GDT_FONT_NAME_RE = re.compile(r"(?:am)?gdt", re.IGNORECASE)
SHX_LEADING_DIAMETER_RE = re.compile(r"^((?:\d{1,2}\s*[xX×]\s*)?)n(?=\s*\d)")
SHX_GDT_FRAME_LEAD_RE = re.compile(r"^([a-hkrtuj])(?=\s*(?:\||n?\s*\d))")
PROSE_WORD_RE = re.compile(r"[A-Za-z]{3,}")
FILENAME_LIKE_RE = re.compile(r"^[A-Za-z0-9]+(?:_[A-Za-z0-9]+){2,}$")


def _looks_like_vector_dimension_text(text: str) -> bool:
    """True when a PDF text item resembles an actual engineering dimension rather than title/note prose."""
    cleaned = (text or "").strip()
    if not cleaned or len(cleaned) > 28 or not any(ch.isdigit() for ch in cleaned):
        return False
    if FILENAME_LIKE_RE.fullmatch(cleaned):
        return False
    # Title/header sentences ("Test Model 1", "NIST PMI Test Models - 2012") carry multiple prose words
    if len(PROSE_WORD_RE.findall(cleaned)) >= 2:
        return False
    return True


def is_garbled_pdf_text(text: str) -> bool:
    """Detect missing-ToUnicode garbled spans (Private Use Area / replacement chars / control noise)."""
    compact = [ch for ch in (text or "") if not ch.isspace()]
    if not compact:
        return True
    bad = 0
    for ch in compact:
        code = ord(ch)
        if (
            ch == "\ufffd"
            or 0xE000 <= code <= 0xF8FF
            or 0xF0000 <= code <= 0xFFFFD
            or 0x100000 <= code <= 0x10FFFD
            or (code < 0x20 and ch not in "\t\n\r")
        ):
            bad += 1
    return (bad / len(compact)) > 0.25


def decode_gdt_font_span(text: str, font_name: str) -> str:
    """Decode characters encoded with AutoCAD GDT / AMGDT SHX fonts."""
    if not text or not font_name or GDT_FONT_NAME_RE.search(font_name) is None:
        return text
    return "".join(AUTOCAD_GDT_FONT_MAP.get(ch.lower(), ch) for ch in text)


def decode_shx_comment_heuristic(text: str, *, inside_rect: bool = False) -> tuple[str, bool]:
    """Contextual GDT heuristic mapping for PDFSHX=1 annotations (which carry no font metadata)."""
    if not text:
        return text, False
    mapped = text
    changed = False

    def _replace_diam(match: re.Match[str]) -> str:
        nonlocal changed
        changed = True
        return f"{match.group(1)}⌀"

    mapped = SHX_LEADING_DIAMETER_RE.sub(_replace_diam, mapped, count=1)
    if inside_rect or "|" in mapped:
        m = SHX_GDT_FRAME_LEAD_RE.match(mapped)
        if m is not None and m.group(1) in AUTOCAD_GDT_FONT_MAP:
            mapped = AUTOCAD_GDT_FONT_MAP[m.group(1)] + mapped[1:]
            changed = True
            # Also decode a diameter 'n' right after the control symbol / pipe (e.g. "j | n0.05 | A")
            mapped_diam = re.sub(r"(\|\s*)n(?=\d)", r"\1⌀", mapped)
            if mapped_diam != mapped:
                mapped = mapped_diam
    return mapped, changed


def _extract_render_mode_3_bboxes(page: pymupdf.Page) -> list[list[float]]:
    """Collect PDF-space bboxes of Text Rendering Mode 3 traces (AutoCAD PDFSHX=2)."""
    try:
        traces = page.get_texttrace()
    except Exception:
        return []
    boxes: list[list[float]] = []
    for trace in traces:
        if trace.get("type") != 3:
            continue
        bbox = trace.get("bbox")
        if bbox and len(bbox) == 4:
            boxes.append([float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])])
    return boxes


def _span_is_render_mode_3(span: dict[str, Any], rm3_boxes: list[list[float]]) -> bool:
    """True when the span matches a Render Mode 3 (type==3) trace from get_texttrace()."""
    raw_bbox = span.get("bbox")
    if raw_bbox and len(raw_bbox) == 4 and rm3_boxes:
        sb = [float(raw_bbox[0]), float(raw_bbox[1]), float(raw_bbox[2]), float(raw_bbox[3])]
        cx, cy = (sb[0] + sb[2]) / 2.0, (sb[1] + sb[3]) / 2.0
        for rb in rm3_boxes:
            if rb[0] - 1.5 <= cx <= rb[2] + 1.5 and rb[1] - 1.5 <= cy <= rb[3] + 1.5:
                if _overlap_over_smaller(sb, rb) >= 0.35:
                    return True
    return False


@dataclass
class ExtractedPdfText:
    page: int
    text: str
    bbox: list[float]  # scaled to rendered image pixel coordinates
    source_route: str  # vector_pdf_text | vector_pdf_shx_comment | vector_pdf_render_mode_3
    rotation_deg: float = 0.0
    is_basic: bool = False


@dataclass
class VectorPdfPageResult:
    page: int
    items: list[ExtractedPdfText] = field(default_factory=list)
    text_boxes: list[TextBox] = field(default_factory=list)
    layer_counts: dict[str, int] = field(default_factory=dict)
    drawing_count: int = 0
    vector_rects: list[list[float]] = field(default_factory=list)
    fallback_to_raster: bool = False


def _normalize_dedupe_text(text: str) -> str:
    norm = unicodedata.normalize("NFKC", text or "").upper()
    norm = norm.translate(str.maketrans({"Ø": "⌀", "Φ": "⌀", "φ": "⌀", "∅": "⌀"}))
    return re.sub(r"\s+", "", norm)


def _bbox_iou(a: list[float], b: list[float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    area_a = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / max(1e-6, area_a + area_b - inter)


def _centroid_distance(a: list[float], b: list[float]) -> float:
    ax, ay = (a[0] + a[2]) / 2.0, (a[1] + a[3]) / 2.0
    bx, by = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
    return math.hypot(ax - bx, ay - by)


def _line_angle_deg(line_dir: tuple[float, float] | list[float] | None) -> float:
    if not line_dir or len(line_dir) < 2:
        return 0.0
    dx, dy = float(line_dir[0]), float(line_dir[1])
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return 0.0
    angle = math.degrees(math.atan2(dy, dx))
    while angle >= 90.0:
        angle -= 180.0
    while angle < -90.0:
        angle += 180.0
    return round(angle, 2)


def _extract_vector_rectangles(page: pymupdf.Page, scale: float) -> tuple[int, list[list[float]]]:
    """Extract drawing count and closed small-to-medium rectangles (for basic dimension boxes)."""
    drawings = page.get_drawings()
    page_w = max(1.0, page.rect.width * scale)
    page_h = max(1.0, page.rect.height * scale)
    page_area = page_w * page_h
    rects: list[list[float]] = []

    for item in drawings:
        rect = item.get("rect")
        if rect is None:
            continue
        x1 = float(rect.x0) * scale
        y1 = float(rect.y0) * scale
        x2 = float(rect.x1) * scale
        y2 = float(rect.y1) * scale
        w = x2 - x1
        h = y2 - y1
        if w < 10.0 or h < 8.0:
            continue
        area = w * h
        # Candidate basic-dimension frame: small closed rectangle (not full drawing border)
        if area > page_area * 0.025:
            continue
        sub_items = item.get("items") or []
        is_rect_primitive = any(sub and sub[0] == "re" for sub in sub_items)
        is_four_line_box = len(sub_items) == 4 and all(sub and sub[0] == "l" for sub in sub_items)
        if is_rect_primitive or is_four_line_box:
            rects.append([round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)])

    return len(drawings), rects


def _is_enclosed_in_basic_box(bbox: list[float], rects: list[list[float]]) -> bool:
    """Return True if a dimension text bbox is tightly enclosed inside a vector rectangle."""
    if len(bbox) != 4:
        return False
    bw = max(1.0, bbox[2] - bbox[0])
    bh = max(1.0, bbox[3] - bbox[1])
    for rect in rects:
        rw = rect[2] - rect[0]
        rh = rect[3] - rect[1]
        if rw <= 0 or rh <= 0:
            continue
        # Must enclose the text with tight margin (basic dimension frame, not a big table cell)
        if (
            rect[0] <= bbox[0] + 3.0
            and rect[1] <= bbox[1] + 3.0
            and rect[2] >= bbox[2] - 3.0
            and rect[3] >= bbox[3] - 3.0
            and rw <= bw * 2.4 + 24.0
            and rh <= bh * 2.4 + 20.0
        ):
            return True
    return False


def _overlap_over_smaller(a: list[float], b: list[float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    area_a = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / min(area_a, area_b)


def _strip_symbol_noise(key: str) -> str:
    return re.sub(r"[⌀?\ufffd·•]", "", key)


def _fuse_and_deduplicate_layers(items: list[ExtractedPdfText]) -> list[ExtractedPdfText]:
    """Fuse visible, PDFSHX=1 comment, and PDFSHX=2 render-mode-3 items by coordinates."""
    priority = {
        "vector_pdf_text": 4,
        "vector_pdf_render_mode_3": 3,
        "vector_pdf_shx_comment": 2,
        "vector_pdf_shx_comment_heuristic": 1,
    }
    ordered = sorted(items, key=lambda x: (-priority.get(x.source_route, 0), x.bbox[1], x.bbox[0]))
    fused: list[ExtractedPdfText] = []

    for candidate in ordered:
        cand_key = _normalize_dedupe_text(candidate.text)
        if not cand_key:
            continue
        cand_core = _strip_symbol_noise(cand_key)
        duplicate = False
        for idx, existing in enumerate(fused):
            exist_key = _normalize_dedupe_text(existing.text)
            exist_core = _strip_symbol_noise(exist_key)
            if exist_key != cand_key and (not cand_core or exist_core != cand_core):
                continue
            iou = _bbox_iou(candidate.bbox, existing.bbox)
            oos = _overlap_over_smaller(candidate.bbox, existing.bbox)
            max_dim = max(
                18.0,
                existing.bbox[2] - existing.bbox[0],
                existing.bbox[3] - existing.bbox[1],
                candidate.bbox[2] - candidate.bbox[0],
                candidate.bbox[3] - candidate.bbox[1],
            )
            if iou >= 0.25 or oos >= 0.35 or _centroid_distance(candidate.bbox, existing.bbox) <= max_dim * 0.85:
                existing_corrupt = "?" in existing.text or "\ufffd" in existing.text
                candidate_corrupt = "?" in candidate.text or "\ufffd" in candidate.text
                if (existing_corrupt and not candidate_corrupt) or (
                    "⌀" in cand_key and "⌀" not in exist_key
                ):
                    fused[idx] = ExtractedPdfText(
                        page=existing.page,
                        text=candidate.text,
                        bbox=existing.bbox,
                        source_route=candidate.source_route,
                        rotation_deg=existing.rotation_deg or candidate.rotation_deg,
                        is_basic=existing.is_basic or candidate.is_basic,
                    )
                elif candidate.is_basic:
                    existing.is_basic = True
                duplicate = True
                break
        if not duplicate:
            fused.append(candidate)

    fused.sort(key=lambda x: (x.bbox[1], x.bbox[0]))
    return fused


def extract_vector_pdf_pages(
    path: Path,
    *,
    dpi: int = PDF_RENDER_DPI,
    selected_pages: list[int] | None = None,
) -> dict[int, VectorPdfPageResult]:
    """Extract all 3 text layers + vector geometry from a PDF using PyMuPDF."""
    if path.suffix.lower() != ".pdf":
        return {}

    results: dict[int, VectorPdfPageResult] = {}
    # Same per-page DPI as the rendered page images, so bboxes line up on large sheets.
    page_dpis = resolve_page_render_dpis(path, dpi, selected_pages)

    with pymupdf.open(str(path)) as doc:
        page_numbers = selected_pages or list(range(1, len(doc) + 1))
        for page_number in page_numbers:
            if page_number < 1 or page_number > len(doc):
                continue
            page = doc[page_number - 1]
            scale = page_dpis.get(page_number, dpi) / 72.0
            drawing_count, vector_rects = _extract_vector_rectangles(page, scale)

            raw_items: list[ExtractedPdfText] = []
            counts = {
                "vector_pdf_text": 0,
                "vector_pdf_shx_comment": 0,
                "vector_pdf_shx_comment_heuristic": 0,
                "vector_pdf_render_mode_3": 0,
                "garbled_skipped": 0,
            }

            # Layers 1 & 3: visible selectable text + Render Mode 3 invisible hidden text (PDFSHX=2)
            # Detect Render Mode 3 via get_texttrace() (type == 3) instead of span alpha (Spec Appendix A-2).
            rm3_boxes = _extract_render_mode_3_bboxes(page)
            text_dict = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT)
            for block in text_dict.get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    spans = line.get("spans", [])
                    if not spans:
                        continue
                    angle = _line_angle_deg(line.get("dir"))
                    # Group contiguous spans on the same line sharing visibility mode
                    buckets: dict[str, list[tuple[dict[str, Any], str]]] = {
                        "vector_pdf_text": [],
                        "vector_pdf_render_mode_3": [],
                    }
                    for span in spans:
                        raw_text = str(span.get("text") or "")
                        if not raw_text.strip():
                            continue
                        font_name = str(span.get("font") or "")
                        decoded_text = decode_gdt_font_span(raw_text, font_name)
                        is_rm3 = _span_is_render_mode_3(span, rm3_boxes)
                        route = "vector_pdf_render_mode_3" if is_rm3 else "vector_pdf_text"
                        buckets[route].append((span, decoded_text))

                    for route, route_entries in buckets.items():
                        if not route_entries:
                            continue
                        joined = re.sub(r"\s+", " ", "".join(t for _, t in route_entries)).strip()
                        if not joined:
                            continue
                        if is_garbled_pdf_text(joined):
                            counts["garbled_skipped"] += 1
                            continue
                        route_spans = [s for s, _ in route_entries]
                        xs0 = [float(s["bbox"][0]) * scale for s in route_spans]
                        ys0 = [float(s["bbox"][1]) * scale for s in route_spans]
                        xs1 = [float(s["bbox"][2]) * scale for s in route_spans]
                        ys1 = [float(s["bbox"][3]) * scale for s in route_spans]
                        bbox = [round(min(xs0), 2), round(min(ys0), 2), round(max(xs1), 2), round(max(ys1), 2)]
                        is_basic = _is_enclosed_in_basic_box(bbox, vector_rects)
                        raw_items.append(
                            ExtractedPdfText(
                                page=page_number,
                                text=joined,
                                bbox=bbox,
                                source_route=route,
                                rotation_deg=angle,
                                is_basic=is_basic,
                            )
                        )
                        counts[route] += 1

            # Layer 2: PDF annotation/comment objects (AutoCAD PDFSHX=1)
            annots = page.annots()
            if annots is not None:
                for annot in annots:
                    info = annot.info or {}
                    content = re.sub(r"\s+", " ", str(info.get("content") or "")).strip()
                    if not content:
                        continue
                    if is_garbled_pdf_text(content):
                        counts["garbled_skipped"] += 1
                        continue
                    rect = annot.rect
                    bbox = [
                        round(float(rect.x0) * scale, 2),
                        round(float(rect.y0) * scale, 2),
                        round(float(rect.x1) * scale, 2),
                        round(float(rect.y1) * scale, 2),
                    ]
                    if bbox[2] <= bbox[0]:
                        bbox[2] = bbox[0] + 12.0
                    if bbox[3] <= bbox[1]:
                        bbox[3] = bbox[1] + 12.0
                    is_basic = _is_enclosed_in_basic_box(bbox, vector_rects)
                    mapped_content, used_heuristic = decode_shx_comment_heuristic(content, inside_rect=is_basic)
                    comment_route = "vector_pdf_shx_comment_heuristic" if used_heuristic else "vector_pdf_shx_comment"
                    raw_items.append(
                        ExtractedPdfText(
                            page=page_number,
                            text=mapped_content,
                            bbox=bbox,
                            source_route=comment_route,
                            rotation_deg=0.0,
                            is_basic=is_basic,
                        )
                    )
                    counts[comment_route] += 1

            fused = _fuse_and_deduplicate_layers(raw_items)
            total_chars = sum(len(item.text) for item in fused)
            has_numeric_content = any(any(ch.isdigit() for ch in item.text) for item in fused)
            dim_like_items = sum(1 for item in fused if _looks_like_vector_dimension_text(item.text))
            # Fall back to Channel C if all 3 layers are empty or lack real engineering text, or when a
            # geometry-heavy sheet carries only title-block/note prose with digits (e.g. "Test Model 1",
            # "nist_ctc_01_asme1_rd"): its dimension text was exported as outlines (SHX/CAD -> curves).
            fallback = (
                len(fused) == 0
                or (total_chars < 6 and not has_numeric_content)
                or (dim_like_items < OUTLINED_TEXT_MIN_NUMERIC_ITEMS and drawing_count >= OUTLINED_TEXT_MIN_DRAWINGS)
            )

            text_boxes = [
                TextBox(
                    page=item.page,
                    text=item.text,
                    confidence=1.0,
                    bbox=item.bbox,
                    block="body",
                )
                for item in fused
            ]
            results[page_number] = VectorPdfPageResult(
                page=page_number,
                items=fused,
                text_boxes=text_boxes,
                layer_counts=counts,
                drawing_count=drawing_count,
                vector_rects=vector_rects,
                fallback_to_raster=fallback,
            )

    return results
