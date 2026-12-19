import importlib.util
import logging
import os
import re
import json
import shutil
import zipfile
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from time import time
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile, Header
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from typing import Annotated

from app import config
from app.auth import CurrentUser, init_auth_store
from app.config import (
    ALLOWED_EXTENSIONS,
    ALLOWED_FEEDBACK_ATTACHMENT_EXTENSIONS,
    ALLOWED_OCR_PROVIDERS,
    API_KEY,
    APP_EXTENSION_MODULE,
    AUTH_MODE,
    AUTH_REQUIRED,
    BASE_DIR,
    CACHE_RETENTION_SECONDS,
    DEFAULT_OCR_PROVIDER,
    DEPLOYMENT_EDITION,
    FREE_DAILY_JOB_LIMIT,
    FREE_MAX_ACTIVE_JOBS,
    FREE_MAX_PAGES_PER_JOB,
    JOB_RETENTION_SECONDS,
    JOB_EXECUTION_BACKEND,
    MAX_FEEDBACK_ATTACHMENTS,
    MAX_UPLOAD_BYTES,
    MAX_FEEDBACK_ATTACHMENT_BYTES,
    OUTPUT_DIR,
    QUALITY_GATE_GREEN_THRESHOLD,
    QUALITY_GATE_YELLOW_THRESHOLD,
    STATIC_DIR,
    UPLOAD_DIR,
    ensure_data_dirs,
)
from app.diff.revision_compare import compare_drawing_revisions
from app.extensions import load_extension
from app.rules.confidence import summarize_quality_gates, unresolved_red_items
from app.rules.custom_dictionary import (
    add_dictionary_entry,
    delete_dictionary_entry,
    list_dictionary_entries,
)
from app.characteristics import characteristics_from_gdt, gdt_from_characteristics
from app.error_advice import user_facing_error
from app.extractors import supplement_engineering_note_hits
from app.job_store import StaleAnnotationError, BatchRecord, JobRecord, cleanup_old_files, clear_anonymous_jobs, delete_job_record, get_feedback, init_job_store, job_summary, list_annotation_revisions, list_feedback, list_feedback_for_user, load_batch, load_batches, load_job, job_metadata, recent_jobs, recover_interrupted_jobs, mark_feedback_read, save_annotation_revision, save_batch, save_feedback, save_feedback_attachment, save_feedback_message, save_job, update_feedback_thread
from app.excel import write_excel
from app.gdt_symbols import gdt_symbol_catalog
from app.template_export import (
    build_export_filename,
    export_batch_summary_excel,
    export_ecn_diff_excel,
    export_with_template,
)
from app.models import (
    AnnotationStateRequest,
    AnnotationStateResponse,
    AuthMeResponse,
    AuthUserResponse,
    CleanupResponse,
    CustomDictionaryEntryRequest,
    FeedbackListItem,
    FeedbackListResponse,
    FeedbackMessageRequest,
    FeedbackRecord,
    FeedbackRequest,
    FeedbackResponse,
    FeedbackThreadListResponse,
    FeedbackUnreadResponse,
    JobListResponse,
    InspectionItemsPatchRequestV2,
    InspectionItemsResponseV2,
    Characteristic,
    GdtDimensionHit,
    OcrOptions,
    PipelineResult,
    PdfPreviewResponse,
    PreprocessOptions,
    ProcessResponse,
    ProcessingOptions,
    RegionOcrRequest,
    RegionOcrResponse,
    ReprocessJobRequest,
    ReviewQueueResponseV2,
    RevisionCompareRequest,
    RuleOptions,
    V2JobResponse,
)
from app.pipeline import process_drawing
from app.pdf import pdf_page_count, render_pdf_preview
from app.region_ocr import recognize_region
from app.artifact_store import archive_job_artifacts
from app.runtime_settings import (
    get_public_model_settings,
    init_model_settings,
    probe_ocr_provider_statuses,
    test_vlm_connection,
    update_model_settings,
)
from app.task_dispatch import dispatch_processing_job
from app.training_feedback import append_training_feedback
from app.vision.vlm_assistant import probe_local_vlm_status
from app.vnext import (
    apply_inspection_item_patches,
    inspection_items_from_hits,
    inspection_items_to_hits,
    page_sizes_from_artifacts,
)
from app.vnext_store import init_vnext_store, save_vnext_revision, sync_vnext_job


logger = logging.getLogger(__name__)

ensure_data_dirs()
init_model_settings()
init_job_store()
init_vnext_store()
init_auth_store()
if os.getenv("SKIP_STARTUP_CLEANUP") != "1":
    clear_anonymous_jobs()
    cleanup_old_files(JOB_RETENTION_SECONDS, CACHE_RETENTION_SECONDS)

app = FastAPI(title="Drawing OCR MVP", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


executor = ThreadPoolExecutor(max_workers=1)
if JOB_EXECUTION_BACKEND == "local":
    recover_interrupted_jobs()
# Only in-flight local work belongs in memory. Celery workers publish through SQLite.
jobs: dict[str, JobRecord] = {}


def _check_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


jobs_lock = Lock()


@dataclass(frozen=True)
class PendingPdfUpload:
    user_id: str
    path: Path
    original_filename: str
    page_count: int


pending_pdf_uploads: dict[str, PendingPdfUpload] = {}
pending_pdf_uploads_lock = Lock()
DEV_USER = CurrentUser(user_id="dev-local", openid="dev-local", nickname="本地用户", is_admin=True)
APP_EXTENSION = load_extension(
    edition=DEPLOYMENT_EDITION,
    module_spec=APP_EXTENSION_MODULE,
    default_user=DEV_USER,
)
APP_EXTENSION.on_startup()
APP_EXTENSION.mount_routes(app)
SAMPLE_DRAWING_PATH = BASE_DIR / "assets" / "sample.jpg"


def require_app_user(request: Request) -> CurrentUser:
    if not AUTH_REQUIRED:
        return DEV_USER
    return APP_EXTENSION.auth_provider.require_user(request)


def auth_user_response(user: CurrentUser) -> AuthUserResponse:
    return AuthUserResponse(
        user_id=user.user_id,
        unionid=user.unionid,
        openid=user.openid,
        nickname=user.nickname,
        avatar_url=user.avatar_url,
        account_status=user.status,
        daily_task_limit=user.daily_task_limit,
        is_admin=user.is_admin,
    )


def is_sample_experience_user(user: CurrentUser | None) -> bool:
    checker = getattr(APP_EXTENSION.auth_provider, "is_sample_user", None)
    return bool(checker(user)) if callable(checker) else False


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def validate_sample_upload_content(upload_path: Path) -> None:
    if is_sample_drawing_upload(upload_path):
        return
    upload_path.unlink(missing_ok=True)
    raise HTTPException(status_code=403, detail="示例体验仅支持系统示例图纸。")


def is_sample_drawing_upload(upload_path: Path) -> bool:
    return SAMPLE_DRAWING_PATH.exists() and file_sha256(upload_path) == file_sha256(SAMPLE_DRAWING_PATH)


def lookup_job(job_id: str) -> JobRecord | None:
    return jobs.get(job_id) or load_job(job_id)


def feedback_summaries(records):
    summaries = {}
    for job_id in {item.job_id for item in records}:
        if job_id and (record := lookup_job(job_id)):
            summaries[job_id] = job_summary(record)
    return summaries


def owned_job_or_404(job_id: str, user: CurrentUser) -> JobRecord:
    if not job_id.isalnum():
        raise HTTPException(status_code=400, detail="Invalid job id")
    with jobs_lock:
        record = lookup_job(job_id)
    if record is None or record.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Job not found")
    return record


def persist_annotations(record: JobRecord, state: dict) -> None:
    try:
        save_annotation_revision(record.job_id, record.user_id, record.annotation_state or {}, state, record)
    except StaleAnnotationError as exc:
        raise HTTPException(status_code=409, detail="标注已发生变化，请刷新后再保存。") from exc


def require_complete_result(record: JobRecord) -> None:
    if record.status in {"queued", "running"} or (record.result and record.result.diagnostics.get("is_partial")):
        raise HTTPException(status_code=409, detail="识别结果尚不完整，仅供预览；请等待完成后编辑或导出。")


@app.exception_handler(Exception)
async def unhandled_exception_handler(_, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


def workbench_page() -> HTMLResponse:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    if not APP_EXTENSION.enable_analytics:
        html = re.sub(
            r'\s*<script[^>]+src="/static/baidu-analytics\.js"[^>]*></script>\s*',
            "\n",
            html,
            flags=re.IGNORECASE,
        )
    if not APP_EXTENSION.enable_wechat_auth:
        html = re.sub(
            r'\s*<script[^>]+res\.wx\.qq\.com[^>]*></script>\s*',
            "\n",
            html,
            flags=re.IGNORECASE,
        )
    catalog = json.dumps(gdt_symbol_catalog(), ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return HTMLResponse(
        html.replace("__GDT_SYMBOL_CATALOG__", catalog),
        headers={"X-Robots-Tag": "noindex"},
    )


@app.get("/", include_in_schema=False)
def index() -> Response:
    marketing_home = STATIC_DIR / "marketing-home.html"
    if APP_EXTENSION.enable_marketing_pages and marketing_home.is_file():
        return FileResponse(marketing_home)
    return workbench_page()


@app.get("/app", include_in_schema=False)
def workbench() -> HTMLResponse:
    return workbench_page()


@app.get("/robots.txt", include_in_schema=False)
def robots() -> FileResponse:
    return FileResponse(STATIC_DIR / "robots.txt", media_type="text/plain")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap() -> FileResponse:
    return FileResponse(STATIC_DIR / "sitemap.xml", media_type="application/xml")


@app.get("/help", include_in_schema=False)
@app.get("/help/", include_in_schema=False)
def help_page() -> HTMLResponse:
    html = (STATIC_DIR / "help" / "index.html").read_text(encoding="utf-8")
    if not APP_EXTENSION.enable_analytics:
        html = re.sub(
            r'\s*<script[^>]+src="/static/baidu-analytics\.js"[^>]*></script>\s*',
            "\n",
            html,
            flags=re.IGNORECASE,
        )
    return HTMLResponse(html)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def probe_available_ocr_providers() -> list[str]:
    """Return OCR providers that are both allowed and runnable in the current environment."""
    available: list[str] = []
    if "rapidocr" in ALLOWED_OCR_PROVIDERS and importlib.util.find_spec("rapidocr_onnxruntime") is not None:
        available.append("rapidocr")
    if (
        "local_paddle" in ALLOWED_OCR_PROVIDERS
        and importlib.util.find_spec("paddleocr") is not None
        and importlib.util.find_spec("paddle") is not None
    ):
        available.append("local_paddle")
    if "qwen3_vl_30b_a3b" in ALLOWED_OCR_PROVIDERS and bool(os.environ.get("SILICONFLOW_API_KEY", "").strip()):
        available.append("qwen3_vl_30b_a3b")
    if "cloud_baidu" in ALLOWED_OCR_PROVIDERS and (
        bool(os.environ.get("BAIDU_OCR_ACCESS_TOKEN", "").strip())
        or (
            bool(os.environ.get("BAIDU_OCR_API_KEY", "").strip())
            and bool(os.environ.get("BAIDU_OCR_SECRET_KEY", "").strip())
        )
    ):
        available.append("cloud_baidu")
    if "cloud_aliyun" in ALLOWED_OCR_PROVIDERS and bool(os.environ.get("ALIYUN_OCR_APPCODE", "").strip()):
        available.append("cloud_aliyun")
    if not available:
        available.append(DEFAULT_OCR_PROVIDER)
    return available


@app.get("/api/config")
def app_config(request: Request) -> dict[str, object]:
    can_configure = not AUTH_REQUIRED
    if AUTH_REQUIRED:
        try:
            u = APP_EXTENSION.auth_provider.get_current_user(request)
            can_configure = bool(u and u.is_admin)
        except Exception:
            can_configure = False
    return {
        "edition": APP_EXTENSION.edition,
        "auth_required": AUTH_REQUIRED,
        "auth_mode": AUTH_MODE,
        "enable_wechat_auth": APP_EXTENSION.enable_wechat_auth,
        "enable_marketing_pages": APP_EXTENSION.enable_marketing_pages,
        "enable_admin_panel": APP_EXTENSION.enable_admin_panel,
        "can_configure_models": can_configure,
        "default_ocr_provider": DEFAULT_OCR_PROVIDER,
        "allowed_ocr_providers": sorted(ALLOWED_OCR_PROVIDERS),
        "available_ocr_providers": probe_available_ocr_providers(),
        "ocr_providers_status": probe_ocr_provider_statuses(),
        "allowed_extensions": sorted(ALLOWED_EXTENSIONS),
        "quality_gate_thresholds": {
            "green": QUALITY_GATE_GREEN_THRESHOLD,
            "yellow": QUALITY_GATE_YELLOW_THRESHOLD,
        },
        "local_vlm": probe_local_vlm_status(),
        "vlm_crop_reread": config.VLM_CROP_REREAD,
        "gdt_symbols": gdt_symbol_catalog(),
        "free_daily_job_limit": FREE_DAILY_JOB_LIMIT,
        "free_max_pages_per_job": FREE_MAX_PAGES_PER_JOB,
        "free_max_active_jobs": FREE_MAX_ACTIVE_JOBS,
    }


def _require_model_settings_access(request: Request) -> CurrentUser:
    user = require_app_user(request)
    if AUTH_REQUIRED and not user.is_admin:
        raise HTTPException(status_code=403, detail="仅管理员或本地私有部署可修改模型配置。")
    return user


@app.get("/api/settings/models")
def read_model_settings(
    _: Annotated[CurrentUser, Depends(_require_model_settings_access)],
) -> dict[str, object]:
    return get_public_model_settings()


@app.put("/api/settings/models")
async def save_model_settings(
    request: Request,
    _: Annotated[CurrentUser, Depends(_require_model_settings_access)],
) -> dict[str, object]:
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="配置数据必须为 JSON 对象。")
    return update_model_settings(payload)


@app.post("/api/settings/models/test-vlm")
async def probe_model_settings_vlm(
    request: Request,
    _: Annotated[CurrentUser, Depends(_require_model_settings_access)],
) -> dict[str, object]:
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="请求体必须为 JSON 对象。")
    return test_vlm_connection(
        base_url=str(payload.get("vlm_base_url") or ""),
        api_key=str(payload.get("vlm_api_key") or ""),
        model=str(payload.get("vlm_model") or ""),
    )


@app.get("/api/sample-drawing")
def sample_drawing() -> FileResponse:
    if not SAMPLE_DRAWING_PATH.exists():
        raise HTTPException(status_code=404, detail="Sample drawing not found")
    return FileResponse(SAMPLE_DRAWING_PATH, media_type="image/jpeg", filename="sample.jpg")


@app.get("/api/auth/me", response_model=AuthMeResponse)
def auth_me(request: Request) -> AuthMeResponse:
    if not AUTH_REQUIRED:
        return AuthMeResponse(authenticated=True, user=auth_user_response(DEV_USER))
    user = APP_EXTENSION.auth_provider.get_current_user(request)
    if is_sample_experience_user(user):
        return AuthMeResponse(authenticated=False, user=None, sample_experience=True)
    if user is not None and user.status != "active":
        return AuthMeResponse(authenticated=False, user=None, account_status=user.status)
    return AuthMeResponse(authenticated=user is not None, user=auth_user_response(user) if user else None)


@app.get("/api/jobs", response_model=JobListResponse)
def list_recent_jobs(user: Annotated[CurrentUser, Depends(require_app_user)], limit: int = 20, offset: int = 0) -> JobListResponse:
    records, total = recent_jobs(user.user_id, max(1, min(limit, 100)), max(0, offset))
    return JobListResponse(jobs=records, total=total)


@app.get("/api/feedback", response_model=FeedbackListResponse)
def list_trial_feedback(x_api_key: Annotated[str | None, Header()] = None, limit: int = 100) -> FeedbackListResponse:
    _check_api_key(x_api_key)
    limit = max(1, min(limit, 500))
    records = list_feedback()[:limit]
    with jobs_lock:
        summaries = feedback_summaries(records)
    return FeedbackListResponse(
        feedback=[
            FeedbackListItem(**record.model_dump(), job=summaries.get(record.job_id))
            for record in records
        ]
    )


@app.post("/api/cleanup", response_model=CleanupResponse)
def cleanup_files(x_api_key: Annotated[str | None, Header()] = None) -> CleanupResponse:
    _check_api_key(x_api_key)
    removed = cleanup_old_files(JOB_RETENTION_SECONDS, CACHE_RETENTION_SECONDS)
    return CleanupResponse(removed=removed)


@app.post("/api/process", response_model=ProcessResponse)
async def process_upload(
    user: Annotated[CurrentUser, Depends(require_app_user)],
    file: Annotated[UploadFile | None, File()] = None,
    upload_token: Annotated[str | None, Form()] = None,
    selected_pages: Annotated[str | None, Form()] = None,
    ocr_provider: str = Form(DEFAULT_OCR_PROVIDER),
    vlm_crop_reread: str = Form("auto"),
    lang: str = Form("ch"),
    ocr_version: str = Form("PP-OCRv5"),
    device: str = Form("cpu"),
    use_doc_orientation_classify: bool = Form(False),
    use_doc_unwarping: bool = Form(False),
    use_textline_orientation: bool = Form(False),
    preprocess_enabled: bool = Form(False),
    scale: float = Form(1.0),
    grayscale: bool = Form(False),
    autocontrast: bool = Form(False),
    threshold: bool = Form(False),
    sharpen: bool = Form(False),
    general_tolerance_standard: Annotated[str | None, Form()] = None,
    expand_quantity: bool = Form(False),
    exclude_reference: bool = Form(False),
    exclude_basic: bool = Form(False),
    protected_areas: Annotated[str | None, Form()] = None,
    project_id: str = Form("default"),
    sample_experience: bool = Form(False),
    replace_sample: bool = Form(False),
) -> ProcessResponse:
    sample_user = is_sample_experience_user(user)
    if sample_user and not sample_experience:
        denied_detail = getattr(APP_EXTENSION.auth_provider, "sample_upload_denied_detail", "请先登录后上传图纸。")
        raise HTTPException(status_code=401, detail=denied_detail)
    pending_upload = None
    if upload_token:
        with pending_pdf_uploads_lock:
            pending_upload = pending_pdf_uploads.get(upload_token)
        if pending_upload is None or pending_upload.user_id != user.user_id:
            raise HTTPException(status_code=404, detail="PDF 预览已失效，请重新选择文件。")
    if file is None and pending_upload is None:
        raise HTTPException(status_code=400, detail="请选择需要处理的图纸文件。")

    original_filename = pending_upload.original_filename if pending_upload else (file.filename or "")
    suffix = Path(original_filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式：{suffix or '无扩展名'}。请上传 DXF、DWG、STEP/QIF、PDF、PNG、JPG、TIFF、BMP 或 WebP 图纸。",
        )
    if scale < 1 or scale > 4:
        raise HTTPException(status_code=400, detail="识别倍率必须在 1x 到 4x 之间，请调整倍率后重新上传。")
    if ocr_provider not in ALLOWED_OCR_PROVIDERS:
        supported = ", ".join(sorted(ALLOWED_OCR_PROVIDERS))
        raise HTTPException(status_code=400, detail=f"不支持的识别引擎：{ocr_provider}。当前支持：{supported}。")

    if ocr_provider in {"deepseek_ocr", "qwen3_vl_8b", "qwen3_vl_30b_a3b", "paddleocr_vl_15"}:
        from app.vlm_recognition import settings
        try:
            settings(ocr_provider)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    parsed_protected_areas: list[dict[str, object]] = []
    if protected_areas and isinstance(protected_areas, str) and protected_areas.strip():
        try:
            raw_pa = json.loads(protected_areas)
            if isinstance(raw_pa, list):
                parsed_protected_areas = [a for a in raw_pa if isinstance(a, dict)]
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="protected_areas 必须是合法 JSON 数组。") from exc

    normalized_vlm_reread = (
        vlm_crop_reread.strip().lower()
        if isinstance(vlm_crop_reread, str) and vlm_crop_reread.strip().lower() in {"auto", "off", "uncertain", "all"}
        else "auto"
    )
    options = ProcessingOptions(
        ocr=OcrOptions(
            provider=ocr_provider,
            lang=lang,
            ocr_version=ocr_version,
            device=device,
            use_doc_orientation_classify=use_doc_orientation_classify,
            use_doc_unwarping=use_doc_unwarping,
            use_textline_orientation=use_textline_orientation,
            vlm_crop_reread=normalized_vlm_reread,
        ),
        preprocess=PreprocessOptions(
            enabled=preprocess_enabled or scale != 1 or grayscale or autocontrast or threshold or sharpen,
            scale=scale,
            grayscale=grayscale,
            autocontrast=autocontrast,
            threshold=threshold,
            sharpen=sharpen,
        ),
        rules=RuleOptions(
            general_tolerance_standard=(general_tolerance_standard or "").strip() or None,
            expand_quantity=expand_quantity,
            exclude_reference=exclude_reference,
            exclude_basic=exclude_basic,
            protected_areas=parsed_protected_areas,
            project_id=(project_id or "default").strip() or "default",
        ),
    )

    job_id = uuid4().hex
    upload_path = UPLOAD_DIR / f"{job_id}{suffix}"
    if pending_upload is not None:
        chosen_pages = parse_selected_pages(selected_pages, pending_upload.page_count)
        pending_upload.path.replace(upload_path)
        with pending_pdf_uploads_lock:
            pending_pdf_uploads.pop(upload_token or "", None)
        shutil.rmtree(OUTPUT_DIR / "pdf-previews" / (upload_token or ""), ignore_errors=True)
    else:
        await save_upload_file(file, upload_path)
        try:
            chosen_pages = parse_selected_pages(selected_pages, pdf_page_count(upload_path)) if suffix == ".pdf" else None
        except Exception:
            upload_path.unlink(missing_ok=True)
            raise
    is_sample_drawing = is_sample_drawing_upload(upload_path)
    if sample_user:
        validate_sample_upload_content(upload_path)
    if replace_sample and not is_sample_drawing:
        upload_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="只能覆盖系统示例图纸记录。")

    replaced_sample_records: list[JobRecord] = []

    try:
        with jobs_lock:
            user_jobs = job_metadata(user.user_id)
            APP_EXTENSION.quota_provider.check_submission(
                user,
                is_sample_drawing=is_sample_drawing,
                context={"jobs": user_jobs},
            )
            if replace_sample:
                replaced_sample_records = [
                    existing
                    for existing in user_jobs.values()
                    if existing.user_id == user.user_id
                    and (existing.is_sample_drawing or (existing.original_filename or "").lower() == "sample.jpg")
                ]
                for existing in replaced_sample_records:
                    jobs.pop(existing.job_id, None)
            created_at = time()
            record = JobRecord(
                job_id=job_id,
                status="queued",
                message="任务已创建，等待 OCR 处理。",
                progress=5,
                created_at=created_at,
                updated_at=created_at,
                user_id=user.user_id,
                original_filename=original_filename or upload_path.name,
                upload_path=str(upload_path),
                options=options,
                is_sample_drawing=is_sample_drawing,
                selected_pages=chosen_pages,
            )
            save_job(record)
            if JOB_EXECUTION_BACKEND == "local":
                jobs[job_id] = record
    except HTTPException:
        upload_path.unlink(missing_ok=True)
        raise
    sync_vnext_job(record)
    for existing in replaced_sample_records:
        delete_job_record(existing.job_id, existing.upload_path)
    submit_processing_job(job_id, upload_path, original_filename or upload_path.name, options, chosen_pages)

    return ProcessResponse(
        job_id=job_id,
        status="queued",
        message="任务已创建，正在后台处理。",
        original_filename=original_filename or upload_path.name,
        progress=5,
    )


@app.post("/api/v2/jobs", response_model=V2JobResponse)
async def process_upload_v2(
    user: Annotated[CurrentUser, Depends(require_app_user)],
    file: Annotated[UploadFile | None, File()] = None,
    upload_token: Annotated[str | None, Form()] = None,
    selected_pages: Annotated[str | None, Form()] = None,
    ocr_provider: str = Form(DEFAULT_OCR_PROVIDER),
    vlm_crop_reread: str = Form("auto"),
    lang: str = Form("ch"),
    ocr_version: str = Form("PP-OCRv5"),
    device: str = Form("cpu"),
    use_doc_orientation_classify: bool = Form(False),
    use_doc_unwarping: bool = Form(False),
    use_textline_orientation: bool = Form(False),
    preprocess_enabled: bool = Form(False),
    scale: float = Form(1.0),
    grayscale: bool = Form(False),
    autocontrast: bool = Form(False),
    threshold: bool = Form(False),
    sharpen: bool = Form(False),
    sample_experience: bool = Form(False),
    replace_sample: bool = Form(False),
) -> V2JobResponse:
    response = await process_upload(
        user=user,
        file=file,
        upload_token=upload_token,
        selected_pages=selected_pages,
        ocr_provider=ocr_provider,
        lang=lang,
        ocr_version=ocr_version,
        device=device,
        use_doc_orientation_classify=use_doc_orientation_classify,
        use_doc_unwarping=use_doc_unwarping,
        use_textline_orientation=use_textline_orientation,
        preprocess_enabled=preprocess_enabled,
        scale=scale,
        grayscale=grayscale,
        autocontrast=autocontrast,
        threshold=threshold,
        sharpen=sharpen,
        sample_experience=sample_experience,
        replace_sample=replace_sample,
    )
    return V2JobResponse(
        job_id=response.job_id,
        status=response.status,
        message=response.message,
        progress=response.progress,
    )


async def save_upload_file(file: UploadFile, upload_path: Path, max_bytes: int = MAX_UPLOAD_BYTES) -> int:
    written = 0
    try:
        with upload_path.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"文件过大：超过 {max_bytes // (1024 * 1024)}MB，请压缩、裁剪或拆分后重新上传。",
                    )
                output.write(chunk)
    except Exception:
        upload_path.unlink(missing_ok=True)
        raise
    return written


@app.post("/api/pdf-previews", response_model=PdfPreviewResponse)
async def create_pdf_preview(
    user: Annotated[CurrentUser, Depends(require_app_user)],
    file: UploadFile = File(...),
) -> PdfPreviewResponse:
    original_filename = file.filename or "drawing.pdf"
    if Path(original_filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="只有 PDF 文件需要进行页面选择。")
    upload_token = uuid4().hex
    upload_path = UPLOAD_DIR / f"preview-{upload_token}.pdf"
    await save_upload_file(file, upload_path)
    try:
        page_count = pdf_page_count(upload_path)
        if page_count < 1:
            raise ValueError("PDF 中没有可处理的页面。")
        pages = render_pdf_preview(upload_path, upload_token)
    except Exception as exc:
        upload_path.unlink(missing_ok=True)
        shutil.rmtree(OUTPUT_DIR / "pdf-previews" / upload_token, ignore_errors=True)
        raise HTTPException(status_code=400, detail=f"无法读取 PDF：{exc}") from exc
    with pending_pdf_uploads_lock:
        pending_pdf_uploads[upload_token] = PendingPdfUpload(
            user_id=user.user_id,
            path=upload_path,
            original_filename=original_filename,
            page_count=page_count,
        )
    return PdfPreviewResponse(
        upload_token=upload_token,
        original_filename=original_filename,
        page_count=page_count,
        pages=pages,
    )


def parse_selected_pages(value: str | None, page_count: int) -> list[int]:
    if not value:
        pages = list(range(1, page_count + 1))
    else:
        try:
            pages = sorted({int(item.strip()) for item in value.split(",") if item.strip()})
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="页码格式不正确，请重新选择页面。") from exc
    if not pages:
        raise HTTPException(status_code=400, detail="请至少选择一页图纸。")
    if pages[0] < 1 or pages[-1] > page_count:
        raise HTTPException(status_code=400, detail="选择的页码超出 PDF 范围。")
    if len(pages) > FREE_MAX_PAGES_PER_JOB:
        raise HTTPException(
            status_code=400,
            detail=f"单个任务最多处理 {FREE_MAX_PAGES_PER_JOB} 页，请减少选择页数或拆分 PDF。",
        )
    return pages


@app.get("/api/pdf-previews/{upload_token}/{filename}")
def download_pdf_preview(
    upload_token: str,
    filename: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> FileResponse:
    if not upload_token.isalnum() or not re.fullmatch(r"page-\d+\.png", filename):
        raise HTTPException(status_code=400, detail="Invalid preview path")
    with pending_pdf_uploads_lock:
        pending_upload = pending_pdf_uploads.get(upload_token)
    if pending_upload is None or pending_upload.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="PDF preview not found")
    preview_path = OUTPUT_DIR / "pdf-previews" / upload_token / filename
    if not preview_path.exists():
        raise HTTPException(status_code=404, detail="PDF preview not found")
    return FileResponse(preview_path)


@app.get("/api/jobs/{job_id}", response_model=ProcessResponse)
def get_job(job_id: str, user: Annotated[CurrentUser, Depends(require_app_user)]) -> ProcessResponse:
    record = owned_job_or_404(job_id, user)
    return job_response(record)


def v2_items_for_record(record: JobRecord):
    if record.result is None:
        return []
    stored = (record.annotation_state or {}).get("inspection_items_v2")
    if isinstance(stored, list):
        from app.models import InspectionItemV2

        return [InspectionItemV2.model_validate(item) for item in stored]
    state = record.annotation_state or {}
    if "gdt_dimensions" in state:
        hits = [GdtDimensionHit.model_validate(item) for item in state["gdt_dimensions"]]
    elif "characteristics" in state:
        hits = gdt_from_characteristics([Characteristic.model_validate(item) for item in state["characteristics"]])
    elif record.result.inspection_items_v2:
        return [item.model_copy(deep=True) for item in record.result.inspection_items_v2]
    else:
        hits = supplement_engineering_note_hits(record.result.ocr_items, record.result.gdt_dimensions)
    return inspection_items_from_hits(hits, page_sizes_from_artifacts(record.result.page_artifacts))


@app.get("/api/v2/jobs/{job_id}", response_model=V2JobResponse)
def get_job_v2(job_id: str, user: Annotated[CurrentUser, Depends(require_app_user)]) -> V2JobResponse:
    record = owned_job_or_404(job_id, user)
    diagnostics = record.result.diagnostics if record.result else {}
    source_analysis = diagnostics.get("source_analysis") if isinstance(diagnostics, dict) else None
    recognition_pages = diagnostics.get("pages", []) if isinstance(diagnostics, dict) else []
    stages = [
        {
            "name": "source_analysis",
            "status": "done" if source_analysis else ("running" if record.status == "running" else "pending"),
            "pages": source_analysis.get("pages", []) if isinstance(source_analysis, dict) else [],
        },
        {
            "name": "recognition",
            "status": "done" if record.status == "done" else record.status,
            "pages": recognition_pages,
        },
    ]
    items = v2_items_for_record(record)
    return V2JobResponse(
        job_id=record.job_id,
        status=record.status,
        message=record.message,
        progress=record.progress,
        summary={
            "pages": record.result.pages if record.result else 0,
            "inspection_items": len(items),
        },
        stages=stages,
        diagnostics=diagnostics,
    )


@app.get("/api/v2/jobs/{job_id}/inspection-items", response_model=InspectionItemsResponseV2)
def get_inspection_items_v2(
    job_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> InspectionItemsResponseV2:
    record = owned_job_or_404(job_id, user)
    if record.result is None:
        raise HTTPException(status_code=409, detail="Job has not completed")
    return InspectionItemsResponseV2(job_id=job_id, items=v2_items_for_record(record))


@app.patch("/api/v2/jobs/{job_id}/inspection-items", response_model=InspectionItemsResponseV2)
def patch_inspection_items_v2(
    job_id: str,
    request: InspectionItemsPatchRequestV2,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> InspectionItemsResponseV2:
    record = owned_job_or_404(job_id, user)
    require_complete_result(record)
    if record.result is None:
        raise HTTPException(status_code=409, detail="Job has not completed")
    previous_items = v2_items_for_record(record)
    try:
        updated_items = apply_inspection_item_patches(previous_items, request.items)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Inspection item not found: {exc.args[0]}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    hits = inspection_items_to_hits(updated_items)
    characteristics = characteristics_from_gdt(hits)
    with jobs_lock:
        current = lookup_job(job_id)
        if current is None or current.user_id != user.user_id:
            raise HTTPException(status_code=404, detail="Job not found")
        if current.updated_at != record.updated_at:
            raise HTTPException(status_code=409, detail="标注已发生变化，请刷新后再保存。")
        before = current.annotation_state or {}
        state = dict(before)
        state.update(
            {
                "inspection_items_v2": [item.model_dump(mode="json") for item in updated_items],
                "gdt_dimensions": [hit.model_dump(mode="json") for hit in hits],
                "characteristics": [item.model_dump(mode="json") for item in characteristics],
            }
        )
        if state == before:
            return InspectionItemsResponseV2(job_id=job_id, items=updated_items)
        persist_annotations(current, state)
        sync_vnext_job(current)
        save_vnext_revision(current, user.user_id, before, updated_items)
        append_training_feedback(job_id, user.user_id, previous_items, updated_items)
    return InspectionItemsResponseV2(job_id=job_id, items=updated_items)


@app.get("/api/v2/jobs/{job_id}/review-queue", response_model=ReviewQueueResponseV2)
def get_review_queue_v2(
    job_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> ReviewQueueResponseV2:
    record = owned_job_or_404(job_id, user)
    if record.result is None:
        raise HTTPException(status_code=409, detail="Job has not completed")
    diagnostics = record.result.diagnostics if record.result else {}
    suspected_misses = diagnostics.get("suspected_misses", []) if isinstance(diagnostics, dict) else []
    return ReviewQueueResponseV2(
        job_id=job_id,
        items=[],
        suspected_misses=suspected_misses if isinstance(suspected_misses, list) else [],
    )


@app.delete("/api/jobs/{job_id}")
def delete_job(job_id: str, user: Annotated[CurrentUser, Depends(require_app_user)]) -> dict[str, bool]:
    if not job_id.isalnum():
        raise HTTPException(status_code=400, detail="Invalid job id")
    with jobs_lock:
        record = lookup_job(job_id)
        if record is None or record.user_id != user.user_id:
            raise HTTPException(status_code=404, detail="Job not found")
        jobs.pop(job_id, None)
        delete_job_record(job_id, record.upload_path)
    return {"deleted": True}


@app.post("/api/jobs/{job_id}/reprocess", response_model=ProcessResponse)
def reprocess_job_with_overrides(
    job_id: str,
    request: ReprocessJobRequest,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> ProcessResponse:
    """Re-run an existing job using its uploaded drawing with updated protected areas / options."""
    record = owned_job_or_404(job_id, user)
    if not record.upload_path or not Path(record.upload_path).is_file():
        raise HTTPException(status_code=404, detail="原图文件已清理，无法重跑识别，请重新上传图纸。")
    upload_path = Path(record.upload_path)
    base_options = record.options.model_copy(deep=True) if record.options else ProcessingOptions()
    cleaned_areas: list[dict[str, object]] = []
    for area in request.protected_areas or []:
        if not isinstance(area, dict):
            continue
        bbox = area.get("bbox")
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            continue
        try:
            coords = [float(v) for v in bbox]
        except (TypeError, ValueError):
            continue
        cleaned_areas.append({"page": int(area.get("page") or 1), "bbox": coords})
    base_options.rules.protected_areas = cleaned_areas
    if request.vlm_crop_reread is not None:
        base_options.ocr.vlm_crop_reread = request.vlm_crop_reread
    if request.general_tolerance_standard is not None:
        base_options.rules.general_tolerance_standard = request.general_tolerance_standard.strip() or None

    now = time()
    with jobs_lock:
        record.status = "queued"
        record.progress = 5
        record.message = (
            f"已应用 {len(cleaned_areas)} 处排除区，正在重新识别。"
            if cleaned_areas
            else "正在重新识别图纸。"
        )
        record.updated_at = now
        record.options = base_options
        record.annotation_state = None
        save_job(record)
        if JOB_EXECUTION_BACKEND == "local":
            jobs[job_id] = record
    sync_vnext_job(record)
    submit_processing_job(
        job_id,
        upload_path,
        record.original_filename or upload_path.name,
        base_options,
        record.selected_pages,
    )
    return ProcessResponse(
        job_id=job_id,
        status="queued",
        message=record.message,
        original_filename=record.original_filename or upload_path.name,
        progress=5,
    )


@app.post("/api/jobs/{job_id}/region-ocr", response_model=RegionOcrResponse)
def run_region_ocr(job_id: str, request: RegionOcrRequest, user: Annotated[CurrentUser, Depends(require_app_user)]) -> RegionOcrResponse:
    record = owned_job_or_404(job_id, user)
    require_complete_result(record)
    if record.result is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if request.page not in {artifact.page for artifact in record.result.page_artifacts}:
        raise HTTPException(status_code=400, detail="Invalid page")

    job_provider = record.result.options.ocr.provider
    effective_provider = job_provider if job_provider in ALLOWED_OCR_PROVIDERS else DEFAULT_OCR_PROVIDER
    page_artifact = next((a for a in record.result.page_artifacts if a.page == request.page), None)
    is_vector_page = bool(page_artifact and page_artifact.processing_mode in {"native-dxf", "pdf-text"})

    try:
        ocr_items, gdt_dimensions, rotations, diagnostics = recognize_region(
            job_id,
            request.page,
            request.bbox,
            record.result.options.ocr.model_copy(update={"provider": effective_provider}),
            rotation_deg=request.rotation_deg,
            vector_text_items=record.result.ocr_items if is_vector_page else None,
        )
    except Exception as exc:
        logger.warning("Region OCR failed for job %s page %s bbox %s: %s", job_id, request.page, request.bbox, exc)
        return RegionOcrResponse(error=user_facing_error(exc, context="region"))

    return RegionOcrResponse(
        ocr_items=ocr_items,
        gdt_dimensions=gdt_dimensions,
        rotations_tried=rotations,
        diagnostics=diagnostics,
    )


@app.post("/api/v2/jobs/{job_id}/regions/reprocess", response_model=InspectionItemsResponseV2)
def reprocess_region_v2(
    job_id: str,
    request: RegionOcrRequest,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> InspectionItemsResponseV2:
    record = owned_job_or_404(job_id, user)
    require_complete_result(record)
    if record.result is None:
        raise HTTPException(status_code=409, detail="Job has not completed")
    if request.page not in {artifact.page for artifact in record.result.page_artifacts}:
        raise HTTPException(status_code=400, detail="Invalid page")
    job_provider = record.result.options.ocr.provider
    effective_provider = job_provider if job_provider in ALLOWED_OCR_PROVIDERS else DEFAULT_OCR_PROVIDER
    try:
        _, hits, _, diagnostics = recognize_region(
            job_id,
            request.page,
            request.bbox,
            record.result.options.ocr.model_copy(update={"provider": effective_provider}),
            rotation_deg=request.rotation_deg,
        )
    except Exception as exc:
        logger.warning("v2 region reprocess failed for job %s page %s: %s", job_id, request.page, exc)
        raise HTTPException(status_code=422, detail=user_facing_error(exc, context="region")) from exc
    page_sizes = page_sizes_from_artifacts(record.result.page_artifacts)
    items = inspection_items_from_hits(hits, page_sizes)
    for item in items:
        item.evidence["region_reprocess"] = diagnostics
    return InspectionItemsResponseV2(job_id=job_id, items=items)


@app.get("/api/jobs/{job_id}/annotations", response_model=AnnotationStateResponse)
def get_annotation_state(job_id: str, user: Annotated[CurrentUser, Depends(require_app_user)]) -> AnnotationStateResponse:
    record = owned_job_or_404(job_id, user)
    return AnnotationStateResponse(annotation_state=record.annotation_state or {})


@app.put("/api/jobs/{job_id}/annotations", response_model=AnnotationStateResponse)
def save_annotation_state(
    job_id: str,
    request: AnnotationStateRequest,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> AnnotationStateResponse:
    if not job_id.isalnum():
        raise HTTPException(status_code=400, detail="Invalid job id")
    if "gdt_dimensions" in request.model_fields_set:
        gdt_dimensions = request.gdt_dimensions
        characteristics = characteristics_from_gdt(gdt_dimensions)
    else:
        characteristics = request.characteristics
        gdt_dimensions = gdt_from_characteristics(characteristics)
    state = {
        "gdt_dimensions": [hit.model_dump(mode="json") for hit in gdt_dimensions],
        "characteristics": [item.model_dump(mode="json") for item in characteristics],
        "bubble_positions": request.bubble_positions,
        "drawing_metadata": request.drawing_metadata,
        "bubble_style": request.bubble_style,
        "bubble_scale": request.bubble_scale,
        "show_bubbles": request.show_bubbles,
        "show_borders": request.show_borders,
    }
    with jobs_lock:
        record = lookup_job(job_id)
        if record is None or record.user_id != user.user_id or record.result is None:
            raise HTTPException(status_code=404, detail="Job not found")
        require_complete_result(record)
        before = record.annotation_state or {}
        previous_items = v2_items_for_record(record)
        updated_items = inspection_items_from_hits(gdt_dimensions, page_sizes_from_artifacts(record.result.page_artifacts))
        state["inspection_items_v2"] = [item.model_dump(mode="json") for item in updated_items]
        if state == before:
            return AnnotationStateResponse(annotation_state=before)
        persist_annotations(record, state)
        append_training_feedback(job_id, user.user_id, previous_items, updated_items)
    return AnnotationStateResponse(annotation_state=state)


@app.get("/api/jobs/{job_id}/annotation-revisions")
def get_annotation_revisions(
    job_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
    limit: int = 100,
) -> dict[str, object]:
    owned_job_or_404(job_id, user)
    return {"revisions": list_annotation_revisions(job_id, limit=limit)}


@app.post("/api/jobs/{job_id}/feedback", response_model=FeedbackResponse)
def submit_feedback(
    job_id: str,
    request: FeedbackRequest,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> FeedbackResponse:
    if not job_id.isalnum():
        raise HTTPException(status_code=400, detail="Invalid job id")
    rating = request.rating.strip().lower()
    if rating not in {"good", "ok", "bad"}:
        raise HTTPException(status_code=400, detail="Invalid feedback rating")
    message = request.message.strip()[:2000]
    contact = request.contact.strip()[:200]
    if rating == "bad" and not message:
        raise HTTPException(status_code=400, detail="选择“有问题”时，请填写问题描述，方便定位。")
    owned_job_or_404(job_id, user)
    feedback = save_feedback(job_id, rating, message, contact, user_id=user.user_id)
    return FeedbackResponse(feedback=feedback)


@app.post("/api/feedback/{feedback_id}/attachment", response_model=FeedbackResponse)
async def upload_feedback_attachment(
    feedback_id: int,
    user: Annotated[CurrentUser, Depends(require_app_user)],
    attachment: UploadFile = File(...),
) -> FeedbackResponse:
    feedback = get_feedback(feedback_id)
    if feedback is None:
        raise HTTPException(status_code=404, detail="Feedback not found")
    owned_job_or_404(feedback.job_id, user)
    if len(feedback.attachments) >= MAX_FEEDBACK_ATTACHMENTS:
        raise HTTPException(status_code=400, detail="一次最多上传 5 张截图。")
    suffix = Path(attachment.filename or "").suffix.lower()
    if suffix not in ALLOWED_FEEDBACK_ATTACHMENT_EXTENSIONS:
        raise HTTPException(status_code=400, detail="附件仅支持 PNG、JPG、WebP 或 GIF 图片。")
    attachment_path = OUTPUT_DIR / feedback.job_id / "feedback" / f"{feedback_id}-{uuid4().hex}{suffix}"
    attachment_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        attachment_size = await save_upload_file(attachment, attachment_path, MAX_FEEDBACK_ATTACHMENT_BYTES)
        save_feedback_attachment(
            feedback_id,
            (attachment.filename or attachment_path.name)[:200],
            attachment.content_type or "",
            attachment_size,
        )
    except Exception:
        attachment_path.unlink(missing_ok=True)
        raise
    return FeedbackResponse(feedback=get_feedback(feedback_id) or feedback)


def user_feedback_or_404(feedback_id: int, user: CurrentUser) -> FeedbackRecord:
    feedback = get_feedback(feedback_id)
    if feedback is None or feedback.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Feedback not found")
    return feedback


def public_feedback_record(feedback: FeedbackRecord) -> FeedbackRecord:
    return feedback.model_copy(
        update={
            "assigned_admin_user_id": None,
            "messages": [message for message in feedback.messages if message.visibility == "public"],
        }
    )


@app.get("/api/support/feedback", response_model=FeedbackThreadListResponse)
def user_feedback_threads(
    user: Annotated[CurrentUser, Depends(require_app_user)],
    job_id: str | None = None,
    limit: int = 50,
) -> FeedbackThreadListResponse:
    records = list_feedback_for_user(user.user_id)
    if job_id:
        records = [record for record in records if record.job_id == job_id]
    limit = max(1, min(limit, 100))
    visible = [public_feedback_record(record) for record in records[:limit]]
    return FeedbackThreadListResponse(
        feedback=visible,
        total=len(records),
        unread=sum(record.user_unread for record in records),
    )


@app.get("/api/support/feedback/unread", response_model=FeedbackUnreadResponse)
def user_feedback_unread(
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> FeedbackUnreadResponse:
    return FeedbackUnreadResponse(unread=sum(record.user_unread for record in list_feedback_for_user(user.user_id)))


@app.get("/api/support/feedback/{feedback_id}", response_model=FeedbackResponse)
def user_feedback_detail(
    feedback_id: int,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> FeedbackResponse:
    feedback = user_feedback_or_404(feedback_id, user)
    mark_feedback_read(feedback_id, "user")
    refreshed = get_feedback(feedback_id) or feedback
    return FeedbackResponse(feedback=public_feedback_record(refreshed))


@app.post("/api/support/feedback/{feedback_id}/messages", response_model=FeedbackResponse)
def user_reply_feedback(
    feedback_id: int,
    payload: FeedbackMessageRequest,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> FeedbackResponse:
    feedback = user_feedback_or_404(feedback_id, user)
    save_feedback_message(feedback_id, user.user_id, "user", payload.body.strip(), visibility="public")
    if feedback.status in {"resolved", "ignored"}:
        update_feedback_thread(feedback_id, status="pending")
    refreshed = get_feedback(feedback_id)
    if refreshed is None:
        raise HTTPException(status_code=404, detail="Feedback not found")
    return FeedbackResponse(feedback=public_feedback_record(refreshed))


def run_job(
    job_id: str,
    upload_path: Path,
    original_filename: str,
    options: ProcessingOptions,
    selected_pages: list[int] | None = None,
) -> None:
    update_job(job_id, status="running", message="正在加载文件。", progress=20)
    try:
        result = process_drawing(
            upload_path,
            original_filename,
            options,
            job_id=job_id,
            progress_callback=lambda message, progress: update_job(
                job_id,
                status="running",
                message=message,
                progress=progress,
            ),
            partial_result_callback=lambda partial, message, progress: update_job(
                job_id, status="running", message=message, progress=progress, result=partial,
            ),
            selected_pages=selected_pages,
        )
        archive_job_artifacts(job_id, upload_path, result)
    except Exception as exc:
        update_job(job_id, status="failed", message=user_facing_error(exc), progress=100)
        return
    update_job(job_id, status="done", message="处理完成。", progress=100, result=result)


def submit_processing_job(
    job_id: str,
    upload_path: Path,
    original_filename: str,
    options: ProcessingOptions,
    selected_pages: list[int] | None,
) -> str:
    try:
        return dispatch_processing_job(
            executor,
            run_job,
            job_id,
            upload_path,
            original_filename,
            options,
            selected_pages,
        )
    except Exception as exc:
        update_job(job_id, status="failed", message=f"任务队列不可用：{exc}", progress=100)
        raise HTTPException(status_code=503, detail="任务队列暂时不可用，请稍后重试。") from exc


def update_job(
    job_id: str,
    status: str,
    message: str,
    progress: int,
    result: PipelineResult | None = None,
) -> None:
    record: JobRecord | None = None
    with jobs_lock:
        record = lookup_job(job_id)
        if record is None:
            return
        record.status = status
        record.message = message
        record.progress = progress
        record.updated_at = time()
        if result is not None:
            record.result = result
        save_job(record)
        if status not in {"queued", "running"}:
            jobs.pop(job_id, None)
    sync_vnext_job(record, v2_items_for_record(record) if record.result is not None else None)


def job_response(record: JobRecord) -> ProcessResponse:
    if record.result is None:
        return ProcessResponse(
            job_id=record.job_id,
            status=record.status,
            message=record.message,
            original_filename=record.original_filename,
            progress=record.progress,
        )

    result = record.result
    state = record.annotation_state or {}
    if "gdt_dimensions" in state:
        gdt_dimensions = [GdtDimensionHit.model_validate(item) for item in state["gdt_dimensions"]]
    elif "characteristics" in state:
        gdt_dimensions = gdt_from_characteristics([Characteristic.model_validate(item) for item in state["characteristics"]])
    else:
        gdt_dimensions = supplement_engineering_note_hits(result.ocr_items, result.gdt_dimensions)
    characteristics = characteristics_from_gdt(gdt_dimensions)
    note_count = sum(1 for item in characteristics if item.type == "note")
    dimension_count = sum(1 for item in characteristics if item.type == "dimension")
    return ProcessResponse(
        job_id=result.job_id,
        status=record.status,
        message=record.message,
        original_filename=result.original_filename,
        progress=record.progress,
        excel_url=f"/api/jobs/{result.job_id}/excel" if record.status == "done" else None,
        summary={
            "pages": result.pages,
            "ocr_items": len(result.ocr_items),
            "dimensions": len(result.dimensions),
            "tolerances": len(result.tolerances),
            "gdt_dimensions": len(gdt_dimensions),
            "characteristics": len(characteristics),
            "notes": note_count,
            "dimension_items": dimension_count,
            "total_inspection_items": len(characteristics),
            "gdt_candidates": len(result.gdt_candidates),
        },
        diagnostics=result.diagnostics,
        page_artifacts=result.page_artifacts,
        dimensions=result.dimensions[:20],
        tolerances=result.tolerances[:20],
        gdt_dimensions=gdt_dimensions,
        characteristics=characteristics,
        standard_characteristics=result.standard_characteristics,
        quality_gate_summary=result.quality_gate_summary or summarize_quality_gates(result.standard_characteristics),
        inspection_items_v2=v2_items_for_record(record),
        gdt_candidates=result.gdt_candidates,
        ocr_items=result.ocr_items,
        annotation_state=record.annotation_state or {},
    )


@app.get("/api/jobs/{job_id}/excel")
def download_excel(
    job_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
    template: str | None = Query(None, description="standard | size_report | as9102_form3 | ppap | custom"),
    expand_quantity: bool = Query(False, description="Expand qty > 1 into sub-balloons 1.1, 1.2..."),
    embed_crops: bool = Query(False, description="Embed high-res original drawing crops into Excel rows"),
    allow_unresolved_red: bool = Query(False, description="Bypass red quality gate block if explicitly confirmed"),
) -> FileResponse:
    record = owned_job_or_404(job_id, user)
    require_complete_result(record)
    state = record.annotation_state or {}
    if record.result and "gdt_dimensions" in state:
        final_hits = [GdtDimensionHit.model_validate(item) for item in state["gdt_dimensions"]]
    elif record.result and "characteristics" in state:
        final_hits = gdt_from_characteristics([Characteristic.model_validate(item) for item in state["characteristics"]])
    elif record.result:
        final_hits = supplement_engineering_note_hits(record.result.ocr_items, record.result.gdt_dimensions)
    else:
        final_hits = []

    expand_qty = expand_quantity if isinstance(expand_quantity, bool) else False
    do_embed_crops = embed_crops if isinstance(embed_crops, bool) else False
    allow_red = allow_unresolved_red if isinstance(allow_unresolved_red, bool) else False

    # Layer 4 Quality Gate: block formal report export while unresolved red conflicts remain
    if template and not allow_red:
        red_blockers = [
            {
                "bubble_number": hit.bubble_number,
                "text": hit.text,
                "warnings": (hit.properties.get("quality_gate") or {}).get("validation_warnings", []),
            }
            for hit in final_hits
            if (hit.properties.get("quality_gate") or {}).get("gate_status") == "red"
            and not hit.manual
            and (hit.properties.get("review_state") or {}).get("status") not in {"confirmed", "rejected", "resolved"}
            and hit.properties.get("review_status") not in {"confirmed", "rejected"}
        ]
        if red_blockers:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "unresolved_red_quality_gate",
                    "message": f"仍有 {len(red_blockers)} 项标红低置信/规则冲突项未人工复核，请处置后再导出正式报告。",
                    "unresolved_red": red_blockers,
                },
            )

    final_characteristics = characteristics_from_gdt(final_hits)

    metadata: dict[str, str] = {}
    if record and record.annotation_state and isinstance(record.annotation_state.get("drawing_metadata"), dict):
        metadata = {
            str(k): str(v)
            for k, v in record.annotation_state["drawing_metadata"].items()
            if v is not None
        }

    drawing_name = (
        metadata.get("part_name")
        or metadata.get("drawing_number")
        or (record.original_filename if record else None)
        or job_id
    )

    if template:
        if template not in {"standard", "size_report", "as9102_form3", "ppap", "custom"}:
            raise HTTPException(status_code=400, detail=f"不支持的导出模板：{template}")
        try:
            excel_path = OUTPUT_DIR / job_id / f"drawing_ocr_{template}.xlsx"
            if expand_qty or do_embed_crops:
                export_with_template(
                    template,
                    final_hits,
                    metadata,
                    excel_path,
                    expand_quantity=expand_qty,
                    embed_crops=do_embed_crops,
                    job_output_dir=OUTPUT_DIR / job_id,
                )
            else:
                export_with_template(template, final_hits, metadata, excel_path)
            filename = build_export_filename(template, drawing_name)
        except FileNotFoundError as exc:
            logger.warning("Template export failed for job %s: %s", job_id, exc)
            raise HTTPException(status_code=500, detail=str(exc))
    else:
        if record and record.result:
            if not final_characteristics:
                final_characteristics = characteristics_from_gdt(final_hits)
            final_result = record.result.model_copy(
                update={"gdt_dimensions": final_hits, "characteristics": final_characteristics}
            )
            excel_path = OUTPUT_DIR / job_id / "drawing_ocr_current.xlsx"
            write_excel(final_result, excel_path)
        else:
            excel_path = OUTPUT_DIR / job_id / "drawing_ocr.xlsx"
        if not excel_path.exists():
            raise HTTPException(status_code=404, detail="Excel file not found")
        filename = excel_download_filename(record.original_filename if record else None, job_id)

    return FileResponse(
        excel_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=filename,
    )


def _find_first_page_image(job_id: str) -> Path | None:
    page_img = OUTPUT_DIR / job_id / "pages" / "page-1.png"
    if page_img.is_file():
        return page_img
    pages_dir = OUTPUT_DIR / job_id / "pages"
    if pages_dir.is_dir():
        matches = sorted(pages_dir.glob("*.png"))
        if matches:
            return matches[0]
    return None


def _effective_standard_characteristics(record: JobRecord) -> list[dict]:
    """Merge any user-edited annotation_state balloon/gage/review overrides onto standard_characteristics."""
    base_chars = [dict(item) for item in (record.result.standard_characteristics or [])] if record.result else []
    state = record.annotation_state or {}
    saved_hits = state.get("gdt_dimensions")
    if not isinstance(saved_hits, list) or not base_chars:
        return base_chars

    by_cid: dict[str, dict] = {}
    for raw_hit in saved_hits:
        if not isinstance(raw_hit, dict):
            continue
        props = raw_hit.get("properties") or {}
        cid = str(props.get("characteristic_id") or "")
        if cid:
            by_cid[cid] = raw_hit

    merged: list[dict] = []
    for item in base_chars:
        cid = str(item.get("characteristic_id") or "")
        hit_override = by_cid.get(cid)
        if hit_override:
            clone = dict(item)
            if hit_override.get("bubble_number") is not None:
                clone["balloon_number"] = str(hit_override["bubble_number"])
            if hit_override.get("gage") is not None:
                clone["gage"] = hit_override["gage"]
            if hit_override.get("text"):
                clone["raw_text"] = str(hit_override["text"])
            props = hit_override.get("properties") or {}
            if isinstance(props.get("review_state"), dict):
                clone["review_state"] = dict(props["review_state"])
            merged.append(clone)
        else:
            merged.append(item)
    return merged


def _run_job_revision_compare(new_record: JobRecord, old_record: JobRecord, deleted_policy: str):
    policy = "renumber" if deleted_policy == "renumber" else "keep_gap"
    old_chars = _effective_standard_characteristics(old_record)
    new_chars = _effective_standard_characteristics(new_record)
    old_img = _find_first_page_image(old_record.job_id)
    new_img = _find_first_page_image(new_record.job_id)
    overlay_path = OUTPUT_DIR / new_record.job_id / "diff" / f"ecn_{old_record.job_id[:8]}_vs_{new_record.job_id[:8]}.png"
    return compare_drawing_revisions(
        old_chars,
        new_chars,
        old_image_path=old_img,
        new_image_path=new_img,
        overlay_output_path=overlay_path if new_img is not None else None,
        deleted_policy=policy,
    )


@app.post("/api/jobs/{job_id}/compare/{old_job_id}")
def compare_job_revisions(
    job_id: str,
    old_job_id: str,
    request: RevisionCompareRequest,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> dict[str, object]:
    """Layer 5 ECN drawing comparison: compare new job against previous revision & inherit balloons."""
    new_record = owned_job_or_404(job_id, user)
    old_record = owned_job_or_404(old_job_id, user)
    require_complete_result(new_record)
    require_complete_result(old_record)
    if new_record.result is None or old_record.result is None:
        raise HTTPException(status_code=409, detail="比对任务结果不完整。")

    diff_res = _run_job_revision_compare(new_record, old_record, request.deleted_policy)

    if request.apply_inheritance:
        new_record.result.standard_characteristics = diff_res.updated_characteristics
        by_id = {
            str(item.get("characteristic_id") or ""): item
            for item in diff_res.updated_characteristics
        }

        def _apply_to_hit(hit: GdtDimensionHit) -> None:
            cid = str((hit.properties or {}).get("characteristic_id") or "")
            if cid not in by_id:
                return
            matched = by_id[cid]
            try:
                hit.bubble_number = int(str(matched["balloon_number"]).split(".")[0])
            except ValueError:
                pass
            if matched.get("gage") and not hit.gage:
                hit.gage = str(matched["gage"])
            review_state = dict(matched.get("review_state") or {})
            diff_tag = str(review_state.get("revision_diff_tag") or "unchanged")
            hit.properties["revision_diff_tag"] = diff_tag
            hit.properties["review_state"] = review_state
            if matched.get("revision_previous_text") is not None:
                hit.properties["revision_previous_text"] = matched["revision_previous_text"]

        for hit in new_record.result.gdt_dimensions:
            _apply_to_hit(hit)
        new_record.result.gdt_dimensions.sort(key=lambda h: (h.bubble_number is None, h.bubble_number or 10**9))

        # Keep annotation_state synchronized so reloads and formal exports preserve inherited balloons
        state = dict(new_record.annotation_state or {})
        if isinstance(state.get("gdt_dimensions"), list):
            synced_hits = [GdtDimensionHit.model_validate(item) for item in state["gdt_dimensions"]]
            for hit in synced_hits:
                _apply_to_hit(hit)
            synced_hits.sort(key=lambda h: (h.bubble_number is None, h.bubble_number or 10**9))
        else:
            synced_hits = list(new_record.result.gdt_dimensions)
        state["gdt_dimensions"] = [hit.model_dump() for hit in synced_hits]
        state["characteristics"] = [c.model_dump() for c in characteristics_from_gdt(synced_hits)]
        state["last_ecn_diff"] = {
            "old_job_id": old_job_id,
            "old_filename": old_record.original_filename or old_job_id,
            "deleted_policy": diff_res.summary.deleted_policy,
            "unchanged": diff_res.summary.unchanged,
            "modified": diff_res.summary.modified,
            "added": diff_res.summary.added,
            "deleted": diff_res.summary.deleted,
        }
        new_record.annotation_state = state
        new_record.updated_at = time()
        save_job(new_record)

    policy_q = diff_res.summary.deleted_policy
    return {
        "new_job_id": job_id,
        "old_job_id": old_job_id,
        "new_filename": new_record.original_filename or job_id,
        "old_filename": old_record.original_filename or old_job_id,
        "summary": {
            "unchanged": diff_res.summary.unchanged,
            "modified": diff_res.summary.modified,
            "added": diff_res.summary.added,
            "deleted": diff_res.summary.deleted,
            "deleted_policy": policy_q,
            "homography_used": diff_res.summary.homography_used,
            "overlay_image_url": (
                f"/api/jobs/{job_id}/{diff_res.summary.overlay_image_ref}"
                if diff_res.summary.overlay_image_ref
                else None
            ),
            "ecn_excel_url": f"/api/jobs/{job_id}/compare/{old_job_id}/excel?deleted_policy={policy_q}",
        },
        "updated_characteristics": diff_res.updated_characteristics,
        "deleted_characteristics": diff_res.deleted_characteristics,
    }


@app.get("/api/jobs/{job_id}/compare/{old_job_id}/excel")
def download_ecn_diff_excel(
    job_id: str,
    old_job_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
    deleted_policy: str = Query("keep_gap", description="keep_gap | renumber"),
) -> FileResponse:
    """Download a 3-color ECN Revision Diff Excel report comparing new_job vs old_job."""
    new_record = owned_job_or_404(job_id, user)
    old_record = owned_job_or_404(old_job_id, user)
    require_complete_result(new_record)
    require_complete_result(old_record)
    if new_record.result is None or old_record.result is None:
        raise HTTPException(status_code=409, detail="比对任务结果不完整。")

    diff_res = _run_job_revision_compare(new_record, old_record, deleted_policy)
    excel_path = OUTPUT_DIR / job_id / "diff" / f"ecn_{old_job_id[:8]}_vs_{job_id[:8]}_{diff_res.summary.deleted_policy}.xlsx"
    export_ecn_diff_excel(
        diff_res,
        excel_path,
        new_filename=new_record.original_filename or job_id,
        old_filename=old_record.original_filename or old_job_id,
        new_job_id=job_id,
        old_job_id=old_job_id,
    )
    stem = Path(new_record.original_filename or job_id).stem.strip() or job_id[:8]
    safe_stem = re.sub(r"[^\w.-]+", "_", stem, flags=re.UNICODE).strip("._-") or job_id[:8]
    filename = f"{safe_stem}_ECN_Diff_{datetime.now().strftime('%Y%m%d')}.xlsx"
    return FileResponse(
        excel_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=filename,
    )


# ---------------------------------------------------------------------------
# Phase 3: Batch Job Queue & Bulk ZIP Export
# ---------------------------------------------------------------------------

def _get_job_record(job_id: str) -> JobRecord | None:
    with jobs_lock:
        return lookup_job(job_id)


def _owned_batch_or_404(batch_id: str, user: CurrentUser) -> BatchRecord:
    record = load_batch(batch_id)
    if record is None:
        raise HTTPException(status_code=404, detail="批量任务不存在。")
    if AUTH_REQUIRED and record.user_id and record.user_id != user.user_id and not user.is_admin:
        raise HTTPException(status_code=404, detail="批量任务不存在。")
    return record


def _serialize_batch(record: BatchRecord) -> dict[str, object]:
    items: list[dict[str, object]] = []
    completed = 0
    failed = 0
    running = 0
    queued = 0
    progress_sum = 0
    gate_totals = {"green": 0, "yellow": 0, "red": 0}

    for jid in record.job_ids:
        jrec = _get_job_record(jid)
        if jrec is None:
            failed += 1
            items.append(
                {
                    "job_id": jid,
                    "original_filename": jid,
                    "status": "missing",
                    "progress": 0,
                    "message": "任务记录已清理",
                    "dimension_count": 0,
                    "quality_gate_summary": {"green": 0, "yellow": 0, "red": 0},
                }
            )
            continue
        if jrec.status in {"done", "completed"}:
            completed += 1
        elif jrec.status == "failed":
            failed += 1
        elif jrec.status == "running":
            running += 1
        else:
            queued += 1
        progress_sum += int(jrec.progress or 0)
        qgate = (jrec.result.quality_gate_summary if jrec.result else None) or {"green": 0, "yellow": 0, "red": 0}
        gate_totals["green"] += int(qgate.get("green", 0))
        gate_totals["yellow"] += int(qgate.get("yellow", 0))
        gate_totals["red"] += int(qgate.get("red", 0))
        dim_count = len(jrec.result.gdt_dimensions) if jrec.result else 0
        tb_meta = ((jrec.result.diagnostics or {}).get("title_block_metadata") if jrec.result else None) or {}
        items.append(
            {
                "job_id": jrec.job_id,
                "original_filename": jrec.original_filename or jrec.job_id,
                "status": jrec.status,
                "progress": int(jrec.progress or 0),
                "message": jrec.message,
                "dimension_count": dim_count,
                "quality_gate_summary": qgate,
                "part_number": tb_meta.get("part_number") or tb_meta.get("drawing_number") or "",
                "material": tb_meta.get("material") or "",
            }
        )

    total = len(record.job_ids)
    if total == 0:
        status = "completed"
        progress = 100
    elif completed + failed == total:
        status = "completed" if completed > 0 else "failed"
        progress = 100
    elif running > 0 or completed > 0:
        status = "running"
        progress = min(99, max(5, round(progress_sum / total)))
    else:
        status = "queued"
        progress = min(95, max(5, round(progress_sum / total)))

    return {
        "batch_id": record.batch_id,
        "name": record.name,
        "status": status,
        "progress": progress,
        "total_jobs": total,
        "completed_jobs": completed,
        "failed_jobs": failed,
        "running_jobs": running,
        "queued_jobs": queued,
        "quality_gate_summary": gate_totals,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
        "jobs": items,
        "export_zip_url": f"/api/batches/{record.batch_id}/export-zip",
    }


@app.post("/api/batches")
async def create_batch_jobs(
    user: Annotated[CurrentUser, Depends(require_app_user)],
    files: Annotated[list[UploadFile], File()],
    name: str = Form(""),
    ocr_provider: str = Form(DEFAULT_OCR_PROVIDER),
    vlm_crop_reread: str = Form("auto"),
    general_tolerance_standard: Annotated[str | None, Form()] = None,
    expand_quantity: bool = Form(False),
    exclude_reference: bool = Form(False),
    exclude_basic: bool = Form(False),
    project_id: str = Form("default"),
) -> dict[str, object]:
    """Create a batch of drawing OCR jobs and dispatch them into the processing queue."""
    if not files:
        raise HTTPException(status_code=400, detail="请至少选择一张图纸文件。")
    if len(files) > 50:
        raise HTTPException(status_code=400, detail="单次批量提交最多支持 50 张图纸。")
    if ocr_provider not in ALLOWED_OCR_PROVIDERS:
        supported = ", ".join(sorted(ALLOWED_OCR_PROVIDERS))
        raise HTTPException(status_code=400, detail=f"不支持的识别引擎：{ocr_provider}。当前支持：{supported}。")

    normalized_vlm_reread = (
        vlm_crop_reread.strip().lower()
        if isinstance(vlm_crop_reread, str) and vlm_crop_reread.strip().lower() in {"auto", "off", "uncertain", "all"}
        else "auto"
    )
    options = ProcessingOptions(
        ocr=OcrOptions(provider=ocr_provider, vlm_crop_reread=normalized_vlm_reread),
        rules=RuleOptions(
            general_tolerance_standard=(general_tolerance_standard or "").strip() or None,
            expand_quantity=expand_quantity,
            exclude_reference=exclude_reference,
            exclude_basic=exclude_basic,
            project_id=(project_id or "default").strip() or "default",
        ),
    )

    batch_id = uuid4().hex
    now = time()
    job_ids: list[str] = []
    saved_uploads: list[tuple[str, Path, str]] = []

    try:
        for upload in files:
            orig_name = upload.filename or "drawing"
            suffix = Path(orig_name).suffix.lower()
            if suffix not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail=f"文件 {orig_name} 格式不支持（{suffix or '无扩展名'}）。",
                )
            job_id = uuid4().hex
            upload_path = UPLOAD_DIR / f"{job_id}{suffix}"
            await save_upload_file(upload, upload_path)
            saved_uploads.append((job_id, upload_path, orig_name))
    except Exception:
        for _, p, _ in saved_uploads:
            p.unlink(missing_ok=True)
        raise

    for job_id, upload_path, orig_name in saved_uploads:
        with jobs_lock:
            record = JobRecord(
                job_id=job_id,
                status="queued",
                message="批量任务已入队，等待处理。",
                progress=5,
                created_at=now,
                updated_at=now,
                user_id=user.user_id,
                original_filename=orig_name,
                upload_path=str(upload_path),
                options=options,
            )
            save_job(record)
            if JOB_EXECUTION_BACKEND == "local":
                jobs[job_id] = record
        sync_vnext_job(record)
        submit_processing_job(job_id, upload_path, orig_name, options, None)
        job_ids.append(job_id)

    batch_name = (name or "").strip() or f"批次 {datetime.now().strftime('%m-%d %H:%M')} ({len(job_ids)} 张)"
    batch_record = BatchRecord(
        batch_id=batch_id,
        user_id=user.user_id,
        name=batch_name,
        job_ids=job_ids,
        created_at=now,
        updated_at=now,
    )
    save_batch(batch_record)
    return _serialize_batch(batch_record)


@app.get("/api/batches")
def list_batches_endpoint(
    user: Annotated[CurrentUser, Depends(require_app_user)],
    limit: int = Query(20, ge=1, le=100),
) -> dict[str, object]:
    user_filter = None if (not AUTH_REQUIRED or user.is_admin) else user.user_id
    records = load_batches(user_id=user_filter, limit=limit)
    return {"batches": [_serialize_batch(rec) for rec in records], "total": len(records)}


@app.get("/api/batches/{batch_id}")
def get_batch_detail(
    batch_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> dict[str, object]:
    record = _owned_batch_or_404(batch_id, user)
    return _serialize_batch(record)


@app.get("/api/batches/{batch_id}/export-zip")
def export_batch_zip(
    batch_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
    template: str = Query("standard", description="standard | size_report | as9102_form3 | ppap | custom"),
    expand_quantity: bool = Query(False),
    embed_crops: bool = Query(False),
    allow_unresolved_red: bool = Query(True),
) -> FileResponse:
    """Export all completed jobs in a batch plus a batch_summary.xlsx into a single ZIP archive."""
    if template not in {"standard", "size_report", "as9102_form3", "ppap", "custom"}:
        raise HTTPException(status_code=400, detail=f"不支持的导出模板：{template}")

    batch = _owned_batch_or_404(batch_id, user)
    batch_dir = OUTPUT_DIR / "batches" / batch_id
    batch_dir.mkdir(parents=True, exist_ok=True)
    zip_path = batch_dir / f"batch_{batch_id[:8]}_{template}.zip"

    summary_rows: list[dict[str, object]] = []
    exported_files: list[tuple[Path, str]] = []
    used_arcnames: set[str] = set()

    for jid in batch.job_ids:
        jrec = _get_job_record(jid)
        if jrec is None:
            summary_rows.append({"job_id": jid, "original_filename": jid, "status": "missing", "note": "任务记录不存在"})
            continue

        state = jrec.annotation_state or {}
        qgate = (jrec.result.quality_gate_summary if jrec.result else None) or {"green": 0, "yellow": 0, "red": 0}
        tb_meta = ((jrec.result.diagnostics or {}).get("title_block_metadata") if jrec.result else None) or {}
        row_entry: dict[str, object] = {
            "job_id": jid,
            "original_filename": jrec.original_filename or jid,
            "status": jrec.status,
            "dimension_count": len(jrec.result.gdt_dimensions) if jrec.result else 0,
            "green": int(qgate.get("green", 0)),
            "yellow": int(qgate.get("yellow", 0)),
            "red": int(qgate.get("red", 0)),
            "part_number": tb_meta.get("part_number") or tb_meta.get("drawing_number") or "",
            "material": tb_meta.get("material") or "",
            "exported_file": "",
            "note": "",
        }

        if jrec.status not in {"done", "completed"} or jrec.result is None:
            row_entry["note"] = jrec.message or "任务未完成"
            summary_rows.append(row_entry)
            continue

        if "gdt_dimensions" in state:
            final_hits = [GdtDimensionHit.model_validate(item) for item in state["gdt_dimensions"]]
        elif "characteristics" in state:
            final_hits = gdt_from_characteristics([Characteristic.model_validate(item) for item in state["characteristics"]])
        else:
            final_hits = supplement_engineering_note_hits(jrec.result.ocr_items, jrec.result.gdt_dimensions)

        if not allow_unresolved_red:
            red_blockers = [
                hit for hit in final_hits
                if (hit.properties.get("quality_gate") or {}).get("gate_status") == "red"
                and not hit.manual
                and (hit.properties.get("review_state") or {}).get("status") not in {"confirmed", "rejected", "resolved"}
                and hit.properties.get("review_status") not in {"confirmed", "rejected"}
            ]
            if red_blockers:
                row_entry["note"] = f"存在 {len(red_blockers)} 项未复核红灯项（已按门禁跳过）"
                summary_rows.append(row_entry)
                continue

        metadata: dict[str, str] = {}
        if isinstance(state.get("drawing_metadata"), dict):
            metadata = {str(k): str(v) for k, v in state["drawing_metadata"].items() if v is not None}
        for k, v in tb_meta.items():
            if v and not metadata.get(k):
                metadata[str(k)] = str(v)

        drawing_name = (
            metadata.get("part_name")
            or metadata.get("drawing_number")
            or jrec.original_filename
            or jid
        )
        excel_path = OUTPUT_DIR / jid / f"drawing_ocr_{template}.xlsx"
        export_with_template(
            template,
            final_hits,
            metadata,
            excel_path,
            expand_quantity=expand_quantity,
            embed_crops=embed_crops,
            job_output_dir=OUTPUT_DIR / jid,
        )
        arcname = build_export_filename(template, drawing_name)
        if arcname in used_arcnames:
            stem = Path(arcname).stem
            arcname = f"{stem}_{jid[:6]}.xlsx"
        used_arcnames.add(arcname)
        exported_files.append((excel_path, arcname))
        row_entry["exported_file"] = arcname
        summary_rows.append(row_entry)

    summary_xlsx = batch_dir / "batch_summary.xlsx"
    export_batch_summary_excel(batch.name, summary_rows, summary_xlsx)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(summary_xlsx, arcname="batch_summary.xlsx")
        for file_path, arcname in exported_files:
            zf.write(file_path, arcname=arcname)

    safe_batch = re.sub(r"[^\w.-]+", "_", batch.name or batch_id[:8], flags=re.UNICODE).strip("._-") or batch_id[:8]
    download_name = f"{safe_batch}_{template}_{datetime.now().strftime('%Y%m%d')}.zip"
    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=download_name,
    )


@app.get("/api/custom-dictionary")
def get_custom_dictionary(
    project_id: str | None = Query(None),
    user: Annotated[CurrentUser, Depends(require_app_user)] = None,  # type: ignore[assignment]
) -> dict[str, object]:
    entries = list_dictionary_entries(project_id=project_id)
    return {"entries": entries, "total": len(entries)}


@app.post("/api/custom-dictionary")
def create_custom_dictionary_entry(
    request: CustomDictionaryEntryRequest,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> dict[str, object]:
    try:
        entry = add_dictionary_entry(
            misread_text=request.misread_text,
            ground_truth=request.ground_truth,
            project_id=request.project_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"entry": entry}


@app.delete("/api/custom-dictionary/{entry_id}")
def remove_custom_dictionary_entry(
    entry_id: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> dict[str, bool]:
    deleted = delete_dictionary_entry(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Dictionary entry not found")
    return {"deleted": True}


def excel_download_filename(original_filename: str | None, job_id: str) -> str:
    stem = Path(original_filename or "").stem.strip() or job_id
    safe_stem = re.sub(r"[^\w.-]+", "_", stem, flags=re.UNICODE).strip("._-") or job_id
    return f"drawing_ocr_{safe_stem}.xlsx"


@app.get("/api/jobs/{job_id}/{artifact_dir}/{filename}")
def download_artifact(
    job_id: str,
    artifact_dir: str,
    filename: str,
    user: Annotated[CurrentUser, Depends(require_app_user)],
) -> FileResponse:
    owned_job_or_404(job_id, user)
    if artifact_dir not in {"pages", "preprocessed", "crops", "diff"}:
        raise HTTPException(status_code=400, detail="Invalid artifact directory")
    if "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    artifact_path = OUTPUT_DIR / job_id / artifact_dir / filename
    if not artifact_path.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")

    return FileResponse(artifact_path)
