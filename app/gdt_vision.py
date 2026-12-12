from __future__ import annotations

from functools import lru_cache
from math import ceil, floor
from pathlib import Path
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.gdt_symbols import load_gdt_symbols
from app.models import TextBox
from app.ocr import estimate_text_orientation


VISUAL_GDT_TEXT_RE = re.compile(
    r"^(?:7\.\d{2,3}|[ΦφØ⌀]?(?:0?\.\d{2,3}|\d{2,3})M?[A-Z](?:-?[A-Z]){0,3}|(?:0?\.\d{2,3}|\d{2,3}))$",
    re.IGNORECASE,
)
COMPACT_DATUM_RE = re.compile(
    r"^(?P<nominal>0?\.?\d{2,3})(?P<datums>[A-Z](?:-?[A-Z])*)$",
    re.IGNORECASE,
)
CONTROL_SYMBOL_PREFIX_RE = re.compile(
    "^(?:"
    + "|".join(
        re.escape(token)
        for definition in load_gdt_symbols()
        if definition.kind == "control"
        for token in sorted(definition.tokens, key=len, reverse=True)
    )
    + ")"
)
VERTICAL_DIAMETER_TEXT_RE = re.compile(r"^\d+(?:\.\d+)?(?:±\d+(?:\.\d+)?)?$")
GDT_DIAMETER_ALIAS_RE = re.compile(
    r"^(?:[COQ](?=(?:0?\.\d{2,3}|\d{2,3})[MLPT]?[A-Z](?:-?[A-Z]){0,3}$)|0(?=0\.\d{2,3}[MLPT]?[A-Z](?:-?[A-Z]){0,3}$))",
    re.IGNORECASE,
)
GDT_SYMBOL_FONT_PATH = Path(__file__).resolve().parents[1] / "static" / "fonts" / "Y14.5-2018.ttf"


def recover_visual_gdt_symbols(items: list[TextBox], page_images: dict[int, Path]) -> list[TextBox]:
    images: dict[int, object] = {}
    detections: list[tuple[str | None, bool, list[float] | None]] = []
    for item in items:
        compact = re.sub(r"\s+", "", item.text)
        if CONTROL_SYMBOL_PREFIX_RE.match(compact) is not None:
            detections.append((None, False, None))
            continue
        body = normalize_visual_gdt_body(CONTROL_SYMBOL_PREFIX_RE.sub("", compact, count=1))
        image_path = page_images.get(item.page)
        visual_gdt_candidate = len(item.bbox) == 4 and VISUAL_GDT_TEXT_RE.fullmatch(body) is not None
        vertical_diameter_candidate = is_vertical_diameter_candidate(item, compact)
        if image_path is None or not (visual_gdt_candidate or vertical_diameter_candidate):
            detections.append((None, False, None))
            continue
        if item.page not in images:
            images[item.page] = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        image = images[item.page]
        if visual_gdt_candidate:
            detections.append(detect_gdt_control_symbol(image, item.bbox) if image is not None else (None, False, None))
        else:
            detections.append((None, False, None))

    recovered: list[TextBox] = []
    for item_index, item in enumerate(items):
        compact = re.sub(r"\s+", "", item.text)
        body = normalize_visual_gdt_body(CONTROL_SYMBOL_PREFIX_RE.sub("", compact, count=1))
        image = images.get(item.page)
        symbol, wide_value_cell, control_bbox = detections[item_index]
        if (
            symbol == "∥"
            and not has_stacked_flatness_above(item_index, items, detections)
            and not has_geometric_datum_body(body)
        ):
            symbol = None
            control_bbox = None
        if symbol == "⟂" and likely_omitted_modifier(item, body):
            wide_value_cell = True
        had_control_prefix = CONTROL_SYMBOL_PREFIX_RE.match(compact) is not None
        if symbol:
            corrected_text = corrected_visual_gdt_text(body, symbol, wide_value_cell)
        elif had_control_prefix and should_remove_unverified_control_prefix(item, body):
            corrected_text = body
        else:
            corrected_text = compact
        if corrected_text == compact and control_bbox is None:
            if image is None or not has_vertical_diameter_symbol(image, item):
                recovered.append(item)
                continue
            copy = item.model_copy(deep=True)
            copy.text = restored_vertical_diameter_text(compact)
            recovered.append(copy)
            continue
        copy = item.model_copy(deep=True)
        copy.text = corrected_text
        if control_bbox is not None:
            copy.bbox = merge_bbox(copy.bbox, control_bbox)
        if image is not None and has_vertical_diameter_symbol(image, copy):
            copy.text = restored_vertical_diameter_text(copy.text)
        recovered.append(copy)
    return recovered


def normalize_visual_gdt_body(text: str) -> str:
    return GDT_DIAMETER_ALIAS_RE.sub("⌀", text, count=1)


def has_geometric_datum_body(text: str) -> bool:
    return COMPACT_DATUM_RE.fullmatch(re.sub(r"^[ΦφØ⌀]", "", text, count=1)) is not None


def should_remove_unverified_control_prefix(item: TextBox, body: str) -> bool:
    return (
        item.confidence is not None
        and item.confidence < 0.85
        and re.fullmatch(r"\d{2,4}", body) is not None
    )


def is_vertical_diameter_candidate(item: TextBox, text: str) -> bool:
    if len(item.bbox) != 4 or VERTICAL_DIAMETER_TEXT_RE.fullmatch(text) is None:
        return False
    width = max(1.0, item.bbox[2] - item.bbox[0])
    height = max(1.0, item.bbox[3] - item.bbox[1])
    minimum_aspect_ratio = 2.5 if "±" in text else 1.35
    return height >= width * minimum_aspect_ratio


def restored_vertical_diameter_text(text: str) -> str:
    compact = re.sub(r"\s+", "", text)
    compact = re.sub(r"^0(?=\d+\.)", "", compact)
    return f"Φ{compact}"


def has_vertical_diameter_symbol(image, item: TextBox) -> bool:
    compact = re.sub(r"\s+", "", item.text)
    if not is_vertical_diameter_candidate(item, compact):
        return False
    x1, y1, x2, y2 = [round(value) for value in item.bbox]
    crop = image[max(0, y1) : min(image.shape[0], y2), max(0, x1) : min(image.shape[1], x2)]
    if crop.size == 0:
        return False
    template = visual_diameter_symbol_template()
    for rotation in (cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE):
        horizontal = cv2.rotate(crop, rotation)
        if "±" not in compact and not has_expected_vertical_glyph_count(horizontal, compact):
            continue
        symbol_width = max(8, round(horizontal.shape[0] * 0.52))
        symbol_crop = horizontal[:, :symbol_width]
        _, binary = cv2.threshold(symbol_crop, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        normalized = normalize_symbol_mask(binary)
        if normalized is not None and symbol_template_distance(normalized, template) <= 0.045:
            return True
    return False


def has_expected_vertical_glyph_count(horizontal, text: str) -> bool:
    normalized_text = re.sub(r"^0(?=\d+\.)", "", text)
    expected = sum(character.isdigit() or character == "." for character in normalized_text) + 1
    _, binary = cv2.threshold(horizontal, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    ink_columns = np.where(binary.any(axis=0))[0]
    groups = collapse_adjacent_positions(ink_columns.tolist())
    return expected <= len(groups) <= expected + 1


@lru_cache(maxsize=1)
def visual_diameter_symbol_template() -> np.ndarray:
    definition = next(symbol for symbol in load_gdt_symbols() if symbol.key == "diameter_symbol")
    font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 64)
    image = Image.new("L", (100, 100), 255)
    ImageDraw.Draw(image).text((10, 5), definition.font_glyph, font=font, fill=0)
    normalized = normalize_symbol_mask((np.asarray(image) < 128).astype("uint8"))
    if normalized is None:
        raise RuntimeError("无法生成直径符号视觉模板")
    return normalized


def corrected_visual_gdt_text(text: str, symbol: str | None, wide_value_cell: bool) -> str:
    if symbol is None:
        return text
    body = text
    if symbol == "⏥" and re.fullmatch(r"7\.\d{2,3}", body):
        body = body[1:]
    datum_match = COMPACT_DATUM_RE.fullmatch(body)
    if symbol == "⟂" and wide_value_cell and datum_match is not None:
        body = f"{datum_match.group('nominal')}M{datum_match.group('datums')}"
    return f"{symbol}{body}"


def likely_omitted_modifier(item: TextBox, text: str) -> bool:
    if COMPACT_DATUM_RE.fullmatch(text) is None or len(item.bbox) != 4:
        return False
    if re.fullmatch(r"(?:0?\.\d{2,3}|\d{2,3})M[A-Z](?:-?[A-Z]){0,3}", text, re.IGNORECASE):
        return False
    width = max(0.0, item.bbox[2] - item.bbox[0])
    height = max(1.0, item.bbox[3] - item.bbox[1])
    return width / (height * len(text)) >= 0.75


def detect_gdt_control_symbol(image, bbox: list[float]) -> tuple[str | None, bool, list[float] | None]:
    if is_vertical_gdt_text_bbox(bbox):
        image_height = image.shape[0]
        rotated_image = cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
        x1, y1, x2, y2 = bbox
        rotated_bbox = [image_height - y2, x1, image_height - y1, x2]
        symbol, wide_value_cell, control_bbox = detect_horizontal_gdt_control_symbol(
            rotated_image,
            rotated_bbox,
            cross_axis_padding=0.75,
            max_border_gap_ratio=2.5,
            allow_heuristic=False,
        )
        if control_bbox is None:
            return symbol, wide_value_cell, None
        return symbol, wide_value_cell, [
            control_bbox[1],
            image_height - control_bbox[2],
            control_bbox[3],
            image_height - control_bbox[0],
        ]
    return detect_horizontal_gdt_control_symbol(image, bbox)


def is_vertical_gdt_text_bbox(bbox: list[float]) -> bool:
    width = max(1.0, bbox[2] - bbox[0])
    height = max(1.0, bbox[3] - bbox[1])
    return height >= width * 1.5


def detect_horizontal_gdt_control_symbol(
    image,
    bbox: list[float],
    cross_axis_padding: float = 0.5,
    max_border_gap_ratio: float = 1.75,
    allow_heuristic: bool = True,
) -> tuple[str | None, bool, list[float] | None]:
    x1, y1, x2, y2 = bbox
    height = max(6.0, y2 - y1)
    window_x1 = max(0, floor(x1 - 3 * height))
    window_x2 = min(image.shape[1], ceil(max(x2 + 3 * height, x1 + 6 * height)))
    window_y1 = max(0, floor(y1 - cross_axis_padding * height))
    window_y2 = min(image.shape[0], ceil(y2 + cross_axis_padding * height))
    if window_x2 - window_x1 < 8 or window_y2 - window_y1 < 6:
        return None, False, None

    crop = image[window_y1:window_y2, window_x1:window_x2]
    _, binary = cv2.threshold(crop, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    vertical_lines = collapse_adjacent_positions(
        [
            index
            for index in range(binary.shape[1])
            if longest_ink_run(binary[:, index]) >= height * 0.9
        ]
    )
    candidate_cells = []
    for left_index, left in enumerate(vertical_lines):
        for right_index in range(left_index + 1, len(vertical_lines) - 1):
            right = vertical_lines[right_index]
            cell_width = right - left
            if not 0.7 * height <= cell_width <= 2.5 * height:
                continue
            next_line = vertical_lines[right_index + 1]
            if not has_gdt_frame_horizontal_borders(
                binary,
                left,
                next_line,
                height,
                max_border_gap_ratio,
            ):
                continue
            candidate_cells.append((abs(window_x1 + right - x1), left, right, next_line))
    if not candidate_cells:
        return None, False, None

    for _, left, right, next_line in sorted(candidate_cells):
        cell = binary[2:-2, left + 2 : right - 1]
        symbol = classify_control_cell(cell, allow_heuristic=allow_heuristic)
        if symbol is None:
            continue
        wide_value_cell = next_line - right >= 2.5 * height
        control_bbox = [
            float(window_x1 + left),
            float(window_y1),
            float(window_x1 + right),
            float(window_y2),
        ]
        return symbol, wide_value_cell, control_bbox
    return None, False, None


def has_gdt_frame_horizontal_borders(
    binary,
    left: int,
    right: int,
    text_height: float,
    max_border_gap_ratio: float = 1.75,
) -> bool:
    span = binary[:, max(0, left) : min(binary.shape[1], right + 1)]
    if span.shape[1] < 4:
        return False
    horizontal_lines = collapse_adjacent_positions(
        [
            index
            for index in range(span.shape[0])
            if longest_ink_run(span[index, :]) >= span.shape[1] * 0.75
        ]
    )
    border_gap = horizontal_lines[-1] - horizontal_lines[0] if len(horizontal_lines) >= 2 else 0
    return text_height * 0.6 <= border_gap <= text_height * max_border_gap_ratio


def has_stacked_flatness_above(
    lower_index: int,
    items: list[TextBox],
    detections: list[tuple[str | None, bool, list[float] | None]],
) -> bool:
    lower = items[lower_index]
    lower_text = CONTROL_SYMBOL_PREFIX_RE.sub("", re.sub(r"\s+", "", lower.text), count=1)
    if COMPACT_DATUM_RE.fullmatch(lower_text) is None or len(lower.bbox) != 4:
        return False
    lower_center_x = (lower.bbox[0] + lower.bbox[2]) / 2
    lower_height = max(1.0, lower.bbox[3] - lower.bbox[1])
    for upper, (symbol, _, _) in zip(items, detections):
        if symbol != "⏥" or upper.page != lower.page or len(upper.bbox) != 4:
            continue
        vertical_gap = lower.bbox[1] - upper.bbox[3]
        upper_center_x = (upper.bbox[0] + upper.bbox[2]) / 2
        if (
            0 <= vertical_gap <= max(8.0, lower_height)
            and abs(upper_center_x - lower_center_x) <= max(8.0, lower_height)
        ):
            return True
    return False


def merge_bbox(first: list[float], second: list[float]) -> list[float]:
    return [
        min(first[0], second[0]),
        min(first[1], second[1]),
        max(first[2], second[2]),
        max(first[3], second[3]),
    ]


def collapse_adjacent_positions(positions: list[int]) -> list[int]:
    groups: list[list[int]] = []
    for position in positions:
        if not groups or position > groups[-1][-1] + 1:
            groups.append([position])
        else:
            groups[-1].append(position)
    return [round(sum(group) / len(group)) for group in groups]


def longest_ink_run(column) -> int:
    longest = 0
    current = 0
    for value in column:
        current = current + 1 if value else 0
        longest = max(longest, current)
    return longest


def classify_control_cell(cell, allow_heuristic: bool = True) -> str | None:
    if cell.size == 0 or min(cell.shape) < 3:
        return None
    if looks_like_concentricity(cell):
        return "◎"
    template_symbol = match_control_symbol_template(cell)
    if template_symbol is not None:
        return template_symbol
    if not allow_heuristic:
        return None
    row_sums = cell.sum(axis=1)
    column_sums = cell.sum(axis=0)
    content_rows = row_sums < cell.shape[1] * 0.9
    if not content_rows.any():
        return None
    filtered_rows = row_sums[content_rows]
    long_rows = int((filtered_rows >= cell.shape[1] * 0.55).sum())
    dominant_vertical = column_sums.max() >= cell.shape[0] * 0.6
    if dominant_vertical and long_rows >= 2:
        return "⌖"
    if dominant_vertical and long_rows <= 1:
        return "⟂"
    if not dominant_vertical and long_rows >= 2:
        return "⏥"
    if not dominant_vertical and long_rows == 0 and looks_like_line_profile(cell):
        return "⌒"
    ink_density = float(cell.sum()) / cell.size
    if not dominant_vertical and long_rows == 0 and ink_density >= 0.10:
        return "∥"
    return None


def looks_like_concentricity(cell) -> bool:
    content = symbol_content_mask(cell)
    contours, hierarchy = cv2.findContours(content, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return False
    for start_index in range(len(contours)):
        chain = []
        contour_index = start_index
        while contour_index >= 0:
            contour = contours[contour_index]
            area = cv2.contourArea(contour)
            perimeter = cv2.arcLength(contour, True)
            x, y, width, height = cv2.boundingRect(contour)
            circularity = 4 * np.pi * area / (perimeter * perimeter) if perimeter else 0
            if (
                min(width, height) < 5
                or not 0.7 <= width / max(1, height) <= 1.3
                or circularity < 0.6
            ):
                break
            chain.append((x + width / 2, y + height / 2, max(width, height)))
            contour_index = hierarchy[0][contour_index][2]
        if len(chain) < 4:
            continue
        center_x, center_y, size = chain[0]
        if all(
            abs(x - center_x) <= size * 0.12 and abs(y - center_y) <= size * 0.12
            for x, y, _ in chain[1:]
        ):
            return True
    return False


def looks_like_line_profile(cell) -> bool:
    component_count, labels, stats, _ = cv2.connectedComponentsWithStats(cell.astype("uint8"), 8)
    components = []
    for index in range(1, component_count):
        x, y, width, height, area = stats[index]
        if area < 6 or width >= cell.shape[1] * 0.85:
            continue
        components.append((index, x, y, width, height, area))
    if len(components) != 1:
        return False

    index, x, y, width, height, _ = components[0]
    if width < cell.shape[1] * 0.45 or height < cell.shape[0] * 0.25 or width < height * 1.1:
        return False
    component = (labels[y : y + height, x : x + width] == index).astype("uint8")
    _, hierarchy = cv2.findContours(component, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    return hierarchy is None or not any(entry[3] >= 0 for entry in hierarchy[0])


def match_control_symbol_template(cell) -> str | None:
    normalized = normalize_symbol_mask(cell)
    if normalized is None:
        return None
    scores = rank_control_symbol_templates(normalized, cell)
    if not scores or scores[0][0] > 0.08:
        return None
    if len(scores) > 1 and scores[1][0] - scores[0][0] < 0.01:
        return None
    return scores[0][1]


def count_symbol_holes(mask: np.ndarray) -> int:
    """Number of enclosed background regions (loops) inside a symbol mask.

    Loop-bearing symbols (circularity, cylindricity, position, concentricity, ...)
    are the only ones with holes; stroke-only symbols (parallelism, perpendicularity,
    ...) have none. The chamfer distance alone mixes them up, because the two strokes
    of the parallelism glyph happen to sit on the diagonal of a circle-with-slash.
    """
    binary = (np.asarray(mask) > 0).astype(np.uint8)
    if not binary.any():
        return 0
    # 1px thinned skeletons break 4-connected loops under MORPH_CLOSE (dilate then erode);
    # dilate once without eroding back when strokes are hairline/skeleton-thin.
    stroke_dist = cv2.distanceTransform(binary, cv2.DIST_L2, 3)
    if float(stroke_dist.max()) <= 1.5:
        closed = cv2.dilate(binary, np.ones((3, 3), np.uint8), iterations=1)
    else:
        closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(1 - closed, 4)
    border = set(labels[0, :].tolist()) | set(labels[-1, :].tolist())
    border |= set(labels[:, 0].tolist()) | set(labels[:, -1].tolist())
    ys, xs = np.where(binary > 0)
    fg_box_area = int((ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1))
    min_hole_area = max(4, int(fg_box_area * 0.008))
    return sum(
        1
        for index in range(1, count)
        if index not in border and stats[index, cv2.CC_STAT_AREA] >= min_hole_area
    )


def rank_control_symbol_templates(
    normalized: np.ndarray,
    drawing_mask: np.ndarray | None = None,
) -> list[tuple[float, str]]:
    """Rank the 14 ASME/ISO control symbols, keeping loop-count compatible candidates."""
    drawing_holes = count_symbol_holes(drawing_mask) if drawing_mask is not None else 0
    scored = [
        (symbol_template_distance(normalized, template), symbol, holes)
        for symbol, template, holes in visual_control_symbol_templates_with_holes()
    ]
    exact = [entry for entry in scored if entry[2] == drawing_holes]
    if exact:
        compatible = exact
    else:
        compatible = [entry for entry in scored if (drawing_holes > 0) == (entry[2] > 0)] or scored
    return sorted((distance, symbol) for distance, symbol, _ in compatible)


@lru_cache(maxsize=1)
def visual_control_symbol_templates_with_holes() -> tuple[tuple[str, np.ndarray, int], ...]:
    font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 64)
    entries = []
    for definition in load_gdt_symbols():
        if definition.kind != "control" or not definition.symbols or not definition.font_glyph:
            continue
        image = Image.new("L", (100, 100), 255)
        ImageDraw.Draw(image).text((10, 5), definition.font_glyph, font=font, fill=0)
        raw = (np.asarray(image) < 128).astype("uint8")
        normalized = normalize_symbol_mask(raw)
        if normalized is not None:
            entries.append((definition.symbols[0], normalized, count_symbol_holes(raw)))
    return tuple(entries)


@lru_cache(maxsize=1)
def visual_control_symbol_templates() -> tuple[tuple[str, np.ndarray], ...]:
    font = ImageFont.truetype(str(GDT_SYMBOL_FONT_PATH), 64)
    templates = []
    for definition in load_gdt_symbols():
        if definition.kind != "control" or not definition.symbols or not definition.font_glyph:
            continue
        image = Image.new("L", (100, 100), 255)
        ImageDraw.Draw(image).text((10, 5), definition.font_glyph, font=font, fill=0)
        normalized = normalize_symbol_mask((np.asarray(image) < 128).astype("uint8"))
        if normalized is not None:
            templates.append((definition.symbols[0], normalized))
    return tuple(templates)


def normalize_symbol_mask(mask) -> np.ndarray | None:
    content = symbol_content_mask(mask)
    rows, columns = np.where(content)
    if not len(columns):
        return None
    crop = content[rows.min() : rows.max() + 1, columns.min() : columns.max() + 1]
    scale = min(50 / crop.shape[1], 50 / crop.shape[0])
    resized = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    normalized = np.zeros((64, 64), dtype="uint8")
    top = (64 - resized.shape[0]) // 2
    left = (64 - resized.shape[1]) // 2
    normalized[top : top + resized.shape[0], left : left + resized.shape[1]] = resized
    return thin_binary_mask(normalized)


def symbol_content_mask(mask) -> np.ndarray:
    component_count, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype("uint8"), 8)
    content = np.zeros_like(mask, dtype="uint8")
    for index in range(1, component_count):
        x, _, width, _, area = stats[index]
        touches_side = x <= 1 or x + width >= mask.shape[1] - 1
        if area < 6 or (touches_side and width >= mask.shape[1] * 0.85):
            continue
        content[labels == index] = 1
    return content


def thin_binary_mask(mask: np.ndarray) -> np.ndarray:
    remaining = mask.copy()
    skeleton = np.zeros_like(remaining)
    kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    while remaining.any():
        opened = cv2.morphologyEx(remaining, cv2.MORPH_OPEN, kernel)
        skeleton |= remaining & ~opened
        remaining = cv2.erode(remaining, kernel)
    return skeleton


def symbol_template_distance(first: np.ndarray, second: np.ndarray) -> float:
    first_distance = cv2.distanceTransform(1 - first, cv2.DIST_L2, 3)
    second_distance = cv2.distanceTransform(1 - second, cv2.DIST_L2, 3)
    return float((first_distance[second > 0].mean() + second_distance[first > 0].mean()) / 128)


NUMERIC_ONLY_DIM_RE = re.compile(r"^(?:\d{1,4}(?:\.\d{1,4})?)(?:\s*(?:±|\+/-|\+|-)\s*\d+(?:\.\d+)?(?:/-?\d+(?:\.\d+)?)?)?$")


COUNTED_DIM_PREFIX_RE = re.compile(r"^(?P<count>\d{1,2})\s*[xX×]\s*")


def has_counted_diameter_symbol(
    gray: np.ndarray,
    bbox: list[float],
    prefix_glyphs: int,
    distance_threshold: float,
) -> bool:
    angle, rect = estimate_text_orientation(gray, bbox) or (0.0, bbox)
    x1, y1, x2, y2 = rect
    width, height = round(x2 - x1), round(y2 - y1)
    if width < 8 or height < 8:
        return False
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    transform = cv2.getRotationMatrix2D((cx, cy), angle, 1)
    transform[:, 2] += [width / 2 - cx, height / 2 - cy]
    crop = cv2.warpAffine(gray, transform, (width, height), borderValue=255)
    _, binary = cv2.threshold(crop, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    # The glyph immediately after the count and multiplication sign is the only candidate.
    glyphs = sorted(
        (
            (x, y, glyph_width, glyph_height, index)
            for index, (x, y, glyph_width, glyph_height, area) in enumerate(stats[1:], start=1)
            if area >= 8 and glyph_height >= height * 0.25 and glyph_width <= height
        ),
    )
    if len(glyphs) <= prefix_glyphs:
        return False
    x, y, glyph_width, glyph_height, index = glyphs[prefix_glyphs]
    glyph = np.pad((labels[y:y + glyph_height, x:x + glyph_width] == index).astype(np.uint8), 3)
    if count_symbol_holes(glyph) != 2:
        return False
    normalized = normalize_symbol_mask(glyph)
    # Inside a callout the next component might be a digit such as 8, so require a close shape match.
    return normalized is not None and symbol_template_distance(
        normalized, visual_diameter_symbol_template()
    ) <= min(0.035, distance_threshold)


def recover_local_diameter_symbols(
    items: list[TextBox],
    page_images: dict[int, Path],
    *,
    distance_threshold: float = 0.065,
) -> list[TextBox]:
    """Restore a visually verified diameter glyph next to a numeric dimension.

    Standalone sizes use a narrow probe left of the box. Counted sizes can contain
    the omitted glyph inside the box, between the multiplication sign and the size.
    """
    images: dict[int, np.ndarray] = {}
    template = visual_diameter_symbol_template()
    output: list[TextBox] = []

    for item in items:
        text = (item.text or "").strip()
        count_prefix = COUNTED_DIM_PREFIX_RE.match(text)
        dimension_text = text[count_prefix.end():] if count_prefix else text
        if len(item.bbox) != 4 or NUMERIC_ONLY_DIM_RE.fullmatch(dimension_text) is None:
            output.append(item)
            continue

        img_path = page_images.get(item.page)
        if img_path is None:
            output.append(item)
            continue
        if item.page not in images:
            loaded = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
            if loaded is None:
                output.append(item)
                continue
            images[item.page] = loaded
        gray = images[item.page]
        if count_prefix:
            if has_counted_diameter_symbol(
                gray, item.bbox, len(count_prefix.group("count")) + 1, distance_threshold
            ):
                item = item.model_copy(update={"text": f"{text[:count_prefix.end()]}⌀{dimension_text}"})
            output.append(item)
            continue

        img_h, img_w = gray.shape[:2]

        x1, y1, x2, y2 = [float(v) for v in item.bbox]
        bw = max(1.0, x2 - x1)
        bh = max(1.0, y2 - y1)
        # Skip vertical boxes here (handled by has_vertical_diameter_symbol)
        if bh > bw * 1.35:
            output.append(item)
            continue

        # Probe immediate left perimeter window
        probe_w = max(10, int(round(bh * 1.05)))
        px1 = max(0, int(floor(x1 - probe_w)))
        px2 = min(img_w, int(ceil(x1 + bh * 0.15)))
        py1 = max(0, int(floor(y1 - bh * 0.15)))
        py2 = min(img_h, int(ceil(y2 + bh * 0.15)))
        if px2 - px1 < 6 or py2 - py1 < 6:
            output.append(item)
            continue

        crop = gray[py1:py2, px1:px2]
        _, binary = cv2.threshold(crop, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        if int(np.count_nonzero(binary)) < 8 or count_symbol_holes(binary) < 1:
            output.append(item)
            continue
        normalized = normalize_symbol_mask(binary)
        if normalized is not None and symbol_template_distance(normalized, template) <= distance_threshold:
            copy = item.model_copy(deep=True)
            copy.text = f"⌀{text}"
            copy.bbox = [round(float(px1), 2), round(y1, 2), round(x2, 2), round(y2, 2)]
            output.append(copy)
        else:
            output.append(item)
    return output
