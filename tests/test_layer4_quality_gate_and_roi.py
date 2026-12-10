"""Phase 1.2 & 1.4 tests: 5.1 JSON Schema, crop generation, 3-color quality gate, export blocking, and fast RapidOCR ROI."""

from pathlib import Path
from time import perf_counter

import pytest
from fastapi import HTTPException
from PIL import Image, ImageDraw

from app import config, main
from app.auth import CurrentUser
from app.job_store import JobRecord
from app.models import GdtDimensionHit, OcrOptions, PageArtifact, PipelineResult, ProcessingOptions
from app.region_ocr import recognize_region
from app.rules.confidence import compute_quality_gate, summarize_quality_gates
from app.schema.characteristic import build_standard_characteristics


def test_quality_gate_green_yellow_red_routing():
    native = compute_quality_gate(
        source_route="vector_pdf_shx_comment",
        ocr_score=1.0,
        syntax_score=1.0,
        rule_check_passed=True,
    )
    assert native.gate_status == "green"
    assert native.combined_confidence >= 0.90

    medium = compute_quality_gate(
        source_route="raster_rapidocr",
        ocr_score=0.72,
        syntax_score=0.80,
        rule_check_passed=True,
    )
    assert medium.gate_status == "yellow"

    conflict = compute_quality_gate(
        source_route="vector_pdf_text",
        ocr_score=1.0,
        syntax_score=1.0,
        rule_check_passed=False,
        validation_warnings=["tolerance_inverted"],
    )
    assert conflict.gate_status == "red"
    assert conflict.combined_confidence <= 0.45


def test_standard_characteristic_schema_generates_crop_and_iso_fields(monkeypatch, tmp_path):
    import app.schema.characteristic as schema_mod
    monkeypatch.setattr(schema_mod, "OUTPUT_DIR", tmp_path)

    img_path = tmp_path / "page-1.png"
    img = Image.new("RGB", (800, 600), "white")
    ImageDraw.Draw(img).rectangle((100, 100, 260, 140), outline="black", width=2)
    img.save(img_path)

    hits = [
        GdtDimensionHit(
            bubble_number=1,
            page=1,
            text="4X Ø20.00 +0.05/-0.02",
            category="diameter",
            nominal="20.00",
            upper="0.05",
            lower="-0.02",
            bbox=[100, 100, 260, 140],
            source_text="4X Ø20.00 +0.05/-0.02",
        ),
        GdtDimensionHit(
            bubble_number=2,
            page=1,
            text="Ø38 H12",
            category="diameter",
            nominal="38",
            bbox=[300, 100, 420, 140],
            source_text="Ø38 H12",
        ),
    ]
    std, enriched = build_standard_characteristics(
        hits,
        job_id="job51",
        page_images={1: img_path},
        source_route_by_page={1: "vector_pdf_shx_comment"},
        general_tolerance_standard="ISO 2768-mK",
    )
    assert len(std) == 2
    assert std[0]["source_route"] == "vector_pdf_shx_comment"
    assert std[0]["parsed"]["quantity"] == 4
    assert std[0]["parsed"]["nominal_str"] == "20.00"
    assert std[0]["parsed"]["decimals"] == 2
    assert std[0]["parsed"]["upper_limit"] == pytest.approx(20.05)
    assert std[0]["parsed"]["upper_limit_str"] == "20.05"
    assert std[0]["parsed"]["lower_limit"] == pytest.approx(19.98)
    assert std[0]["parsed"]["lower_limit_str"] == "19.98"
    assert std[0]["quality_gate"]["gate_status"] == "green"
    crop_rel = std[0]["geometry"]["crop_image_ref"]
    assert crop_rel == "crops/page0_char1.png"
    assert (tmp_path / "job51" / crop_rel).is_file()

    # ISO 286 H12 automatically populated
    assert std[1]["parsed"]["fit_code"] == "H12"
    assert std[1]["parsed"]["upper_limit"] == pytest.approx(38.25)
    assert enriched[1].upper == "0.25"


def test_formal_excel_export_blocks_unresolved_red_items(monkeypatch, tmp_path):
    user = CurrentUser(user_id="u1", openid="u1")
    red_hit = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="20 +0.01/+0.05",
        category="linear",
        nominal="20",
        upper="0.01",
        lower="0.05",
        bbox=[10, 10, 100, 40],
        source_text="20 +0.01/+0.05",
        properties={
            "quality_gate": {
                "gate_status": "red",
                "validation_warnings": ["tolerance_inverted"],
            },
            "review_state": {"status": "needs_review", "edited_by_user": False},
        },
    )
    record = JobRecord(
        job_id="redgate1",
        status="done",
        message="done",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id="u1",
        original_filename="part.pdf",
        result=PipelineResult(
            job_id="redgate1",
            original_filename="part.pdf",
            pages=1,
            options=ProcessingOptions(),
            page_artifacts=[
                PageArtifact(
                    page=1,
                    original_image_url="/p1.png",
                    ocr_image_url="/p1.png",
                    preprocessed=False,
                    width=800,
                    height=600,
                )
            ],
            ocr_items=[],
            dimensions=[],
            tolerances=[],
            gdt_dimensions=[red_hit],
            excel_path=str(tmp_path / "out.xlsx"),
            diagnostics={},
        ),
    )
    monkeypatch.setattr(main, "owned_job_or_404", lambda *a, **kw: record)
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)

    with pytest.raises(HTTPException) as exc:
        main.download_excel("redgate1", user=user, template="standard", expand_quantity=False, allow_unresolved_red=False)
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "unresolved_red_quality_gate"

    # Explicit bypass works
    resp = main.download_excel("redgate1", user=user, template="standard", expand_quantity=False, allow_unresolved_red=True)
    assert Path(resp.path).is_file()


def test_rapidocr_warm_roi_latency_under_budget(monkeypatch, tmp_path):
    import app.region_ocr as reg_mod
    page_path = tmp_path / "page-1.png"
    img = Image.new("RGB", (600, 300), "white")
    draw = ImageDraw.Draw(img)
    draw.text((80, 100), "25.00", fill="black")
    img.save(page_path)
    monkeypatch.setattr(reg_mod, "page_image_path", lambda *a, **kw: page_path)

    # First call warms ONNX session
    recognize_region("roi1", 1, [60, 80, 220, 150], OcrOptions(provider="rapidocr"), rotation_deg=0)

    # Second call measures steady-state Box+Balloon OCR latency
    t0 = perf_counter()
    _, _, rotations, diag = recognize_region(
        "roi1", 1, [60, 80, 220, 150], OcrOptions(provider="rapidocr"), rotation_deg=0
    )
    elapsed_ms = (perf_counter() - t0) * 1000.0
    assert rotations == [0]
    assert diag["ocr_provider"] == "rapidocr"
    assert elapsed_ms < 800.0  # well within interactive budget even on CI/CPU


def test_confidence_priors_hard_caps_and_threshold_calibration():
    from app.rules.confidence import calibrate_gate_thresholds, channel_prior_score

    # Spec §5.2 calibrated channel priors (not blindly 1.0)
    assert channel_prior_score("native_dxf_dimension", None) == pytest.approx(0.98)
    assert channel_prior_score("vector_pdf_text", None) == pytest.approx(0.95)
    assert channel_prior_score("vector_pdf_render_mode_3", None) == pytest.approx(0.90)
    assert channel_prior_score("vector_pdf_shx_comment_heuristic", None) == pytest.approx(0.80)

    # Hard caps: VLM-only, char-corrected, and SHX-heuristic never auto-pass as green
    vlm_only = compute_quality_gate(
        source_route="vlm_qwen3_vl_30b_a3b",
        ocr_score=0.99,
        syntax_score=1.0,
        rule_check_passed=True,
        vlm_only=True,
    )
    assert vlm_only.combined_confidence <= 0.85
    assert vlm_only.gate_status == "yellow"

    heuristic = compute_quality_gate(
        source_route="vector_pdf_shx_comment_heuristic",
        ocr_score=1.0,
        syntax_score=1.0,
        rule_check_passed=True,
    )
    assert heuristic.combined_confidence <= 0.85
    assert heuristic.gate_status == "yellow"

    corrected = compute_quality_gate(
        source_route="vector_pdf_text",
        ocr_score=1.0,
        syntax_score=1.0,
        rule_check_passed=True,
        char_corrected=True,
    )
    assert corrected.combined_confidence <= 0.85
    assert corrected.gate_status == "yellow"

    # Calibration sweep: 20 high-confidence all correct, 20 medium mostly correct (20% err), 10 low mostly wrong (80% err)
    outcomes = (
        [(0.96, True)] * 20
        + [(0.82, True)] * 16
        + [(0.82, False)] * 4
        + [(0.55, False)] * 8
        + [(0.55, True)] * 2
    )
    cal = calibrate_gate_thresholds(outcomes, target_green_precision=0.995, target_red_error_rate=0.50)
    assert cal["green_threshold"] == pytest.approx(0.96)
    assert cal["green_precision"] == pytest.approx(1.0)
    assert cal["green_coverage"] == pytest.approx(0.4)
    assert cal["red_threshold"] == pytest.approx(0.82)
    assert cal["red_error_rate"] >= 0.50


def test_as9102_zone_calculation_and_export_reference_location(tmp_path):
    import openpyxl
    from app.schema.characteristic import compute_drawing_zone
    from app.template_export import export_with_template

    # Landscape 1600x800 -> 4 rows (A-D) x 8 cols (1-8)
    assert compute_drawing_zone([10, 10, 90, 50], (1600, 800)) == "A1"
    assert compute_drawing_zone([1500, 700, 1580, 780], (1600, 800)) == "D8"
    assert compute_drawing_zone([420, 220, 480, 260], (1600, 800)) == "B3"

    hit = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="⌀20.00 ±0.05",
        category="diameter",
        nominal="20.00",
        upper="0.05",
        lower="-0.05",
        bbox=[420, 220, 480, 260],
        source_text="⌀20.00 ±0.05",
        properties={"zone": "B3", "source_route": "vector_pdf_text"},
    )
    out_xlsx = tmp_path / "as9102_zone.xlsx"
    export_with_template("as9102_form3", [hit], {"part_number": "PN-100"}, out_xlsx)
    wb = openpyxl.load_workbook(out_xlsx)
    ws = wb.active
    assert ws.cell(row=6, column=2).value == "Page 1, Zone B3"
