from concurrent.futures import ThreadPoolExecutor
import sqlite3

from app import job_store as store


def test_history_bounded_and_backward_compatible(tmp_path):
    path = tmp_path / "jobs.db"
    store.init_job_store(path)
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO annotation_revisions(job_id,before_json,after_json,created_at) VALUES('old','{}','{}',0)")
    def write(i):
        store.save_annotation_revision("j", "u", {"n": i}, {"n": i+1}, db_path=path)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(write, range(15)))
    assert store.save_annotation_revision("j", "u", {}, {}, db_path=path) is None
    rows = store.list_annotation_revisions("j", db_path=path)
    assert len(rows) == 10
    assert [r["revision_id"] for r in rows] == list(range(16, 6, -1))
    assert all(r["before"]["n"] + 1 == r["after"]["n"] for r in rows)
    assert store.list_annotation_revisions("old", db_path=path)[0]["after"] == {}
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT count(*) FROM annotation_revisions").fetchone()[0] == 11


def test_selective_reads_and_recovery(tmp_path, monkeypatch):
    path = tmp_path / "jobs.db"
    store.init_job_store(path)
    for i in range(4):
        store.save_job(store.JobRecord(str(i), "running" if i == 0 else "done", "", 0, i, i,
                                      user_id=str(i%2), annotation_state={"gdt_dimensions": [{}]}), path)
    store.recover_interrupted_jobs(path)
    monkeypatch.setattr(store, "load_jobs", lambda *a, **kw: 1/0)
    assert store.load_job("0", path).status == "failed"
    assert store.load_job("missing", path) is None
    monkeypatch.setattr(store, "load_job", lambda *a, **kw: 1/0)
    page, count = store.recent_jobs("1", 1, 1, path)
    assert count == 2 and page[0].job_id == "1" and page[0].gdt_dimensions == 1


def test_state_and_history_rollback_together(tmp_path):
    import pytest

    path = tmp_path / "jobs.db"
    store.init_job_store(path)
    record = store.JobRecord("j", "done", "", 100, 0, 0, user_id="u")
    store.save_job(record, path)
    stale = store.load_job("j", path)
    store.save_annotation_revision("j", "u", {}, {"x": 1}, record, db_path=path)
    with pytest.raises(store.StaleAnnotationError):
        store.save_annotation_revision("j", "u", {}, {"x": 2}, stale, db_path=path)
    with sqlite3.connect(path) as db:
        db.execute("""CREATE TRIGGER fail BEFORE INSERT ON annotation_revisions
                      BEGIN SELECT RAISE(ABORT,'test'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        store.save_annotation_revision("j", "u", {"x": 1}, {"x": 3}, record, db_path=path)
    assert store.load_job("j", path).annotation_state == record.annotation_state == {"x": 1}
    assert len(store.list_annotation_revisions("j", db_path=path)) == 1


def test_saved_state_survives_eviction_and_history_replay(tmp_path, monkeypatch):
    from app import main
    from app.auth import CurrentUser
    from app.models import AnnotationStateRequest, PipelineResult, ProcessingOptions

    path = tmp_path / "jobs.db"
    store.init_job_store(path)
    result = PipelineResult(job_id="persist", original_filename="demo", pages=1, options=ProcessingOptions(),
                            page_artifacts=[], ocr_items=[], dimensions=[], tolerances=[], gdt_dimensions=[],
                            excel_path="demo")
    store.save_job(store.JobRecord("persist", "done", "", 100, 1, 1, user_id="u", result=result), path)
    monkeypatch.setattr(main, "load_job", lambda key: store.load_job(key, path))
    monkeypatch.setattr(main, "save_annotation_revision", lambda *args: store.save_annotation_revision(*args, db_path=path))
    monkeypatch.setattr(main, "append_training_feedback", lambda *args: None)
    user = CurrentUser(user_id="u")
    for n in range(12):
        request = AnnotationStateRequest(gdt_dimensions=[], bubble_scale=1+n/100)
        main.save_annotation_state("persist", request, user)
        main.save_annotation_state("persist", request, user)
    rows = store.list_annotation_revisions("persist", db_path=path)
    assert len(rows) == 10 and rows[0]["revision_id"] == 12
    assert rows[0]["after"] == store.load_job("persist", path).annotation_state
    main.save_annotation_state("persist", AnnotationStateRequest.model_validate(rows[-1]["before"]), user)
    assert store.load_job("persist", path).annotation_state == rows[-1]["before"]
    assert "persist" not in main.jobs
