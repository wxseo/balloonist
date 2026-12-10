from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2

from app.config import PDF_RENDER_DPI
from app.models import TextBox
from app.pdf import resolve_page_render_dpis


def analyze_document_sources(
    path: Path,
    page_images: dict[int, Path],
    pdf_text_items: dict[int, list[TextBox]],
) -> dict[str, Any]:
    native_pages = extract_native_pdf_evidence(path, set(page_images))
    pages = []
    for page_number, image_path in page_images.items():
        native = native_pages.get(page_number, empty_native_evidence())
        text_items = pdf_text_items.get(page_number, [])
        text_characters = sum(len(item.text.strip()) for item in text_items)
        geometry_count = int(native["line_count"]) + int(native["rectangle_count"]) + int(native["curve_count"])
        source_mode = classify_source_mode(text_characters, geometry_count)
        pages.append(
            {
                "page": page_number,
                "source_mode": source_mode,
                "native_text_characters": text_characters,
                "native_geometry_count": geometry_count,
                "native_evidence": native,
                "image_quality": analyze_image_quality(image_path),
            }
        )
    return {
        "version": "source-analysis-v1",
        "document_mode": document_source_mode([page["source_mode"] for page in pages]),
        "pages": pages,
    }


def classify_source_mode(text_characters: int, geometry_count: int) -> str:
    if text_characters >= 20 and geometry_count >= 4:
        return "vector"
    if text_characters > 0 or geometry_count > 0:
        return "hybrid"
    return "raster"


def document_source_mode(page_modes: list[str]) -> str:
    if not page_modes or all(mode == "raster" for mode in page_modes):
        return "raster"
    if all(mode == "vector" for mode in page_modes):
        return "vector"
    return "hybrid"


def extract_native_pdf_evidence(path: Path, selected_pages: set[int]) -> dict[int, dict[str, Any]]:
    if path.suffix.lower() != ".pdf":
        return {}
    try:
        import pdfplumber
    except ImportError:
        return {}

    page_dpis = resolve_page_render_dpis(path, PDF_RENDER_DPI, sorted(selected_pages))
    pages: dict[int, dict[str, Any]] = {}
    with pdfplumber.open(path) as document:
        for page_number, page in enumerate(document.pages, start=1):
            if page_number not in selected_pages:
                continue
            scale = page_dpis.get(page_number, PDF_RENDER_DPI) / 72.0
            lines = [pdf_object_bbox(item, scale) for item in page.lines]
            rectangles = [pdf_object_bbox(item, scale) for item in page.rects]
            curves = [pdf_curve_points(item, scale) for item in page.curves]
            pages[page_number] = {
                "line_count": len(lines),
                "rectangle_count": len(rectangles),
                "curve_count": len(curves),
                "lines": [value for value in lines if value],
                "rectangles": [value for value in rectangles if value],
                "curves": [value for value in curves if value],
            }
    return pages


def pdf_object_bbox(item: dict[str, Any], scale: float) -> list[float]:
    try:
        return [
            round(float(item["x0"]) * scale, 2),
            round(float(item["top"]) * scale, 2),
            round(float(item["x1"]) * scale, 2),
            round(float(item["bottom"]) * scale, 2),
        ]
    except (KeyError, TypeError, ValueError):
        return []


def pdf_curve_points(item: dict[str, Any], scale: float) -> list[list[float]]:
    points = item.get("pts") or []
    output = []
    for point in points:
        if isinstance(point, (list, tuple)) and len(point) >= 2:
            output.append([round(float(point[0]) * scale, 2), round(float(point[1]) * scale, 2)])
    return output


def empty_native_evidence() -> dict[str, Any]:
    return {
        "line_count": 0,
        "rectangle_count": 0,
        "curve_count": 0,
        "lines": [],
        "rectangles": [],
        "curves": [],
    }


def analyze_image_quality(path: Path) -> dict[str, float | int | bool]:
    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        return {"readable": False}
    height, width = image.shape[:2]
    blur_variance = float(cv2.Laplacian(image, cv2.CV_64F).var())
    _, foreground = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    foreground_ratio = float(cv2.countNonZero(foreground)) / max(1, width * height)
    return {
        "readable": True,
        "width": width,
        "height": height,
        "blur_variance": round(blur_variance, 3),
        "foreground_ratio": round(foreground_ratio, 6),
        "low_sharpness": blur_variance < 45.0,
        "extreme_ink_density": foreground_ratio < 0.002 or foreground_ratio > 0.35,
    }


def region_native_text_is_complete(text: str, region_kind: str) -> bool:
    normalized = "".join(str(text or "").split())
    if not normalized or not any(character.isdigit() for character in normalized):
        return False
    if region_kind == "gdt_frame":
        return any(symbol in normalized for symbol in "⌖⌒⏥⊥∥◎○⌯⌭⌰")
    if region_kind == "surface_roughness":
        return any(parameter.lower() in normalized.lower() for parameter in ("Ra", "Rz", "Rq", "Rt"))
    if region_kind == "dimension_callout":
        return bool(normalized)
    return True
