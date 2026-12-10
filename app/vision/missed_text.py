"""Recover text the page-level OCR detector missed: uncovered, character-sized ink → local OCR.

Full-page text detection drops isolated short labels ("2", "50"), thin vertical text and text crowded by
dimension lines. Every such label is still a small cluster of character-sized ink blobs that no OCR box
covers. Those clusters are cropped, enlarged and read again by RapidOCR one by one; readings with digits
and enough confidence become new text boxes (the crop VLM re-read, when enabled, then reads them again).
Title tables, feature control frames and the area outside the drawing frame are skipped.
"""

from __future__ import annotations

from pathlib import Path
import re
import statistics
import time
from typing import Callable

import cv2
import numpy as np

from app.models import SegmentationRegion, TextBox

IGNORED_REGION_KINDS = {"frame_zone", "table", "gdt_frame"}
DIGIT_RE = re.compile(r"\d")
TARGET_TEXT_HEIGHT_PX = 40
MIN_CONFIDENCE = 0.75

OcrArrayFn = Callable[[np.ndarray], list[TextBox]]


def estimate_text_height(items: list[TextBox], image_shape: tuple[int, int]) -> float:
    """Median height of numeric OCR text (the short side, so vertical text counts too)."""
    heights = [
        min(item.bbox[2] - item.bbox[0], item.bbox[3] - item.bbox[1])
        for item in items
        if len(item.bbox) == 4 and DIGIT_RE.search(item.text)
    ]
    heights = [h for h in heights if h > 4]
    if len(heights) >= 3:
        return float(statistics.median(heights))
    return max(12.0, min(image_shape) * 0.012)


def _searchable_ink(
    gray: np.ndarray,
    items: list[TextBox],
    regions: list[SegmentationRegion],
    text_height: float,
) -> np.ndarray:
    _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    height, width = ink.shape
    frame = max(
        (r.bbox for r in regions if r.kind == "frame" and len(r.bbox) == 4),
        key=lambda b: (b[2] - b[0]) * (b[3] - b[1]),
        default=None,
    )
    if frame is not None:
        keep = np.zeros_like(ink)
        x1, y1, x2, y2 = (int(round(v)) for v in frame)
        keep[max(0, y1) : min(height, y2), max(0, x1) : min(width, x2)] = 1
        ink = ink * keep
    margin = int(round(0.3 * text_height))
    for bbox in [r.bbox for r in regions if r.kind in IGNORED_REGION_KINDS and len(r.bbox) == 4] + [
        item.bbox for item in items if len(item.bbox) == 4
    ]:
        x1, y1, x2, y2 = (int(round(v)) for v in bbox)
        ink[max(0, y1 - margin) : min(height, y2 + margin), max(0, x1 - margin) : min(width, x2 + margin)] = 0
    return ink


def find_uncovered_text_groups(
    gray: np.ndarray,
    items: list[TextBox],
    regions: list[SegmentationRegion],
    text_height: float,
    max_groups: int = 200,
) -> list[list[int]]:
    """Bounding boxes of uncovered clusters of character-sized ink blobs."""
    ink = _searchable_ink(gray, items, regions, text_height)
    count, _, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    chars = np.zeros_like(ink)
    char_boxes: list[list[int]] = []
    for index in range(1, count):
        x, y, w, h, area = (int(v) for v in stats[index])
        long_side, short_side = max(w, h), min(w, h)
        if not 0.35 * text_height <= long_side <= 1.4 * text_height or short_side < 2:
            continue
        if area < 0.03 * text_height * text_height:
            continue
        char_boxes.append([x, y, x + w, y + h])
        chars[y : y + h, x : x + w] = 255
    if not char_boxes:
        return []
    reach = max(3, int(round(0.5 * text_height)))
    grouped = cv2.dilate(chars, cv2.getStructuringElement(cv2.MORPH_RECT, (reach, reach)))
    group_count, _, group_stats, _ = cv2.connectedComponentsWithStats(grouped, connectivity=8)
    groups: list[tuple[int, list[int]]] = []
    for index in range(1, group_count):
        gx, gy, gw, gh, _ = (int(v) for v in group_stats[index])
        members = [b for b in char_boxes if b[0] >= gx and b[1] >= gy and b[2] <= gx + gw and b[3] <= gy + gh]
        if not 1 <= len(members) <= 12:
            continue
        box = [min(b[0] for b in members), min(b[1] for b in members), max(b[2] for b in members), max(b[3] for b in members)]
        long_side, short_side = max(box[2] - box[0], box[3] - box[1]), min(box[2] - box[0], box[3] - box[1])
        if long_side > 10 * text_height or short_side > 2.6 * text_height:
            continue
        if len(members) == 1:
            ratio = long_side / max(1, short_side)
            if not 1.1 <= ratio <= 3.5:  # a lone digit, not a dot, tick or line stub
                continue
        groups.append((len(members), box))
    groups.sort(key=lambda entry: -entry[0])
    return [box for _, box in groups[:max_groups]]


def _overlap_ratio(first: list[float], second: list[float]) -> float:
    """Intersection over the smaller box."""
    x1, y1 = max(first[0], second[0]), max(first[1], second[1])
    x2, y2 = min(first[2], second[2]), min(first[3], second[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    smaller = min((first[2] - first[0]) * (first[3] - first[1]), (second[2] - second[0]) * (second[3] - second[1]))
    return inter / max(1e-6, smaller)


def _default_ocr() -> OcrArrayFn:
    from app.ocr_providers import get_ocr_provider

    provider = get_ocr_provider("rapidocr")
    return lambda array: provider.recognize_array(array, 1)  # type: ignore[attr-defined]


def _to_page(point: tuple[float, float], k: int, crop_w: int, crop_h: int, scale: float, origin: tuple[int, int]) -> tuple[float, float]:
    """Map a point in the (scaled, np.rot90-rotated) crop back to page pixels."""
    x, y = point
    if k == -1:  # clockwise: rotated[r][c] = crop[h-1-c][r]
        x, y = y, crop_h - 1 - x
    elif k == 1:  # counter-clockwise: rotated[r][c] = crop[c][w-1-r]
        x, y = crop_w - 1 - y, x
    return origin[0] + x / scale, origin[1] + y / scale


def read_group(
    rgb: np.ndarray, box: list[int], text_height: float, ocr: OcrArrayFn
) -> tuple[str, float, list[float]] | None:
    height, width = rgb.shape[:2]
    vertical = (box[3] - box[1]) > 1.3 * (box[2] - box[0])
    # Pad a full character along the reading direction: a neighbouring character merged into a dimension
    # line is not part of the group but belongs to the label ("5" + "0").
    along, across = int(round(1.0 * text_height)), int(round(0.5 * text_height))
    pad_x, pad_y = (across, along) if vertical else (along, across)
    x1, y1 = max(0, box[0] - pad_x), max(0, box[1] - pad_y)
    x2, y2 = min(width, box[2] + pad_x), min(height, box[3] + pad_y)
    crop = rgb[y1:y2, x1:x2]
    scale = min(4.0, max(1.0, TARGET_TEXT_HEIGHT_PX / max(1.0, text_height)))
    if scale > 1.0:
        crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    crop_h, crop_w = crop.shape[:2]
    # Vertical dimension text usually reads bottom-to-top (rotate clockwise); try the other way too.
    variants = [(-1, np.rot90(crop, k=-1)), (1, np.rot90(crop, k=1))] if vertical else [(0, crop)]
    best: tuple[str, float, list[float]] | None = None
    for k, variant in variants:
        found = [item for item in ocr(np.ascontiguousarray(variant)) if item.text.strip() and len(item.bbox) == 4]
        if not found:
            continue
        text = " ".join(item.text.strip() for item in found)
        confidence = float(np.mean([item.confidence if item.confidence is not None else 0.0 for item in found]))
        corners = [
            _to_page((px, py), k, crop_w, crop_h, scale, (x1, y1))
            for item in found
            for px, py in ((item.bbox[0], item.bbox[1]), (item.bbox[2], item.bbox[3]))
        ]
        bbox = [min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners)]
        if best is None or confidence > best[1]:
            best = (text, confidence, [round(v, 1) for v in bbox])
    return best


def recover_missed_text(
    image_path: Path,
    items: list[TextBox],
    regions: list[SegmentationRegion],
    page: int,
    *,
    ocr: OcrArrayFn | None = None,
    max_groups: int = 200,
) -> tuple[list[TextBox], dict]:
    """Return items + recovered boxes for uncovered text-like ink, and stats for diagnostics."""
    started = time.monotonic()
    stats = {"groups": 0, "recovered": 0, "seconds": 0.0}
    image = cv2.imread(str(image_path))
    if image is None:
        return items, stats
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    text_height = estimate_text_height(items, gray.shape)
    groups = find_uncovered_text_groups(gray, items, regions, text_height, max_groups=max_groups)
    stats["groups"] = len(groups)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    read = ocr or _default_ocr()
    recovered: list[TextBox] = []
    for box in groups:
        reading = read_group(rgb, box, text_height, read)
        if reading is None:
            continue
        text, confidence, bbox = reading
        if not DIGIT_RE.search(text) or confidence < MIN_CONFIDENCE or len(text) > 24:
            continue
        if any(_overlap_ratio(bbox, existing.bbox) >= 0.5 for existing in items + recovered if len(existing.bbox) == 4):
            continue  # the wider crop re-read text that is already boxed
        recovered.append(TextBox(page=page, text=text, confidence=round(confidence, 4), bbox=bbox))
    stats["recovered"] = len(recovered)
    stats["seconds"] = round(time.monotonic() - started, 2)
    return items + recovered, stats
