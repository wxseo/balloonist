"""Image preprocessing for Channel C (scans/raster) and local ROI crops.

Includes:
- Standard Pillow transforms (scale, grayscale, autocontrast, sharpen, threshold)
- Automatic scan deskew (Hough-based small-angle skew correction)
- Fast denoising for scanned drawings
- Fine-stroke detection (< 2.5 px) + morphological stroke dilation & padding for CAD crops
"""

from __future__ import annotations

import math
from math import sqrt
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

from app.config import MAX_OCR_PIXELS, MAX_OCR_SCALE, OUTPUT_DIR
from app.models import PreprocessOptions


FINE_STROKE_THRESHOLD_PX = 2.5


def preprocess_image(path: Path, job_id: str, page: int, options: PreprocessOptions) -> Path:
    if not options.enabled:
        return path

    output_dir = OUTPUT_DIR / job_id / "preprocessed"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"page-{page}.png"

    with Image.open(path) as image:
        processed = image.convert("RGB")

        if options.scale and options.scale != 1:
            width, height = processed.size
            scale = effective_preprocess_scale_for_size(width, height, options.scale)
            processed = processed.resize(
                (max(1, int(width * scale)), max(1, int(height * scale))),
                Image.Resampling.LANCZOS,
            )

        if options.grayscale or options.threshold:
            processed = ImageOps.grayscale(processed)

        if options.autocontrast:
            processed = ImageOps.autocontrast(processed)

        if options.sharpen:
            processed = processed.filter(ImageFilter.SHARPEN)

        if options.threshold:
            processed = processed.point(lambda value: 255 if value > 180 else 0, mode="1").convert("L")

        processed.save(output_path)

    return output_path


def estimate_skew_angle(gray: np.ndarray, *, max_abs_deg: float = 12.0) -> float:
    """Estimate small global page skew angle (degrees) using dominant long straight lines."""
    height, width = gray.shape[:2]
    if min(height, width) < 64:
        return 0.0
    scale = min(1.0, 1600.0 / max(height, width))
    small = cv2.resize(gray, (max(1, int(width * scale)), max(1, int(height * scale)))) if scale < 1.0 else gray
    edges = cv2.Canny(small, 50, 150)
    min_len = max(40, int(min(small.shape[:2]) * 0.15))
    lines = cv2.HoughLinesP(edges, 1, math.pi / 180, threshold=60, minLineLength=min_len, maxLineGap=10)
    if lines is None:
        return 0.0

    weighted_angles: list[tuple[float, float]] = []
    for x1, y1, x2, y2 in np.asarray(lines).reshape(-1, 4):
        length = math.hypot(float(x2 - x1), float(y2 - y1))
        angle = math.degrees(math.atan2(float(y2 - y1), float(x2 - x1)))
        # Fold near-vertical lines onto horizontal skew reference
        if abs(angle) > 45.0:
            angle = angle - 90.0 if angle > 0 else angle + 90.0
        if abs(angle) <= max_abs_deg:
            weighted_angles.append((angle, length))

    if not weighted_angles:
        return 0.0
    # Weighted median for outlier robustness
    weighted_angles.sort(key=lambda item: item[0])
    half_weight = sum(w for _, w in weighted_angles) / 2.0
    acc = 0.0
    for angle, weight in weighted_angles:
        acc += weight
        if acc >= half_weight:
            return round(angle, 3) if abs(angle) >= 0.4 else 0.0
    return 0.0


def deskew_and_denoise_image(
    path: Path,
    output_path: Path,
    *,
    apply_denoise: bool = True,
) -> tuple[Path, dict[str, float | bool]]:
    """Deskew small scan tilt and optionally denoise a raster drawing page."""
    image = cv2.imread(str(path))
    if image is None:
        return path, {"deskewed": False, "skew_deg": 0.0, "denoised": False}
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    skew_deg = estimate_skew_angle(gray)
    modified = False
    result = image

    if abs(skew_deg) >= 0.4:
        h, w = result.shape[:2]
        matrix = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), skew_deg, 1.0)
        result = cv2.warpAffine(
            result,
            matrix,
            (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(255, 255, 255),
        )
        modified = True

    denoised = False
    if apply_denoise:
        blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        # Only denoise noisy scans; avoid softening ultra-clean CAD renders
        if blur_var > 2500.0:
            result = cv2.fastNlMeansDenoisingColored(result, None, 5, 5, 7, 15)
            denoised = True
            modified = True

    if not modified:
        return path, {"deskewed": False, "skew_deg": skew_deg, "denoised": False}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), result)
    return output_path, {"deskewed": abs(skew_deg) >= 0.4, "skew_deg": skew_deg, "denoised": denoised}


def estimate_stroke_width_px(gray: np.ndarray) -> float:
    """Estimate typical foreground stroke width (px) via distance transform on ink mask."""
    if gray.size == 0:
        return 3.0
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    ink_pixels = int(np.count_nonzero(binary))
    if ink_pixels < 6:
        return 3.0
    dist = cv2.distanceTransform(binary, cv2.DIST_L2, 3)
    radii = dist[binary > 0]
    if radii.size == 0:
        return 3.0
    # 75th percentile diameter approximates centerline stroke width
    return float(np.percentile(radii, 75) * 2.0)


def enhance_fine_stroke_crop(
    crop: Image.Image,
    *,
    padding_px: int = 12,
    stroke_threshold_px: float = FINE_STROKE_THRESHOLD_PX,
) -> tuple[Image.Image, dict[str, float | bool]]:
    """Add white padding and dilate thin CAD strokes (< 2.5 px) to prevent broken glyphs."""
    rgb = np.asarray(crop.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    stroke_width = estimate_stroke_width_px(gray)
    dilated = False

    if stroke_width < stroke_threshold_px:
        # Dark strokes on light background: erode dark pixels = thicken ink
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        rgb = cv2.erode(rgb, kernel, iterations=1)
        dilated = True

    if padding_px > 0:
        rgb = cv2.copyMakeBorder(
            rgb,
            padding_px,
            padding_px,
            padding_px,
            padding_px,
            borderType=cv2.BORDER_CONSTANT,
            value=(255, 255, 255),
        )

    return Image.fromarray(rgb), {
        "stroke_width_px": round(stroke_width, 2),
        "stroke_dilated": dilated,
        "padding_px": padding_px,
    }


def effective_preprocess_scale(path: Path, options: PreprocessOptions) -> float:
    if not options.enabled or not options.scale or options.scale == 1:
        return 1.0
    with Image.open(path) as image:
        width, height = image.size
    return effective_preprocess_scale_for_size(width, height, options.scale)


def effective_preprocess_scale_for_size(width: int, height: int, requested_scale: float) -> float:
    requested_scale = max(0.1, min(float(requested_scale), MAX_OCR_SCALE))
    source_pixels = max(1, width * height)
    if source_pixels * requested_scale * requested_scale <= MAX_OCR_PIXELS:
        return requested_scale
    return max(0.1, sqrt(MAX_OCR_PIXELS / source_pixels))
