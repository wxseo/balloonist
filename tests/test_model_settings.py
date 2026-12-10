from __future__ import annotations

import os
from pathlib import Path

from fastapi.testclient import TestClient

from app import config, main, runtime_settings
from app.auth import CurrentUser
from app.vision import vlm_assistant


def test_model_settings_round_trip_masks_secrets_and_updates_runtime(monkeypatch, tmp_path: Path) -> None:
    settings_path = tmp_path / "model-settings.json"
    monkeypatch.setattr(runtime_settings, "MODEL_SETTINGS_PATH", settings_path)
    monkeypatch.setattr(main, "AUTH_REQUIRED", False)

    # Preserve env/module globals so test leaves zero side effects
    saved_env = {k: os.environ.get(k) for k in ("VLM_BASE_URL", "VLM_MODEL", "VLM_API_KEY", "VLM_CROP_REREAD", "SILICONFLOW_API_KEY")}
    saved_cfg = (config.VLM_BASE_URL, config.VLM_MODEL, config.VLM_API_KEY, config.VLM_CROP_REREAD)
    saved_vlm = (vlm_assistant.VLM_BASE_URL, vlm_assistant.VLM_MODEL, vlm_assistant.VLM_API_KEY)

    try:
        updated = runtime_settings.update_model_settings(
            {
                "vlm_base_url": "http://127.0.0.1:11434/v1",
                "vlm_model": "qwen2.5vl:7b",
                "vlm_api_key": "super-secret-token",
                "vlm_crop_reread": "uncertain",
                "siliconflow_api_key": "sf-secret-123",
            },
            path=settings_path,
        )

        assert updated["vlm_base_url"] == "http://127.0.0.1:11434/v1"
        assert updated["vlm_model"] == "qwen2.5vl:7b"
        assert updated["vlm_crop_reread"] == "uncertain"
        assert updated["has_vlm_api_key"] is True
        assert updated["has_siliconflow_api_key"] is True
        # Secrets must never be echoed back in public response
        assert "super-secret-token" not in str(updated)
        assert "sf-secret-123" not in str(updated)
        assert config.VLM_BASE_URL == "http://127.0.0.1:11434/v1"
        assert vlm_assistant.VLM_MODEL == "qwen2.5vl:7b"
        assert "qwen3_vl_30b_a3b" in main.probe_available_ocr_providers()

        # Clearing secret works cleanly
        cleared = runtime_settings.update_model_settings(
            {"clear_siliconflow_api_key": True, "clear_vlm_api_key": True},
            path=settings_path,
        )
        assert cleared["has_vlm_api_key"] is False
        assert cleared["has_siliconflow_api_key"] is False
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        config.VLM_BASE_URL, config.VLM_MODEL, config.VLM_API_KEY, config.VLM_CROP_REREAD = saved_cfg
        vlm_assistant.VLM_BASE_URL, vlm_assistant.VLM_MODEL, vlm_assistant.VLM_API_KEY = saved_vlm


def test_model_settings_rejects_non_admin_when_auth_required(monkeypatch) -> None:
    monkeypatch.setattr(main, "AUTH_REQUIRED", True)
    monkeypatch.setattr(main, "require_app_user", lambda request: CurrentUser(user_id="regular", is_admin=False))
    client = TestClient(main.app)

    resp = client.get("/api/settings/models")
    assert resp.status_code == 403


def test_vlm_connection_probe_validates_url() -> None:
    res = runtime_settings.test_vlm_connection(base_url="")
    assert res["ok"] is False

    res2 = runtime_settings.test_vlm_connection(base_url="ftp://invalid")
    assert res2["ok"] is False


def test_help_page_documents_ocr_and_vlm_roles() -> None:
    resp = TestClient(main.app).get("/help")
    assert resp.status_code == 200
    assert 'id="models"' in resp.text
    assert "标题栏与技术要求抽取" in resp.text
    assert "疑难标注切片复读" in resp.text
    assert "红灯规则冲突定向复核" in resp.text
