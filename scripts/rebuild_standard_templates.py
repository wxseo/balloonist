"""Rebuild the two inspection-sheet templates that live under docs/standard/.

This recreates files based on the structure captured by
``scripts/inspect_templates.py`` earlier in this session (sheet names,
merged ranges, column widths, row heights, header text). The originals
disappeared from the working tree, which caused /api/jobs/.../excel to
fail with HTTP 500. Run this once to put the templates back.

Layout reference (captured from the originals):
  standard / 标准版     -> sheet "检测数据"   (11 cols, rows 1-4 + data)
  size_report / 尺寸报告 -> sheet "尺寸检测报告" (17 cols, rows 1-6 + data)
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


EXPORT_DIR = Path("docs/templates")
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Common styling primitives
# ---------------------------------------------------------------------------

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=18, color="1F4E78")
LABEL_FONT = Font(bold=True, size=11)
CELL_FONT = Font(size=11)
THIN = Side(style="dashed", color="9AA5B1")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)


def _style_header(cell) -> None:
    cell.fill = HEADER_FILL
    cell.font = HEADER_FONT
    cell.alignment = CENTER
    cell.border = BORDER


def _style_label(cell) -> None:
    cell.font = LABEL_FONT
    cell.alignment = LEFT
    cell.border = BORDER


def _style_value(cell) -> None:
    cell.font = CELL_FONT
    cell.alignment = LEFT
    cell.border = BORDER


def _style_title(cell) -> None:
    cell.font = TITLE_FONT
    cell.alignment = CENTER


# ---------------------------------------------------------------------------
# Template 1: 检测数据 (标准版 / Dimensional Inspection Sheet) — 11 cols
# ---------------------------------------------------------------------------

STANDARD_HEADERS = (
    "气泡号\nBubble No.",
    "检验要求\nRequirement",
    "尺寸类型\nType",
    "名义值\nNominal",
    "上偏差\nUpper Dev.",
    "下偏差\nLower Dev.",
    "单位\nUnit",
    "实测值\nMeasured",
    "偏差\nDev.",
    "判定结果\nJudgment",
    "备注\nRemark",
)
STANDARD_COL_WIDTHS = {"A": 10, "B": 22, "C": 15, "D": 12, "E": 10, "F": 10,
                       "G": 8, "H": 12, "I": 10, "J": 12, "K": 20}


def build_standard_template(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "检测数据"

    # Row 1 — title + 受控文件
    ws["E1"] = "尺寸检测表 (标准型)\n(Dimensional Inspection Sheet)"
    ws["H1"] = "受控文件\nQD-QC-001"
    ws.merge_cells("A1:D1")
    ws.merge_cells("E1:G1")
    ws.merge_cells("H1:K1")
    _style_title(ws["E1"])
    _style_title(ws["H1"])
    ws["A1"].alignment = CENTER
    ws.row_dimensions[1].height = 80

    # Row 2 — drawing number, part name, revision
    ws["A2"] = "图纸编号\nDrawing No.:"
    ws["F2"] = "零件名称\nPart Name:"
    ws["J2"] = "版本\nRev:"
    ws.merge_cells("A2:B2")
    ws.merge_cells("C2:E2")
    ws.merge_cells("F2:G2")
    ws.merge_cells("H2:I2")
    for ref in ("A2", "F2", "J2"):
        _style_label(ws[ref])
    for ref in ("C2", "H2"):
        _style_value(ws[ref])
    ws.row_dimensions[2].height = 55

    # Row 3 — separator
    ws.row_dimensions[3].height = 10

    # Row 4 — column headers
    for idx, header in enumerate(STANDARD_HEADERS, start=1):
        cell = ws.cell(row=4, column=idx, value=header)
        _style_header(cell)
    ws.row_dimensions[4].height = 45

    # Column widths
    for col, width in STANDARD_COL_WIDTHS.items():
        ws.column_dimensions[col].width = width

    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"
    wb.save(path)


# ---------------------------------------------------------------------------
# Template 2: 尺寸检测报告 (Dimensional Inspection Report) — 17 cols
# ---------------------------------------------------------------------------

SIZE_REPORT_HEADERS = (
    "气泡号\nBubble No.",
    "检验要求\nRequirement",
    "尺寸类型\nType",
    "名义值\nNominal",
    "上偏差\nUpper Dev.",
    "下偏差\nLower Dev.",
    "上极限值\nUpper Limit",
    "下极限值\nLower Limit",
    "单位\nUnit",
    "No.1", "No.2", "No.3", "No.4", "No.5",
    "工具\nInstrument",
    "判定\nJudgment",
    "备注\nRemark",
)
SIZE_REPORT_COL_WIDTHS = {
    "A": 10, "B": 22, "C": 15, "D": 12, "E": 10, "F": 10,
    "G": 12, "H": 12, "I": 8, "J": 10, "K": 10, "L": 10, "M": 10, "N": 10,
    "O": 15, "P": 12, "Q": 20,
}


def build_size_report_template(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "尺寸检测报告"

    # Row 1 — title + 受控文件
    ws["E1"] = "尺寸检测报告\n(Dimensional Inspection Report)"
    ws["N1"] = "受控文件\nQD-QC-001"
    ws.merge_cells("A1:D1")
    ws.merge_cells("E1:M1")
    ws.merge_cells("N1:Q1")
    _style_title(ws["E1"])
    _style_title(ws["N1"])
    ws["A1"].alignment = CENTER
    ws.row_dimensions[1].height = 80

    # Row 2 — part name, drawing number, revision
    ws["A2"] = "零件名称\nPart Name:"
    ws["F2"] = "图纸编号\nDrawing No.:"
    ws["P2"] = "版本\nRev:"
    ws.merge_cells("A2:B2")
    ws.merge_cells("C2:E2")
    ws.merge_cells("F2:G2")
    ws.merge_cells("H2:O2")
    for ref in ("A2", "F2", "P2"):
        _style_label(ws[ref])
    for ref in ("C2", "H2"):
        _style_value(ws[ref])
    ws.row_dimensions[2].height = 55

    # Row 3 — material, order number, inspection date
    ws["A3"] = "物料材质\nMaterial:"
    ws["F3"] = "订单编号\nOrder No.:"
    ws["P3"] = "检验日期\nDate:"
    ws.merge_cells("A3:B3")
    ws.merge_cells("C3:E3")
    ws.merge_cells("F3:G3")
    ws.merge_cells("H3:O3")
    for ref in ("A3", "F3", "P3"):
        _style_label(ws[ref])
    for ref in ("C3", "H3"):
        _style_value(ws[ref])
    ws.row_dimensions[3].height = 55

    # Row 4 — inspector, auditor, judgment
    ws["A4"] = "检验员\nInspector:"
    ws["F4"] = "审核员\nAuditor:"
    ws["P4"] = "审核结果\nJudgment:"
    ws.merge_cells("A4:B4")
    ws.merge_cells("C4:E4")
    ws.merge_cells("F4:G4")
    ws.merge_cells("H4:O4")
    for ref in ("A4", "F4", "P4"):
        _style_label(ws[ref])
    for ref in ("C4", "H4"):
        _style_value(ws[ref])
    ws.row_dimensions[4].height = 55

    # Row 5 — separator
    ws.row_dimensions[5].height = 10

    # Row 6 — column headers
    for idx, header in enumerate(SIZE_REPORT_HEADERS, start=1):
        cell = ws.cell(row=6, column=idx, value=header)
        _style_header(cell)
    ws.row_dimensions[6].height = 45

    # Column widths
    for col, width in SIZE_REPORT_COL_WIDTHS.items():
        ws.column_dimensions[col].width = width

    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A7"
    wb.save(path)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> int:
    targets = [
        ("standard", "图纸名称_标准版_YYYYMMDD.xlsx", build_standard_template),
        ("size_report", "图纸名称_尺寸报告_YYYYMMDD.xlsx", build_size_report_template),
    ]
    for key, filename, builder in targets:
        path = EXPORT_DIR / filename
        builder(path)
        size = path.stat().st_size
        print(f"[ok] {key:<11} {path} ({size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())