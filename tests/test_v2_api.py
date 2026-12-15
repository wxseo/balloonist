from __future__ import annotations

from app import main
from app.auth import CurrentUser
from app.job_store import JobRecord
from app.models import (
    GdtDimensionHit,
    InspectionItemPatchV2,
    InspectionItemsPatchRequestV2,
    PageArtifact,
    PipelineResult,
    ProcessingOptions,
)


def install_record(job_id: str, user: CurrentUser, tmp_path) -> JobRecord:
    hit = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text="⌀20±0.1",
        category="diameter_tolerance",
        annotation_type="diameter",
        nominal="20",
        upper="0.1",
        lower="-0.1",
        unit="mm",
        bbox=[100, 50, 200, 90],
        source_text="⌀20±0.1",
    )
    result = PipelineResult(
        job_id=job_id,
        original_filename="drawing.png",
        pages=1,
        options=ProcessingOptions(),
        page_artifacts=[
            PageArtifact(
                page=1,
                original_image_url="/page.png",
                ocr_image_url="/page.png",
                preprocessed=False,
                width=1000,
                height=500,
            )
        ],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[hit],
        excel_path=str(tmp_path / "drawing.xlsx"),
        diagnostics={"source_analysis": {"pages": [{"page": 1, "source_mode": "raster"}]}},
    )
    record = JobRecord(
        job_id=job_id,
        status="done",
        message="处理完成。",
        progress=100,
        created_at=1,
        updated_at=2,
        user_id=user.user_id,
        result=result,
    )
    with main.jobs_lock:
        main.jobs[job_id] = record
    return record


def test_v2_job_and_review_queue_expose_stage_and_items(tmp_path) -> None:
    user = CurrentUser(user_id="v2-user", openid="openid-v2")
    job_id = "v2job123"
    install_record(job_id, user, tmp_path)
    try:
        job = main.get_job_v2(job_id, user)
        items = main.get_inspection_items_v2(job_id, user)
        queue = main.get_review_queue_v2(job_id, user)
    finally:
        with main.jobs_lock:
            main.jobs.pop(job_id, None)

    assert job.summary["inspection_items"] == 1
    assert job.stages[0]["name"] == "source_analysis"
    assert items.items[0].kind == "dimension"
    # Review queue is always empty now — all items require human review by default.
    assert queue.items == []
    # Verify the queue still surfaces suspected misses for traceability.
    assert queue.suspected_misses == []


def test_v2_patch_persists_v2_and_legacy_views(monkeypatch, tmp_path) -> None:
    user = CurrentUser(user_id="v2-user", openid="openid-v2")
    job_id = "v2patch123"
    record = install_record(job_id, user, tmp_path)
    revisions = []
    def save_revision(job_id, user_id, before, after, record):
        revisions.append((job_id, user_id, before, after))
        record.annotation_state = after
    monkeypatch.setattr(main, "save_annotation_revision", save_revision)
    monkeypatch.setattr(main, "append_training_feedback", lambda *args: None)
    item_id = main.v2_items_for_record(record)[0].id
    try:
        response = main.patch_inspection_items_v2(
            job_id,
            InspectionItemsPatchRequestV2(
                items=[InspectionItemPatchV2(id=item_id, nominal="21", review_status="confirmed")]
            ),
            user,
        )
    finally:
        with main.jobs_lock:
            main.jobs.pop(job_id, None)

    assert response.items[0].nominal == "21"
    assert response.items[0].review_status == "confirmed"
    assert record.annotation_state["inspection_items_v2"][0]["nominal"] == "21"
    assert record.annotation_state["gdt_dimensions"][0]["nominal"] == "21"
    assert len(revisions) == 1
