"""Realistic smoke test for the refactored template_export.

Builds a diverse set of GdtDimensionHit entries covering linear / diameter /
radius / chamfer / thread / hole / GD&T / roughness / fit / weld and runs
both templates so we can eyeball the rendered Excel content.
"""

import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app.models import GdtDimensionHit  # noqa: E402
from app.template_export import export_with_template  # noqa: E402


def make_hits():
    return [
        # 1. Diameter with tolerance
        GdtDimensionHit(
            bubble_number=1, page=1, text="⌀25±0.1", category="diameter",
            annotation_type="linear", gage="caliper",
            nominal="25", upper="0.1", lower="-0.1", unit="mm",
            source_text="⌀25±0.1",
        ),
        # 2. Linear tolerance
        GdtDimensionHit(
            bubble_number=2, page=1, text="10±0.05", category="linear",
            annotation_type="linear", gage="micrometer",
            nominal="10", upper="0.05", lower="-0.05", unit="mm",
            source_text="10±0.05",
        ),
        # 3. Quantity diameter (e.g., 4×⌀6)
        GdtDimensionHit(
            bubble_number=3, page=1, text="4×⌀6", category="quantity_diameter",
            annotation_type="linear", gage="caliper",
            quantity=4, nominal="6", upper="0.05", lower="0", unit="mm",
            source_text="4×⌀6",
        ),
        # 4. Radius
        GdtDimensionHit(
            bubble_number=4, page=1, text="R3", category="radius",
            annotation_type="linear", gage="caliper",
            nominal="3", upper="0", lower="0", unit="mm",
            source_text="R3",
        ),
        # 5. Angle
        GdtDimensionHit(
            bubble_number=5, page=1, text="45°±30'", category="angle",
            annotation_type="linear", gage="protractor",
            nominal="45", upper="0.5", lower="-0.5", unit="deg",
            source_text="45°±30'",
        ),
        # 6. Chamfer
        GdtDimensionHit(
            bubble_number=6, page=1, text="C1", category="chamfer",
            annotation_type="linear", gage="caliper",
            nominal="1", upper="0", lower="0", unit="mm",
            properties={"chamfer_type": "equal", "chamfer_angle": 45},
            source_text="C1",
        ),
        # 7. Thread (M6×1)
        GdtDimensionHit(
            bubble_number=7, page=1, text="M6×1", category="thread",
            annotation_type="thread", gage="thread_gage",
            unit="mm",
            properties={"thread_type": "metric", "thread_pitch": "1"},
            source_text="M6×1",
        ),
        # 8. Hole depth
        GdtDimensionHit(
            bubble_number=8, page=1, text="⌀8H7", category="hole",
            annotation_type="hole", gage="cmm",
            nominal="8", unit="mm",
            properties={"hole_type": "through"},
            source_text="⌀8H7",
        ),
        # 9. Flatness (GD&T)
        GdtDimensionHit(
            bubble_number=9, page=1, text="⏊0.05", category="flatness",
            annotation_type="geometric_tolerance", gage="cmm",
            nominal="0.05", unit="mm", gdt_symbol="⏊",
            source_text="⏊0.05",
        ),
        # 10. Position with datums
        GdtDimensionHit(
            bubble_number=10, page=1, text="⌖0.05⏶A|B|C", category="position",
            annotation_type="geometric_tolerance", gage="cmm",
            nominal="0.05", unit="mm", gdt_symbol="⌖",
            datums="A B C", modifier="M",
            source_text="⌖0.05⏶A|B|C",
        ),
        # 11. Perpendicularity
        GdtDimensionHit(
            bubble_number=11, page=1, text="⊥0.03A", category="perpendicularity",
            annotation_type="geometric_tolerance", gage="height_gage",
            nominal="0.03", unit="mm", gdt_symbol="⊥", datums="A",
            source_text="⊥0.03A",
        ),
        # 12. Surface roughness
        GdtDimensionHit(
            bubble_number=12, page=1, text="Ra 1.6", category="roughness",
            annotation_type="surface_finish", gage="roughness_tester",
            nominal="1.6", unit="μm",
            properties={"roughness_parameter": "Ra"},
            source_text="Ra 1.6",
        ),
        # 13. Fit (clearance)
        GdtDimensionHit(
            bubble_number=13, page=1, text="⌀20H7/g6", category="fit",
            annotation_type="fit", gage="caliper",
            nominal="20", upper="0.021", lower="0", unit="mm",
            properties={"fit_type": "clearance"},
            source_text="⌀20H7/g6",
        ),
        # 14. Weld
        GdtDimensionHit(
            bubble_number=14, page=1, text="⌭6", category="weld",
            annotation_type="weld", gage="visual",
            unit="mm",
            properties={"weld_type": "fillet", "note_template": "6"},
            source_text="⌭6",
        ),
    ]


def main() -> int:
    out_dir = Path("data/_smoke")
    out_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "part_name": "示例零件",
        "drawing_number": "DWG-2026-001",
        "revision": "A.2",
        "material": "SUS304",
        "order_number": "ORD-20260716",
        "inspection_date": "2026-07-16",
        "inspector": "张三",
        "auditor": "李四",
        "audit_judgment": "PASS",
    }
    hits = make_hits()

    for key in ("size_report", "standard"):
        target = out_dir / f"realistic_{key}.xlsx"
        export_with_template(key, hits, metadata, target)
        print(f"[ok] {key} -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())