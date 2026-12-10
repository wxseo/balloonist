from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import monotonic

from PIL import Image, ImageFilter, ImageOps

from app.config import OCR_TIMEOUT_SECONDS, OUTPUT_DIR
from app.extractors import extract_gdt_dimensions
from app.gdt_symbols import load_gdt_symbols
from app.gdt_vision import recover_visual_gdt_symbols
from app.models import GdtDimensionHit, OcrOptions, TextBox
from app.ocr import bboxes_are_near, recognize_with_timeout
from app.ocr_cache import read_cached_ocr, write_cached_ocr


REGION_OCR_HORIZONTAL_ROTATIONS = [0]
REGION_OCR_VERTICAL_ROTATIONS = [90, 270]
REGION_OCR_TOTAL_TIMEOUT_SECONDS = 15
REGION_OCR_ATTEMPT_TIMEOUT_SECONDS = 8
REGION_OCR_MAX_ENHANCED_PIXELS = 4_000_000
REGION_OCR_MAX_SOURCE_PIXELS = 1_200_000
CORRUPTED_VERTICAL_TOLERANCE_RE = re.compile(r"^\d{1,4}[\.,]\d{2,4}#\d{1,4}$")
CONTROL_SYMBOL_PATTERN = "|".join(
    re.escape(token)
    for definition in load_gdt_symbols()
    if definition.kind == "control"
    for token in sorted(definition.tokens, key=len, reverse=True)
)
CORRUPTED_CONTROL_PREFIX_TOLERANCE_RE = re.compile(rf"^(?:{CONTROL_SYMBOL_PATTERN})\d{{2,4}}$")
MAX_AUTOMATIC_VERTICAL_REFINEMENTS = 3


def recognize_region(
    job_id: str,
    page: int,
    bbox: list[float],
    options: OcrOptions,
    require_stacked_tolerance: bool = False,
    rotation_deg: int | None = None,
    vector_text_items: list[TextBox] | None = None,
) -> tuple[list[TextBox], list[GdtDimensionHit], list[int], dict]:
    started_at = monotonic()
    page_image = page_image_path(job_id, page)
    crop_box = normalized_crop_box(page_image, bbox)
    crop_width = crop_box[2] - crop_box[0]
    crop_height = crop_box[3] - crop_box[1]
    source_pixels = crop_width * crop_height
    if source_pixels > REGION_OCR_MAX_SOURCE_PIXELS:
        raise ValueError(
            f"框选区域过大：{crop_width}×{crop_height}，请缩小到约 {REGION_OCR_MAX_SOURCE_PIXELS // 10_000} 万像素以内。"
        )

    # 1. Fast vector-first ROI lookup (< 10ms) when native DXF / Vector PDF text is available
    if vector_text_items and rotation_deg is None:
        matched_vector = [
            item
            for item in vector_text_items
            if item.page == page
            and len(item.bbox) == 4
            and _bbox_intersects_crop(item.bbox, crop_box)
        ]
        if matched_vector:
            gdt_dimensions = extract_gdt_dimensions(region_items_with_merged_fragments(matched_vector))
            if region_result_is_complete(gdt_dimensions, require_stacked_tolerance):
                return (
                    matched_vector,
                    gdt_dimensions,
                    [0],
                    {
                        "from_cache": False,
                        "source_route": "vector_roi_lookup",
                        "elapsed_ms": round((monotonic() - started_at) * 1000),
                        "source_pixels": source_pixels,
                        "attempts": [{"variant": "vector", "rotation": 0, "items": len(matched_vector)}],
                    },
                )

    if options.provider == "qwen3_vl_30b_a3b":
        from app.vlm_recognition import recognize_qwen_region
        return recognize_qwen_region(page_image, page, crop_box)

    # 2. Fast in-process RapidOCR path (<= 0.5s warm CPU latency) with padding & fine-stroke dilation
    if options.provider == "rapidocr":
        return _recognize_region_rapidocr(
            page_image=page_image,
            page=page,
            crop_box=crop_box,
            started_at=started_at,
            source_pixels=source_pixels,
            require_stacked_tolerance=require_stacked_tolerance,
            rotation_deg=rotation_deg,
        )

    cache_key = region_cache_key(page_image, page, crop_box, options)
    cached_items = read_cached_ocr(cache_key) if rotation_deg is None else None
    if cached_items is not None:
        cached_items = recover_visual_gdt_symbols(cached_items, {page: page_image})
        gdt_dimensions = extract_gdt_dimensions(region_items_with_merged_fragments(cached_items))
        if region_result_is_complete(gdt_dimensions, require_stacked_tolerance):
            diagnostics = {
                "from_cache": True,
                "elapsed_ms": round((monotonic() - started_at) * 1000),
                "source_pixels": source_pixels,
                "attempts": [],
            }
            return cached_items, gdt_dimensions, [], diagnostics

    all_items: list[TextBox] = []
    rotations_tried: list[int] = []
    gdt_dimensions: list[GdtDimensionHit] = []
    attempts: list[dict] = []

    with Image.open(page_image) as image, TemporaryDirectory(prefix="drawing-region-ocr-") as temp_dir:
        crop = image.convert("RGB").crop(crop_box)
        temp_path = Path(temp_dir)
        deadline = monotonic() + REGION_OCR_TOTAL_TIMEOUT_SECONDS
        attempt_list = region_ocr_attempts(crop)
        if rotation_deg is not None:
            normalized_rot = int(rotation_deg) % 360
            attempt_list = [(name, variant, scale, [normalized_rot]) for name, variant, scale, _ in attempt_list[:2]]
        for variant_name, variant, scale, rotations in attempt_list:
            for rotation in rotations:
                remaining = deadline - monotonic()
                if remaining < 3:
                    raise TimeoutError("局部 OCR 超过 15 秒未完成，请手工录入或缩小框选区域。")
                rotations_tried.append(rotation)
                rotated = variant.rotate(rotation, expand=True)
                rotated_path = temp_path / f"region-{variant_name}-{rotation}.png"
                rotated.save(rotated_path)
                timeout = max(3, min(OCR_TIMEOUT_SECONDS, REGION_OCR_ATTEMPT_TIMEOUT_SECONDS, int(remaining)))
                items = recognize_with_timeout(rotated_path, page, options, timeout)
                attempts.append({"variant": variant_name, "rotation": rotation, "items": len(items)})
                all_items.extend(transform_region_items(items, crop_box, variant.width, variant.height, rotation, scale))
                recovered_items = recover_visual_gdt_symbols(dedupe_region_items(all_items), {page: page_image})
                gdt_dimensions = extract_gdt_dimensions(region_items_with_merged_fragments(recovered_items))
                if region_result_is_complete(gdt_dimensions, require_stacked_tolerance):
                    break
            if region_result_is_complete(gdt_dimensions, require_stacked_tolerance):
                break

    unique_items = dedupe_region_items(all_items)
    if rotation_deg is None:
        write_cached_ocr(cache_key, unique_items)
    unique_items = recover_visual_gdt_symbols(unique_items, {page: page_image})
    if require_stacked_tolerance:
        gdt_dimensions = complete_stacked_tolerance_dimensions(gdt_dimensions)
    diagnostics = {
        "from_cache": False,
        "elapsed_ms": round((monotonic() - started_at) * 1000),
        "source_pixels": source_pixels,
        "attempts": attempts,
    }
    return unique_items, gdt_dimensions, rotations_tried, diagnostics


def _bbox_intersects_crop(bbox: list[float], crop_box: tuple[int, int, int, int]) -> bool:
    cx = (bbox[0] + bbox[2]) / 2.0
    cy = (bbox[1] + bbox[3]) / 2.0
    return crop_box[0] <= cx <= crop_box[2] and crop_box[1] <= cy <= crop_box[3]


def _recognize_region_rapidocr(
    *,
    page_image: Path,
    page: int,
    crop_box: tuple[int, int, int, int],
    started_at: float,
    source_pixels: int,
    require_stacked_tolerance: bool,
    rotation_deg: int | None,
) -> tuple[list[TextBox], list[GdtDimensionHit], list[int], dict]:
    import numpy as np
    from app.ocr_providers import get_ocr_provider
    from app.preprocess import enhance_fine_stroke_crop

    provider = get_ocr_provider("rapidocr")
    all_items: list[TextBox] = []
    rotations_tried: list[int] = []
    gdt_dimensions: list[GdtDimensionHit] = []
    attempts: list[dict] = []

    with Image.open(page_image) as image:
        crop = image.convert("RGB").crop(crop_box)
        padded, stroke_info = enhance_fine_stroke_crop(crop, padding_px=12)
        pad_px = int(stroke_info["padding_px"])
        scale = min(2.0, region_enhancement_scale(padded.width, padded.height))
        if scale > 1.05:
            work = padded.resize(
                (max(1, int(padded.width * scale)), max(1, int(padded.height * scale))),
                Image.Resampling.LANCZOS,
            )
        else:
            scale = 1.0
            work = padded

        if rotation_deg is not None:
            rotations = [int(rotation_deg) % 360]
        elif crop.height > crop.width * 1.4:
            rotations = [90, 270, 0]
        else:
            rotations = [0, 90, 270]

        for rotation in rotations:
            rotations_tried.append(rotation)
            rotated = work.rotate(rotation, expand=True) if rotation else work
            raw_items = provider.recognize_array(np.asarray(rotated), page)  # type: ignore[attr-defined]
            attempts.append({"variant": "rapidocr_stroke", "rotation": rotation, "items": len(raw_items)})
            # Map back removing padding offset
            padded_crop_box = (
                crop_box[0] - pad_px,
                crop_box[1] - pad_px,
                crop_box[2] + pad_px,
                crop_box[3] + pad_px,
            )
            transformed = transform_region_items(
                raw_items,
                padded_crop_box,
                work.width,
                work.height,
                rotation,
                scale,
            )
            all_items.extend(transformed)
            recovered = recover_visual_gdt_symbols(dedupe_region_items(all_items), {page: page_image})
            gdt_dimensions = extract_gdt_dimensions(region_items_with_merged_fragments(recovered))
            if region_result_is_complete(gdt_dimensions, require_stacked_tolerance):
                break

    unique_items = recover_visual_gdt_symbols(dedupe_region_items(all_items), {page: page_image})
    if not gdt_dimensions and unique_items:
        # Fallback: preserve raw recognized text as a selectable candidate for fast human editing
        gdt_dimensions = extract_gdt_dimensions(region_items_with_merged_fragments(unique_items))
    if require_stacked_tolerance:
        gdt_dimensions = complete_stacked_tolerance_dimensions(gdt_dimensions)
    diagnostics = {
        "ocr_provider": "rapidocr",
        "from_cache": False,
        "elapsed_ms": round((monotonic() - started_at) * 1000),
        "source_pixels": source_pixels,
        "stroke_info": stroke_info,
        "attempts": attempts,
    }
    return unique_items, gdt_dimensions, rotations_tried, diagnostics


def region_result_is_complete(dimensions: list[GdtDimensionHit], require_stacked_tolerance: bool) -> bool:
    if not dimensions:
        return False
    if not require_stacked_tolerance:
        return True
    return bool(complete_stacked_tolerance_dimensions(dimensions))


def complete_stacked_tolerance_dimensions(dimensions: list[GdtDimensionHit]) -> list[GdtDimensionHit]:
    return [
        hit
        for hit in dimensions
        if hit.nominal is not None and hit.upper is not None and hit.lower is not None
    ]


def refine_suspicious_vertical_dimensions(
    job_id: str,
    page: int,
    items: list[TextBox],
    options: OcrOptions,
) -> tuple[list[TextBox], int, int]:
    suspicious_bboxes = suspicious_vertical_dimension_bboxes(items)[:MAX_AUTOMATIC_VERTICAL_REFINEMENTS]
    if not suspicious_bboxes:
        return items, 0, 0

    refined_items: list[TextBox] = []
    replaced_bboxes: list[list[float]] = []
    attempts = 0
    successful_regions = 0
    for bbox in suspicious_bboxes:
        try:
            region_items, dimensions, _, diagnostics = recognize_region(
                job_id,
                page,
                bbox,
                options,
                require_stacked_tolerance=True,
            )
        except Exception:
            continue
        attempts += len(diagnostics.get("attempts", []))
        if not dimensions:
            continue
        source_tokens = {
            "".join(token.split()).lower()
            for dimension in dimensions
            for token in dimension.source_text.split()
        }
        supporting_items = [
            item
            for item in region_items
            if "".join(item.text.split()).lower() in source_tokens
        ]
        refined_items.extend(supporting_items or region_items)
        replaced_bboxes.append(bbox)
        successful_regions += 1
    retained_items = [
        item
        for item in items
        if not any(bboxes_are_near(item.bbox, replaced_bbox, gap=0) for replaced_bbox in replaced_bboxes)
    ]
    return dedupe_region_items([*retained_items, *refined_items]), successful_regions, attempts


def suspicious_vertical_dimension_bboxes(items: list[TextBox]) -> list[list[float]]:
    bboxes: list[list[float]] = []
    for item in items:
        if len(item.bbox) != 4:
            continue
        compact = "".join(item.text.split())
        corrupted_vertical = CORRUPTED_VERTICAL_TOLERANCE_RE.fullmatch(compact) is not None
        corrupted_control_prefix = (
            CORRUPTED_CONTROL_PREFIX_TOLERANCE_RE.fullmatch(compact) is not None
            and (item.confidence is None or item.confidence < 0.9)
        )
        if not corrupted_vertical and not corrupted_control_prefix:
            continue
        width = max(1.0, item.bbox[2] - item.bbox[0])
        height = max(1.0, item.bbox[3] - item.bbox[1])
        if corrupted_vertical and height < width * 1.25:
            continue
        if any(bboxes_are_near(existing, item.bbox, gap=8) for existing in bboxes):
            continue
        bboxes.append(list(item.bbox))
    return bboxes


def page_image_path(job_id: str, page: int) -> Path:
    pages_dir = OUTPUT_DIR / job_id / "pages"
    matches = sorted(pages_dir.glob(f"page-{page}.png"))
    if not matches and page == 1:
        matches = sorted(pages_dir.glob("image-*.png"))
    if not matches:
        raise FileNotFoundError(f"找不到第 {page} 页图纸预览。")
    return matches[0]


def region_cache_key(page_image: Path, page: int, crop_box: tuple[int, int, int, int], options: OcrOptions) -> str:
    digest = sha256()
    digest.update(page_image.read_bytes())
    digest.update(str(page).encode("utf-8"))
    digest.update(json.dumps(crop_box).encode("utf-8"))
    digest.update(json.dumps(options.model_dump(), sort_keys=True).encode("utf-8"))
    digest.update(b"region-ocr-v4")
    return digest.hexdigest()


def region_items_with_merged_fragments(items: list[TextBox]) -> list[TextBox]:
    unique_items = dedupe_region_items(items)
    merged_items = merged_region_fragment_items(unique_items)
    return dedupe_region_items([*unique_items, *merged_items])


def merged_region_fragment_items(items: list[TextBox]) -> list[TextBox]:
    fragments = [item for item in items if item.text.strip() and len(item.bbox) == 4]
    if len(fragments) < 2:
        return []

    orders = [
        fragments,
        sorted(fragments, key=lambda item: (bbox_center_y(item.bbox), bbox_center_x(item.bbox))),
        sorted(fragments, key=lambda item: (bbox_center_x(item.bbox), bbox_center_y(item.bbox))),
    ]
    merged: list[TextBox] = []
    seen_texts: set[str] = set()
    for ordered in orders:
        text = "".join(item.text.strip() for item in ordered)
        compact = "".join(text.split())
        if compact in seen_texts or not looks_like_fragmented_dimension_text(compact):
            continue
        seen_texts.add(compact)
        bbox = ordered[0].bbox
        for item in ordered[1:]:
            bbox = merge_bbox(bbox, item.bbox)
        confidence_values = [item.confidence for item in ordered if item.confidence is not None]
        confidence = min(confidence_values) if confidence_values else None
        merged.append(TextBox(page=ordered[0].page, text=compact, confidence=confidence, bbox=bbox))
    return merged


def looks_like_fragmented_dimension_text(text: str) -> bool:
    if len(text) < 3 or not any(char.isdigit() for char in text):
        return False
    return any(marker in text for marker in (".", "±", "+", "-", "−", "Φ", "φ", "Ø", "⌀", "R", "r", "°", "x", "X", "×"))


def merge_bbox(first: list[float], second: list[float]) -> list[float]:
    return [
        min(first[0], second[0]),
        min(first[1], second[1]),
        max(first[2], second[2]),
        max(first[3], second[3]),
    ]


def bbox_center_x(bbox: list[float]) -> float:
    return (bbox[0] + bbox[2]) / 2


def bbox_center_y(bbox: list[float]) -> float:
    return (bbox[1] + bbox[3]) / 2


def region_ocr_attempts(crop: Image.Image) -> list[tuple[str, Image.Image, float, list[int]]]:
    enhanced, binary, scale = enhance_region_crop(crop)
    return [
        ("original", crop, 1.0, REGION_OCR_HORIZONTAL_ROTATIONS),
        ("enhanced", enhanced, scale, REGION_OCR_HORIZONTAL_ROTATIONS),
        ("binary", binary, scale, REGION_OCR_HORIZONTAL_ROTATIONS),
        ("original", crop, 1.0, REGION_OCR_VERTICAL_ROTATIONS),
        ("enhanced", enhanced, scale, REGION_OCR_VERTICAL_ROTATIONS),
        ("binary", binary, scale, REGION_OCR_VERTICAL_ROTATIONS),
    ]


def enhance_region_crop(crop: Image.Image) -> tuple[Image.Image, Image.Image, float]:
    width, height = crop.size
    scale = region_enhancement_scale(width, height)
    enhanced = crop.convert("L")
    if scale != 1:
        enhanced = enhanced.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.Resampling.LANCZOS)
    enhanced = ImageOps.autocontrast(enhanced)
    enhanced = enhanced.filter(ImageFilter.SHARPEN)
    binary = enhanced.point(lambda value: 255 if value > 188 else 0, mode="1").convert("L")
    return enhanced.convert("RGB"), binary.convert("RGB"), scale


def region_enhancement_scale(width: int, height: int) -> float:
    pixels = max(1, width * height)
    if pixels >= REGION_OCR_MAX_ENHANCED_PIXELS:
        return 1.0
    if pixels * 4 <= REGION_OCR_MAX_ENHANCED_PIXELS:
        return 2.0
    return max(1.0, (REGION_OCR_MAX_ENHANCED_PIXELS / pixels) ** 0.5)


def normalized_crop_box(image_path: Path, bbox: list[float]) -> tuple[int, int, int, int]:
    if len(bbox) != 4:
        raise ValueError("bbox 必须包含 4 个数值。")
    with Image.open(image_path) as image:
        width, height = image.size
    x1 = max(0, min(width - 1, int(round(min(bbox[0], bbox[2])))))
    y1 = max(0, min(height - 1, int(round(min(bbox[1], bbox[3])))))
    x2 = max(x1 + 1, min(width, int(round(max(bbox[0], bbox[2])))))
    y2 = max(y1 + 1, min(height, int(round(max(bbox[1], bbox[3])))))
    return x1, y1, x2, y2


def transform_region_items(
    items: list[TextBox],
    crop_box: tuple[int, int, int, int],
    crop_width: int,
    crop_height: int,
    rotation: int,
    scale: float = 1.0,
) -> list[TextBox]:
    transformed: list[TextBox] = []
    offset_x, offset_y = crop_box[0], crop_box[1]
    for item in items:
        copy = item.model_copy(deep=True)
        if len(copy.bbox) == 4:
            copy.bbox = transform_rotated_bbox(copy.bbox, crop_width, crop_height, rotation, offset_x, offset_y, scale)
        transformed.append(copy)
    return transformed


def transform_rotated_bbox(
    bbox: list[float],
    crop_width: int,
    crop_height: int,
    rotation: int,
    offset_x: int,
    offset_y: int,
    scale: float = 1.0,
) -> list[float]:
    if rotation % 360 == 0:
        xs = [bbox[0] / max(1.0, scale) + offset_x, bbox[2] / max(1.0, scale) + offset_x]
        ys = [bbox[1] / max(1.0, scale) + offset_y, bbox[3] / max(1.0, scale) + offset_y]
        return [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]
    rotated_w = crop_height if rotation % 180 != 0 else crop_width
    rotated_h = crop_width if rotation % 180 != 0 else crop_height
    x1, y1, x2, y2 = min(bbox[0], bbox[2]), min(bbox[1], bbox[3]), max(bbox[0], bbox[2]), max(bbox[1], bbox[3])
    points = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    original_points = [inverse_rotated_point(point, rotated_w, rotated_h, rotation) for point in points]
    scale = max(1.0, float(scale or 1.0))
    xs = [point[0] / scale + offset_x for point in original_points]
    ys = [point[1] / scale + offset_y for point in original_points]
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


def dedupe_region_items(items: list[TextBox]) -> list[TextBox]:
    unique: list[TextBox] = []
    for item in items:
        if not item.text.strip():
            continue
        if any(same_region_item(item, existing) for existing in unique):
            continue
        unique.append(item)
    return unique


def same_region_item(a: TextBox, b: TextBox) -> bool:
    if "".join(a.text.split()).lower() != "".join(b.text.split()).lower():
        return False
    if len(a.bbox) != 4 or len(b.bbox) != 4:
        return False
    ax = (a.bbox[0] + a.bbox[2]) / 2
    ay = (a.bbox[1] + a.bbox[3]) / 2
    bx = (b.bbox[0] + b.bbox[2]) / 2
    by = (b.bbox[1] + b.bbox[3]) / 2
    return abs(ax - bx) <= 18 and abs(ay - by) <= 18
