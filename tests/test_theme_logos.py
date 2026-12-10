from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


def test_theme_logo_assets_are_square_transparent_pngs() -> None:
    for filename in ("logo-light.png", "logo-dark.png"):
        with Image.open(ROOT / "static" / "brand" / filename) as image:
            assert image.width == image.height
            assert image.width >= 128
            assert image.mode == "RGBA"
            assert image.getpixel((0, 0))[3] == 0
            assert image.getbbox() is not None


def test_workbench_and_help_pages_include_both_theme_logos() -> None:
    for page in (ROOT / "static" / "index.html", ROOT / "static" / "help" / "index.html"):
        html = page.read_text(encoding="utf-8")
        assert '/static/brand/logo-light.png' in html
        assert '/static/brand/logo-dark.png' in html


def test_theme_css_switches_between_logo_variants() -> None:
    workbench_css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
    help_css = (ROOT / "static" / "help" / "styles.css").read_text(encoding="utf-8")

    assert ".theme-light .brand-logo-dark" in workbench_css
    assert ".theme-light .brand-logo-light" in workbench_css
    assert "body.theme-light .brand-logo-dark" in help_css
    assert "body.theme-light .brand-logo-light" in help_css
