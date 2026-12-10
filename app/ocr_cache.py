from hashlib import sha256
import json
from pathlib import Path

from app import config
from app.config import CACHE_DIR
from app.models import OcrOptions, TextBox


def ocr_cache_key(image_path: Path, options: OcrOptions, strategy: str = "full") -> str:
    digest = sha256()
    with image_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    digest.update(json.dumps(options.model_dump(), sort_keys=True).encode("utf-8"))
    digest.update(strategy.encode("utf-8"))
    return digest.hexdigest()


def read_cached_ocr(key: str) -> list[TextBox] | None:
    if not config.OCR_CACHE_ENABLED:
        return None
    cache_path = CACHE_DIR / f"{key}.json"
    if not cache_path.exists():
        return None
    try:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        return [TextBox.model_validate(item) for item in payload.get("items", [])]
    except (OSError, json.JSONDecodeError, ValueError):
        return None


def write_cached_ocr(key: str, items: list[TextBox]) -> None:
    if not config.OCR_CACHE_ENABLED:
        return
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{key}.json"
    payload = {"items": [item.model_dump() for item in items]}
    cache_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
