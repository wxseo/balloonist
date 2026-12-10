"""Phase 2.3: Dedicated GD&T Feature Control Frame (FCF) track & stacked tolerance spatial subdivision.

- FCF track: splits closed rectangular cells directly via grid lines (structure_recognition.gdt_cells),
  classifies cell 0 with a 14-class ASME Y14.5 / ISO 1101 GD&T symbol classifier, and recognizes
  remaining tolerance & datum cells via local OCR with padding & fine-stroke dilation.
- Stacked tolerance track: applies spatial subdivision (structure_recognition.tolerance_parts) on
  dual-row dimension crops to separate nominal + upper + lower deviations and recombine cleanly.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

import cv2
import numpy as np
from PIL import Image

from app.gdt_vision import (
    classify_control_cell,
    count_symbol_holes,
    normalize_symbol_mask,
    rank_control_symbol_templates,
    symbol_template_distance,
    visual_control_symbol_templates,
    visual_diameter_symbol_template,
)
from app.models import GdtDimensionHit, SegmentationRegion
from app.ocr_providers import get_ocr_provider
from app.preprocess import enhance_fine_stroke_crop
from app.structure_recognition import assemble_candidate, gdt_cells, tolerance_parts


ASME_14_GDT_SYMBOLS: dict[str, str] = {
    "⏤": "straightness",
    "⏥": "flatness",
    "○": "circularity",
    "⌭": "cylindricity",
    "⌒": "profile_line",
    "⌓": "profile_surface",
    "∠": "angularity",
    "⊥": "perpendicularity",
    "⟂": "perpendicularity",
    "∥": "parallelism",
    "⌖": "position",
    "◎": "concentricity",
    "⌯": "symmetry",
    "↗": "circular_runout",
    "⌰": "total_runout",
}


@dataclass(frozen=True)
class SymbolClassification:
    symbol: str | None
    category: str
    confidence: float


def classify_14_gdt_symbol(cell_binary: np.ndarray) -> SymbolClassification:
    """Classify the first FCF cell across all 14 ASME/ISO GD&T control symbols."""
    if cell_binary.size == 0 or min(cell_binary.shape[:2]) < 4:
        return SymbolClassification(None, "geometric_tolerance", 0.0)

    normalized = normalize_symbol_mask(cell_binary)
    if normalized is not None:
        scores = rank_control_symbol_templates(normalized, cell_binary)
        if scores and scores[0][0] <= 0.11:
            dist, best_sym = scores[0]
            # Convert chamfer distance (0..0.12) to calibrated probability (0.98..0.60)
            conf = round(max(0.55, min(0.98, 1.0 - dist * 3.2)), 4)
            return SymbolClassification(
                symbol=best_sym,
                category=ASME_14_GDT_SYMBOLS.get(best_sym, "geometric_tolerance"),
                confidence=conf,
            )

    # Heuristic fallback from gdt_vision
    heuristic_sym = classify_control_cell(cell_binary, allow_heuristic=True)
    if heuristic_sym is not None:
        return SymbolClassification(
            symbol=heuristic_sym,
            category=ASME_14_GDT_SYMBOLS.get(heuristic_sym, "geometric_tolerance"),
            confidence=0.72,
        )
    return SymbolClassification(None, "geometric_tolerance", 0.0)


# OCR misreads a diameter zone sign in FCF tolerance cells as Q/O/& ("Q0.2", "O0.2", "&0,2") or
# double-zero ("00.2"); never match the normal leading zero of a plain decimal like "0.5" or "0,2".
FCF_DIAMETER_MISREAD_RE = re.compile(r"^(?:[QO&]\s*(?=\d|[.,]\d)|0(?=0[.,]\d))", re.IGNORECASE)


def _normalize_fcf_tolerance_cell(text: str) -> str:
    cleaned = text.strip().replace("∅", "⌀")
    return FCF_DIAMETER_MISREAD_RE.sub("⌀", cleaned, count=1)


def _cell_has_leading_diameter_glyph(cell_image: Image.Image) -> bool:
    """Detect a leading ⌀ glyph inside an FCF tolerance cell when OCR drops it (e.g. '⌀0,2' -> '0,2')."""
    gray = cell_image.convert("L")
    if gray.width < 12 or gray.height < 10:
        return False
    up = gray.resize((gray.width * 3, gray.height * 3), Image.Resampling.LANCZOS)
    mask = (np.asarray(up) < 210).astype(np.uint8)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    comps = [
        (
            int(stats[i, cv2.CC_STAT_LEFT]),
            int(stats[i, cv2.CC_STAT_TOP]),
            int(stats[i, cv2.CC_STAT_WIDTH]),
            int(stats[i, cv2.CC_STAT_HEIGHT]),
            i,
        )
        for i in range(1, num)
        if int(stats[i, cv2.CC_STAT_AREA]) >= 30
    ]
    if not comps:
        return False
    comps.sort()
    lx, ly, lw, lh, lid = comps[0]
    if lh < 12 or lw / max(1, lh) < 0.72:
        return False
    sub = (labels[ly : ly + lh, lx : lx + lw] == lid).astype(np.uint8)
    sub_pad = cv2.copyMakeBorder(sub, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=0)
    holes = count_symbol_holes(sub_pad)
    if holes < 1:
        return False
    norm = normalize_symbol_mask(sub_pad)
    if norm is None:
        return False
    dist = symbol_template_distance(norm, visual_diameter_symbol_template())
    # Plain '0' has 1 hole, aspect ~0.55 and dist ~0.053; '⌀' (standalone or touching '0')
    # has aspect >= 0.72, typically 2 holes, and dist <= 0.044.
    return dist <= 0.044 and (holes >= 2 or lw / max(1, lh) >= 0.85)


def _recognize_fcf_row(
    crop: Image.Image,
    row_cells: list[dict[str, Any]],
    page: int,
    provider: Any,
) -> tuple[SymbolClassification, list[str], list[float]] | None:
    if len(row_cells) < 2:
        return None
    # Cell 0: 14-class GD&T symbol classifier
    c0_box = row_cells[0]["bbox"]
    symbol_cell = crop.crop(tuple(c0_box)).convert("L")
    # CAD drawings draw control symbols with hairline grey strokes; upscale first so the
    # stroke stays continuous after thresholding, and keep light grey as ink.
    if symbol_cell.width < 96:
        factor = max(2, 96 // max(1, symbol_cell.width))
        symbol_cell = symbol_cell.resize(
            (symbol_cell.width * factor, symbol_cell.height * factor),
            Image.Resampling.LANCZOS,
        )
    c0_crop = np.asarray(symbol_cell)
    c0_bin = (c0_crop < 235).astype(np.uint8)
    sym_cls = classify_14_gdt_symbol(c0_bin)

    # Remaining cells: tolerance value + datum references via local OCR
    cell_texts: list[str] = [sym_cls.symbol or "?"]
    cell_confs: list[float] = [sym_cls.confidence] if sym_cls.symbol else []

    for col_idx, cell in enumerate(row_cells[1:], start=1):
        sub = crop.crop(tuple(cell["bbox"]))
        enhanced, _ = enhance_fine_stroke_crop(sub, padding_px=10)
        # Upscale small FCF cells for clean recognition
        if enhanced.height < 48:
            scale = max(1.5, 48.0 / max(1, enhanced.height))
            enhanced = enhanced.resize(
                (int(enhanced.width * scale), int(enhanced.height * scale)),
                Image.Resampling.LANCZOS,
            )
        if hasattr(provider, "recognize_array"):
            ocr_boxes = provider.recognize_array(np.asarray(enhanced), page)  # type: ignore[attr-defined]
        else:
            ocr_boxes = []
        txt = "".join(b.text.strip() for b in ocr_boxes).strip()
        if col_idx == 1:
            txt = _normalize_fcf_tolerance_cell(txt)
            if (
                txt
                and txt[0].isdigit()
                and not any(ch in txt for ch in ("⌀", "Ø", "Φ", "φ"))
                and _cell_has_leading_diameter_glyph(sub)
            ):
                txt = f"⌀{txt}"
        cell_texts.append(txt)
        for b in ocr_boxes:
            if b.confidence is not None:
                cell_confs.append(float(b.confidence))

    tol_cell = cell_texts[1] if len(cell_texts) > 1 else ""
    num_match = re.search(r"\d+(?:[.,]\d+)?|[.,]\d+", tol_cell)
    if sym_cls.symbol is None and num_match is None:
        return None
    return sym_cls, cell_texts, cell_confs


def recognize_fcf_region(
    page_image: Image.Image,
    region: SegmentationRegion,
    page: int,
    *,
    provider_name: str = "rapidocr",
) -> GdtDimensionHit | None:
    """Recognize a single (or stacked multi-row) segmented GD&T Feature Control Frame region."""
    if len(region.bbox) != 4:
        return None
    w, h = page_image.size
    x1 = max(0, int(round(region.bbox[0])) - 4)
    y1 = max(0, int(round(region.bbox[1])) - 4)
    x2 = min(w, int(round(region.bbox[2])) + 4)
    y2 = min(h, int(round(region.bbox[3])) + 4)
    if x2 - x1 < 24 or y2 - y1 < 12:
        return None

    crop = page_image.crop((x1, y1, x2, y2)).convert("RGB")
    cells = gdt_cells(crop)
    if not cells:
        return None

    provider = get_ocr_provider(provider_name)
    rows_by_index: dict[int, list[dict[str, Any]]] = {}
    for cell in cells:
        rows_by_index.setdefault(int(cell["row"]), []).append(cell)

    row_results: list[tuple[SymbolClassification, list[str], list[float]]] = []
    for row_idx in sorted(rows_by_index):
        ordered_row = sorted(rows_by_index[row_idx], key=lambda c: c["column"])
        parsed_row = _recognize_fcf_row(crop, ordered_row, page, provider)
        if parsed_row is not None:
            row_results.append(parsed_row)

    if not row_results:
        return None

    primary_sym, primary_cells, _ = row_results[0]
    all_confs = [conf for _, _, confs in row_results for conf in confs]
    row_strings = [" | ".join(t for t in r_cells if t) for _, r_cells, _ in row_results]
    assembled_text = "\n".join(row_strings)

    tol_cell = primary_cells[1] if len(primary_cells) > 1 else ""
    datum_cells = [t.upper() for t in primary_cells[2:] if re.fullmatch(r"[A-Z](?:-[A-Z])?[MLPS]?", t.upper())]
    num_match = re.search(r"\d+(?:[.,]\d+)?|[.,]\d+", tol_cell)
    nominal = num_match.group(0).replace(",", ".") if num_match else None
    diam_zone = any(ch in tol_cell for ch in ("⌀", "Ø", "Φ", "φ"))
    avg_conf = round(sum(all_confs) / len(all_confs), 4) if all_confs else 0.72

    return GdtDimensionHit(
        bubble_number=1,
        page=page,
        text=assembled_text,
        category=primary_sym.category,
        annotation_type="geometric_tolerance",
        nominal=nominal,
        gdt_symbol=primary_sym.symbol,
        datums=" ".join(datum_cells) if datum_cells else None,
        bbox=[round(float(region.bbox[0]), 2), round(float(region.bbox[1]), 2), round(float(region.bbox[2]), 2), round(float(region.bbox[3]), 2)],
        source_text=assembled_text,
        properties={
            "source_route": "fcf_cell_track",
            "gdt_diameter_zone": diam_zone,
            "fcf_cells": primary_cells,
            "fcf_rows": [r_cells for _, r_cells, _ in row_results],
            "ocr_confidence": avg_conf,
            "confidence": avg_conf,
        },
    )


def recognize_fcf_regions(
    image_path: Path,
    regions: list[SegmentationRegion],
    page: int,
    *,
    provider_name: str = "rapidocr",
) -> list[GdtDimensionHit]:
    """Run dedicated FCF track across all segmented gdt_frame regions on a page."""
    fcf_regions = [r for r in regions if r.kind == "gdt_frame"]
    if not fcf_regions:
        return []
    hits: list[GdtDimensionHit] = []
    with Image.open(image_path) as image:
        rgb = image.convert("RGB")
        for region in fcf_regions:
            hit = recognize_fcf_region(rgb, region, page, provider_name=provider_name)
            if hit is not None:
                hits.append(hit)
    return hits


def subdivide_stacked_tolerance_crop(
    crop: Image.Image,
    page: int,
    *,
    provider_name: str = "rapidocr",
) -> dict[str, Any] | None:
    """Spatial subdivision for dual-row stacked tolerance boxes: nominal + upper + lower."""
    parts = tolerance_parts(crop)
    if len(parts) != 3:
        return None
    provider = get_ocr_provider(provider_name)
    if not hasattr(provider, "recognize_array"):
        return None

    recognized_parts: list[dict[str, Any]] = []
    for part in parts:
        sub = crop.crop(tuple(part["bbox"])).convert("RGB")
        enhanced, _ = enhance_fine_stroke_crop(sub, padding_px=10)
        if enhanced.height < 44:
            scale = max(1.5, 44.0 / max(1, enhanced.height))
            enhanced = enhanced.resize(
                (int(enhanced.width * scale), int(enhanced.height * scale)),
                Image.Resampling.LANCZOS,
            )
        boxes = provider.recognize_array(np.asarray(enhanced), page)  # type: ignore[attr-defined]
        text = "".join(b.text.strip() for b in boxes).strip()
        recognized_parts.append({**part, "text": text})

    return assemble_candidate("dimension_callout", recognized_parts)
