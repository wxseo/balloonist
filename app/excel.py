import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.characteristics import characteristics_from_gdt
from app.models import PipelineResult


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True)


def write_excel(result: PipelineResult, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    inspection_items = result.characteristics or characteristics_from_gdt(result.gdt_dimensions)
    note_items = [item for item in inspection_items if item.type == "note"]
    dimension_items = [item for item in inspection_items if item.type == "dimension"]

    summary = workbook.active
    summary.title = "Summary"
    summary.append(["字段", "值"])
    summary.append(["Job ID", result.job_id])
    summary.append(["文件名", result.original_filename])
    summary.append(["页数", result.pages])
    summary.append(["OCR文本数", len(result.ocr_items)])
    summary.append(["尺寸数", len(result.dimensions)])
    summary.append(["公差数", len(result.tolerances)])
    summary.append(["GD&T尺寸数", len(result.gdt_dimensions)])
    summary.append(["标准工程特征数", len(result.characteristics)])
    summary.append(["统一检查项数", len(inspection_items)])
    summary.append(["尺寸检查项数", len(dimension_items)])
    summary.append(["技术要求数", len(note_items)])
    summary.append(["GD&T候选数", len(result.gdt_candidates)])
    summary.append(["OCR语言", result.options.ocr.lang])
    summary.append(["OCR版本", result.options.ocr.ocr_version])
    summary.append(["设备", result.options.ocr.device])
    summary.append(["预处理", "yes" if result.options.preprocess.enabled else "no"])
    summary.append(["预处理放大", result.options.preprocess.scale])
    summary.append(["导出说明", "GD&T Dimensions 使用当前最终标注状态；手工新增/编辑会体现在 Source 列。"])

    characteristics = workbook.create_sheet("Characteristics")
    characteristics.append(
        [
            "Bubble", "Page", "Type", "Raw Text", "Normalized Text", "Nominal", "Upper", "Lower",
            "Unit", "Orientation", "Confidence", "Detector Confidence", "OCR Confidence", "Review Status",
            "Model Version", "Source", "BBox", "Polygon",
            "Item Type",
        ]
    )
    for item in result.characteristics:
        characteristics.append(
            [
                item.bubble_number,
                item.page,
                item.subtype,
                item.raw_text,
                item.normalized_text,
                item.nominal,
                item.upper,
                item.lower,
                item.unit,
                item.orientation,
                item.confidence,
                item.detector_confidence,
                item.ocr_confidence,
                item.review_status,
                item.model_version,
                item.source,
                format_bbox(item.bbox),
                json.dumps(item.polygon, ensure_ascii=False),
                item.type,
            ]
        )

    dimensions = workbook.create_sheet("Dimensions")
    dimensions.append(["Page", "Text", "Value", "Unit", "BBox", "Source Text"])
    for hit in result.dimensions:
        dimensions.append([hit.page, hit.text, hit.value, hit.unit, format_bbox(hit.bbox), hit.source_text])

    tolerances = workbook.create_sheet("Tolerances")
    tolerances.append(["Page", "Text", "Kind", "Nominal", "Upper", "Lower", "BBox", "Source Text"])
    for hit in result.tolerances:
        tolerances.append(
            [hit.page, hit.text, hit.kind, hit.nominal, hit.upper, hit.lower, format_bbox(hit.bbox), hit.source_text]
        )

    gdt = workbook.create_sheet("GD&T Dimensions")
    gdt.append(["Bubble", "Page", "Text", "Category", "Annotation Type", "Gage", "Nominal", "Upper", "Lower", "Unit", "GD&T Symbol", "Datums", "Modifier", "Properties", "BBox", "Source Text", "Source"])
    for hit in result.gdt_dimensions:
        gdt.append(
            [
                hit.bubble_number,
                hit.page,
                hit.text,
                hit.category,
                hit.annotation_type,
                hit.gage,
                hit.nominal,
                hit.upper,
                hit.lower,
                hit.unit,
                hit.gdt_symbol,
                hit.datums,
                hit.modifier,
                format_properties(hit.properties),
                format_bbox(hit.bbox),
                hit.source_text,
                annotation_source(hit),
            ]
        )

    inspection = workbook.create_sheet("Inspection Items")
    inspection.append(
        [
            "Bubble", "Page", "Item Type", "Subtype", "Text", "Nominal", "Upper", "Lower",
            "Unit", "Review Status", "Confidence", "Source", "BBox",
        ]
    )
    for item in inspection_items:
        inspection.append(
            [
                item.bubble_number,
                item.page,
                item.type,
                item.subtype,
                item.raw_text or item.normalized_text,
                item.nominal,
                item.upper,
                item.lower,
                item.unit,
                item.review_status,
                item.confidence,
                item.source,
                format_bbox(item.bbox),
            ]
        )

    technical_requirements = workbook.create_sheet("Technical Requirements")
    technical_requirements.append(
        ["Bubble", "Page", "Requirement Type", "Text", "Review Status", "Confidence", "Source", "BBox"]
    )
    for item in note_items:
        technical_requirements.append(
            [
                item.bubble_number,
                item.page,
                item.subtype,
                item.raw_text or item.normalized_text,
                item.review_status,
                item.confidence,
                item.source,
                format_bbox(item.bbox),
            ]
        )

    candidates = workbook.create_sheet("GD&T Candidates")
    candidates.append(["Status", "Score", "Page", "Text", "Category", "Annotation Type", "Gage", "Reasons", "Nominal", "Upper", "Lower", "Unit", "GD&T Symbol", "Datums", "Modifier", "BBox", "Source Text"])
    for candidate in result.gdt_candidates:
        candidates.append(
            [
                candidate.status,
                candidate.score,
                candidate.page,
                candidate.text,
                candidate.category,
                candidate.annotation_type,
                candidate.gage,
                "; ".join(candidate.reasons),
                candidate.nominal,
                candidate.upper,
                candidate.lower,
                candidate.unit,
                candidate.gdt_symbol,
                candidate.datums,
                candidate.modifier,
                format_bbox(candidate.bbox),
                candidate.source_text,
            ]
        )

    ocr = workbook.create_sheet("OCR Raw")
    ocr.append(["Page", "Block", "Text", "Confidence", "BBox"])
    for item in result.ocr_items:
        ocr.append([item.page, item.block, item.text, item.confidence, format_bbox(item.bbox)])

    readme = workbook.create_sheet("README")
    readme.append(["Sheet", "How it is generated", "Relationship"])
    readme.append(["Summary", "Pipeline metadata and counts.", "Overview of this export."])
    readme.append(["Dimensions", "Regex/rule extraction from OCR Raw text.", "Raw numeric dimensions before GD&T candidate scoring."])
    readme.append(["Tolerances", "Tolerance-specific parsing from OCR Raw text.", "Feeds tolerance understanding but is not the final bubble list."])
    readme.append(["GD&T Candidates", "Rule-scored candidates derived from OCR Raw.", "Candidate pool used to select initial bubble annotations."])
    readme.append(["GD&T Dimensions", "Final selected annotations, including saved manual edits.", "Compatibility list retained for existing consumers."])
    readme.append(["Inspection Items", "Dimensions and notes from the unified characteristic model.", "Authoritative unified bubble list."])
    readme.append(["Technical Requirements", "Notes filtered from Inspection Items.", "Convenience view; not a separate source of truth."])
    readme.append(["Characteristics", "Model/legacy unified structured results.", "Rows marked needs_review require human confirmation."])
    readme.append(["OCR Raw", "Direct text boxes returned by the OCR provider.", "Lowest-level OCR evidence; does not contain final categories by itself."])

    for sheet in workbook.worksheets:
        style_sheet(sheet)

    workbook.save(path)
    return path


def style_sheet(sheet) -> None:
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for column_cells in sheet.columns:
        length = max(len(str(cell.value or "")) for cell in column_cells)
        sheet.column_dimensions[get_column_letter(column_cells[0].column)].width = min(max(length + 2, 10), 60)

    sheet.freeze_panes = "A2"


def format_bbox(bbox: list[float]) -> str:
    return ",".join(f"{value:.1f}" for value in bbox)


def format_properties(properties: dict) -> str:
    if not properties:
        return ""
    return json.dumps(properties, ensure_ascii=False, sort_keys=True)


def annotation_source(hit) -> str:
    if getattr(hit, "manual", False):
        return "manual"
    if hit.text != hit.source_text:
        return "edited"
    return "auto"
