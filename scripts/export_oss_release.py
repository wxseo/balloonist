#!/usr/bin/env python3
"""Export a sanitized Open-Source release tree excluding SaaS overlays and private files.

Workflow (single private monorepo -> public OSS repo):
    1. Develop core + ``saas_private/`` together in the private repository.
    2. Run this script to produce a clean, standalone OSS repository snapshot:
           python scripts/export_oss_release.py --output /path/to/drawing-ocr-oss
    3. Commit and push ``/path/to/drawing-ocr-oss`` to the public GitHub repo.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil


EXCLUDED_PREFIXES = (
    ".git",
    ".venv",
    ".pytest_cache",
    ".agents",
    ".claude",
    ".workbuddy",
    "__pycache__",
    "data",
    "tmp",
    "private",
    "saas_private",
    "cloudfunctions",
    "benchmarks/data",
    "benchmarks/predictions",
    "benchmarks/cache",
    "docs/geo-reports",
    "docs/geo-monitoring.md",
    "docs/geo-station-setup-guide.md",
    "docs/public-trial-operations.md",
    "docs/seo-geo-roadmap.md",
    "docs/trial-launch-checklist.md",
    "docs/bubble_drawing_demo.mp4",
    "docs/competitor-tech-research-2026-06-29.md",
    "docs/professional-drawing-recognition-prd.md",
    "docs/ocr-performance-iteration-plan.md",
    "docs/research-upgrade-plan.md",
    "plans",
    "specs",
    "assets/wechat-article-cover-v2.png",
    "static/baidu-analytics.js",
    "static/bubble_drawing_demo_poster.webp",
    "static/marketing-home.html",
    "static/marketing-menu.js",
    "static/marketing-preferences.js",
    "static/marketing.css",
    "static/fai-report.html",
    "static/fai-report-guide.html",
    "static/drawing-bubble-annotation.html",
    "static/drawing-balloon-howto.html",
    "static/drawing-to-excel-guide.html",
    "static/drawing-to-excel-inspection-sheet.html",
    "static/why-human-review.html",
    "static/admin.html",
    "static/admin.js",
    "static/admin.css",
    "app/user_center.py",
    "app/wechat_notifications.py",
    "scripts/geo_monitor.py",
    "scripts/publish_oss.sh",
)

EXCLUDED_FILES = {
    ".env",
    ".env.local",
    ".env.docker",
    ".DS_Store",
    "README.oss.md",
    "final-form-order.png",
    "form-order-check.png",
    "form-order.png",
    "modal-fixed-screenshot.png",
    "modal-merged-screenshot.png",
    "modal-screenshot.png",
    "reference.png",
}

EXCLUDED_SUFFIXES = (".pyc", ".pyo", ".sqlite3", ".sqlite3-wal", ".sqlite3-shm", ".db")


def should_exclude(rel_path: Path) -> bool:
    rel_str = rel_path.as_posix()
    name = rel_path.name
    if name in EXCLUDED_FILES:
        return True
    if "__pycache__" in rel_path.parts:
        return True
    if any(name.endswith(suffix) for suffix in EXCLUDED_SUFFIXES):
        return True
    for prefix in EXCLUDED_PREFIXES:
        if rel_str == prefix or rel_str.startswith(prefix + "/"):
            return True
    return False


def _sanitize_exported_file(rel: Path, target: Path) -> None:
    rel_posix = rel.as_posix()
    if rel_posix == "pyproject.toml":
        content = target.read_text(encoding="utf-8")
        sanitized = content.replace(
            'testpaths = ["tests", "saas_private/tests"]',
            'testpaths = ["tests"]',
        )
        if sanitized != content:
            target.write_text(sanitized, encoding="utf-8")
    elif rel_posix == "README.md":
        content = target.read_text(encoding="utf-8")
        sanitized = content.replace("wxseo/drawing-ocr", "wxseo/balloonist")
        if sanitized != content:
            target.write_text(sanitized, encoding="utf-8")
    elif rel_posix == "static/robots.txt":
        target.write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    elif rel_posix == "static/sitemap.xml":
        target.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            "</urlset>\n",
            encoding="utf-8",
        )


def _clear_output_preserving_git(output_root: Path) -> None:
    if not output_root.exists():
        return
    if not (output_root / ".git").exists():
        shutil.rmtree(output_root)
        return
    for child in output_root.iterdir():
        if child.name == ".git":
            continue
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


def export_oss_release(source_root: Path, output_root: Path) -> dict[str, int]:
    _clear_output_preserving_git(output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    copied = 0
    skipped = 0
    for item in sorted(source_root.rglob("*")):
        rel = item.relative_to(source_root)
        if should_exclude(rel):
            skipped += 1
            continue
        target = output_root / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            _sanitize_exported_file(rel, target)
            copied += 1
    oss_readme = source_root / "README.oss.md"
    if oss_readme.is_file():
        target_readme = output_root / "README.md"
        shutil.copy2(oss_readme, target_readme)
        _sanitize_exported_file(Path("README.md"), target_readme)
    return {"copied": copied, "skipped": skipped}


def main() -> None:
    parser = argparse.ArgumentParser(description="Export sanitized OSS release tree")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    stats = export_oss_release(root, args.output.resolve())
    print(f"Exported OSS release to {args.output.resolve()}: {stats}")


if __name__ == "__main__":
    main()
