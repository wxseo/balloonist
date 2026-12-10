from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pypdfium2 as pdfium
from PIL import Image

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.benchmarking import convert_labelme_sample
from app.pdf import extract_pdf_text_items


DEFAULT_OUTPUT_ROOT = REPOSITORY_ROOT / "benchmarks" / "data"
EDOCR2_REVISION = "f6f96517a531021ac946f6fc45063bdb77440085"
EDOCR2_BASE_URL = f"https://raw.githubusercontent.com/javvi51/edocr2/{EDOCR2_REVISION}/tests/test_samples"
EDOCR2_SAMPLES = {
    "Adapterplatte": ".jpg",
    "BM_part": ".jpg",
    "Candle_holder": ".jpg",
    "Gripper": ".jpg",
    "LIU0010": ".jpg",
    "example_dwg": ".png",
    "halter": ".jpg",
}
NIST_SOURCE_PAGE = (
    "https://www.nist.gov/ctl/smart-connected-systems-division/"
    "smart-connected-manufacturing-systems-group/mbe-pmi-0"
)
NIST_CASES = {
    "FTC-06": 3,
    "FTC-07": 4,
    "FTC-08": 4,
    "FTC-09": 4,
    "FTC-10": 5,
    "FTC-11": 2,
    "CTC-01": 1,
    "CTC-02": 3,
    "CTC-03": 1,
    "CTC-04": 1,
    "CTC-05": 2,
}
NIST_RENDER_DPI = 220
ROBOFLOW_WORKSPACE = "buggy-yzskr"
ROBOFLOW_PROJECT = "gd-t-symbol-detection"
ROBOFLOW_VERSION = 9
ROBOFLOW_SOURCE_PAGE = (
    f"https://universe.roboflow.com/{ROBOFLOW_WORKSPACE}/{ROBOFLOW_PROJECT}/dataset/{ROBOFLOW_VERSION}"
)
ROBOFLOW_SPLITS = ("train", "valid", "test")
ROBOFLOW_REGIONS_WORKSPACE = "relay-vwkfm"
ROBOFLOW_REGIONS_PROJECT = "technical-drawing-erlfu-p9kwk"
ROBOFLOW_REGIONS_VERSION = 2
ROBOFLOW_REGIONS_SOURCE_PAGE = (
    "https://universe.roboflow.com/relay-vwkfm/technical-drawing-erlfu-p9kwk/dataset/2"
)
ROBOFLOW_REGIONS_EXCLUDED_TEST_PATTERNS = ("en-shape-and-position-tolerance-marks",)


def main() -> None:
    parser = argparse.ArgumentParser(description="Download and convert public drawing OCR benchmark data.")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument(
        "--dataset",
        choices=(
            "edocr2",
            "nist-mbe-pmi",
            "roboflow-gdt-symbols",
            "roboflow-technical-drawing-regions",
            "all",
        ),
        default="edocr2",
        help="Dataset to prepare. The default preserves the original eDOCr2-only behavior.",
    )
    parser.add_argument(
        "--roboflow-zip",
        type=Path,
        help="Optional COCO export ZIP for the GD&T symbol dataset.",
    )
    parser.add_argument(
        "--roboflow-regions-zip",
        type=Path,
        help="Optional COCO export ZIP for the technical-drawing region dataset.",
    )
    parser.add_argument("--force", action="store_true", help="Download files again even when they already exist.")
    args = parser.parse_args()
    if args.dataset in {"edocr2", "all"}:
        summary = prepare_edocr2(args.output_root, force=args.force)
        print(
            f"Prepared {summary['sample_count']} eDOCr2 samples with "
            f"{summary['dimension_count']} dimension annotations in {summary['dataset_dir']}"
        )
    if args.dataset in {"nist-mbe-pmi", "all"}:
        summary = prepare_nist_mbe_pmi(args.output_root, force=args.force)
        print(
            f"Prepared {summary['case_count']} NIST cases / {summary['page_count']} raster pages in "
            f"{summary['dataset_dir']}; annotation proposals require human review."
        )
    if args.dataset in {"roboflow-gdt-symbols", "all"}:
        summary = prepare_roboflow_gdt_symbols(
            args.output_root,
            archive_path=args.roboflow_zip,
            force=args.force,
        )
        print(
            f"Prepared {summary['sample_count']} Roboflow GD&T symbol samples / "
            f"{summary['annotation_count']} annotations in {summary['dataset_dir']}."
        )
    if args.dataset in {"roboflow-technical-drawing-regions", "all"}:
        summary = prepare_roboflow_technical_drawing_regions(
            args.output_root,
            archive_path=args.roboflow_regions_zip,
            force=args.force,
        )
        print(
            f"Prepared {summary['sample_count']} Roboflow technical-drawing samples / "
            f"{summary['annotation_count']} normalized region annotations; "
            f"fixed test subset={summary['test_sample_count']} samples in {summary['dataset_dir']}."
        )


def prepare_edocr2(output_root: Path, force: bool = False) -> dict[str, object]:
    dataset_dir = output_root / "edocr2"
    raw_dir = dataset_dir / "raw"
    image_dir = dataset_dir / "images"
    truth_dir = dataset_dir / "ground_truth"
    for directory in (raw_dir, image_dir, truth_dir):
        directory.mkdir(parents=True, exist_ok=True)

    file_hashes: dict[str, str] = {}
    dimension_count = 0
    ignored_count = 0
    for sample_id, extension in EDOCR2_SAMPLES.items():
        image_name = f"{sample_id}{extension}"
        annotation_name = f"{sample_id}.json"
        image_path = image_dir / image_name
        annotation_path = raw_dir / annotation_name
        _download(f"{EDOCR2_BASE_URL}/{image_name}", image_path, force=force)
        _download(f"{EDOCR2_BASE_URL}/{annotation_name}", annotation_path, force=force)
        file_hashes[f"images/{image_name}"] = _sha256(image_path)
        file_hashes[f"raw/{annotation_name}"] = _sha256(annotation_path)

        with Image.open(image_path) as image:
            width, height = image.size
        source_payload = json.loads(annotation_path.read_text(encoding="utf-8"))
        converted = convert_labelme_sample(
            source_payload,
            dataset="edocr2",
            sample_id=sample_id,
            image_path=f"images/{image_name}",
            image_width=width,
            image_height=height,
        )
        output_path = truth_dir / f"{sample_id}.json"
        output_path.write_text(json.dumps(converted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        file_hashes[f"ground_truth/{sample_id}.json"] = _sha256(output_path)
        dimension_count += sum(1 for item in converted["annotations"] if item["category"] == "dimension")
        ignored_count += sum(1 for item in converted["annotations"] if item["category"] == "other_info")

    source = {
        "dataset": "edocr2",
        "revision": EDOCR2_REVISION,
        "source_url": "https://github.com/javvi51/edocr2/tree/main/tests/test_samples",
        "license": "MIT",
        "license_url": f"https://github.com/javvi51/edocr2/blob/{EDOCR2_REVISION}/LICENSE",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "files": file_hashes,
    }
    (dataset_dir / "source.json").write_text(
        json.dumps(source, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "dataset_dir": str(dataset_dir),
        "sample_count": len(EDOCR2_SAMPLES),
        "dimension_count": dimension_count,
        "ignored_count": ignored_count,
    }


def prepare_nist_mbe_pmi(output_root: Path, force: bool = False) -> dict[str, object]:
    dataset_dir = output_root / "nist-mbe-pmi"
    pdf_dir = dataset_dir / "pdfs"
    image_dir = dataset_dir / "images"
    queue_dir = dataset_dir / "annotation_queue"
    for directory in (pdf_dir, image_dir, queue_dir):
        directory.mkdir(parents=True, exist_ok=True)

    file_hashes: dict[str, str] = {}
    samples: list[dict[str, object]] = []
    for case_id, expected_pages in NIST_CASES.items():
        slug = case_id.lower()
        source_url = f"https://www.nist.gov/document/nist-cad-model-{slug}"
        pdf_path = pdf_dir / f"{case_id}.pdf"
        _download(source_url, pdf_path, force=force)
        file_hashes[f"pdfs/{pdf_path.name}"] = _sha256(pdf_path)

        with pdfium.PdfDocument(pdf_path) as document:
            actual_pages = len(document)
        if actual_pages != expected_pages:
            raise ValueError(
                f"{case_id} has {actual_pages} pages; expected {expected_pages}. "
                "The official source may have changed."
            )

        text_by_page = extract_pdf_text_items(pdf_path, dpi=NIST_RENDER_DPI)
        for page_index in range(actual_pages):
            page_number = page_index + 1
            sample_id = f"{case_id}-p{page_number:02d}"
            image_path = image_dir / f"{sample_id}.png"
            width, height = _render_pdf_page(
                pdf_path,
                page_index=page_index,
                destination=image_path,
                dpi=NIST_RENDER_DPI,
                force=force,
            )
            file_hashes[f"images/{image_path.name}"] = _sha256(image_path)

            proposals = []
            for proposal_index, item in enumerate(text_by_page.get(page_number, []), start=1):
                left, top, right, bottom = item.bbox
                proposals.append(
                    {
                        "id": f"{sample_id}:proposal:{proposal_index:03d}",
                        "page": 1,
                        "category": "unreviewed_pdf_text",
                        "text": item.text,
                        "polygon": [
                            [round(left, 2), round(top, 2)],
                            [round(right, 2), round(top, 2)],
                            [round(right, 2), round(bottom, 2)],
                            [round(left, 2), round(bottom, 2)],
                        ],
                        "attributes": {"source": "official_pdf_text_layer"},
                    }
                )

            queue_payload = {
                "schema_version": "1.0",
                "dataset": "nist-mbe-pmi",
                "sample_id": sample_id,
                "case_id": case_id,
                "case_group": case_id.split("-", 1)[0],
                "source_url": source_url,
                "source_page": page_number,
                "image": f"images/{image_path.name}",
                "pages": [{"page": 1, "width": width, "height": height}],
                "review_status": "pending",
                "review_notes": (
                    "PDF text proposals are transcription aids only. Verify boxes, symbols, reading order, "
                    "categories, and text against the raster image before moving annotations to ground_truth."
                ),
                "annotations": [],
                "proposals": proposals,
            }
            queue_path = queue_dir / f"{sample_id}.json"
            queue_path.write_text(
                json.dumps(queue_payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            file_hashes[f"annotation_queue/{queue_path.name}"] = _sha256(queue_path)
            samples.append(
                {
                    "sample_id": sample_id,
                    "case_id": case_id,
                    "case_group": case_id.split("-", 1)[0],
                    "source_page": page_number,
                    "image": f"images/{image_path.name}",
                    "width": width,
                    "height": height,
                    "proposal_count": len(proposals),
                    "review_status": "pending",
                }
            )

    manifest = {
        "schema_version": "1.0",
        "dataset": "nist-mbe-pmi",
        "render_dpi": NIST_RENDER_DPI,
        "case_count": len(NIST_CASES),
        "page_count": len(samples),
        "reviewed_sample_count": 0,
        "samples": samples,
    }
    manifest_path = dataset_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    file_hashes[manifest_path.name] = _sha256(manifest_path)

    source = {
        "dataset": "nist-mbe-pmi",
        "source_url": NIST_SOURCE_PAGE,
        "license": "NIST states the test cases may be used without restrictions; acknowledgement is requested.",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "render_dpi": NIST_RENDER_DPI,
        "cases": [
            {
                "case_id": case_id,
                "source_url": f"https://www.nist.gov/document/nist-cad-model-{case_id.lower()}",
                "page_count": page_count,
            }
            for case_id, page_count in NIST_CASES.items()
        ],
        "files": file_hashes,
    }
    (dataset_dir / "source.json").write_text(
        json.dumps(source, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "dataset_dir": str(dataset_dir),
        "case_count": len(NIST_CASES),
        "page_count": len(samples),
    }


def prepare_roboflow_gdt_symbols(
    output_root: Path,
    *,
    archive_path: Path | None = None,
    force: bool = False,
) -> dict[str, object]:
    return _prepare_roboflow_coco_dataset(
        output_root,
        dataset_id="roboflow-gdt-symbols",
        workspace=ROBOFLOW_WORKSPACE,
        project=ROBOFLOW_PROJECT,
        version=ROBOFLOW_VERSION,
        source_url=ROBOFLOW_SOURCE_PAGE,
        author="Buggy",
        category_normalizer=_normalize_symbol_category,
        archive_path=archive_path,
        force=force,
    )


def prepare_roboflow_technical_drawing_regions(
    output_root: Path,
    *,
    archive_path: Path | None = None,
    force: bool = False,
) -> dict[str, object]:
    return _prepare_roboflow_coco_dataset(
        output_root,
        dataset_id="roboflow-technical-drawing-regions",
        workspace=ROBOFLOW_REGIONS_WORKSPACE,
        project=ROBOFLOW_REGIONS_PROJECT,
        version=ROBOFLOW_REGIONS_VERSION,
        source_url=ROBOFLOW_REGIONS_SOURCE_PAGE,
        author="relay",
        category_normalizer=_normalize_region_category,
        archive_path=archive_path,
        force=force,
        fixed_test_fraction=0.2,
        excluded_test_patterns=ROBOFLOW_REGIONS_EXCLUDED_TEST_PATTERNS,
    )


def _prepare_roboflow_coco_dataset(
    output_root: Path,
    *,
    dataset_id: str,
    workspace: str,
    project: str,
    version: int,
    source_url: str,
    author: str,
    category_normalizer,
    archive_path: Path | None,
    force: bool,
    fixed_test_fraction: float | None = None,
    excluded_test_patterns: tuple[str, ...] = (),
) -> dict[str, object]:
    dataset_dir = output_root / dataset_id
    raw_dir = dataset_dir / "raw"
    image_dir = dataset_dir / "images"
    truth_dir = dataset_dir / "ground_truth"
    for directory in (raw_dir, image_dir, truth_dir):
        directory.mkdir(parents=True, exist_ok=True)

    archive = _obtain_roboflow_archive(
        dataset_dir,
        workspace=workspace,
        project=project,
        version=version,
        archive_path=archive_path,
        force=force,
    )
    _extract_zip(archive, raw_dir, force=force)

    file_hashes = {"dataset.zip": _sha256(archive)}
    samples: list[dict[str, object]] = []
    category_counts: dict[str, int] = {}
    source_categories: set[str] = set()
    image_hashes: dict[str, list[dict[str, str]]] = {}
    perceptual_hashes: dict[str, list[dict[str, str]]] = {}
    source_groups: dict[str, list[dict[str, str]]] = {}
    split_category_counts: dict[str, dict[str, int]] = {split: {} for split in ROBOFLOW_SPLITS}
    for split in ROBOFLOW_SPLITS:
        split_dir = _find_roboflow_split_dir(raw_dir, split)
        coco_path = split_dir / "_annotations.coco.json"
        payload = json.loads(coco_path.read_text(encoding="utf-8"))
        categories = {
            int(item["id"]): (
                _normalize_symbol_category(str(item["name"])),
                category_normalizer(str(item["name"])),
            )
            for item in payload.get("categories", [])
        }
        source_categories.update(category for _, category in categories.values())
        annotations_by_image: dict[int, list[dict[str, object]]] = {}
        for annotation in payload.get("annotations", []):
            annotations_by_image.setdefault(int(annotation["image_id"]), []).append(annotation)

        output_image_dir = image_dir / split
        output_image_dir.mkdir(parents=True, exist_ok=True)
        for image_record in payload.get("images", []):
            image_id = int(image_record["id"])
            source_name = Path(str(image_record["file_name"])).name
            source_image = split_dir / source_name
            if not source_image.exists():
                raise FileNotFoundError(f"COCO image is missing: {source_image}")
            output_image = output_image_dir / source_name
            shutil.copy2(source_image, output_image)
            width = int(image_record["width"])
            height = int(image_record["height"])
            sample_id = f"{split}-{image_id:05d}-{_safe_sample_stem(source_name)}"

            converted_annotations = []
            for annotation in annotations_by_image.get(image_id, []):
                category_id = int(annotation["category_id"])
                if category_id not in categories:
                    raise ValueError(f"Unknown COCO category id {category_id} in {coco_path}")
                source_category, category = categories[category_id]
                x, y, box_width, box_height = [float(value) for value in annotation["bbox"]]
                if box_width <= 0 or box_height <= 0:
                    continue
                category_counts[category] = category_counts.get(category, 0) + 1
                split_counts = split_category_counts[split]
                split_counts[category] = split_counts.get(category, 0) + 1
                converted_annotations.append(
                    {
                        "id": f"{sample_id}:{int(annotation['id'])}",
                        "page": 1,
                        "category": category,
                        "text": category,
                        "polygon": [
                            [round(x, 2), round(y, 2)],
                            [round(x + box_width, 2), round(y, 2)],
                            [round(x + box_width, 2), round(y + box_height, 2)],
                            [round(x, 2), round(y + box_height, 2)],
                        ],
                        "attributes": {
                            "source_category_id": category_id,
                            "source_category": source_category,
                            "source_annotation_id": int(annotation["id"]),
                            "iscrowd": int(annotation.get("iscrowd") or 0),
                        },
                    }
                )

            source_group = _roboflow_source_group(source_name)
            ground_truth = {
                "schema_version": "1.0",
                "dataset": dataset_id,
                "dataset_version": version,
                "sample_id": sample_id,
                "split": split,
                "source_group": source_group,
                "image": f"images/{split}/{source_name}",
                "pages": [{"page": 1, "width": width, "height": height}],
                "annotation_origin": "source_provided",
                "annotations": converted_annotations,
            }
            relative_image = f"images/{split}/{source_name}"
            image_digest = _sha256(output_image)
            perceptual_digest = _difference_hash(output_image)
            image_hashes.setdefault(image_digest, []).append({"sample_id": sample_id, "split": split})
            perceptual_hashes.setdefault(perceptual_digest, []).append({"sample_id": sample_id, "split": split})
            source_groups.setdefault(source_group, []).append(
                {"sample_id": sample_id, "split": split}
            )
            file_hashes[relative_image] = image_digest
            samples.append(
                {
                    "sample_id": sample_id,
                    "split": split,
                    "source_group": source_group,
                    "image": relative_image,
                    "width": width,
                    "height": height,
                    "annotation_count": len(converted_annotations),
                    "categories": sorted({item["category"] for item in converted_annotations}),
                    "ground_truth": ground_truth,
                }
            )

    for category in source_categories:
        category_counts.setdefault(category, 0)
    fixed_test_groups: set[str] = set()
    excluded_test_groups: dict[str, str] = {}
    benchmark_split_category_counts: dict[str, dict[str, int]] = {}
    if fixed_test_fraction is not None:
        fixed_test_groups, excluded_test_groups = _select_fixed_roboflow_test_groups(
            samples,
            fraction=fixed_test_fraction,
            excluded_patterns=excluded_test_patterns,
        )
        benchmark_split_category_counts = {"development": {}, "test": {}}

    for sample in samples:
        ground_truth = sample.pop("ground_truth")
        if fixed_test_fraction is not None:
            benchmark_split = "test" if sample["source_group"] in fixed_test_groups else "development"
            sample["benchmark_split"] = benchmark_split
            ground_truth["benchmark_split"] = benchmark_split
            benchmark_counts = benchmark_split_category_counts[benchmark_split]
            for annotation in ground_truth["annotations"]:
                category = annotation["category"]
                benchmark_counts[category] = benchmark_counts.get(category, 0) + 1
        truth_path = truth_dir / f"{sample['sample_id']}.json"
        truth_path.write_text(
            json.dumps(ground_truth, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        file_hashes[f"ground_truth/{truth_path.name}"] = _sha256(truth_path)

    exact_duplicates = _cross_split_duplicate_groups(image_hashes)
    perceptual_duplicates = _cross_split_duplicate_groups(perceptual_hashes)
    cross_split_source_groups = _cross_split_duplicate_groups(source_groups)
    manifest = {
        "schema_version": "1.0",
        "dataset": dataset_id,
        "dataset_version": version,
        "source_url": source_url,
        "license": "CC BY 4.0",
        "sample_count": len(samples),
        "annotation_count": sum(category_counts.values()),
        "split_counts": {
            split: sum(1 for sample in samples if sample["split"] == split)
            for split in ROBOFLOW_SPLITS
        },
        "category_counts": dict(sorted(category_counts.items())),
        "split_category_counts": {
            split: dict(sorted(counts.items()))
            for split, counts in split_category_counts.items()
        },
        "source_group_count": len(source_groups),
        "cross_split_source_groups": cross_split_source_groups,
        "cross_split_exact_duplicates": exact_duplicates,
        "cross_split_perceptual_duplicates": perceptual_duplicates,
        "samples": samples,
    }
    if fixed_test_fraction is not None:
        benchmark_source_groups: dict[str, list[dict[str, str]]] = {}
        for sample in samples:
            benchmark_source_groups.setdefault(str(sample["source_group"]), []).append(
                {"sample_id": str(sample["sample_id"]), "split": str(sample["benchmark_split"])}
            )
        manifest.update(
            {
                "benchmark_split_policy": {
                    "name": "deterministic_category_coverage_source_group_holdout",
                    "test_fraction": fixed_test_fraction,
                    "excluded_test_groups": excluded_test_groups,
                    "purpose": "Region detection only; no OCR transcription ground truth is provided.",
                },
                "benchmark_split_counts": {
                    split: sum(1 for sample in samples if sample["benchmark_split"] == split)
                    for split in ("development", "test")
                },
                "benchmark_split_category_counts": {
                    split: dict(sorted(counts.items()))
                    for split, counts in benchmark_split_category_counts.items()
                },
                "benchmark_cross_split_source_groups": _cross_split_duplicate_groups(
                    benchmark_source_groups
                ),
            }
        )
    manifest_path = dataset_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    file_hashes[manifest_path.name] = _sha256(manifest_path)

    source = {
        "dataset": dataset_id,
        "dataset_version": version,
        "source_url": source_url,
        "author": author,
        "license": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "export_format": "COCO JSON",
        "files": file_hashes,
    }
    (dataset_dir / "source.json").write_text(
        json.dumps(source, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "dataset_dir": str(dataset_dir),
        "sample_count": len(samples),
        "annotation_count": sum(category_counts.values()),
        "test_sample_count": sum(1 for sample in samples if sample.get("benchmark_split") == "test"),
    }


def _obtain_roboflow_archive(
    dataset_dir: Path,
    *,
    workspace: str,
    project: str,
    version: int,
    archive_path: Path | None,
    force: bool,
) -> Path:
    destination = dataset_dir / "dataset.zip"
    if archive_path is not None:
        source = archive_path.expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"Roboflow ZIP does not exist: {source}")
        if force or not destination.exists() or _sha256(source) != _sha256(destination):
            shutil.copy2(source, destination)
        return destination
    if destination.exists() and not force:
        return destination

    api_key = os.getenv("ROBOFLOW_API_KEY", "").strip()
    if not api_key:
        raise SystemExit(
            "Roboflow requires authentication for dataset export. Set ROBOFLOW_API_KEY or pass "
            "--roboflow-zip with a COCO JSON export downloaded from the dataset page."
        )
    export_api = (
        "https://api.roboflow.com/"
        f"{quote(workspace)}/{quote(project)}/{version}/coco"
    )
    download_url = None
    for attempt in range(25):
        request = Request(
            export_api,
            headers={
                "Authorization": f"Bearer {api_key}",
                "User-Agent": "drawing-ocr-benchmark/1.0",
            },
        )
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        export = payload.get("export") or {}
        download_url = export.get("link") if isinstance(export, dict) else export
        if download_url:
            break
        if attempt < 24:
            time.sleep(2)
    if not download_url:
        raise RuntimeError("Roboflow COCO export did not finish within 50 seconds.")
    _download(str(download_url), destination, force=True)
    return destination


def _extract_zip(archive: Path, destination: Path, force: bool) -> None:
    marker = destination / ".extracted"
    archive_digest = _sha256(archive)
    if marker.exists() and not force and marker.read_text(encoding="utf-8").strip() == archive_digest:
        return
    destination_root = destination.resolve()
    with ZipFile(archive) as source:
        for member in source.infolist():
            target = (destination / member.filename).resolve()
            if destination_root not in target.parents and target != destination_root:
                raise ValueError(f"Unsafe ZIP member: {member.filename}")
        source.extractall(destination)
    marker.write_text(archive_digest + "\n", encoding="utf-8")


def _find_roboflow_split_dir(raw_dir: Path, split: str) -> Path:
    matches = [
        path.parent
        for path in raw_dir.rglob("_annotations.coco.json")
        if path.parent.name.lower() == split
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one Roboflow {split!r} split, found {len(matches)}")
    return matches[0]


def _normalize_symbol_category(value: str) -> str:
    normalized = "_".join(value.strip().lower().replace("&", "and").split())
    return normalized.replace("-", "_")


def _normalize_region_category(value: str) -> str:
    source_category = _normalize_symbol_category(value)
    return {
        "dimension": "dimension_region",
        "width": "dimension_region",
        "height": "dimension_region",
        "depth": "dimension_region",
        "gd_tolerance": "gdt_region",
        "tolerance": "tolerance_region",
    }.get(source_category, source_category)


def _select_fixed_roboflow_test_groups(
    samples: list[dict[str, object]],
    *,
    fraction: float,
    excluded_patterns: tuple[str, ...],
) -> tuple[set[str], dict[str, str]]:
    if not 0 < fraction < 1:
        raise ValueError("fixed test fraction must be within (0, 1)")
    groups: dict[str, list[dict[str, object]]] = {}
    for sample in samples:
        groups.setdefault(str(sample["source_group"]), []).append(sample)

    excluded: dict[str, str] = {}
    for group in groups:
        normalized_group = group.lower()
        for pattern in excluded_patterns:
            if pattern.lower() in normalized_group:
                excluded[group] = f"matched non-drawing pattern: {pattern}"
                break
    eligible_groups = sorted(group for group in groups if group not in excluded)
    eligible_sample_count = sum(len(groups[group]) for group in eligible_groups)
    target_sample_count = max(1, round(eligible_sample_count * fraction))

    category_group_counts: dict[str, int] = {}
    group_categories: dict[str, set[str]] = {}
    for group in eligible_groups:
        categories = {
            str(category)
            for sample in groups[group]
            for category in sample.get("categories", [])
        }
        group_categories[group] = categories
        for category in categories:
            category_group_counts[category] = category_group_counts.get(category, 0) + 1

    selected: set[str] = set()
    uncovered = set(category_group_counts)
    selected_sample_count = 0
    while uncovered and selected_sample_count < target_sample_count:
        candidates = [group for group in eligible_groups if group not in selected]
        if not candidates:
            break

        def coverage_key(group: str) -> tuple[float, str]:
            score = sum(
                1 / category_group_counts[category]
                for category in group_categories[group] & uncovered
            )
            return (-score, hashlib.sha256(group.encode("utf-8")).hexdigest())

        chosen = min(candidates, key=coverage_key)
        selected.add(chosen)
        selected_sample_count += len(groups[chosen])
        uncovered -= group_categories[chosen]

    remaining = sorted(
        (group for group in eligible_groups if group not in selected),
        key=lambda group: hashlib.sha256(group.encode("utf-8")).hexdigest(),
    )
    for group in remaining:
        if selected_sample_count >= target_sample_count:
            break
        selected.add(group)
        selected_sample_count += len(groups[group])
    return selected, excluded


def _safe_sample_stem(filename: str) -> str:
    stem = Path(filename).stem
    safe = "".join(character if character.isalnum() or character in "-_" else "-" for character in stem)
    return safe.strip("-") or "image"


def _roboflow_source_group(filename: str) -> str:
    stem = Path(filename).stem
    return stem.split(".rf.", 1)[0]


def _difference_hash(path: Path, size: int = 16) -> str:
    with Image.open(path) as image:
        pixels = list(image.convert("L").resize((size + 1, size)).getdata())
    bits = []
    for row in range(size):
        start = row * (size + 1)
        bits.extend(pixels[start + column] > pixels[start + column + 1] for column in range(size))
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return f"{value:0{size * size // 4}x}"


def _cross_split_duplicate_groups(
    grouped_hashes: dict[str, list[dict[str, str]]],
) -> list[list[dict[str, str]]]:
    return [
        entries
        for entries in grouped_hashes.values()
        if len(entries) > 1 and len({entry["split"] for entry in entries}) > 1
    ]


def _render_pdf_page(
    pdf_path: Path,
    *,
    page_index: int,
    destination: Path,
    dpi: int,
    force: bool,
) -> tuple[int, int]:
    if destination.exists() and not force:
        with Image.open(destination) as image:
            return image.size

    with pdfium.PdfDocument(pdf_path) as document:
        with closing(document[page_index]) as page:
            with closing(
                page.render(
                    scale=dpi / 72,
                    fill_color=(255, 255, 255, 255),
                    draw_annots=True,
                )
            ) as bitmap:
                image = bitmap.to_pil().convert("RGB")
                image.save(destination)
                return image.size


def _download(url: str, destination: Path, force: bool) -> None:
    if destination.exists() and not force:
        return
    request = Request(url, headers={"User-Agent": "drawing-ocr-benchmark/1.0"})
    with urlopen(request, timeout=30) as response:
        content = response.read()
    destination.write_bytes(content)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    main()
