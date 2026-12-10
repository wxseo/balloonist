from __future__ import annotations

import json
from time import time
from typing import Iterable

from app.config import DATABASE_URL
from app.job_store import JobRecord
from app.models import InspectionItemV2


def enabled() -> bool:
    return bool(DATABASE_URL)


def connect():
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("已配置 DATABASE_URL，但未安装 psycopg") from exc
    return psycopg.connect(DATABASE_URL)


def init_vnext_store() -> None:
    if not enabled():
        return
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs_v2 (
                    job_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    status TEXT NOT NULL,
                    message TEXT,
                    progress INTEGER NOT NULL,
                    original_filename TEXT,
                    upload_path TEXT,
                    selected_pages JSONB,
                    result JSONB,
                    created_at DOUBLE PRECISION NOT NULL,
                    updated_at DOUBLE PRECISION NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS inspection_items_v2 (
                    job_id TEXT NOT NULL REFERENCES jobs_v2(job_id) ON DELETE CASCADE,
                    item_id TEXT NOT NULL,
                    page INTEGER NOT NULL,
                    kind TEXT NOT NULL,
                    review_status TEXT,
                    item JSONB NOT NULL,
                    updated_at DOUBLE PRECISION NOT NULL,
                    PRIMARY KEY (job_id, item_id)
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS inspection_revisions_v2 (
                    revision_id BIGSERIAL PRIMARY KEY,
                    job_id TEXT NOT NULL REFERENCES jobs_v2(job_id) ON DELETE CASCADE,
                    user_id TEXT,
                    before_state JSONB NOT NULL,
                    after_state JSONB NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS model_versions (
                    component TEXT NOT NULL,
                    version TEXT NOT NULL,
                    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
                    created_at DOUBLE PRECISION NOT NULL,
                    PRIMARY KEY (component, version)
                )
                """
            )
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_revisions_v2_job ON inspection_revisions_v2(job_id, revision_id DESC)")


def sync_vnext_job(record: JobRecord, items: Iterable[InspectionItemV2] | None = None) -> None:
    if not enabled():
        return
    result_payload = record.result.model_dump(mode="json") if record.result else None
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO jobs_v2 (
                    job_id, user_id, status, message, progress, original_filename, upload_path,
                    selected_pages, result, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s)
                ON CONFLICT (job_id) DO UPDATE SET
                    user_id=EXCLUDED.user_id,
                    status=EXCLUDED.status,
                    message=EXCLUDED.message,
                    progress=EXCLUDED.progress,
                    original_filename=EXCLUDED.original_filename,
                    upload_path=EXCLUDED.upload_path,
                    selected_pages=EXCLUDED.selected_pages,
                    result=EXCLUDED.result,
                    updated_at=EXCLUDED.updated_at
                """,
                (
                    record.job_id,
                    record.user_id,
                    record.status,
                    record.message,
                    record.progress,
                    record.original_filename,
                    record.upload_path,
                    json.dumps(record.selected_pages),
                    json.dumps(result_payload, ensure_ascii=False) if result_payload is not None else None,
                    record.created_at,
                    record.updated_at,
                ),
            )
            if items is not None:
                replace_items(cursor, record.job_id, list(items))


def save_vnext_revision(
    record: JobRecord,
    user_id: str | None,
    before: dict,
    items: list[InspectionItemV2],
) -> None:
    if not enabled():
        return
    after = {"inspection_items_v2": [item.model_dump(mode="json") for item in items]}
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO inspection_revisions_v2 (job_id, user_id, before_state, after_state, created_at)
                VALUES (%s, %s, %s::jsonb, %s::jsonb, %s)
                """,
                (
                    record.job_id,
                    user_id,
                    json.dumps(before, ensure_ascii=False),
                    json.dumps(after, ensure_ascii=False),
                    time(),
                ),
            )
            replace_items(cursor, record.job_id, items)


def replace_items(cursor, job_id: str, items: list[InspectionItemV2]) -> None:
    cursor.execute("DELETE FROM inspection_items_v2 WHERE job_id = %s", (job_id,))
    if not items:
        return
    now = time()
    cursor.executemany(
        """
        INSERT INTO inspection_items_v2 (job_id, item_id, page, kind, review_status, item, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s)
        """,
        [
            (
                job_id,
                item.id,
                item.page,
                item.kind,
                item.review_status,
                json.dumps(item.model_dump(mode="json"), ensure_ascii=False),
                now,
            )
            for item in items
        ],
    )


def register_model_version(component: str, version: str, metadata: dict | None = None) -> None:
    if not enabled():
        return
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO model_versions (component, version, metadata, created_at)
                VALUES (%s, %s, %s::jsonb, %s)
                ON CONFLICT (component, version) DO UPDATE SET metadata=EXCLUDED.metadata
                """,
                (component, version, json.dumps(metadata or {}, ensure_ascii=False), time()),
            )
