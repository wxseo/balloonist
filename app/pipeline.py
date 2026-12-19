from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from app.config import (
    ULTRA_FAST_PIXEL_THRESHOLD,
    HARD_MAX_OCR_PIXELS,
    PDF_RENDER_DPI,
    RAPIDOCR_MAX_SIDE_LEN,
    RAPIDOCR_TILE_OVERLAP,
    RAPIDOCR_TILE_SIZE,
    OCR_TIME_ESTIMATE_RATE,
    OCR_TIMEOUT_MIN,
    OCR_TIMEOUT_MAX,
    OUTPUT_DIR,
    TILE_OCR_OVERLAP,
    TILE_OCR_PIXEL_THRESHOLD,
    TILE_OCR_SIZE,
    TILE_SIZE_LARGE,
    TILE_OVERLAP_LARGE,
    RECOGNITION_ENGINE,
    PILOT_REVIEW_ONLY,
    VLM_CROP_REREAD,
    OCR_RECOVER_MISSED_TEXT,
)
from app.characteristics import characteristics_from_gdt, gdt_from_characteristics
from app.excel import write_excel
from app.extractors import candidate_to_hit, dedupe_gdt_dimensions, extract_dimensions, extract_gdt_candidates, extract_tolerances, number_gdt_hits
from app.gdt_vision import recover_local_diameter_symbols, recover_visual_gdt_symbols
from app.ingest.dwg_reader import read_dwg_drawing
from app.ingest.dxf_reader import read_dxf_drawing
from app.ingest.step_pmi_reader import read_3d_pmi_file
from app.ingest.vector_pdf import extract_vector_pdf_pages
from app.layout import assign_layout_blocks
from app.models import PageArtifact, PipelineResult, ProcessingOptions, TextBox
from app.model_recognition import (
    ModelUnavailableError,
    bbox_overlap_over_smaller,
    fuse_model_and_legacy,
    fuse_model_and_legacy_hits,
    number_characteristics,
    recognize_pages_with_model,
)
from app.miss_detection import find_suspected_misses
from app.ocr import (
    apply_candidate_text_orientations,
    image_size,
    iter_tiles,
    recognize_with_timeout,
    recognize_with_vertical_supplement,
    should_run_vertical_ocr,
    suppress_conflicting_text_boxes,
)
from app.ocr_cache import ocr_cache_key, read_cached_ocr, write_cached_ocr
from app.ocr_providers import get_ocr_provider
from app.pdf import extract_pdf_text_items, file_to_images, resolve_page_render_dpis
from app.preprocess import deskew_and_denoise_image, effective_preprocess_scale, preprocess_image
from app.region_ocr import refine_suspicious_vertical_dimensions
from app.rules.confidence import summarize_quality_gates
from app.rules.custom_dictionary import apply_custom_dictionary_to_boxes
from app.schema.characteristic import build_standard_characteristics
from app.segmentation import create_white_masked_work_copy, in_protected_area, segment_drawing_regions
from app.source_analysis import analyze_document_sources, analyze_image_quality
from app.spatial_association import attach_leader_candidates
from app.vision.gdt_fcf_pipeline import recognize_fcf_regions
from app.vision.crop_reader import reread_page_items
from app.vision.missed_text import recover_missed_text
from app.vision.vlm_assistant import (
    extract_title_block_metadata,
    is_vlm_configured,
    probe_local_vlm_status,
    targeted_conflict_revisit,
)
from app.vnext import inspection_items_from_hits, page_sizes_from_artifacts


def _enrich_result_with_standard_schema(
    result: PipelineResult,
    *,
    page_image_map: dict[int, Path],
    source_route_by_page: dict[int, str],
    item_routes_by_text: dict[tuple[int, str], str] | None = None,
    item_basic_by_text: dict[tuple[int, str], bool] | None = None,
) -> PipelineResult:
    all_texts = [item.text for item in result.ocr_items] + [hit.source_text or hit.text for hit in result.gdt_dimensions]
    page_sizes_by_page = {
        int(a.page): (float(a.width), float(a.height))
        for a in result.page_artifacts
        if a.width and a.height
    }
    frame_bbox_by_page: dict[int, list[float]] = {}
    for artifact in result.page_artifacts:
        frame_reg = next((r for r in artifact.segmentation_regions if r.kind == "frame" and len(r.bbox) == 4), None)
        if frame_reg is not None:
            frame_bbox_by_page[int(artifact.page)] = list(frame_reg.bbox)
    standard_chars, enriched_hits = build_standard_characteristics(
        result.gdt_dimensions,
        job_id=result.job_id,
        page_images=page_image_map,
        page_sizes_by_page=page_sizes_by_page,
        frame_bbox_by_page=frame_bbox_by_page,
        source_route_by_page=source_route_by_page,
        item_routes_by_text=item_routes_by_text,
        item_basic_by_text=item_basic_by_text,
        general_tolerance_standard=result.options.rules.general_tolerance_standard,
        all_page_texts=all_texts,
        exclude_reference=result.options.rules.exclude_reference,
        exclude_basic=result.options.rules.exclude_basic,
        expand_quantity=result.options.rules.expand_quantity,
    )
    gate_summary = summarize_quality_gates(standard_chars)
    enriched_characteristics = characteristics_from_gdt(enriched_hits)
    enriched_v2 = inspection_items_from_hits(
        enriched_hits,
        page_sizes_from_artifacts(result.page_artifacts),
    )
    updated_diagnostics = dict(result.diagnostics or {})
    updated_diagnostics["quality_gate_summary"] = gate_summary
    return result.model_copy(
        update={
            "gdt_dimensions": enriched_hits,
            "characteristics": enriched_characteristics,
            "standard_characteristics": standard_chars,
            "quality_gate_summary": gate_summary,
            "inspection_items_v2": enriched_v2,
            "diagnostics": updated_diagnostics,
        }
    )


def process_drawing(
    path: Path,
    original_filename: str,
    options: ProcessingOptions | None = None,
    job_id: str | None = None,
    progress_callback: Callable[[str, int], None] | None = None,
    selected_pages: list[int] | None = None,
    partial_result_callback: Callable[[PipelineResult, str, int], None] | None = None,
) -> PipelineResult:
    options = options or ProcessingOptions()
    job_id = job_id or uuid4().hex
    path = Path(path)
    suffix = path.suffix.lower()
    is_dxf = suffix == ".dxf"
    is_dwg = suffix == ".dwg"
    is_3d_pmi = suffix in {".stp", ".step", ".qif"}
    is_native_cad_or_pmi = is_dxf or is_dwg or is_3d_pmi
    is_vlm_provider = (not is_native_cad_or_pmi) and options.ocr.provider in {
        "deepseek_ocr",
        "qwen3_vl_8b",
        "qwen3_vl_30b_a3b",
        "paddleocr_vl_15",
    }
    if is_vlm_provider:
        from app.vlm_recognition import settings
        settings(options.ocr.provider)

    dxf_result = None
    pmi_result = None
    source_route_by_page: dict[int, str] = {}
    item_routes_by_text: dict[tuple[int, str], str] = {}
    page_render_dpis: dict[int, int] = {}
    item_basic_by_text: dict[tuple[int, str], bool] = {}

    if is_dxf:
        report_progress(progress_callback, "正在通过通道 A（ezdxf）直读原生 CAD 标注。", 24)
        dxf_result = read_dxf_drawing(path, job_id)
        page_images = [dxf_result.page_image_path]
        page_numbers = [1]
        page_image_map = {1: dxf_result.page_image_path}
    elif is_dwg:
        report_progress(progress_callback, "正在通过通道 A（DWG 转换桥）直读原生 DWG 标注。", 24)
        dxf_result = read_dwg_drawing(path, job_id)
        page_images = [dxf_result.page_image_path]
        page_numbers = [1]
        page_image_map = {1: dxf_result.page_image_path}
    elif is_3d_pmi:
        report_progress(progress_callback, "正在通过通道 A（3D MBD PMI）直读 STEP/QIF 语义公差。", 24)
        pmi_result = read_3d_pmi_file(path, job_id)
        page_images = [pmi_result.page_image_path]
        page_numbers = [1]
        page_image_map = {1: pmi_result.page_image_path}
    else:
        report_progress(progress_callback, "正在加载文件并生成页面预览。", 24)
        page_images = file_to_images(path, job_id, selected_pages=selected_pages)
        page_numbers = selected_pages or list(range(1, len(page_images) + 1))
        page_image_map = dict(zip(page_numbers, page_images))
        page_render_dpis = resolve_page_render_dpis(path, PDF_RENDER_DPI, page_numbers)

    if is_vlm_provider:
        from app.vlm_recognition import process_vlm_pages
        vlm_result = process_vlm_pages(
            page_image_map,
            job_id=job_id,
            original_filename=original_filename,
            options=options,
            progress_callback=progress_callback,
            partial_result_callback=partial_result_callback,
        )
        vlm_result = _enrich_result_with_standard_schema(
            vlm_result,
            page_image_map=page_image_map,
            source_route_by_page={p: f"vlm_{options.ocr.provider}" for p in page_image_map},
        )
        write_excel(vlm_result, Path(vlm_result.excel_path))
        return vlm_result

    report_progress(progress_callback, "正在执行 Layer 1 输入分流与矢量文本挖掘。", 30)
    pdf_text_items_by_page: dict[int, list[TextBox]] = {}
    vector_pdf_pages: dict[int, Any] = {}
    if pmi_result is not None:
        pdf_text_items_by_page[1] = pmi_result.text_boxes
        source_route_by_page[1] = f"native_{pmi_result.diagnostics.get('format', 'step_ap242')}_pmi"
        for idx, tb in enumerate(pmi_result.text_boxes):
            item_routes_by_text[(1, tb.text)] = pmi_result.entity_routes.get(idx, source_route_by_page[1])
    elif dxf_result is not None and not dxf_result.exploded:
        pdf_text_items_by_page[1] = dxf_result.text_boxes
        source_route_by_page[1] = "native_dwg_dimension" if is_dwg else "native_dxf_dimension"
        for idx, tb in enumerate(dxf_result.text_boxes):
            item_routes_by_text[(1, tb.text)] = dxf_result.entity_routes.get(idx, "native_dxf_text")
    elif suffix == ".pdf" and path.is_file():
        vector_pdf_pages = extract_vector_pdf_pages(path, selected_pages=page_numbers)
        for p_num, vp in vector_pdf_pages.items():
            if not vp.fallback_to_raster and vp.text_boxes:
                pdf_text_items_by_page[p_num] = vp.text_boxes
                source_route_by_page[p_num] = "vector_pdf_text"
                for item in vp.items:
                    item_routes_by_text[(p_num, item.text)] = item.source_route
                    if item.is_basic:
                        item_basic_by_text[(p_num, item.text)] = True
        if not pdf_text_items_by_page:
            pdf_text_items_by_page = {
                p_num: items
                for p_num, items in extract_pdf_text_items(path, selected_pages=selected_pages).items()
                # Vector ingest already judged these pages raster-only (e.g. dimensions exported as outlines);
                # the few title-block strings pdfium still finds must not route them back to text-layer mode.
                if not (p_num in vector_pdf_pages and vector_pdf_pages[p_num].fallback_to_raster)
            }
    else:
        pdf_text_items_by_page = extract_pdf_text_items(path, selected_pages=selected_pages)

    source_analysis = analyze_document_sources(path, page_image_map, pdf_text_items_by_page)
    if dxf_result is not None:
        source_analysis["dxf"] = dxf_result.diagnostics
    if pmi_result is not None:
        source_analysis["pmi"] = pmi_result.diagnostics
    if vector_pdf_pages:
        source_analysis["vector_pdf_layers"] = {
            str(p): {
                "layer_counts": vp.layer_counts,
                "drawing_count": vp.drawing_count,
                "fallback_to_raster": vp.fallback_to_raster,
            }
            for p, vp in vector_pdf_pages.items()
        }

    engine_diagnostics = {
        "requested_mode": RECOGNITION_ENGINE,
        "effective_mode": "legacy",
        "fallback": None,
    }
    model_outcome = None
    use_model_results = False
    protected_areas = options.rules.protected_areas
    if RECOGNITION_ENGINE in {"model", "hybrid"}:
        for image_path in page_image_map.values():
            validate_source_pixels(*image_size(image_path))
        try:
            report_progress(progress_callback, "正在使用检测模型定位尺寸与技术要求。", 34)
            model_outcome = recognize_pages_with_model(page_image_map, pdf_text_items_by_page, options.ocr)
            engine_diagnostics["model"] = model_outcome.diagnostics
            if model_outcome.characteristics:
                use_model_results = RECOGNITION_ENGINE == "model"
                engine_diagnostics["effective_mode"] = RECOGNITION_ENGINE
            else:
                engine_diagnostics["fallback"] = "模型未返回可解析的检查项，已使用旧规则结果。"
        except (ModelUnavailableError, RuntimeError, ValueError, OSError) as exc:
            engine_diagnostics["fallback"] = str(exc)

    ocr_items = []
    page_artifacts = []
    segmentation_regions_by_page = {}
    diagnostics = {
        "ocr_provider": options.ocr.provider,
        "processing_mode": "balanced",
        "notices": [],
        "pages": [],
        "source_analysis": source_analysis,
    }
    for selected_index, (page_number, image_path) in enumerate(page_image_map.items(), start=1):
        page_progress = 35 + int((selected_index - 1) / max(1, len(page_images)) * 35)
        report_progress(progress_callback, f"正在准备第 {page_number} 页 OCR 输入。", page_progress)
        source_width, source_height = image_size(image_path)
        source_pixels = source_width * source_height
        validate_source_pixels(source_width, source_height)
        user_requested_scale = float(options.preprocess.scale or 1.0)
        page_options, page_mode, page_notices = adaptive_preprocessing(options, source_pixels, options.ocr.provider)
        page_render_dpi = page_render_dpis.get(page_number)
        if page_render_dpi is not None and page_render_dpi < PDF_RENDER_DPI:
            page_notices.append(
                f"大幅面页面已按 {page_render_dpi} DPI 渲染（默认 {PDF_RENDER_DPI} DPI 会超出像素上限）；"
                "小字号公差如识别不清，请用“框选即识别”局部放大复核。"
            )
        segmentation_regions = segment_drawing_regions(image_path)
        segmentation_regions_by_page[page_number] = segmentation_regions
        segmentation_counts = count_segmentation_regions(segmentation_regions)
        if segmentation_counts:
            page_notices.append(format_segmentation_notice(segmentation_counts))
        page_text_items = pdf_text_items_by_page.get(page_number)
        if PILOT_REVIEW_ONLY and page_text_items:
            page_text_items = None
            page_notices.append("试跑模式：PDF 文字层仅作辅助，视觉 OCR 校验图形符号及扫描区域。")
        requested_scale = user_requested_scale
        actual_scale = 1.0
        estimated_ocr_pixels = source_pixels
        from_cache = False
        ocr_strategy = "pdf-text" if page_text_items else "full"
        tile_count = None
        ocr_timeout = None
        logical_ocr_calls = 0
        run_vertical_ocr = False
        crop_reread_stats = None
        missed_text_stats = None
        if use_model_results:
            ocr_image_path = image_path
            page_items = page_text_items or []
            page_mode = "model"
            ocr_strategy = "region-model+pdf-text" if page_text_items else "region-model"
            model_page = next(
                (
                    item
                    for item in (model_outcome.diagnostics.get("pages", []) if model_outcome else [])
                    if item.get("page") == page_number
                ),
                {},
            )
            logical_ocr_calls = int(model_page.get("ocr_calls") or 0)
            page_notices.append("已使用区域检测模型，仅对检测框执行 OCR。")
        elif page_text_items:
            ocr_image_path = image_path
            page_items = page_text_items
            page_mode = "native-dxf" if (dxf_result is not None and not dxf_result.exploded) else "pdf-text"
            ocr_strategy = "channel-a-dxf" if page_mode == "native-dxf" else "channel-b-vector-pdf"
            source_route_by_page.setdefault(page_number, "native_dxf_dimension" if page_mode == "native-dxf" else "vector_pdf_text")
        else:
            source_route_by_page[page_number] = f"raster_{page_options.ocr.provider}"
            # Channel C quality analysis + automatic deskew for scans
            deskew_target = OUTPUT_DIR / job_id / "pages" / f"page-{page_number}-deskewed.png"
            deskewed_path, deskew_info = deskew_and_denoise_image(image_path, deskew_target, apply_denoise=True)
            if deskew_info.get("deskewed"):
                image_path = deskewed_path
                page_image_map[page_number] = deskewed_path
                page_notices.append(f"已自动纠正扫描倾斜 {float(deskew_info['skew_deg']):+.1f}°。")
            img_quality = analyze_image_quality(image_path)
            if img_quality.get("low_sharpness"):
                page_notices.append("扫描件清晰度偏低，建议对疑难区域使用“框选即识别”或“点击落泡”复核。")
            actual_scale = effective_preprocess_scale(image_path, page_options.preprocess)
            estimated_ocr_pixels = int(source_pixels * actual_scale * actual_scale)
            if requested_scale > actual_scale and not any("调整为" in notice for notice in page_notices):
                page_notices.append(
                    f"图纸较大，已按像素上限自动将 {requested_scale:g}x 调整为 {actual_scale:.2f}x 处理。"
                )
            ocr_image_path = preprocess_image(image_path, job_id, page_number, page_options.preprocess)
            # Phase 2.1: White-mask border zones, tables, FCF boxes, and user Protected Areas before regular OCR
            page_protected = [
                area
                for area in protected_areas
                if int(area.get("page") or page_number) == page_number
            ]
            if page_protected or any(r.kind in {"frame_zone", "table", "gdt_frame"} for r in segmentation_regions):
                masked_path = OUTPUT_DIR / job_id / "preprocessed" / f"page-{page_number}-masked.png"
                ocr_image_path, mask_stats = create_white_masked_work_copy(
                    ocr_image_path,
                    segmentation_regions,
                    masked_path,
                    protected_areas=page_protected,
                    protected_area_scale=actual_scale,
                )
                if mask_stats.get("masked_regions") or mask_stats.get("protected_areas"):
                    page_notices.append(
                        f"版面涂白净化：屏蔽 {mask_stats['masked_regions']} 处框表/FCF 与 {mask_stats['protected_areas']} 处用户排除区。"
                    )
            ocr_width, ocr_height = image_size(ocr_image_path)
            use_tiling, tile_size, tile_overlap = plan_ocr_tiling(
                page_options.ocr.provider, ocr_width, ocr_height, page_mode
            )
            if use_tiling:
                ocr_strategy = "tiled"
                tile_count = len(iter_tiles(ocr_width, ocr_height, tile_size, tile_overlap))
                page_notices.append(f"大图已启用分块 OCR，共 {tile_count} 个区域（tile={tile_size}）。")
            run_vertical_ocr = should_run_vertical_ocr(ocr_image_path)
            if run_vertical_ocr:
                ocr_strategy = f"{ocr_strategy}+vertical-v3"
                page_notices.append("检测到疑似竖向尺寸，已启用竖向尺寸补充 OCR。")

            cache_key = ocr_cache_key(ocr_image_path, page_options.ocr, ocr_strategy)
            cached_items = read_cached_ocr(cache_key)
            if cached_items is None:
                report_progress(progress_callback, f"正在识别第 {page_number} 页尺寸文本。", min(75, page_progress + 8))
                ocr_timeout = dynamic_timeout(source_pixels, page_options.ocr.provider)
                if page_options.ocr.provider == "rapidocr" and not use_tiling and not run_vertical_ocr:
                    page_items = get_ocr_provider("rapidocr").recognize(ocr_image_path, page_number, page_options.ocr)
                    logical_ocr_calls = 1
                elif run_vertical_ocr:
                    page_items = recognize_with_vertical_supplement(
                        ocr_image_path,
                        page_number,
                        page_options.ocr,
                        ocr_timeout,
                        use_tiling=use_tiling,
                        tile_size=tile_size,
                        tile_overlap=tile_overlap,
                    )
                    logical_ocr_calls = 3
                else:
                    page_items = recognize_with_timeout(
                        ocr_image_path,
                        page_number,
                        page_options.ocr,
                        ocr_timeout,
                        use_tiling=use_tiling,
                        tile_size=tile_size,
                        tile_overlap=tile_overlap,
                    )
                    logical_ocr_calls = 1
                write_cached_ocr(cache_key, page_items)
            else:
                page_items = cached_items
                from_cache = True
                page_notices.append("已使用缓存 OCR 结果。")
            if ocr_image_path != image_path and actual_scale != 1:
                page_items = normalize_bbox_scale(page_items, actual_scale)
            if run_vertical_ocr:
                page_items, refined_regions, refinement_calls = refine_suspicious_vertical_dimensions(
                    job_id,
                    page_number,
                    page_items,
                    page_options.ocr,
                )
                logical_ocr_calls += refinement_calls
                if refined_regions:
                    page_notices.append(f"已对 {refined_regions} 处疑似竖排堆叠公差执行局部增强识别。")
            if OCR_RECOVER_MISSED_TEXT and page_options.ocr.provider == "rapidocr":
                page_items, missed_text_stats = recover_missed_text(
                    image_path, page_items, segmentation_regions, page_number
                )
                if missed_text_stats["recovered"]:
                    ocr_strategy = f"{ocr_strategy}+missed-text"
                    page_notices.append(f"补检到 {missed_text_stats['recovered']} 处整页 OCR 漏掉的短文字。")
            # The same annotation can be read twice (overlapping tiles, whole-page pass) with
            # different text; keep the stronger reading so it does not become a duplicate hit.
            page_items = suppress_conflicting_text_boxes(page_items)
            effective_vlm_mode = (
                page_options.ocr.vlm_crop_reread
                if page_options.ocr.vlm_crop_reread != "auto"
                else VLM_CROP_REREAD
            )
            vlm_base_override = ""
            vlm_model_override = ""
            vlm_ready = False
            if effective_vlm_mode != "off":
                if is_vlm_configured():
                    vlm_ready = True
                else:
                    probed = probe_local_vlm_status()
                    if probed.get("available"):
                        vlm_ready = True
                        vlm_base_override = str(probed.get("base_url") or "")
                        vlm_model_override = str(probed.get("model") or "")
            if effective_vlm_mode != "off" and vlm_ready:
                report_progress(progress_callback, f"正在用视觉模型复读第 {page_number} 页尺寸。", min(78, page_progress + 12))
                page_items, crop_reread_stats = reread_page_items(
                    image_path,
                    page_items,
                    mode=effective_vlm_mode,
                    base_url=vlm_base_override,
                    model=vlm_model_override,
                )
                ocr_strategy = f"{ocr_strategy}+crop-vlm-{effective_vlm_mode}"
                logical_ocr_calls += crop_reread_stats["sent"]
                if crop_reread_stats.get("error"):
                    page_notices.append(f"视觉模型复读不可用，已保留 OCR 结果：{crop_reread_stats['error']}")
                elif crop_reread_stats["replaced"]:
                    page_notices.append(
                        f"视觉模型逐个复读了 {crop_reread_stats['sent']} 处尺寸，采用 {crop_reread_stats['replaced']} 处。"
                    )
                if page_number == page_numbers[0] and not diagnostics.get("title_block_metadata"):
                    tables = [r.bbox for r in segmentation_regions if r.kind == "table" and len(r.bbox) == 4]
                    tb_bbox = max(tables, key=lambda b: (b[2] + b[3])) if tables else None
                    tb_meta = extract_title_block_metadata(
                        image_path,
                        tb_bbox,
                        base_url=vlm_base_override,
                        model=vlm_model_override,
                    )
                    if tb_meta:
                        diagnostics["title_block_metadata"] = tb_meta
                        if tb_meta.get("general_tolerance_standard") and not options.rules.general_tolerance_standard:
                            options.rules.general_tolerance_standard = tb_meta["general_tolerance_standard"]
        # Vector text and recovery passes can bypass the raster mask.
        ocr_items.extend(item for item in page_items if not in_protected_area(page_number, item.bbox, protected_areas))
        diagnostics["notices"].extend(page_notices)
        page_diagnostics = {
            "page": page_number,
            "source_pixels": source_pixels,
            "requested_scale": requested_scale,
            "effective_scale": actual_scale,
            "estimated_ocr_pixels": estimated_ocr_pixels,
            "processing_mode": page_mode,
            "ocr_strategy": ocr_strategy,
            "ocr_provider": page_options.ocr.provider,
            "vertical_ocr": run_vertical_ocr,
            "crop_reread": crop_reread_stats,
            "missed_text": missed_text_stats,
            "logical_ocr_calls": logical_ocr_calls,
            "tile_count": tile_count,
            "ocr_timeout": ocr_timeout if not page_text_items else None,
            "estimated_time": 0 if use_model_results else estimate_ocr_time(source_pixels, page_options.ocr.provider),
            "from_cache": from_cache,
            "notices": page_notices,
            "segmentation_counts": segmentation_counts,
            "segmentation_regions": [region.model_dump() for region in segmentation_regions],
        }
        if RECOGNITION_ENGINE == "hybrid" and model_outcome is not None:
            model_page = next(
                (
                    item
                    for item in model_outcome.diagnostics.get("pages", [])
                    if item.get("page") == page_number
                ),
                {},
            )
            model_calls = int(model_page.get("ocr_calls") or 0)
            logical_ocr_calls += model_calls
            ocr_strategy = f"hybrid+{ocr_strategy}+region-model"
            page_mode = "hybrid"
            page_diagnostics["logical_ocr_calls"] = logical_ocr_calls
            page_diagnostics["ocr_strategy"] = ocr_strategy
            page_diagnostics["processing_mode"] = page_mode
        diagnostics["pages"].append(page_diagnostics)
        if page_mode in ("fast", "ultra_fast"):
            diagnostics["processing_mode"] = page_mode
        if from_cache:
            diagnostics["from_cache"] = True
        page_artifacts.append(
            PageArtifact(
                page=page_number,
                original_image_url=f"/api/jobs/{job_id}/pages/{image_path.name}",
                ocr_image_url=f"/api/jobs/{job_id}/preprocessed/{ocr_image_path.name}"
                if ocr_image_path != image_path
                else f"/api/jobs/{job_id}/pages/{image_path.name}",
                preprocessed=ocr_image_path != image_path,
                width=source_width,
                height=source_height,
                source_pixels=source_pixels,
                requested_scale=requested_scale,
                effective_scale=actual_scale,
                estimated_ocr_pixels=estimated_ocr_pixels,
                processing_mode=page_mode,
                ocr_strategy=ocr_strategy,
                ocr_provider=page_options.ocr.provider,
                tile_count=tile_count,
                logical_ocr_calls=logical_ocr_calls,
                from_cache=from_cache,
                notices=page_notices,
                segmentation_regions=segmentation_regions,
                diagnostic_regions={},
            )
        )

    report_progress(progress_callback, "正在解析尺寸、公差和 GD&T 候选。", 82)
    ocr_items = apply_custom_dictionary_to_boxes(ocr_items, project_id=options.rules.project_id)
    ocr_items = recover_visual_gdt_symbols(ocr_items, page_image_map)
    ocr_items = recover_local_diameter_symbols(ocr_items, page_image_map)
    ocr_items = assign_layout_blocks(ocr_items, segmentation_regions_by_page)
    dimensions = extract_dimensions(ocr_items)
    tolerances = extract_tolerances(ocr_items)
    gdt_candidates = extract_gdt_candidates(ocr_items, segmentation_regions_by_page)
    apply_candidate_text_orientations(gdt_candidates, page_image_map)
    selected_hits = [candidate_to_hit(candidate) for candidate in gdt_candidates if candidate.status == "selected"]
    # Phase 2.3: Merge dedicated FCF cell-split hits for raster pages
    for p_num, seg_regions in segmentation_regions_by_page.items():
        if source_route_by_page.get(p_num, "").startswith("raster_") and p_num in page_image_map:
            fcf_hits = recognize_fcf_regions(
                page_image_map[p_num],
                seg_regions,
                p_num,
                provider_name=options.ocr.provider if options.ocr.provider == "rapidocr" else "rapidocr",
            )
            selected_hits.extend(fcf_hits)
    if protected_areas:
        selected_hits = [hit for hit in selected_hits if not in_protected_area(hit.page, hit.bbox, protected_areas)]
    gdt_dimensions = number_gdt_hits(dedupe_gdt_dimensions(selected_hits))

    # Phase 2.4: Optional lightweight VLM title-block semantic extraction (only when configured)
    if is_vlm_configured() and page_image_map:
        first_page = min(page_image_map)
        tables = [r.bbox for r in segmentation_regions_by_page.get(first_page, []) if r.kind == "table" and len(r.bbox) == 4]
        title_bbox = max(tables, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]), default=None) if tables else None
        title_meta = extract_title_block_metadata(page_image_map[first_page], title_bbox)
        if title_meta:
            diagnostics["title_block_metadata"] = title_meta
            if not options.rules.general_tolerance_standard and title_meta.get("general_tolerance_standard"):
                options.rules.general_tolerance_standard = title_meta["general_tolerance_standard"]
    for hit in dimensions:
        refine_annotation_bbox(hit, horizontal_inset_ratio=0.12, vertical_inset_ratio=0.005)
    for hit in tolerances:
        refine_annotation_bbox(hit)
    for hit in gdt_dimensions:
        if hit.category in {"linear", "diameter", "radius", "angle"}:
            refine_annotation_bbox(hit, horizontal_inset_ratio=0.12, vertical_inset_ratio=0.005)
        else:
            refine_annotation_bbox(hit)

    legacy_gdt_dimensions = gdt_dimensions
    characteristics = characteristics_from_gdt(legacy_gdt_dimensions)
    if model_outcome is not None and protected_areas:
        model_outcome.characteristics = number_characteristics([
            item for item in model_outcome.characteristics
            if not in_protected_area(item.page, item.bbox, protected_areas)
        ])
    if RECOGNITION_ENGINE == "hybrid" and model_outcome is not None and model_outcome.characteristics:
        characteristics = fuse_model_and_legacy(model_outcome.characteristics, legacy_gdt_dimensions)
        gdt_dimensions = number_gdt_hits(
            dedupe_gdt_dimensions(
                fuse_model_and_legacy_hits(model_outcome.characteristics, legacy_gdt_dimensions)
            )
        )
        engine_diagnostics["effective_mode"] = "hybrid"
        engine_diagnostics["model_characteristics"] = [
            item.model_dump(mode="json") for item in model_outcome.characteristics
        ]
    elif use_model_results and model_outcome is not None:
        characteristics = model_outcome.characteristics
        gdt_dimensions = gdt_from_characteristics(characteristics)
        engine_diagnostics["model_characteristics"] = [
            item.model_dump(mode="json") for item in model_outcome.characteristics
        ]
    elif RECOGNITION_ENGINE == "shadow":
        try:
            model_outcome = recognize_pages_with_model(
                page_image_map,
                pdf_text_items_by_page,
                options.ocr,
            )
            engine_diagnostics["model"] = model_outcome.diagnostics
            engine_diagnostics["model_characteristics"] = [
                item.model_dump(mode="json") for item in model_outcome.characteristics
            ]
            if RECOGNITION_ENGINE == "shadow":
                engine_diagnostics["effective_mode"] = "shadow"
            if not model_outcome.characteristics:
                engine_diagnostics["fallback"] = "模型未返回可解析的检查项，shadow 对比为空。"
        except (ModelUnavailableError, RuntimeError, ValueError, OSError) as exc:
            engine_diagnostics["fallback"] = str(exc)
    attach_diagnostic_regions(
        page_artifacts,
        model_outcome,
        gdt_dimensions,
        segmentation_regions_by_page,
    )
    diagnostics["recognition_engine"] = engine_diagnostics

    if PILOT_REVIEW_ONLY:
        for hit in gdt_dimensions:
            hit.properties["release_policy"] = "reviewer_only"
        # Derive every public representation from the same fused, numbered list.
        characteristics = characteristics_from_gdt(gdt_dimensions)
        diagnostics["release_policy"] = "reviewer_only"
        diagnostics["notices"].append("试跑版：所有识别项需人工确认后用于质检。")

    inspection_items_v2 = inspection_items_from_hits(
        gdt_dimensions,
        page_sizes_from_artifacts(page_artifacts),
    )
    inspection_items_v2 = attach_leader_candidates(inspection_items_v2, page_image_map)
    diagnostics["suspected_misses"] = find_suspected_misses(ocr_items, inspection_items_v2)

    excel_path = OUTPUT_DIR / job_id / "drawing_ocr.xlsx"
    report_progress(progress_callback, "正在执行工程规则校验与生成 Excel 检测表。", 92)
    result = PipelineResult(
        job_id=job_id,
        original_filename=original_filename,
        pages=len(page_images),
        options=options,
        page_artifacts=page_artifacts,
        ocr_items=ocr_items,
        dimensions=dimensions,
        tolerances=tolerances,
        gdt_dimensions=gdt_dimensions,
        characteristics=characteristics,
        inspection_items_v2=inspection_items_v2,
        gdt_candidates=gdt_candidates,
        excel_path=str(excel_path),
        diagnostics=diagnostics,
    )
    result = _enrich_result_with_standard_schema(
        result,
        page_image_map=page_image_map,
        source_route_by_page=source_route_by_page,
        item_routes_by_text=item_routes_by_text,
        item_basic_by_text=item_basic_by_text,
    )
    # Phase 2.4: Conflict-triggered Targeted Revisit for Layer 3 red items (when VLM configured)
    if is_vlm_configured():
        revisited_count = 0
        for std_item in result.standard_characteristics:
            if revisited_count >= 5:
                break
            if (std_item.get("quality_gate") or {}).get("gate_status") != "red":
                continue
            p_num = int(std_item.get("page_index") or 0) + 1
            p_img = page_image_map.get(p_num)
            if p_img is not None:
                revisit = targeted_conflict_revisit(p_img, std_item)
                std_item["targeted_revisit"] = revisit
                revisited_count += 1
    write_excel(result, excel_path)
    report_progress(progress_callback, "处理完成。", 100)
    return result


def normalize_bbox_scale(items: list[TextBox], scale: float) -> list[TextBox]:
    for item in items:
        if item.bbox:
            item.bbox = [value / scale for value in item.bbox]
    return items


def refine_annotation_bbox(
    item,
    *,
    horizontal_inset_ratio: float = 0.05,
    vertical_inset_ratio: float = 0.03,
) -> None:
    if len(item.bbox) != 4:
        return
    left, top, right, bottom = (float(value) for value in item.bbox)
    width = right - left
    height = bottom - top
    if width <= 0 or height <= 0:
        return

    source_text = str(item.source_text or "")
    matched_text = str(item.text or "").strip()
    should_crop_to_text = getattr(item, "category", "") != "surface_roughness"
    if (
        should_crop_to_text
        and len(matched_text) >= 2
        and source_text.count(matched_text) == 1
        and matched_text != source_text
    ):
        start = source_text.index(matched_text)
        end = start + len(matched_text)
        if width >= height * 1.25:
            character_width = width / len(source_text)
            left += start * character_width
            right -= (len(source_text) - end) * character_width
        elif height >= width * 1.25:
            character_height = height / len(source_text)
            top += start * character_height
            bottom -= (len(source_text) - end) * character_height

    horizontal_inset = (right - left) * horizontal_inset_ratio
    vertical_inset = (bottom - top) * vertical_inset_ratio
    item.bbox = [
        left + horizontal_inset,
        top + vertical_inset,
        right - horizontal_inset,
        bottom - vertical_inset,
    ]


def validate_source_pixels(width: int, height: int) -> None:
    source_pixels = width * height
    if source_pixels > HARD_MAX_OCR_PIXELS:
        raise RuntimeError(
            f"图纸像素过大：{width}×{height}，超过 {HARD_MAX_OCR_PIXELS:,} 像素。"
            "请降低 PDF DPI、裁剪图纸区域，或拆分后再上传。"
        )


def count_segmentation_regions(regions) -> dict[str, int]:
    counts: dict[str, int] = {}
    for region in regions:
        counts[region.kind] = counts.get(region.kind, 0) + 1
    return counts


def attach_diagnostic_regions(
    page_artifacts: list[PageArtifact],
    model_outcome,
    final_hits,
    segmentation_regions_by_page,
) -> None:
    model_pages = {
        int(page.get("page") or 0): page
        for page in (model_outcome.diagnostics.get("pages", []) if model_outcome else [])
    }
    for artifact in page_artifacts:
        model_layers = dict(model_pages.get(artifact.page, {}).get("diagnostic_regions") or {})
        detector_regions = list(model_layers.get("detector") or [])
        local_candidates = []
        for hit in final_hits:
            if hit.page != artifact.page or not str(hit.properties.get("diagnostic_source") or "").startswith("local_rule"):
                continue
            polygon = hit.properties.get("polygon")
            if not isinstance(polygon, list) or len(polygon) != 4:
                left, top, right, bottom = hit.bbox
                polygon = [[left, top], [right, top], [right, bottom], [left, bottom]]
            local_candidates.append(
                {
                    "source": "local_rule",
                    "label": hit.category,
                    "confidence": hit.properties.get("confidence"),
                    "status": "supplemental",
                    "text": hit.text,
                    "bbox": hit.bbox,
                    "polygon": polygon,
                }
            )
        if not local_candidates:
            for region in segmentation_regions_by_page.get(artifact.page, []):
                if region.kind not in {"dimension_box", "gdt_frame"}:
                    continue
                if any(bbox_overlap_over_smaller(region.bbox, item.get("bbox") or []) >= 0.35 for item in detector_regions):
                    continue
                local_candidates.append(
                    {
                        "source": "local_rule",
                        "label": region.kind,
                        "confidence": region.score,
                        "status": "candidate",
                        "text": "",
                        "bbox": region.bbox,
                        "polygon": region.polygon,
                    }
                )
        artifact.diagnostic_regions = {
            "detector": detector_regions,
            "success": list(model_layers.get("success") or []),
            "failed": list(model_layers.get("failed") or []),
            "local_candidates": local_candidates,
        }


def format_segmentation_notice(counts: dict[str, int]) -> str:
    labels = {
        "frame": "图框",
        "table": "表格",
        "gdt_frame": "GD&T框",
        "dimension_box": "尺寸候选框",
    }
    parts = [f"{labels.get(kind, kind)} {count}" for kind, count in sorted(counts.items()) if count]
    return "区域分割：" + "，".join(parts)


def estimate_ocr_time(pixels: int, provider: str) -> float:
    """预估OCR处理时间（秒）"""
    # 根据provider类型选择基础速率
    if provider == "cloud_baidu":
        rate = OCR_TIME_ESTIMATE_RATE * 3
    elif provider == "cloud_aliyun":
        rate = OCR_TIME_ESTIMATE_RATE * 5
    else:  # local_paddle, mock
        rate = OCR_TIME_ESTIMATE_RATE
    return pixels / rate


def plan_ocr_tiling(provider: str, width: int, height: int, page_mode: str) -> tuple[bool, int, int]:
    """Return (use_tiling, tile_size, tile_overlap) for one page."""
    tile_size, tile_overlap = get_tile_params(width * height)
    use_tiling = page_mode in ("fast", "ultra_fast") and width * height >= TILE_OCR_PIXEL_THRESHOLD
    if provider == "rapidocr" and max(width, height) > RAPIDOCR_MAX_SIDE_LEN:
        # Without tiling RapidOCR downsamples the page internally and small dimension text is lost.
        use_tiling = True
        if tile_size > RAPIDOCR_TILE_SIZE:
            tile_size, tile_overlap = RAPIDOCR_TILE_SIZE, RAPIDOCR_TILE_OVERLAP
    return use_tiling, tile_size, tile_overlap


def get_tile_params(source_pixels: int) -> tuple[int, int]:
    """根据图纸大小返回分块参数"""
    if source_pixels > ULTRA_FAST_PIXEL_THRESHOLD:
        return TILE_SIZE_LARGE, TILE_OVERLAP_LARGE
    return TILE_OCR_SIZE, TILE_OCR_OVERLAP


def dynamic_timeout(source_pixels: int, provider: str) -> int:
    """根据图纸特性动态计算超时时间"""
    estimated = estimate_ocr_time(source_pixels, provider)
    # 超时时间 = 预估时间 * 2，最少30秒，最多300秒
    timeout = max(OCR_TIMEOUT_MIN, min(OCR_TIMEOUT_MAX, estimated * 2))
    return int(timeout)


def adaptive_preprocessing(
    options: ProcessingOptions,
    source_pixels: int,
    provider: str,
) -> tuple[ProcessingOptions, str, list[str]]:
    """
    根据图纸特性自适应选择预处理级别和分块参数

    核心策略：默认保留 1x 原图清晰度，超过像素预算时走快速/分块 OCR；
    只有用户请求放大时才按预算限制实际倍率。
    """
    page_options = options.model_copy(deep=True)
    notices: list[str] = []

    from math import sqrt
    from app.config import MAX_OCR_PIXELS, MAX_OCR_SCALE

    requested_scale = float(page_options.preprocess.scale or 1.0)
    if source_pixels > MAX_OCR_PIXELS:
        if requested_scale > 1:
            target_scale = max(1.0, min(requested_scale, sqrt(MAX_OCR_PIXELS / source_pixels), MAX_OCR_SCALE))
            page_options.preprocess.scale = target_scale
            page_options.preprocess.enabled = target_scale != 1
            notices.append(
                f"图纸较大（{source_pixels / 1_000_000:.1f}M像素），已按像素预算将 "
                f"{requested_scale:g}x 调整为 {target_scale:.2f}x 处理。"
            )
        else:
            page_options.preprocess.scale = 1.0
            notices.append(
                f"图纸较大（{source_pixels / 1_000_000:.1f}M像素），默认保留 1x 清晰度并使用快速分块 OCR。"
            )
        estimated_time = estimate_ocr_time(int(source_pixels * page_options.preprocess.scale * page_options.preprocess.scale), provider)
    else:
        if requested_scale > 1:
            if source_pixels * requested_scale * requested_scale > MAX_OCR_PIXELS:
                target_scale = sqrt(MAX_OCR_PIXELS / source_pixels)
                page_options.preprocess.scale = target_scale
                notices.append(f"放大倍率已调整为 {target_scale:.2f}x 以确保处理效率。")
        estimated_time = estimate_ocr_time(source_pixels, provider)

    # 根据预估时间选择预处理级别
    if estimated_time > 60:
        return apply_fast_mode(page_options, notices)
    elif estimated_time > 30:
        return apply_balanced_mode(page_options, notices)
    else:
        return apply_full_mode(page_options, notices)


def apply_ultra_fast_mode(page_options: ProcessingOptions, notices: list[str]) -> tuple[ProcessingOptions, str, list[str]]:
    """极速模式：关闭所有增强"""
    page_options.preprocess.enabled = False
    page_options.preprocess.grayscale = False
    page_options.preprocess.autocontrast = False
    page_options.preprocess.threshold = False
    page_options.preprocess.sharpen = False
    page_options.ocr.use_doc_orientation_classify = False
    page_options.ocr.use_doc_unwarping = False
    page_options.ocr.use_textline_orientation = False
    return page_options, "ultra_fast", notices


def apply_fast_mode(page_options: ProcessingOptions, notices: list[str]) -> tuple[ProcessingOptions, str, list[str]]:
    """快速模式：关闭高成本增强"""
    was_enabled = any([
        page_options.preprocess.grayscale,
        page_options.preprocess.autocontrast,
        page_options.preprocess.threshold,
        page_options.preprocess.sharpen,
        page_options.ocr.use_doc_orientation_classify,
        page_options.ocr.use_doc_unwarping,
        page_options.ocr.use_textline_orientation,
    ])
    if was_enabled:
        notices.append("图纸较大，已自动关闭高成本增强、方向分类和多角度识别，优先保证稳定完成。")

    page_options.preprocess.grayscale = False
    page_options.preprocess.autocontrast = False
    page_options.preprocess.threshold = False
    page_options.preprocess.sharpen = False
    page_options.preprocess.enabled = bool(page_options.preprocess.scale and page_options.preprocess.scale != 1)
    page_options.ocr.use_doc_orientation_classify = False
    page_options.ocr.use_doc_unwarping = False
    page_options.ocr.use_textline_orientation = False
    return page_options, "fast", notices


def apply_balanced_mode(page_options: ProcessingOptions, notices: list[str]) -> tuple[ProcessingOptions, str, list[str]]:
    """标准模式：部分增强"""
    page_options.preprocess.grayscale = True
    page_options.preprocess.sharpen = True
    page_options.preprocess.autocontrast = False
    page_options.preprocess.threshold = False
    return page_options, "balanced", notices


def apply_full_mode(page_options: ProcessingOptions, notices: list[str]) -> tuple[ProcessingOptions, str, list[str]]:
    """完整模式：全部增强"""
    return page_options, "full", notices


def report_progress(progress_callback: Callable[[str, int], None] | None, message: str, progress: int) -> None:
    if progress_callback is not None:
        progress_callback(message, progress)
