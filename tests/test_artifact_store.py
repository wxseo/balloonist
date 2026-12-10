from pathlib import Path

from app.artifact_store import artifact_object_name
from app.config import OUTPUT_DIR


def test_artifact_names_preserve_input_and_output_paths() -> None:
    upload = Path("/tmp/job123.pdf")
    output = OUTPUT_DIR / "job123" / "pages" / "page-1.png"

    assert artifact_object_name("job123", upload, upload) == "jobs/job123/input/job123.pdf"
    assert artifact_object_name("job123", output, upload) == "jobs/job123/outputs/job123/pages/page-1.png"
