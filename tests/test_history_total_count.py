from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_history_entry_uses_api_total_instead_of_page_length() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "historyTotal = Number.isFinite(payload.total) ? payload.total : jobs.length;" in script
    assert 't("idle.historyCount", { count: historyTotal })' in script
    assert 't("idle.historyCount", { count: jobs.length })' not in script


def test_job_list_response_exposes_total(monkeypatch) -> None:
    from app import main
    from app.auth import CurrentUser

    monkeypatch.setattr(main, "recent_jobs", lambda user, limit, offset: ([], 25))
    response = main.list_recent_jobs(CurrentUser(user_id="u"), limit=1, offset=25)
    assert response.jobs == []
    assert response.total == 25
