"""Offline, read-only source. Default dry run. --write produces a verified sibling, never switches it."""
import argparse
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import sys
from time import monotonic


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def check_offline(path):
    for suffix in ("-wal", "-shm", "-journal"):
        require(not Path(str(path) + suffix).exists(), "SQLite sidecar present: " + suffix)
    if sys.platform.startswith("linux"):
        for fd in Path("/proc").glob("[0-9]*/fd/*"):
            try:
                if fd.samefile(path):
                    raise RuntimeError("database open by PID " + fd.parts[2])
            except FileNotFoundError:
                pass


def schema(db):
    return db.execute("""SELECT type,name,sql FROM sqlite_master
                         WHERE sql IS NOT NULL AND name NOT GLOB 'sqlite_*'
                         ORDER BY type,name""").fetchall()


def fingerprint(db, table, copy_to=None):
    name = '"' + table.replace('"', '""') + '"'
    columns = db.execute("PRAGMA table_info(" + name + ")").fetchall()
    require(columns and not any(c[1].lower() == "rowid" for c in columns), "unsupported schema: " + table)
    combine = hashlib.sha256()
    count = size = 0
    # Preserve implicit row IDs too. Unsupported schemas fail before publication.
    query = "SELECT rowid,* FROM " + name + " ORDER BY rowid"
    insert = "INSERT INTO " + name + "(rowid," + ",".join('"' + c[1].replace('"','""') + '"' for c in columns)
    insert += ") VALUES (" + ",".join("?" for _ in range(len(columns)+1)) + ")"
    for row in db.execute(query):
        count += 1
        for value in row:
            data = value if isinstance(value, bytes) else str(value).encode()
            size += len(data)
            combine.update(("%s:%d:" % (type(value).__name__, len(data))).encode())
            combine.update(data)
        if copy_to is not None:
            copy_to.execute(insert, row)
    return count, size, combine.digest()


def check_db(db):
    require(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "integrity check failed")
    require(db.execute("PRAGMA foreign_key_check").fetchone() is None, "foreign key violation")


def compact(path, write=False):
    path = path.resolve(strict=True)
    out = path.with_name(path.name + ".compact")
    tmp = out.with_name(out.name + ".partial")
    require(not out.exists() and not tmp.exists(), "output or partial file already exists")
    check_offline(path)
    initial = path.stat()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0)) as src:
        src.execute("PRAGMA cache_size=-8192")
        require(src.execute("PRAGMA journal_mode").fetchone()[0] != "wal", "WAL mode: stop and checkpoint separately")
        src.execute("BEGIN")
        ddl = schema(src)
        tables = [name for kind, name, sql in ddl if kind == "table"]
        require({"jobs", "annotation_revisions"} <= set(tables), "wrong source database")
        require(not any("VIRTUAL TABLE" in sql.upper() for _, _, sql in ddl), "virtual tables unsupported")
        tables.remove("annotation_revisions")
        if src.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone():
            tables.append("sqlite_sequence")
        check_db(src)
        print("excluded revisions", src.execute("SELECT count(*) FROM annotation_revisions").fetchone()[0])
        expected = {}
        for table in tables:
            expected[table] = fingerprint(src, table)
            print(table, "rows, bytes", *expected[table][:2])
        required = sum(v[1] for v in expected.values()) * 3 + 512 * 1024**2
        print("estimated minimum free bytes", required)
        require(shutil.disk_usage(path.parent).free >= required, "insufficient space")
        if not write:
            return
        tmp.touch(mode=0o600, exist_ok=False)
        try:
            with closing(sqlite3.connect(str(tmp))) as dst:
                dst.execute("PRAGMA cache_size=-8192")
                dst.execute("PRAGMA temp_store=FILE")
                dst.execute("BEGIN")
                for key in ("user_version", "application_id"):
                    dst.execute("PRAGMA %s=%d" % (key, src.execute("PRAGMA "+key).fetchone()[0]))
                for kind, name, sql in ddl:
                    if kind == "table":
                        dst.execute(sql)
                for table in tables:
                    if table == "sqlite_sequence":
                        dst.execute("DELETE FROM sqlite_sequence")
                    fingerprint(src, table, dst)
                for kind, name, sql in ddl:
                    if kind != "table":
                        dst.execute(sql)
                dst.commit()
            with closing(sqlite3.connect(tmp.as_uri()+"?mode=ro", uri=True)) as verify:
                check_db(verify)
                require(schema(verify) == ddl, "schema mismatch")
                require(verify.execute("SELECT count(*) FROM annotation_revisions").fetchone() == (0,), "history present")
                for table in tables:
                    require(fingerprint(verify, table) == expected[table], "hash mismatch: " + table)
            require(path.stat().st_ino == initial.st_ino and
                    path.stat().st_mtime_ns == initial.st_mtime_ns, "source changed")
            for suffix in ("-journal", "-wal", "-shm"):
                require(not Path(str(path)+suffix).exists(), "source became active")
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                os.chown(str(tmp), initial.st_uid, initial.st_gid)
            os.link(str(tmp), str(out))
            print("VERIFIED", out, out.stat().st_size)
        finally:
            tmp.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    start = monotonic()
    compact(args.source, args.write)
    print("elapsed seconds", round(monotonic()-start, 2))
