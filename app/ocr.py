from dataclasses import dataclass
from pathlib import Path
from collections.abc import Mapping
from multiprocessing import get_context
from queue import Empty
from tempfile import TemporaryDirectory
from typing import Any
import logging
import math

import cv2
import numpy as np
from PIL import Image

from app.config import CONFLICTING_BOX_OVERLAP, HARD_MAX_OCR_PIXELS, OCR_TIMEOUT_SECONDS
from app.models import GdtCandidate, OcrOptions, TextBox
from app.ocr_providers import get_ocr_provider

logger = logging.getLogger(__name__)


VERTICAL_SUPPLEMENT_ROTATIONS = (90, 270)
VERTICAL_COMPOSITE_ROTATIONS = (90, 270, 45, 135)
VERTICAL_DETECTION_MAX_SIDE = 1800
VERTICAL_KERNEL = (3, 7)
VERTICAL_MIN_CANDIDATES = 2
VERTICAL_COMPOSITE_GUTTER = 24
VERTICAL_COMPOSITE_MAX_REGIONS = 64
VERTICAL_COMPOSITE_MIN_EXTRA_PIXELS = 1_200_000
VERTICAL_COMPOSITE_MIN_PANEL_SIDE = 60
VERTICAL_REGION_PADDING = 10
VERTICAL_REGION_JOIN_GAP = 12
TEXT_ANGLE_MIN_DEGREES = 8
TEXT_ANGLE_MIN_BOX_SIDE = 64


@dataclass(frozen=True)
class CompositePanel:
    destination_bbox: tuple[int, int, int, int]
    source_bbox: tuple[int, int, int, int]
    rotation: int
    is_page: bool = False
    render_scale: float = 1.0


@dataclass(frozen=True)
class VerticalComposite:
    image: Image.Image | None
    panels: tuple[CompositePanel, ...]
    candidate_count: int
    included_region_count: int
    degraded_reason: str | None = None


def image_size(path: Path) -> tuple[int, int]:
    with Image.open(path) as image:
        return image.size


def apply_candidate_text_orientations(
    candidates: list[GdtCandidate],
    page_images: list[Path] | Mapping[int, Path],
) -> list[GdtCandidate]:
    page_image_map = (
        dict(page_images)
        if isinstance(page_images, Mapping)
        else {page: path for page, path in enumerate(page_images, start=1)}
    )
    images: dict[int, np.ndarray] = {}
    for candidate in candidates:
        if candidate.status != "selected" or len(candidate.bbox) != 4:
            continue
        page = candidate.page
        if page not in page_image_map:
            continue
        if page not in images:
            image = cv2.imread(str(page_image_map[page]), cv2.IMREAD_GRAYSCALE)
            if image is None:
                continue
            images[page] = image
        orientation = estimate_text_orientation(images[page], candidate.bbox)
        if orientation is None:
            continue
        candidate.angle, candidate.bbox = orientation
    return candidates


def estimate_text_orientation(
    image: np.ndarray,
    bbox: list[float],
) -> tuple[float, list[float]] | None:
    if image.ndim < 2 or len(bbox) != 4:
        return None
    image_height, image_width = image.shape[:2]
    x1 = max(0, min(image_width - 1, math.floor(min(bbox[0], bbox[2]))))
    y1 = max(0, min(image_height - 1, math.floor(min(bbox[1], bbox[3]))))
    x2 = max(x1 + 1, min(image_width, math.ceil(max(bbox[0], bbox[2]))))
    y2 = max(y1 + 1, min(image_height, math.ceil(max(bbox[1], bbox[3]))))
    crop = image[y1:y2, x1:x2]
    crop_height, crop_width = crop.shape[:2]
    if crop_width < 8 or crop_height < 8:
        return None

    edges = cv2.Canny(crop, 50, 150)
    longest_side = max(crop_width, crop_height)
    shortest_side = min(crop_width, crop_height)
    if longest_side < TEXT_ANGLE_MIN_BOX_SIDE:
        return None
    lines = cv2.HoughLinesP(
        edges,
        1,
        math.pi / 180,
        threshold=max(12, round(shortest_side * 0.12)),
        minLineLength=max(12, round(longest_side * 0.45)),
        maxLineGap=max(4, round(shortest_side * 0.08)),
    )
    if lines is None:
        return None

    angle_groups: dict[int, list[tuple[float, float]]] = {}
    for x_start, y_start, x_end, y_end in np.asarray(lines).reshape(-1, 4):
        length = math.hypot(float(x_end - x_start), float(y_end - y_start))
        angle = normalize_text_line_angle(math.degrees(math.atan2(y_end - y_start, x_end - x_start)))
        angle_groups.setdefault(round(angle / 5) * 5, []).append((angle, length))
    if not angle_groups:
        return None

    dominant = max(angle_groups.values(), key=lambda group: sum(length for _, length in group))
    support = sum(length for _, length in dominant)
    longest_line = max(length for _, length in dominant)
    angle = sum(value * length for value, length in dominant) / support
    if abs(angle) < TEXT_ANGLE_MIN_DEGREES:
        return None
    if longest_line < longest_side * 0.55 and support < longest_side * 1.2:
        return None

    angle = float(round(angle))
    return angle, oriented_bbox_from_axis_bbox(bbox, angle, longest_line)


def normalize_text_line_angle(angle: float) -> float:
    while angle > 90:
        angle -= 180
    while angle <= -90:
        angle += 180
    return angle


def oriented_bbox_from_axis_bbox(
    bbox: list[float],
    angle: float,
    longest_line: float,
) -> list[float]:
    width = max(1.0, abs(bbox[2] - bbox[0]))
    height = max(1.0, abs(bbox[3] - bbox[1]))
    radians = math.radians(abs(angle))
    cosine = abs(math.cos(radians))
    sine = abs(math.sin(radians))
    determinant = cosine * cosine - sine * sine
    if abs(determinant) > 0.15:
        text_length = (cosine * width - sine * height) / determinant
        text_height = (cosine * height - sine * width) / determinant
    else:
        text_length = min(math.hypot(width, height), max(longest_line, width, height))
        text_height = max(6.0, min(width, height) * 0.25)
    if text_length <= 0 or text_height <= 0:
        text_length = max(width, height, longest_line)
        text_height = max(6.0, min(width, height) * 0.3)
    text_length, text_height = max(text_length, text_height), min(text_length, text_height)
    center_x = (bbox[0] + bbox[2]) / 2
    center_y = (bbox[1] + bbox[3]) / 2
    return [
        round(center_x - text_length / 2, 2),
        round(center_y - text_height / 2, 2),
        round(center_x + text_length / 2, 2),
        round(center_y + text_height / 2, 2),
    ]


def recognize_with_timeout(
    image_path: Path,
    page: int,
    options: OcrOptions,
    timeout_seconds: int,
    use_tiling: bool = False,
    tile_size: int = 1800,
    tile_overlap: int = 240,
) -> list[TextBox]:
    if timeout_seconds <= 0:
        if use_tiling:
            return recognize_tiled(image_path, page, options, tile_size, tile_overlap)
        return get_ocr_provider(options.provider).recognize(image_path, page, options)

    context = get_context("spawn")
    queue = context.Queue()
    process = context.Process(
        target=_recognize_worker,
        args=(str(image_path), page, options.model_dump(), queue, use_tiling, tile_size, tile_overlap),
    )
    process.start()
    process.join(timeout_seconds)
    if process.is_alive():
        process.terminate()
        process.join(5)
        raise TimeoutError(
            f"OCR 超过 {timeout_seconds} 秒未完成。建议切换快速模式、降低倍率，或裁剪后只识别局部区域。"
        )
    try:
        payload = queue.get_nowait()
    except Empty as exc:
        raise RuntimeError("OCR 子进程未返回结果，请降低倍率后重试。") from exc
    if payload.get("ok"):
        return [TextBox.model_validate(item) for item in payload.get("items", [])]
    raise RuntimeError(payload.get("error") or "OCR 识别失败。")


def recognize_with_vertical_supplement(
    image_path: Path,
    page: int,
    options: OcrOptions,
    timeout_seconds: int,
    use_tiling: bool = False,
    tile_size: int = 1800,
    tile_overlap: int = 240,
) -> list[TextBox]:
    items = recognize_with_timeout(
        image_path,
        page,
        options,
        timeout_seconds,
        use_tiling=use_tiling,
        tile_size=tile_size,
        tile_overlap=tile_overlap,
    )
    supplemental_timeout = max(8, min(OCR_TIMEOUT_SECONDS, max(1, timeout_seconds // 3)))
    items.extend(
        recognize_vertical_supplement(
            image_path,
            page,
            options,
            supplemental_timeout,
            use_tiling=use_tiling,
            tile_size=tile_size,
            tile_overlap=tile_overlap,
        )
    )
    return dedupe_text_boxes(items)


def should_run_vertical_ocr(image_path: Path) -> bool:
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        return False

    height, width = image.shape[:2]
    max_side = max(width, height)
    if max_side > VERTICAL_DETECTION_MAX_SIDE:
        scale = VERTICAL_DETECTION_MAX_SIDE / max_side
        image = cv2.resize(image, (max(1, int(width * scale)), max(1, int(height * scale))), interpolation=cv2.INTER_AREA)
        height, width = image.shape[:2]

    _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    line_length = max(20, min(32, round(min(width, height) * 0.035)))
    horizontal_lines = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (line_length, 1)),
    )
    vertical_lines = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (1, line_length)),
    )
    line_mask = cv2.bitwise_or(horizontal_lines, vertical_lines)
    text_only = cv2.bitwise_and(binary, cv2.bitwise_not(line_mask))
    vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, VERTICAL_KERNEL)
    merged = cv2.dilate(text_only, vertical_kernel, iterations=1)
    contours, _ = cv2.findContours(merged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    candidates = 0
    image_area = width * height
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if not looks_like_vertical_text_region(text_only, x, y, w, h, image_area):
            continue
        candidates += 1
        if candidates >= 2:
            return True
    return False


def looks_like_vertical_text_region(binary: np.ndarray, x: int, y: int, width: int, height: int, image_area: int) -> bool:
    if width < 3 or height < 15:
        return False
    if height / max(1, width) < 1.2:
        return False
    if height / max(1, width) > 14:
        return False
    if width * height > max(800, image_area * 0.015):
        return False

    region = binary[y : y + height, x : x + width]
    ink_ratio = float(np.count_nonzero(region)) / max(1, width * height)
    if ink_ratio < 0.04 or ink_ratio > 0.62:
        return False

    column_counts = np.count_nonzero(region, axis=0)
    row_counts = np.count_nonzero(region, axis=1)
    if column_counts.max(initial=0) > height * 0.92:
        return False
    if row_counts.max(initial=0) > width * 0.92:
        return False
    return True


def recognize_with_vertical_composite(
    image_path: Path,
    page: int,
    options: OcrOptions,
    timeout_seconds: int,
    candidate_regions: list[tuple[int, int, int, int]],
) -> tuple[list[TextBox], dict[str, Any]]:
    try:
        with Image.open(image_path) as source_image:
            composite = build_vertical_composite(source_image, candidate_regions)
    except Exception as exc:
        logger.debug("Vertical composite build failed: %s", exc)
        items = recognize_with_timeout(image_path, page, options, timeout_seconds, use_tiling=False)
        return items, {
            "candidate_count": len(candidate_regions),
            "included_region_count": 0,
            "canvas_size": None,
            "degraded_reason": "composite_build_failed",
        }

    metadata = {
        "candidate_count": composite.candidate_count,
        "included_region_count": composite.included_region_count,
        "canvas_size": list(composite.image.size) if composite.image is not None else None,
        "degraded_reason": composite.degraded_reason,
    }
    if composite.included_region_count == 0 or composite.image is None:
        if composite.image is not None:
            composite.image.close()
        items = recognize_with_timeout(image_path, page, options, timeout_seconds, use_tiling=False)
        return items, metadata

    composite_image = composite.image
    with TemporaryDirectory(prefix="drawing-ocr-vertical-composite-") as temp_dir:
        composite_path = Path(temp_dir) / "page-composite.png"
        try:
            composite_image.save(composite_path)
            items = recognize_with_timeout(composite_path, page, options, timeout_seconds, use_tiling=False)
        finally:
            composite_image.close()
    return map_vertical_composite_boxes(items, composite.panels), metadata


def build_vertical_composite(
    source_image: Image.Image,
    candidate_regions: list[tuple[int, int, int, int]],
) -> VerticalComposite:
    source = source_image if source_image.mode == "RGB" else source_image.convert("RGB")
    page_width, page_height = source.size
    prepared_regions = prepare_vertical_regions(candidate_regions, page_width, page_height)
    ranked_regions = sorted(
        prepared_regions,
        key=lambda bbox: (
            (bbox[3] - bbox[1]) / max(1, bbox[2] - bbox[0]),
            bbox_area(bbox),
            -bbox[1],
            -bbox[0],
        ),
        reverse=True,
    )[:VERTICAL_COMPOSITE_MAX_REGIONS]

    included_regions = list(ranked_regions)
    placed: list[tuple[tuple[int, int, int, int], int, tuple[int, int, int, int]]] = []
    canvas_size = (page_width, page_height)
    page_area = page_width * page_height
    max_canvas_area = min(
        HARD_MAX_OCR_PIXELS,
        page_area
        + max(
            5 * page_area,
            VERTICAL_COMPOSITE_MIN_EXTRA_PIXELS,
        ),
    )

    def fit_layout(regions: list[tuple[int, int, int, int]]) -> tuple[list[tuple[tuple[int, int, int, int], int, tuple[int, int, int, int]]], tuple[int, int]]:
        best: tuple[list[tuple[tuple[int, int, int, int], int, tuple[int, int, int, int]]], tuple[int, int]] | None = None
        for count in range(len(regions), 0, -1):
            placements, canvas = layout_vertical_composite_panels(
                page_width,
                page_height,
                regions[:count],
            )
            area = canvas[0] * canvas[1]
            if area <= max_canvas_area:
                return placements, canvas
            if best is None or len(placements) > len(best[0]):
                best = (placements, canvas)
        return best if best is not None else ([], (page_width, page_height))

    def drop_slanted_whole_pages(
        regions: list[tuple[int, int, int, int]],
    ) -> tuple[list[tuple[tuple[int, int, int, int], int, tuple[int, int, int, int]]], tuple[int, int]]:
        # Re-order: drop the slanted (45/135) whole-page entries first when
        # over budget, then drop 90/270 last. Candidate crops always stay.
        slanted_dropped = [r for r in regions if r != (0, 0, page_width, page_height)]
        while len(slanted_dropped) < len(regions):
            last = regions[len(slanted_dropped)]
            if last != (0, 0, page_width, page_height):
                break
            slanted_dropped.append(last)
        while slanted_dropped and any(
            r == (0, 0, page_width, page_height) for r in slanted_dropped
        ):
            placements, canvas = layout_vertical_composite_panels(
                page_width,
                page_height,
                slanted_dropped,
            )
            area = canvas[0] * canvas[1]
            if area <= max_canvas_area:
                return placements, canvas
            for index in range(len(slanted_dropped) - 1, -1, -1):
                if slanted_dropped[index] == (0, 0, page_width, page_height):
                    if index == 0:
                        slanted_dropped = slanted_dropped[1:] + [(0, 0, page_width, page_height)]
                    else:
                        slanted_dropped = slanted_dropped[:index] + slanted_dropped[index + 1:]
                    break
        return ([], (page_width, page_height))

    base_regions: list[tuple[int, int, int, int]] = list(included_regions)
    base_regions.append((0, 0, page_width, page_height))
    base_regions.append((0, 0, page_width, page_height))
    base_regions.append((0, 0, page_width, page_height))
    base_regions.append((0, 0, page_width, page_height))
    placements, canvas_size = fit_layout(base_regions)
    if not placements:
        placements, canvas_size = drop_slanted_whole_pages(base_regions)
    if not placements:
        placements, canvas_size = fit_layout(base_regions[: len(included_regions) + 1])
    if not placements:
        return VerticalComposite(
            image=None,
            panels=tuple([
                CompositePanel(
                    destination_bbox=(0, 0, page_width, page_height),
                    source_bbox=(0, 0, page_width, page_height),
                    rotation=0,
                    is_page=True,
                )
            ]),
            candidate_count=len(candidate_regions),
            included_region_count=0,
            degraded_reason="candidate_budget_exhausted" if candidate_regions else None,
        )
    placements_per_region = 2
    whole_page_placements = max(0, len(placements) - 2 * len(included_regions))
    kept_regions = max(0, (len(placements) - whole_page_placements) // placements_per_region)
    included_regions = list(included_regions[:kept_regions])
    panels = [
        CompositePanel(
            destination_bbox=(0, 0, page_width, page_height),
            source_bbox=(0, 0, page_width, page_height),
            rotation=0,
            is_page=True,
        )
    ]
    degraded_reason = None
    if kept_regions < len(prepared_regions):
        degraded_reason = "candidate_budget_limited"
    canvas = Image.new("RGB", canvas_size, "white")
    canvas.paste(source, (0, 0))
    seen_whole_rotations: set[tuple[int, int]] = set()
    for source_bbox, rotation, destination_bbox in placements:
        is_whole_page = source_bbox == (0, 0, page_width, page_height)
        if is_whole_page:
            key = (source_bbox, rotation)
            if key in seen_whole_rotations:
                continue
            seen_whole_rotations.add(key)
        panel_width = destination_bbox[2] - destination_bbox[0]
        panel_height = destination_bbox[3] - destination_bbox[1]
        rotated_width = source_bbox[3] - source_bbox[1]
        scale = panel_width / max(1, rotated_width) if rotated_width else 1.0
        crop = source.crop(source_bbox).rotate(rotation, expand=True)
        if scale > 1.001:
            scaled_size = (int(round(panel_width)), int(round(panel_height)))
            crop = crop.resize(scaled_size, Image.Resampling.LANCZOS)
        canvas.paste(crop, destination_bbox[:2])
        panels.append(
            CompositePanel(
                destination_bbox=destination_bbox,
                source_bbox=source_bbox,
                rotation=rotation,
                render_scale=scale,
            )
        )

    return VerticalComposite(
        image=canvas,
        panels=tuple(panels),
        candidate_count=len(candidate_regions),
        included_region_count=len(included_regions),
        degraded_reason=degraded_reason,
    )


def prepare_vertical_regions(
    candidate_regions: list[tuple[int, int, int, int]],
    page_width: int,
    page_height: int,
) -> list[tuple[int, int, int, int]]:
    region_scale = max(1.0, max(page_width, page_height) / VERTICAL_DETECTION_MAX_SIDE)
    padding = max(1, round(VERTICAL_REGION_PADDING * region_scale))
    join_gap = max(1, round(VERTICAL_REGION_JOIN_GAP * region_scale))
    expanded = [
        expand_bbox(bbox, page_width, page_height, padding)
        for bbox in candidate_regions
        if bbox_area(bbox) > 0
    ]
    merged: list[tuple[int, int, int, int]] = []
    for bbox in sorted(expanded, key=lambda item: (item[0], item[1], item[2], item[3])):
        matching_indexes = [
            index
            for index, existing in enumerate(merged)
            if bboxes_are_near(existing, bbox, join_gap)
        ]
        if not matching_indexes:
            merged.append(bbox)
            continue
        combined = bbox
        for index in reversed(matching_indexes):
            combined = union_bbox(combined, merged.pop(index))
        merged.append(combined)

    changed = True
    while changed:
        changed = False
        for left_index in range(len(merged)):
            for right_index in range(left_index + 1, len(merged)):
                if not bboxes_are_near(merged[left_index], merged[right_index], join_gap):
                    continue
                merged[left_index] = union_bbox(merged[left_index], merged[right_index])
                merged.pop(right_index)
                changed = True
                break
            if changed:
                break
    return sorted(merged, key=lambda bbox: (bbox[1], bbox[0], bbox[3], bbox[2]))


def layout_vertical_composite_panels(
    page_width: int,
    page_height: int,
    regions: list[tuple[int, int, int, int]],
    rotations: tuple[int, ...] = VERTICAL_COMPOSITE_ROTATIONS,
) -> tuple[list[tuple[tuple[int, int, int, int], int, tuple[int, int, int, int]]], tuple[int, int]]:
    tile_specs = [
        (
            bbox,
            rotation,
            max(1, bbox[3] - bbox[1]),
            max(1, bbox[2] - bbox[0]),
            max(1, math.ceil(VERTICAL_COMPOSITE_MIN_PANEL_SIDE / max(1, min(bbox[3] - bbox[1], bbox[2] - bbox[0])))),
        )
        for bbox in regions
        for rotation in rotations
    ]
    placements: list[tuple[tuple[int, int, int, int], int, tuple[int, int, int, int]]] = []
    gutter = VERTICAL_COMPOSITE_GUTTER

    if page_width >= page_height:
        canvas_width = max(
            page_width,
            max(
                (tile_width * scale + gutter * 2 for _, _, tile_width, _, scale in tile_specs),
                default=page_width,
            ),
        )
        x = gutter
        y = page_height + gutter
        row_height = 0
        for source_bbox, rotation, tile_width, tile_height, scale in tile_specs:
            dest_w = tile_width * scale
            dest_h = tile_height * scale
            if x > gutter and x + dest_w + gutter > canvas_width:
                x = gutter
                y += row_height + gutter
                row_height = 0
            destination_bbox = (x, y, x + dest_w, y + dest_h)
            placements.append((source_bbox, rotation, destination_bbox))
            x += dest_w + gutter
            row_height = max(row_height, dest_h)
        canvas_height = y + row_height + gutter
        return placements, (canvas_width, canvas_height)

    canvas_height = max(
        page_height,
        max(
            (tile_height * scale + gutter * 2 for _, _, _, tile_height, scale in tile_specs),
            default=page_height,
        ),
    )
    x = page_width + gutter
    y = gutter
    column_width = 0
    for source_bbox, rotation, tile_width, tile_height, scale in tile_specs:
        dest_w = tile_width * scale
        dest_h = tile_height * scale
        if y > gutter and y + dest_h + gutter > canvas_height:
            y = gutter
            x += column_width + gutter
            column_width = 0
        destination_bbox = (x, y, x + dest_w, y + dest_h)
        placements.append((source_bbox, rotation, destination_bbox))
        y += dest_h + gutter
        column_width = max(column_width, dest_w)
    canvas_width = x + column_width + gutter
    return placements, (canvas_width, canvas_height)


def map_vertical_composite_boxes(items: list[TextBox], panels: tuple[CompositePanel, ...]) -> list[TextBox]:
    page_items: list[TextBox] = []
    supplemental_items: list[TextBox] = []
    for item in items:
        if len(item.bbox) != 4:
            continue
        panel = panel_for_bbox(item.bbox, panels)
        if panel is None:
            continue
        mapped = item.model_copy()
        local_bbox = [
            item.bbox[0] - panel.destination_bbox[0],
            item.bbox[1] - panel.destination_bbox[1],
            item.bbox[2] - panel.destination_bbox[0],
            item.bbox[3] - panel.destination_bbox[1],
        ]
        if panel.is_page:
            mapped.bbox = local_bbox
            page_items.append(mapped)
            continue
        source_width = panel.source_bbox[2] - panel.source_bbox[0]
        source_height = panel.source_bbox[3] - panel.source_bbox[1]
        scale = panel.render_scale
        if scale > 1.0:
            local_bbox = [value / scale for value in local_bbox]
        mapped.bbox = transform_rotated_bbox(local_bbox, source_width, source_height, panel.rotation)
        mapped.bbox = [
            mapped.bbox[0] + panel.source_bbox[0],
            mapped.bbox[1] + panel.source_bbox[1],
            mapped.bbox[2] + panel.source_bbox[0],
            mapped.bbox[3] + panel.source_bbox[1],
        ]
        if is_vertical_source_box(mapped.bbox):
            supplemental_items.append(mapped)
    return dedupe_text_boxes(page_items + supplemental_items)


def panel_for_bbox(bbox: list[float], panels: tuple[CompositePanel, ...]) -> CompositePanel | None:
    center_x, center_y = bbox_center(bbox)
    item_area = max(1.0, abs(bbox[2] - bbox[0]) * abs(bbox[3] - bbox[1]))
    ranked: list[tuple[float, CompositePanel]] = []
    for panel in panels:
        left, top, right, bottom = panel.destination_bbox
        if not (left <= center_x <= right and top <= center_y <= bottom):
            continue
        intersection = bbox_intersection_area(bbox, panel.destination_bbox)
        ranked.append((intersection / item_area, panel))
    if not ranked:
        return None
    overlap_ratio, panel = max(ranked, key=lambda entry: entry[0])
    return panel if overlap_ratio >= 0.8 else None


def expand_bbox(
    bbox: tuple[int, int, int, int],
    page_width: int,
    page_height: int,
    padding: int,
) -> tuple[int, int, int, int]:
    return (
        max(0, bbox[0] - padding),
        max(0, bbox[1] - padding),
        min(page_width, bbox[2] + padding),
        min(page_height, bbox[3] + padding),
    )


def bboxes_are_near(
    left: tuple[int, int, int, int],
    right: tuple[int, int, int, int],
    gap: int,
) -> bool:
    horizontal_gap = max(0, max(left[0], right[0]) - min(left[2], right[2]))
    vertical_gap = max(0, max(left[1], right[1]) - min(left[3], right[3]))
    return horizontal_gap <= gap and vertical_gap <= gap


def union_bbox(
    left: tuple[int, int, int, int],
    right: tuple[int, int, int, int],
) -> tuple[int, int, int, int]:
    return (
        min(left[0], right[0]),
        min(left[1], right[1]),
        max(left[2], right[2]),
        max(left[3], right[3]),
    )


def bbox_area(bbox: tuple[int, int, int, int]) -> int:
    return max(0, bbox[2] - bbox[0]) * max(0, bbox[3] - bbox[1])


def bbox_intersection_area(
    bbox: list[float],
    panel_bbox: tuple[int, int, int, int],
) -> float:
    left = max(min(bbox[0], bbox[2]), panel_bbox[0])
    top = max(min(bbox[1], bbox[3]), panel_bbox[1])
    right = min(max(bbox[0], bbox[2]), panel_bbox[2])
    bottom = min(max(bbox[1], bbox[3]), panel_bbox[3])
    return max(0.0, right - left) * max(0.0, bottom - top)


def recognize_vertical_supplement(
    image_path: Path,
    page: int,
    options: OcrOptions,
    timeout_seconds: int,
    use_tiling: bool = False,
    tile_size: int = 1800,
    tile_overlap: int = 240,
) -> list[TextBox]:
    supplements: list[TextBox] = []
    with Image.open(image_path) as image, TemporaryDirectory(prefix="drawing-ocr-vertical-") as temp_dir:
        width, height = image.size
        temp_path = Path(temp_dir)
        for rotation in VERTICAL_SUPPLEMENT_ROTATIONS:
            rotated_path = temp_path / f"page-rotated-{rotation}.png"
            image.rotate(rotation, expand=True).save(rotated_path)
            try:
                rotated_items = recognize_with_timeout(
                    rotated_path,
                    page,
                    options,
                    timeout_seconds,
                    use_tiling=use_tiling,
                    tile_size=tile_size,
                    tile_overlap=tile_overlap,
                )
            except Exception as exc:
                # PaddlePaddle PIR on Windows can throw TypeError/AttributeError during rotated OCR.
                # Catch all to ensure the main OCR result is still returned.
                logger.debug("Vertical supplement OCR failed for rotation %s: %s", rotation, exc)
                continue
            mapped_items = transform_rotated_text_boxes(rotated_items, width, height, rotation)
            supplements.extend(item for item in mapped_items if is_vertical_source_box(item.bbox))
    return prefer_confident_overlapping_text_boxes(supplements)


def prefer_confident_overlapping_text_boxes(items: list[TextBox]) -> list[TextBox]:
    ranked = sorted(
        enumerate(items),
        key=lambda entry: entry[1].confidence if entry[1].confidence is not None else -1.0,
        reverse=True,
    )
    selected: list[tuple[int, TextBox]] = []
    for index, item in ranked:
        if any(bbox_iou(item.bbox, existing.bbox) >= 0.35 for _, existing in selected):
            continue
        selected.append((index, item))
    return [item for _, item in sorted(selected, key=lambda entry: entry[0])]


def transform_rotated_text_boxes(items: list[TextBox], width: int, height: int, rotation: int) -> list[TextBox]:
    transformed: list[TextBox] = []
    for item in items:
        copy = item.model_copy(deep=True)
        if len(copy.bbox) == 4:
            copy.bbox = transform_rotated_bbox(copy.bbox, width, height, rotation)
        transformed.append(copy)
    return transformed


def transform_rotated_bbox(bbox: list[float], orig_width: int, orig_height: int, rotation: int) -> list[float]:
    if rotation % 360 == 0:
        return bbox
    rotated_w = orig_height if rotation % 180 != 0 else orig_width
    rotated_h = orig_width if rotation % 180 != 0 else orig_height
    x1, y1, x2, y2 = min(bbox[0], bbox[2]), min(bbox[1], bbox[3]), max(bbox[0], bbox[2]), max(bbox[1], bbox[3])
    points = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    original_points = [inverse_rotated_point(point, rotated_w, rotated_h, rotation) for point in points]
    xs = [point[0] for point in original_points]
    ys = [point[1] for point in original_points]
    return [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]


def inverse_rotated_point(point: tuple[float, float], rotated_w: int, rotated_h: int, rotation: int) -> tuple[float, float]:
    x, y = point
    normalized_rotation = rotation % 360
    if normalized_rotation == 0:
        return x, y
    if normalized_rotation == 90:
        return rotated_h - 1 - y, x
    if normalized_rotation == 180:
        return rotated_w - 1 - x, rotated_h - 1 - y
    if normalized_rotation == 270:
        return y, rotated_w - 1 - x
    return x, y


def is_vertical_source_box(bbox: list[float]) -> bool:
    if len(bbox) != 4:
        return False
    width = max(1.0, abs(bbox[2] - bbox[0]))
    height = max(1.0, abs(bbox[3] - bbox[1]))
    return height >= width * 1.25


def _recognize_worker(
    image_path: str,
    page: int,
    options_payload: dict[str, Any],
    queue: Any,
    use_tiling: bool,
    tile_size: int,
    tile_overlap: int,
) -> None:
    try:
        options = OcrOptions.model_validate(options_payload)
        if use_tiling:
            items = recognize_tiled(Path(image_path), page, options, tile_size, tile_overlap)
        else:
            items = get_ocr_provider(options.provider).recognize(Path(image_path), page, options)
        queue.put({"ok": True, "items": [item.model_dump() for item in items]})
    except Exception as exc:  # pragma: no cover - exercised through subprocess in integration
        queue.put({"ok": False, "error": str(exc)})


def recognize_tiled(image_path: Path, page: int, options: OcrOptions, tile_size: int, overlap: int) -> list[TextBox]:
    provider = get_ocr_provider(options.provider)
    with Image.open(image_path) as image:
        width, height = image.size
        tiles = list(iter_tiles(width, height, tile_size, overlap))
        if len(tiles) <= 1:
            return provider.recognize(image_path, page, options)
        items: list[TextBox] = []
        with TemporaryDirectory(prefix="drawing-ocr-tiles-") as temp_dir:
            temp_path = Path(temp_dir)
            for index, (left, top, right, bottom) in enumerate(tiles, start=1):
                tile_path = temp_path / f"tile-{index}.png"
                image.crop((left, top, right, bottom)).save(tile_path)
                tile_items = provider.recognize(tile_path, page, options)
                items.extend(offset_text_boxes(tile_items, left, top))
    return dedupe_text_boxes(items)


def iter_tiles(width: int, height: int, tile_size: int, overlap: int) -> list[tuple[int, int, int, int]]:
    tile_size = max(1, int(tile_size))
    overlap = max(0, min(int(overlap), tile_size - 1))
    step = max(1, tile_size - overlap)

    x_positions = axis_positions(width, tile_size, step)
    y_positions = axis_positions(height, tile_size, step)
    return [
        (x, y, min(width, x + tile_size), min(height, y + tile_size))
        for y in y_positions
        for x in x_positions
    ]


def axis_positions(length: int, tile_size: int, step: int) -> list[int]:
    if length <= tile_size:
        return [0]
    positions = list(range(0, max(1, length - tile_size + 1), step))
    last = length - tile_size
    if positions[-1] != last:
        positions.append(last)
    return positions


def offset_text_boxes(items: list[TextBox], offset_x: int, offset_y: int) -> list[TextBox]:
    shifted: list[TextBox] = []
    for item in items:
        copy = item.model_copy(deep=True)
        if len(copy.bbox) == 4:
            copy.bbox = [
                copy.bbox[0] + offset_x,
                copy.bbox[1] + offset_y,
                copy.bbox[2] + offset_x,
                copy.bbox[3] + offset_y,
            ]
        shifted.append(copy)
    return shifted


def dedupe_text_boxes(items: list[TextBox]) -> list[TextBox]:
    deduped: list[TextBox] = []
    for item in items:
        if not any(is_duplicate_text_box(item, existing) for existing in deduped):
            deduped.append(item)
    return suppress_conflicting_text_boxes(deduped)


def suppress_conflicting_text_boxes(items: list[TextBox]) -> list[TextBox]:
    """Drop the weaker of two heavily overlapping boxes that disagree on the text.

    The same annotation is often read twice - once from an overlapping OCR tile and
    once from the whole page - and the two readings can differ (``⌀80`` vs ``Q8``).
    Keeping both produces a duplicate hit, one false positive and one wrong text.
    The reading with more digits wins; equal digit counts fall back to confidence.
    """
    ordered = sorted(items, key=lambda item: (-_text_digit_count(item.text), -(item.confidence or 0.0)))
    kept: list[TextBox] = []
    for item in ordered:
        conflict = next(
            (existing for existing in kept if _boxes_conflict(item, existing)),
            None,
        )
        if conflict is None:
            kept.append(item)
    return kept


def _boxes_conflict(first: TextBox, second: TextBox) -> bool:
    if len(first.bbox) != 4 or len(second.bbox) != 4:
        return False
    if normalize_text(first.text) == normalize_text(second.text):
        return False
    return _overlap_over_smaller(first.bbox, second.bbox) >= CONFLICTING_BOX_OVERLAP


def _overlap_over_smaller(first: list[float], second: list[float]) -> float:
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[2], second[2])
    bottom = min(first[3], second[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    if intersection <= 0:
        return 0.0
    first_area = max(0.0, first[2] - first[0]) * max(0.0, first[3] - first[1])
    second_area = max(0.0, second[2] - second[0]) * max(0.0, second[3] - second[1])
    smaller = min(first_area, second_area)
    return intersection / smaller if smaller > 0 else 0.0


def _text_digit_count(text: str) -> int:
    return sum(1 for character in str(text) if character.isdigit())


def is_duplicate_text_box(a: TextBox, b: TextBox) -> bool:
    if normalize_text(a.text) != normalize_text(b.text):
        return False
    if len(a.bbox) != 4 or len(b.bbox) != 4:
        return False
    if bbox_iou(a.bbox, b.bbox) >= 0.45:
        return True
    ax, ay = bbox_center(a.bbox)
    bx, by = bbox_center(b.bbox)
    return abs(ax - bx) <= 18 and abs(ay - by) <= 18


def normalize_text(text: str) -> str:
    return "".join(str(text).split()).lower()


def bbox_center(bbox: list[float]) -> tuple[float, float]:
    return ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)


def bbox_iou(a: list[float], b: list[float]) -> float:
    left = max(a[0], b[0])
    top = max(a[1], b[1])
    right = min(a[2], b[2])
    bottom = min(a[3], b[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    if intersection <= 0:
        return 0.0
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - intersection
    return intersection / union if union else 0.0
