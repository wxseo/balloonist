import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from scripts.prepare_benchmark import (
    prepare_roboflow_gdt_symbols,
    prepare_roboflow_technical_drawing_regions,
)


def test_prepare_roboflow_gdt_symbols_converts_coco_splits(tmp_path):
    source_root = tmp_path / "source"
    for split_index, split in enumerate(("train", "valid", "test"), start=1):
        split_dir = source_root / split
        split_dir.mkdir(parents=True)
        image_name = f"{split}.png"
        Image.new("RGB", (64, 48), (split_index * 30, 255, 255)).save(split_dir / image_name)
        payload = {
            "images": [{"id": split_index, "file_name": image_name, "width": 64, "height": 48}],
            "categories": [{"id": 1, "name": "profile of surface"}],
            "annotations": [
                {
                    "id": split_index,
                    "image_id": split_index,
                    "category_id": 1,
                    "bbox": [10, 8, 20, 12],
                    "area": 240,
                    "iscrowd": 0,
                }
            ],
        }
        (split_dir / "_annotations.coco.json").write_text(json.dumps(payload), encoding="utf-8")

    archive = tmp_path / "dataset.zip"
    with ZipFile(archive, "w") as output:
        for path in source_root.rglob("*"):
            if path.is_file():
                output.write(path, path.relative_to(source_root))

    summary = prepare_roboflow_gdt_symbols(tmp_path / "output", archive_path=archive)
    dataset_dir = Path(str(summary["dataset_dir"]))
    manifest = json.loads((dataset_dir / "manifest.json").read_text(encoding="utf-8"))
    truth_files = list((dataset_dir / "ground_truth").glob("*.json"))

    assert summary["sample_count"] == 3
    assert summary["annotation_count"] == 3
    assert manifest["split_counts"] == {"train": 1, "valid": 1, "test": 1}
    assert manifest["category_counts"] == {"profile_of_surface": 3}
    assert len(truth_files) == 3
    converted = json.loads(truth_files[0].read_text(encoding="utf-8"))
    assert converted["annotations"][0]["polygon"] == [
        [10.0, 8.0],
        [30.0, 8.0],
        [30.0, 20.0],
        [10.0, 20.0],
    ]


def test_prepare_technical_drawing_regions_normalizes_categories_and_freezes_holdout(tmp_path):
    source_root = tmp_path / "source"
    source_categories = [
        "Dimension",
        "width",
        "height",
        "depth",
        "Gd_tolerance",
        "Tolerance",
        "Table",
        "Note",
        "Surface_roughness",
        "Thread_callout",
        "Part_type",
    ]
    image_index = 0
    for split, image_count in (("train", 8), ("valid", 2), ("test", 2)):
        split_dir = source_root / split
        split_dir.mkdir(parents=True)
        images = []
        annotations = []
        for split_index in range(image_count):
            image_index += 1
            if split == "test" and split_index == 0:
                image_name = "EN-Shape-and-position-tolerance-marks.rf.legend.png"
            elif split_index == 0 and split in {"train", "valid"}:
                image_name = f"shared.rf.{split}.png"
            else:
                image_name = f"drawing-{image_index}.rf.export.png"
            Image.new("RGB", (64, 48), (image_index * 10, 255, 255)).save(split_dir / image_name)
            images.append({"id": image_index, "file_name": image_name, "width": 64, "height": 48})
            annotations.append(
                {
                    "id": image_index,
                    "image_id": image_index,
                    "category_id": (image_index - 1) % len(source_categories) + 1,
                    "bbox": [10, 8, 20, 12],
                    "area": 240,
                    "iscrowd": 0,
                }
            )
        payload = {
            "images": images,
            "categories": [
                {"id": index, "name": name}
                for index, name in enumerate(source_categories, start=1)
            ],
            "annotations": annotations,
        }
        (split_dir / "_annotations.coco.json").write_text(json.dumps(payload), encoding="utf-8")

    archive = tmp_path / "regions.zip"
    with ZipFile(archive, "w") as output:
        for path in source_root.rglob("*"):
            if path.is_file():
                output.write(path, path.relative_to(source_root))

    summary = prepare_roboflow_technical_drawing_regions(
        tmp_path / "output",
        archive_path=archive,
    )
    dataset_dir = Path(str(summary["dataset_dir"]))
    manifest = json.loads((dataset_dir / "manifest.json").read_text(encoding="utf-8"))
    truth_payloads = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in (dataset_dir / "ground_truth").glob("*.json")
    ]

    assert summary["sample_count"] == 12
    assert summary["test_sample_count"] >= 2
    assert manifest["category_counts"]["dimension_region"] == 5
    assert manifest["category_counts"]["gdt_region"] == 1
    assert manifest["benchmark_cross_split_source_groups"] == []
    assert all(
        payload["benchmark_split"] == "development"
        for payload in truth_payloads
        if "EN-Shape-and-position-tolerance-marks" in payload["image"]
    )
    shared_splits = {
        payload["benchmark_split"]
        for payload in truth_payloads
        if payload["source_group"] == "shared"
    }
    assert len(shared_splits) == 1
    dimension_annotation = next(
        annotation
        for payload in truth_payloads
        for annotation in payload["annotations"]
        if annotation["attributes"]["source_category"] == "width"
    )
    assert dimension_annotation["category"] == "dimension_region"
