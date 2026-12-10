from __future__ import annotations

from concurrent.futures import Executor
from pathlib import Path

from app.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND, JOB_EXECUTION_BACKEND
from app.models import ProcessingOptions


def dispatch_processing_job(
    executor: Executor,
    run_local,
    job_id: str,
    upload_path: Path,
    original_filename: str,
    options: ProcessingOptions,
    selected_pages: list[int] | None,
) -> str:
    if JOB_EXECUTION_BACKEND == "local":
        executor.submit(run_local, job_id, upload_path, original_filename, options, selected_pages)
        return "local"

    try:
        from celery import Celery
    except ImportError as exc:
        raise RuntimeError("JOB_EXECUTION_BACKEND=celery 但未安装 Celery") from exc
    celery = Celery("drawing_ocr_dispatch", broker=CELERY_BROKER_URL, backend=CELERY_RESULT_BACKEND)
    celery.send_task(
        "drawing_ocr.process_job",
        args=[
            job_id,
            str(upload_path),
            original_filename,
            options.model_dump(mode="json"),
            selected_pages,
        ],
        queue="gpu",
    )
    return "celery"
