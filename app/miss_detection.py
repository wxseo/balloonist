from __future__ import annotations

import re

from app.models import InspectionItemV2, TextBox


NEGATIVE_CONTEXT_RE = re.compile(r"\b(?:SCALE|SHEET|PAGE|REV|DWG|DRAWING|图号|比例|页码|版本|BOM)\b", re.I)


def find_suspected_misses(
    ocr_items: list[TextBox],
    inspection_items: list[InspectionItemV2],
    *,
    overlap_threshold: float = 0.45,
) -> list[dict[str, object]]:
    by_page: dict[int, list[list[float]]] = {}
    for item in inspection_items:
        geometry = item.geometry
        if len(geometry.bbox) != 4:
            continue
        by_page.setdefault(item.page, []).append(
            [
                geometry.bbox[0] * geometry.page_width,
                geometry.bbox[1] * geometry.page_height,
                geometry.bbox[2] * geometry.page_width,
                geometry.bbox[3] * geometry.page_height,
            ]
        )

    misses = []
    for index, item in enumerate(ocr_items, start=1):
        text = " ".join(item.text.split())
        if item.block == "title_block" or len(item.bbox) != 4:
            continue
        if not any(character.isdigit() for character in text) or NEGATIVE_CONTEXT_RE.search(text):
            continue
        if not looks_like_engineering_candidate(text):
            continue
        if any(overlap_over_smaller(item.bbox, bbox) >= overlap_threshold for bbox in by_page.get(item.page, [])):
            continue
        misses.append(
            {
                "id": f"suspected-miss-p{item.page}-{index}",
                "page": item.page,
                "reason": "uncovered_ocr_engineering_candidate",
                "text": text,
                "bbox": [float(value) for value in item.bbox],
                "confidence": item.confidence,
            }
        )
    return misses


def looks_like_engineering_candidate(text: str) -> bool:
    compact = text.replace(" ", "")
    if re.search(r"[⌀ØΦRrM]\s*\d|\d\s*(?:±|\+/-|°)|(?:Ra|Rz|Rq|Rt)\s*\d", compact, re.I):
        return True
    return bool(re.fullmatch(r"[([]?\d+(?:[.,]\d+)?(?:\s*[+\-]\s*\d+(?:[.,]\d+)?)?[)\]]?", text.strip()))


def overlap_over_smaller(left: list[float], right: list[float]) -> float:
    x1 = max(left[0], right[0])
    y1 = max(left[1], right[1])
    x2 = min(left[2], right[2])
    y2 = min(left[3], right[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    left_area = max(0.0, left[2] - left[0]) * max(0.0, left[3] - left[1])
    right_area = max(0.0, right[2] - right[0]) * max(0.0, right[3] - right[1])
    return intersection / max(1.0, min(left_area, right_area))
