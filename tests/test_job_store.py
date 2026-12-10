import os
from pathlib import Path

from app.job_store import (
    JobRecord,
    clear_anonymous_jobs,
    cleanup_children_older_than,
    init_job_store,
    job_summary,
    list_feedback,
    list_notification_deliveries,
    list_annotation_revisions,
    mark_feedback_read,
    save_feedback_attachment,
    save_feedback_message,
    load_jobs,
    create_notification_delivery,
    save_feedback,
    save_annotation_revision,
    save_job,
)


def test_job_store_round_trip(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    record = JobRecord(
        job_id="abc123",
        status="queued",
        message="等待处理",
        progress=5,
        created_at=10.0,
        updated_at=11.0,
        user_id="user123",
        original_filename="drawing.png",
        upload_path="/tmp/drawing.png",
    )

    save_job(record, db_path)
    loaded = load_jobs(db_path)

    assert loaded["abc123"].status == "failed"
    assert loaded["abc123"].progress == 100
    assert loaded["abc123"].user_id == "user123"
    assert loaded["abc123"].original_filename == "drawing.png"
    assert loaded["abc123"].upload_path == "/tmp/drawing.png"
    assert loaded["abc123"].message == "服务重启后任务已中断，请重新上传处理。"

    reloaded = load_jobs(db_path)

    assert reloaded["abc123"].status == "failed"
    assert reloaded["abc123"].progress == 100


def test_job_store_keeps_done_job(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    record = JobRecord(
        job_id="done123",
        status="done",
        message="处理完成。",
        progress=100,
        created_at=10.0,
        updated_at=12.0,
        user_id="user123",
    )

    save_job(record, db_path)
    loaded = load_jobs(db_path)

    assert loaded["done123"].status == "done"
    assert loaded["done123"].message == "处理完成。"


def test_job_store_round_trips_selected_pdf_pages(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    record = JobRecord(
        job_id="pages123",
        status="done",
        message="处理完成。",
        progress=100,
        created_at=10.0,
        updated_at=12.0,
        user_id="user123",
        selected_pages=[2, 4],
    )

    save_job(record, db_path)

    assert load_jobs(db_path)["pages123"].selected_pages == [2, 4]


def test_job_store_round_trips_annotation_state(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    record = JobRecord(
        job_id="anno123",
        status="done",
        message="处理完成。",
        progress=100,
        created_at=10.0,
        updated_at=12.0,
        user_id="user123",
        annotation_state={
            "gdt_dimensions": [{"bubble_number": 1, "text": "18.3", "page": 1}],
            "bubble_positions": {"1": {"xPercent": 0.2, "yPercent": 0.3}},
        },
    )

    save_job(record, db_path)
    loaded = load_jobs(db_path)

    assert loaded["anno123"].annotation_state == record.annotation_state


def test_job_store_records_annotation_revisions(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)

    revision_id = save_annotation_revision(
        "anno123",
        "user123",
        {"gdt_dimensions": [{"text": "18.3"}]},
        {"gdt_dimensions": [{"text": "18.30"}]},
        created_at=20.0,
        db_path=db_path,
    )
    revisions = list_annotation_revisions("anno123", db_path=db_path)

    assert revision_id == 1
    assert revisions[0]["user_id"] == "user123"
    assert revisions[0]["before"]["gdt_dimensions"][0]["text"] == "18.3"
    assert revisions[0]["after"]["gdt_dimensions"][0]["text"] == "18.30"
    assert revisions[0]["created_at"] == 20.0


def test_job_store_saves_feedback(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)

    saved = save_feedback(
        "job123",
        "bad",
        message="竖向尺寸漏识别",
        contact="tester@example.com",
        created_at=20.0,
        db_path=db_path,
    )
    feedback = list_feedback(db_path)

    assert saved.feedback_id == 1
    assert len(feedback) == 1
    assert feedback[0].job_id == "job123"
    assert feedback[0].rating == "bad"
    assert feedback[0].message == "竖向尺寸漏识别"
    assert feedback[0].contact == "tester@example.com"


def test_job_store_saves_multiple_feedback_attachments(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    feedback = save_feedback("job123", "ok", db_path=db_path)

    first = save_feedback_attachment(
        feedback.feedback_id,
        "first.png",
        "image/png",
        120,
        db_path=db_path,
    )
    second = save_feedback_attachment(
        feedback.feedback_id,
        "second.gif",
        "image/gif",
        240,
        db_path=db_path,
    )
    stored = list_feedback(db_path)

    assert [attachment.attachment_id for attachment in stored[0].attachments] == [first.attachment_id, second.attachment_id]
    assert [attachment.name for attachment in stored[0].attachments] == ["first.png", "second.gif"]


def test_feedback_thread_tracks_messages_and_unread_state(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    feedback = save_feedback("job123", "bad", message="漏识别", user_id="user123", db_path=db_path)

    save_feedback_message(feedback.feedback_id, "admin1", "admin", "已收到", db_path=db_path)
    stored = list_feedback(db_path)[0]

    assert stored.user_id == "user123"
    assert stored.user_unread is True
    assert stored.messages[0].body == "已收到"
    mark_feedback_read(feedback.feedback_id, "user", db_path)
    assert list_feedback(db_path)[0].user_unread is False


def test_notification_delivery_round_trip(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    feedback = save_feedback("job123", "ok", user_id="user123", db_path=db_path)
    message = save_feedback_message(feedback.feedback_id, "admin1", "admin", "处理好了", db_path=db_path)

    delivery_id = create_notification_delivery(
        feedback.feedback_id,
        message.message_id,
        "user123",
        payload={"reply": "处理好了"},
        db_path=db_path,
    )
    deliveries = list_notification_deliveries(feedback.feedback_id, db_path)

    assert deliveries[0].delivery_id == delivery_id
    assert deliveries[0].status == "queued"
    assert deliveries[0].payload == {"reply": "处理好了"}


def test_clear_anonymous_jobs_removes_only_legacy_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    init_job_store(db_path)
    save_job(
        JobRecord(
            job_id="legacy123",
            status="done",
            message="旧任务",
            progress=100,
            created_at=1.0,
            updated_at=1.0,
        ),
        db_path,
    )
    save_job(
        JobRecord(
            job_id="owned123",
            status="done",
            message="新任务",
            progress=100,
            created_at=1.0,
            updated_at=1.0,
            user_id="user123",
        ),
        db_path,
    )

    assert clear_anonymous_jobs(db_path) == 1

    loaded = load_jobs(db_path)
    assert "legacy123" not in loaded
    assert "owned123" in loaded


def test_cleanup_children_older_than_skips_recent_and_named_paths(tmp_path: Path) -> None:
    old_file = tmp_path / "old.txt"
    recent_file = tmp_path / "recent.txt"
    skipped_dir = tmp_path / "keep"
    old_file.write_text("old", encoding="utf-8")
    recent_file.write_text("recent", encoding="utf-8")
    skipped_dir.mkdir()
    (skipped_dir / "nested.txt").write_text("nested", encoding="utf-8")

    old_time = 100.0
    recent_time = 300.0
    for path, modified_at in [(old_file, old_time), (recent_file, recent_time), (skipped_dir, old_time)]:
        path.touch()
        os.utime(path, (modified_at, modified_at))

    removed = cleanup_children_older_than(tmp_path, cutoff=200.0, skip_names={"keep"})

    assert removed == 1
    assert not old_file.exists()
    assert recent_file.exists()
    assert skipped_dir.exists()


def test_job_summary_uses_record_metadata() -> None:
    record = JobRecord(
        job_id="summary123",
        status="failed",
        message="失败",
        progress=100,
        created_at=10.0,
        updated_at=12.0,
        original_filename="bad.png",
    )

    summary = job_summary(record)

    assert summary.job_id == "summary123"
    assert summary.status == "failed"
    assert summary.original_filename == "bad.png"
    assert summary.dimensions == 0
