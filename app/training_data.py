from __future__ import annotations

from hashlib import sha256
import json
from math import cos, radians, sin
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

from PIL import Image

from app.characteristics import normalize_characteristic_text, polygon_to_bbox
from app.model_recognition import ordered_polygon, polygon_orientation, rectify_polygon_crop


TRAINING_SCHEMA_VERSION = "2.0"
SUPPORTED_TRAINING_SCHEMA_VERSIONS = {"1.0", TRAINING_SCHEMA_VERSION}
VALID_SPLITS = {"train", "validation", "test"}
DETECTOR_CLASSES = (
    "dimension_callout",
    "gdt_frame",
    "surface_roughness",
    "note_block",
    "datum_feature",
    "title_block",
)
VALID_SUBTYPES = {
    "dimension_callout": {"linear", "diameter", "radius", "angle", "quantity", "hole", "thread", "tolerance", "fit", "basic", "reference", "other"},
    "gdt_frame": {"gdt", "other"},
    "surface_roughness": {"surface_roughness", "other"},
    "note_block": {"technical_requirement", "process_note", "inspection_note", "other"},
    "datum_feature": {"datum_feature", "other"},
    "title_block": {"title_block", "other"},
}
OCR_TRAINING_CLASSES = {"dimension_callout", "gdt_frame", "surface_roughness", "note_block", "title_block"}


def import_cvat_xml(
    xml_path: Path,
    images_dir: Path,
    *,
    dataset: str,
    split: str,
    default_source_family: str,
) -> list[dict]:
    if split not in VALID_SPLITS:
        raise ValueError(f"不支持的数据分组：{split}")
    root = ET.parse(xml_path).getroot()
    samples = []
    for image_node in root.findall(".//image"):
        image_name = str(image_node.attrib.get("name") or "")
        image_path = resolve_cvat_image(images_dir, image_name)
        width = int(image_node.attrib.get("width") or 0)
        height = int(image_node.attrib.get("height") or 0)
        if width <= 0 or height <= 0:
            with Image.open(image_path) as image:
                width, height = image.size
        annotations = []
        for index, box in enumerate(image_node.findall("box"), start=1):
            label = str(box.attrib.get("label") or "")
            if label not in DETECTOR_CLASSES:
                continue
            attributes = {
                str(node.attrib.get("name") or ""): str(node.text or "").strip()
                for node in box.findall("attribute")
            }
            raw_text = attributes.get("raw_text") or attributes.get("transcription") or ""
            subtype = attributes.get("subtype") or default_subtype(label)
            source_family = attributes.get("source_family") or default_source_family
            polygon = cvat_box_polygon(box)
            annotations.append(
                {
                    "id": f"{Path(image_name).stem}:{index:04d}",
                    "label": label,
                    "subtype": subtype,
                    "raw_text": raw_text,
                    "normalized_text": attributes.get("normalized_text") or normalize_training_text(raw_text, label),
                    "polygon": polygon,
                    "bbox": polygon_to_bbox(polygon),
                    "orientation": polygon_orientation(polygon),
                    "review_status": attributes.get("review_status") or "confirmed",
                    "source_family": source_family,
                }
            )
        payload = {
            "schema_version": TRAINING_SCHEMA_VERSION,
            "dataset": dataset,
            "sample_id": Path(image_name).stem,
            "split": split,
            "source_family": default_source_family,
            "image": str(image_path.resolve()),
            "image_sha256": file_sha256(image_path),
            "width": width,
            "height": height,
            "annotations": annotations,
        }
        validate_training_sample(payload)
        samples.append(payload)
    return samples


def resolve_cvat_image(images_dir: Path, image_name: str) -> Path:
    direct = images_dir / image_name
    if direct.is_file():
        return direct
    fallback = images_dir / Path(image_name).name
    if fallback.is_file():
        return fallback
    raise FileNotFoundError(f"CVAT 图像不存在：{image_name}")


def cvat_box_polygon(box: ET.Element) -> list[list[float]]:
    x1 = float(box.attrib["xtl"])
    y1 = float(box.attrib["ytl"])
    x2 = float(box.attrib["xbr"])
    y2 = float(box.attrib["ybr"])
    rotation = float(box.attrib.get("rotation") or 0.0)
    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2
    angle = radians(rotation)
    polygon = []
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        dx, dy = x - center_x, y - center_y
        polygon.append(
            [
                center_x + dx * cos(angle) - dy * sin(angle),
                center_y + dx * sin(angle) + dy * cos(angle),
            ]
        )
    return polygon


def export_cvat_xml(samples: list[dict], output_path: Path) -> Path:
    root = ET.Element("annotations")
    for image_id, sample in enumerate(samples):
        image_node = ET.SubElement(
            root,
            "image",
            {
                "id": str(image_id),
                "name": Path(sample["image"]).name,
                "width": str(sample["width"]),
                "height": str(sample["height"]),
            },
        )
        for annotation in sample["annotations"]:
            points = ordered_polygon(annotation["polygon"])
            if len(points) != 4:
                raise ValueError("导出 CVAT 时发现无效旋转框")
            top_left, top_right, _, bottom_left = points
            width = ((top_right[0] - top_left[0]) ** 2 + (top_right[1] - top_left[1]) ** 2) ** 0.5
            height = ((bottom_left[0] - top_left[0]) ** 2 + (bottom_left[1] - top_left[1]) ** 2) ** 0.5
            center_x = sum(point[0] for point in points) / 4
            center_y = sum(point[1] for point in points) / 4
            box = ET.SubElement(
                image_node,
                "box",
                {
                    "label": str(annotation["label"]),
                    "xtl": format_number(center_x - width / 2),
                    "ytl": format_number(center_y - height / 2),
                    "xbr": format_number(center_x + width / 2),
                    "ybr": format_number(center_y + height / 2),
                    "rotation": format_number(polygon_orientation(annotation["polygon"])),
                },
            )
            for name in ("raw_text", "normalized_text", "subtype", "source_family", "review_status"):
                node = ET.SubElement(box, "attribute", {"name": name})
                node.text = str(annotation.get(name) or sample.get(name) or "")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(output_path, encoding="utf-8", xml_declaration=True)
    return output_path


def write_canonical_samples(samples: list[dict], output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for sample in samples:
        target = output_dir / f"{sample['sample_id']}.json"
        target.write_text(json.dumps(sample, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(target)
    return written


def load_canonical_samples(directory: Path) -> list[dict]:
    samples = []
    for path in sorted(directory.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        validate_training_sample(payload)
        samples.append(payload)
    return samples


def validate_training_sample(payload: dict) -> None:
    if payload.get("schema_version") not in SUPPORTED_TRAINING_SCHEMA_VERSIONS:
        raise ValueError("训练样本 schema_version 不受支持")
    if payload.get("split") not in VALID_SPLITS:
        raise ValueError("训练样本 split 必须是 train、validation 或 test")
    width, height = int(payload.get("width") or 0), int(payload.get("height") or 0)
    if width <= 0 or height <= 0:
        raise ValueError("训练样本缺少有效图像尺寸")
    if not payload.get("source_family"):
        raise ValueError("训练样本缺少 source_family")
    for annotation in payload.get("annotations") or []:
        label = str(annotation.get("label") or "")
        if label not in DETECTOR_CLASSES:
            raise ValueError(f"不支持的检测类别：{label}")
        if annotation.get("subtype") not in VALID_SUBTYPES[label]:
            raise ValueError(f"不支持的子类型：{annotation.get('subtype')}")
        polygon = annotation.get("polygon") or []
        if len(polygon) != 4:
            raise ValueError("每个标注必须包含四点旋转框")
        if label in OCR_TRAINING_CLASSES and not annotation.get("raw_text"):
            raise ValueError("每个标注必须包含 raw_text")
        leader_path = annotation.get("leader_path") or []
        if leader_path and len(leader_path) < 2:
            raise ValueError("引线路径至少需要两个点")
        for x, y in [*polygon, *leader_path]:
            if not (0 <= float(x) <= width and 0 <= float(y) <= height):
                raise ValueError(f"标注点越界：{annotation.get('id')}")
        arrow_anchor = annotation.get("arrow_anchor")
        if arrow_anchor:
            x, y = arrow_anchor
            if not (0 <= float(x) <= width and 0 <= float(y) <= height):
                raise ValueError(f"箭头锚点越界：{annotation.get('id')}")


def validate_dataset_splits(samples: list[dict]) -> list[str]:
    errors = []
    family_splits: dict[str, set[str]] = {}
    hashes: dict[str, set[str]] = {}
    for sample in samples:
        family_splits.setdefault(str(sample["source_family"]), set()).add(str(sample["split"]))
        hashes.setdefault(str(sample["image_sha256"]), set()).add(str(sample["split"]))
    for family, splits in family_splits.items():
        if len(splits) > 1:
            errors.append(f"source_family {family!r} 跨集合：{sorted(splits)}")
    for digest, splits in hashes.items():
        if len(splits) > 1:
            errors.append(f"重复图像 {digest[:12]} 跨集合：{sorted(splits)}")
    return errors


def export_training_artifacts(samples: list[dict], output_dir: Path) -> dict[str, Path]:
    split_groups = {split: [sample for sample in samples if sample["split"] == split] for split in VALID_SPLITS}
    rotated_dir = output_dir / "paddlex_rotated"
    horizontal_dir = output_dir / "paddlex_horizontal"
    ocr_dir = output_dir / "paddleocr_recognition"
    for split, split_samples in split_groups.items():
        if not split_samples:
            continue
        export_coco(split_samples, rotated_dir, split=split, rotated=True)
        export_coco(split_samples, horizontal_dir, split=split, rotated=False)
        export_ocr_crops(split_samples, ocr_dir, split=split)
    return {"rotated": rotated_dir, "horizontal": horizontal_dir, "ocr": ocr_dir}


def export_coco(samples: list[dict], output_dir: Path, *, split: str, rotated: bool) -> Path:
    images_dir = output_dir / "images" / split
    annotations_dir = output_dir / "annotations"
    images_dir.mkdir(parents=True, exist_ok=True)
    annotations_dir.mkdir(parents=True, exist_ok=True)
    coco = {
        "info": {"description": "drawing-ocr vNext multi-class annotations"},
        "licenses": [],
        "categories": [{"id": index, "name": name} for index, name in enumerate(DETECTOR_CLASSES, start=1)],
        "images": [],
        "annotations": [],
    }
    annotation_id = 1
    for image_id, sample in enumerate(samples, start=1):
        source = Path(sample["image"])
        target_name = f"{sample['sample_id']}{source.suffix.lower()}"
        shutil.copy2(source, images_dir / target_name)
        coco["images"].append(
            {"id": image_id, "file_name": f"images/{split}/{target_name}", "width": sample["width"], "height": sample["height"]}
        )
        category_ids = {name: index for index, name in enumerate(DETECTOR_CLASSES, start=1)}
        for annotation in sample["annotations"]:
            x1, y1, x2, y2 = annotation["bbox"]
            polygon = [float(value) for point in annotation["polygon"] for value in point]
            coco["annotations"].append(
                {
                    "id": annotation_id,
                    "image_id": image_id,
                    "category_id": category_ids[annotation["label"]],
                    "bbox": [x1, y1, x2 - x1, y2 - y1],
                    "area": max(0.0, x2 - x1) * max(0.0, y2 - y1),
                    "segmentation": [polygon] if rotated else [],
                    "iscrowd": 0,
                    "attributes": {
                        "subtype": annotation["subtype"],
                        "raw_text": annotation.get("raw_text") or "",
                        "leader_path": annotation.get("leader_path") or [],
                        "arrow_anchor": annotation.get("arrow_anchor"),
                    },
                }
            )
            annotation_id += 1
    paddlex_split = "val" if split == "validation" else split
    output = annotations_dir / f"instance_{paddlex_split}.json"
    output.write_text(json.dumps(coco, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def export_ocr_crops(samples: list[dict], output_dir: Path, *, split: str) -> Path:
    crop_dir = output_dir / "images" / split
    crop_dir.mkdir(parents=True, exist_ok=True)
    labels = []
    for sample in samples:
        with Image.open(sample["image"]) as source:
            image = source.convert("RGB")
            for index, annotation in enumerate(sample["annotations"], start=1):
                if annotation["label"] not in OCR_TRAINING_CLASSES or not annotation.get("raw_text"):
                    continue
                crop, _ = rectify_polygon_crop(image, annotation["polygon"], scale=2.0)
                filename = f"{sample['sample_id']}-{index:04d}.png"
                crop.save(crop_dir / filename)
                relative = f"images/{split}/{filename}"
                labels.append(f"{relative}\t{annotation['raw_text']}")
    label_path = output_dir / f"rec_gt_{split}.txt"
    label_path.parent.mkdir(parents=True, exist_ok=True)
    label_path.write_text("\n".join(labels) + ("\n" if labels else ""), encoding="utf-8")
    return label_path


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def format_number(value: float) -> str:
    return f"{float(value):.4f}".rstrip("0").rstrip(".")


def default_subtype(label: str) -> str:
    return {
        "dimension_callout": "linear",
        "gdt_frame": "gdt",
        "surface_roughness": "surface_roughness",
        "note_block": "technical_requirement",
        "datum_feature": "datum_feature",
        "title_block": "title_block",
    }[label]


def normalize_training_text(text: str, label: str) -> str:
    if label == "note_block":
        return "\n".join(line.strip() for line in text.splitlines() if line.strip())
    return normalize_characteristic_text(text)
