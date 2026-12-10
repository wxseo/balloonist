from __future__ import annotations

from pathlib import Path

from app.config import (
    MINIO_ACCESS_KEY,
    MINIO_BUCKET,
    MINIO_ENDPOINT,
    MINIO_SECRET_KEY,
    MINIO_SECURE,
    OUTPUT_DIR,
)
from app.models import PipelineResult


def archive_job_artifacts(job_id: str, upload_path: Path, result: PipelineResult) -> int:
    if not MINIO_ENDPOINT:
        return 0
    try:
        from minio import Minio
    except ImportError as exc:
        raise RuntimeError("已配置 MINIO_ENDPOINT，但未安装 MinIO 客户端") from exc

    client = Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=MINIO_SECURE,
    )
    if not client.bucket_exists(MINIO_BUCKET):
        client.make_bucket(MINIO_BUCKET)

    paths = {upload_path}
    excel_path = Path(result.excel_path)
    if excel_path.is_file():
        paths.add(excel_path)
        evidence_path = excel_path.parent / "result-v2.json"
        evidence_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        paths.add(evidence_path)
    for artifact in result.page_artifacts:
        for raw in (artifact.original_image_url, artifact.ocr_image_url):
            path = local_artifact_path(raw)
            if path and path.is_file():
                paths.add(path)

    uploaded = 0
    for path in paths:
        object_name = artifact_object_name(job_id, path, upload_path)
        client.fput_object(MINIO_BUCKET, object_name, str(path))
        uploaded += 1
    return uploaded


def local_artifact_path(value: str) -> Path | None:
    if not value or "/outputs/" not in value:
        return None
    relative = value.split("/outputs/", 1)[1]
    return OUTPUT_DIR / relative


def artifact_object_name(job_id: str, path: Path, upload_path: Path) -> str:
    if path == upload_path:
        return f"jobs/{job_id}/input/{path.name}"
    try:
        relative = path.relative_to(OUTPUT_DIR)
        return f"jobs/{job_id}/outputs/{relative.as_posix()}"
    except ValueError:
        return f"jobs/{job_id}/files/{path.name}"
