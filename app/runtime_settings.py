"""Persistent runtime model settings (OCR engines + OpenAI-compatible VLM).

Allows self-hosted / admin users to configure optional OCR engines (Baidu,
Aliyun, SiliconFlow Qwen3-VL) and an optional OpenAI-compatible VLM endpoint
(local Ollama / mlx-vlm / vLLM or cloud API) directly from the workbench UI
without manually editing ``.env`` or restarting the server.

Stored in ``data/model-settings.json`` (excluded from Git and OSS exports).
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app import config


MODEL_SETTINGS_PATH = config.DATA_DIR / "model-settings.json"
_settings_lock = Lock()

_VALID_CROP_MODES = {"off", "uncertain", "all"}


def _read_raw_settings(path: Path = MODEL_SETTINGS_PATH) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write_raw_settings(data: dict[str, Any], path: Path = MODEL_SETTINGS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _sync_live_modules(settings: dict[str, Any]) -> None:
    from app.vision import vlm_assistant

    vlm_base_url = str(settings.get("vlm_base_url", os.environ.get("VLM_BASE_URL", "")) or "").strip()
    vlm_model = str(settings.get("vlm_model", os.environ.get("VLM_MODEL", "")) or "").strip()
    vlm_api_key = str(settings.get("vlm_api_key", os.environ.get("VLM_API_KEY", "")) or "").strip()
    crop_mode = str(settings.get("vlm_crop_reread", os.environ.get("VLM_CROP_REREAD", "off")) or "off").strip().lower()
    if crop_mode not in _VALID_CROP_MODES:
        crop_mode = "off"

    os.environ["VLM_BASE_URL"] = vlm_base_url
    os.environ["VLM_MODEL"] = vlm_model
    os.environ["VLM_API_KEY"] = vlm_api_key
    os.environ["VLM_CROP_REREAD"] = crop_mode

    config.VLM_BASE_URL = vlm_base_url
    config.VLM_MODEL = vlm_model
    config.VLM_API_KEY = vlm_api_key
    config.VLM_CROP_REREAD = crop_mode

    vlm_assistant.VLM_BASE_URL = vlm_base_url
    vlm_assistant.VLM_MODEL = vlm_model
    vlm_assistant.VLM_API_KEY = vlm_api_key
    vlm_assistant._LOCAL_VLM_PROBE_CACHE["checked_at"] = 0.0
    vlm_assistant._LOCAL_VLM_PROBE_CACHE["result"] = None

    try:
        from app import pipeline as pipeline_mod

        pipeline_mod.VLM_CROP_REREAD = crop_mode
    except Exception:
        pass

    env_map = {
        "baidu_api_key": "BAIDU_OCR_API_KEY",
        "baidu_secret_key": "BAIDU_OCR_SECRET_KEY",
        "aliyun_appcode": "ALIYUN_OCR_APPCODE",
        "siliconflow_api_key": "SILICONFLOW_API_KEY",
    }
    for key, env_name in env_map.items():
        if key in settings:
            os.environ[env_name] = str(settings[key] or "").strip()

    default_provider = str(settings.get("default_ocr_provider") or "").strip().lower()
    if default_provider and default_provider in config.ALLOWED_OCR_PROVIDERS:
        os.environ["DEFAULT_OCR_PROVIDER"] = default_provider
        config.DEFAULT_OCR_PROVIDER = default_provider
        try:
            from app import main as main_mod

            main_mod.DEFAULT_OCR_PROVIDER = default_provider
        except Exception:
            pass


def init_model_settings(path: Path = MODEL_SETTINGS_PATH) -> dict[str, Any]:
    with _settings_lock:
        saved = _read_raw_settings(path)
        if saved:
            _sync_live_modules(saved)
        return saved


def probe_ocr_provider_statuses() -> list[dict[str, Any]]:
    rapid_installed = importlib.util.find_spec("rapidocr_onnxruntime") is not None
    paddle_installed = (
        importlib.util.find_spec("paddleocr") is not None
        and importlib.util.find_spec("paddle") is not None
    )
    baidu_ready = bool(os.environ.get("BAIDU_OCR_ACCESS_TOKEN", "").strip()) or (
        bool(os.environ.get("BAIDU_OCR_API_KEY", "").strip())
        and bool(os.environ.get("BAIDU_OCR_SECRET_KEY", "").strip())
    )
    aliyun_ready = bool(os.environ.get("ALIYUN_OCR_APPCODE", "").strip())
    qwen_ready = bool(os.environ.get("SILICONFLOW_API_KEY", "").strip())

    return [
        {
            "id": "rapidocr",
            "label": "RapidOCR (本地离线 ONNX)",
            "kind": "local",
            "required_default": True,
            "available": rapid_installed,
            "hint": "内置默认，100% 离线免配置" if rapid_installed else "请安装 rapidocr-onnxruntime",
        },
        {
            "id": "local_paddle",
            "label": "PaddleOCR (本地高精度)",
            "kind": "local",
            "required_default": False,
            "available": paddle_installed,
            "hint": "已安装可用" if paddle_installed else '可选本地引擎，需先执行 pip install ".[paddle]"',
        },
        {
            "id": "cloud_baidu",
            "label": "百度智能云 OCR",
            "kind": "cloud",
            "required_default": False,
            "available": baidu_ready,
            "hint": "已配置密钥" if baidu_ready else "需配置 API Key 与 Secret Key",
        },
        {
            "id": "cloud_aliyun",
            "label": "阿里云 OCR",
            "kind": "cloud",
            "required_default": False,
            "available": aliyun_ready,
            "hint": "已配置 AppCode" if aliyun_ready else "需配置 AppCode",
        },
        {
            "id": "qwen3_vl_30b_a3b",
            "label": "Qwen3-VL-30B-A3B (硅基流动云 VLM)",
            "kind": "cloud_vlm",
            "required_default": False,
            "available": qwen_ready,
            "hint": "已配置 SiliconFlow API Key" if qwen_ready else "需配置 SILICONFLOW_API_KEY",
        },
    ]


def get_public_model_settings(path: Path = MODEL_SETTINGS_PATH) -> dict[str, Any]:
    from app.vision.vlm_assistant import probe_local_vlm_status

    with _settings_lock:
        saved = _read_raw_settings(path)
    vlm_status = probe_local_vlm_status(force=False)
    return {
        "default_ocr_provider": config.DEFAULT_OCR_PROVIDER,
        "vlm_base_url": str(saved.get("vlm_base_url", config.VLM_BASE_URL) or ""),
        "vlm_model": str(saved.get("vlm_model", config.VLM_MODEL) or ""),
        "vlm_crop_reread": str(saved.get("vlm_crop_reread", config.VLM_CROP_REREAD) or "off"),
        "has_vlm_api_key": bool(str(saved.get("vlm_api_key", config.VLM_API_KEY) or "").strip()),
        "has_baidu_keys": bool(
            os.environ.get("BAIDU_OCR_ACCESS_TOKEN", "").strip()
            or (
                os.environ.get("BAIDU_OCR_API_KEY", "").strip()
                and os.environ.get("BAIDU_OCR_SECRET_KEY", "").strip()
            )
        ),
        "has_aliyun_appcode": bool(os.environ.get("ALIYUN_OCR_APPCODE", "").strip()),
        "has_siliconflow_api_key": bool(os.environ.get("SILICONFLOW_API_KEY", "").strip()),
        "providers": probe_ocr_provider_statuses(),
        "vlm_status": vlm_status,
    }


def update_model_settings(payload: dict[str, Any], path: Path = MODEL_SETTINGS_PATH) -> dict[str, Any]:
    with _settings_lock:
        current = _read_raw_settings(path)

        for field in ("vlm_base_url", "vlm_model", "vlm_crop_reread", "default_ocr_provider"):
            if field in payload and payload[field] is not None:
                val = str(payload[field]).strip()
                if field == "vlm_crop_reread" and val.lower() not in _VALID_CROP_MODES:
                    continue
                if field == "default_ocr_provider" and val not in config.ALLOWED_OCR_PROVIDERS:
                    continue
                current[field] = val

        # Secret fields: empty string keeps existing unless clear_<field>=True
        secret_fields = (
            ("vlm_api_key", "clear_vlm_api_key"),
            ("baidu_api_key", "clear_baidu_keys"),
            ("baidu_secret_key", "clear_baidu_keys"),
            ("aliyun_appcode", "clear_aliyun_appcode"),
            ("siliconflow_api_key", "clear_siliconflow_api_key"),
        )
        for field, clear_flag in secret_fields:
            if payload.get(clear_flag):
                current[field] = ""
            elif field in payload and payload[field] is not None:
                raw_secret = str(payload[field]).strip()
                if raw_secret:
                    current[field] = raw_secret

        _write_raw_settings(current, path)
        _sync_live_modules(current)

    return get_public_model_settings(path)


def test_vlm_connection(
    *,
    base_url: str,
    api_key: str = "",
    model: str = "",
    timeout: float = 4.0,
) -> dict[str, Any]:
    cleaned_url = (base_url or "").strip().rstrip("/")
    if not cleaned_url:
        return {"ok": False, "error": "请先填写 VLM Base URL（例如 http://127.0.0.1:11434/v1）。", "models": []}
    if not (cleaned_url.startswith("http://") or cleaned_url.startswith("https://")):
        return {"ok": False, "error": "Base URL 必须以 http:// 或 https:// 开头。", "models": []}

    effective_key = (api_key or "").strip() or config.VLM_API_KEY
    models_url = (
        cleaned_url[: -len("/chat/completions")] + "/models"
        if cleaned_url.endswith("/chat/completions")
        else f"{cleaned_url}/models"
    )
    req = Request(models_url, method="GET")
    if effective_key:
        req.add_header("Authorization", f"Bearer {effective_key}")
    try:
        with urlopen(req, timeout=timeout) as resp:  # noqa: S310 - user-configured endpoint
            raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
    except HTTPError as exc:
        return {"ok": False, "error": f"接口返回 HTTP {exc.code}，请检查 URL 或 API Key。", "models": []}
    except (URLError, TimeoutError, OSError) as exc:
        return {"ok": False, "error": f"无法连接到 {models_url}：{exc}", "models": []}
    except json.JSONDecodeError:
        return {"ok": False, "error": "连接成功但返回内容不是标准 OpenAI JSON 格式。", "models": []}

    entries = data.get("data") if isinstance(data, dict) else None
    models: list[str] = []
    if isinstance(entries, list):
        for item in entries[:30]:
            if isinstance(item, dict) and item.get("id"):
                models.append(str(item["id"]))
    chosen_model = (model or "").strip() or (models[0] if models else "")
    return {
        "ok": True,
        "models": models,
        "suggested_model": chosen_model,
        "message": f"连接成功，检测到 {len(models)} 个可用模型。" if models else "连接成功，请手动填写 Model ID。",
    }
