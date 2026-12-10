"""Conservative geometric proposals; these are review evidence, never ground truth."""
from __future__ import annotations

import re
from decimal import Decimal

import cv2
import numpy as np
from PIL import Image


def runs(values: np.ndarray) -> list[tuple[int, int]]:
    edges = np.diff(np.r_[False, values, False].astype(int))
    return list(zip(np.flatnonzero(edges == 1).tolist(), np.flatnonzero(edges == -1).tolist()))


FAINT_LINE_THRESHOLD = 235


def ink_mask(image: Image.Image) -> np.ndarray:
    """Binary ink mask that also keeps thin light-grey strokes.

    Feature control frames are often drawn with hairline grey borders while the text
    inside them is black. Otsu is then biased by the text and drops the borders, so the
    frame looks like an unclosed rectangle and the cell split fails. Crops that are
    mostly white (clean CAD output) therefore get a permissive threshold.
    """
    gray = np.asarray(image.convert("L"))
    otsu_threshold, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    mostly_white = float((gray > 200).mean()) >= 0.70
    threshold = max(int(otsu_threshold), FAINT_LINE_THRESHOLD) if mostly_white else int(otsu_threshold)
    return (gray < threshold).astype(np.uint8) * 255


def gdt_cells(image: Image.Image) -> list[dict]:
    """Require closed rectangular cells; broken/merged frames remain whole-region OCR."""
    ink = ink_mask(image)
    h, w = ink.shape
    if h < 12 or w < 24:
        return []
    # Bridge 1px anti-aliasing breaks along horizontal rules and allow narrower second
    # rows in composite/stacked frames (~45% of crop width).
    bridged_h = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((1, 3), np.uint8))
    horizontal = cv2.morphologyEx(bridged_h, cv2.MORPH_OPEN, np.ones((1, max(12, w // 4)), np.uint8))
    ys = runs(np.count_nonzero(horizontal, axis=1) >= w * 0.45)
    if len(ys) < 2:
        return []
    cells = []
    valid_row = 0
    for upper, lower in zip(ys, ys[1:]):
        top, bottom = upper[1], lower[0]
        # Skip hairline noise/neighbor lines caught inside the crop margin rather than aborting.
        if bottom - top < 8:
            continue
        xs = runs(np.count_nonzero(ink[top:bottom], axis=0) >= (bottom - top) * 0.85)
        if not 3 <= len(xs) <= 7:
            continue
        row_cells = []
        row_ok = True
        for column, (left_line, right_line) in enumerate(zip(xs, xs[1:])):
            left, right = left_line[1] + 1, right_line[0] - 1
            if right - left < 5:
                row_ok = False
                break
            # Both boundaries must actually meet the horizontal frame strokes.
            if any(np.count_nonzero(bridged_h[y[0]:y[1], left:right]) < (right - left) * 0.8 for y in (upper, lower)):
                row_ok = False
                break
            row_cells.append(
                {
                    "role": "cell",
                    "row": valid_row,
                    "column": column,
                    "bbox": [left, top + 1, right, bottom - 1],
                }
            )
        if row_ok and row_cells:
            cells.extend(row_cells)
            valid_row += 1
            if valid_row >= 3:
                break
    return cells if 2 <= len(cells) <= 12 else []


def tolerance_parts(image: Image.Image) -> list[dict]:
    """Find a tall nominal on the left and two shorter rows on the right."""
    ink = ink_mask(image)
    h, w = ink.shape
    count, labels, stats, _ = cv2.connectedComponentsWithStats(ink)
    cleaned = np.zeros_like(ink)
    for label in range(1, count):
        x, y, cw, ch, area = stats[label]
        if area >= 2 and not (cw > w * 0.7 or ch > h * 0.85):
            cleaned[labels == label] = 255
    columns = runs(np.any(cleaned, axis=0))
    proposals = []
    for (_, end), (start, _) in zip(columns, columns[1:]):
        if start - end < max(3, h * 0.06) or not w * 0.2 < start < w * 0.85:
            continue
        left_rows = runs(np.any(cleaned[:, :end], axis=1))
        right_rows = runs(np.any(cleaned[:, start:], axis=1))
        if len(left_rows) != 1 or len(right_rows) != 2:
            continue
        ly1, ly2 = left_rows[0]
        (uy1, uy2), (dy1, dy2) = right_rows
        if not (uy1 < (ly1 + ly2) / 2 < dy2 and uy2 < dy1):
            continue
        if max(uy2-uy1, dy2-dy1) > (ly2-ly1) * 0.85:
            continue
        proposals.append((start - end, [
            {"role": "nominal", "bbox": [0, max(0, ly1-2), end, min(h, ly2+2)]},
            {"role": "upper", "bbox": [start, max(0, uy1-2), w, min(h, uy2+2)]},
            {"role": "lower", "bbox": [start, max(0, dy1-2), w, min(h, dy2+2)]},
        ]))
    proposals.sort(key=lambda proposal: proposal[0], reverse=True)
    if proposals and (len(proposals) == 1 or proposals[0][0] >= proposals[1][0] * 1.5):
        return proposals[0][1]
    return []


def assemble_candidate(label: str, parts: list[dict]) -> dict:
    if label == "gdt_frame":
        rows: dict[int, list[str]] = {}
        for part in parts:
            rows.setdefault(part["row"], []).append(part["text"] or "?")
        return {"text": "\n".join(" | ".join(row) for row in rows.values()),
                "parse_status": "requires_symbol_validation"}
    values = {p["role"]: p["text"].replace(" ", "").replace("−", "-").replace("Ø", "⌀") for p in parts}
    text = f'{values["nominal"]} {values["upper"]}/{values["lower"]}'
    number = r"\d+(?:\.\d+)?"
    if not re.fullmatch(rf"[⌀R]?{number}", values["nominal"]):
        return {"text": text, "parse_status": "invalid_nominal"}
    # Never guess a missing sign, except for zero.
    if any(not re.fullmatch(rf"(?:[+-]{number}|0(?:\.0+)?)", values[k]) for k in ("upper", "lower")):
        return {"text": text, "parse_status": "missing_sign_or_invalid_deviation"}
    if Decimal(values["upper"]) < Decimal(values["lower"]):
        return {"text": text, "parse_status": "invalid_deviation_order"}
    return {"text": text, "parse_status": "valid_candidate", "fields": values}
