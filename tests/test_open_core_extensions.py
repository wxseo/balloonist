"""Phase 0 tests: Open-Core zero-auth defaults, SaaS isolation, and OSS release sanitizer."""

from pathlib import Path
from fastapi.testclient import TestClient

from app import config, main
from app.extensions import load_extension
from scripts.export_oss_release import export_oss_release, should_exclude


def test_oss_edition_defaults_are_offline_and_zero_auth():
    ext = load_extension(edition="oss")
    assert ext.edition == "oss"
    assert ext.enable_wechat_auth is False
    assert ext.enable_marketing_pages is False
    assert ext.enable_analytics is False
    assert ".dxf" in config.ALLOWED_EXTENSIONS
    assert "rapidocr" in config.ALLOWED_OCR_PROVIDERS


def test_oss_root_serves_workbench_without_wechat_or_analytics(monkeypatch):
    oss_ext = load_extension(edition="oss")
    monkeypatch.setattr(main, "APP_EXTENSION", oss_ext)
    monkeypatch.setattr(main, "AUTH_REQUIRED", False)
    client = TestClient(main.app)

    resp = client.get("/")
    assert resp.status_code == 200
    assert "baidu-analytics.js" not in resp.text
    assert "res.wx.qq.com" not in resp.text
    assert 'id="click-balloon-toggle"' in resp.text
    assert 'id="toggle-translucent-bubbles"' in resp.text
    assert 'id="edit-crop-review-card"' in resp.text
    assert 'href="https://github.com/wxseo/balloonist" target="_blank"' in resp.text
    assert 'id="idle-guide-panel" class="idle-guide-panel">' in resp.text
    assert 'id="idle-guide-button"' not in resp.text
    assert 'class="coss-idle-preview-card"' not in resp.text
    assert "/static/workbench-3d.js" not in resp.text


def test_oss_disables_wechat_qr_routes(monkeypatch):
    monkeypatch.setattr(main, "APP_EXTENSION", load_extension(edition="oss"))
    client = TestClient(main.app)
    assert client.post("/api/auth/wechat/qr").status_code == 404
    assert client.get("/api/auth/wechat/qr/test123/status").status_code == 404
    assert client.get("/api/wechat/callback?code=a&state=b").status_code == 404
    assert client.get("/admin").status_code == 404
    assert client.get("/api/admin/dashboard").status_code == 404


def test_missing_saas_extension_falls_back_cleanly_to_oss():
    ext = load_extension(edition="saas", module_spec="nonexistent_saas_overlay.extension:create_extension")
    assert ext.edition == "oss"
    assert ext.enable_wechat_auth is False
    assert ext.enable_admin_panel is False


def test_api_config_reports_open_core_capabilities(monkeypatch):
    monkeypatch.setattr(main, "APP_EXTENSION", load_extension(edition="oss"))
    client = TestClient(main.app)
    resp = client.get("/api/config")
    assert resp.status_code == 200
    data = resp.json()
    assert data["edition"] == "oss"
    assert data["enable_wechat_auth"] is False
    assert ".dxf" in data["allowed_extensions"]
    assert "rapidocr" in data["allowed_ocr_providers"]
    assert "rapidocr" in data["available_ocr_providers"]
    assert data["quality_gate_thresholds"]["green"] == config.QUALITY_GATE_GREEN_THRESHOLD


def test_oss_release_exporter_excludes_saas_and_private_test_files(tmp_path):
    assert should_exclude(Path("tmp/ocr2-feasibility/customer_QD-TS10_p1.png")) is True
    assert should_exclude(Path("saas_private/extension.py")) is True
    assert should_exclude(Path("saas_private/auth.py")) is True
    assert should_exclude(Path("data/jobs.sqlite3")) is True
    assert should_exclude(Path(".env.docker")) is True
    assert should_exclude(Path("static/baidu-analytics.js")) is True
    assert should_exclude(Path("static/marketing-home.html")) is True
    assert should_exclude(Path("cloudfunctions/user-center-api/index.js")) is True
    assert should_exclude(Path("final-form-order.png")) is True
    assert should_exclude(Path("README.oss.md")) is True
    assert should_exclude(Path("app/ingest/dxf_reader.py")) is False
    assert should_exclude(Path("app/rules/iso2768.py")) is False

    # Mini tree export smoke check (including pyproject.toml sanitization)
    src = tmp_path / "src"
    (src / "app").mkdir(parents=True)
    (src / "saas_private").mkdir(parents=True)
    (src / "tmp" / "ocr2-feasibility").mkdir(parents=True)
    (src / "app" / "main.py").write_text("# core", encoding="utf-8")
    (src / "saas_private" / "auth.py").write_text("# secret", encoding="utf-8")
    (src / "pyproject.toml").write_text('testpaths = ["tests", "saas_private/tests"]\n', encoding="utf-8")
    (src / "README.md").write_text("# Private Monorepo README\n", encoding="utf-8")
    (src / "README.oss.md").write_text("# Balloonist OSS README (wxseo/drawing-ocr)\n", encoding="utf-8")
    (src / "tmp" / "ocr2-feasibility" / "customer_QD-TS10_p1.png").write_bytes(b"secret")
    out = tmp_path / "out"
    stats = export_oss_release(src, out)
    assert stats["copied"] == 3
    assert (out / "app" / "main.py").is_file()
    assert not (out / "saas_private").exists()
    assert not (out / "tmp").exists()
    assert not (out / "README.oss.md").exists()
    assert (out / "README.md").read_text(encoding="utf-8") == "# Balloonist OSS README (wxseo/balloonist)\n"
    assert (out / "pyproject.toml").read_text(encoding="utf-8") == 'testpaths = ["tests"]\n'

    # Re-exporting into an existing git checkout preserves .git and removes stale files
    (out / ".git").mkdir()
    (out / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (out / "stale.txt").write_text("old", encoding="utf-8")
    export_oss_release(src, out)
    assert (out / ".git" / "HEAD").is_file()
    assert not (out / "stale.txt").exists()
