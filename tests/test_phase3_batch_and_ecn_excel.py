"""Phase 3 tests: ECN annotation_state sync, ECN diff Excel report, Batch queue + ZIP export, and OSS sanitizer."""

from __future__ import annotations

import io
from pathlib import Path
from time import time
import zipfile

from fastapi.testclient import TestClient
from openpyxl import load_workbook
import pymupdf
import pytest

from app import job_store, main as main_mod
from app.job_store import JobRecord
from app.models import GdtDimensionHit, PipelineResult, ProcessingOptions
from scripts.export_oss_release import export_oss_release


def _make_simple_pdf_bytes(lines: list[tuple[float, float, str]]) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=600, height=400)
    page.draw_rect(pymupdf.Rect(20, 20, 580, 380))
    for x, y, text in lines:
        page.insert_text((x, y), text, fontsize=12)
    raw = doc.tobytes()
    doc.close()
    return raw


def _make_job_with_chars(job_id: str, filename: str, chars: list[dict], hits: list[GdtDimensionHit]) -> JobRecord:
    now = time()
    return JobRecord(
        job_id=job_id,
        status="done",
        message="ok",
        progress=100,
        created_at=now,
        updated_at=now,
        user_id=main_mod.DEV_USER.user_id,
        original_filename=filename,
        result=PipelineResult(
            job_id=job_id,
            original_filename=filename,
            pages=1,
            options=ProcessingOptions(),
            page_artifacts=[],
            ocr_items=[],
            dimensions=[],
            tolerances=[],
            excel_path="",
            gdt_dimensions=hits,
            standard_characteristics=chars,
            quality_gate_summary={"green": len(hits), "yellow": 0, "red": 0},
        ),
        annotation_state={"gdt_dimensions": [h.model_dump() for h in hits]},
    )


def test_ecn_compare_syncs_annotation_state_and_exports_diff_excel(monkeypatch, tmp_path):
    monkeypatch.setattr(main_mod, "OUTPUT_DIR", tmp_path / "outputs")
    monkeypatch.setattr(main_mod, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(main_mod, "AUTH_REQUIRED", False)
    db_path = tmp_path / "jobs.db"
    monkeypatch.setattr(job_store, "JOB_DB_PATH", db_path)
    monkeypatch.setattr(main_mod, "save_job", lambda rec: job_store.save_job(rec, db_path=db_path))
    monkeypatch.setattr(main_mod, "load_job", lambda jid: job_store.load_job(jid, db_path=db_path))
    job_store.init_job_store(db_path)

    old_chars = [
        {
            "characteristic_id": "old-1",
            "balloon_number": "10",
            "page_index": 0,
            "category": "diameter",
            "raw_text": "⌀20.00 ±0.05",
            "gage": "micrometer",
            "geometry": {"bbox": [100.0, 100.0, 220.0, 130.0], "zone": "A2"},
            "parsed": {"nominal": 20.0, "upper_tol": 0.05, "lower_tol": -0.05, "quantity": 1},
            "review_state": {"status": "confirmed", "edited_by_user": True},
        },
        {
            "characteristic_id": "old-2",
            "balloon_number": "11",
            "page_index": 0,
            "category": "linear",
            "raw_text": "50.00 ±0.1",
            "geometry": {"bbox": [100.0, 200.0, 220.0, 230.0], "zone": "B2"},
            "parsed": {"nominal": 50.0, "upper_tol": 0.1, "lower_tol": -0.1, "quantity": 1},
            "review_state": {"status": "confirmed", "edited_by_user": False},
        },
        {
            "characteristic_id": "old-3",
            "balloon_number": "12",
            "page_index": 0,
            "category": "linear",
            "raw_text": "30.00",
            "geometry": {"bbox": [350.0, 250.0, 440.0, 280.0], "zone": "C5"},
            "parsed": {"nominal": 30.0, "upper_tol": None, "lower_tol": None, "quantity": 1},
            "review_state": {"status": "confirmed", "edited_by_user": False},
        },
    ]
    new_chars = [
        {
            "characteristic_id": "new-1",
            "balloon_number": "1",
            "page_index": 0,
            "category": "diameter",
            "raw_text": "⌀20.00 ±0.05",
            "geometry": {"bbox": [102.0, 101.0, 222.0, 131.0], "zone": "A2"},
            "parsed": {"nominal": 20.0, "upper_tol": 0.05, "lower_tol": -0.05, "quantity": 1},
            "review_state": {"status": "needs_review", "edited_by_user": False},
        },
        {
            "characteristic_id": "new-2",
            "balloon_number": "2",
            "page_index": 0,
            "category": "linear",
            "raw_text": "50.00 ±0.02",
            "geometry": {"bbox": [101.0, 202.0, 221.0, 232.0], "zone": "B2"},
            "parsed": {"nominal": 50.0, "upper_tol": 0.02, "lower_tol": -0.02, "quantity": 1},
            "review_state": {"status": "needs_review", "edited_by_user": False},
        },
        {
            "characteristic_id": "new-3",
            "balloon_number": "3",
            "page_index": 0,
            "category": "radius",
            "raw_text": "R5",
            "geometry": {"bbox": [420.0, 80.0, 480.0, 110.0], "zone": "A7"},
            "parsed": {"nominal": 5.0, "upper_tol": None, "lower_tol": None, "quantity": 1},
            "review_state": {"status": "needs_review", "edited_by_user": False},
        },
    ]
    new_hits = [
        GdtDimensionHit(
            page=1,
            bubble_number=idx + 1,
            category=c["category"],
            text=c["raw_text"],
            source_text=c["raw_text"],
            nominal=str(c["parsed"]["nominal"]),
            bbox=c["geometry"]["bbox"],
            properties={"characteristic_id": c["characteristic_id"]},
        )
        for idx, c in enumerate(new_chars)
    ]
    old_hits = [
        GdtDimensionHit(
            page=1,
            bubble_number=int(c["balloon_number"]),
            category=c["category"],
            text=c["raw_text"],
            source_text=c["raw_text"],
            nominal=str(c["parsed"]["nominal"]),
            gage=c.get("gage"),
            bbox=c["geometry"]["bbox"],
            properties={"characteristic_id": c["characteristic_id"]},
        )
        for c in old_chars
    ]

    old_id = "a" * 32
    new_id = "b" * 32
    old_rec = _make_job_with_chars(old_id, "bracket_revA.pdf", old_chars, old_hits)
    new_rec = _make_job_with_chars(new_id, "bracket_revB.pdf", new_chars, new_hits)

    with main_mod.jobs_lock:
        main_mod.jobs[old_id] = old_rec
        main_mod.jobs[new_id] = new_rec
    try:
        client = TestClient(main_mod.app)
        resp = client.post(
            f"/api/jobs/{new_id}/compare/{old_id}",
            json={"deleted_policy": "keep_gap", "apply_inheritance": True},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["summary"]["unchanged"] == 1
        assert body["summary"]["modified"] == 1
        assert body["summary"]["added"] == 1
        assert body["summary"]["deleted"] == 1
        assert body["summary"]["ecn_excel_url"] == f"/api/jobs/{new_id}/compare/{old_id}/excel?deleted_policy=keep_gap"

        # Verify annotation_state synchronized with inherited balloons (10, 11, 13) and gage
        saved_state_hits = new_rec.annotation_state["gdt_dimensions"]
        assert [h["bubble_number"] for h in saved_state_hits] == [10, 11, 13]
        assert saved_state_hits[0]["gage"] == "micrometer"
        assert saved_state_hits[1]["properties"]["revision_diff_tag"] == "modified"
        assert saved_state_hits[1]["properties"]["revision_previous_text"] == "50.00 ±0.1"
        assert saved_state_hits[2]["properties"]["revision_diff_tag"] == "added"

        # Download ECN Diff Excel report
        excel_resp = client.get(body["summary"]["ecn_excel_url"])
        assert excel_resp.status_code == 200
        wb = load_workbook(io.BytesIO(excel_resp.content))
        ws = wb["ECN差异对比报告"]
        rows = [[ws.cell(r, c).value for c in range(1, 12)] for r in range(6, ws.max_row + 1)]
        statuses = {row[1] for row in rows}
        assert "已修改 (保号改值)" in statuses
        assert "新增项 (顺延编号)" in statuses
        assert "已删除" in statuses
        assert "未变更 (继承)" in statuses
    finally:
        with main_mod.jobs_lock:
            main_mod.jobs.pop(old_id, None)
            main_mod.jobs.pop(new_id, None)


def test_batch_queue_create_poll_and_export_zip(monkeypatch, tmp_path):
    monkeypatch.setattr(main_mod, "OUTPUT_DIR", tmp_path / "outputs")
    monkeypatch.setattr(main_mod, "UPLOAD_DIR", tmp_path / "uploads")
    (tmp_path / "outputs").mkdir(parents=True, exist_ok=True)
    (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(main_mod, "AUTH_REQUIRED", False)

    db_path = tmp_path / "jobs.db"
    job_store.init_job_store(db_path)
    monkeypatch.setattr(job_store, "JOB_DB_PATH", db_path)
    monkeypatch.setattr(main_mod, "save_job", lambda rec: job_store.save_job(rec, db_path=db_path))
    monkeypatch.setattr(main_mod, "load_job", lambda jid: job_store.load_job(jid, db_path=db_path))
    monkeypatch.setattr(main_mod, "save_batch", lambda rec: job_store.save_batch(rec, db_path=db_path))
    monkeypatch.setattr(main_mod, "load_batch", lambda bid: job_store.load_batch(bid, db_path=db_path))
    monkeypatch.setattr(main_mod, "load_batches", lambda **kw: job_store.load_batches(db_path=db_path, **kw))

    # Synchronous mock worker so test is deterministic and fast
    def fake_submit(job_id, upload_path, original_filename, options, chosen_pages):
        with main_mod.jobs_lock:
            rec = main_mod.jobs[job_id]
            hit = GdtDimensionHit(
                page=1,
                bubble_number=1,
                category="diameter",
                text="⌀20.00 ±0.05",
                source_text="⌀20.00 ±0.05",
                nominal="20.00",
                upper="0.05",
                lower="-0.05",
                unit="mm",
                bbox=[40.0, 40.0, 140.0, 65.0],
                properties={"quality_gate": {"gate_status": "green", "validation_warnings": []}},
            )
            rec.status = "done"
            rec.progress = 100
            rec.message = "done"
            rec.result = PipelineResult(
                job_id=job_id,
                original_filename=original_filename,
                pages=1,
                options=ProcessingOptions(),
                page_artifacts=[],
                ocr_items=[],
                dimensions=[],
                tolerances=[],
                excel_path="",
                gdt_dimensions=[hit],
                quality_gate_summary={"green": 1, "yellow": 0, "red": 0},
                diagnostics={"title_block_metadata": {"part_number": f"PN-{Path(original_filename).stem}"}},
            )
            job_store.save_job(rec, db_path=db_path)

    monkeypatch.setattr(main_mod, "submit_processing_job", fake_submit)

    pdf_a = _make_simple_pdf_bytes([(80, 90, "⌀20.00 ±0.05")])
    pdf_b = _make_simple_pdf_bytes([(80, 90, "⌀30.00 ±0.10")])

    client = TestClient(main_mod.app)
    resp = client.post(
        "/api/batches",
        data={"name": "FAI-Batch-Test", "ocr_provider": "rapidocr"},
        files=[
            ("files", ("part_a.pdf", pdf_a, "application/pdf")),
            ("files", ("part_b.pdf", pdf_b, "application/pdf")),
        ],
    )
    assert resp.status_code == 200, resp.text
    batch = resp.json()
    batch_id = batch["batch_id"]
    assert batch["name"] == "FAI-Batch-Test"
    assert batch["total_jobs"] == 2
    assert batch["completed_jobs"] == 2
    assert batch["status"] == "completed"
    assert batch["quality_gate_summary"]["green"] == 2

    # List & get detail
    list_resp = client.get("/api/batches")
    assert list_resp.status_code == 200
    assert any(b["batch_id"] == batch_id for b in list_resp.json()["batches"])

    detail_resp = client.get(f"/api/batches/{batch_id}")
    assert detail_resp.status_code == 200
    assert len(detail_resp.json()["jobs"]) == 2

    # Export ZIP with AS9102 Form 3 template
    zip_resp = client.get(f"/api/batches/{batch_id}/export-zip?template=as9102_form3")
    assert zip_resp.status_code == 200
    assert zip_resp.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        names = zf.namelist()
        assert "batch_summary.xlsx" in names
        assert len(names) == 3  # summary + 2 AS9102 Form 3 workbooks
        summary_wb = load_workbook(io.BytesIO(zf.read("batch_summary.xlsx")))
        ws = summary_wb["批量识别汇总"]
        assert ws["B5"].value == "part_a.pdf"
        assert ws["B6"].value == "part_b.pdf"
        assert ws["I5"].value == "PN-part_a"

    for j in batch["jobs"]:
        with main_mod.jobs_lock:
            main_mod.jobs.pop(j["job_id"], None)


def test_oss_release_export_excludes_private_and_runtime_artifacts(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    out_dir = tmp_path / "oss_out"
    stats = export_oss_release(repo_root, out_dir)
    assert stats["copied"] > 20
    assert (out_dir / "app" / "main.py").is_file()
    assert (out_dir / "Dockerfile").is_file()
    assert (out_dir / "assets" / "sample.jpg").is_file()
    for forbidden in [
        "saas_private",
        "static/admin.html",
        "static/baidu-analytics.js",
        "app/user_center.py",
        "app/wechat_notifications.py",
        "benchmarks/data",
        "cloudfunctions",
        "data",
        ".env.docker",
        ".agents",
    ]:
        assert not (out_dir / forbidden).exists(), f"Forbidden path leaked: {forbidden}"
    assert "saas_private" not in (out_dir / "pyproject.toml").read_text(encoding="utf-8")


def test_reprocess_job_applies_protected_areas(monkeypatch, tmp_path):
    monkeypatch.setattr(main_mod, "OUTPUT_DIR", tmp_path / "outputs")
    monkeypatch.setattr(main_mod, "UPLOAD_DIR", tmp_path / "uploads")
    (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(main_mod, "AUTH_REQUIRED", False)

    db_path = tmp_path / "jobs.db"
    job_store.init_job_store(db_path)
    monkeypatch.setattr(job_store, "JOB_DB_PATH", db_path)
    monkeypatch.setattr(main_mod, "save_job", lambda rec: job_store.save_job(rec, db_path=db_path))

    upload_file = tmp_path / "uploads" / "sample.pdf"
    upload_file.write_bytes(_make_simple_pdf_bytes([(80, 90, "⌀20.00")]))

    job_id = "c" * 32
    rec = _make_job_with_chars(job_id, "sample.pdf", [], [])
    rec.upload_path = str(upload_file)

    captured = {}

    def fake_submit(jid, upath, fname, options, selected_pages):
        captured["job_id"] = jid
        captured["protected_areas"] = options.rules.protected_areas

    monkeypatch.setattr(main_mod, "submit_processing_job", fake_submit)

    with main_mod.jobs_lock:
        main_mod.jobs[job_id] = rec
    try:
        client = TestClient(main_mod.app)
        resp = client.post(
            f"/api/jobs/{job_id}/reprocess",
            json={"protected_areas": [{"page": 1, "bbox": [10, 20, 200, 120]}]},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "queued"
        assert captured["job_id"] == job_id
        assert captured["protected_areas"] == [{"page": 1, "bbox": [10.0, 20.0, 200.0, 120.0]}]
        assert rec.annotation_state is None
    finally:
        with main_mod.jobs_lock:
            main_mod.jobs.pop(job_id, None)
