#!/usr/bin/env python3
"""End-to-end HTTP acceptance test across real multi-format engineering drawings.

Exercises the full live FastAPI workflow in an isolated temporary workspace:
1. Web workbench root (`GET /`) & capabilities (`GET /api/config`)
2. File upload (`POST /api/process`) across Channel A (DXF / STEP PMI), Channel B (Vector PDF),
   and Channel C (outlined PDF / CAD PNG / scanned JPG)
3. Job polling (`GET /api/jobs/{job_id}`) + Schema v2 decimal fields & crops check
4. Mode 2 Box+Balloon Region OCR (`POST /api/jobs/{job_id}/region-ocr`)
5. Red quality-gate 409 export blocking & HITL review unlock (`PUT /api/jobs/{job_id}/annotations`)
6. Excel export verification (`standard`, `as9102_form3` with `expand_quantity=true&embed_crops=true`, `ppap`)
"""

from __future__ import annotations

import io
import json
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import openpyxl
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import config, main
from app.job_store import init_job_store


DEFAULT_DRAWINGS: list[tuple[str, Path, str | None]] = [
    ("dxf_native", ROOT / "tests/fixtures/regression/01_native_dxf_override_iso.dxf", None),
    ("step_pmi", ROOT / "tests/fixtures/regression/04_step_ap242_pmi.step", None),
    ("vector_pdf_3layer", ROOT / "tests/fixtures/regression/02_vector_pdf_shx_3layers.pdf", None),
    ("red_gate_pdf", ROOT / "tests/fixtures/regression/03_rule_conflict_red_gate.pdf", None),
    ("cadsy_asme_png", ROOT / "benchmarks/data/cadsy-cad-technical-drawings/images/test/part_0034_asme.png", None),
    ("sample_jpg", ROOT / "assets/sample.jpg", None),
]


def discover_drawings() -> list[tuple[str, Path, str | None]]:
    drawings = list(DEFAULT_DRAWINGS)
    private_customer_dir = ROOT / "benchmarks/data/private/customer"
    if private_customer_dir.is_dir():
        pdfs = sorted(
            p for p in private_customer_dir.iterdir()
            if p.is_file() and p.suffix.lower() == ".pdf"
        )
        for idx, pdf_path in enumerate(pdfs[:4], start=1):
            drawings.append((f"private_pdf_{idx}", pdf_path, "1"))
    nist_sample = ROOT / "benchmarks/data/private/nist-mbe-pmi/pdfs/CTC-01.pdf"
    if nist_sample.is_file():
        drawings.append(("nist_ctc01", nist_sample, "1"))
    return drawings


def run_acceptance() -> int:
    with TemporaryDirectory(prefix="drawing-ocr-e2e-") as tmp:
        tmp_path = Path(tmp)
        import app.ingest.dxf_reader as dxf_mod
        import app.ingest.step_pmi_reader as pmi_mod
        import app.job_store as store_mod
        import app.pdf as pdf_mod
        import app.pipeline as pipe_mod
        import app.region_ocr as reg_mod
        import app.schema.characteristic as schema_mod

        for mod in (config, main, pipe_mod, dxf_mod, pmi_mod, schema_mod, reg_mod, pdf_mod):
            if hasattr(mod, "OUTPUT_DIR"):
                setattr(mod, "OUTPUT_DIR", tmp_path / "outputs")
            if hasattr(mod, "UPLOAD_DIR"):
                setattr(mod, "UPLOAD_DIR", tmp_path / "uploads")
        (tmp_path / "outputs").mkdir(parents=True, exist_ok=True)
        (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)
        store_mod.JOB_DB_PATH = tmp_path / "jobs.sqlite3"
        config.JOB_DB_PATH = tmp_path / "jobs.sqlite3"
        init_job_store(tmp_path / "jobs.sqlite3")

        client = TestClient(main.app)

        r_root = client.get("/")
        assert r_root.status_code == 200, f"GET / failed: {r_root.status_code}"
        assert 'value="rapidocr" selected' in r_root.text, "UI default route not rapidocr"
        r_cfg = client.get("/api/config")
        assert r_cfg.status_code == 200
        cfg = r_cfg.json()
        print(
            f"[WEB/CONFIG OK] edition={cfg['edition']} default_provider={cfg['default_ocr_provider']} "
            f"auth_required={cfg.get('auth_required')}"
        )

        results = []
        failures = 0
        for label, path, selected_pages in discover_drawings():
            if not path.is_file():
                print(f"[SKIP] {label}: missing {path}")
                continue
            t0 = time.perf_counter()
            data = {"ocr_provider": "rapidocr"}
            if selected_pages:
                data["selected_pages"] = selected_pages
            with path.open("rb") as f:
                resp = client.post("/api/process", files={"file": (path.name, f.read())}, data=data)
            if resp.status_code != 200:
                failures += 1
                results.append({"label": label, "status": "UPLOAD_FAIL", "code": resp.status_code, "detail": resp.text[:240]})
                print(f"[FAIL] {label} upload {resp.status_code}: {resp.text[:240]}")
                continue
            job_id = resp.json()["job_id"]

            job = None
            for _ in range(480):
                jr = client.get(f"/api/jobs/{job_id}")
                assert jr.status_code == 200
                job = jr.json()
                if job["status"] in {"done", "failed"}:
                    break
                time.sleep(0.25)
            elapsed = round(time.perf_counter() - t0, 2)
            if not job or job["status"] != "done":
                failures += 1
                results.append({"label": label, "status": "JOB_FAIL", "elapsed_s": elapsed, "error": (job or {}).get("error")})
                print(f"[FAIL] {label} job failed in {elapsed}s: {(job or {}).get('error')}")
                continue

            res = job.get("result") or job
            hits = res.get("gdt_dimensions") or []
            std_chars = res.get("standard_characteristics") or []
            gate = res.get("quality_gate_summary") or {}
            modes = [a.get("processing_mode") for a in (res.get("page_artifacts") or [])]
            routes = sorted({c.get("source_route", "") for c in std_chars})
            decimal_ok = sum(1 for c in std_chars if (c.get("parsed") or {}).get("nominal_str") is not None)
            crops_exist = sum(
                1
                for c in std_chars
                if (c.get("geometry") or {}).get("crop_image_ref")
                and (tmp_path / "outputs" / job_id / c["geometry"]["crop_image_ref"]).is_file()
            )

            roi_ms = None
            roi_ok = None
            first_bbox_hit = next((h for h in hits if len(h.get("bbox") or []) == 4), None)
            if first_bbox_hit:
                t_roi = time.perf_counter()
                rr = client.post(
                    f"/api/jobs/{job_id}/region-ocr",
                    json={"page": first_bbox_hit["page"], "bbox": first_bbox_hit["bbox"]},
                )
                roi_ms = round((time.perf_counter() - t_roi) * 1000, 1)
                roi_payload = rr.json() if rr.status_code == 200 else {"error": rr.text[:120]}
                roi_ok = rr.status_code == 200 and not roi_payload.get("error")

            red_blocked_409 = None
            if gate.get("unresolved_red", 0) > 0:
                r_block = client.get(f"/api/jobs/{job_id}/excel?template=as9102_form3")
                red_blocked_409 = r_block.status_code == 409
                reviewed_hits = []
                for h in hits:
                    hc = json.loads(json.dumps(h))
                    props = hc.setdefault("properties", {})
                    if (props.get("quality_gate") or {}).get("gate_status") == "red":
                        props["review_status"] = "confirmed"
                        props.setdefault("review_state", {})["status"] = "confirmed"
                        props["review_state"]["edited_by_user"] = True
                    reviewed_hits.append(hc)
                r_put = client.put(
                    f"/api/jobs/{job_id}/annotations",
                    json={"gdt_dimensions": reviewed_hits},
                )
                assert r_put.status_code == 200, f"PUT annotations failed: {r_put.status_code}"

            exports = {}
            export_ok = True
            for tpl, params in [
                ("standard", "template=standard"),
                ("as9102_form3", "template=as9102_form3&expand_quantity=true&embed_crops=true"),
                ("ppap", "template=ppap"),
            ]:
                er = client.get(f"/api/jobs/{job_id}/excel?{params}")
                if er.status_code != 200:
                    export_ok = False
                    exports[tpl] = f"ERR_{er.status_code}:{er.text[:120]}"
                else:
                    wb = openpyxl.load_workbook(io.BytesIO(er.content))
                    ws = wb.active
                    img_count = sum(len(getattr(s, "_images", [])) for s in wb.worksheets)
                    min_rows = (5 if tpl == "as9102_form3" else 4) + len(hits)
                    if len(hits) > 0 and ws.max_row < min_rows:
                        export_ok = False
                    exports[tpl] = {
                        "kb": round(len(er.content) / 1024, 1),
                        "rows": ws.max_row,
                        "images": img_count,
                    }

            if len(hits) == 0 or not export_ok or roi_ok is False:
                failures += 1

            row = {
                "label": label,
                "status": "OK" if (len(hits) > 0 and export_ok and roi_ok is not False) else "WARN",
                "elapsed_s": elapsed,
                "modes": modes,
                "routes": routes,
                "hits": len(hits),
                "decimal_ok": decimal_ok,
                "crops_ok": crops_exist,
                "gate": gate,
                "red_blocked_409": red_blocked_409,
                "roi_ms": roi_ms,
                "roi_ok": roi_ok,
                "exports": exports,
                "sample_texts": [h["text"] for h in hits[:6]],
            }
            results.append(row)
            print(
                f"[{row['status']:4s}] {label:18s} | {elapsed:5.2f}s | mode={modes} | hits={len(hits):3d} "
                f"| gate(G/Y/R)={gate.get('green',0)}/{gate.get('yellow',0)}/{gate.get('red',0)} "
                f"| red409={red_blocked_409} | roi={roi_ms}ms({roi_ok}) "
                f"| as9102={exports.get('as9102_form3')}"
            )

        print(f"\nSUMMARY: {len(results) - failures}/{len(results)} passed cleanly.")
        return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(run_acceptance())
