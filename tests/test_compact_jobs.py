from contextlib import closing
import sqlite3

import pytest

from app import job_store as store
from scripts import compact_jobs as tool


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "jobs.sqlite3"
    store.init_job_store(path)
    store.save_job(store.JobRecord("j", "done", "", 100, 1, 1, user_id="u",
                                   upload_path="/app/data/uploads/original", annotation_state={"x": 1}), path)
    store.save_annotation_revision("j", "u", {}, {"x": 1}, db_path=path)
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE custom(id INTEGER PRIMARY KEY AUTOINCREMENT, value BLOB);
            INSERT INTO custom VALUES(9,x'ff');
            CREATE VIEW v AS SELECT id FROM custom;
            CREATE TRIGGER t AFTER INSERT ON custom BEGIN UPDATE custom SET value=NULL; END;
            PRAGMA user_version=17;
        """)
    return path


def test_verified_copy_switch_and_rollback(source):
    original = source.read_bytes()
    out = source.with_suffix(".sqlite3.compact")
    tool.compact(source)
    assert not out.exists()
    tool.compact(source, True)
    assert original == source.read_bytes()
    with pytest.raises(RuntimeError):
        tool.compact(source, True)
    backup = source.with_suffix(".original")
    source.rename(backup)
    out.rename(source)
    with closing(sqlite3.connect(source)) as db:
        assert db.execute("SELECT value FROM custom").fetchone() == (b"\xff",)
        assert db.execute("SELECT * FROM v").fetchone() == (9,)
        assert db.execute("PRAGMA user_version").fetchone() == (17,)
        assert db.execute("SELECT count(*) FROM annotation_revisions").fetchone() == (0,)
        assert db.execute("SELECT upload_path FROM jobs").fetchone()[0] == "/app/data/uploads/original"
    assert store.load_job("j", source).annotation_state == {"x": 1}
    source.rename(out)
    backup.rename(source)
    assert source.read_bytes() == original


def test_abort_on_space_sidecar_or_interruption(source, monkeypatch):
    original = source.read_bytes()
    with monkeypatch.context() as m:
        m.setattr(tool.shutil, "disk_usage", lambda path: type("Disk", (), {"free": 1}))
        with pytest.raises(RuntimeError, match="space"):
            tool.compact(source, True)
    wal = source.with_suffix(".sqlite3-wal")
    wal.touch()
    with pytest.raises(RuntimeError, match="sidecar"):
        tool.compact(source, True)
    wal.unlink()
    monkeypatch.setattr(tool.os, "link", lambda *args: 1/0)
    with pytest.raises(ZeroDivisionError):
        tool.compact(source, True)
    assert source.read_bytes() == original
    assert not list(source.parent.glob("*.compact*"))


def test_store_releases_database_after_transaction(tmp_path, monkeypatch):
    connections = []
    connect = store.connect

    def track(path):
        db = connect(path)
        connections.append(db)
        return db

    monkeypatch.setattr(store, "connect", track)
    store.init_job_store(tmp_path / "jobs.sqlite3")
    assert connections
    for db in connections:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            db.execute("SELECT 1")
