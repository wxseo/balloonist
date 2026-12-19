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


def test_engine_preferences_survive_reload_and_upload():
    import subprocess

    static = Path(__file__).resolve().parents[1] / "static"
    app = (static / "app.js").read_text(encoding="utf-8")
    module = (static / "js/workbench-enhancements.js").read_text(encoding="utf-8")
    runner = module[module.index("const providerKey"):module.index("function initModelSettingsModal")]
    runner += app[app.index("function appendRecognitionEngine"):app.index("async function loadHistory")]
    runner += """
const assert = require("node:assert/strict");
const storage = new Map();
const localStorage = {getItem: key => storage.get(key) ?? null, setItem: (k,v) => storage.set(k,v)};
const cfg = {available_ocr_providers: ["rapidocr", "local_paddle"], default_ocr_provider: "rapidocr",
             local_vlm: {available: true}, vlm_crop_reread: "off"};
const fetch = async () => ({ok: true, json: async () => cfg});
const I18N = {zh: {}}, t = key => key;
const defaultOcrProvider = cfg.default_ocr_provider;
let elements;
const document = {getElementById: id => elements[id], querySelector: key => elements[key.slice(1)],
                  createElement: () => ({})};
async function reload() {
  elements = {};
  for (const id of ["recognition-route", "ocr-provider", "coss-idle-route-mirror",
                    "vlm-crop-reread-toggle", "vlm-crop-reread-wrap"]) {
    elements[id] = Object.assign(new EventTarget(), {replaceChildren(){}, appendChild(){}});
  }
  initEnginePreferences();
  await syncEditionConfig();
}
function submit() {
  applyAutomaticRecognitionParameters();
  const data = new Map();
  appendRecognitionEngine({append: (k,v) => data.set(k,v)});
  return [data.get("ocr_provider"), data.get("vlm_crop_reread")];
}
(async () => {
  await reload();
  const route = elements["recognition-route"], toggle = elements["vlm-crop-reread-toggle"];
  route.value = "local_paddle";
  route.dispatchEvent(new Event("change"));
  toggle.checked = true;
  toggle.dispatchEvent(new Event("change"));
  assert.deepEqual(submit(), ["local_paddle", "uncertain"]);
  await reload();
  assert.deepEqual(submit(), ["local_paddle", "uncertain"]);
  cfg.available_ocr_providers = ["rapidocr"];
  cfg.vlm_crop_reread = "all";
  await reload();
  assert.deepEqual(submit(), ["rapidocr", "all"]);
  elements["vlm-crop-reread-toggle"].checked = false;
  elements["vlm-crop-reread-toggle"].dispatchEvent(new Event("change"));
  await reload();
  assert.deepEqual(submit(), ["rapidocr", "off"]);
})();
"""
    subprocess.run(["node", "-e", runner], check=True)
