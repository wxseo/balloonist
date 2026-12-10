import sys, io
from openpyxl import load_workbook

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

for fn in ("data/_smoke/smoke_size_report.xlsx", "data/_smoke/smoke_standard.xlsx"):
    print("=" * 70)
    print(fn)
    print("=" * 70)
    wb = load_workbook(fn)
    for sn in wb.sheetnames:
        ws = wb[sn]
        print(f"-- {sn} --")
        for r_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
            line = " | ".join("" if v is None else str(v) for v in row)
            if line.strip(" |"):
                print(f"  r{r_idx:02d}: {line}")