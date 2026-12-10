"""Export GD&T bubble annotations to a standard inspection template.

Two templates are supported:
* size_report -> 图纸名称_尺寸报告_YYYYMMDD.xlsx  (sheet: 尺寸检测报告, 17 cols)
* standard    -> 图纸名称_标准版_YYYYMMDD.xlsx   (sheet: 检测数据,     11 cols)

The legacy ``write_excel`` debug exporter remains available on
``/api/jobs/{job_id}/excel`` (no template parameter) so we can still
inspect raw pipeline output. The annotation-panel export button always
sends ``?template=standard|size_report`` and therefore uses this module.
"""

from __future__ import annotations

import re
import shutil
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.config import EXPORT_TEMPLATE_DIR
from app.models import GdtDimensionHit


# ---------------------------------------------------------------------------
# Template registry
# ---------------------------------------------------------------------------

TEMPLATES: dict[str, dict[str, str]] = {
    "size_report": {
        "label": "尺寸报告",
        "filename_token": "尺寸报告",
        "file": "图纸名称_尺寸报告_YYYYMMDD.xlsx",
    },
    "standard": {
        "label": "标准版",
        "filename_token": "标准版",
        "file": "图纸名称_标准版_YYYYMMDD.xlsx",
    },
    "as9102_form3": {
        "label": "AS9102 Form 3 (FAI)",
        "filename_token": "AS9102_Form3",
        "file": "",
    },
    "ppap": {
        "label": "PPAP Dimensional Results",
        "filename_token": "PPAP_Dimensional",
        "file": "",
    },
    "custom": {
        "label": "自定义模板",
        "filename_token": "Custom_Report",
        "file": "",
    },
}


# ---------------------------------------------------------------------------
# Category & gage Chinese labels (single source of truth, used by export)
# ---------------------------------------------------------------------------

CATEGORY_LABELS: dict[str, str] = {
    "linear": "线性尺寸",
    "linear_tolerance": "线性尺寸",
    "quantity_linear": "线性尺寸",
    "quantity_linear_tolerance": "线性尺寸",
    "ordinate": "线性尺寸",
    "reference_linear": "线性尺寸",
    "basic_dimension": "基本尺寸",
    "basic_linear": "基本尺寸",
    "basic_angle": "基本尺寸",
    "diameter": "直径",
    "diameter_tolerance": "直径",
    "quantity_diameter": "直径",
    "quantity_diameter_tolerance": "直径",
    "inferred_diameter": "直径",
    "radius": "半径",
    "radius_tolerance": "半径",
    "quantity_radius": "半径",
    "quantity_radius_tolerance": "半径",
    "fillet_radius": "半径",
    "reference_radius": "半径",
    "angle": "角度",
    "angle_tolerance": "角度",
    "reference_angle": "角度",
    "chamfer": "倒角",
    "chamfer_angle": "倒角",
    "chamfer_size_angle": "倒角",
    "thread": "螺纹",
    "internal_thread": "螺纹",
    "external_thread": "螺纹",
    "thread_depth": "螺纹",
    "hole": "孔特征",
    "blind_hole": "孔特征",
    "counterbore": "孔特征",
    "countersink": "孔特征",
    "slot": "孔特征",
    "taper": "锥度",
    "slope": "锥度",
    "cone_angle": "锥度",
    "position": "几何公差",
    "geometric_tolerance": "几何公差",
    "geometric_datum_chain": "几何公差",
    "flatness": "几何公差",
    "straightness": "几何公差",
    "circularity": "几何公差",
    "cylindricity": "几何公差",
    "perpendicularity": "几何公差",
    "parallelism": "几何公差",
    "inclination": "几何公差",
    "angularity": "几何公差",
    "symmetry": "几何公差",
    "concentricity": "几何公差",
    "concentricity_old": "几何公差",
    "circular_runout": "几何公差",
    "runout": "几何公差",
    "total_runout": "几何公差",
    "profile_line": "几何公差",
    "profile_surface": "几何公差",
    "profile": "几何公差",
    "roughness": "表面粗糙度",
    "roughness_rz": "表面粗糙度",
    "roughness_ry": "表面粗糙度",
    "surface_texture": "表面粗糙度",
    "fit": "配合公差",
    "hole_fit": "配合公差",
    "shaft_fit": "配合公差",
    "limit_dimension": "配合公差",
    "weld": "焊接符号",
    "fillet_weld": "焊接符号",
    "groove_weld": "焊接符号",
    "spot_weld": "焊接符号",
    "other": "工程标注",
    "note": "工程标注",
    "process_note": "工程标注",
    "inspection_note": "工程标注",
    "datum_note": "工程标注",
    "datum": "基准标注",
    "datum_target": "基准标注",
}


GAGE_LABELS: dict[str, str] = {
    "caliper": "卡尺",
    "micrometer": "千分尺",
    "height_gage": "高度规",
    "pin_gage": "针规/塞规",
    "thread_gage": "螺纹规",
    "roughness_tester": "粗糙度仪",
    "cmm": "CMM/三坐标",
    "visual": "目视/图纸确认",
    "protractor": "万能角度尺",
    "ruler": "钢直尺/卷尺",
    "feeler_gage": "塞尺",
    "radius_gage": "半径规",
    "depth_gage": "深度尺",
    "dial_indicator": "百分表/千分表",
}


# ---------------------------------------------------------------------------
# Filename helpers
# ---------------------------------------------------------------------------

def _safe_filename_stem(stem: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", stem or "", flags=re.UNICODE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().strip("._-")
    return cleaned[:80]


def build_export_filename(template_key: str, drawing_name: str, today: date | None = None) -> str:
    """Return the export filename: ``<drawing>_<variant>_YYYYMMDD.xlsx``."""
    if template_key not in TEMPLATES:
        raise ValueError(f"Unknown template: {template_key}")
    info = TEMPLATES[template_key]
    today = today or date.today()
    suffix = today.strftime("%Y%m%d")
    stem = _safe_filename_stem(drawing_name) or "drawing"
    return f"{stem}_{info['filename_token']}_{suffix}.xlsx"


def export_template_path(template_key: str) -> Path:
    info = TEMPLATES.get(template_key)
    if info is None:
        raise ValueError(f"Unknown template: {template_key}")
    path = EXPORT_TEMPLATE_DIR / info["file"]
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")
    return path


# ---------------------------------------------------------------------------
# Field-level rendering
# ---------------------------------------------------------------------------

def _format_number(value) -> str:
    if value is None or value == "":
        return ""
    text = str(value).strip()
    if not text:
        return ""
    return text


def _to_float(value) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text.replace(",", "."))
    except (TypeError, ValueError):
        return None


def category_label(category: str | None) -> str:
    if not category:
        return ""
    return CATEGORY_LABELS.get(category, category)


def gage_label(gage: str | None) -> str:
    if not gage:
        return ""
    return GAGE_LABELS.get(gage, gage)


def build_requirement_text(hit: GdtDimensionHit) -> str:
    """Build the inspector-facing requirement string for the Requirement column.

    Priority order:
    1. ``text`` (cleaned/normlized) — most compact
    2. ``source_text`` (raw OCR) — fallback if text is empty
    3. Reconstructed from nominal / upper / lower / gdt_symbol / datums
    """
    base = (hit.text or "").strip() or (hit.source_text or "").strip()
    if base:
        return base

    parts: list[str] = []
    if hit.gdt_symbol:
        parts.append(str(hit.gdt_symbol))
    nominal = _format_number(hit.nominal)
    if nominal:
        parts.append(nominal)
    if hit.datums:
        parts.append(f"基准 {hit.datums}")
    if hit.modifier:
        parts.append(str(hit.modifier))
    return " ".join(parts).strip()


def upper_lower_limit(hit: GdtDimensionHit) -> tuple[str, str]:
    """Compute upper / lower limit from nominal + deviation (size_report only)."""
    nominal = _to_float(hit.nominal)
    upper = _to_float(hit.upper)
    lower = _to_float(hit.lower)
    if nominal is None:
        return "", ""
    upper_limit = ""
    lower_limit = ""
    if upper is not None:
        upper_limit = _format_number(round(nominal + upper, 6))
    if lower is not None:
        lower_limit = _format_number(round(nominal + lower, 6))
    return upper_limit, lower_limit


# ---------------------------------------------------------------------------
# Header cell maps
# ---------------------------------------------------------------------------

# 标准模板 (检测数据 sheet)
STANDARD_HEADER_CELLS: dict[str, tuple[str, ...]] = {
    "drawing_number": ("C2",),
    "part_name": ("H2",),
    "revision": ("J2",),
}

# 数据行从 row 5 开始，列对应：A 气泡号, B 检验要求, C 尺寸类型, D 名义值,
# E 上偏差, F 下偏差, G 单位, H 实测值(留空), I 偏差(留空),
# J 判定结果(留空), K 备注(留空)
STANDARD_DATA_START_ROW = 5
STANDARD_DATA_COLUMNS: tuple[str | None, ...] = (
    "bubble_number",
    "requirement",
    "category_label",
    "nominal",
    "upper",
    "lower",
    "unit",
    None, None, None, "page_label",  # H 实测值, I 偏差, J 判定, K 备注
)


# 尺寸报告 (尺寸检测报告 sheet)
SIZE_REPORT_HEADER_CELLS: dict[str, tuple[str, ...]] = {
    "part_name": ("C2",),
    "drawing_number": ("H2",),
    "revision": ("P2",),
    "material": ("C3",),
    "order_number": ("H3",),
    "inspection_date": ("P3",),
    "inspector": ("C4",),
    "auditor": ("H4",),
    "audit_judgment": ("P4",),
}

# 数据行从 row 7 开始，列对应：A 气泡号, B 检验要求, C 尺寸类型, D 名义值,
# E 上偏差, F 下偏差, G 上极限值, H 下极限值, I 单位,
# J-N No.1-No.5(留空), O 工具, P 判定(留空), Q 备注(留空)
SIZE_REPORT_DATA_START_ROW = 7
SIZE_REPORT_DATA_COLUMNS: tuple[str | None, ...] = (
    "bubble_number",
    "requirement",
    "category_label",
    "nominal",
    "upper",
    "lower",
    "upper_limit",
    "lower_limit",
    "unit",
    None, None, None, None, None,  # J-N No.1..No.5
    "gage_label",
    None, "page_label",  # P 判定, Q 备注
)


# ---------------------------------------------------------------------------
# Row rendering
# ---------------------------------------------------------------------------

def _hit_row_values(
    hit: GdtDimensionHit,
    columns: tuple[str | None, ...],
    include_page: bool = False,
) -> list:
    requirement = build_requirement_text(hit)
    category = category_label(hit.category)
    gage = gage_label(hit.gage)
    upper_limit, lower_limit = upper_lower_limit(hit)

    values: list = []
    for col in columns:
        if col is None:
            values.append("")
        elif col == "bubble_number":
            bubble_text = str(hit.bubble_number) if hit.bubble_number is not None else ""
            values.append(bubble_text)
        elif col == "requirement":
            values.append(requirement)
        elif col == "category_label":
            values.append(category)
        elif col == "nominal":
            # Quantity is already shown in the Requirement column, so just
            # emit the base dimension value here.
            values.append(_format_number(hit.nominal))
        elif col == "upper":
            values.append(_format_number(hit.upper))
        elif col == "lower":
            values.append(_format_number(hit.lower))
        elif col == "unit":
            values.append(hit.unit or "mm")
        elif col == "gage_label":
            values.append(gage)
        elif col == "upper_limit":
            values.append(upper_limit)
        elif col == "lower_limit":
            values.append(lower_limit)
        elif col == "page_label":
            values.append(f"第 {hit.page} 页" if include_page else "")
        else:
            values.append("")
    return values


DASHED_BORDER = Border(
    left=Side(style="dashed", color="9AA5B1"),
    right=Side(style="dashed", color="9AA5B1"),
    top=Side(style="dashed", color="9AA5B1"),
    bottom=Side(style="dashed", color="9AA5B1"),
)


def _apply_dashed_border(ws, row: int, col: int) -> None:
    cell = ws.cell(row=row, column=col)
    existing = cell.border
    cell.border = Border(
        left=Side(style="dashed", color="9AA5B1") if existing.left.style else existing.left,
        right=Side(style="dashed", color="9AA5B1") if existing.right.style else existing.right,
        top=Side(style="dashed", color="9AA5B1") if existing.top.style else existing.top,
        bottom=Side(style="dashed", color="9AA5B1") if existing.bottom.style else existing.bottom,
    )


def _set_header(ws, cells: dict[str, tuple[str, ...]], metadata: dict[str, str]) -> None:
    for field, target_cells in cells.items():
        value = (metadata.get(field) or "").strip()
        if not value:
            continue
        for cell_ref in target_cells:
            ws[cell_ref] = value
            # Apply dashed border to the filled-in metadata value cell too.
            coord = ws[cell_ref].coordinate
            row = ws[cell_ref].row
            col = ws[cell_ref].column
            _apply_dashed_border(ws, row, col)


def _embed_crop_thumbnail(
    ws,
    row: int,
    col_index: int,
    hit: GdtDimensionHit,
    job_output_dir: Path | None,
) -> bool:
    """Embed the characteristic's crop_image_ref high-res PNG thumbnail directly in the Excel row."""
    if job_output_dir is None:
        return False
    crop_ref = (hit.properties or {}).get("crop_image_ref")
    if not crop_ref:
        return False
    crop_path = job_output_dir / str(crop_ref)
    if not crop_path.is_file():
        return False
    try:
        xl_img = XLImage(str(crop_path))
        max_w, max_h = 136.0, 42.0
        scale = min(max_w / max(1.0, float(xl_img.width)), max_h / max(1.0, float(xl_img.height)), 1.0)
        xl_img.width = max(16, int(round(xl_img.width * scale)))
        xl_img.height = max(12, int(round(xl_img.height * scale)))
        col_letter = get_column_letter(col_index)
        ws.add_image(xl_img, f"{col_letter}{row}")
        ws.row_dimensions[row].height = max(float(ws.row_dimensions[row].height or 20), 36.0)
        ws.column_dimensions[col_letter].width = max(float(ws.column_dimensions[col_letter].width or 14), 22.0)
        return True
    except Exception:
        return False


def _expand_hits_for_export(hits: list[GdtDimensionHit], expand_quantity: bool) -> list[tuple[str | None, GdtDimensionHit]]:
    sorted_hits = sorted(
        hits,
        key=lambda hit: (
            10**9 if hit.bubble_number is None else hit.bubble_number,
            hit.page,
        ),
    )
    rows: list[tuple[str | None, GdtDimensionHit]] = []
    for hit in sorted_hits:
        qty = int(hit.quantity or 1)
        if expand_quantity and qty > 1 and hit.bubble_number is not None:
            for sub_idx in range(1, qty + 1):
                rows.append((f"{hit.bubble_number}.{sub_idx}", hit))
        else:
            rows.append((None, hit))
    return rows


def _write_data_rows(
    ws,
    start_row: int,
    columns: tuple[str | None, ...],
    hits: list[GdtDimensionHit],
    *,
    expand_quantity: bool = False,
    embed_crops: bool = False,
    job_output_dir: Path | None = None,
) -> None:
    include_page = len({hit.page for hit in hits}) > 1
    expanded_rows = _expand_hits_for_export(hits, expand_quantity)
    snapshot_col = len(columns) + 1
    if embed_crops:
        hdr_cell = ws.cell(row=max(1, start_row - 1), column=snapshot_col, value="原图快照 / Snapshot")
        hdr_cell.font = Font(bold=True)
        hdr_cell.border = DASHED_BORDER

    for offset, (sub_label, hit) in enumerate(expanded_rows):
        row = start_row + offset
        values = _hit_row_values(hit, columns, include_page=include_page)
        if sub_label is not None and values:
            values[0] = sub_label
        for col_offset, value in enumerate(values, start=1):
            cell = ws.cell(row=row, column=col_offset, value=value)
            cell.border = DASHED_BORDER
        if embed_crops:
            ws.cell(row=row, column=snapshot_col, value="").border = DASHED_BORDER
            _embed_crop_thumbnail(ws, row, snapshot_col, hit, job_output_dir)


def _export_as9102_form3(
    hits: list[GdtDimensionHit],
    metadata: dict[str, str],
    output_path: Path,
    *,
    expand_quantity: bool = False,
    embed_crops: bool = False,
    job_output_dir: Path | None = None,
) -> Path:
    """Generate an AS9102 Rev C Form 3 First Article Inspection workbook."""
    wb = Workbook()
    ws = wb.active
    ws.title = "AS9102 Form 3"

    header_fill = PatternFill("solid", fgColor="1B365D")
    header_font = Font(color="FFFFFF", bold=True)
    sub_fill = PatternFill("solid", fgColor="E8EEF5")

    ws["A1"] = "AS9102 FORM 3 — CHARACTERISTIC ACCOUNTABILITY, VERIFICATION AND COMPATIBILITY EVALUATION"
    ws["A1"].font = Font(bold=True, size=12, color="1B365D")
    ws.merge_cells("A1:N1")

    meta_pairs = [
        ("A2", "1. Part Number", "B2", metadata.get("part_number") or metadata.get("drawing_number") or ""),
        ("D2", "2. Part Name", "E2", metadata.get("part_name") or ""),
        ("G2", "3. Serial Number", "H2", metadata.get("order_number") or ""),
        ("J2", "4. FAIR Identifier", "K2", metadata.get("document_number") or ""),
        ("A3", "Drawing Rev", "B3", metadata.get("revision") or ""),
        ("D3", "Material", "E3", metadata.get("material") or ""),
        ("G3", "Inspection Date", "H3", metadata.get("inspection_date") or str(date.today())),
        ("J3", "Inspector", "K3", metadata.get("inspector") or ""),
    ]
    for k_ref, k_lbl, v_ref, v_val in meta_pairs:
        ws[k_ref] = k_lbl
        ws[k_ref].fill = sub_fill
        ws[k_ref].font = Font(bold=True)
        ws[v_ref] = v_val

    headers = [
        "5. Char. No.",
        "6. Reference Location",
        "7. Characteristic Designator",
        "8. Requirement",
        "Nominal",
        "Upper Tol",
        "Lower Tol",
        "Upper Limit",
        "Lower Limit",
        "Unit",
        "9. Results",
        "10. Designed / Qualified Tooling",
        "11. Nonconformance No.",
        "14. Comments / Source Route",
    ]
    if embed_crops:
        headers.append("Drawing Crop Snapshot")

    header_row = 5
    for col_idx, title in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col_idx, value=title)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(col_idx)].width = max(13, min(28, len(title) + 3))

    for offset, (sub_label, hit) in enumerate(_expand_hits_for_export(hits, expand_quantity)):
        row = header_row + 1 + offset
        ul, ll = upper_lower_limit(hit)
        props = hit.properties or {}
        designator = "REF" if props.get("is_reference") else ("BASIC" if props.get("is_basic") else category_label(hit.category))
        gate_status = (props.get("quality_gate") or {}).get("gate_status") or ""
        source_route = props.get("source_route") or ""
        comment = f"{source_route} [{gate_status}]".strip() if (source_route or gate_status) else ""

        zone = str(props.get("zone") or "").strip()
        ref_loc = f"Page {hit.page}, Zone {zone}" if zone else f"Page {hit.page}"

        row_vals = [
            sub_label or str(hit.bubble_number or ""),
            ref_loc,
            designator,
            build_requirement_text(hit),
            _format_number(hit.nominal),
            _format_number(hit.upper),
            _format_number(hit.lower),
            ul,
            ll,
            hit.unit or "mm",
            "",
            gage_label(hit.gage),
            "",
            comment,
        ]
        if embed_crops:
            row_vals.append("")
        for col_idx, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.border = DASHED_BORDER
        if embed_crops:
            _embed_crop_thumbnail(ws, row, len(headers), hit, job_output_dir)

    ws.freeze_panes = "A6"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def _export_ppap(
    hits: list[GdtDimensionHit],
    metadata: dict[str, str],
    output_path: Path,
    *,
    expand_quantity: bool = False,
    embed_crops: bool = False,
    job_output_dir: Path | None = None,
) -> Path:
    """Generate an AIAG PPAP Dimensional Results workbook."""
    wb = Workbook()
    ws = wb.active
    ws.title = "PPAP Dimensional Results"

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)
    ws["A1"] = "PPAP — DIMENSIONAL RESULTS"
    ws["A1"].font = Font(bold=True, size=12, color="1F4E78")
    ws.merge_cells("A1:P1")

    ws["A2"], ws["B2"] = "Part Number", metadata.get("part_number") or metadata.get("drawing_number") or ""
    ws["D2"], ws["E2"] = "Part Name", metadata.get("part_name") or ""
    ws["G2"], ws["H2"] = "Drawing Rev", metadata.get("revision") or ""
    ws["J2"], ws["K2"] = "Inspection Date", metadata.get("inspection_date") or str(date.today())

    headers = [
        "Item / Balloon",
        "Dimension / Specification",
        "Category",
        "Nominal",
        "Upper Tol",
        "Lower Tol",
        "USL",
        "LSL",
        "Unit",
        "Sample 1",
        "Sample 2",
        "Sample 3",
        "Sample 4",
        "Sample 5",
        "OK / NOT OK",
        "Gage / Method",
    ]
    if embed_crops:
        headers.append("Drawing Crop Snapshot")

    header_row = 4
    for col_idx, title in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col_idx, value=title)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = max(12, min(26, len(title) + 3))

    for offset, (sub_label, hit) in enumerate(_expand_hits_for_export(hits, expand_quantity)):
        row = header_row + 1 + offset
        ul, ll = upper_lower_limit(hit)
        row_vals = [
            sub_label or str(hit.bubble_number or ""),
            build_requirement_text(hit),
            category_label(hit.category),
            _format_number(hit.nominal),
            _format_number(hit.upper),
            _format_number(hit.lower),
            ul,
            ll,
            hit.unit or "mm",
            "", "", "", "", "",
            "",
            gage_label(hit.gage),
        ]
        if embed_crops:
            row_vals.append("")
        for col_idx, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.border = DASHED_BORDER
        if embed_crops:
            _embed_crop_thumbnail(ws, row, len(headers), hit, job_output_dir)

    ws.freeze_panes = "A5"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def _export_custom_columns(
    hits: list[GdtDimensionHit],
    metadata: dict[str, str],
    output_path: Path,
    *,
    custom_columns: list[dict[str, str]],
    expand_quantity: bool = False,
    embed_crops: bool = False,
    job_output_dir: Path | None = None,
) -> Path:
    """Export using a user-defined list of {'field': ..., 'label': ...} column specs."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Custom Inspection Sheet"
    cols = custom_columns or [
        {"field": "bubble_number", "label": "Bubble"},
        {"field": "requirement", "label": "Requirement"},
        {"field": "nominal", "label": "Nominal"},
        {"field": "upper", "label": "Upper Tol"},
        {"field": "lower", "label": "Lower Tol"},
        {"field": "upper_limit", "label": "Upper Limit"},
        {"field": "lower_limit", "label": "Lower Limit"},
        {"field": "unit", "label": "Unit"},
    ]
    col_fields = tuple(c.get("field") for c in cols)
    for col_idx, c in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=col_idx, value=c.get("label") or c.get("field") or "")
        cell.font = Font(bold=True)
        cell.border = DASHED_BORDER
    _write_data_rows(
        ws,
        2,
        col_fields,
        hits,
        expand_quantity=expand_quantity,
        embed_crops=embed_crops,
        job_output_dir=job_output_dir,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def export_with_template(
    template_key: str,
    hits: list[GdtDimensionHit],
    metadata: dict[str, str] | None,
    output_path: Path,
    *,
    expand_quantity: bool = False,
    embed_crops: bool = False,
    job_output_dir: Path | None = None,
    custom_columns: list[dict[str, str]] | None = None,
) -> Path:
    """Render the chosen template with bubble hits + metadata; return ``output_path``."""
    metadata = metadata or {}
    if template_key == "as9102_form3":
        return _export_as9102_form3(
            hits,
            metadata,
            output_path,
            expand_quantity=expand_quantity,
            embed_crops=embed_crops,
            job_output_dir=job_output_dir,
        )
    if template_key == "ppap":
        return _export_ppap(
            hits,
            metadata,
            output_path,
            expand_quantity=expand_quantity,
            embed_crops=embed_crops,
            job_output_dir=job_output_dir,
        )
    if template_key == "custom":
        return _export_custom_columns(
            hits,
            metadata,
            output_path,
            custom_columns=custom_columns or [],
            expand_quantity=expand_quantity,
            embed_crops=embed_crops,
            job_output_dir=job_output_dir,
        )

    template_path = export_template_path(template_key)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template_path, output_path)
    wb = load_workbook(output_path)

    if template_key == "size_report":
        ws = wb["尺寸检测报告"]
        _set_header(ws, SIZE_REPORT_HEADER_CELLS, metadata)
        _write_data_rows(
            ws,
            SIZE_REPORT_DATA_START_ROW,
            SIZE_REPORT_DATA_COLUMNS,
            hits,
            expand_quantity=expand_quantity,
            embed_crops=embed_crops,
            job_output_dir=job_output_dir,
        )
    elif template_key == "standard":
        ws = wb["检测数据"]
        _set_header(ws, STANDARD_HEADER_CELLS, metadata)
        _write_data_rows(
            ws,
            STANDARD_DATA_START_ROW,
            STANDARD_DATA_COLUMNS,
            hits,
            expand_quantity=expand_quantity,
            embed_crops=embed_crops,
            job_output_dir=job_output_dir,
        )
    else:
        raise ValueError(f"Unknown template: {template_key}")

    wb.save(output_path)
    return output_path


def available_templates() -> list[str]:
    result = []
    for key, info in TEMPLATES.items():
        if not info["file"] or (EXPORT_TEMPLATE_DIR / info["file"]).exists():
            result.append(key)
    return result


# ---------------------------------------------------------------------------
# Phase 3: ECN Revision Diff Report & Batch Summary Exporters
# ---------------------------------------------------------------------------

ECN_TAG_META: dict[str, tuple[str, str]] = {
    "unchanged": ("未变更 (继承)", "FFFFFF"),
    "modified": ("已修改 (保号改值)", "FFF3CD"),
    "added": ("新增项 (顺延编号)", "D4EDDA"),
    "deleted": ("已删除", "F8D7DA"),
}


def export_ecn_diff_excel(
    diff_result,
    output_path: Path,
    *,
    new_filename: str = "",
    old_filename: str = "",
    new_job_id: str = "",
    old_job_id: str = "",
) -> Path:
    """Export Layer 5 ECN drawing revision comparison results as a 3-color Excel report."""
    wb = Workbook()
    ws = wb.active
    ws.title = "ECN差异对比报告"

    summary = diff_result.summary
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)

    ws["A1"] = "ECN 工程图纸版本差异对比报告 (Revision Diff & Balloon Inheritance)"
    ws["A1"].font = Font(bold=True, size=13, color="1F4E78")
    ws.merge_cells("A1:K1")

    ws["A2"], ws["B2"] = "新版图纸", new_filename or new_job_id
    ws["D2"], ws["E2"] = "旧版图纸", old_filename or old_job_id
    ws["G2"], ws["H2"] = "删除气泡策略", "保留空号 (keep_gap)" if summary.deleted_policy == "keep_gap" else "后续重排 (renumber)"
    ws["J2"], ws["K2"] = "导出日期", str(date.today())

    ws["A3"], ws["B3"] = "未变更继承", summary.unchanged
    ws["C3"], ws["D3"] = "黄色修改", summary.modified
    ws["E3"], ws["F3"] = "绿色新增", summary.added
    ws["G3"], ws["H3"] = "红色删除", summary.deleted
    ws["I3"], ws["J3"] = "视觉空间配准", "已启用 (ORB Homography)" if summary.homography_used else "坐标直比"

    headers = [
        "气泡号",
        "变更状态",
        "页码/分区",
        "尺寸类别",
        "旧版要求",
        "新版要求",
        "名义值",
        "上偏差",
        "下偏差",
        "建议量具",
        "复核状态",
    ]
    header_row = 5
    col_widths = [10, 18, 14, 14, 24, 24, 12, 11, 11, 14, 14]
    for col_idx, (title, width) in enumerate(zip(headers, col_widths), start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=title)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    combined: list[tuple[str, dict]] = []
    for item in diff_result.updated_characteristics:
        tag = str((item.get("review_state") or {}).get("revision_diff_tag") or "unchanged")
        combined.append((tag, item))
    for item in diff_result.deleted_characteristics:
        combined.append(("deleted", item))

    def _sort_key(pair: tuple[str, dict]) -> tuple[int, int, str]:
        tag, item = pair
        priority = {"modified": 0, "added": 1, "deleted": 2, "unchanged": 3}.get(tag, 4)
        bnum = str(item.get("balloon_number") or "")
        try:
            num = int(bnum.split(".")[0])
        except ValueError:
            num = 10**6
        return (priority, num, bnum)

    combined.sort(key=_sort_key)

    for offset, (tag, item) in enumerate(combined):
        row = header_row + 1 + offset
        label, fill_hex = ECN_TAG_META.get(tag, (tag, "FFFFFF"))
        row_fill = PatternFill("solid", fgColor=fill_hex) if fill_hex != "FFFFFF" else None
        parsed = item.get("parsed") or {}
        geom = item.get("geometry") or {}
        page_num = int(item.get("page_index") or 0) + 1
        zone = str(geom.get("zone") or "").strip()
        loc = f"P{page_num} / {zone}" if zone else f"P{page_num}"

        raw_text = str(item.get("raw_text") or "")
        if tag == "deleted":
            old_text, new_text = raw_text, "（已删除）"
        elif tag == "modified":
            old_text, new_text = str(item.get("revision_previous_text") or ""), raw_text
        elif tag == "added":
            old_text, new_text = "（无）", raw_text
        else:
            old_text, new_text = raw_text, raw_text

        review_status = str((item.get("review_state") or {}).get("status") or "needs_review")
        row_vals = [
            str(item.get("balloon_number") or ""),
            label,
            loc,
            category_label(item.get("category")),
            old_text,
            new_text,
            _format_number(parsed.get("nominal")),
            _format_number(parsed.get("upper_tol")),
            _format_number(parsed.get("lower_tol")),
            gage_label(item.get("gage")),
            review_status,
        ]
        for col_idx, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.border = DASHED_BORDER
            if row_fill is not None:
                cell.fill = row_fill

    ws.freeze_panes = "A6"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def export_batch_summary_excel(
    batch_name: str,
    rows: list[dict],
    output_path: Path,
) -> Path:
    """Export a batch-level summary Excel workbook bundled inside batch ZIP exports."""
    wb = Workbook()
    ws = wb.active
    ws.title = "批量识别汇总"

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)

    ws["A1"] = f"批量图纸识别汇总报告 — {batch_name}"
    ws["A1"].font = Font(bold=True, size=13, color="1F4E78")
    ws.merge_cells("A1:L1")
    ws["A2"], ws["B2"] = "导出日期", str(date.today())
    ws["D2"], ws["E2"] = "图纸总数", len(rows)

    headers = [
        "序号",
        "原始文件名",
        "Job ID",
        "任务状态",
        "识别项数",
        "绿灯",
        "黄灯",
        "红灯",
        "图号/零件号",
        "材质",
        "打包文件",
        "备注",
    ]
    col_widths = [8, 28, 16, 12, 10, 8, 8, 8, 18, 16, 28, 30]
    header_row = 4
    for col_idx, (title, width) in enumerate(zip(headers, col_widths), start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=title)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    for idx, item in enumerate(rows, start=1):
        row = header_row + idx
        vals = [
            idx,
            str(item.get("original_filename") or ""),
            str(item.get("job_id") or "")[:12],
            str(item.get("status") or ""),
            int(item.get("dimension_count") or 0),
            int(item.get("green") or 0),
            int(item.get("yellow") or 0),
            int(item.get("red") or 0),
            str(item.get("part_number") or ""),
            str(item.get("material") or ""),
            str(item.get("exported_file") or ""),
            str(item.get("note") or ""),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.border = DASHED_BORDER

    ws.freeze_panes = "A5"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
