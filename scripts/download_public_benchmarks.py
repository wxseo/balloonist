#!/usr/bin/env python3
"""Download and normalize public engineering drawing validation & test benchmarks.

Downloads five publicly licensed datasets into ``benchmarks/data/`` without requiring
extra heavy dependencies (uses stdlib ``urllib`` + ``curl`` + ``PIL``):

1. ``cadsy-cad-technical-drawings`` (Apache-2.0):
   65 parts x 2 standards (ASME + ISO) = 130 drawings + bbox/text/FCF JSON labels.
   Split strictly by ``part_id`` (part_0001..part_0033 -> validation, part_0034..part_0065 -> test).
2. ``ecado-rfq-engineering-drawings``:
   Official ``validation`` (60) + ``test`` (60) 2D engineering drawings + structured JSON labels.
3. ``nist-gdt-pmi-vlm`` (NIST usage terms):
   22 NIST FTC drawing pages + 300 canonical GD&T/PMI transcriptions.
   Split strictly by ``assembly_id`` (FTC-06..08 -> validation, FTC-09..11 -> test).
4. ``eskd-drawings-yolo`` (CC-BY-4.0):
   Official ``val`` (400) + ``test`` (400) A3/A4 engineering drawings across 5 degradation
   styles (clean CAD, scan, copy, blueprint, web) with rotated OBB polygons, text, GD&T frames,
   roughness, and dimension-line links.
5. ``title-block-engineering-docs``:
   41 ultra-high-resolution real engineering drawings with ``note_region`` bounding boxes,
   deterministically split into ``validation`` (20) + ``test`` (21).

Usage:
    .venv/bin/python scripts/download_public_benchmarks.py --dataset all
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from PIL import Image

Image.MAX_IMAGE_PIXELS = None

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.benchmarking import SCHEMA_VERSION, normalize_benchmark_text

DEFAULT_OUTPUT_ROOT = REPOSITORY_ROOT / "benchmarks" / "data"
USER_AGENT = "drawing-ocr-benchmark-downloader/1.0"

CADSY_REPO = "cadsy/cad-technical-drawings"
CADSY_REV = "01a38048c5eaf09b777d7929df8e3c8a03e36965"
CADSY_LICENSE = "Apache-2.0"
CADSY_VAL_MAX_PART = 33  # part_0001..part_0033 -> validation (66), part_0034..part_0065 -> test (64)

ECADO_REPO = "ecado/rfq-engineering-drawings"
ECADO_REV = "e82f1b16deb69040645c31f33ad5321e4b0234c3"

NIST_REPO = "CLARKBENHAM/nist-gdt-pmi-vlm-benchmark"
NIST_REV = "5d38ab3f4d2565bf19be23747c3352602df732f2"
NIST_VAL_ASSEMBLIES = {6, 7, 8}
NIST_TEST_ASSEMBLIES = {9, 10, 11}

ESKD_REPO = "p4ulbr4dl3y/eskd-drawings-yolo"
ESKD_REV = "49bb64706e7a7e87d0ddd2a10903dfc13a2da31a"
ESKD_LICENSE = "CC-BY-4.0"

TITLE_BLOCK_REPO = "IHateStats/Title-Block-Engineering-Docs"
TITLE_BLOCK_REV = "43e823ced505f44bf791dcba4fddbecc1c3ad3b7"
TITLE_BLOCK_VAL_MAX_IDX = 19  # row_idx 0..19 -> validation (20), 20..40 -> test (21)

PIL_FORMAT_TO_EXT = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "TIFF": ".tiff",
    "BMP": ".bmp",
}


def _http_get_bytes(url: str, *, timeout: float = 30.0, retries: int = 3) -> bytes:
    """Fetch raw bytes from URL with retries and exponential backoff."""
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last_exc = exc
            if isinstance(exc, HTTPError) and exc.code in {401, 403, 404}:
                break
            if attempt + 1 < retries:
                time.sleep(1.2 * (2**attempt))
    raise RuntimeError(f"Failed to fetch {url}: {last_exc}") from last_exc


def _http_get_json(url: str, *, timeout: float = 30.0, retries: int = 3) -> Any:
    raw = _http_get_bytes(url, timeout=timeout, retries=retries)
    return json.loads(raw.decode("utf-8"))


def _atomic_write_bytes(destination: Path, data: bytes) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = destination.with_name(f".{destination.name}.{time.time_ns()}.tmp")
    try:
        tmp_path.write_bytes(data)
        tmp_path.replace(destination)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def _atomic_write_json(destination: Path, payload: Any) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    _atomic_write_bytes(destination, text.encode("utf-8"))


def _verify_image(path: Path) -> tuple[int, int, str]:
    """Decode an image completely via PIL to guarantee integrity."""
    with Image.open(path) as img:
        img.load()
        fmt = (img.format or "PNG").upper()
        return img.width, img.height, fmt


def _download_file(url: str, destination: Path, *, force: bool = False, verify_image: bool = False) -> Path:
    """Download a file atomically, skipping valid cached files unless forced."""
    if destination.exists() and not force and destination.stat().st_size > 0:
        if not verify_image:
            return destination
        try:
            _verify_image(destination)
            return destination
        except Exception:
            pass

    data = _http_get_bytes(url)
    if not data:
        raise RuntimeError(f"Empty payload returned from {url}")
    _atomic_write_bytes(destination, data)
    if verify_image:
        try:
            _verify_image(destination)
        except Exception as exc:
            destination.unlink(missing_ok=True)
            raise RuntimeError(f"Downloaded file is not a valid image ({url}): {exc}") from exc
    return destination


def _download_hf_rows(dataset_repo: str, *, split: str, config: str = "default") -> list[dict[str, Any]]:
    """Fetch all rows of a HuggingFace dataset split via datasets-server."""
    rows: list[dict[str, Any]] = []
    offset = 0
    page_size = 100
    encoded_ds = quote(dataset_repo, safe="")
    while True:
        url = (
            f"https://datasets-server.huggingface.co/rows"
            f"?dataset={encoded_ds}&config={quote(config)}&split={quote(split)}"
            f"&offset={offset}&length={page_size}"
        )
        payload = _http_get_json(url)
        batch = payload.get("rows") or []
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < page_size:
            break
        offset += len(batch)
    return rows


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _cadsy_resolve_url(rel_path: str) -> str:
    encoded_path = quote(rel_path.lstrip("/"), safe="/")
    return f"https://huggingface.co/datasets/{CADSY_REPO}/resolve/{CADSY_REV}/{encoded_path}"


def _nist_resolve_url(rel_path: str) -> str:
    encoded_path = quote(rel_path.lstrip("/"), safe="/")
    return f"https://huggingface.co/datasets/{NIST_REPO}/resolve/{NIST_REV}/{encoded_path}"


def _map_cadsy_category(orig_type: str) -> str:
    norm = (orig_type or "").strip().lower()
    if norm in {"dimension", "callout"}:
        return "dimension"
    if norm == "feature_control_frame":
        return "gdt_frame"
    return "other_info"


def prepare_cadsy(output_root: Path, *, workers: int = 6, force: bool = False) -> dict[str, Any]:
    """Download and convert cadsy/cad-technical-drawings into validation/test splits."""
    dataset_dir = output_root / "cadsy-cad-technical-drawings"
    raw_dir = dataset_dir / "raw"
    raw_labels_dir = raw_dir / "labels"
    raw_step_dir = raw_dir / "step"
    for split in ("validation", "test"):
        (dataset_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (dataset_dir / "ground_truth" / split).mkdir(parents=True, exist_ok=True)
    raw_labels_dir.mkdir(parents=True, exist_ok=True)
    raw_step_dir.mkdir(parents=True, exist_ok=True)

    meta_path = raw_dir / "metadata.jsonl"
    license_path = raw_dir / "LICENSE"
    _download_file(_cadsy_resolve_url("metadata.jsonl"), meta_path, force=force)
    _download_file(_cadsy_resolve_url("LICENSE"), license_path, force=force)

    parts = [json.loads(line) for line in meta_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    download_tasks: list[tuple[str, Path, bool]] = []
    sample_specs: list[dict[str, Any]] = []

    for part in parts:
        part_id = str(part["part_id"])
        part_num = int(part_id.split("_")[-1])
        split = "validation" if part_num <= CADSY_VAL_MAX_PART else "test"

        step_rel = str(part["model_step"])
        step_dst = raw_step_dir / f"{part_id}.step"
        download_tasks.append((_cadsy_resolve_url(step_rel), step_dst, False))

        for std in ("asme", "iso"):
            img_rel = str(part[f"{std}_image"])
            lbl_rel = str(part[f"{std}_labels"])
            sample_id = f"{part_id}_{std}"
            img_dst = dataset_dir / "images" / split / f"{sample_id}.png"
            lbl_dst = raw_labels_dir / f"{sample_id}_labels.json"
            download_tasks.append((_cadsy_resolve_url(img_rel), img_dst, True))
            download_tasks.append((_cadsy_resolve_url(lbl_rel), lbl_dst, False))
            sample_specs.append(
                {
                    "part_id": part_id,
                    "uuid": part.get("uuid"),
                    "source_row": part.get("source_row"),
                    "standard": std,
                    "split": split,
                    "sample_id": sample_id,
                    "img_path": img_dst,
                    "lbl_path": lbl_dst,
                    "step_path": step_dst,
                }
            )

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            pool.submit(_download_file, url, dst, force=force, verify_image=is_img): dst
            for url, dst, is_img in download_tasks
        }
        for fut in as_completed(futures):
            fut.result()

    split_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    manifest_samples: list[dict[str, Any]] = []

    for spec in sorted(sample_specs, key=lambda s: (s["split"], s["sample_id"])):
        width, height, _ = _verify_image(spec["img_path"])
        raw_labels = json.loads(spec["lbl_path"].read_text(encoding="utf-8"))
        annotations: list[dict[str, Any]] = []
        sample_cat_counts: Counter[str] = Counter()

        for idx, ann in enumerate(raw_labels.get("annotations", []), start=1):
            box = ann.get("box") or []
            if len(box) != 4:
                continue
            x1, y1, x2, y2 = [float(v) for v in box]
            px1 = round(min(x1, x2) * width, 2)
            py1 = round(min(y1, y2) * height, 2)
            px2 = round(max(x1, x2) * width, 2)
            py2 = round(max(y1, y2) * height, 2)
            orig_type = str(ann.get("type") or "")
            category = _map_cadsy_category(orig_type)
            text = str(ann.get("text") or "")

            annotations.append(
                {
                    "id": f"{spec['sample_id']}:{idx:03d}",
                    "page": 1,
                    "category": category,
                    "text": text,
                    "normalized_text": normalize_benchmark_text(text),
                    "polygon": [[px1, py1], [px2, py1], [px2, py2], [px1, py2]],
                    "orientation": 0.0,
                    "relations": [],
                    "attributes": {
                        "original_type": orig_type,
                        "view": ann.get("view"),
                    },
                }
            )
            sample_cat_counts[category] += 1
            category_counts[category] += 1

        rel_img = spec["img_path"].relative_to(dataset_dir).as_posix()
        gt_payload = {
            "schema_version": SCHEMA_VERSION,
            "dataset": "cadsy-cad-technical-drawings",
            "split": spec["split"],
            "sample_id": spec["sample_id"],
            "part_id": spec["part_id"],
            "standard": spec["standard"],
            "review_status": "reviewed",
            "image": rel_img,
            "pages": [{"page": 1, "width": width, "height": height}],
            "annotations": annotations,
        }
        gt_path = dataset_dir / "ground_truth" / spec["split"] / f"{spec['sample_id']}.json"
        _atomic_write_json(gt_path, gt_payload)

        split_counts[spec["split"]] += 1
        manifest_samples.append(
            {
                "sample_id": spec["sample_id"],
                "part_id": spec["part_id"],
                "standard": spec["standard"],
                "split": spec["split"],
                "image": rel_img,
                "ground_truth": gt_path.relative_to(dataset_dir).as_posix(),
                "width": width,
                "height": height,
                "annotation_count": len(annotations),
                "category_counts": dict(sorted(sample_cat_counts.items())),
            }
        )

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "cadsy-cad-technical-drawings",
        "revision": CADSY_REV,
        "split_policy": "by_part_id (part_0001..part_0033 -> validation, part_0034..part_0065 -> test)",
        "part_count": len(parts),
        "sample_count": len(manifest_samples),
        "split_counts": dict(sorted(split_counts.items())),
        "category_counts": dict(sorted(category_counts.items())),
        "samples": manifest_samples,
    }
    _atomic_write_json(dataset_dir / "manifest.json", manifest)

    source = {
        "dataset": "cadsy-cad-technical-drawings",
        "source_url": f"https://huggingface.co/datasets/{CADSY_REPO}",
        "revision": CADSY_REV,
        "license": CADSY_LICENSE,
        "license_url": f"https://huggingface.co/datasets/{CADSY_REPO}/blob/{CADSY_REV}/LICENSE",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "split_counts": dict(sorted(split_counts.items())),
    }
    _atomic_write_json(dataset_dir / "source.json", source)
    return {
        "dataset_dir": str(dataset_dir),
        "sample_count": len(manifest_samples),
        "split_counts": dict(split_counts),
        "category_counts": dict(category_counts),
    }


def prepare_ecado(output_root: Path, *, workers: int = 6, force: bool = False) -> dict[str, Any]:
    """Download ecado/rfq-engineering-drawings official validation & test splits."""
    dataset_dir = output_root / "ecado-rfq-engineering-drawings"
    raw_dir = dataset_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for split in ("validation", "test"):
        (dataset_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (dataset_dir / "ground_truth" / split).mkdir(parents=True, exist_ok=True)

    split_counts: Counter[str] = Counter()
    manifest_samples: list[dict[str, Any]] = []

    def process_row(split: str, item: dict[str, Any]) -> dict[str, Any]:
        row_idx = int(item["row_idx"])
        row = item["row"]
        sample_id = f"{split}_{row_idx:03d}"
        img_meta = row.get("image") or {}
        img_url = img_meta.get("src")
        if not img_url:
            raise RuntimeError(f"Missing image src for ecado {sample_id}")

        # Download to temporary extension first, then normalize extension from PIL format.
        tmp_img = dataset_dir / "images" / split / f"{sample_id}.imgtmp"
        existing = [p for p in (dataset_dir / "images" / split).glob(f"{sample_id}.*") if p.suffix != ".imgtmp"]
        if existing and not force:
            img_path = existing[0]
            try:
                width, height, _ = _verify_image(img_path)
            except Exception:
                img_path = None
        else:
            img_path = None

        if img_path is None:
            _download_file(img_url, tmp_img, force=True, verify_image=True)
            width, height, fmt = _verify_image(tmp_img)
            ext = PIL_FORMAT_TO_EXT.get(fmt, ".jpg")
            img_path = dataset_dir / "images" / split / f"{sample_id}{ext}"
            tmp_img.replace(img_path)
        else:
            width, height, _ = _verify_image(img_path)

        raw_gt_str = row.get("ground_truth") or "{}"
        parsed_gt = json.loads(raw_gt_str) if isinstance(raw_gt_str, str) else raw_gt_str
        gt_parse = parsed_gt.get("gt_parse", parsed_gt) if isinstance(parsed_gt, dict) else {}

        rel_img = img_path.relative_to(dataset_dir).as_posix()
        gt_payload = {
            "schema_version": SCHEMA_VERSION,
            "dataset": "ecado-rfq-engineering-drawings",
            "split": split,
            "sample_id": sample_id,
            "row_idx": row_idx,
            "image": rel_img,
            "pages": [{"page": 1, "width": width, "height": height}],
            "has_bboxes": False,
            "gt_parse": gt_parse,
            "question": row.get("question"),
            "answer": row.get("answer"),
        }
        gt_path = dataset_dir / "ground_truth" / split / f"{sample_id}.json"
        _atomic_write_json(gt_path, gt_payload)
        return {
            "sample_id": sample_id,
            "split": split,
            "row_idx": row_idx,
            "image": rel_img,
            "ground_truth": gt_path.relative_to(dataset_dir).as_posix(),
            "width": width,
            "height": height,
            "dimension_count": len(gt_parse.get("dimensions") or []),
            "gdt_count": len(gt_parse.get("gdt_callouts") or []),
            "units": (gt_parse.get("title_block") or {}).get("units"),
        }

    for split in ("validation", "test"):
        rows = _download_hf_rows(ECADO_REPO, split=split)
        sanitized_rows = []
        for item in rows:
            rec = dict(item["row"])
            if isinstance(rec.get("image"), dict):
                rec["image"] = {k: v for k, v in rec["image"].items() if k in ("width", "height")}
            sanitized_rows.append({"row_idx": item["row_idx"], "row": rec})
        _atomic_write_json(raw_dir / f"{split}_rows.json", sanitized_rows)

        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = [pool.submit(process_row, split, item) for item in rows]
            for fut in as_completed(futures):
                entry = fut.result()
                manifest_samples.append(entry)
                split_counts[split] += 1

    manifest_samples.sort(key=lambda s: (s["split"], s["row_idx"]))
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "ecado-rfq-engineering-drawings",
        "revision": ECADO_REV,
        "split_policy": "official HuggingFace validation & test splits",
        "has_bboxes": False,
        "sample_count": len(manifest_samples),
        "split_counts": dict(sorted(split_counts.items())),
        "samples": manifest_samples,
    }
    _atomic_write_json(dataset_dir / "manifest.json", manifest)

    source = {
        "dataset": "ecado-rfq-engineering-drawings",
        "source_url": f"https://huggingface.co/datasets/{ECADO_REPO}",
        "revision": ECADO_REV,
        "license": "unspecified on upstream card (public HF dataset)",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "split_counts": dict(sorted(split_counts.items())),
    }
    _atomic_write_json(dataset_dir / "source.json", source)
    return {
        "dataset_dir": str(dataset_dir),
        "sample_count": len(manifest_samples),
        "split_counts": dict(split_counts),
    }


def prepare_nist_gdt(output_root: Path, *, workers: int = 6, force: bool = False) -> dict[str, Any]:
    """Download CLARKBENHAM/nist-gdt-pmi-vlm-benchmark validation rows & split by assembly_id."""
    dataset_dir = output_root / "nist-gdt-pmi-vlm"
    raw_dir = dataset_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for split in ("validation", "test"):
        (dataset_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (dataset_dir / "ground_truth" / split).mkdir(parents=True, exist_ok=True)

    # Fetch metadata/symbol files from pinned SHA
    for rel_path, dst_name in (
        ("data/image_manifest.json", "image_manifest.json"),
        ("evaluator/data/source/gd_t_symbols.json", "gd_t_symbols.json"),
        ("LICENSE", "LICENSE"),
        ("NOTICE", "NOTICE"),
    ):
        _download_file(_nist_resolve_url(rel_path), raw_dir / dst_name, force=force)

    rows = _download_hf_rows(NIST_REPO, split="validation")
    sanitized_rows = []
    pages_by_key: dict[tuple[str, int, str], dict[str, Any]] = {}

    for item in rows:
        row = item["row"]
        rec = dict(row)
        img_meta = rec.get("image") if isinstance(rec.get("image"), dict) else {}
        img_src = img_meta.get("src")
        if isinstance(rec.get("image"), dict):
            rec["image"] = {k: v for k, v in rec["image"].items() if k in ("width", "height")}
        sanitized_rows.append({"row_idx": item["row_idx"], "row": rec})

        assembly_id = int(row["assembly_id"])
        if assembly_id in NIST_VAL_ASSEMBLIES:
            split = "validation"
        elif assembly_id in NIST_TEST_ASSEMBLIES:
            split = "test"
        else:
            raise ValueError(f"Unexpected NIST assembly_id={assembly_id!r}")

        img_filename = str(row["image_filename"])
        key = (str(row["assembly"]), int(row["page_id"]), img_filename)
        page_bucket = pages_by_key.setdefault(
            key,
            {
                "split": split,
                "assembly": str(row["assembly"]),
                "assembly_id": assembly_id,
                "page_id": int(row["page_id"]),
                "image_filename": img_filename,
                "image_src": img_src,
                "source_url": row.get("source_url"),
                "items": [],
            },
        )
        page_bucket["items"].append(
            {
                "item_id": row.get("item_id"),
                "element_id": row.get("element_id"),
                "element_type": row.get("element_type"),
                "target_text": row.get("target_text"),
                "target_text_canonical": row.get("target_text_canonical"),
                "standard_edition": row.get("standard_edition"),
                "feature_id": row.get("feature_id"),
                "feature_description": row.get("feature_description"),
                "convention_dependent": row.get("convention_dependent"),
                "adjudication_status": row.get("adjudication_status"),
            }
        )

    _atomic_write_json(raw_dir / "validation_rows.json", sanitized_rows)

    # Download each unique page PNG once concurrently
    image_tasks = []
    for bucket in pages_by_key.values():
        dst = dataset_dir / "images" / bucket["split"] / bucket["image_filename"]
        if not bucket["image_src"]:
            raise RuntimeError(f"Missing image_src for {bucket['image_filename']}")
        image_tasks.append((bucket, dst))

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            pool.submit(_download_file, bucket["image_src"], dst, force=force, verify_image=True): (bucket, dst)
            for bucket, dst in image_tasks
        }
        for fut in as_completed(futures):
            fut.result()

    split_counts: Counter[str] = Counter()
    item_counts: Counter[str] = Counter()
    manifest_samples: list[dict[str, Any]] = []

    for (_, _, img_filename), bucket in sorted(pages_by_key.items(), key=lambda kv: (kv[1]["split"], kv[0][0], kv[0][1])):
        split = bucket["split"]
        img_path = dataset_dir / "images" / split / img_filename
        width, height, _ = _verify_image(img_path)
        sample_id = Path(img_filename).stem
        rel_img = img_path.relative_to(dataset_dir).as_posix()

        gt_payload = {
            "schema_version": SCHEMA_VERSION,
            "dataset": "nist-gdt-pmi-vlm",
            "split": split,
            "sample_id": sample_id,
            "assembly": bucket["assembly"],
            "assembly_id": bucket["assembly_id"],
            "page_id": bucket["page_id"],
            "image": rel_img,
            "pages": [{"page": 1, "width": width, "height": height}],
            "has_bboxes": False,
            "source_url": bucket["source_url"],
            "items": sorted(bucket["items"], key=lambda x: str(x.get("item_id") or "")),
        }
        gt_path = dataset_dir / "ground_truth" / split / f"{sample_id}.json"
        _atomic_write_json(gt_path, gt_payload)

        split_counts[split] += 1
        item_counts[split] += len(bucket["items"])
        manifest_samples.append(
            {
                "sample_id": sample_id,
                "assembly": bucket["assembly"],
                "assembly_id": bucket["assembly_id"],
                "page_id": bucket["page_id"],
                "split": split,
                "image": rel_img,
                "ground_truth": gt_path.relative_to(dataset_dir).as_posix(),
                "width": width,
                "height": height,
                "item_count": len(bucket["items"]),
            }
        )

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "nist-gdt-pmi-vlm",
        "revision": NIST_REV,
        "split_policy": "by_assembly_id (FTC-06..08 -> validation, FTC-09..11 -> test)",
        "has_bboxes": False,
        "page_count": len(manifest_samples),
        "total_items": sum(item_counts.values()),
        "split_page_counts": dict(sorted(split_counts.items())),
        "split_item_counts": dict(sorted(item_counts.items())),
        "samples": manifest_samples,
    }
    _atomic_write_json(dataset_dir / "manifest.json", manifest)

    source = {
        "dataset": "nist-gdt-pmi-vlm",
        "source_url": f"https://huggingface.co/datasets/{NIST_REPO}",
        "revision": NIST_REV,
        "license": "NIST unrestricted use with acknowledgement requested",
        "license_url": f"https://huggingface.co/datasets/{NIST_REPO}/blob/{NIST_REV}/LICENSE",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "split_page_counts": dict(sorted(split_counts.items())),
        "split_item_counts": dict(sorted(item_counts.items())),
    }
    _atomic_write_json(dataset_dir / "source.json", source)
    return {
        "dataset_dir": str(dataset_dir),
        "page_count": len(manifest_samples),
        "total_items": sum(item_counts.values()),
        "split_page_counts": dict(split_counts),
        "split_item_counts": dict(item_counts),
    }


def _hf_resolve_url(repo: str, rev: str, rel_path: str) -> str:
    encoded_path = quote(rel_path.lstrip("/"), safe="/")
    return f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{encoded_path}"


def _eskd_polygon(item: dict[str, Any]) -> list[list[float]]:
    poly = item.get("polygon")
    if isinstance(poly, list) and len(poly) >= 4:
        return [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in poly]
    bbox = item.get("bbox") or []
    if len(bbox) == 4:
        x, y, w, h = [float(v) for v in bbox]
        return [
            [round(x, 2), round(y, 2)],
            [round(x + w, 2), round(y, 2)],
            [round(x + w, 2), round(y + h, 2)],
            [round(x, 2), round(y + h, 2)],
        ]
    return []


def _map_eskd_text_category(orig_cls: str) -> str:
    cls = (orig_cls or "").strip().lower()
    if cls in {"dimension", "hole_callout"}:
        return "dimension"
    if cls == "deviation":
        return "deviation"
    if cls == "roughness":
        return "roughness"
    return "other_info"


def _eskd_sample_id_from_manifest(entry: dict[str, Any]) -> str:
    for key in ("id", "sample_id", "stem"):
        val = entry.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    for key in ("image", "file", "annotation"):
        val = entry.get(key)
        if val:
            return Path(str(val)).stem
    if "seed" in entry and entry["seed"] is not None:
        seed_val = entry["seed"]
        if isinstance(seed_val, int) or str(seed_val).isdigit():
            return f"{int(seed_val):06d}"
        return str(seed_val).strip()
    raise RuntimeError(f"Cannot determine sample_id from ESKD manifest entry: {entry}")


def _extract_tar_member_to_file(tf: tarfile.TarFile, member: tarfile.TarInfo, destination: Path) -> None:
    src = tf.extractfile(member)
    if src is None:
        raise RuntimeError(f"Unable to read tar member {member.name}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = destination.with_name(f".{destination.name}.{time.time_ns()}.tmp")
    try:
        with src, tmp_path.open("wb") as out:
            shutil.copyfileobj(src, out, length=1024 * 1024)
        tmp_path.replace(destination)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def prepare_eskd(output_root: Path, *, force: bool = False) -> dict[str, Any]:
    """Download p4ulbr4dl3y/eskd-drawings-yolo dataset.tar and extract val + test splits."""
    dataset_dir = output_root / "eskd-drawings-yolo"
    raw_dir = dataset_dir / "raw"
    raw_ann_dir = raw_dir / "annotations"
    raw_tgt_dir = raw_dir / "targets"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_ann_dir.mkdir(parents=True, exist_ok=True)
    raw_tgt_dir.mkdir(parents=True, exist_ok=True)
    for split in ("validation", "test"):
        (dataset_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (dataset_dir / "ground_truth" / split).mkdir(parents=True, exist_ok=True)

    _download_file(_hf_resolve_url(ESKD_REPO, ESKD_REV, "README.md"), raw_dir / "README.md", force=force)

    manifest_jsonl_path = raw_dir / "manifest.jsonl"
    existing_val_imgs = list((dataset_dir / "images" / "validation").glob("*"))
    existing_test_imgs = list((dataset_dir / "images" / "test").glob("*"))
    already_extracted = (
        not force
        and manifest_jsonl_path.is_file()
        and len(existing_val_imgs) >= 400
        and len(existing_test_imgs) >= 400
        and len(list(raw_ann_dir.glob("*.json"))) >= 800
    )

    tmp_tar = raw_dir / "dataset.tar.part"
    if not already_extracted:
        if force and tmp_tar.exists():
            tmp_tar.unlink()
        tar_url = _hf_resolve_url(ESKD_REPO, ESKD_REV, "dataset.tar")
        subprocess.run(
            ["curl", "-L", "--fail", "--retry", "3", "--retry-delay", "2", "-C", "-", "-o", str(tmp_tar), tar_url],
            check=True,
        )

        with tarfile.open(tmp_tar, "r:") as tf:
            members = tf.getmembers()
            manifest_member = next(
                (m for m in members if m.isfile() and m.name.lstrip("./").endswith("dataset/manifest.jsonl")),
                None,
            )
            if manifest_member is None:
                manifest_member = next(
                    (m for m in members if m.isfile() and Path(m.name).name == "manifest.jsonl"),
                    None,
                )
            if manifest_member is None:
                raise RuntimeError("dataset/manifest.jsonl not found inside ESKD dataset.tar")

            _extract_tar_member_to_file(tf, manifest_member, manifest_jsonl_path)

            manifest_rows = [
                json.loads(line)
                for line in manifest_jsonl_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            split_aliases = {"val": "validation", "valid": "validation", "validation": "validation", "test": "test"}
            target_splits: dict[str, str] = {}
            for row in manifest_rows:
                raw_split = str(row.get("split") or "").strip().lower()
                mapped_split = split_aliases.get(raw_split)
                if mapped_split:
                    sid = _eskd_sample_id_from_manifest(row)
                    target_splits[sid] = mapped_split

            val_n = sum(1 for v in target_splits.values() if v == "validation")
            test_n = sum(1 for v in target_splits.values() if v == "test")
            if val_n == 0 or test_n == 0:
                raise RuntimeError(
                    f"Unexpected ESKD split counts from manifest.jsonl (validation={val_n}, test={test_n}). "
                    f"Sample row keys: {list(manifest_rows[0].keys()) if manifest_rows else []}"
                )

            for member in members:
                if not member.isfile():
                    continue
                rel = member.name.lstrip("./")
                stem = Path(rel).stem
                if stem not in target_splits:
                    continue
                split = target_splits[stem]
                if rel.startswith("dataset/images/"):
                    _extract_tar_member_to_file(tf, member, dataset_dir / "images" / split / Path(rel).name)
                elif rel.startswith("dataset/annotations/") and rel.endswith(".json"):
                    _extract_tar_member_to_file(tf, member, raw_ann_dir / Path(rel).name)
                elif rel.startswith("dataset/targets/") and rel.endswith(".json"):
                    _extract_tar_member_to_file(tf, member, raw_tgt_dir / Path(rel).name)

        extracted_imgs = len(list((dataset_dir / "images" / "validation").glob("*"))) + len(
            list((dataset_dir / "images" / "test").glob("*"))
        )
        extracted_anns = len(list(raw_ann_dir.glob("*.json")))
        if extracted_imgs < len(target_splits) or extracted_anns < len(target_splits):
            raise RuntimeError(
                f"Incomplete ESKD extraction: expected {len(target_splits)}, "
                f"got images={extracted_imgs}, annotations={extracted_anns}"
            )
        tmp_tar.unlink(missing_ok=True)

    # Parse manifest metadata and build ground_truth/{validation,test}/{id}.json
    manifest_rows = [
        json.loads(line)
        for line in manifest_jsonl_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    split_aliases = {"val": "validation", "valid": "validation", "validation": "validation", "test": "test"}
    meta_by_id: dict[str, tuple[str, dict[str, Any]]] = {}
    for row in manifest_rows:
        mapped_split = split_aliases.get(str(row.get("split") or "").strip().lower())
        if mapped_split:
            sid = _eskd_sample_id_from_manifest(row)
            meta_by_id[sid] = (mapped_split, row)

    split_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    style_counts: Counter[str] = Counter()
    family_counts: Counter[str] = Counter()
    manifest_samples: list[dict[str, Any]] = []

    for sid, (split, row_meta) in sorted(meta_by_id.items(), key=lambda kv: (kv[1][0], kv[0])):
        img_matches = list((dataset_dir / "images" / split).glob(f"{sid}.*"))
        if not img_matches:
            raise RuntimeError(f"Missing extracted ESKD image for {sid} in {split}")
        img_path = img_matches[0]
        width, height, _ = _verify_image(img_path)

        ann_path = raw_ann_dir / f"{sid}.json"
        ann_data = json.loads(ann_path.read_text(encoding="utf-8"))
        texts = ann_data.get("texts") or []
        texts_by_id = {str(t["id"]): t for t in texts if t.get("id") is not None}

        annotations: list[dict[str, Any]] = []
        sample_cat_counts: Counter[str] = Counter()

        for t in texts:
            poly = _eskd_polygon(t)
            if not poly:
                continue
            orig_cls = str(t.get("class") or "")
            cat = _map_eskd_text_category(orig_cls)
            text = str(t.get("text") or "")
            annotations.append(
                {
                    "id": f"{sid}:{len(annotations) + 1:03d}",
                    "page": 1,
                    "category": cat,
                    "text": text,
                    "normalized_text": normalize_benchmark_text(text),
                    "polygon": poly,
                    "orientation": float(t.get("rotation") or 0.0),
                    "relations": [],
                    "attributes": {
                        "original_class": orig_cls,
                        "rotation": t.get("rotation"),
                        "line_overlap": t.get("line_overlap"),
                        "role": t.get("role"),
                        "source_text_id": t.get("id"),
                    },
                }
            )
            sample_cat_counts[cat] += 1
            category_counts[cat] += 1

        for sym in ann_data.get("symbols") or []:
            if str(sym.get("class") or "") != "gdt_frame":
                continue
            poly = _eskd_polygon(sym)
            if not poly:
                continue
            kind = str(sym.get("kind") or "").strip()
            text_ids = [str(tid) for tid in (sym.get("text_ids") or [])]
            parts = [kind] if kind else []
            for tid in text_ids:
                t_obj = texts_by_id.get(tid)
                t_str = str((t_obj or {}).get("text") or "").strip()
                if t_str:
                    parts.append(t_str)
            text = "|".join(parts) if parts else "gdt_frame"
            annotations.append(
                {
                    "id": f"{sid}:{len(annotations) + 1:03d}",
                    "page": 1,
                    "category": "gdt_frame",
                    "text": text,
                    "normalized_text": normalize_benchmark_text(text),
                    "polygon": poly,
                    "orientation": 0.0,
                    "relations": [],
                    "attributes": {
                        "original_class": "gdt_frame",
                        "kind": sym.get("kind"),
                        "datum": sym.get("datum"),
                        "view": sym.get("view"),
                        "text_ids": text_ids,
                    },
                }
            )
            sample_cat_counts["gdt_frame"] += 1
            category_counts["gdt_frame"] += 1

        family = row_meta.get("family") or ann_data.get("family")
        style = row_meta.get("style") or row_meta.get("preset")
        augmentation = row_meta.get("augmentation")
        if style:
            style_counts[str(style)] += 1
        if family:
            family_counts[str(family)] += 1

        rel_img = img_path.relative_to(dataset_dir).as_posix()
        gt_payload = {
            "schema_version": SCHEMA_VERSION,
            "dataset": "eskd-drawings-yolo",
            "split": split,
            "sample_id": sid,
            "review_status": "reviewed",
            "image": rel_img,
            "pages": [{"page": 1, "width": width, "height": height}],
            "family": family,
            "style": style,
            "augmentation": augmentation,
            "annotations": annotations,
        }
        gt_path = dataset_dir / "ground_truth" / split / f"{sid}.json"
        _atomic_write_json(gt_path, gt_payload)

        split_counts[split] += 1
        manifest_samples.append(
            {
                "sample_id": sid,
                "split": split,
                "family": family,
                "style": style,
                "image": rel_img,
                "ground_truth": gt_path.relative_to(dataset_dir).as_posix(),
                "width": width,
                "height": height,
                "annotation_count": len(annotations),
                "category_counts": dict(sorted(sample_cat_counts.items())),
            }
        )

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "eskd-drawings-yolo",
        "revision": ESKD_REV,
        "split_policy": "official manifest.jsonl val/test splits (400 validation + 400 test)",
        "sample_count": len(manifest_samples),
        "split_counts": dict(sorted(split_counts.items())),
        "category_counts": dict(sorted(category_counts.items())),
        "style_counts": dict(sorted(style_counts.items())),
        "family_counts": dict(sorted(family_counts.items())),
        "samples": manifest_samples,
    }
    _atomic_write_json(dataset_dir / "manifest.json", manifest)

    source = {
        "dataset": "eskd-drawings-yolo",
        "source_url": f"https://huggingface.co/datasets/{ESKD_REPO}",
        "revision": ESKD_REV,
        "license": ESKD_LICENSE,
        "attribution": "eskd-vision, p4ulbr4dl3y",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "split_counts": dict(sorted(split_counts.items())),
    }
    _atomic_write_json(dataset_dir / "source.json", source)
    return {
        "dataset_dir": str(dataset_dir),
        "sample_count": len(manifest_samples),
        "split_counts": dict(split_counts),
        "category_counts": dict(category_counts),
        "style_counts": dict(style_counts),
    }


def prepare_title_block_docs(output_root: Path, *, workers: int = 6, force: bool = False) -> dict[str, Any]:
    """Download IHateStats/Title-Block-Engineering-Docs & split deterministically."""
    dataset_dir = output_root / "title-block-engineering-docs"
    raw_dir = dataset_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for split in ("validation", "test"):
        (dataset_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (dataset_dir / "ground_truth" / split).mkdir(parents=True, exist_ok=True)

    _download_file(_hf_resolve_url(TITLE_BLOCK_REPO, TITLE_BLOCK_REV, "README.md"), raw_dir / "README.md", force=force)
    rows = _download_hf_rows(TITLE_BLOCK_REPO, split="train")

    sanitized_rows = []
    for item in rows:
        rec = dict(item["row"])
        if isinstance(rec.get("image"), dict):
            rec["image"] = {k: v for k, v in rec["image"].items() if k in ("width", "height")}
        sanitized_rows.append({"row_idx": item["row_idx"], "row": rec})
    _atomic_write_json(raw_dir / "train_rows.json", sanitized_rows)

    def process_row(item: dict[str, Any]) -> dict[str, Any]:
        row_idx = int(item["row_idx"])
        row = item["row"]
        split = "validation" if row_idx <= TITLE_BLOCK_VAL_MAX_IDX else "test"
        sample_id = f"{split}_{row_idx:03d}"
        img_meta = row.get("image") or {}
        img_url = img_meta.get("src")
        if not img_url:
            raise RuntimeError(f"Missing image src for title-block row {row_idx}")

        existing = [p for p in (dataset_dir / "images" / split).glob(f"{sample_id}.*") if p.suffix != ".imgtmp"]
        if existing and not force:
            img_path = existing[0]
            try:
                width, height, _ = _verify_image(img_path)
            except Exception:
                img_path = None
        else:
            img_path = None

        if img_path is None:
            tmp_img = dataset_dir / "images" / split / f"{sample_id}.imgtmp"
            _download_file(img_url, tmp_img, force=True, verify_image=True)
            width, height, fmt = _verify_image(tmp_img)
            ext = PIL_FORMAT_TO_EXT.get(fmt, ".png")
            img_path = dataset_dir / "images" / split / f"{sample_id}{ext}"
            tmp_img.replace(img_path)
        else:
            width, height, _ = _verify_image(img_path)

        bboxes = row.get("bboxes") or []
        categories = row.get("categories") or []
        annotations: list[dict[str, Any]] = []
        for idx, bbox in enumerate(bboxes, start=1):
            if len(bbox) != 4:
                continue
            x, y, w, h = [float(v) for v in bbox]
            px1 = round(max(0.0, min(float(width), x)), 2)
            py1 = round(max(0.0, min(float(height), y)), 2)
            px2 = round(max(0.0, min(float(width), x + w)), 2)
            py2 = round(max(0.0, min(float(height), y + h)), 2)
            raw_cat_id = categories[idx - 1] if idx - 1 < len(categories) else 0
            annotations.append(
                {
                    "id": f"{sample_id}:{idx:03d}",
                    "page": 1,
                    "category": "note_region",
                    "text": "note_region",
                    "normalized_text": normalize_benchmark_text("note_region"),
                    "polygon": [[px1, py1], [px2, py1], [px2, py2], [px1, py2]],
                    "orientation": 0.0,
                    "relations": [],
                    "attributes": {"raw_category_id": raw_cat_id, "label": "备注 Note / 注释 Annotation"},
                }
            )

        rel_img = img_path.relative_to(dataset_dir).as_posix()
        gt_payload = {
            "schema_version": SCHEMA_VERSION,
            "dataset": "title-block-engineering-docs",
            "split": split,
            "sample_id": sample_id,
            "row_idx": row_idx,
            "review_status": "reviewed",
            "image": rel_img,
            "pages": [{"page": 1, "width": width, "height": height}],
            "annotations": annotations,
        }
        gt_path = dataset_dir / "ground_truth" / split / f"{sample_id}.json"
        _atomic_write_json(gt_path, gt_payload)
        return {
            "sample_id": sample_id,
            "split": split,
            "row_idx": row_idx,
            "image": rel_img,
            "ground_truth": gt_path.relative_to(dataset_dir).as_posix(),
            "width": width,
            "height": height,
            "pixels": width * height,
            "annotation_count": len(annotations),
        }

    manifest_samples: list[dict[str, Any]] = []
    split_counts: Counter[str] = Counter()
    total_annotations = 0
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = [pool.submit(process_row, item) for item in rows]
        for fut in as_completed(futures):
            entry = fut.result()
            manifest_samples.append(entry)
            split_counts[entry["split"]] += 1
            total_annotations += entry["annotation_count"]

    manifest_samples.sort(key=lambda s: s["row_idx"])
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "title-block-engineering-docs",
        "revision": TITLE_BLOCK_REV,
        "split_policy": "deterministic row_idx (0..19 -> validation, 20..40 -> test)",
        "sample_count": len(manifest_samples),
        "total_annotations": total_annotations,
        "split_counts": dict(sorted(split_counts.items())),
        "samples": manifest_samples,
    }
    _atomic_write_json(dataset_dir / "manifest.json", manifest)

    source = {
        "dataset": "title-block-engineering-docs",
        "source_url": f"https://huggingface.co/datasets/{TITLE_BLOCK_REPO}",
        "revision": TITLE_BLOCK_REV,
        "license": "unspecified on upstream card (public HF dataset)",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "split_counts": dict(sorted(split_counts.items())),
    }
    _atomic_write_json(dataset_dir / "source.json", source)
    return {
        "dataset_dir": str(dataset_dir),
        "sample_count": len(manifest_samples),
        "split_counts": dict(split_counts),
        "total_annotations": total_annotations,
    }


def write_dev_test_index(output_root: Path) -> Path:
    """Summarize all validation and test datasets under benchmarks/data/."""
    entries: list[dict[str, Any]] = []

    edocr2_dir = output_root / "edocr2"
    if (edocr2_dir / "ground_truth").is_dir():
        entries.append(
            {
                "id": "edocr2",
                "path": "edocr2",
                "has_bboxes": True,
                "tasks": ["dimension_detection", "dimension_recognition"],
                "sample_count": len(list((edocr2_dir / "ground_truth").glob("*.json"))),
                "splits": {"all": len(list((edocr2_dir / "ground_truth").glob("*.json")))},
            }
        )

    for ds_id, tasks, has_bboxes in (
        ("cadsy-cad-technical-drawings", ["dimension_detection", "dimension_recognition", "gdt_frame_detection"], True),
        ("ecado-rfq-engineering-drawings", ["structured_extraction", "title_block", "tolerance_units"], False),
        ("nist-gdt-pmi-vlm", ["gdt_transcription", "pmi_transcription"], False),
        ("eskd-drawings-yolo", ["dimension_detection", "dimension_recognition", "gdt_frame_detection", "roughness_detection", "obb_layout"], True),
        ("title-block-engineering-docs", ["note_region_detection", "high_resolution_stress"], True),
    ):
        ds_dir = output_root / ds_id
        manifest_path = ds_dir / "manifest.json"
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            entries.append(
                {
                    "id": ds_id,
                    "path": ds_id,
                    "has_bboxes": has_bboxes,
                    "tasks": tasks,
                    "splits": manifest.get("split_counts") or manifest.get("split_page_counts") or {},
                    "item_counts": manifest.get("split_item_counts") or manifest.get("category_counts") or {},
                }
            )

    for priv_id, tasks in (
        ("roboflow-gdt-symbols", ["gdt_frame_detection", "gdt_characteristic_classification"]),
        ("roboflow-technical-drawing-regions", ["dimension_region_detection", "drawing_layout_region_detection"]),
    ):
        priv_manifest = output_root / "private" / priv_id / "manifest.json"
        if priv_manifest.is_file():
            manifest = json.loads(priv_manifest.read_text(encoding="utf-8"))
            entries.append(
                {
                    "id": priv_id,
                    "path": f"private/{priv_id}",
                    "has_bboxes": True,
                    "tasks": tasks,
                    "splits": manifest.get("benchmark_split_counts") or manifest.get("split_counts") or {},
                }
            )

    index_payload = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "datasets": entries,
    }
    index_path = output_root / "dev_test_index.json"
    _atomic_write_json(index_path, index_payload)
    return index_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Download public validation & test drawing datasets.")
    parser.add_argument(
        "--dataset",
        choices=("cadsy", "ecado", "nist-gdt", "eskd", "title-block-docs", "all"),
        default="all",
        help="Dataset to download and prepare (default: all).",
    )
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--workers", type=int, default=6, help="Concurrent HTTP download workers.")
    parser.add_argument("--force", action="store_true", help="Re-download existing files.")
    args = parser.parse_args()

    if args.dataset in {"cadsy", "all"}:
        res = prepare_cadsy(args.output_root, workers=args.workers, force=args.force)
        print(f"[cadsy] {json.dumps(res, ensure_ascii=False)}")
    if args.dataset in {"ecado", "all"}:
        res = prepare_ecado(args.output_root, workers=args.workers, force=args.force)
        print(f"[ecado] {json.dumps(res, ensure_ascii=False)}")
    if args.dataset in {"nist-gdt", "all"}:
        res = prepare_nist_gdt(args.output_root, workers=args.workers, force=args.force)
        print(f"[nist-gdt] {json.dumps(res, ensure_ascii=False)}")
    if args.dataset in {"eskd", "all"}:
        res = prepare_eskd(args.output_root, force=args.force)
        print(f"[eskd] {json.dumps(res, ensure_ascii=False)}")
    if args.dataset in {"title-block-docs", "all"}:
        res = prepare_title_block_docs(args.output_root, workers=args.workers, force=args.force)
        print(f"[title-block-docs] {json.dumps(res, ensure_ascii=False)}")

    idx_path = write_dev_test_index(args.output_root)
    print(f"[index] wrote {idx_path}")


if __name__ == "__main__":
    main()
