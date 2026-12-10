#!/usr/bin/env python3
"""Phase 2.3 Training Scaffold: Export verified annotations into YOLOv11-OBB + Donut/Florence-2 format.

Once 300-500 verified drawing crops have been collected via the workbench HITL workflow,
this script exports:
1. ``yolov11_obb/`` — 9-class oriented bounding box dataset + ``data.yaml``
2. ``donut/train.jsonl`` — crop image path -> structured 5.1 JSON pairs for Donut / Florence-2 fine-tuning
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from app.vision.oriented_detection import YOLOV11_OBB_CLASSES


CATEGORY_TO_OBB_CLASS = {
    "gdt": "gdt",
    "geometric_tolerance": "gdt",
    "general_tolerance": "general_tolerance",
    "linear": "dimension",
    "diameter": "dimension",
    "angle": "dimension",
    "fit": "dimension",
    "chamfer": "dimension",
    "material": "material",
    "note": "note",
    "radius": "radius",
    "surface_roughness": "roughness",
    "thread": "thread",
    "title_block": "title_block",
}


def export_training_bundle(jobs_output_dir: Path, target_dir: Path, records: list[dict]) -> dict[str, int]:
    obb_img_dir = target_dir / "yolov11_obb" / "images" / "train"
    obb_lbl_dir = target_dir / "yolov11_obb" / "labels" / "train"
    donut_dir = target_dir / "donut"
    donut_crops = donut_dir / "crops"
    for d in (obb_img_dir, obb_lbl_dir, donut_crops):
        d.mkdir(parents=True, exist_ok=True)

    class_to_id = {name: idx for idx, name in enumerate(YOLOV11_OBB_CLASSES)}
    obb_samples = 0
    donut_lines: list[str] = []

    for rec in records:
        job_id = rec["job_id"]
        page_w = max(1.0, float(rec.get("width", 1000)))
        page_h = max(1.0, float(rec.get("height", 1000)))
        page_img = Path(rec["page_image"])
        if not page_img.is_file():
            continue
        dst_img = obb_img_dir / f"{job_id}_p{rec.get('page', 1)}.png"
        shutil.copy2(page_img, dst_img)

        label_lines: list[str] = []
        for ch in rec.get("standard_characteristics", []):
            cat = CATEGORY_TO_OBB_CLASS.get(ch.get("category", "linear"), "dimension")
            cid = class_to_id[cat]
            poly = (ch.get("geometry") or {}).get("obb_polygon") or []
            if len(poly) == 4:
                coords = " ".join(
                    f"{max(0.0, min(1.0, pt[0] / page_w)):.6f} {max(0.0, min(1.0, pt[1] / page_h)):.6f}"
                    for pt in poly
                )
                label_lines.append(f"{cid} {coords}")

            crop_ref = (ch.get("geometry") or {}).get("crop_image_ref")
            if crop_ref:
                src_crop = jobs_output_dir / job_id / crop_ref
                if src_crop.is_file():
                    crop_name = f"{job_id}_{Path(crop_ref).name}"
                    shutil.copy2(src_crop, donut_crops / crop_name)
                    donut_lines.append(
                        json.dumps(
                            {
                                "file_name": f"crops/{crop_name}",
                                "ground_truth": {
                                    "raw_text": ch.get("raw_text"),
                                    "category": ch.get("category"),
                                    "parsed": ch.get("parsed"),
                                },
                            },
                            ensure_ascii=False,
                        )
                    )

        (obb_lbl_dir / f"{dst_img.stem}.txt").write_text("\n".join(label_lines) + "\n", encoding="utf-8")
        obb_samples += 1

    yaml_lines = [
        f"path: {target_dir / 'yolov11_obb'}",
        "train: images/train",
        "val: images/train",
        "names:",
    ] + [f"  {idx}: {name}" for idx, name in enumerate(YOLOV11_OBB_CLASSES)]
    (target_dir / "yolov11_obb" / "data.yaml").write_text("\n".join(yaml_lines) + "\n", encoding="utf-8")
    (donut_dir / "train.jsonl").write_text("\n".join(donut_lines) + "\n", encoding="utf-8")
    return {"obb_pages": obb_samples, "donut_crops": len(donut_lines)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Export YOLOv11-OBB + Donut training scaffold")
    parser.add_argument("--manifest", required=True, type=Path, help="JSON list of verified job snapshots")
    parser.add_argument("--output", required=True, type=Path, help="Target dataset output directory")
    parser.add_argument("--jobs-dir", default=Path("data/outputs"), type=Path)
    args = parser.parse_args()
    records = json.loads(args.manifest.read_text(encoding="utf-8"))
    stats = export_training_bundle(args.jobs_dir, args.output, records)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
