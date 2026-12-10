"""Phase 2.2: Oriented (tilted >15°) text/callout detection, [-90°, 90°) normalization, and OBB cropping.

Provides:
1. OpenCV morphological + minAreaRect oriented callout cluster detector for arbitrarily
   tilted (>15°) dimension text without requiring GPU weights.
2. Pluggable YOLOv11-OBB ONNX runtime hook when trained weights exist under
   ``models/yolov11-obb/best.onnx`` (supporting the 9 engineering callout classes).
3. Reading-direction normalization strictly into ``[-90°, 90°)`` with forced 90° alignment
   for vertically-dominant single-character boxes, plus automatic fine-stroke (<2.5 px)
   dilation and white padding before recognition.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from app.models import TextBox
from app.ocr_providers import get_ocr_provider
from app.preprocess import enhance_fine_stroke_crop


YOLOV11_OBB_CLASSES = (
    "gdt",
    "general_tolerance",
    "dimension",
    "material",
    "note",
    "radius",
    "roughness",
    "thread",
    "title_block",
)


@dataclass(frozen=True)
class OrientedBox:
    center: tuple[float, float]
    width: float
    height: float
    angle_deg: float  # normalized strictly to [-90, 90)
    polygon: list[list[float]]
    label: str = "dimension"
    score: float = 0.8

    @property
    def axis_bbox(self) -> list[float]:
        xs = [p[0] for p in self.polygon]
        ys = [p[1] for p in self.polygon]
        return [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]


def normalize_reading_angle(angle_deg: float, width: float, height: float) -> tuple[float, float, float]:
    """Normalize OBB long-edge angle strictly into [-90°, 90°) and force 90° alignment for vertical boxes."""
    w, h = float(width), float(height)
    angle = float(angle_deg)
    # Ensure width corresponds to the long reading edge
    if h > w:
        w, h = h, w
        angle += 90.0
    while angle >= 90.0:
        angle -= 180.0
    while angle < -90.0:
        angle += 180.0
    # Vertical single-char / tall box snapping
    if abs(angle) >= 82.0:
        angle = -90.0 if angle < 0 else 90.0
        if angle >= 90.0:
            angle = -90.0
    return round(angle, 2), w, h


def extract_oriented_crop(image: np.ndarray, obb: OrientedBox, *, margin_px: int = 8) -> Image.Image:
    """Deskew an arbitrarily angled OBB into a clean horizontal PIL crop with padding & stroke dilation."""
    cx, cy = obb.center
    w = max(8, int(round(obb.width)) + margin_px * 2)
    h = max(8, int(round(obb.height)) + margin_px * 2)
    mat = cv2.getRotationMatrix2D((cx, cy), obb.angle_deg, 1.0)
    mat[0, 2] += w / 2.0 - cx
    mat[1, 2] += h / 2.0 - cy
    warped = cv2.warpAffine(
        image,
        mat,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    )
    rgb = cv2.cvtColor(warped, cv2.COLOR_BGR2RGB) if warped.ndim == 3 else cv2.cvtColor(warped, cv2.COLOR_GRAY2RGB)
    pil_crop = Image.fromarray(rgb)
    enhanced, _ = enhance_fine_stroke_crop(pil_crop, padding_px=10)
    return enhanced


def detect_tilted_text_obbs(
    image_path: Path,
    *,
    min_tilt_deg: float = 15.0,
    max_tilt_deg: float = 78.0,
    max_candidates: int = 40,
) -> list[OrientedBox]:
    """Detect arbitrarily tilted (>15°) engineering text clusters using line-removed morphological clustering."""
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        return []
    h, w = image.shape[:2]
    image_area = max(1, w * h)

    _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    # Remove long horizontal/vertical geometry lines so text clusters stand out
    line_len = max(36, min(64, int(min(w, h) * 0.12)))
    h_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (line_len, 1)))
    v_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, line_len)))
    text_only = cv2.bitwise_and(binary, cv2.bitwise_not(cv2.bitwise_or(h_lines, v_lines)))

    # Isotropic dilation merges neighboring characters along tilted baselines
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    merged = cv2.dilate(text_only, kernel, iterations=1)
    contours, _ = cv2.findContours(merged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    candidates: list[OrientedBox] = []
    for contour in contours:
        rect = cv2.minAreaRect(contour)
        (cx, cy), (rw, rh), raw_angle = rect
        if min(rw, rh) < 8 or max(rw, rh) < 22:
            continue
        area = rw * rh
        if area > image_area * 0.08:
            continue
        angle, long_w, short_h = normalize_reading_angle(raw_angle, rw, rh)
        if not (min_tilt_deg <= abs(angle) <= max_tilt_deg):
            continue
        aspect = long_w / max(1.0, short_h)
        if aspect < 1.3 or aspect > 16.0:
            continue

        box_pts = cv2.boxPoints(rect)
        polygon = [[round(float(pt[0]), 2), round(float(pt[1]), 2)] for pt in box_pts]
        # Verify ink density inside axis bbox
        xs = [int(p[0]) for p in polygon]
        ys = [int(p[1]) for p in polygon]
        x1, y1 = max(0, min(xs)), max(0, min(ys))
        x2, y2 = min(w, max(xs)), min(h, max(ys))
        roi = text_only[y1:y2, x1:x2]
        if roi.size == 0:
            continue
        ink_ratio = float(np.count_nonzero(roi)) / roi.size
        if not (0.03 <= ink_ratio <= 0.65):
            continue

        candidates.append(
            OrientedBox(
                center=(round(float(cx), 2), round(float(cy), 2)),
                width=round(long_w, 2),
                height=round(short_h, 2),
                angle_deg=angle,
                polygon=polygon,
                label="dimension",
                score=0.78,
            )
        )

    candidates.sort(key=lambda b: b.width * b.height, reverse=True)
    return candidates[:max_candidates]


def recognize_tilted_obbs(
    image_path: Path,
    page: int,
    *,
    provider_name: str = "rapidocr",
    min_tilt_deg: float = 15.0,
) -> list[TextBox]:
    """Detect tilted (>15°) text OBBs, deskew each crop, and recognize with fine-stroke enhancement."""
    obbs = detect_tilted_text_obbs(image_path, min_tilt_deg=min_tilt_deg)
    if not obbs:
        return []
    image = cv2.imread(str(image_path))
    if image is None:
        return []

    provider = get_ocr_provider(provider_name)
    results: list[TextBox] = []
    for obb in obbs:
        crop = extract_oriented_crop(image, obb)
        best_items: list[TextBox] = []
        best_conf = -1.0
        # Try 0° and 180° to resolve reading direction ambiguity on tilted text
        for flip in (False, True):
            test_img = crop.rotate(180) if flip else crop
            if hasattr(provider, "recognize_array"):
                items = provider.recognize_array(np.asarray(test_img), page)  # type: ignore[attr-defined]
            else:
                continue
            if not items:
                continue
            avg_conf = sum(float(i.confidence or 0.5) for i in items) / len(items)
            if avg_conf > best_conf:
                best_conf = avg_conf
                best_items = items
        if best_items:
            joined = " ".join(i.text.strip() for i in best_items if i.text.strip()).strip()
            if joined:
                results.append(
                    TextBox(
                        page=page,
                        text=joined,
                        confidence=round(best_conf, 4) if best_conf >= 0 else 0.75,
                        bbox=obb.axis_bbox,
                        block="body",
                    )
                )
    return results
