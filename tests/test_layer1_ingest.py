"""Phase 1.1 tests: Layer 1 Channel A (DXF), Channel B (Vector PDF 3-layer PDFSHX), Channel C (Preprocess)."""

from pathlib import Path

import cv2
import ezdxf
import numpy as np
import pymupdf
from PIL import Image, ImageDraw

from app import config
from app.ingest.dxf_reader import decode_autocad_text, read_dxf_drawing
from app.ingest.vector_pdf import extract_vector_pdf_pages
from app.preprocess import deskew_and_denoise_image, enhance_fine_stroke_crop, estimate_skew_angle


def test_decode_autocad_text_handles_symbols_and_stacked_tolerances():
    assert decode_autocad_text(r"4X %%C20.00 \S+0.05^-0.02;") == "4X ⌀20.00 +0.05/-0.02"
    assert decode_autocad_text(r"25.0%%p0.1") == "25.0±0.1"
    assert decode_autocad_text(r"45%%d") == "45°"
    assert "⌖" in decode_autocad_text(r"{\Fgdt;j}%%v{\Fgdt;n}0.05%%vA")


def test_dxf_reader_reads_actual_text_override_and_renders_preview(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "OUTPUT_DIR", tmp_path)
    import app.ingest.dxf_reader as dxf_mod
    monkeypatch.setattr(dxf_mod, "OUTPUT_DIR", tmp_path)

    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (100, 0), (100, 60), (0, 60)], close=True)
    dim = msp.add_linear_dim(base=(50, 72), p1=(0, 60), p2=(100, 60), text=r"4X %%C20.00 \S+0.05^-0.02;")
    dim.render()
    msp.add_mtext("ISO 2768-mK", dxfattribs={"insert": (5, 5), "char_height": 3.0})

    dxf_path = tmp_path / "sample_part.dxf"
    doc.saveas(str(dxf_path))

    res = read_dxf_drawing(dxf_path, job_id="dxfjob1")
    assert res.exploded is False
    assert res.page_image_path.is_file()
    texts = [tb.text for tb in res.text_boxes]
    assert any("4X ⌀20.00 +0.05/-0.02" in t for t in texts)
    assert any("ISO 2768-mK" in t for t in texts)
    assert res.diagnostics["text_override_count"] >= 1


def test_dxf_reader_detects_exploded_drawing_for_channel_c_fallback(monkeypatch, tmp_path):
    import app.ingest.dxf_reader as dxf_mod
    monkeypatch.setattr(dxf_mod, "OUTPUT_DIR", tmp_path)

    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for i in range(30):
        msp.add_line((i * 2.0, 0.0), (i * 2.0, 10.0))
    dxf_path = tmp_path / "exploded.dxf"
    doc.saveas(str(dxf_path))

    res = read_dxf_drawing(dxf_path, job_id="dxfexploded")
    assert res.exploded is True
    assert res.diagnostics["channel"] == "C_fallback_exploded_dxf"


def test_vector_pdf_extracts_all_three_layers_and_deduplicates(tmp_path):
    pdf_path = tmp_path / "vector_shx.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=600, height=400)

    # Layer 1: Visible text
    page.insert_text((60, 80), "⌀20.00 ±0.05", fontsize=12)
    # Layer 2: PDF annotation comment (AutoCAD PDFSHX=1)
    page.add_text_annot((200, 100), "4X ⌀10.5")
    # Duplicate annotation overlapping visible text -> should deduplicate
    page.add_text_annot((60, 72), "⌀20.00 ±0.05")
    # Layer 3: Render Mode 3 invisible text (AutoCAD 2024+ PDFSHX=2)
    page.insert_text((60, 160), "38 H12", fontsize=12, render_mode=3)
    # Basic dimension enclosed in a tight vector rectangle
    page.draw_rect(pymupdf.Rect(290, 140, 360, 175))
    page.insert_text((302, 162), "50.00", fontsize=12)

    doc.save(str(pdf_path))
    doc.close()

    pages = extract_vector_pdf_pages(pdf_path, dpi=300)
    assert 1 in pages
    p1 = pages[1]
    assert p1.fallback_to_raster is False
    assert p1.layer_counts["vector_pdf_text"] >= 2
    assert p1.layer_counts["vector_pdf_shx_comment"] >= 1
    assert p1.layer_counts["vector_pdf_render_mode_3"] >= 1

    routes_by_text = {item.text: item.source_route for item in p1.items}
    assert routes_by_text.get("4X ⌀10.5") == "vector_pdf_shx_comment"
    assert routes_by_text.get("38 H12") == "vector_pdf_render_mode_3"
    # Visible + duplicate comment fused to a single entry
    assert sum(1 for item in p1.items if "20.00" in item.text) == 1
    # Basic box detected
    basic_items = [item for item in p1.items if "50.00" in item.text]
    assert basic_items and basic_items[0].is_basic is True


def test_vector_pdf_without_text_layers_falls_back_to_raster(tmp_path):
    pdf_path = tmp_path / "exploded_shx.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=300)
    page.draw_line((20, 20), (380, 20))
    page.draw_line((20, 280), (380, 280))
    doc.save(str(pdf_path))
    doc.close()

    pages = extract_vector_pdf_pages(pdf_path, dpi=300)
    assert pages[1].fallback_to_raster is True


def test_preprocess_deskew_and_fine_stroke_dilation(tmp_path):
    # Create a slightly skewed image (4 degrees) with long horizontal border lines
    canvas = np.full((600, 900, 3), 255, dtype=np.uint8)
    cv2.rectangle(canvas, (100, 100), (800, 500), (0, 0, 0), 3)
    mat = cv2.getRotationMatrix2D((450, 300), -4.0, 1.0)
    skewed = cv2.warpAffine(canvas, mat, (900, 600), borderValue=(255, 255, 255))
    skew_path = tmp_path / "skewed.png"
    cv2.imwrite(str(skew_path), skewed)

    angle = estimate_skew_angle(cv2.cvtColor(skewed, cv2.COLOR_BGR2GRAY))
    assert 2.5 <= abs(angle) <= 5.5

    out_path, info = deskew_and_denoise_image(skew_path, tmp_path / "deskewed.png")
    assert info["deskewed"] is True
    assert out_path.is_file()

    # Thin 1px stroke crop should trigger stroke dilation + padding
    thin = Image.new("RGB", (80, 30), "white")
    draw = ImageDraw.Draw(thin)
    draw.line((10, 15, 70, 15), fill="black", width=1)
    enhanced, stroke_info = enhance_fine_stroke_crop(thin, padding_px=10)
    assert stroke_info["stroke_dilated"] is True
    assert enhanced.size == (100, 50)


def test_geometry_heavy_page_with_only_title_text_falls_back_to_raster(tmp_path):
    pdf_path = tmp_path / "outlined_dims.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=800, height=600)
    page.insert_text((600, 560), "420EX080", fontsize=12)  # title block survives as text
    page.insert_text((600, 580), "SWPB 0.8", fontsize=12)
    for i in range(1100):  # dimensions exported as outlines: thousands of tiny paths
        x = 20 + (i % 100) * 7
        y = 20 + (i // 100) * 30
        page.draw_line((x, y), (x + 3, y + 5))
    doc.save(str(pdf_path))
    doc.close()

    pages = extract_vector_pdf_pages(pdf_path, dpi=300)
    assert pages[1].fallback_to_raster is True


def test_geometry_heavy_page_with_only_prose_headers_containing_digits_falls_back_to_raster(tmp_path):
    pdf_path = tmp_path / "nist_like_outlined.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=800, height=600)
    for idx, text in enumerate(
        [
            "Test Model 1",
            "NIST PMI Test Models - 2012",
            "Includes Atomic Test Cases - 1, 2, 3, 4",
            "PMI Complex Test Case 1",
            "Rev D",
            "nist_ctc_01_asme1_rd",
        ]
    ):
        page.insert_text((40, 40 + idx * 20), text, fontsize=10)
    for i in range(1100):
        x = 20 + (i % 100) * 7
        y = 180 + (i // 100) * 25
        page.draw_line((x, y), (x + 3, y + 5))
    doc.save(str(pdf_path))
    doc.close()

    pages = extract_vector_pdf_pages(pdf_path, dpi=300)
    assert pages[1].fallback_to_raster is True


def test_vector_pdf_gdt_font_shx_heuristic_and_garbled_pua_filtering(tmp_path):
    from app.ingest.vector_pdf import decode_gdt_font_span, decode_shx_comment_heuristic, is_garbled_pdf_text

    # Appendix A-3: GDT/AMGDT font decoding
    assert decode_gdt_font_span("n20", "GDT") == "⌀20"
    assert decode_gdt_font_span("j", "AMGDT-Regular") == "⌖"
    assert decode_gdt_font_span("n20", "Helvetica") == "n20"

    # Appendix A-3: PDFSHX=1 contextual heuristic mapping
    mapped, used = decode_shx_comment_heuristic("n20.5")
    assert mapped == "⌀20.5" and used is True
    mapped_fcf, used_fcf = decode_shx_comment_heuristic("j | n0.05 | A", inside_rect=True)
    assert mapped_fcf == "⌖ | ⌀0.05 | A" and used_fcf is True

    # Garbled PUA detection
    assert is_garbled_pdf_text("\ue001\ue002\ue003") is True
    assert is_garbled_pdf_text("⌀20.00 ±0.05") is False

    # End-to-end check on PDFSHX=1 heuristic annotation + garbled span skipped
    pdf_path = tmp_path / "shx_gdt_and_pua.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=500, height=300)
    page.insert_text((40, 80), "25.00 ±0.1", fontsize=12)
    page.add_text_annot((160, 80), "n12.5")
    page.add_text_annot((260, 80), "\ue001\ue002\ue003\ue004")
    doc.save(str(pdf_path))
    doc.close()

    pages = extract_vector_pdf_pages(pdf_path, dpi=300)
    p1 = pages[1]
    routes = {it.text: it.source_route for it in p1.items}
    assert routes.get("⌀12.5") == "vector_pdf_shx_comment_heuristic"
    assert p1.layer_counts["garbled_skipped"] >= 1
    assert not any("\ue001" in it.text for it in p1.items)


def test_dxf_dimstyle_formatting_and_multirow_tolerance_bbox(monkeypatch, tmp_path):
    import app.ingest.dxf_reader as dxf_mod
    monkeypatch.setattr(dxf_mod, "OUTPUT_DIR", tmp_path)

    doc = ezdxf.new("R2010")
    style = doc.dimstyles.new("METRIC_2DEC")
    style.dxf.dimdec = 2
    style.dxf.dimlfac = 2.0
    style.dxf.dimzin = 0  # keep trailing zeros
    style.dxf.dimtol = 1
    style.dxf.dimtp = 0.05
    style.dxf.dimtm = 0.05
    style.dxf.dimtxt = 5.0

    msp = doc.modelspace()
    # Unrendered linear dimension forces measurement formatting via DIMSTYLE variables (Appendix A-4)
    dim = msp.add_linear_dim(base=(50, 72), p1=(0, 60), p2=(10, 60), dimstyle="METRIC_2DEC")
    # Multi-row TOLERANCE entity using ^J separator (Appendix A-5)
    tol_entity = msp.new_entity(
        "TOLERANCE",
        dxfattribs={
            "content": r"{\Fgdt;b}%%v{\Fgdt;n}0.2%%vB^J{\Fgdt;g}%%v0.2",
            "insert": (10, 20),
            "dimstyle": "METRIC_2DEC",
        },
    )
    assert tol_entity is not None
    dxf_path = tmp_path / "dimstyle_and_tol.dxf"
    doc.saveas(str(dxf_path))

    res = read_dxf_drawing(dxf_path, job_id="dxf_a4_a5")
    texts = [tb.text for tb in res.text_boxes]
    # 10 * DIMLFAC(2.0) = 20.00 with ±0.05 preserved to 2 decimals
    assert any("20.00±0.05" in t for t in texts)
    tol_boxes = [tb for tb in res.text_boxes if "\n" in tb.text and "⊥" in tb.text and "⌭" in tb.text]
    assert len(tol_boxes) == 1
    assert tol_boxes[0].bbox[3] > tol_boxes[0].bbox[1]
