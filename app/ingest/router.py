"""Layer 1 unified 3-way input router (Channel A: DXF, Channel B: Vector PDF, Channel C: Raster)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.config import OUTPUT_DIR, PDF_RENDER_DPI
from app.ingest.dxf_reader import read_dxf_drawing
from app.ingest.vector_pdf import ExtractedPdfText, extract_vector_pdf_pages
from app.models import TextBox
from app.pdf import file_to_images, resolve_page_render_dpis
from app.preprocess import deskew_and_denoise_image
from app.source_analysis import analyze_image_quality


@dataclass
class PageIngestResult:
    page: int
    channel: str  # A_native_dxf | B_vector_pdf | C_raster
    image_path: Path
    source_text_boxes: list[TextBox] = field(default_factory=list)
    item_routes: dict[int, str] = field(default_factory=dict)
    item_rotations: dict[int, float] = field(default_factory=dict)
    item_basic_flags: dict[int, bool] = field(default_factory=dict)
    quality: dict[str, Any] = field(default_factory=dict)
    quality_warnings: list[str] = field(default_factory=list)
    suggest_interactive_mode: str | None = None
    diagnostics: dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentIngestResult:
    document_channel: str
    pages: dict[int, PageIngestResult] = field(default_factory=dict)
    page_images: dict[int, Path] = field(default_factory=dict)
    diagnostics: dict[str, Any] = field(default_factory=dict)


def _evaluate_raster_quality(image_path: Path, job_id: str, page: int) -> tuple[Path, dict[str, Any], list[str], str | None]:
    """Run deskew/denoise + sharpness/ink checks and emit user-facing warnings if degraded."""
    clean_path = OUTPUT_DIR / job_id / "pages" / f"page-{page}-deskewed.png"
    effective_path, prep_info = deskew_and_denoise_image(image_path, clean_path, apply_denoise=True)
    quality = analyze_image_quality(effective_path)
    quality.update(prep_info)

    warnings: list[str] = []
    suggest_mode: str | None = None
    if not quality.get("readable", True):
        warnings.append("图像文件无法正常读取，请检查文件是否损坏。")
        suggest_mode = "manual_click"
    else:
        if quality.get("low_sharpness"):
            warnings.append("扫描件清晰度偏低（Laplacian 模糊度低），建议对关键尺寸使用“框选即识别”或“点击落泡”复核。")
            suggest_mode = "box_ocr"
        if quality.get("extreme_ink_density"):
            warnings.append("图纸对比度或墨水密度异常（疑似浅印/重噪蓝图），建议切换“框选即识别”模式。")
            suggest_mode = suggest_mode or "box_ocr"
        if abs(float(quality.get("skew_deg") or 0.0)) >= 0.4:
            warnings.append(f"已自动纠正扫描倾斜 {float(quality['skew_deg']):+.1f}°。")
    return effective_path, quality, warnings, suggest_mode


def route_document(
    path: Path,
    job_id: str,
    *,
    selected_pages: list[int] | None = None,
    dpi: int = PDF_RENDER_DPI,
) -> DocumentIngestResult:
    """Probe file structure and route each page to Channel A, B, or C."""
    suffix = path.suffix.lower()

    # Channel A: Native DXF
    if suffix == ".dxf":
        dxf_res = read_dxf_drawing(path, job_id)
        channel = "C_raster" if dxf_res.exploded else "A_native_dxf"
        page_result = PageIngestResult(
            page=1,
            channel=channel,
            image_path=dxf_res.page_image_path,
            source_text_boxes=[] if dxf_res.exploded else dxf_res.text_boxes,
            item_routes={} if dxf_res.exploded else dxf_res.entity_routes,
            item_rotations={} if dxf_res.exploded else dxf_res.entity_rotations,
            quality={"readable": True, "width": dxf_res.width, "height": dxf_res.height, "native_cad": not dxf_res.exploded},
            quality_warnings=(["DXF 标注已全部炸开为碎线段，已自动降级至视觉识别通道 C。"] if dxf_res.exploded else []),
            diagnostics=dxf_res.diagnostics,
        )
        return DocumentIngestResult(
            document_channel=channel,
            pages={1: page_result},
            page_images={1: dxf_res.page_image_path},
            diagnostics={"version": "ingest-router-v1", "channel": channel, "dxf": dxf_res.diagnostics},
        )

    # Render page PNGs at >= 300 DPI for canvas display & fallback OCR; oversized sheets (A1/A0)
    # are lowered per page to stay within PDF_RENDER_MAX_PIXELS (see app.pdf.effective_render_dpi).
    effective_dpi = max(300, int(dpi or PDF_RENDER_DPI))
    page_dpis = resolve_page_render_dpis(path, effective_dpi, selected_pages) if suffix == ".pdf" else {}
    rendered_paths = file_to_images(path, job_id, dpi=effective_dpi, selected_pages=selected_pages)
    page_numbers = selected_pages or list(range(1, len(rendered_paths) + 1))
    page_image_map = dict(zip(page_numbers, rendered_paths))

    # Channel B: Vector PDF (3-layer PyMuPDF + PDFSHX mining)
    pdf_pages = extract_vector_pdf_pages(path, dpi=effective_dpi, selected_pages=page_numbers) if suffix == ".pdf" else {}

    pages: dict[int, PageIngestResult] = {}
    channels_seen: list[str] = []

    for page_num, img_path in page_image_map.items():
        pdf_page = pdf_pages.get(page_num)
        if pdf_page is not None and not pdf_page.fallback_to_raster:
            routes = {idx: item.source_route for idx, item in enumerate(pdf_page.items)}
            rotations = {idx: item.rotation_deg for idx, item in enumerate(pdf_page.items)}
            basic_flags = {idx: item.is_basic for idx, item in enumerate(pdf_page.items)}
            pages[page_num] = PageIngestResult(
                page=page_num,
                channel="B_vector_pdf",
                image_path=img_path,
                source_text_boxes=pdf_page.text_boxes,
                item_routes=routes,
                item_rotations=rotations,
                item_basic_flags=basic_flags,
                quality={"readable": True, "native_vector_pdf": True},
                diagnostics={
                    "channel": "B_vector_pdf",
                    "layer_counts": pdf_page.layer_counts,
                    "drawing_count": pdf_page.drawing_count,
                    "basic_box_count": sum(basic_flags.values()),
                },
            )
            channels_seen.append("B_vector_pdf")
        else:
            # Channel C: Raster / Scanned drawing or exploded PDFSHX=0 PDF
            effective_img, quality, warnings, suggest_mode = _evaluate_raster_quality(img_path, job_id, page_num)
            page_image_map[page_num] = effective_img
            if pdf_page is not None and pdf_page.fallback_to_raster:
                warnings.insert(0, "PDF 未检测到可用文本/SHX 注释层（疑似纯扫描件或 PDFSHX=0 碎笔画），已切换至视觉通道 C。")
            pages[page_num] = PageIngestResult(
                page=page_num,
                channel="C_raster",
                image_path=effective_img,
                source_text_boxes=[],
                quality=quality,
                quality_warnings=warnings,
                suggest_interactive_mode=suggest_mode,
                diagnostics={
                    "channel": "C_raster",
                    "render_dpi": page_dpis.get(page_num, effective_dpi),
                    "pdf_layer_counts": pdf_page.layer_counts if pdf_page else {},
                    "image_quality": quality,
                },
            )
            channels_seen.append("C_raster")

    if all(ch == "B_vector_pdf" for ch in channels_seen):
        doc_channel = "B_vector_pdf"
    elif all(ch == "C_raster" for ch in channels_seen):
        doc_channel = "C_raster"
    else:
        doc_channel = "hybrid"

    return DocumentIngestResult(
        document_channel=doc_channel,
        pages=pages,
        page_images=page_image_map,
        diagnostics={
            "version": "ingest-router-v1",
            "document_channel": doc_channel,
            "render_dpi": effective_dpi,
            "page_render_dpis": {str(p): d for p, d in page_dpis.items()},
            "pages": [pages[p].diagnostics for p in page_numbers],
        },
    )
