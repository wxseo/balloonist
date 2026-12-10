"""Phase 3 tests: DWG/STEP AP242/QIF PMI ingestion, Layer 5 ECN revision diff & inheritance, custom dictionary, and AS9102/PPAP Excel with embedded crops."""

from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from PIL import Image, ImageDraw
import pytest

from app import main
from app.diff.revision_compare import compare_drawing_revisions
from app.extensions import load_extension
from app.ingest.dwg_reader import convert_dwg_to_dxf
from app.ingest.step_pmi_reader import read_3d_pmi_file
from app.models import GdtDimensionHit
from app.rules.custom_dictionary import (
    add_dictionary_entry,
    apply_custom_dictionary_to_text,
    delete_dictionary_entry,
    list_dictionary_entries,
)
from app.template_export import export_with_template


SAMPLE_STEP_AP242 = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('STEP AP242 PMI Test'),'2;1');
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
#31=FLATNESS_TOLERANCE('flatness',$,#14,#103);
#32=PERPENDICULARITY_TOLERANCE('perp',$,#14,#104,#30);
ENDSEC;
END-ISO-10303-21;
"""

SAMPLE_QIF_XML = """<?xml version="1.0" encoding="UTF-8"?>
<QIFDocument xmlns="http://qifstandards.org/xsd/qif3">
  <Characteristics>
    <CharacteristicNominals>
      <DiameterCharacteristicNominal id="1">
        <TargetValue>20.00</TargetValue>
        <PlusMinusTolerance><MaxValue>0.05</MaxValue><MinValue>0.02</MinValue></PlusMinusTolerance>
      </DiameterCharacteristicNominal>
      <PositionCharacteristicNominal id="2">
        <ToleranceValue>0.10</ToleranceValue>
      </PositionCharacteristicNominal>
    </CharacteristicNominals>
  </Characteristics>
</QIFDocument>
"""


def test_step_ap242_and_qif_3d_mbd_pmi_readers(monkeypatch, tmp_path):
    import app.ingest.step_pmi_reader as pmi_mod
    monkeypatch.setattr(pmi_mod, "OUTPUT_DIR", tmp_path)

    stp = tmp_path / "bracket.step"
    stp.write_text(SAMPLE_STEP_AP242, encoding="utf-8")
    step_res = read_3d_pmi_file(stp, job_id="step1")
    assert step_res.page_image_path.is_file()
    texts = [tb.text for tb in step_res.text_boxes]
    assert any("⌀25" in t and "+0.05/-0.02" in t for t in texts)
    assert any("⌀38" in t and "H12" in t for t in texts)
    assert any("⏥ 0.05" in t for t in texts)
    assert any("⊥ 0.05 A" in t for t in texts)
    assert step_res.diagnostics["format"] == "step_ap242"

    qif = tmp_path / "bracket.qif"
    qif.write_text(SAMPLE_QIF_XML, encoding="utf-8")
    qif_res = read_3d_pmi_file(qif, job_id="qif1")
    qif_texts = [tb.text for tb in qif_res.text_boxes]
    assert any("⌀20.00" in t and "+0.05/-0.02" in t for t in qif_texts)
    assert any("⌖ 0.10" in t for t in qif_texts)


def test_dwg_reader_gives_actionable_error_when_converter_missing(monkeypatch, tmp_path):
    import app.ingest.dwg_reader as dwg_mod
    monkeypatch.setattr(dwg_mod, "find_dwg_converter", lambda: None)
    with pytest.raises(RuntimeError, match="LibreDWG"):
        convert_dwg_to_dxf(tmp_path / "part.dwg", tmp_path / "part.dxf")


def test_layer5_ecn_revision_compare_and_balloon_inheritance(tmp_path):
    img_path = tmp_path / "rev_b.png"
    Image.new("RGB", (800, 600), "white").save(img_path)

    old_chars = [
        {
            "characteristic_id": "c1",
            "balloon_number": "1",
            "page_index": 0,
            "category": "diameter",
            "raw_text": "⌀20.00 ±0.05",
            "parsed": {"quantity": 1, "nominal": 20.0, "upper_tol": 0.05, "lower_tol": -0.05},
            "geometry": {"bbox": [100, 100, 220, 140]},
            "review_state": {"status": "confirmed", "edited_by_user": True, "revision_diff_tag": "unchanged"},
            "gage": "micrometer",
        },
        {
            "characteristic_id": "c2",
            "balloon_number": "2",
            "page_index": 0,
            "category": "linear",
            "raw_text": "50.0 ±0.1",
            "parsed": {"quantity": 1, "nominal": 50.0, "upper_tol": 0.1, "lower_tol": -0.1},
            "geometry": {"bbox": [300, 100, 420, 140]},
            "review_state": {"status": "confirmed", "edited_by_user": True, "revision_diff_tag": "unchanged"},
        },
        {
            "characteristic_id": "c3",
            "balloon_number": "3",
            "page_index": 0,
            "category": "radius",
            "raw_text": "R5",
            "parsed": {"quantity": 1, "nominal": 5.0},
            "geometry": {"bbox": [500, 100, 560, 140]},
            "review_state": {"status": "confirmed", "edited_by_user": True, "revision_diff_tag": "unchanged"},
        },
    ]

    # New revision: #1 unchanged, #2 modified (50.0 -> 52.0), #3 deleted, new item at (100, 300) added
    new_chars = [
        {
            "characteristic_id": "n1",
            "balloon_number": "1",
            "page_index": 0,
            "category": "diameter",
            "raw_text": "⌀20.00 ±0.05",
            "parsed": {"quantity": 1, "nominal": 20.0, "upper_tol": 0.05, "lower_tol": -0.05},
            "geometry": {"bbox": [102, 99, 222, 141]},
            "review_state": {"status": "auto_accepted", "edited_by_user": False, "revision_diff_tag": "unchanged"},
        },
        {
            "characteristic_id": "n2",
            "balloon_number": "2",
            "page_index": 0,
            "category": "linear",
            "raw_text": "52.0 ±0.1",
            "parsed": {"quantity": 1, "nominal": 52.0, "upper_tol": 0.1, "lower_tol": -0.1},
            "geometry": {"bbox": [301, 102, 421, 142]},
            "review_state": {"status": "auto_accepted", "edited_by_user": False, "revision_diff_tag": "unchanged"},
        },
        {
            "characteristic_id": "n3",
            "balloon_number": "3",
            "page_index": 0,
            "category": "linear",
            "raw_text": "12.5 ±0.05",
            "parsed": {"quantity": 1, "nominal": 12.5, "upper_tol": 0.05, "lower_tol": -0.05},
            "geometry": {"bbox": [100, 300, 210, 340]},
            "review_state": {"status": "auto_accepted", "edited_by_user": False, "revision_diff_tag": "unchanged"},
        },
    ]

    # Strategy 1: keep_gap -> #1 unchanged (inherits micrometer & confirmed), #2 modified (keeps #2), #3 deleted, new gets #4
    diff_gap = compare_drawing_revisions(
        old_chars,
        new_chars,
        new_image_path=img_path,
        overlay_output_path=tmp_path / "diff_overlay.png",
        deleted_policy="keep_gap",
    )
    assert diff_gap.summary.unchanged == 1
    assert diff_gap.summary.modified == 1
    assert diff_gap.summary.added == 1
    assert diff_gap.summary.deleted == 1
    assert (tmp_path / "diff_overlay.png").is_file()

    by_cid = {c["characteristic_id"]: c for c in diff_gap.updated_characteristics}
    assert by_cid["n1"]["balloon_number"] == "1"
    assert by_cid["n1"]["gage"] == "micrometer"
    assert by_cid["n1"]["review_state"]["status"] == "confirmed"
    assert by_cid["n2"]["balloon_number"] == "2"
    assert by_cid["n2"]["review_state"]["revision_diff_tag"] == "modified"
    assert by_cid["n3"]["balloon_number"] == "4"
    assert by_cid["n3"]["review_state"]["revision_diff_tag"] == "added"

    # Strategy 2: renumber -> balloons compacted to 1, 2, 3
    diff_renum = compare_drawing_revisions(old_chars, new_chars, deleted_policy="renumber")
    assert [c["balloon_number"] for c in diff_renum.updated_characteristics] == ["1", "2", "3"]


def test_custom_enterprise_symbol_dictionary_crud_and_apply(tmp_path):
    dict_path = tmp_path / "dict.json"
    entry = add_dictionary_entry(
        misread_text="Q38 H12",
        ground_truth="⌀38 H12",
        project_id="plant-a",
        path=dict_path,
    )
    assert len(list_dictionary_entries(project_id="plant-a", path=dict_path)) == 1
    corrected, changed = apply_custom_dictionary_to_text("Q38 H12", project_id="plant-a", path=dict_path)
    assert changed is True
    assert corrected == "⌀38 H12"
    assert delete_dictionary_entry(entry["entry_id"], path=dict_path) is True
    assert list_dictionary_entries(project_id="plant-a", path=dict_path) == []


def test_as9102_form3_ppap_and_embedded_crop_excel_export(tmp_path):
    crops_dir = tmp_path / "crops"
    crops_dir.mkdir(parents=True)
    crop_img = Image.new("RGB", (160, 48), "white")
    ImageDraw.Draw(crop_img).text((10, 12), "4X 20.00", fill="black")
    crop_img.save(crops_dir / "page0_char1.png")

    hits = [
        GdtDimensionHit(
            bubble_number=1,
            page=1,
            text="4X ⌀20.00 +0.05/-0.02",
            category="diameter",
            quantity=4,
            nominal="20.00",
            upper="0.05",
            lower="-0.02",
            unit="mm",
            gage="micrometer",
            bbox=[100, 100, 260, 148],
            source_text="4X ⌀20.00 +0.05/-0.02",
            properties={
                "crop_image_ref": "crops/page0_char1.png",
                "source_route": "vector_pdf_shx_comment",
                "quality_gate": {"gate_status": "green"},
            },
        )
    ]
    meta = {"part_number": "PN-100", "part_name": "Flange", "revision": "C"}

    # AS9102 Form 3 with embedded crops + quantity expansion (4 sub-rows: 1.1..1.4)
    as9102_out = export_with_template(
        "as9102_form3",
        hits,
        meta,
        tmp_path / "as9102.xlsx",
        expand_quantity=True,
        embed_crops=True,
        job_output_dir=tmp_path,
    )
    wb = load_workbook(as9102_out)
    ws = wb["AS9102 Form 3"]
    assert ws["A6"].value == "1.1"
    assert ws["A9"].value == "1.4"
    assert len(ws._images) == 4  # crop thumbnail embedded in every row

    # PPAP with embedded crops
    ppap_out = export_with_template(
        "ppap",
        hits,
        meta,
        tmp_path / "ppap.xlsx",
        expand_quantity=False,
        embed_crops=True,
        job_output_dir=tmp_path,
    )
    wb_p = load_workbook(ppap_out)
    ws_p = wb_p["PPAP Dimensional Results"]
    assert ws_p["A5"].value == "1"
    assert ws_p["G5"].value == "20.05"
    assert ws_p["H5"].value == "19.98"
    assert len(ws_p._images) == 1
