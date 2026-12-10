from contextlib import closing
from math import ceil, sqrt
from pathlib import Path
from statistics import median
from uuid import uuid4

import pypdfium2 as pdfium
from PIL import Image

from app.config import OUTPUT_DIR, PDF_RENDER_DPI, PDF_RENDER_MAX_PIXELS, PDF_TEXT_MIN_CHARS, PDF_TEXT_MIN_ITEMS
from app.models import PdfPreviewPage, TextBox


def pdf_page_count(path: Path) -> int:
    with pdfium.PdfDocument(path) as doc:
        return len(doc)


def effective_render_dpi(
    width_pt: float,
    height_pt: float,
    dpi: int = PDF_RENDER_DPI,
    max_pixels: int | None = None,
) -> int:
    """Return the requested DPI, lowered just enough that the full-page render fits ``max_pixels``.

    A1/A0 sheets at 300 DPI render to 70M–140M pixels, which the pipeline would reject outright.
    Rendering, text-layer coordinates and vector coordinates must all use this same per-page DPI.
    """
    dpi = max(1, int(dpi))
    if max_pixels is None:
        max_pixels = PDF_RENDER_MAX_PIXELS
    if max_pixels <= 0 or width_pt <= 0 or height_pt <= 0:
        return dpi

    def rendered_pixels(value: int) -> int:
        return ceil(width_pt * value / 72) * ceil(height_pt * value / 72)

    if rendered_pixels(dpi) <= max_pixels:
        return dpi
    candidate = max(1, min(dpi, int(72 * sqrt(max_pixels / (width_pt * height_pt)))))
    while candidate > 1 and rendered_pixels(candidate) > max_pixels:
        candidate -= 1
    return candidate


def resolve_page_render_dpis(
    path: Path,
    dpi: int = PDF_RENDER_DPI,
    selected_pages: list[int] | None = None,
) -> dict[int, int]:
    """Per-page effective render DPI (1-based page numbers) — the single source of truth for scaling."""
    if path.suffix.lower() != ".pdf":
        return {}
    dpis: dict[int, int] = {}
    with pdfium.PdfDocument(path) as doc:
        page_numbers = selected_pages or list(range(1, len(doc) + 1))
        for page_number in page_numbers:
            if page_number < 1 or page_number > len(doc):
                continue
            with closing(doc[page_number - 1]) as page:
                width_pt, height_pt = page.get_size()
                dpis[page_number] = effective_render_dpi(width_pt, height_pt, dpi)
    return dpis


def file_to_images(
    path: Path,
    job_id: str,
    dpi: int = PDF_RENDER_DPI,
    selected_pages: list[int] | None = None,
) -> list[Path]:
    if path.suffix.lower() == ".pdf":
        return pdf_to_images(path, job_id, dpi, selected_pages)
    return [normalize_image(path, job_id)]


def pdf_to_images(
    path: Path,
    job_id: str,
    dpi: int,
    selected_pages: list[int] | None = None,
) -> list[Path]:
    page_paths: list[Path] = []
    image_dir = OUTPUT_DIR / job_id / "pages"
    image_dir.mkdir(parents=True, exist_ok=True)

    with pdfium.PdfDocument(path) as doc:
        page_numbers = selected_pages or list(range(1, len(doc) + 1))
        for page_number in page_numbers:
            with closing(doc[page_number - 1]) as page:
                width_pt, height_pt = page.get_size()
                scale = effective_render_dpi(width_pt, height_pt, dpi) / 72
                with closing(
                    page.render(
                        scale=scale,
                        fill_color=(255, 255, 255, 255),
                        draw_annots=True,
                    )
                ) as bitmap:
                    image_path = image_dir / f"page-{page_number}.png"
                    bitmap.to_pil().convert("RGB").save(image_path)
                    page_paths.append(image_path)

    return page_paths


def normalize_image(path: Path, job_id: str) -> Path:
    image_dir = OUTPUT_DIR / job_id / "pages"
    image_dir.mkdir(parents=True, exist_ok=True)
    image_path = image_dir / f"image-{uuid4().hex}.png"
    with Image.open(path) as image:
        # Large-format scans (A0 at 400 DPI ≈ 124 MP) would be rejected by HARD_MAX_OCR_PIXELS; shrink them to the
        # same pixel budget PDF pages are rendered at instead (A0 → ≈ 250 DPI, still above OCR needs).
        max_pixels = PDF_RENDER_MAX_PIXELS
        pixels = image.width * image.height
        work = image.convert("L") if image.mode in {"1", "P"} else image
        if pixels > max_pixels:
            factor = sqrt(max_pixels / pixels)
            size = (max(1, int(image.width * factor)), max(1, int(image.height * factor)))
            work = work.resize(size, Image.Resampling.LANCZOS)
        work.convert("RGB").save(image_path)
    return image_path


def extract_pdf_text_items(
    path: Path,
    dpi: int = PDF_RENDER_DPI,
    selected_pages: list[int] | None = None,
) -> dict[int, list[TextBox]]:
    if path.suffix.lower() != ".pdf":
        return {}

    pages: dict[int, list[TextBox]] = {}
    with pdfium.PdfDocument(path) as doc:
        page_numbers = selected_pages or list(range(1, len(doc) + 1))
        for page_number in page_numbers:
            with closing(doc[page_number - 1]) as page:
                width_pt, height_pt = page.get_size()
                scale = effective_render_dpi(width_pt, height_pt, dpi) / 72
                items = extract_page_text_items(page, page_number, scale)
                if has_enough_pdf_text(items):
                    pages[page_number] = items
    return pages


def render_pdf_preview(path: Path, preview_id: str, max_width: int = 280) -> list[PdfPreviewPage]:
    preview_dir = OUTPUT_DIR / "pdf-previews" / preview_id
    preview_dir.mkdir(parents=True, exist_ok=True)
    pages: list[PdfPreviewPage] = []
    with pdfium.PdfDocument(path) as doc:
        for page_index in range(len(doc)):
            with closing(doc[page_index]) as page:
                scale = min(1.0, max_width / max(1.0, page.get_width()))
                with closing(
                    page.render(
                        scale=scale,
                        fill_color=(255, 255, 255, 255),
                        draw_annots=True,
                    )
                ) as bitmap:
                    page_number = page_index + 1
                    image_path = preview_dir / f"page-{page_number}.png"
                    bitmap.to_pil().convert("RGB").save(image_path)
                    pages.append(
                        PdfPreviewPage(
                            page=page_number,
                            thumbnail_url=f"/api/pdf-previews/{preview_id}/{image_path.name}",
                            width=bitmap.width,
                            height=bitmap.height,
                        )
                    )
    return pages


def extract_page_text_items(page: pdfium.PdfPage, page_number: int, scale: float) -> list[TextBox]:
    items: list[TextBox] = []
    line_chars: list[tuple[int, str, list[float]]] = []

    def flush_line() -> None:
        items.extend(_split_pdf_line_chars(line_chars, page_number))
        line_chars.clear()

    with closing(page.get_textpage()) as text_page:
        for char_index in range(text_page.count_chars()):
            char = text_page.get_text_range(char_index, 1)
            if not char:
                continue
            if "\r" in char or "\n" in char:
                flush_line()
                continue
            if char.strip():
                line_chars.append(
                    (
                        char_index,
                        char,
                        pdf_box_to_image_bbox(page, text_page.get_charbox(char_index), scale),
                    )
                )
        flush_line()
    return items


def _split_pdf_line_chars(
    chars: list[tuple[int, str, list[float]]],
    page_number: int,
) -> list[TextBox]:
    if not chars:
        return []

    widths = [max(1.0, char[2][2] - char[2][0]) for char in chars]
    heights = [max(1.0, char[2][3] - char[2][1]) for char in chars]
    horizontal_gap_limit = max(4.0, median(heights) * 1.5)
    vertical_gap_limit = max(4.0, median(widths) * 1.5)

    parents = list(range(len(chars)))

    def find(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def union(first: int, second: int) -> None:
        first_root = find(first)
        second_root = find(second)
        if first_root != second_root:
            parents[second_root] = first_root

    for first_index, (_, _, first_box) in enumerate(chars):
        for second_index in range(first_index + 1, len(chars)):
            second_box = chars[second_index][2]
            if _pdf_char_boxes_are_neighbors(
                first_box,
                second_box,
                horizontal_gap_limit,
                vertical_gap_limit,
            ):
                union(first_index, second_index)

    groups: dict[int, list[tuple[int, str, list[float]]]] = {}
    for index, char in enumerate(chars):
        groups.setdefault(find(index), []).append(char)

    items: list[TextBox] = []
    for group in sorted(groups.values(), key=lambda group: min(char[0] for char in group)):
        ordered = sorted(group, key=lambda char: char[0])
        text_parts: list[str] = []
        previous_index: int | None = None
        for char_index, char, _ in ordered:
            if previous_index is not None and char_index > previous_index + 1:
                text_parts.append(" ")
            text_parts.append(char)
            previous_index = char_index
        boxes = [char[2] for char in ordered]
        items.append(
            TextBox(
                page=page_number,
                text="".join(text_parts).strip(),
                confidence=1.0,
                bbox=[
                    min(box[0] for box in boxes),
                    min(box[1] for box in boxes),
                    max(box[2] for box in boxes),
                    max(box[3] for box in boxes),
                ],
            )
        )
    return items


def _pdf_char_boxes_are_neighbors(
    first: list[float],
    second: list[float],
    horizontal_gap_limit: float,
    vertical_gap_limit: float,
) -> bool:
    horizontal_gap = max(0.0, max(first[0], second[0]) - min(first[2], second[2]))
    vertical_gap = max(0.0, max(first[1], second[1]) - min(first[3], second[3]))
    horizontal_overlap = max(0.0, min(first[2], second[2]) - max(first[0], second[0]))
    vertical_overlap = max(0.0, min(first[3], second[3]) - max(first[1], second[1]))
    min_width = min(max(1.0, first[2] - first[0]), max(1.0, second[2] - second[0]))
    min_height = min(max(1.0, first[3] - first[1]), max(1.0, second[3] - second[1]))
    return (
        vertical_overlap >= min_height * 0.25 and horizontal_gap <= horizontal_gap_limit
    ) or (
        horizontal_overlap >= min_width * 0.15 and vertical_gap <= vertical_gap_limit
    )


def pdf_box_to_image_bbox(
    page: pdfium.PdfPage,
    box: tuple[float, float, float, float],
    scale: float,
) -> list[float]:
    bbox_left, bbox_bottom, bbox_right, bbox_top = page.get_bbox()
    left, bottom, right, top = box
    left -= bbox_left
    right -= bbox_left
    bottom -= bbox_bottom
    top -= bbox_bottom
    width = bbox_right - bbox_left
    height = bbox_top - bbox_bottom

    rotation = page.get_rotation() % 360
    if rotation == 90:
        image_box = (bottom, left, top, right)
    elif rotation == 180:
        image_box = (width - right, bottom, width - left, top)
    elif rotation == 270:
        image_box = (height - top, width - right, height - bottom, width - left)
    else:
        image_box = (left, height - top, right, height - bottom)
    return [coordinate * scale for coordinate in image_box]


def has_enough_pdf_text(items: list[TextBox]) -> bool:
    total_chars = sum(len(item.text.strip()) for item in items)
    return len(items) >= PDF_TEXT_MIN_ITEMS and total_chars >= PDF_TEXT_MIN_CHARS
