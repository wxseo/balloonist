import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from openpyxl import load_workbook

for fn in [
    "docs/standard/图纸名称_标准版_YYYYMMDD_SR.xlsx",
    "docs/standard/图纸名称_尺寸报告_YYYYMMDD_SR.xlsx",
]:
    print("=" * 70)
    print(fn)
    print("=" * 70)
    wb = load_workbook(fn)
    for sn in wb.sheetnames:
        ws = wb[sn]
        print(f"-- Sheet: {sn} (rows={ws.max_row}, cols={ws.max_column}) --")
        for r_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
            for c_idx, v in enumerate(row, 1):
                if v is not None and str(v).strip():
                    print(f"  [{r_idx},{c_idx}] = {v!r}")
        print(f"  merged: {[str(r) for r in ws.merged_cells.ranges]}")
        # show column widths
        widths = {k: v.width for k, v in ws.column_dimensions.items() if v.width}
        if widths:
            print(f"  col_widths: {widths}")
        # show row heights
        heights = {k: v.height for k, v in ws.row_dimensions.items() if v.height}
        if heights:
            print(f"  row_heights: {heights}")