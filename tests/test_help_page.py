from pathlib import Path

from fastapi.testclient import TestClient

from app import main


def test_help_page_is_served_from_the_main_application() -> None:
    response = TestClient(main.app).get("/help")

    assert response.status_code == 200
    assert "使用帮助与隐私政策" in response.text
    assert "保存期限" not in response.text
    assert "如何删除数据" in response.text
    assert "第三方处理说明" in response.text
    assert "阿里云隐私政策" not in response.text


def test_help_page_uses_the_drawing_brand_name_and_subtitle() -> None:
    help_dir = Path(main.STATIC_DIR) / "help"
    html = (help_dir / "index.html").read_text(encoding="utf-8")
    script = (help_dir / "help.js").read_text(encoding="utf-8")

    assert '<strong class="brand-name" data-i18n="brand">图纸智标</strong>' in html
    assert '<small class="brand-subtitle" data-i18n="helpCenter">AI 图纸气泡标注</small>' in html
    assert '<a class="brand" href="/"' in html
    assert 'brand: "图纸智标"' in script
    assert 'helpCenter: "AI 图纸气泡标注"' in script
    assert 'brand: "Drawing AI Markup"' in script
    assert 'helpCenter: "AI Drawing Bubble Annotation"' in script


def test_help_header_links_home_without_showing_a_login_button() -> None:
    help_dir = Path(main.STATIC_DIR) / "help"
    html = (help_dir / "index.html").read_text(encoding="utf-8")
    script = (help_dir / "help.js").read_text(encoding="utf-8")

    assert 'id="help-login-button"' not in html
    assert '<a class="brand" href="/"' in html
    assert '<a class="app-link" href="/app"><span data-i18n="backWorkbench">返回工作台</span>' in html
    assert 'href="https://github.com/wxseo/balloonist" target="_blank"' in html
    assert 'class="nav-github-icon"' in html
    assert "const loginButton" not in script


def test_help_page_assets_are_bundled() -> None:
    help_dir = Path(main.STATIC_DIR) / "help"

    assert (help_dir / "styles.css").is_file()
    assert (help_dir / "help.js").is_file()
    assert (help_dir / "help-social-card.png").is_file()
    assert (Path(main.STATIC_DIR) / "brand" / "icon.svg").is_file()
    assert '/static/brand/icon.svg' in (help_dir / "index.html").read_text()


def test_help_page_includes_motion_bundle() -> None:
    help_dir = Path(main.STATIC_DIR) / "help"
    html = (help_dir / "index.html").read_text()
    styles = (help_dir / "styles.css").read_text()
    script = (help_dir / "help.js").read_text()

    assert "/static/help/styles.css" in html
    assert "/static/help/help.js" in html
    assert "prefers-reduced-motion" in styles
    assert "--motion-ease-out" in styles
    assert '[data-motion="reveal"]' in styles
    assert "IntersectionObserver" in script
    assert "setupSectionMotion" in script
    assert "observer.unobserve" in script


def test_help_page_displays_wechat_avatar_with_fallback() -> None:
    help_dir = Path(main.STATIC_DIR) / "help"
    html = (help_dir / "index.html").read_text()
    styles = (help_dir / "styles.css").read_text()
    script = (help_dir / "help.js").read_text()

    assert 'id="help-user-avatar-image"' in html
    assert 'id="help-user-avatar-fallback"' in html
    assert ".help-user-avatar img" in styles
    assert "applyUserAvatar(user.avatar_url, displayName)" in script
    assert "userAvatarImage.onerror = showFallback" in script
