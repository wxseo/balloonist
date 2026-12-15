from app import main
from app.auth import CurrentUser
from app.job_store import JobRecord
from app.models import AnnotationStateRequest, Characteristic, GdtDimensionHit, PipelineResult, ProcessingOptions


def test_save_annotation_state_persists_bubble_style_and_scale(monkeypatch, tmp_path) -> None:
    job_id = "annostyle123"
    user = CurrentUser(user_id="user123", openid="openid123")
    result = PipelineResult(
        job_id=job_id,
        original_filename="drawing.png",
        pages=1,
        options=ProcessingOptions(),
        page_artifacts=[],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[],
        excel_path=str(tmp_path / "drawing_ocr.xlsx"),
    )
    record = JobRecord(
        job_id=job_id,
        status="done",
        message="处理完成。",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id=user.user_id,
        original_filename="drawing.png",
        result=result,
    )

    from app import job_store
    path = tmp_path / "jobs.sqlite3"
    job_store.init_job_store(path)
    job_store.save_job(record, path)
    monkeypatch.setattr(main, "save_annotation_revision", lambda *args: job_store.save_annotation_revision(*args, db_path=path))
    with main.jobs_lock:
        previous = main.jobs.get(job_id)
        main.jobs[job_id] = record
    try:
        response = main.save_annotation_state(
            job_id,
            AnnotationStateRequest(
                bubble_style="circle",
                bubble_scale=1.4,
                show_bubbles=False,
                show_borders=True,
                bubble_positions={"1": {"xPercent": 0.2, "yPercent": 0.3}},
                drawing_metadata={
                    "drawing_number": "DWG-2024-001",
                    "part_name": "定位支架",
                    "revision": "A.1",
                },
            ),
            user,
        )
    finally:
        with main.jobs_lock:
            if previous is None:
                main.jobs.pop(job_id, None)
            else:
                main.jobs[job_id] = previous

    assert response.annotation_state["bubble_style"] == "circle"
    assert response.annotation_state["bubble_scale"] == 1.4
    assert response.annotation_state["show_bubbles"] is False
    assert response.annotation_state["show_borders"] is True
    assert response.annotation_state["bubble_positions"] == {"1": {"xPercent": 0.2, "yPercent": 0.3}}
    assert response.annotation_state["drawing_metadata"] == {
        "drawing_number": "DWG-2024-001",
        "part_name": "定位支架",
        "revision": "A.1",
    }


def test_save_annotation_state_preserves_extended_annotation_properties(monkeypatch, tmp_path) -> None:
    job_id = "annoextended123"
    user = CurrentUser(user_id="user123", openid="openid123")
    result = PipelineResult(
        job_id=job_id,
        original_filename="drawing.png",
        pages=1,
        options=ProcessingOptions(),
        page_artifacts=[],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[],
        excel_path=str(tmp_path / "drawing_ocr.xlsx"),
    )
    record = JobRecord(
        job_id=job_id,
        status="done",
        message="处理完成。",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id=user.user_id,
        original_filename="drawing.png",
        result=result,
    )

    from app import job_store
    path = tmp_path / "jobs.sqlite3"
    job_store.init_job_store(path)
    job_store.save_job(record, path)
    monkeypatch.setattr(main, "save_annotation_revision", lambda *args: job_store.save_annotation_revision(*args, db_path=path))
    with main.jobs_lock:
        previous = main.jobs.get(job_id)
        main.jobs[job_id] = record
    try:
        response = main.save_annotation_state(
            job_id,
            AnnotationStateRequest(
                gdt_dimensions=[
                    {
                        "bubble_number": 1,
                        "page": 1,
                        "text": "Ra 3.2",
                        "category": "roughness",
                        "annotation_type": "roughness",
                        "nominal": "3.2",
                        "bbox": [1, 2, 3, 4],
                        "source_text": "Ra 3.2",
                        "roughness_parameter": "Rz",
                        "roughness_unit": "nm",
                    }
                ],
            ),
            user,
        )
    finally:
        with main.jobs_lock:
            if previous is None:
                main.jobs.pop(job_id, None)
            else:
                main.jobs[job_id] = previous

    saved_hit = response.annotation_state["gdt_dimensions"][0]
    assert saved_hit["properties"] == {
        "roughness_parameter": "Rz",
        "roughness_unit": "nm",
    }
    assert "roughness_parameter" not in saved_hit


def test_save_characteristics_also_populates_legacy_hits_and_audit(monkeypatch, tmp_path) -> None:
    job_id = "annocharacteristic123"
    user = CurrentUser(user_id="user123", openid="openid123")
    result = PipelineResult(
        job_id=job_id,
        original_filename="drawing.png",
        pages=1,
        options=ProcessingOptions(),
        page_artifacts=[],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[],
        excel_path=str(tmp_path / "drawing_ocr.xlsx"),
    )
    record = JobRecord(
        job_id=job_id,
        status="done",
        message="处理完成。",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id=user.user_id,
        original_filename="drawing.png",
        result=result,
    )
    revisions = []
    def save_revision(job_id, user_id, before, after, record):
        revisions.append((job_id, user_id, before, after))
        record.annotation_state = after
    monkeypatch.setattr(main, "save_annotation_revision", save_revision)

    with main.jobs_lock:
        previous = main.jobs.get(job_id)
        main.jobs[job_id] = record
    try:
        response = main.save_annotation_state(
            job_id,
            AnnotationStateRequest(
                characteristics=[
                    {
                        "id": "char-1",
                        "page": 1,
                        "subtype": "diameter",
                        "raw_text": "Ø20",
                        "normalized_text": "⌀20",
                        "nominal": "20",
                        "bbox": [10, 20, 50, 40],
                        "polygon": [[10, 20], [50, 20], [50, 40], [10, 40]],
                        "source": "manual",
                        "review_status": "confirmed",
                    }
                ]
            ),
            user,
        )
    finally:
        with main.jobs_lock:
            if previous is None:
                main.jobs.pop(job_id, None)
            else:
                main.jobs[job_id] = previous

    assert response.annotation_state["characteristics"][0]["id"] == "char-1"
    assert response.annotation_state["gdt_dimensions"][0]["text"] == "⌀20"
    assert response.annotation_state["gdt_dimensions"][0]["manual"] is True
    assert len(revisions) == 1
    assert revisions[0][0:2] == (job_id, user.user_id)


def test_job_response_reports_note_and_unified_item_counts(tmp_path) -> None:
    note = Characteristic(
        id="note-1",
        bubble_number=1,
        page=1,
        type="note",
        subtype="other",
        raw_text="HANDLE WITH CARE",
        normalized_text="HANDLE WITH CARE",
        bbox=[1, 2, 3, 4],
        polygon=[[1, 2], [3, 2], [3, 4], [1, 4]],
        review_status=None,
    )
    hit = GdtDimensionHit(
        bubble_number=1,
        page=1,
        text=note.raw_text,
        category="other",
        annotation_type="note",
        nominal=note.raw_text,
        bbox=note.bbox,
        source_text=note.raw_text,
    )
    result = PipelineResult(
        job_id="notesummary",
        original_filename="drawing.png",
        pages=1,
        options=ProcessingOptions(),
        page_artifacts=[],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[hit],
        characteristics=[note],
        excel_path=str(tmp_path / "drawing_ocr.xlsx"),
    )
    record = JobRecord(
        job_id=result.job_id,
        status="done",
        message="处理完成。",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        original_filename="drawing.png",
        result=result,
    )

    response = main.job_response(record)

    assert response.summary["notes"] == 1
    assert response.summary["dimension_items"] == 0
    assert response.summary["total_inspection_items"] == 1
