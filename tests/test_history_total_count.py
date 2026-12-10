from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_history_entry_uses_api_total_instead_of_page_length() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "historyTotal = Number.isFinite(payload.total) ? payload.total : jobs.length;" in script
    assert 't("idle.historyCount", { count: historyTotal })' in script
    assert 't("idle.historyCount", { count: jobs.length })' not in script


def test_job_list_response_exposes_total() -> None:
    models = (ROOT / "app" / "models.py").read_text(encoding="utf-8")
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")

    assert "total: int = 0" in models
    assert "total=len(all_records)" in main
