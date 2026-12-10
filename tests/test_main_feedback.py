import asyncio
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import HTTPException, UploadFile

from app import main
from app.auth import CurrentUser
from app.job_store import JobRecord
from app.models import FeedbackAttachment, FeedbackMessageRecord, FeedbackMessageRequest, FeedbackRecord, FeedbackRequest


def test_submit_feedback_accepts_failed_job(monkeypatch) -> None:
    user = CurrentUser(user_id="user123", openid="openid123")
    saved = {}

    def fake_save_feedback(job_id: str, rating: str, message: str, contact: str, user_id: str | None = None) -> FeedbackRecord:
        saved.update({"job_id": job_id, "rating": rating, "message": message, "contact": contact, "user_id": user_id})
        return FeedbackRecord(
            feedback_id=1,
            job_id=job_id,
            rating=rating,
            message=message,
            contact=contact,
            created_at=123.0,
        )

    monkeypatch.setattr(main, "save_feedback", fake_save_feedback)
    record = JobRecord(
        job_id="failed123",
        status="failed",
        message="OCR 超过 90 秒未完成。",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id=user.user_id,
        original_filename="drawing.png",
        upload_path="/tmp/drawing.png",
    )

    with main.jobs_lock:
        previous = main.jobs.get(record.job_id)
        main.jobs[record.job_id] = record
    try:
        response = main.submit_feedback(
            record.job_id,
            FeedbackRequest(rating="bad", message="识别失败", contact="tester@example.com"),
            user,
        )
    finally:
        with main.jobs_lock:
            if previous is None:
                main.jobs.pop(record.job_id, None)
            else:
                main.jobs[record.job_id] = previous

    assert response.feedback.job_id == record.job_id
    assert saved == {
        "job_id": record.job_id,
        "rating": "bad",
        "message": "识别失败",
        "contact": "tester@example.com",
        "user_id": "user123",
    }


def test_submit_feedback_requires_message_for_bad_rating(monkeypatch) -> None:
    user = CurrentUser(user_id="user123", openid="openid123")
    record = JobRecord(
        job_id="badempty123",
        status="done",
        message="处理完成。",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id=user.user_id,
        original_filename="drawing.png",
    )

    with main.jobs_lock:
        previous = main.jobs.get(record.job_id)
        main.jobs[record.job_id] = record
    try:
        with pytest.raises(HTTPException) as exc:
            main.submit_feedback(record.job_id, FeedbackRequest(rating="bad", message="   ", contact=""), user)
    finally:
        with main.jobs_lock:
            if previous is None:
                main.jobs.pop(record.job_id, None)
            else:
                main.jobs[record.job_id] = previous

    assert exc.value.status_code == 400
    assert "问题描述" in exc.value.detail


def test_upload_feedback_attachment_saves_image(monkeypatch, tmp_path: Path) -> None:
    user = CurrentUser(user_id="user123", openid="openid123")
    feedback = FeedbackRecord(
        feedback_id=1,
        job_id="done123",
        rating="ok",
        created_at=123.0,
    )
    saved = {}

    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(main, "get_feedback", lambda feedback_id: feedback)
    monkeypatch.setattr(main, "owned_job_or_404", lambda job_id, current_user: None)
    monkeypatch.setattr(
        main,
        "save_feedback_attachment",
        lambda feedback_id, name, content_type, size: saved.update(
            {"feedback_id": feedback_id, "name": name, "content_type": content_type, "size": size}
        ),
    )
    attachment = UploadFile(file=BytesIO(b"image bytes"), filename="screen.gif", headers={"content-type": "image/gif"})

    response = asyncio.run(main.upload_feedback_attachment(feedback.feedback_id, user, attachment))

    stored_files = list((tmp_path / feedback.job_id / "feedback").glob("*.gif"))
    assert response.feedback.feedback_id == feedback.feedback_id
    assert len(stored_files) == 1
    assert stored_files[0].read_bytes() == b"image bytes"
    assert saved == {
        "feedback_id": feedback.feedback_id,
        "name": "screen.gif",
        "content_type": "image/gif",
        "size": len(b"image bytes"),
    }


def test_upload_feedback_attachment_limits_image_count(monkeypatch) -> None:
    user = CurrentUser(user_id="user123", openid="openid123")
    feedback = FeedbackRecord(
        feedback_id=1,
        job_id="done123",
        rating="ok",
        attachments=[FeedbackAttachment(attachment_id=index, name=f"{index}.png") for index in range(1, 6)],
        created_at=123.0,
    )

    monkeypatch.setattr(main, "get_feedback", lambda feedback_id: feedback)
    monkeypatch.setattr(main, "owned_job_or_404", lambda job_id, current_user: None)
    attachment = UploadFile(file=BytesIO(b"image bytes"), filename="screen.png", headers={"content-type": "image/png"})

    with pytest.raises(HTTPException, match="最多上传 5 张") as exc:
        asyncio.run(main.upload_feedback_attachment(feedback.feedback_id, user, attachment))

    assert exc.value.status_code == 400


def test_list_trial_feedback_applies_limit(monkeypatch) -> None:
    records = [
        FeedbackRecord(
            feedback_id=index,
            job_id=f"job{index}",
            rating="ok",
            message=f"message {index}",
            contact="",
            created_at=float(index),
        )
        for index in range(1, 4)
    ]

    monkeypatch.setattr(main, "API_KEY", "")
    monkeypatch.setattr(main, "list_feedback", lambda: records)
    record = JobRecord(
        job_id="job1",
        status="failed",
        message="OCR 失败",
        progress=100,
        created_at=10.0,
        updated_at=11.0,
        original_filename="failed-drawing.png",
        upload_path="/tmp/failed-drawing.png",
    )

    with main.jobs_lock:
        previous = main.jobs.get(record.job_id)
        main.jobs[record.job_id] = record
    try:
        response = main.list_trial_feedback(limit=2)
    finally:
        with main.jobs_lock:
            if previous is None:
                main.jobs.pop(record.job_id, None)
            else:
                main.jobs[record.job_id] = previous

    assert [item.feedback_id for item in response.feedback] == [1, 2]
    assert response.feedback[0].job is not None
    assert response.feedback[0].job.original_filename == "failed-drawing.png"
    assert response.feedback[0].job.status == "failed"
    assert response.feedback[1].job is None


def test_public_feedback_hides_internal_notes_and_assignee() -> None:
    record = FeedbackRecord(
        feedback_id=7,
        job_id="job7",
        user_id="user7",
        rating="bad",
        assigned_admin_user_id="admin-secret",
        created_at=10,
        messages=[
            FeedbackMessageRecord(message_id=1, feedback_id=7, sender_user_id="admin", sender_role="admin", body="公开回复", created_at=11),
            FeedbackMessageRecord(message_id=2, feedback_id=7, sender_user_id="admin", sender_role="admin", body="内部备注", visibility="internal", created_at=12),
        ],
    )

    visible = main.public_feedback_record(record)

    assert visible.assigned_admin_user_id is None
    assert [message.body for message in visible.messages] == ["公开回复"]


def test_user_reply_reopens_resolved_feedback(monkeypatch) -> None:
    user = CurrentUser(user_id="user7")
    record = FeedbackRecord(feedback_id=7, job_id="job7", user_id=user.user_id, rating="bad", status="resolved", created_at=10)
    calls = []
    monkeypatch.setattr(main, "user_feedback_or_404", lambda feedback_id, current_user: record)
    monkeypatch.setattr(main, "save_feedback_message", lambda *args, **kwargs: calls.append("message"))
    monkeypatch.setattr(main, "update_feedback_thread", lambda feedback_id, status: calls.append(status))
    monkeypatch.setattr(main, "get_feedback", lambda feedback_id: record.model_copy(update={"status": "pending"}))

    response = main.user_reply_feedback(7, FeedbackMessageRequest(body="问题还在"), user)

    assert calls == ["message", "pending"]
    assert response.feedback.status == "pending"
