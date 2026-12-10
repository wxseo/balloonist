from app.models import SegmentationRegion, TextBox

# A table counts as the title block only when it sits on the drawing frame's bottom edge.
# Tables floating inside the frame are usually part views mis-detected as tables.
TITLE_TABLE_FRAME_EDGE_TOLERANCE = 0.03
METADATA_KEYWORDS = ("材料", "比例", "图号", "审核", "设计")


def assign_layout_blocks(
    items: list[TextBox],
    segmentation_regions_by_page: dict[int, list[SegmentationRegion]] | None = None,
) -> list[TextBox]:
    by_page: dict[int, list[TextBox]] = {}
    for item in items:
        by_page.setdefault(item.page, []).append(item)

    assigned: list[TextBox] = []
    for page, page_items in by_page.items():
        regions = (segmentation_regions_by_page or {}).get(page) or []
        frame, title_tables = frame_and_title_tables(regions)
        max_x = max((item.bbox[2] for item in page_items if len(item.bbox) == 4), default=0)
        max_y = max((item.bbox[3] for item in page_items if len(item.bbox) == 4), default=0)
        for item in page_items:
            if frame is not None:
                block = classify_block_with_frame(item, frame, title_tables)
            else:
                block = classify_block(item, max_x, max_y)
            assigned.append(item.model_copy(update={"block": block}))
    return assigned


def frame_and_title_tables(
    regions: list[SegmentationRegion],
) -> tuple[list[float] | None, list[list[float]]]:
    frames = [region.bbox for region in regions if region.kind == "frame" and len(region.bbox) == 4]
    if not frames:
        return None, []
    frame = max(frames, key=lambda box: (box[2] - box[0]) * (box[3] - box[1]))
    frame_height = max(1.0, frame[3] - frame[1])
    tolerance = frame_height * TITLE_TABLE_FRAME_EDGE_TOLERANCE
    title_tables = [
        region.bbox
        for region in regions
        if region.kind == "table" and len(region.bbox) == 4 and abs(region.bbox[3] - frame[3]) <= tolerance
    ]
    return frame, title_tables


def classify_block_with_frame(item: TextBox, frame: list[float], title_tables: list[list[float]]) -> str:
    """Frame-aware layout: only the frame-anchored title table and the area outside the frame are non-drawing."""
    text = item.text.strip()
    if len(item.bbox) != 4:
        return "body"
    center_x, center_y = bbox_center(item.bbox)
    if any(box[0] <= center_x <= box[2] and box[1] <= center_y <= box[3] for box in title_tables):
        return "title_block"
    if center_y < frame[1]:
        return "header"
    if not (frame[0] <= center_x <= frame[2] and center_y <= frame[3]):
        return "title_block"
    if any(keyword in text for keyword in METADATA_KEYWORDS):
        return "metadata"
    return "body"


def classify_block(item: TextBox, max_x: float, max_y: float) -> str:
    """Fallback when no drawing frame was detected: position heuristic over the text extent."""
    text = item.text.strip()
    if not item.bbox or max_x <= 0 or max_y <= 0:
        return "body"

    center_x, center_y = bbox_center(item.bbox)

    if center_y > max_y * 0.72 and center_x > max_x * 0.55:
        return "title_block"
    if center_y < max_y * 0.12:
        return "header"
    if any(keyword in text for keyword in METADATA_KEYWORDS):
        return "metadata"
    return "body"


def bbox_center(bbox: list[float]) -> tuple[float, float]:
    x1, y1, x2, y2 = bbox
    return (x1 + x2) / 2, (y1 + y2) / 2
