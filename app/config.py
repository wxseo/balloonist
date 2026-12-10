import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
LOCAL_ENV_PATH = BASE_DIR / ".env.local"


def load_env_file(path: Path = ENV_PATH) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file()
load_env_file(LOCAL_ENV_PATH)


def env_csv(name: str) -> frozenset[str]:
    return frozenset(item.strip() for item in os.environ.get(name, "").split(",") if item.strip())


def env_int(name: str, default: int, minimum: int = 0) -> int:
    try:
        return max(minimum, int(os.environ.get(name, str(default)) or str(default)))
    except ValueError:
        return default


def env_float(name: str, default: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    try:
        return min(maximum, max(minimum, float(os.environ.get(name, str(default)) or str(default))))
    except ValueError:
        return default

DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
STATIC_DIR = BASE_DIR / "static"
JOB_DB_PATH = DATA_DIR / "jobs.sqlite3"
GDT_SYMBOLS_DEFAULT_PATH = BASE_DIR / "config" / "gdt_symbols.json"
EXPORT_TEMPLATE_DIR = BASE_DIR / "docs" / "templates"
MODEL_DIR = BASE_DIR / "models"

DEPLOYMENT_EDITION = os.environ.get("DEPLOYMENT_EDITION", "oss").strip().lower() or "oss"
if DEPLOYMENT_EDITION not in {"oss", "saas"}:
    DEPLOYMENT_EDITION = "oss"
APP_EXTENSION_MODULE = os.environ.get("APP_EXTENSION_MODULE", "").strip()

_default_pilot_review = "true" if DEPLOYMENT_EDITION == "saas" else "false"
PILOT_REVIEW_ONLY = os.environ.get("PILOT_REVIEW_ONLY", _default_pilot_review).strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}

JOB_EXECUTION_BACKEND = os.environ.get("JOB_EXECUTION_BACKEND", "local").strip().lower() or "local"
if JOB_EXECUTION_BACKEND not in {"local", "celery"}:
    JOB_EXECUTION_BACKEND = "local"
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://redis:6379/0").strip()
CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", "redis://redis:6379/1").strip()
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "").strip()
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "").strip()
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "").strip()
MINIO_BUCKET = os.environ.get("MINIO_BUCKET", "drawing-ocr").strip() or "drawing-ocr"
MINIO_SECURE = os.environ.get("MINIO_SECURE", "false").strip().lower() in {"1", "true", "yes", "on"}

ALLOWED_EXTENSIONS = {".dxf", ".dwg", ".stp", ".step", ".qif", ".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
MAX_UPLOAD_BYTES = 100 * 1024 * 1024
ALLOWED_FEEDBACK_ATTACHMENT_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAX_FEEDBACK_ATTACHMENTS = 5
MAX_FEEDBACK_ATTACHMENT_BYTES = 5 * 1024 * 1024

# Open-Core default: 100% local offline RapidOCR (ONNX); optional PaddleOCR / cloud / VLM providers.
ALLOWED_OCR_PROVIDERS = {
    "rapidocr",
    "local_paddle",
    "qwen3_vl_30b_a3b",
    "cloud_baidu",
    "cloud_aliyun",
    "mock",
}
_configured_provider = os.environ.get("DEFAULT_OCR_PROVIDER", "rapidocr").strip().lower() or "rapidocr"
DEFAULT_OCR_PROVIDER = _configured_provider if _configured_provider in ALLOWED_OCR_PROVIDERS else "rapidocr"

# Optional OpenAI-compatible VLM (only for cropped title blocks & Layer 3 conflict targeted revisit)
VLM_BASE_URL = os.environ.get("VLM_BASE_URL", "").strip()
VLM_API_KEY = os.environ.get("VLM_API_KEY", "").strip()
VLM_MODEL = os.environ.get("VLM_MODEL", "").strip()
# Annotation-level crop re-read on raster pages: RapidOCR locates the text, the VLM above re-reads each
# annotation crop (main size + stacked deviations as one crop). off | uncertain | all. Crops are sent to
# VLM_BASE_URL, so point it at a local server (e.g. mlx-vlm / Ollama / vLLM) for confidential drawings.
_crop_reread = os.environ.get("VLM_CROP_REREAD", "off").strip().lower() or "off"
VLM_CROP_REREAD = _crop_reread if _crop_reread in {"off", "uncertain", "all"} else "off"
VLM_CROP_CONCURRENCY = min(16, env_int("VLM_CROP_CONCURRENCY", 2, minimum=1))
VLM_CROP_MAX_PER_PAGE = env_int("VLM_CROP_MAX_PER_PAGE", 400, minimum=1)
VLM_CROP_TIMEOUT_SECONDS = env_int("VLM_CROP_TIMEOUT_SECONDS", 60, minimum=1)
# Second detection pass on raster RapidOCR pages: OCR uncovered character-sized ink clusters one by one.
OCR_RECOVER_MISSED_TEXT = os.environ.get("OCR_RECOVER_MISSED_TEXT", "1").strip().lower() not in {"0", "false", "no", "off"}

# Layer 4 multi-dimensional quality gate thresholds (enterprise configurable)
QUALITY_GATE_GREEN_THRESHOLD = env_float("QUALITY_GATE_GREEN_THRESHOLD", 0.90)
QUALITY_GATE_YELLOW_THRESHOLD = env_float("QUALITY_GATE_YELLOW_THRESHOLD", 0.70)

VLM_TILE_CONCURRENCY = min(8, env_int("VLM_TILE_CONCURRENCY", 3, minimum=1))
RECOGNITION_ENGINE = os.environ.get("RECOGNITION_ENGINE", "legacy").strip().lower() or "legacy"
if RECOGNITION_ENGINE not in {"legacy", "shadow", "model", "hybrid"}:
    RECOGNITION_ENGINE = "shadow"
DETECTOR_PROVIDER = os.environ.get("DETECTOR_PROVIDER", "paddlex").strip().lower() or "paddlex"
if DETECTOR_PROVIDER not in {"paddlex", "roboflow"}:
    DETECTOR_PROVIDER = "paddlex"
DETECTOR_MODEL_NAME = os.environ.get("DETECTOR_MODEL_NAME", "PP-YOLOE-R-L").strip() or "PP-YOLOE-R-L"
DETECTOR_MODEL_DIR = Path(os.environ.get("DETECTOR_MODEL_DIR", str(MODEL_DIR / "dimension-callout")))
DETECTOR_DEVICE = os.environ.get("DETECTOR_DEVICE", "cpu").strip() or "cpu"
DETECTOR_CONFIDENCE_THRESHOLD = env_float("DETECTOR_CONFIDENCE_THRESHOLD", 0.3)
ROBOFLOW_API_URL = os.environ.get("ROBOFLOW_API_URL", "https://serverless.roboflow.com").strip().rstrip("/")
ROBOFLOW_MODEL_ID = os.environ.get("ROBOFLOW_MODEL_ID", "eng-drawing-ukrvj/2").strip().strip("/")
ROBOFLOW_API_KEY = os.environ.get("ROBOFLOW_API_KEY", "").strip()
ROBOFLOW_TIMEOUT_SECONDS = env_int("ROBOFLOW_TIMEOUT_SECONDS", 30, minimum=1)
ROBOFLOW_OVERLAP = min(100, env_int("ROBOFLOW_OVERLAP", 30, minimum=0))
CHARACTERISTIC_REVIEW_THRESHOLD = env_float("CHARACTERISTIC_REVIEW_THRESHOLD", 0.75)
PDF_RENDER_DPI = 300
PDF_TEXT_MIN_CHARS = 20
PDF_TEXT_MIN_ITEMS = 5
MAX_OCR_PIXELS = 4_000_000           # 本地OCR目标像素（让处理在30秒内完成）
HARD_MAX_OCR_PIXELS = 50_000_000      # 硬上限（超过直接拒绝）
# PDF 整页渲染像素预算：A1/A0 等大幅面页面会按页自动降低 DPI，保证渲染结果不超过硬上限。
PDF_RENDER_MAX_PIXELS = min(
    HARD_MAX_OCR_PIXELS,
    env_int("PDF_RENDER_MAX_PIXELS", HARD_MAX_OCR_PIXELS, minimum=1_000_000),
)
MAX_OCR_SCALE = 2.0
OCR_TIMEOUT_SECONDS = 90
CACHE_DIR = OUTPUT_DIR / "ocr-cache"
TILE_OCR_PIXEL_THRESHOLD = 4_000_000   # 启用分块的阈值
TILE_OCR_SIZE = 2048
TILE_OCR_OVERLAP = 256

# Adaptive preprocessing thresholds
ULTRA_FAST_PIXEL_THRESHOLD = 50_000_000  # 触发极速模式
FAST_MODE_PIXEL_THRESHOLD = 20_000_000    # 触发快速模式
BALANCED_PIXEL_THRESHOLD = 8_000_000     # 触发标准模式
OCR_TIME_ESTIMATE_RATE = 150_000         # 本地OCR约15万像素/秒（Mac实测）
# 极速模式参数
TILE_SIZE_LARGE = 1200
# RapidOCR silently shrinks any image whose long side exceeds Global.max_side_len (2000 px) before
# detection, so A3@300DPI pages lose ~60% resolution. Tile such pages into pieces below that limit.
RAPIDOCR_MAX_SIDE_LEN = 2000
RAPIDOCR_TILE_SIZE = 1800
RAPIDOCR_TILE_OVERLAP = 300
# Two overlapping OCR boxes that disagree on the text are two readings of the same
# annotation (overlapping tiles, whole-page pass). Keep the stronger reading only.
CONFLICTING_BOX_OVERLAP = env_float("OCR_CONFLICT_OVERLAP", 0.75, minimum=0.0, maximum=1.0)
TILE_OVERLAP_LARGE = 360
# 动态超时时间范围（保守值，用于异常情况）
OCR_TIMEOUT_MIN = 60
OCR_TIMEOUT_MAX = 300
API_KEY = os.environ.get("API_KEY", "")
_default_auth_required = "true" if DEPLOYMENT_EDITION == "saas" else "false"
AUTH_REQUIRED = os.environ.get("AUTH_REQUIRED", _default_auth_required).strip().lower() not in {"0", "false", "no", "off"}
AUTH_MODE = os.environ.get("AUTH_MODE", "wechat" if (DEPLOYMENT_EDITION == "saas" and AUTH_REQUIRED) else "none").strip().lower() or "none"
WECHAT_APP_ID = os.environ.get("WECHAT_APP_ID", "")
WECHAT_APP_SECRET = os.environ.get("WECHAT_APP_SECRET", "")
WECHAT_TOKEN = os.environ.get("WECHAT_TOKEN", "")
WECHAT_FEEDBACK_TEMPLATE_ID = os.environ.get("WECHAT_FEEDBACK_TEMPLATE_ID", "")
WECHAT_FEEDBACK_TEMPLATE_DATA_JSON = os.environ.get("WECHAT_FEEDBACK_TEMPLATE_DATA_JSON", "")
WECHAT_QR_EXPIRE_SECONDS = int(os.environ.get("WECHAT_QR_EXPIRE_SECONDS", "300") or "300")
# 微信开放平台网站应用登录
WEB_APP_ID = os.environ.get("WEB_APP_ID", "")
WEB_SECRET = os.environ.get("WEB_SECRET", "")
WEB_QR_EXPIRE_SECONDS = int(os.environ.get("WEB_QR_EXPIRE_SECONDS", "300") or "300")
WEB_CALLBACK_URL = os.environ.get("WEB_CALLBACK_URL", "")  # e.g. https://drawing.example.com
SESSION_SECRET = os.environ.get("SESSION_SECRET", "")
SESSION_COOKIE_NAME = os.environ.get("SESSION_COOKIE_NAME", "drawing_ocr_session")
SESSION_TTL_SECONDS = int(os.environ.get("SESSION_TTL_SECONDS", str(7 * 24 * 60 * 60)) or str(7 * 24 * 60 * 60))
SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "").strip().lower() in {"1", "true", "yes", "on"}
USER_CENTER_URL = os.environ.get("USER_CENTER_URL", "").strip()
USER_CENTER_CLIENT_ID = os.environ.get("USER_CENTER_CLIENT_ID", "").strip()
USER_CENTER_CLIENT_SECRET = os.environ.get("USER_CENTER_CLIENT_SECRET", "").strip()
try:
    USER_CENTER_TIMEOUT_SECONDS = max(0.5, float(os.environ.get("USER_CENTER_TIMEOUT_SECONDS", "3") or "3"))
except ValueError:
    USER_CENTER_TIMEOUT_SECONDS = 3.0


def validate_auth_settings(auth_required: bool, session_cookie_secure: bool) -> None:
    if session_cookie_secure and not auth_required:
        raise RuntimeError(
            "SESSION_COOKIE_SECURE=true 时不能关闭 AUTH_REQUIRED；"
            "生产环境必须启用真实登录校验。"
        )


validate_auth_settings(AUTH_REQUIRED, SESSION_COOKIE_SECURE)

# Public free-trial operations
ADMIN_WECHAT_UNIONIDS = env_csv("ADMIN_WECHAT_UNIONIDS")
ADMIN_WECHAT_OPENIDS = env_csv("ADMIN_WECHAT_OPENIDS")
FREE_DAILY_JOB_LIMIT = env_int("FREE_DAILY_JOB_LIMIT", 5, minimum=1)
FREE_MAX_PAGES_PER_JOB = env_int("FREE_MAX_PAGES_PER_JOB", 20, minimum=1)
FREE_MAX_ACTIVE_JOBS = env_int("FREE_MAX_ACTIVE_JOBS", 1, minimum=1)
QUOTA_TIMEZONE = os.environ.get("QUOTA_TIMEZONE", "Asia/Shanghai").strip() or "Asia/Shanghai"

JOB_RETENTION_SECONDS = 7 * 24 * 60 * 60
CACHE_RETENTION_SECONDS = 14 * 24 * 60 * 60


def env_bool(name: str, default: bool = True) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


OCR_CACHE_ENABLED = env_bool("OCR_CACHE_ENABLED", True)
GDT_SYMBOLS_PATH = Path(os.environ.get("GDT_SYMBOLS_PATH", str(GDT_SYMBOLS_DEFAULT_PATH)))


def ensure_data_dirs() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
