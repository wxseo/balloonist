import io, sys
from openpyxl import load_workbook
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

for fn in ("data/_smoke/realistic_size_report.xlsx", "data/_smoke/realistic_standard.xlsx"):
    print("=" * 78)
    print(fn)
    print("=" * 78)
    wb = load_workbook(fn)
    for sn in wb.sheetnames:
        ws = wb[sn]
        print(f"\n[{sn}]")
        # Print data rows only (skip the title/header rows for readability)
        for r_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
            line = " | ".join("" if v is None else str(v) for v in row)
            line = line.replace("\n", "/")
            if line.strip(" |"):
                print(f"  r{r_idx:02d}: {line}")