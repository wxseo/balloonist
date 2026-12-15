import pytest
from fastapi import HTTPException

from app import main
from app.auth import CurrentUser
from app.config import validate_auth_settings
from app.job_store import JobRecord


def test_check_api_key_allows_requests_when_not_configured(monkeypatch) -> None:
    monkeypatch.setattr(main, "API_KEY", "")

    main._check_api_key(None)


def test_check_api_key_rejects_missing_or_wrong_key(monkeypatch) -> None:
    monkeypatch.setattr(main, "API_KEY", "secret")

    with pytest.raises(HTTPException) as missing:
        main._check_api_key(None)
    with pytest.raises(HTTPException) as wrong:
        main._check_api_key("wrong")

    assert missing.value.status_code == 401
    assert wrong.value.status_code == 401


def test_check_api_key_accepts_matching_key(monkeypatch) -> None:
    monkeypatch.setattr(main, "API_KEY", "secret")

    main._check_api_key("secret")


def test_list_recent_jobs_only_returns_current_user_jobs(tmp_path, monkeypatch) -> None:
    user = CurrentUser(user_id="user-a", openid="openid-a")
    own = JobRecord(
        job_id="own123",
        status="done",
        message="完成",
        progress=100,
        created_at=1.0,
        updated_at=3.0,
        user_id=user.user_id,
        original_filename="own.png",
    )
    other = JobRecord(
        job_id="other123",
        status="done",
        message="完成",
        progress=100,
        created_at=1.0,
        updated_at=4.0,
        user_id="user-b",
        original_filename="other.png",
    )
    from app import job_store
    path = tmp_path / "jobs.sqlite3"
    job_store.init_job_store(path)
    for record in (own, other):
        job_store.save_job(record, path)
    monkeypatch.setattr(main, "recent_jobs", lambda *args: job_store.recent_jobs(*args, path))
    response = main.list_recent_jobs(user)

    assert [job.job_id for job in response.jobs] == ["own123"]
    assert response.total == 1


def test_owned_job_or_404_hides_other_users_job() -> None:
    record = JobRecord(
        job_id="private123",
        status="done",
        message="完成",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id="user-b",
    )
    with main.jobs_lock:
        previous = main.jobs.get(record.job_id)
        main.jobs[record.job_id] = record
    try:
        with pytest.raises(HTTPException) as exc:
            main.owned_job_or_404(record.job_id, CurrentUser(user_id="user-a", openid="openid-a"))
    finally:
        with main.jobs_lock:
            if previous is None:
                main.jobs.pop(record.job_id, None)
            else:
                main.jobs[record.job_id] = previous

    assert exc.value.status_code == 404


def test_delete_job_requires_current_user_ownership(monkeypatch) -> None:
    record = JobRecord(
        job_id="delete123",
        status="done",
        message="完成",
        progress=100,
        created_at=1.0,
        updated_at=2.0,
        user_id="user-a",
        upload_path="/tmp/delete123.png",
    )
    deleted: list[tuple[str, str | None]] = []
    monkeypatch.setattr(main, "delete_job_record", lambda job_id, upload_path=None: deleted.append((job_id, upload_path)) or True)
    with main.jobs_lock:
        previous = dict(main.jobs)
        main.jobs.clear()
        main.jobs[record.job_id] = record
    try:
        with pytest.raises(HTTPException) as exc:
            main.delete_job(record.job_id, CurrentUser(user_id="user-b", openid="openid-b"))
        response = main.delete_job(record.job_id, CurrentUser(user_id="user-a", openid="openid-a"))
    finally:
        with main.jobs_lock:
            main.jobs.clear()
            main.jobs.update(previous)

    assert exc.value.status_code == 404
    assert response == {"deleted": True}
    assert deleted == [("delete123", "/tmp/delete123.png")]


def test_require_app_user_returns_dev_user_when_auth_disabled(monkeypatch) -> None:
    monkeypatch.setattr(main, "AUTH_REQUIRED", False)

    user = main.require_app_user(object())

    assert user.user_id == "dev-local"


def test_secure_session_cookie_rejects_disabled_authentication() -> None:
    with pytest.raises(RuntimeError, match="不能关闭 AUTH_REQUIRED"):
        validate_auth_settings(auth_required=False, session_cookie_secure=True)

    validate_auth_settings(auth_required=True, session_cookie_secure=True)


def test_file_sha256_distinguishes_non_sample_upload(tmp_path) -> None:
    sample_path = tmp_path / "sample.png"
    matching_path = tmp_path / "matching.png"
    different_path = tmp_path / "different.png"
    sample_path.write_bytes(b"sample")
    matching_path.write_bytes(b"sample")
    different_path.write_bytes(b"other")

    assert main.file_sha256(sample_path) == main.file_sha256(matching_path)
    assert main.file_sha256(sample_path) != main.file_sha256(different_path)


def test_bundled_sample_drawing_is_outside_runtime_data_volume() -> None:
    assert main.SAMPLE_DRAWING_PATH.exists()
    assert main.SAMPLE_DRAWING_PATH.parent.name == "assets"


def test_sample_upload_content_rejects_different_file(monkeypatch, tmp_path) -> None:
    sample_path = tmp_path / "sample.png"
    upload_path = tmp_path / "upload.png"
    sample_path.write_bytes(b"sample")
    upload_path.write_bytes(b"different")
    monkeypatch.setattr(main, "SAMPLE_DRAWING_PATH", sample_path)

    with pytest.raises(HTTPException) as exc:
        main.validate_sample_upload_content(upload_path)

    assert exc.value.status_code == 403
    assert not upload_path.exists()
