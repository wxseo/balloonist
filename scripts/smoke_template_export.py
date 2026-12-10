"""Quick smoke test for template_export.

Creates a fake GdtDimensionHit list, exports both templates and prints a
short summary so we can eyeball the result in `data/_smoke/`.
"""

import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app.models import GdtDimensionHit  # noqa: E402
from app.template_export import (  # noqa: E402
    build_export_filename,
    export_with_template,
)


def make_hits():
    return [
        GdtDimensionHit(
            bubble_number=1,
            page=1,
            text="⌀25",
            category="diameter",
            annotation_type="linear",
            gage="caliper",
            nominal="25",
            upper="0.1",
            lower="-0.1",
            unit="mm",
            gdt_symbol=None,
            datums=None,
            modifier=None,
            source_text="⌀25±0.1",
        ),
        GdtDimensionHit(
            bubble_number=2,
            page=1,
            text="10±0.05",
            category="linear",
            annotation_type="linear",
            gage="micrometer",
            nominal="10",
            upper="0.05",
            lower="-0.05",
            unit="mm",
            gdt_symbol=None,
            datums=None,
            modifier=None,
            source_text="10±0.05",
        ),
        GdtDimensionHit(
            bubble_number=3,
            page=1,
            text="⏊ 0.05 A B C",
            category="flatness",
            annotation_type="geometric",
            gage="cmm",
            nominal=None,
            upper=None,
            lower=None,
            unit="mm",
            gdt_symbol="⏊",
            datums="A B C",
            modifier=None,
            source_text="⏊ 0.05 A B C",
        ),
    ]


def main() -> int:
    out_dir = Path("data/_smoke")
    out_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "part_name": "测试零件",
        "drawing_number": "DWG-2026-001",
        "revision": "A.1",
        "material": "SUS304",
        "order_number": "ORD-20260716",
        "inspection_date": "2026-07-16",
        "inspector": "张三",
        "auditor": "李四",
        "audit_judgment": "PASS",
    }
    hits = make_hits()

    for key in ("size_report", "standard"):
        target = out_dir / f"smoke_{key}.xlsx"
        export_with_template(key, hits, metadata, target)
        filename = build_export_filename(key, metadata["part_name"])
        print(f"[ok] template={key} path={target} filename={filename}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())