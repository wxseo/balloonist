from __future__ import annotations

from pathlib import Path
from time import time

from celery import Celery

from app.artifact_store import archive_job_artifacts
from app.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND
from app.error_advice import user_facing_error
from app.job_store import load_job, save_job
from app.models import ProcessingOptions
from app.pipeline import process_drawing
from app.vnext import inspection_items_from_hits, page_sizes_from_artifacts
from app.vnext_store import init_vnext_store, sync_vnext_job


celery_app = Celery("drawing_ocr", broker=CELERY_BROKER_URL, backend=CELERY_RESULT_BACKEND)
celery_app.conf.update(
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={"drawing_ocr.process_job": {"queue": "gpu"}},
)
init_vnext_store()


@celery_app.task(name="drawing_ocr.process_job")
def process_job_task(
    job_id: str,
    upload_path: str,
    original_filename: str,
    options: dict,
    selected_pages: list[int] | None = None,
) -> None:
    record = load_job(job_id)
    if record is None:
        return

    def update(status: str, message: str, progress: int, result=None) -> None:
        record.status = status
        record.message = message
        record.progress = progress
        record.updated_at = time()
        if result is not None:
            record.result = result
        save_job(record)
        items = None
        if record.result is not None:
            items = inspection_items_from_hits(
                record.result.gdt_dimensions,
                page_sizes_from_artifacts(record.result.page_artifacts),
            )
        sync_vnext_job(record, items)

    update("running", "正在加载文件。", 20)
    path = Path(upload_path)
    processing_options = ProcessingOptions.model_validate(options)
    try:
        result = process_drawing(
            path,
            original_filename,
            processing_options,
            job_id=job_id,
            progress_callback=lambda message, progress: update("running", message, progress),
            partial_result_callback=lambda partial, message, progress: update("running", message, progress, partial),
            selected_pages=selected_pages,
        )
        archive_job_artifacts(job_id, path, result)
    except Exception as exc:
        update("failed", user_facing_error(exc), 100)
        return
    update("done", "处理完成。", 100, result)
