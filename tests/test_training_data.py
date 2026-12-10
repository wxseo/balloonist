from pathlib import Path

import pytest
from PIL import Image

from app.training_data import (
    export_cvat_xml,
    export_training_artifacts,
    import_cvat_xml,
    validate_dataset_splits,
    validate_training_sample,
)
from scripts.compare_detector_runs import choose


CVAT_XML = """<?xml version="1.0" encoding="utf-8"?>
<annotations>
  <image id="0" name="drawing.png" width="120" height="80">
    <box label="dimension_callout" xtl="20" ytl="20" xbr="80" ybr="40" rotation="15">
      <attribute name="raw_text">⌀20H7</attribute>
      <attribute name="subtype">fit</attribute>
      <attribute name="source_family">customer-a-part-1</attribute>
    </box>
  </image>
</annotations>
"""


def make_samples(tmp_path: Path) -> list[dict]:
    images = tmp_path / "images"
    images.mkdir(exist_ok=True)
    Image.new("RGB", (120, 80), "white").save(images / "drawing.png")
    xml_path = tmp_path / "annotations.xml"
    xml_path.write_text(CVAT_XML, encoding="utf-8")
    return import_cvat_xml(
        xml_path,
        images,
        dataset="pilot-v1",
        split="train",
        default_source_family="customer-a-part-1",
    )


def test_cvat_rotated_box_round_trip(tmp_path: Path) -> None:
    samples = make_samples(tmp_path)
    exported = export_cvat_xml(samples, tmp_path / "roundtrip.xml")
    restored = import_cvat_xml(
        exported,
        tmp_path / "images",
        dataset="pilot-v1",
        split="train",
        default_source_family="customer-a-part-1",
    )

    assert restored[0]["annotations"][0]["raw_text"] == "⌀20H7"
    assert restored[0]["annotations"][0]["subtype"] == "fit"
    assert restored[0]["annotations"][0]["orientation"] == pytest.approx(15, abs=0.1)


def test_exports_rotated_horizontal_and_ocr_training_artifacts(tmp_path: Path) -> None:
    samples = make_samples(tmp_path)

    artifacts = export_training_artifacts(samples, tmp_path / "output")

    assert (artifacts["rotated"] / "annotations" / "instance_train.json").is_file()
    assert (artifacts["horizontal"] / "annotations" / "instance_train.json").is_file()
    labels = (artifacts["ocr"] / "rec_gt_train.txt").read_text(encoding="utf-8")
    assert "⌀20H7" in labels

    validation_sample = {**samples[0], "sample_id": "drawing-val", "split": "validation", "source_family": "customer-b"}
    validation_artifacts = export_training_artifacts([validation_sample], tmp_path / "validation-output")
    assert (validation_artifacts["rotated"] / "annotations" / "instance_val.json").is_file()


def test_validation_rejects_empty_text_out_of_bounds_and_split_leakage(tmp_path: Path) -> None:
    samples = make_samples(tmp_path)
    invalid = {**samples[0], "annotations": [{**samples[0]["annotations"][0], "raw_text": ""}]}
    with pytest.raises(ValueError, match="raw_text"):
        validate_training_sample(invalid)

    invalid = {
        **samples[0],
        "annotations": [{**samples[0]["annotations"][0], "polygon": [[-1, 0], [1, 0], [1, 1], [0, 1]]}],
    }
    with pytest.raises(ValueError, match="越界"):
        validate_training_sample(invalid)

    copied = {**samples[0], "sample_id": "copy", "split": "test"}
    errors = validate_dataset_splits([samples[0], copied])
    assert any("source_family" in error for error in errors)
    assert any("重复图像" in error for error in errors)


def test_detector_selection_uses_f1_then_oriented_recall_then_cpu() -> None:
    rotated = {"model": "PP-YOLOE-R", "end_to_end_f1": 0.86, "rotated_recall": 0.91, "vertical_recall": 0.9, "cpu_ms": 420}
    horizontal = {"model": "RT-DETR", "end_to_end_f1": 0.84, "rotated_recall": 0.93, "vertical_recall": 0.92, "cpu_ms": 300}
    assert choose(rotated, horizontal)[0]["model"] == "PP-YOLOE-R"

    horizontal["end_to_end_f1"] = 0.855
    assert choose(rotated, horizontal)[0]["model"] == "RT-DETR"

    horizontal.update({"rotated_recall": 0.91, "vertical_recall": 0.9})
    assert choose(rotated, horizontal)[0]["model"] == "RT-DETR"


def test_multiclass_cvat_and_coco_exports(tmp_path: Path) -> None:
    samples = make_samples(tmp_path)
    sample = samples[0]
    sample["annotations"].append(
        {
            "id": "drawing:0002",
            "label": "gdt_frame",
            "subtype": "gdt",
            "raw_text": "⌖|0.1|A|B|",
            "normalized_text": "⌖|0.1|A|B|",
            "polygon": [[10, 50], [70, 50], [70, 70], [10, 70]],
            "bbox": [10, 50, 70, 70],
            "orientation": 0,
            "review_status": "confirmed",
            "source_family": "customer-a-part-1",
            "leader_path": [[70, 60], [100, 75]],
            "arrow_anchor": [100, 75],
        }
    )
    validate_training_sample(sample)

    output = export_training_artifacts(samples, tmp_path / "multiclass")
    coco = (output["rotated"] / "annotations" / "instance_train.json").read_text(encoding="utf-8")
    cvat = export_cvat_xml(samples, tmp_path / "multi.xml").read_text(encoding="utf-8")

    assert '"name": "gdt_frame"' in coco
    assert 'label="gdt_frame"' in cvat
