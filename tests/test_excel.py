from pathlib import Path

from openpyxl import load_workbook

from app.excel import write_excel
from app.main import excel_download_filename
from app.models import Characteristic, GdtDimensionHit, OcrOptions, PipelineResult, ProcessingOptions


def test_write_excel_includes_final_annotation_source_and_readme(tmp_path: Path) -> None:
    output = tmp_path / "drawing_ocr.xlsx"
    result = PipelineResult(
        job_id="job123",
        original_filename="drawing.png",
        pages=1,
        options=ProcessingOptions(ocr=OcrOptions()),
        page_artifacts=[],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[
            GdtDimensionHit(
                bubble_number=1,
                page=1,
                text="18.30",
                category="linear",
                bbox=[1, 2, 3, 4],
                source_text="18.3",
                manual=True,
                properties={"fit_type": "hole-shaft", "shaft_tolerance_grade": "h7"},
            )
        ],
        characteristics=[
            Characteristic(
                id="char-1",
                bubble_number=1,
                page=1,
                subtype="linear",
                raw_text="18.3",
                normalized_text="18.30",
                nominal="18.30",
                bbox=[1, 2, 3, 4],
                polygon=[[1, 2], [3, 2], [3, 4], [1, 4]],
                confidence=0.62,
                model_version="pilot-v1",
                review_status=None,
            )
        ],
        gdt_candidates=[],
        excel_path=str(output),
    )

    write_excel(result, output)

    workbook = load_workbook(output)
    assert "README" in workbook.sheetnames
    gdt = workbook["GD&T Dimensions"]
    assert [cell.value for cell in gdt[1]][-1] == "Source"
    assert gdt["N1"].value == "Properties"
    assert gdt["N2"].value == '{"fit_type": "hole-shaft", "shaft_tolerance_grade": "h7"}'
    assert gdt["Q2"].value == "manual"
    characteristics = workbook["Characteristics"]
    assert characteristics["K2"].value == 0.62
    assert characteristics["N2"].value is None
    assert characteristics["O2"].value == "pilot-v1"
    # The yellow highlight on needs-review rows has been removed; default fill is unset.
    assert characteristics["A2"].fill.fgColor.rgb in (None, "00000000", "FFFFFFFF")
    readme = workbook["README"]
    assert readme["A6"].value == "GD&T Dimensions"


def test_excel_download_filename_uses_original_drawing_name() -> None:
    assert excel_download_filename("drawing3.png", "abc123") == "drawing_ocr_drawing3.xlsx"


def test_excel_adds_unified_and_technical_requirement_sheets(tmp_path: Path) -> None:
    output = tmp_path / "drawing_ocr.xlsx"
    note = Characteristic(
        id="note-1",
        bubble_number=2,
        page=1,
        type="note",
        subtype="inspection_note",
        raw_text="2. CHECK DATUM A",
        normalized_text="2. CHECK DATUM A",
        bbox=[10, 20, 120, 40],
        polygon=[[10, 20], [120, 20], [120, 40], [10, 40]],
        confidence=0.9,
        model_version="eng-drawing-ukrvj/2",
    )
    result = PipelineResult(
        job_id="job-notes",
        original_filename="drawing.png",
        pages=1,
        options=ProcessingOptions(ocr=OcrOptions()),
        page_artifacts=[],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[],
        characteristics=[note],
        gdt_candidates=[],
        excel_path=str(output),
    )

    write_excel(result, output)
    workbook = load_workbook(output)

    assert "Inspection Items" in workbook.sheetnames
    assert "Technical Requirements" in workbook.sheetnames
    assert workbook["Inspection Items"]["C2"].value == "note"
    assert workbook["Technical Requirements"]["D2"].value == "2. CHECK DATUM A"


def test_excel_download_filename_sanitizes_name_and_falls_back_to_job_id() -> None:
    assert excel_download_filename("客户 图纸 #1.pdf", "abc123") == "drawing_ocr_客户_图纸_1.xlsx"
    assert excel_download_filename("", "abc123") == "drawing_ocr_abc123.xlsx"
