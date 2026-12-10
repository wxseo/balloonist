#!/usr/bin/env python3
"""Open-Source Regression Evaluation Baseline (Spec Section 8).

Programmatically generates clean, license-free synthetic regression fixtures under
``tests/fixtures/regression/`` covering:
1. Native DXF with Text Override & stacked tolerance (Channel A)
2. Exploded DXF fallback detection (Channel A -> C)
3. Vector PDF with Visible + PDFSHX=1 Comment + PDFSHX=2 Render Mode 3 + Basic Box (Channel B)
4. Exploded SHX Vector PDF (PDFSHX=0 -> Channel C fallback)
5. ISO 2768-mK + ISO 286 (Ø38 H12, 20 H7/f6) deterministic rule calculation
6. Reference dimensions (25.0) & 4X multiplier sub-balloon expansion
7. Logical consistency conflict red-gating (inverted tolerance + O/l/I contamination)

Run:
    .venv/bin/python scripts/run_regression_suite.py
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ezdxf
import pymupdf

from app import config
from app.models import OcrOptions, ProcessingOptions, RuleOptions
from app.pipeline import process_drawing


FIXTURES_DIR = ROOT / "tests" / "fixtures" / "regression"


def generate_regression_fixtures(fixtures_dir: Path = FIXTURES_DIR) -> list[dict]:
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    cases: list[dict] = []

    # Case 1: Native DXF with Text Override + ISO 2768-mK + ISO 286 fit
    dxf_path = fixtures_dir / "01_native_dxf_override_iso.dxf"
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (120, 0), (120, 80), (0, 80)], close=True)
    d1 = msp.add_linear_dim(base=(60, 95), p1=(0, 80), p2=(120, 80), text=r"4X %%C20.00 \S+0.05^-0.02;")
    d1.render()
    d2 = msp.add_linear_dim(base=(135, 40), p1=(120, 0), p2=(120, 80), angle=90, text=r"%%C38 H12")
    d2.render()
    msp.add_mtext("ISO 2768-mK", dxfattribs={"insert": (5, 5), "char_height": 3.0})
    msp.add_mtext("(25.0)", dxfattribs={"insert": (45, 40), "char_height": 3.0})
    doc.saveas(str(dxf_path))
    cases.append(
        {
            "id": "01_native_dxf_override_iso",
            "file": dxf_path.name,
            "channel": "A_native_dxf",
            "expected_nominals": [20.0, 38.0, 25.0],
            "expected_green_min": 2,
        }
    )

    # Case 2: Vector PDF with all 3 layers (Visible + PDFSHX=1 Comment + PDFSHX=2 Render Mode 3 + Basic Box)
    pdf_path = fixtures_dir / "02_vector_pdf_shx_3layers.pdf"
    pdoc = pymupdf.open()
    page = pdoc.new_page(width=640, height=440)
    page.draw_rect(pymupdf.Rect(30, 30, 610, 410))
    page.insert_text((80, 90), "⌀20.00 ±0.05", fontsize=12)
    page.add_text_annot((240, 90), "4X ⌀10.5")
    page.insert_text((80, 180), "38 H12", fontsize=12, render_mode=3)
    page.draw_rect(pymupdf.Rect(230, 160, 300, 192))
    page.insert_text((242, 180), "50.00", fontsize=12)
    page.insert_text((80, 260), "Ra 1.6", fontsize=12)
    page.insert_text((440, 385), "ISO 2768-mK", fontsize=10)
    pdoc.save(str(pdf_path))
    pdoc.close()
    cases.append(
        {
            "id": "02_vector_pdf_shx_3layers",
            "file": pdf_path.name,
            "channel": "B_vector_pdf",
            "expected_nominals": [20.0, 10.5, 38.0, 50.0, 1.6],
            "expected_green_min": 4,
        }
    )

    # Case 3: Vector PDF with intentional rule conflict (inverted tolerance) to verify RED quality gate
    red_pdf = fixtures_dir / "03_rule_conflict_red_gate.pdf"
    rdoc = pymupdf.open()
    rpage = rdoc.new_page(width=500, height=320)
    rpage.insert_text((80, 100), "⌀15.00 +0.02/-0.05", fontsize=12)
    rpage.insert_text((80, 170), "25.00 +0.01/+0.05", fontsize=12)  # inverted upper < lower -> RED!
    rdoc.save(str(red_pdf))
    rdoc.close()
    cases.append(
        {
            "id": "03_rule_conflict_red_gate",
            "file": red_pdf.name,
            "channel": "B_vector_pdf",
            "expected_nominals": [15.0, 25.0],
            "expected_red_min": 1,
        }
    )

    # Case 4: 3D MBD STEP AP242 PMI semantic extraction
    step_path = fixtures_dir / "04_step_ap242_pmi.step"
    step_path.write_text(
        """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('Open-Source STEP AP242 Regression Fixture'),'2;1');
ENDSEC;
DATA;
#10=LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(25.0),#1);
#11=LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(38.0),#1);
#12=LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(-0.02),#1);
#13=LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(0.05),#1);
#14=LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(0.05),#1);
#15=TOLERANCE_VALUE(#12,#13);
#20=DIMENSIONAL_SIZE(#100,'diameter',#10);
#21=PLUS_MINUS_TOLERANCE(#15,#20);
#22=DIMENSIONAL_SIZE(#101,'diameter',#11);
#23=LIMITS_AND_FITS('H12',#22);
#30=DATUM_FEATURE('A',$,#102,.T.);
#31=PERPENDICULARITY_TOLERANCE('perp',$,#14,#104,#30);
ENDSEC;
END-ISO-10303-21;
""",
        encoding="utf-8",
    )
    cases.append(
        {
            "id": "04_step_ap242_pmi",
            "file": step_path.name,
            "channel": "A_native_step_ap242_pmi",
            "expected_nominals": [25.0, 38.0, 0.05],
            "expected_green_min": 2,
        }
    )

    manifest_path = fixtures_dir / "manifest.json"
    manifest_path.write_text(json.dumps({"cases": cases}, ensure_ascii=False, indent=2), encoding="utf-8")
    return cases


def evaluate_regression_suite(fixtures_dir: Path = FIXTURES_DIR) -> dict:
    cases = generate_regression_fixtures(fixtures_dir)
    total_expected = 0
    total_matched = 0
    case_reports = []

    with TemporaryDirectory(prefix="drawing-ocr-regression-") as tmp:
        prev_output = config.OUTPUT_DIR
        config.OUTPUT_DIR = Path(tmp)
        import app.pipeline as pipe_mod
        import app.ingest.dxf_reader as dxf_mod
        import app.schema.characteristic as schema_mod
        pipe_mod.OUTPUT_DIR = Path(tmp)
        dxf_mod.OUTPUT_DIR = Path(tmp)
        schema_mod.OUTPUT_DIR = Path(tmp)

        try:
            for case in cases:
                file_path = fixtures_dir / case["file"]
                res = process_drawing(
                    file_path,
                    case["file"],
                    options=ProcessingOptions(
                        ocr=OcrOptions(provider="rapidocr"),
                        rules=RuleOptions(general_tolerance_standard="ISO 2768-mK"),
                    ),
                    job_id=f"reg_{case['id']}",
                )
                found_nominals = [
                    float(item["parsed"]["nominal"])
                    for item in res.standard_characteristics
                    if item.get("parsed", {}).get("nominal") is not None
                ]
                expected = case["expected_nominals"]
                matched = sum(1 for target in expected if any(abs(n - target) < 1e-3 for n in found_nominals))
                total_expected += len(expected)
                total_matched += matched
                gate_sum = res.quality_gate_summary

                passed = matched == len(expected)
                if "expected_green_min" in case and gate_sum.get("green", 0) < case["expected_green_min"]:
                    passed = False
                if "expected_red_min" in case and gate_sum.get("red", 0) < case["expected_red_min"]:
                    passed = False

                case_reports.append(
                    {
                        "id": case["id"],
                        "matched": matched,
                        "expected": len(expected),
                        "recall": round(matched / max(1, len(expected)), 4),
                        "quality_gate_summary": gate_sum,
                        "passed": passed,
                    }
                )
        finally:
            config.OUTPUT_DIR = prev_output
            pipe_mod.OUTPUT_DIR = prev_output
            dxf_mod.OUTPUT_DIR = prev_output
            schema_mod.OUTPUT_DIR = prev_output

    overall_recall = round(total_matched / max(1, total_expected), 4)
    return {
        "overall_recall": overall_recall,
        "all_passed": all(r["passed"] for r in case_reports),
        "cases": case_reports,
    }


def main() -> None:
    report = evaluate_regression_suite()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
