from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
import json
from pathlib import Path
import shutil
import sqlite3
import zlib
from time import time
from typing import Any

from app.config import CACHE_DIR, JOB_DB_PATH, OUTPUT_DIR, UPLOAD_DIR
from app.models import FeedbackAttachment, FeedbackMessageRecord, FeedbackRecord, JobSummary, NotificationDeliveryRecord, PipelineResult, ProcessingOptions


@dataclass
class JobRecord:
    job_id: str
    status: str
    message: str
    progress: int
    created_at: float
    updated_at: float
    user_id: str | None = None
    original_filename: str | None = None
    upload_path: str | None = None
    result: PipelineResult | None = None
    annotation_state: dict | None = None
    options: ProcessingOptions | None = None
    is_sample_drawing: bool = False
    selected_pages: list[int] | None = None


@dataclass
class BatchRecord:
    batch_id: str
    name: str
    job_ids: list[str]
    created_at: float
    updated_at: float
    user_id: str | None = None


def init_job_store(db_path: Path = JOB_DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _transaction(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                message TEXT,
                progress INTEGER NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                user_id TEXT,
                original_filename TEXT,
                upload_path TEXT,
                result_json TEXT,
                annotation_state_json TEXT,
                options_json TEXT,
                is_sample_drawing INTEGER NOT NULL DEFAULT 0,
                selected_pages_json TEXT
            )
            """
        )
        ensure_column(connection, "jobs", "counts_json", "TEXT")
        ensure_column(connection, "jobs", "annotation_state_json", "TEXT")
        ensure_column(connection, "jobs", "options_json", "TEXT")
        ensure_column(connection, "jobs", "user_id", "TEXT")
        ensure_column(connection, "jobs", "is_sample_drawing", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(connection, "jobs", "selected_pages_json", "TEXT")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                rating TEXT NOT NULL,
                message TEXT,
                contact TEXT,
                created_at REAL NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback_attachments (
                attachment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                feedback_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                content_type TEXT,
                size INTEGER NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        ensure_column(connection, "feedback", "user_id", "TEXT")
        ensure_column(connection, "feedback", "status", "TEXT NOT NULL DEFAULT 'pending'")
        ensure_column(connection, "feedback", "assigned_admin_user_id", "TEXT")
        ensure_column(connection, "feedback", "updated_at", "REAL")
        ensure_column(connection, "feedback", "user_unread", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(connection, "feedback", "admin_unread", "INTEGER NOT NULL DEFAULT 1")
        connection.execute(
            """
            UPDATE feedback
            SET user_id = COALESCE(user_id, (SELECT jobs.user_id FROM jobs WHERE jobs.job_id = feedback.job_id)),
                updated_at = COALESCE(updated_at, created_at)
            WHERE user_id IS NULL OR updated_at IS NULL
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback_messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                feedback_id INTEGER NOT NULL,
                sender_user_id TEXT NOT NULL,
                sender_role TEXT NOT NULL,
                body TEXT NOT NULL,
                visibility TEXT NOT NULL DEFAULT 'public',
                created_at REAL NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS notification_deliveries (
                delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
                feedback_id INTEGER NOT NULL,
                message_id INTEGER,
                recipient_user_id TEXT NOT NULL,
                channel TEXT NOT NULL,
                status TEXT NOT NULL,
                payload_json TEXT NOT NULL DEFAULT '{}',
                error TEXT,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_audit_logs (
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_user_id TEXT NOT NULL,
                action TEXT NOT NULL,
                target_type TEXT NOT NULL,
                target_id TEXT NOT NULL,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                ip_address TEXT,
                user_agent TEXT,
                created_at REAL NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS annotation_revisions (
                revision_id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                user_id TEXT,
                before_json TEXT NOT NULL,
                after_json TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS batches (
                batch_id TEXT PRIMARY KEY,
                user_id TEXT,
                name TEXT NOT NULL,
                job_ids_json TEXT NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_jobs_user_updated ON jobs(user_id, updated_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_jobs_user_created ON jobs(user_id, created_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status_created ON jobs(status, created_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_audit_created ON admin_audit_logs(created_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_audit_target ON admin_audit_logs(target_type, target_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_feedback_user_updated ON feedback(user_id, updated_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_feedback_status_updated ON feedback(status, updated_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_feedback_messages_thread ON feedback_messages(feedback_id, created_at)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_annotation_revisions_job ON annotation_revisions(job_id, revision_id DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_batches_user_created ON batches(user_id, created_at DESC)")


def save_job(record: JobRecord, db_path: Path = JOB_DB_PATH) -> None:
    result_json = record.result.model_dump_json() if record.result is not None else None
    annotation_state_json = json.dumps(record.annotation_state or {}, ensure_ascii=False)
    options_json = record.options.model_dump_json() if record.options is not None else None
    with _transaction(db_path) as connection:
        connection.execute(
            """
            INSERT INTO jobs (
                job_id, status, message, progress, created_at, updated_at,
                user_id, original_filename, upload_path, result_json, annotation_state_json,
                options_json, is_sample_drawing, selected_pages_json, counts_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(job_id) DO UPDATE SET
                status=excluded.status,
                message=excluded.message,
                progress=excluded.progress,
                updated_at=excluded.updated_at,
                user_id=excluded.user_id,
                original_filename=excluded.original_filename,
                upload_path=excluded.upload_path,
                result_json=excluded.result_json,
                annotation_state_json=excluded.annotation_state_json,
                options_json=excluded.options_json,
                is_sample_drawing=excluded.is_sample_drawing,
                selected_pages_json=excluded.selected_pages_json,
                counts_json=excluded.counts_json
            """,
            (
                record.job_id,
                record.status,
                record.message,
                record.progress,
                record.created_at,
                record.updated_at,
                record.user_id,
                record.original_filename,
                record.upload_path,
                result_json,
                annotation_state_json,
                options_json,
                int(record.is_sample_drawing),
                json.dumps(record.selected_pages) if record.selected_pages is not None else None,
                _counts_json(record),
            ),
        )


def _encode_snapshot(state: dict) -> bytes:
    return zlib.compress(json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode(), 1)


def _decode_snapshot(value: bytes | str) -> dict:
    # Legacy TEXT rows remain readable alongside compressed SQLite BLOBs.
    return json.loads(zlib.decompress(value) if isinstance(value, bytes) else value)


class StaleAnnotationError(Exception):
    pass


def save_annotation_revision(
    job_id: str,
    user_id: str | None,
    before: dict[str, Any],
    after: dict[str, Any],
    record: JobRecord | None = None,
    *,
    created_at: float | None = None,
    db_path: Path = JOB_DB_PATH,
) -> int | None:
    if before == after:
        return None
    timestamp = time() if created_at is None else created_at
    with _transaction(db_path) as connection:
        if record is not None:
            # Guard against a stale writer across API processes. Roll back state and history together.
            changed = connection.execute(
                """UPDATE jobs SET annotation_state_json=?, counts_json=?, updated_at=?
                   WHERE job_id=? AND user_id IS ? AND updated_at=?""",
                (json.dumps(after, ensure_ascii=False), _counts_json(replace(record, annotation_state=after)),
                 timestamp, job_id, user_id, record.updated_at),
            )
            if not changed.rowcount:
                raise StaleAnnotationError(job_id)
        cursor = connection.execute(
            """
            INSERT INTO annotation_revisions (job_id, user_id, before_json, after_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                job_id,
                user_id,
                _encode_snapshot(before),
                _encode_snapshot(after),
                timestamp,
            ),
        )
        connection.execute(
            """DELETE FROM annotation_revisions
               WHERE job_id = ? AND revision_id < (
                   SELECT revision_id FROM annotation_revisions
                   WHERE job_id = ? ORDER BY revision_id DESC LIMIT 1 OFFSET 9
               )""",
            (job_id, job_id),
        )
    if record is not None:
        record.annotation_state = after
        record.updated_at = timestamp
    return int(cursor.lastrowid)


def list_annotation_revisions(
    job_id: str,
    *,
    limit: int = 100,
    db_path: Path = JOB_DB_PATH,
) -> list[dict[str, Any]]:
    if not db_path.exists():
        return []
    with _transaction(db_path) as connection:
        rows = connection.execute(
            """
            SELECT revision_id, job_id, user_id, before_json, after_json, created_at
            FROM annotation_revisions
            WHERE job_id = ?
            ORDER BY revision_id DESC
            LIMIT ?
            """,
            (job_id, max(1, min(limit, 500))),
        ).fetchall()
    return [
        {
            "revision_id": int(row["revision_id"]),
            "job_id": row["job_id"],
            "user_id": row["user_id"],
            "before": _decode_snapshot(row["before_json"]),
            "after": _decode_snapshot(row["after_json"]),
            "created_at": float(row["created_at"]),
        }
        for row in rows
    ]


def load_jobs(db_path: Path = JOB_DB_PATH, *, recover_interrupted: bool = True) -> dict[str, JobRecord]:
    if recover_interrupted:
        recover_interrupted_jobs(db_path)
    return _read_jobs(db_path)


def recover_interrupted_jobs(db_path: Path = JOB_DB_PATH) -> None:
    if db_path.exists():
        with _transaction(db_path) as connection:
            connection.execute(
                """UPDATE jobs SET status='failed', message=?, progress=100, updated_at=?
                   WHERE status IN ('queued','running')""",
                ("服务重启后任务已中断，请重新上传处理。", time()),
            )


def _read_jobs(db_path: Path, job_id: str | None = None, *, metadata=False, user_id=None) -> dict[str, JobRecord]:
    if not db_path.exists():
        return {}
    records = {}
    columns = ("NULL AS result_json, NULL AS annotation_state_json, NULL AS options_json" if metadata
               else "result_json, annotation_state_json, options_json")
    sql = f"""SELECT job_id, status, message, progress, created_at, updated_at,
                     user_id, original_filename, upload_path, {columns},
                     is_sample_drawing, selected_pages_json FROM jobs"""
    args = ()
    if job_id is not None:
        sql += " WHERE job_id = ?"
        args = (job_id,)
    elif user_id is not None:
        sql += " WHERE user_id = ?"
        args = (user_id,)
    with _transaction(db_path) as connection:
        rows = connection.execute(sql, args).fetchall()
    for row in rows:
        result = None
        annotation_state = {}
        options = None
        selected_pages = None
        if row["result_json"]:
            try:
                result = PipelineResult.model_validate(json.loads(row["result_json"]))
            except (json.JSONDecodeError, ValueError):
                result = None
        if row["annotation_state_json"]:
            try:
                annotation_state = json.loads(row["annotation_state_json"])
            except (json.JSONDecodeError, TypeError):
                annotation_state = {}
        if row["options_json"]:
            try:
                options = ProcessingOptions.model_validate(json.loads(row["options_json"]))
            except (json.JSONDecodeError, ValueError):
                options = None
        if row["selected_pages_json"]:
            try:
                selected_pages = [int(page) for page in json.loads(row["selected_pages_json"])]
            except (json.JSONDecodeError, TypeError, ValueError):
                selected_pages = None
        status = row["status"]
        message = row["message"] or ""
        progress = int(row["progress"])
        records[row["job_id"]] = JobRecord(
            job_id=row["job_id"],
            status=status,
            message=message,
            progress=progress,
            created_at=float(row["created_at"]),
            updated_at=float(row["updated_at"]),
            user_id=row["user_id"],
            original_filename=row["original_filename"],
            upload_path=row["upload_path"],
            result=result,
            annotation_state=annotation_state,
            options=options,
            is_sample_drawing=bool(row["is_sample_drawing"]),
            selected_pages=selected_pages,
        )
    return records


def load_job(job_id: str, db_path: Path = JOB_DB_PATH) -> JobRecord | None:
    return _read_jobs(db_path, job_id).get(job_id)


def job_metadata(user_id: str | None = None, db_path: Path = JOB_DB_PATH) -> dict[str, JobRecord]:
    return _read_jobs(db_path, metadata=True, user_id=user_id)


def _counts_json(record: JobRecord) -> str:
    return job_summary(record).model_dump_json(include={"pages", "dimensions", "gdt_dimensions", "notes", "total_inspection_items"})


def recent_jobs(user_id: str, limit: int, offset: int, db_path: Path = JOB_DB_PATH) -> tuple[list[JobSummary], int]:
    with connect(db_path) as db:
        total = db.execute("SELECT count(*) FROM jobs WHERE user_id=?", (user_id,)).fetchone()[0]
        rows = db.execute(
            """SELECT job_id, user_id, status, message, progress, original_filename, is_sample_drawing,
                      created_at, updated_at, counts_json FROM jobs WHERE user_id=?
               ORDER BY updated_at DESC LIMIT ? OFFSET ?""",
            (user_id, limit, offset),
        ).fetchall()
    return [summary for row in rows if (summary := summary_from_row(row, db_path))], total


def summary_from_row(row: sqlite3.Row, db_path: Path = JOB_DB_PATH) -> JobSummary | None:
    counts = row["counts_json"]
    if counts is None:
        # Upgrade old jobs only as they are displayed. Never load a whole page of results.
        record = load_job(row["job_id"], db_path)
        if record is None or record.user_id != row["user_id"]:
            return None
        counts = _counts_json(record)
        with connect(db_path) as db:
            db.execute("UPDATE jobs SET counts_json=? WHERE job_id=? AND counts_json IS NULL AND updated_at=?",
                       (counts, record.job_id, record.updated_at))
    return JobSummary(**dict(row), **json.loads(counts))


def clear_anonymous_jobs(db_path: Path = JOB_DB_PATH) -> int:
    if not db_path.exists():
        return 0
    with _transaction(db_path) as connection:
        rows = connection.execute(
            """
            SELECT job_id, upload_path
            FROM jobs
            WHERE user_id IS NULL OR user_id = ''
            """
        ).fetchall()
        job_ids = [row["job_id"] for row in rows]
        upload_paths = [row["upload_path"] for row in rows if row["upload_path"]]
        if not job_ids:
            return 0
        placeholders = ",".join("?" for _ in job_ids)
        feedback_rows = connection.execute(
            f"SELECT feedback_id FROM feedback WHERE job_id IN ({placeholders})",
            job_ids,
        ).fetchall()
        feedback_ids = [int(row["feedback_id"]) for row in feedback_rows]
        if feedback_ids:
            feedback_placeholders = ",".join("?" for _ in feedback_ids)
            connection.execute(
                f"DELETE FROM feedback_attachments WHERE feedback_id IN ({feedback_placeholders})",
                feedback_ids,
            )
            connection.execute(f"DELETE FROM feedback_messages WHERE feedback_id IN ({feedback_placeholders})", feedback_ids)
            connection.execute(f"DELETE FROM notification_deliveries WHERE feedback_id IN ({feedback_placeholders})", feedback_ids)
        connection.execute(f"DELETE FROM feedback WHERE job_id IN ({placeholders})", job_ids)
        connection.execute(f"DELETE FROM annotation_revisions WHERE job_id IN ({placeholders})", job_ids)
        connection.execute(f"DELETE FROM jobs WHERE job_id IN ({placeholders})", job_ids)
    for upload_path in upload_paths:
        try:
            Path(upload_path).unlink(missing_ok=True)
        except OSError:
            pass
    for job_id in job_ids:
        try:
            shutil.rmtree(OUTPUT_DIR / job_id)
        except OSError:
            pass
    return len(job_ids)


def delete_job_record(job_id: str, upload_path: str | None = None, db_path: Path = JOB_DB_PATH) -> bool:
    deleted = False
    if db_path.exists():
        with _transaction(db_path) as connection:
            feedback_rows = connection.execute(
                "SELECT feedback_id FROM feedback WHERE job_id = ?",
                (job_id,),
            ).fetchall()
            feedback_ids = [int(row["feedback_id"]) for row in feedback_rows]
            if feedback_ids:
                placeholders = ",".join("?" for _ in feedback_ids)
                connection.execute(
                    f"DELETE FROM feedback_attachments WHERE feedback_id IN ({placeholders})",
                    feedback_ids,
                )
                connection.execute(f"DELETE FROM feedback_messages WHERE feedback_id IN ({placeholders})", feedback_ids)
                connection.execute(f"DELETE FROM notification_deliveries WHERE feedback_id IN ({placeholders})", feedback_ids)
            connection.execute("DELETE FROM feedback WHERE job_id = ?", (job_id,))
            connection.execute("DELETE FROM annotation_revisions WHERE job_id = ?", (job_id,))
            cursor = connection.execute("DELETE FROM jobs WHERE job_id = ?", (job_id,))
            deleted = cursor.rowcount > 0
    if upload_path:
        try:
            Path(upload_path).unlink(missing_ok=True)
        except OSError:
            pass
    try:
        shutil.rmtree(OUTPUT_DIR / job_id)
    except OSError:
        pass
    return deleted


def cleanup_old_files(job_retention_seconds: int, cache_retention_seconds: int, now: float | None = None) -> dict[str, int]:
    current_time = now or time()
    removed = {
        "uploads": cleanup_children_older_than(UPLOAD_DIR, current_time - job_retention_seconds),
        "outputs": cleanup_children_older_than(OUTPUT_DIR, current_time - job_retention_seconds, skip_names={"ocr-cache"}),
        "cache": cleanup_children_older_than(CACHE_DIR, current_time - cache_retention_seconds),
    }
    return removed


def cleanup_children_older_than(path: Path, cutoff: float, skip_names: set[str] | None = None) -> int:
    if not path.exists():
        return 0
    skip_names = skip_names or set()
    removed = 0
    for child in path.iterdir():
        if child.name in skip_names:
            continue
        try:
            modified_at = child.stat().st_mtime
        except OSError:
            continue
        if modified_at >= cutoff:
            continue
        try:
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
            removed += 1
        except OSError:
            continue
    return removed


def job_summary(record: JobRecord) -> JobSummary:
    pages = 0
    dimensions = 0
    gdt_dimensions = 0
    notes = 0
    if record.result is not None:
        pages = record.result.pages
        dimensions = len(record.result.dimensions)
        gdt_dimensions = len(record.result.gdt_dimensions)
        notes = sum(1 for item in record.result.characteristics if item.type == "note")
    if record.annotation_state and isinstance(record.annotation_state.get("gdt_dimensions"), list):
        saved_items = record.annotation_state["gdt_dimensions"]
        gdt_dimensions = len(saved_items)
        notes = sum(
            1
            for item in saved_items
            if isinstance(item, dict)
            and (
                str(item.get("annotation_type") or "").lower() == "note"
                or str(item.get("category") or "").lower().endswith("_note")
            )
        )
    return JobSummary(
        job_id=record.job_id,
        status=record.status,
        message=record.message,
        progress=record.progress,
        original_filename=record.original_filename,
        is_sample_drawing=record.is_sample_drawing,
        created_at=record.created_at,
        updated_at=record.updated_at,
        pages=pages,
        dimensions=dimensions,
        gdt_dimensions=gdt_dimensions,
        notes=notes,
        total_inspection_items=gdt_dimensions,
    )


def save_feedback(
    job_id: str,
    rating: str,
    message: str = "",
    contact: str = "",
    user_id: str | None = None,
    created_at: float | None = None,
    db_path: Path = JOB_DB_PATH,
) -> FeedbackRecord:
    created = time() if created_at is None else created_at
    with _transaction(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO feedback (
                job_id, user_id, rating, message, contact, created_at, updated_at,
                status, user_unread, admin_unread
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', 0, 1)
            """,
            (job_id, user_id, rating, message, contact, created, created),
        )
        feedback_id = int(cursor.lastrowid)
    return FeedbackRecord(
        feedback_id=feedback_id,
        job_id=job_id,
        user_id=user_id,
        rating=rating,
        message=message,
        contact=contact,
        created_at=created,
        updated_at=created,
    )


def save_feedback_attachment(
    feedback_id: int,
    name: str,
    content_type: str,
    size: int,
    created_at: float | None = None,
    db_path: Path = JOB_DB_PATH,
) -> FeedbackAttachment:
    created = time() if created_at is None else created_at
    with _transaction(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO feedback_attachments (feedback_id, name, content_type, size, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (feedback_id, name, content_type, size, created),
        )
        attachment_id = int(cursor.lastrowid)
    return FeedbackAttachment(
        attachment_id=attachment_id,
        name=name,
        content_type=content_type,
        size=size,
    )


def get_feedback(feedback_id: int, db_path: Path = JOB_DB_PATH) -> FeedbackRecord | None:
    if not db_path.exists():
        return None
    with _transaction(db_path) as connection:
        row = connection.execute(
            """
            SELECT feedback_id, job_id, user_id, rating, message, contact, created_at,
                   updated_at, status, assigned_admin_user_id, user_unread, admin_unread
            FROM feedback
            WHERE feedback_id = ?
            """,
            (feedback_id,),
        ).fetchone()
        attachments = feedback_attachments_by_feedback_id(connection, [feedback_id])
        messages = feedback_messages_by_feedback_id(connection, [feedback_id])
    return feedback_record_from_row(
        row,
        attachments.get(feedback_id, []),
        messages.get(feedback_id, []),
    ) if row else None


def list_feedback(db_path: Path = JOB_DB_PATH) -> list[FeedbackRecord]:
    if not db_path.exists():
        return []
    with _transaction(db_path) as connection:
        rows = connection.execute(
            """
            SELECT feedback_id, job_id, user_id, rating, message, contact, created_at,
                   updated_at, status, assigned_admin_user_id, user_unread, admin_unread
            FROM feedback
            ORDER BY updated_at DESC, feedback_id DESC
            """
        ).fetchall()
        attachments = feedback_attachments_by_feedback_id(
            connection,
            [int(row["feedback_id"]) for row in rows],
        )
        messages = feedback_messages_by_feedback_id(
            connection,
            [int(row["feedback_id"]) for row in rows],
        )
    return [
        feedback_record_from_row(
            row,
            attachments.get(int(row["feedback_id"]), []),
            messages.get(int(row["feedback_id"]), []),
        )
        for row in rows
    ]


def feedback_attachments_by_feedback_id(
    connection: sqlite3.Connection,
    feedback_ids: list[int],
) -> dict[int, list[FeedbackAttachment]]:
    if not feedback_ids:
        return {}
    placeholders = ", ".join("?" for _ in feedback_ids)
    rows = connection.execute(
        f"""
        SELECT attachment_id, feedback_id, name, content_type, size
        FROM feedback_attachments
        WHERE feedback_id IN ({placeholders})
        ORDER BY attachment_id ASC
        """,
        feedback_ids,
    ).fetchall()
    attachments: dict[int, list[FeedbackAttachment]] = {}
    for row in rows:
        attachments.setdefault(int(row["feedback_id"]), []).append(
            FeedbackAttachment(
                attachment_id=int(row["attachment_id"]),
                name=row["name"],
                content_type=row["content_type"] or "",
                size=int(row["size"]),
            )
        )
    return attachments


def feedback_messages_by_feedback_id(
    connection: sqlite3.Connection,
    feedback_ids: list[int],
) -> dict[int, list[FeedbackMessageRecord]]:
    if not feedback_ids:
        return {}
    placeholders = ", ".join("?" for _ in feedback_ids)
    rows = connection.execute(
        f"""
        SELECT message_id, feedback_id, sender_user_id, sender_role, body, visibility, created_at
        FROM feedback_messages
        WHERE feedback_id IN ({placeholders})
        ORDER BY created_at ASC, message_id ASC
        """,
        feedback_ids,
    ).fetchall()
    messages: dict[int, list[FeedbackMessageRecord]] = {}
    for row in rows:
        feedback_id = int(row["feedback_id"])
        messages.setdefault(feedback_id, []).append(
            FeedbackMessageRecord(
                message_id=int(row["message_id"]),
                feedback_id=feedback_id,
                sender_user_id=row["sender_user_id"],
                sender_role=row["sender_role"],
                body=row["body"],
                visibility=row["visibility"],
                created_at=float(row["created_at"]),
            )
        )
    return messages


def save_feedback_message(
    feedback_id: int,
    sender_user_id: str,
    sender_role: str,
    body: str,
    *,
    visibility: str = "public",
    created_at: float | None = None,
    db_path: Path = JOB_DB_PATH,
) -> FeedbackMessageRecord:
    created = time() if created_at is None else created_at
    with _transaction(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO feedback_messages (
                feedback_id, sender_user_id, sender_role, body, visibility, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (feedback_id, sender_user_id, sender_role, body, visibility, created),
        )
        if sender_role == "admin" and visibility == "public":
            connection.execute(
                """
                UPDATE feedback
                SET updated_at = ?, user_unread = 1, admin_unread = 0
                WHERE feedback_id = ?
                """,
                (created, feedback_id),
            )
        elif sender_role == "user":
            connection.execute(
                """
                UPDATE feedback
                SET updated_at = ?, user_unread = 0, admin_unread = 1
                WHERE feedback_id = ?
                """,
                (created, feedback_id),
            )
        else:
            connection.execute(
                "UPDATE feedback SET updated_at = ?, admin_unread = 0 WHERE feedback_id = ?",
                (created, feedback_id),
            )
        message_id = int(cursor.lastrowid)
    return FeedbackMessageRecord(
        message_id=message_id,
        feedback_id=feedback_id,
        sender_user_id=sender_user_id,
        sender_role=sender_role,
        body=body,
        visibility=visibility,
        created_at=created,
    )


def update_feedback_thread(
    feedback_id: int,
    *,
    status: str | None = None,
    assigned_admin_user_id: str | None = None,
    update_assignee: bool = False,
    db_path: Path = JOB_DB_PATH,
) -> FeedbackRecord | None:
    assignments: list[str] = []
    values: list[Any] = []
    if status is not None:
        assignments.append("status = ?")
        values.append(status)
    if update_assignee:
        assignments.append("assigned_admin_user_id = ?")
        values.append(assigned_admin_user_id)
    if assignments:
        assignments.append("updated_at = ?")
        values.append(time())
        values.append(feedback_id)
        with _transaction(db_path) as connection:
            connection.execute(f"UPDATE feedback SET {', '.join(assignments)} WHERE feedback_id = ?", values)
    return get_feedback(feedback_id, db_path)


def mark_feedback_read(feedback_id: int, reader_role: str, db_path: Path = JOB_DB_PATH) -> None:
    column = "user_unread" if reader_role == "user" else "admin_unread"
    with _transaction(db_path) as connection:
        connection.execute(f"UPDATE feedback SET {column} = 0 WHERE feedback_id = ?", (feedback_id,))


def list_feedback_for_user(user_id: str, db_path: Path = JOB_DB_PATH) -> list[FeedbackRecord]:
    return [record for record in list_feedback(db_path) if record.user_id == user_id]


def create_notification_delivery(
    feedback_id: int,
    message_id: int,
    recipient_user_id: str,
    *,
    status: str = "queued",
    payload: dict[str, Any] | None = None,
    created_at: float | None = None,
    db_path: Path = JOB_DB_PATH,
) -> int:
    created = time() if created_at is None else created_at
    with _transaction(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO notification_deliveries (
                feedback_id, message_id, recipient_user_id, channel, status,
                payload_json, error, created_at, updated_at
            )
            VALUES (?, ?, ?, 'wechat_template', ?, ?, NULL, ?, ?)
            """,
            (
                feedback_id,
                message_id,
                recipient_user_id,
                status,
                json.dumps(payload or {}, ensure_ascii=False),
                created,
                created,
            ),
        )
    return int(cursor.lastrowid)


def update_notification_delivery(
    delivery_id: int,
    status: str,
    *,
    error: str = "",
    payload: dict[str, Any] | None = None,
    db_path: Path = JOB_DB_PATH,
) -> None:
    assignments = ["status = ?", "error = ?", "updated_at = ?"]
    values: list[Any] = [status, error or None, time()]
    if payload is not None:
        assignments.append("payload_json = ?")
        values.append(json.dumps(payload, ensure_ascii=False))
    values.append(delivery_id)
    with _transaction(db_path) as connection:
        connection.execute(
            f"UPDATE notification_deliveries SET {', '.join(assignments)} WHERE delivery_id = ?",
            values,
        )


def list_notification_deliveries(
    feedback_id: int,
    db_path: Path = JOB_DB_PATH,
) -> list[NotificationDeliveryRecord]:
    with _transaction(db_path) as connection:
        rows = connection.execute(
            """
            SELECT delivery_id, feedback_id, message_id, recipient_user_id, channel, status,
                   payload_json, error, created_at, updated_at
            FROM notification_deliveries
            WHERE feedback_id = ?
            ORDER BY created_at DESC, delivery_id DESC
            """,
            (feedback_id,),
        ).fetchall()
    return [notification_delivery_from_row(row) for row in rows]


def get_notification_delivery(
    delivery_id: int,
    db_path: Path = JOB_DB_PATH,
) -> NotificationDeliveryRecord | None:
    with _transaction(db_path) as connection:
        row = connection.execute(
            """
            SELECT delivery_id, feedback_id, message_id, recipient_user_id, channel, status,
                   payload_json, error, created_at, updated_at
            FROM notification_deliveries
            WHERE delivery_id = ?
            """,
            (delivery_id,),
        ).fetchone()
    return notification_delivery_from_row(row) if row else None


def notification_delivery_from_row(row: sqlite3.Row) -> NotificationDeliveryRecord:
    return NotificationDeliveryRecord(
        delivery_id=int(row["delivery_id"]),
        feedback_id=int(row["feedback_id"]),
        message_id=int(row["message_id"]) if row["message_id"] is not None else None,
        recipient_user_id=row["recipient_user_id"],
        channel=row["channel"],
        status=row["status"],
        payload=json.loads(row["payload_json"] or "{}"),
        error=row["error"] or "",
        created_at=float(row["created_at"]),
        updated_at=float(row["updated_at"]),
    )


def feedback_record_from_row(
    row: sqlite3.Row,
    attachments: list[FeedbackAttachment] | None = None,
    messages: list[FeedbackMessageRecord] | None = None,
) -> FeedbackRecord:
    return FeedbackRecord(
        feedback_id=int(row["feedback_id"]),
        job_id=row["job_id"],
        user_id=row["user_id"],
        rating=row["rating"],
        message=row["message"] or "",
        contact=row["contact"] or "",
        attachments=attachments or [],
        created_at=float(row["created_at"]),
        updated_at=float(row["updated_at"] or row["created_at"]),
        status=row["status"] or "pending",
        assigned_admin_user_id=row["assigned_admin_user_id"],
        user_unread=bool(row["user_unread"]),
        admin_unread=bool(row["admin_unread"]),
        messages=messages or [],
    )


def record_admin_audit(
    actor_user_id: str,
    action: str,
    target_type: str,
    target_id: str,
    *,
    metadata: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    created_at: float | None = None,
    db_path: Path = JOB_DB_PATH,
) -> int:
    created = time() if created_at is None else created_at
    with _transaction(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO admin_audit_logs (
                actor_user_id, action, target_type, target_id,
                metadata_json, ip_address, user_agent, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                actor_user_id,
                action,
                target_type,
                target_id,
                json.dumps(metadata or {}, ensure_ascii=False),
                ip_address,
                user_agent,
                created,
            ),
        )
    return int(cursor.lastrowid)


def list_admin_audit(db_path: Path = JOB_DB_PATH, limit: int = 100) -> list[dict[str, Any]]:
    if not db_path.exists():
        return []
    with _transaction(db_path) as connection:
        rows = connection.execute(
            """
            SELECT audit_id, actor_user_id, action, target_type, target_id,
                   metadata_json, ip_address, user_agent, created_at
            FROM admin_audit_logs
            ORDER BY created_at DESC, audit_id DESC
            LIMIT ?
            """,
            (max(1, min(limit, 500)),),
        ).fetchall()
    return [
        {
            "audit_id": int(row["audit_id"]),
            "actor_user_id": row["actor_user_id"],
            "action": row["action"],
            "target_type": row["target_type"],
            "target_id": row["target_id"],
            "metadata": json.loads(row["metadata_json"] or "{}"),
            "ip_address": row["ip_address"] or "",
            "user_agent": row["user_agent"] or "",
            "created_at": float(row["created_at"]),
        }
        for row in rows
    ]


def connect(db_path: Path = JOB_DB_PATH) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _transaction(db_path: Path):
    # SQLite's context manager commits or rolls back but leaves the file open.
    with closing(connect(db_path)) as connection, connection:
        yield connection


def save_batch(record: BatchRecord, db_path: Path = JOB_DB_PATH) -> None:
    init_job_store(db_path)
    with _transaction(db_path) as connection:
        connection.execute(
            """
            INSERT INTO batches (batch_id, user_id, name, job_ids_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(batch_id) DO UPDATE SET
                user_id = excluded.user_id,
                name = excluded.name,
                job_ids_json = excluded.job_ids_json,
                updated_at = excluded.updated_at
            """,
            (
                record.batch_id,
                record.user_id,
                record.name,
                json.dumps(record.job_ids, ensure_ascii=False),
                record.created_at,
                record.updated_at,
            ),
        )


def load_batch(batch_id: str, db_path: Path = JOB_DB_PATH) -> BatchRecord | None:
    if not db_path.exists():
        return None
    init_job_store(db_path)
    with _transaction(db_path) as connection:
        row = connection.execute(
            "SELECT batch_id, user_id, name, job_ids_json, created_at, updated_at FROM batches WHERE batch_id = ?",
            (batch_id,),
        ).fetchone()
    if row is None:
        return None
    try:
        job_ids = json.loads(row["job_ids_json"] or "[]")
    except Exception:
        job_ids = []
    return BatchRecord(
        batch_id=str(row["batch_id"]),
        user_id=row["user_id"],
        name=str(row["name"] or ""),
        job_ids=[str(j) for j in job_ids if j],
        created_at=float(row["created_at"]),
        updated_at=float(row["updated_at"]),
    )


def load_batches(
    db_path: Path = JOB_DB_PATH,
    *,
    user_id: str | None = None,
    limit: int = 50,
) -> list[BatchRecord]:
    if not db_path.exists():
        return []
    init_job_store(db_path)
    with _transaction(db_path) as connection:
        if user_id is not None:
            rows = connection.execute(
                """
                SELECT batch_id, user_id, name, job_ids_json, created_at, updated_at
                FROM batches
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (user_id, max(1, min(limit, 200))),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT batch_id, user_id, name, job_ids_json, created_at, updated_at
                FROM batches
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (max(1, min(limit, 200)),),
            ).fetchall()
    result: list[BatchRecord] = []
    for row in rows:
        try:
            job_ids = json.loads(row["job_ids_json"] or "[]")
        except Exception:
            job_ids = []
        result.append(
            BatchRecord(
                batch_id=str(row["batch_id"]),
                user_id=row["user_id"],
                name=str(row["name"] or ""),
                job_ids=[str(j) for j in job_ids if j],
                created_at=float(row["created_at"]),
                updated_at=float(row["updated_at"]),
            )
        )
    return result


def ensure_column(connection: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {row["name"] for row in connection.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in columns:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
