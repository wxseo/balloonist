"""Run with python -m scripts.bench_job_store prototype|seed|measure [path]. Synthetic data only."""
import json
import random
import resource
import sqlite3
import sys
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from app import job_store as store
from app.models import PipelineResult, ProcessingOptions


def sample():
    rng = random.Random(453)
    return [{"id": n, "page": 1, "value": f"Ø{rng.random()*100:.3f}",
             "annotation_type": "dimension", "category": "linear", "tolerance": "±0.03",
             "bbox": rng.sample(range(2000), 4), "bubble": rng.sample(range(1000), 2)}
            for n in range(2170)]


def prototype():
    items = sample()
    states = []
    for i in range(11):
        items[i]["bubble"][0] += 1
        states.append(json.dumps(items, ensure_ascii=False).encode())
    for mode in ("pair", "single", "zlib1", "zlib6", "delta"):
        start = perf_counter()
        payload = []
        for a, b in zip(states, states[1:]):
            if mode == "pair":
                payload.extend([a, b])
            elif mode == "single":
                payload.append(a)
            elif mode.startswith("zlib"):
                payload.extend(zlib.compress(x, int(mode[-1])) for x in (a, b))
            else:
                changes = [(i, x) for i, (x, y) in enumerate(zip(json.loads(a), json.loads(b))) if x != y]
                payload.append(json.dumps(changes).encode())
        mid = perf_counter()
        current = json.loads(states[-1])
        for i in reversed(range(10)):
            if mode == "delta":
                for index, value in json.loads(payload[i]):
                    current[index] = value
            elif mode == "single":
                current = json.loads(payload[i])
            else:
                a, b = payload[i*2:i*2+2]
                if mode.startswith("zlib"):
                    a, b = zlib.decompress(a), zlib.decompress(b)
                assert json.loads(b) == current
                current = json.loads(a)
            assert current == json.loads(states[i])
        print(mode, sum(map(len, payload)), "bytes, encode/verify ms", round((mid-start)*1000), round((perf_counter()-mid)*1000))


def history_io():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.sqlite3"
        store.init_job_store(path)
        state = {"items": sample()}
        start = perf_counter()
        for i in range(12):
            changed = dict(state, bubble=i)
            store.save_annotation_revision("j", "u", state, changed, db_path=path)
            state = changed
        mid = perf_counter()
        rows = store.list_annotation_revisions("j", db_path=path)
        end = perf_counter()
        assert rows[0]["after"] == state
        print("ms/write, ms/read history, rows, bytes", (mid-start)*1000/12,
              (end-mid)*1000, len(rows), path.stat().st_size)


def seed(path, scale):
    from saas_private.auth import init_auth_store
    path.touch(exist_ok=False)
    path.with_suffix(".synthetic").touch(exist_ok=False)
    store.init_job_store(path)
    init_auth_store(path)
    items = sample()
    raw = json.dumps(items, ensure_ascii=False)
    result = PipelineResult(job_id="0", original_filename="demo", pages=1, options=ProcessingOptions(),
                            page_artifacts=[], ocr_items=[], dimensions=[], tolerances=[], gdt_dimensions=[],
                            excel_path="demo")
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA cache_size=-8192")
        db.execute("PRAGMA synchronous=OFF")
        db.executemany("INSERT INTO users(user_id,openid,created_at,last_login_at) VALUES(?,?,1,1)",
                       ((str(i), f'demo{i}') for i in range(453)))
        for n in range(935*scale):
            result.job_id = str(n)
            result.standard_characteristics = items * 44 + items[:670] if n == 0 else items + items[:110]
            state = {"gdt_dimensions": items*4 + items[:380] if n == 0 else items[:406]}
            db.execute("""INSERT INTO jobs(job_id,user_id,status,progress,created_at,updated_at,result_json,annotation_state_json)
                        VALUES(?,?,'done',100,1,?,?,?)""",
                       (str(n), str(n%453), n, result.model_dump_json() if n%935 < 778 else None,
                        json.dumps(state, ensure_ascii=False)))
        if scale == 1:
            for i in range(11726):
                j = i % 935
                db.execute("""INSERT INTO annotation_revisions(job_id,before_json,after_json,created_at)
                            VALUES(?,?,?,?)""", (str(j), raw if i else json.dumps(items*4 + items[:590], ensure_ascii=False),
                                                 raw.replace('"id": 0,', f'"id": {i+1},', 1), i))
    print(path.stat().st_size)


def measure(path):
    if not path.with_suffix(".synthetic").exists() or path.name == "jobs.sqlite3":
        raise ValueError("measure requires a synthetic seed database")
    start = perf_counter()
    if hasattr(store, "recover_interrupted_jobs"):
        store.recover_interrupted_jobs(path)
    else:
        all_jobs = store.load_jobs(path)
    mid = perf_counter()
    print("startup seconds, peak RSS (mac bytes/linux KiB)", mid-start, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
    assert store.load_job("1", path)
    end = perf_counter()
    print("detail seconds", end-mid)
    if hasattr(store, "recent_jobs"):
        store.recent_jobs("1", 20, 0, path)
    else:
        [store.job_summary(r) for r in sorted(all_jobs.values(), key=lambda r: -r.updated_at) if r.user_id == "1"][:20]
    print("list seconds", perf_counter()-end)


if __name__ == "__main__":
    if sys.argv[1] == "prototype":
        prototype()
        history_io()
    elif sys.argv[1] == "seed":
        seed(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv)>3 else 1)
    elif sys.argv[1] == "measure":
        measure(Path(sys.argv[2]))
