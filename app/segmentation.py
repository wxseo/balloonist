from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.models import SegmentationRegion


def segment_drawing_regions(image_path: Path) -> list[SegmentationRegion]:
    image = cv2.imread(str(image_path))
    if image is None:
        return []

    height, width = image.shape[:2]
    regions: list[SegmentationRegion] = []

    frame = detect_frame_region(image)
    if frame:
        regions.append(frame)
    regions.extend(detect_frame_zone_regions(image) or detect_single_frame_label_regions(image))

    rectangles = find_axis_aligned_rectangles(image)
    drawing_area = frame.bbox if frame else [0, 0, width, height]
    for region in classify_rectangles(rectangles, drawing_area, width, height):
        regions.append(region)

    return dedupe_regions(regions)


def detect_frame_zone_regions(image: np.ndarray) -> list[SegmentationRegion]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape[:2]
    ink = gray < 210
    horizontal = line_centers(np.flatnonzero(ink.sum(axis=1) >= width * .40))
    vertical = line_centers(np.flatnonzero(ink.sum(axis=0) >= height * .70))

    top = border_line_group([value for value in horizontal if value < height * .25], height, False)
    bottom = border_line_group([value for value in horizontal if value > height * .75], height, True)
    left = border_line_group([value for value in vertical if value < width * .25], width, False)
    right = border_line_group([value for value in vertical if value > width * .75], width, True)
    if min(len(top), len(bottom), len(left), len(right)) < 2:
        return []

    outer_top, inner_top = top[0], top[-1]
    inner_bottom, outer_bottom = bottom[0], bottom[-1]
    outer_left, inner_left = left[0], left[-1]
    inner_right, outer_right = right[0], right[-1]
    gaps = [
        (inner_top-outer_top, height),
        (outer_bottom-inner_bottom, height),
        (inner_left-outer_left, width),
        (outer_right-inner_right, width),
    ]
    if any(gap < max(3, edge*.003) or gap > edge*.20 for gap, edge in gaps):
        return []
    if inner_right-inner_left < width*.60 or inner_bottom-inner_top < height*.60:
        return []

    return [
        region_from_bbox('frame_zone', [outer_left, outer_top, outer_right, inner_top], score=.8),
        region_from_bbox('frame_zone', [outer_left, inner_bottom, outer_right, outer_bottom], score=.8),
        region_from_bbox('frame_zone', [outer_left, inner_top, inner_left, inner_bottom], score=.8),
        region_from_bbox('frame_zone', [inner_right, inner_top, outer_right, inner_bottom], score=.8),
    ]


def detect_single_frame_label_regions(image: np.ndarray) -> list[SegmentationRegion]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape[:2]
    ink = gray < 210
    horizontal = line_centers(np.flatnonzero(ink.sum(axis=1) >= width * .75))
    vertical = line_centers(np.flatnonzero(ink.sum(axis=0) >= height * .75))
    top = next((y for y in horizontal if height * .01 < y < height * .25), None)
    bottom = next((y for y in reversed(horizontal) if height * .75 < y < height * .99), None)
    left = next((x for x in vertical if width * .01 < x < width * .25), None)
    right = next((x for x in reversed(vertical) if width * .75 < x < width), None)
    if None in (top, bottom, left, right) or right - left < width * .7 or bottom - top < height * .7:
        return []
    return [
        region_from_bbox('frame_zone', [0, 0, width, top + 2], score=.75),
        region_from_bbox('frame_zone', [0, bottom - 2, width, height], score=.75),
        region_from_bbox('frame_zone', [0, top, left + 2, bottom], score=.75),
        region_from_bbox('frame_zone', [right - 2, top, width, bottom], score=.75),
    ]


def border_line_group(lines: list[float], edge: int, from_end: bool) -> list[float]:
    if not lines:
        return []
    groups = [[lines[0]]]
    for value in lines[1:]:
        if value - groups[-1][-1] <= edge * .06:
            groups[-1].append(value)
        else:
            groups.append([value])
    return groups[-1 if from_end else 0]


def line_centers(indices: np.ndarray) -> list[float]:
    groups: list[list[int]] = []
    for value in indices:
        number = int(value)
        if not groups or number > groups[-1][-1] + 2:
            groups.append([number])
        else:
            groups[-1].append(number)
    return [sum(group) / len(group) for group in groups]


def _closed_frame_rectangle(
    binary: np.ndarray,
    top_candidates: list[int],
    bottom_candidates: list[int],
    left_candidates: list[int],
    right_candidates: list[int],
    image_width: int,
    image_height: int,
) -> list[int] | None:
    """Pick the innermost candidate rectangle whose four sides are actually drawn.

    Long-line peaks alone are not enough: a part view can draw a long horizontal rule
    (e.g. a section cut) that is then mistaken for the bottom frame line, which shrinks
    the frame and pushes real dimensions into the "outside the frame" (header / title
    block) area. Requiring each side to be inked over its whole length keeps only
    rectangles that are really closed borders.
    """
    if not (top_candidates and bottom_candidates and left_candidates and right_candidates):
        return None

    best: list[int] | None = None
    best_area = 0
    for top in top_candidates:
        for bottom in bottom_candidates:
            if bottom - top < image_height * 0.45:
                continue
            for left in left_candidates:
                for right in right_candidates:
                    if right - left < image_width * 0.45:
                        continue
                    if not _frame_sides_are_drawn(binary, left, top, right, bottom):
                        continue
                    area = (right - left) * (bottom - top)
                    # Innermost valid border wins: smallest rectangle that is still closed.
                    if best is None or area < best_area:
                        best = [left, top, right, bottom]
                        best_area = area
    return best


def _frame_sides_are_drawn(binary: np.ndarray, left: int, top: int, right: int, bottom: int) -> bool:
    """True when all four sides of the candidate rectangle carry ink along their length."""
    height = max(1, bottom - top)
    width = max(1, right - left)
    top_row = binary[top, left : right + 1]
    bottom_row = binary[bottom, left : right + 1]
    left_col = binary[top : bottom + 1, left]
    right_col = binary[top : bottom + 1, right]
    return (
        np.count_nonzero(top_row) >= width * 0.90
        and np.count_nonzero(bottom_row) >= width * 0.90
        and np.count_nonzero(left_col) >= height * 0.90
        and np.count_nonzero(right_col) >= height * 0.90
    )


def detect_frame_region(image: np.ndarray) -> SegmentationRegion | None:
    """Locate outer drawing border via H/V morphological long-line peaks; prefer innermost border of double frames."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    image_height, image_width = gray.shape[:2]

    # 1. Morphological H/V long-line peak detection (Spec 3.1.1)
    _, binary = cv2.threshold(gray, 210, 255, cv2.THRESH_BINARY_INV)
    h_len = max(24, int(image_width * 0.25))
    v_len = max(24, int(image_height * 0.25))
    h_lines_img = cv2.morphologyEx(binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (h_len, 1)))
    v_lines_img = cv2.morphologyEx(binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, v_len)))

    h_peaks = line_centers(np.flatnonzero(np.count_nonzero(h_lines_img, axis=1) >= image_width * 0.45))
    v_peaks = line_centers(np.flatnonzero(np.count_nonzero(v_lines_img, axis=0) >= image_height * 0.45))
    top_candidates = [int(y) for y in h_peaks if y < image_height * 0.25]
    bottom_candidates = [int(y) for y in h_peaks if y > image_height * 0.75]
    left_candidates = [int(x) for x in v_peaks if x < image_width * 0.25]
    right_candidates = [int(x) for x in v_peaks if x > image_width * 0.75]

    frame = _closed_frame_rectangle(
        binary,
        top_candidates,
        bottom_candidates,
        left_candidates,
        right_candidates,
        image_width,
        image_height,
    )
    if frame is not None:
        return region_from_bbox("frame", frame, score=0.85)

    # 2. Fallback to Canny external contour search
    edges = cv2.Canny(gray, 40, 160)
    kernel = np.ones((3, 3), np.uint8)
    edges = cv2.dilate(edges, kernel, iterations=1)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    image_area = image_width * image_height
    candidates = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = w * h
        if area < image_area * 0.25:
            continue
        if w < image_width * 0.35 or h < image_height * 0.35:
            continue
        candidates.append((area, [x, y, x + w, y + h]))

    if not candidates:
        return None

    _, bbox = min(candidates, key=lambda item: item[0])
    return region_from_bbox("frame", bbox, score=0.75)


def find_axis_aligned_rectangles(image: np.ndarray) -> list[list[int]]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # Clean CAD sheets often draw FCF borders with hairline light-grey lines (~205-230);
    # use a permissive threshold on mostly-white pages so those frames aren't dropped.
    mostly_white = float((gray > 200).mean()) >= 0.85
    threshold = 230 if mostly_white else 200
    _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    rectangles: list[list[int]] = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < 24:
            continue
        perimeter = cv2.arcLength(contour, True)
        if perimeter <= 0:
            continue
        approx = cv2.approxPolyDP(contour, 0.025 * perimeter, True)
        if len(approx) != 4:
            continue
        x, y, w, h = cv2.boundingRect(approx)
        if w < 6 or h < 6:
            continue
        if not is_mostly_rectangular(area, w, h):
            continue
        rectangles.append([x, y, x + w, y + h])
    return rectangles


def is_mostly_rectangular(contour_area: float, width: int, height: int) -> bool:
    rect_area = max(1, width * height)
    fill_ratio = contour_area / rect_area
    return 0.25 <= fill_ratio <= 1.05


def classify_rectangles(
    rectangles: list[list[int]],
    drawing_area: list[float],
    image_width: int,
    image_height: int,
) -> list[SegmentationRegion]:
    regions: list[SegmentationRegion] = []
    image_area = image_width * image_height
    inner_rectangles = [
        bbox
        for bbox in rectangles
        if bbox_inside(bbox, drawing_area)
        and rectangle_area(bbox) < image_area * 0.12
        and not nearly_same_bbox(bbox, drawing_area, tolerance=8)
    ]

    table_bboxes: list[list[float]] = []
    gdt_bboxes: list[list[float]] = []
    clusters = cluster_rectangles(inner_rectangles, gap=20)
    for cluster in clusters:
        bbox = enclosing_bbox(cluster)
        x1, y1, x2, y2 = bbox
        width = x2 - x1
        height = y2 - y1
        area = width * height
        # A thick border is found twice (outer + inner edge); count it as one cell, so a single boxed
        # (basic) dimension is not mistaken for a multi-cell feature control frame.
        count = len(collapse_double_edges(cluster))

        if area >= image_area * 0.02 and count >= 2:
            # Title blocks, BOMs and revision tables sit on the drawing frame's border (ISO 7200 / 5457);
            # rectangle clusters floating inside the frame are part views (outlines, slots, teeth) whose
            # dimensions must stay visible to OCR, so they are not tables. Very large clusters (>8% area)
            # must also contain at least 4 distinct cells so 2-3 large part outlines touching the border
            # are never white-masked as a table.
            if is_frame_anchored(bbox, drawing_area) and (area < image_area * 0.08 or count >= 4):
                regions.append(region_from_bbox("table", bbox, score=0.72))
                table_bboxes.append([float(v) for v in bbox])
            continue
        if count >= 2 and area < image_area * 0.02 and width > height * 1.2:
            regions.append(region_from_bbox("gdt_frame", bbox, score=0.75))
            gdt_bboxes.append([float(v) for v in bbox])
            continue

    # Dedicated tight-gap pass for FCFs sitting near part outlines: the gap=20 table clustering above
    # can pull an FCF into a nearby part view rectangle (>2% area) and drop it. Real FCF cells share
    # borders (gap <= 4px), so clustering cell-sized rectangles tightly recovers them cleanly.
    cell_sized = [
        rect
        for rect in inner_rectangles
        if rectangle_area(rect) < image_area * 0.01
        and (rect[2] - rect[0]) <= image_width * 0.20
        and (rect[3] - rect[1]) <= image_height * 0.12
        and not any(bbox_inside(rect, tb) for tb in table_bboxes)
    ]
    for cluster in cluster_rectangles(cell_sized, gap=4):
        bbox = enclosing_bbox(cluster)
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        area = width * height
        count = len(collapse_double_edges(cluster))
        if not (count >= 2 and area < image_area * 0.02 and width > height * 1.2):
            continue
        if any(nearly_same_bbox(bbox, existing, tolerance=6) for existing in gdt_bboxes):
            continue
        regions.append(region_from_bbox("gdt_frame", bbox, score=0.75))
        gdt_bboxes.append([float(v) for v in bbox])

    for bbox in inner_rectangles:
        x1, y1, x2, y2 = bbox
        width = x2 - x1
        height = y2 - y1
        area = width * height
        if area > image_area * 0.002:
            continue
        if 8 <= min(width, height) and max(width, height) <= max(image_width, image_height) * 0.08:
            regions.append(region_from_bbox("dimension_box", bbox, score=0.55))

    return regions


FRAME_ANCHOR_TOLERANCE = 0.03


def is_frame_anchored(bbox: list[float], drawing_area: list[float]) -> bool:
    """True when the box touches an edge of the drawing frame (within 3% of the frame size)."""
    ax1, ay1, ax2, ay2 = drawing_area
    x_tol = max(4.0, (ax2 - ax1) * FRAME_ANCHOR_TOLERANCE)
    y_tol = max(4.0, (ay2 - ay1) * FRAME_ANCHOR_TOLERANCE)
    return (
        abs(bbox[0] - ax1) <= x_tol
        or abs(ax2 - bbox[2]) <= x_tol
        or abs(bbox[1] - ay1) <= y_tol
        or abs(ay2 - bbox[3]) <= y_tol
    )


def collapse_double_edges(rectangles: list[list[int]], min_area_ratio: float = 0.7) -> list[list[int]]:
    """Drop rectangles nested inside a kept rectangle of nearly the same size (inner edge of a thick line)."""
    kept: list[list[int]] = []
    for rect in sorted(rectangles, key=rectangle_area, reverse=True):
        duplicate = any(
            rect[0] >= outer[0] - 2
            and rect[1] >= outer[1] - 2
            and rect[2] <= outer[2] + 2
            and rect[3] <= outer[3] + 2
            and rectangle_area(rect) >= rectangle_area(outer) * min_area_ratio
            for outer in kept
        )
        if not duplicate:
            kept.append(rect)
    return kept


def cluster_rectangles(rectangles: list[list[int]], gap: int) -> list[list[list[int]]]:
    clusters: list[list[list[int]]] = []
    remaining = rectangles[:]
    while remaining:
        seed = remaining.pop(0)
        cluster = [seed]
        changed = True
        while changed:
            changed = False
            next_remaining = []
            for bbox in remaining:
                if any(rectangles_touch(bbox, member, gap) for member in cluster):
                    cluster.append(bbox)
                    changed = True
                else:
                    next_remaining.append(bbox)
            remaining = next_remaining
        if len(cluster) > 1:
            clusters.append(cluster)
    return clusters


def rectangles_touch(a: list[int], b: list[int], gap: int) -> bool:
    return not (
        a[2] + gap < b[0]
        or b[2] + gap < a[0]
        or a[3] + gap < b[1]
        or b[3] + gap < a[1]
    )


def bbox_inside(inner: list[int], outer: list[float]) -> bool:
    return inner[0] >= outer[0] and inner[1] >= outer[1] and inner[2] <= outer[2] and inner[3] <= outer[3]


def enclosing_bbox(rectangles: list[list[int]]) -> list[int]:
    return [
        min(rect[0] for rect in rectangles),
        min(rect[1] for rect in rectangles),
        max(rect[2] for rect in rectangles),
        max(rect[3] for rect in rectangles),
    ]


def rectangle_area(bbox: list[int]) -> int:
    return max(0, bbox[2] - bbox[0]) * max(0, bbox[3] - bbox[1])


def nearly_same_bbox(bbox: list[int], other: list[float], tolerance: int) -> bool:
    return all(abs(float(value) - float(target)) <= tolerance for value, target in zip(bbox, other))


def region_from_bbox(kind: str, bbox: list[float], score: float | None = None) -> SegmentationRegion:
    x1, y1, x2, y2 = [float(value) for value in bbox]
    return SegmentationRegion(
        kind=kind,
        bbox=[round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)],
        polygon=[
            [round(x1, 2), round(y1, 2)],
            [round(x2, 2), round(y1, 2)],
            [round(x2, 2), round(y2, 2)],
            [round(x1, 2), round(y2, 2)],
        ],
        score=score,
    )


def dedupe_regions(regions: list[SegmentationRegion]) -> list[SegmentationRegion]:
    limits = {
        "frame": 1,
        "table": 12,
        "gdt_frame": 80,
        "dimension_box": 160,
    }
    seen: set[tuple[str, tuple[int, int, int, int]]] = set()
    counts: dict[str, int] = {}
    unique: list[SegmentationRegion] = []
    for region in regions:
        key = (region.kind, tuple(int(round(value)) for value in region.bbox))
        if key in seen:
            continue
        if counts.get(region.kind, 0) >= limits.get(region.kind, 80):
            continue
        seen.add(key)
        counts[region.kind] = counts.get(region.kind, 0) + 1
        unique.append(region)
    return unique


def in_protected_area(page: int, bbox: list[float], areas: list[dict]) -> bool:
    """Use the text center in original page coordinates so neighboring labels can touch the mask."""
    if not areas or len(bbox) != 4:
        return False
    x, y = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
    for area in areas:
        if int(area.get("page") or page) != page:
            continue
        polygon = area.get("polygon")
        rect = area.get("bbox")
        if isinstance(polygon, list) and len(polygon) >= 3:
            if cv2.pointPolygonTest(np.asarray(polygon, dtype=np.float32), (x, y), False) >= 0:
                return True
        elif isinstance(rect, list) and len(rect) == 4:
            left, top, right, bottom = map(float, rect)
            if min(left, right) <= x <= max(left, right) and min(top, bottom) <= y <= max(top, bottom):
                return True
    return False


def create_white_masked_work_copy(
    image_path: Path,
    regions: list[SegmentationRegion],
    output_path: Path,
    *,
    protected_areas: list[dict] | None = None,
    protected_area_scale: float = 1.0,
    mask_tables: bool = True,
    mask_gdt_frames: bool = True,
    mask_frame_zones: bool = True,
) -> tuple[Path, dict[str, int]]:
    """White-mask border zones, tables/title blocks, FCF boxes, and user Protected Areas on a working copy.

    Per Spec 3.1.3 & 3.1.4, leaves only clean part views for regular dimension OCR while
    preserving the original image untouched for FCF / title-block channels and canvas display.
    """
    image = cv2.imread(str(image_path))
    if image is None:
        return image_path, {"masked_regions": 0, "protected_areas": 0}

    h, w = image.shape[:2]
    masked = image.copy()
    masked_count = 0

    for region in regions:
        if len(region.bbox) != 4:
            continue
        if region.kind == "frame_zone" and mask_frame_zones:
            pass
        elif region.kind == "table" and mask_tables:
            pass
        elif region.kind == "gdt_frame" and mask_gdt_frames:
            pass
        else:
            continue
        x1 = max(0, int(round(region.bbox[0])))
        y1 = max(0, int(round(region.bbox[1])))
        x2 = min(w, int(round(region.bbox[2])))
        y2 = min(h, int(round(region.bbox[3])))
        if x2 > x1 and y2 > y1:
            cv2.rectangle(masked, (x1, y1), (x2, y2), (255, 255, 255), thickness=-1)
            masked_count += 1

    # Mask outside inner frame margin if frame detected and no explicit frame_zone
    if mask_frame_zones and not any(r.kind == "frame_zone" for r in regions):
        frame = next((r for r in regions if r.kind == "frame" and len(r.bbox) == 4), None)
        if frame is not None:
            fx1, fy1, fx2, fy2 = [int(round(v)) for v in frame.bbox]
            if fy1 > 2:
                cv2.rectangle(masked, (0, 0), (w, fy1), (255, 255, 255), -1)
            if fy2 < h - 2:
                cv2.rectangle(masked, (0, fy2), (w, h), (255, 255, 255), -1)
            if fx1 > 2:
                cv2.rectangle(masked, (0, 0), (fx1, h), (255, 255, 255), -1)
            if fx2 < w - 2:
                cv2.rectangle(masked, (fx2, 0), (w, h), (255, 255, 255), -1)
            masked_count += 1

    protected_count = 0
    for area in protected_areas or []:
        polygon = area.get("polygon")
        bbox = area.get("bbox")
        if isinstance(polygon, list) and len(polygon) >= 3:
            pts = np.array([[round(p[0] * protected_area_scale), round(p[1] * protected_area_scale)] for p in polygon if len(p) >= 2], dtype=np.int32)
            if len(pts) >= 3:
                cv2.fillPoly(masked, [pts], (255, 255, 255))
                protected_count += 1
        elif isinstance(bbox, list) and len(bbox) == 4:
            x1, y1, x2, y2 = [round(v * protected_area_scale) for v in bbox]
            cv2.rectangle(masked, (max(0, x1), max(0, y1)), (min(w, x2), min(h, y2)), (255, 255, 255), -1)
            protected_count += 1

    if masked_count == 0 and protected_count == 0:
        return image_path, {"masked_regions": 0, "protected_areas": 0}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), masked)
    return output_path, {"masked_regions": masked_count, "protected_areas": protected_count}
