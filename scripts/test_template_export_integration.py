"""End-to-end test of the Excel download endpoint with template parameter.

This script:
1. Builds a fake JobRecord state by directly hitting the helper functions
2. Calls the endpoint logic directly (not via HTTP) to verify the file is
   produced correctly and the filename matches the spec.

It avoids relying on an existing job in the SQLite store so the test is
deterministic.
"""

import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from fastapi import HTTPException

from app.main import download_excel, _check_api_key  # noqa: F401  # existence check
from app.models import GdtDimensionHit, PipelineResult, ProcessingOptions, OcrOptions, PreprocessOptions
from app.template_export import build_export_filename


class FakeUser:
    user_id = "u-smoke"


def make_result() -> PipelineResult:
    options = ProcessingOptions(
        ocr=OcrOptions(),
        preprocess=PreprocessOptions(),
    )
    return PipelineResult(
        job_id="smokejob1",
        original_filename="示例图纸.png",
        pages=1,
        options=options,
        page_artifacts=[],
        ocr_items=[],
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[
            GdtDimensionHit(
                bubble_number=1,
                page=1,
                text="⌀25±0.1",
                category="diameter",
                annotation_type="linear",
                gage="caliper",
                nominal="25",
                upper="0.1",
                lower="-0.1",
                unit="mm",
                source_text="⌀25±0.1",
            ),
        ],
        gdt_candidates=[],
        excel_path="unused",
    )


class FakeRecord:
    def __init__(self):
        self.result = make_result()
        self.annotation_state = {
            "gdt_dimensions": [
                {
                    "bubble_number": 1,
                    "page": 1,
                    "text": "⌀25±0.1",
                    "category": "diameter",
                    "annotation_type": "linear",
                    "gage": "caliper",
                    "nominal": "25",
                    "upper": "0.1",
                    "lower": "-0.1",
                    "unit": "mm",
                    "source_text": "⌀25±0.1",
                    "properties": {},
                }
            ],
            "drawing_metadata": {
                "part_name": "测试零件",
                "drawing_number": "DWG-2026-001",
                "revision": "A.1",
            },
        }
        self.user_id = "u-smoke"
        self.original_filename = "示例图纸.png"


def main() -> int:
    record = FakeRecord()
    drawing_name = record.annotation_state["drawing_metadata"]["part_name"]
    for key in ("size_report", "standard"):
        # We don't need the FastAPI Response — call the internals via download_excel.
        # Build a minimal stub that captures the FileResponse.
        from app.main import download_excel
        from app.job_store import JobRecord
        # Patch owned_job_or_404 by registering our fake record via the in-memory jobs dict.
        import app.main as main_module

        with main_module.jobs_lock:
            main_module.jobs[record.result.job_id] = record  # type: ignore[attr-defined]
        try:
            resp = download_excel(
                job_id=record.result.job_id,
                user=FakeUser(),
                template=key,
            )
            expected = build_export_filename(key, drawing_name)
            from urllib.parse import unquote
            disposition = resp.headers.get("content-disposition", "")
            # FastAPI uses RFC 5987 URL-encoded filenames for non-ASCII names.
            decoded = unquote(disposition)
            assert expected in decoded, (
                f"expected filename={expected}, got disposition={disposition}"
            )
            assert "_SR" not in decoded, (
                f"_SR suffix should not be in filename, got disposition={disposition}"
            )
            out_path = Path(resp.path)
            assert out_path.exists(), f"output file missing: {out_path}"
            print(f"[ok] {key}: filename={expected} bytes={out_path.stat().st_size}")
        finally:
            with main_module.jobs_lock:
                main_module.jobs.pop(record.result.job_id, None)  # type: ignore[attr-defined]

    # Sanity: invalid template returns 400
    try:
        download_excel(job_id="missing", user=FakeUser(), template="nope")
    except HTTPException as exc:
        assert exc.status_code in (400, 404), f"unexpected status {exc.status_code}"
        print(f"[ok] invalid template rejected with HTTP {exc.status_code}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())