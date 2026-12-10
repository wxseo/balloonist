from __future__ import annotations

from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from hashlib import sha256
import ast
import base64
import json
from math import atan2, degrees, hypot
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Any, Callable, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image

from app.characteristics import (
    bbox_to_polygon,
    characteristics_from_gdt,
    gdt_from_characteristics,
    normalize_characteristic_text,
    normalize_note_text,
    parse_characteristic_text,
    parse_note_characteristic,
    polygon_to_bbox,
)
from app.config import (
    CHARACTERISTIC_REVIEW_THRESHOLD,
    PILOT_REVIEW_ONLY,
    DETECTOR_CONFIDENCE_THRESHOLD,
    DETECTOR_DEVICE,
    DETECTOR_MODEL_DIR,
    DETECTOR_MODEL_NAME,
    DETECTOR_PROVIDER,
    OCR_TIMEOUT_SECONDS,
    ROBOFLOW_API_KEY,
    ROBOFLOW_API_URL,
    ROBOFLOW_MODEL_ID,
    ROBOFLOW_OVERLAP,
    ROBOFLOW_TIMEOUT_SECONDS,
)
from app.extractors import extract_gdt_dimensions
from app.models import Characteristic, GdtDimensionHit, OcrOptions, TextBox
from app.ocr import recognize_with_timeout


@dataclass(frozen=True)
class DetectedRegion:
    polygon: list[list[float]]
    score: float
    label: str = "dimension_callout"

    @property
    def bbox(self) -> list[float]:
        return polygon_to_bbox(self.polygon)


class RegionDetector(Protocol):
    model_version: str

    def predict(self, image_path: Path) -> list[DetectedRegion]:
        ...


@dataclass
class ModelRecognitionOutcome:
    characteristics: list[Characteristic]
    diagnostics: dict[str, Any]


@dataclass(frozen=True)
class CropTransform:
    polygon: list[tuple[float, float]]
    output_width: int
    output_height: int
    rotated: bool
    flipped_180: bool = False


class ModelUnavailableError(RuntimeError):
    pass


Transport = Callable[[Request, float], bytes]


class RoboflowRegionDetector:
    def __init__(
        self,
        *,
        api_url: str = ROBOFLOW_API_URL,
        model_id: str = ROBOFLOW_MODEL_ID,
        api_key: str = ROBOFLOW_API_KEY,
        threshold: float = DETECTOR_CONFIDENCE_THRESHOLD,
        overlap: int = ROBOFLOW_OVERLAP,
        timeout_seconds: int = ROBOFLOW_TIMEOUT_SECONDS,
        transport: Transport | None = None,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.model_id = model_id.strip("/")
        self.api_key = api_key
        self.threshold = threshold
        self.overlap = overlap
        self.timeout_seconds = timeout_seconds
        self.transport = transport or default_http_transport
        self.model_version = self.model_id
        self.last_diagnostics: dict[str, Any] = {}
        if not self.api_key:
            raise ModelUnavailableError("未配置 ROBOFLOW_API_KEY，已跳过 Roboflow 检测。")
        if not self.api_url or not self.model_id:
            raise ModelUnavailableError("Roboflow API 地址或模型 ID 未配置。")
        if not self.api_url.lower().startswith("https://"):
            raise ModelUnavailableError("Roboflow API 地址必须使用 HTTPS。")

    def predict(self, image_path: Path) -> list[DetectedRegion]:
        query = urlencode(
            {
                "classes": "dimension,Notes",
                "confidence": round(self.threshold * 100),
                "overlap": self.overlap,
            }
        )
        request = Request(
            f"{self.api_url}/{self.model_id}?{query}",
            data=base64.b64encode(image_path.read_bytes()),
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        started = perf_counter()
        try:
            raw_response = self.transport(request, float(self.timeout_seconds))
        except HTTPError as exc:
            raise RuntimeError(f"Roboflow 请求失败（HTTP {exc.code}）。") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise RuntimeError("Roboflow 网络请求失败或超时。") from exc
        try:
            payload = json.loads(raw_response.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Roboflow 返回了无法解析的 JSON。") from exc
        regions, normalization = normalize_roboflow_output(payload, threshold=self.threshold)
        self.last_diagnostics = {
            "request_duration_ms": round((perf_counter() - started) * 1000),
            **normalization,
        }
        return regions


def default_http_transport(request: Request, timeout: float) -> bytes:
    with urlopen(request, timeout=timeout) as response:  # noqa: S310 - configured HTTPS endpoint
        return response.read()


def create_region_detector() -> RegionDetector:
    if DETECTOR_PROVIDER == "roboflow":
        return RoboflowRegionDetector()
    return PaddleXRegionDetector()


class PaddleXRegionDetector:
    def __init__(
        self,
        model_dir: Path = DETECTOR_MODEL_DIR,
        *,
        model_name: str = DETECTOR_MODEL_NAME,
        device: str = DETECTOR_DEVICE,
        threshold: float = DETECTOR_CONFIDENCE_THRESHOLD,
    ) -> None:
        self.model_dir = model_dir
        self.model_name = model_name
        self.device = device
        self.threshold = threshold
        self._model: Any | None = None
        self._manifest = load_model_manifest(model_dir)
        self.model_version = str(self._manifest["model_version"])

    def predict(self, image_path: Path) -> list[DetectedRegion]:
        if self._model is None:
            try:
                from paddlex import create_model
            except Exception as exc:  # pragma: no cover - native optional dependency
                raise ModelUnavailableError(f"PaddleX 无法加载：{exc}") from exc
            try:
                self._model = create_model(
                    self.model_name,
                    model_dir=str(self.model_dir),
                    device=self.device,
                    threshold=self.threshold,
                )
            except Exception as exc:  # pragma: no cover - depends on external model files
                raise ModelUnavailableError(f"检测模型加载失败：{exc}") from exc

        try:
            output = self._model.predict(str(image_path), batch_size=1)
        except Exception as exc:  # pragma: no cover - depends on native runtime
            raise RuntimeError(f"检测模型推理失败：{exc}") from exc
        return normalize_detector_output(output, threshold=self.threshold)


def load_model_manifest(model_dir: Path) -> dict[str, Any]:
    manifest_path = model_dir / "model_manifest.json"
    if not model_dir.is_dir() or not manifest_path.is_file():
        raise ModelUnavailableError(f"未找到本地检测模型：{manifest_path}")
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ModelUnavailableError(f"模型清单无法读取：{exc}") from exc
    if not payload.get("model_version") or not payload.get("model_name"):
        raise ModelUnavailableError("模型清单缺少 model_name 或 model_version")
    raw_classes = payload.get("classes")
    if not isinstance(raw_classes, list) or not raw_classes:
        raise ModelUnavailableError("模型清单缺少检测类别")
    unsupported = [label for label in raw_classes if normalize_detector_label(label) is None]
    if unsupported:
        raise ModelUnavailableError(f"模型清单包含不支持的检测类别：{', '.join(map(str, unsupported))}")
    for relative_path, expected in (payload.get("files") or {}).items():
        target = model_dir / str(relative_path)
        if not target.is_file():
            raise ModelUnavailableError(f"模型文件缺失：{target}")
        if expected and file_sha256(target) != str(expected).lower():
            raise ModelUnavailableError(f"模型文件校验失败：{target.name}")
    return payload


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_detector_output(output: Any, *, threshold: float) -> list[DetectedRegion]:
    regions: list[DetectedRegion] = []
    if output is None:
        results = []
    elif isinstance(output, dict) or hasattr(output, "json") or hasattr(output, "res"):
        results = [output]
    else:
        results = output
    for result in results:
        payload = detector_result_payload(result)
        for item in payload.get("boxes", []):
            score = float(item.get("score") or 0.0)
            label = normalize_detector_label(item.get("label") or "dimension_callout")
            if score < threshold or label is None:
                continue
            coordinates = item.get("coordinate") or item.get("polygon") or []
            polygon = coordinates_to_polygon(coordinates)
            if len(polygon) == 4:
                regions.append(DetectedRegion(polygon=polygon, score=score, label=label))
    return dedupe_regions(regions)


def normalize_roboflow_output(
    payload: Any,
    *,
    threshold: float,
) -> tuple[list[DetectedRegion], dict[str, Any]]:
    predictions = payload.get("predictions", []) if isinstance(payload, dict) else []
    regions: list[DetectedRegion] = []
    class_counts: dict[str, int] = {}
    ignored_classes: dict[str, int] = {}
    rejected = 0
    for item in predictions if isinstance(predictions, list) else []:
        if not isinstance(item, dict):
            rejected += 1
            continue
        raw_label = str(item.get("class") or item.get("label") or "")
        label = normalize_detector_label(raw_label)
        if label is None:
            ignored_classes[raw_label or "<empty>"] = ignored_classes.get(raw_label or "<empty>", 0) + 1
            continue
        class_counts[label] = class_counts.get(label, 0) + 1
        try:
            score = float(item.get("confidence") or item.get("score") or 0.0)
            center_x = float(item["x"])
            center_y = float(item["y"])
            width = float(item["width"])
            height = float(item["height"])
        except (KeyError, TypeError, ValueError):
            rejected += 1
            continue
        if score < threshold or width <= 0 or height <= 0:
            rejected += 1
            continue
        left = center_x - width / 2
        top = center_y - height / 2
        right = center_x + width / 2
        bottom = center_y + height / 2
        regions.append(
            DetectedRegion(
                polygon=[[left, top], [right, top], [right, bottom], [left, bottom]],
                score=score,
                label=label,
            )
        )
    accepted = dedupe_regions(regions)
    return accepted, {
        "prediction_counts": class_counts,
        "ignored_class_counts": ignored_classes,
        "raw_prediction_count": len(predictions) if isinstance(predictions, list) else 0,
        "accepted_region_count": len(accepted),
        "rejected_prediction_count": rejected + len(regions) - len(accepted),
    }


def normalize_detector_label(label: Any) -> str | None:
    normalized = str(label or "").strip().lower().replace("-", "_").replace(" ", "_")
    if normalized in {"dimension", "dimension_callout", "dimensioncallout"}:
        return "dimension_callout"
    if normalized in {"note", "notes"}:
        return "note"
    aliases = {
        "note_block": "note_block",
        "noteblock": "note_block",
        "gdt": "gdt_frame",
        "gd&t": "gdt_frame",
        "gdt_frame": "gdt_frame",
        "feature_control_frame": "gdt_frame",
        "surface_finish": "surface_roughness",
        "surface_roughness": "surface_roughness",
        "roughness": "surface_roughness",
        "datum": "datum_feature",
        "datum_feature": "datum_feature",
        "title": "title_block",
        "title_block": "title_block",
    }
    if normalized in aliases:
        return aliases[normalized]
    return None


def detector_result_payload(result: Any) -> dict[str, Any]:
    if isinstance(result, dict):
        payload = result
    elif hasattr(result, "json"):
        value = result.json
        payload = value() if callable(value) else value
        if isinstance(payload, str):
            payload = json.loads(payload)
    elif hasattr(result, "res"):
        payload = {"res": result.res}
    else:
        return {}
    while isinstance(payload, dict) and "res" in payload:
        nested = payload["res"]
        if isinstance(nested, str):
            try:
                nested = json.loads(nested)
            except json.JSONDecodeError:
                try:
                    nested = ast.literal_eval(nested)
                except (SyntaxError, ValueError):
                    break
        if not isinstance(nested, dict):
            break
        payload = nested
    return payload if isinstance(payload, dict) else {}


def coordinates_to_polygon(coordinates: Any) -> list[list[float]]:
    if not isinstance(coordinates, list):
        return []
    if len(coordinates) == 8 and all(isinstance(value, (int, float)) for value in coordinates):
        return [[float(coordinates[index]), float(coordinates[index + 1])] for index in range(0, 8, 2)]
    if len(coordinates) == 4 and all(isinstance(point, (list, tuple)) and len(point) >= 2 for point in coordinates):
        return [[float(point[0]), float(point[1])] for point in coordinates]
    if len(coordinates) == 4 and all(isinstance(value, (int, float)) for value in coordinates):
        x1, y1, x2, y2 = [float(value) for value in coordinates]
        return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
    return []


def recognize_pages_with_model(
    page_images: dict[int, Path],
    pdf_text_items_by_page: dict[int, list[TextBox]],
    base_ocr_options: OcrOptions,
    *,
    detector: RegionDetector | None = None,
) -> ModelRecognitionOutcome:
    detector = detector or create_region_detector()
    characteristics: list[Characteristic] = []
    page_diagnostics: list[dict[str, Any]] = []
    for page, image_path in page_images.items():
        started = perf_counter()
        regions = detector.predict(image_path)
        page_items = pdf_text_items_by_page.get(page) or []
        parsed, diagnostics = recognize_detected_regions(
            image_path,
            page,
            regions,
            page_items,
            base_ocr_options,
            model_version=detector.model_version,
        )
        characteristics.extend(parsed)
        page_diagnostics.append(
            {
                "page": page,
                "regions": len(regions),
                "duration_ms": round((perf_counter() - started) * 1000),
                "detector": dict(getattr(detector, "last_diagnostics", {}) or {}),
                **diagnostics,
            }
        )
    return ModelRecognitionOutcome(
        characteristics=number_characteristics(characteristics),
        diagnostics={
            "status": "ok",
            "model_version": detector.model_version,
            "characteristic_count": len(characteristics),
            "pages": page_diagnostics,
        },
    )


def recognize_detected_regions(
    image_path: Path,
    page: int,
    regions: list[DetectedRegion],
    pdf_text_items: list[TextBox],
    base_ocr_options: OcrOptions,
    *,
    model_version: str,
) -> tuple[list[Characteristic], dict[str, Any]]:
    results: list[Characteristic] = []
    parsed_count = 0
    unparsed = 0
    note_count = 0
    note_splits = 0
    ocr_calls = 0
    diagnostic_regions: dict[str, list[dict[str, Any]]] = {
        "detector": [diagnostic_region(region) for region in regions],
        "success": [],
        "failed": [],
    }
    with Image.open(image_path) as source, TemporaryDirectory(prefix="drawing-model-crops-") as temp_dir:
        image = source.convert("RGB")
        for index, region in enumerate(regions, start=1):
            crop_evidence: dict[str, Any] = {}
            vector_items = text_items_in_polygon(pdf_text_items, region.polygon)
            if vector_items and not (PILOT_REVIEW_ONLY and region.label in {"dimension_callout", "gdt_frame", "surface_roughness"}):
                region_items = vector_items
                crop_evidence["text_source"] = "pdf_vector"
            else:
                if region.label == "dimension_callout":
                    region_items, calls, crop_evidence = recognize_dimension_region_with_retries(
                        image,
                        page,
                        region,
                        base_ocr_options,
                        Path(temp_dir),
                        index,
                    )
                    ocr_calls += calls
                else:
                    crop_polygon = expand_polygon_for_crop(
                        region.polygon,
                        image_width=image.width,
                        image_height=image.height,
                    )
                    crop, _, transform = rectify_polygon_crop_with_transform(image, crop_polygon, scale=2.0)
                    crop_path = Path(temp_dir) / f"page-{page}-region-{index}-original.png"
                    crop.save(crop_path)
                    crop_items = recognize_with_timeout(crop_path, page, base_ocr_options, OCR_TIMEOUT_SECONDS)
                    ocr_calls += 1
                    region_items = map_crop_text_items_to_page(crop_items, transform, page=page)
                    crop_evidence = {"text_source": "region_ocr", "crop_polygon": crop_polygon}

            if vector_items and crop_evidence.get("text_source") != "pdf_vector":
                crop_evidence["native_text_candidate"] = join_text_items(vector_items)
                crop_evidence["native_visual_conflict"] = (
                    normalize_characteristic_text(join_text_items(vector_items)) !=
                    normalize_characteristic_text(join_text_items(region_items))
                )
            if region.label in {"dimension_callout", "gdt_frame"}:
                structure, calls = recognize_structure_candidate(
                    image, page, region, base_ocr_options, Path(temp_dir), index,
                    baseline_text=join_text_items(region_items), baseline_items=region_items,
                )
                ocr_calls += calls
                if structure:
                    crop_evidence["structure_candidate"] = structure

            if region.label in {"note", "note_block"}:
                groups = split_note_line_groups(region_items)
                if not groups:
                    unparsed += 1
                    diagnostic_regions["failed"].append(
                        diagnostic_region(region, status="ocr_empty", text="")
                    )
                    continue
                note_splits += max(0, len(groups) - 1)
                parsed_note_groups = 0
                for group_index, group in enumerate(groups, start=1):
                    text = join_note_text_items(group)
                    bbox = union_text_bbox(group) or region.bbox
                    characteristic = parse_note_characteristic(
                        text,
                        page=page,
                        bbox=bbox,
                        polygon=bbox_to_polygon(bbox),
                        detector_confidence=region.score,
                        ocr_confidence=average_confidence(group),
                        model_version=model_version,
                        review_threshold=CHARACTERISTIC_REVIEW_THRESHOLD,
                        evidence={
                            "detector_label": region.label,
                            "parent_detector_polygon": region.polygon,
                            "ocr_lines": [item.model_dump(mode="json") for item in group],
                            "note_group_index": group_index,
                            **crop_evidence,
                        },
                    )
                    if characteristic is None:
                        unparsed += 1
                        continue
                    note_count += 1
                    parsed_count += 1
                    parsed_note_groups += 1
                    results.append(characteristic)
                diagnostic_regions["success" if parsed_note_groups else "failed"].append(
                    diagnostic_region(
                        region,
                        status="parsed" if parsed_note_groups else "unparsed",
                        text=join_note_text_items(region_items),
                    )
                )
                continue

            if region.label in {"datum_feature", "title_block"}:
                diagnostic_regions["success"].append(
                    diagnostic_region(region, status="context_only", text=join_text_items(region_items))
                )
                continue

            if region.label in {"gdt_frame", "surface_roughness"}:
                text = join_text_items(region_items)
                ocr_confidence = average_confidence(region_items)
                expected_hits = [
                    hit
                    for hit in extract_gdt_dimensions(region_items)
                    if special_hit_matches_label(hit, region.label)
                ]
                hit = expected_hits[0] if expected_hits else empty_special_hit(
                    page=page,
                    label=region.label,
                    text=text,
                    bbox=region.bbox,
                )
                hit.bbox = region.bbox
                hit.source_text = text
                hit.properties.update(
                    {
                        "source": "model",
                        "detector_label": region.label,
                        "detector_confidence": region.score,
                        "ocr_confidence": ocr_confidence,
                        "model_version": model_version,
                        "polygon": region.polygon,
                    }
                )
                characteristic = Characteristic(
                    id=f"{region.label}-{page}-{index}",
                    page=page,
                    subtype="other",
                    raw_text=text,
                    normalized_text=hit.text or text.strip(),
                    nominal=hit.nominal,
                    upper=hit.upper,
                    lower=hit.lower,
                    unit=hit.unit,
                    bbox=region.bbox,
                    polygon=region.polygon,
                    orientation=polygon_orientation(region.polygon),
                    detector_confidence=region.score,
                    ocr_confidence=ocr_confidence,
                    confidence=min(region.score, ocr_confidence) if ocr_confidence is not None else None,
                    model_version=model_version,
                    source="model",
                    evidence={
                        "detector_label": region.label,
                        "special_hit": hit.model_dump(mode="json"),
                        **crop_evidence,
                    },
                )
                results.append(characteristic)
                if expected_hits:
                    parsed_count += 1
                    diagnostic_regions["success"].append(diagnostic_region(region, status="parsed", text=text))
                else:
                    unparsed += 1
                    diagnostic_regions["failed"].append(diagnostic_region(region, status="unparsed", text=text))
                continue

            text = join_text_items(region_items)
            ocr_confidence = average_confidence(region_items)
            plausible = is_plausible_engineering_text(text)
            characteristic = None
            if plausible:
                characteristic = parse_characteristic_text(
                    text,
                    page=page,
                    bbox=region.bbox,
                    polygon=region.polygon,
                    orientation=polygon_orientation(region.polygon),
                    detector_confidence=region.score,
                    ocr_confidence=ocr_confidence,
                    model_version=model_version,
                    review_threshold=CHARACTERISTIC_REVIEW_THRESHOLD,
                )
            if characteristic is None:
                unparsed += 1
                characteristic = Characteristic(
                    id=f"unparsed-{page}-{index}",
                    page=page,
                    subtype="linear",
                    raw_text=text,
                    normalized_text=text.strip(),
                    bbox=region.bbox,
                    polygon=region.polygon,
                    orientation=polygon_orientation(region.polygon),
                    detector_confidence=region.score,
                    ocr_confidence=ocr_confidence,
                    confidence=None,
                    model_version=model_version,
                    source="model",
                    evidence={
                        "parser_error": "OCR 为空、文本不符合工程尺寸语法或未能解析",
                        **crop_evidence,
                    },
                )
                diagnostic_regions["failed"].append(
                    diagnostic_region(
                        region,
                        status="ocr_empty" if not text else "unparsed",
                        text=text,
                    )
                )
            else:
                parsed_count += 1
                characteristic.evidence.update(crop_evidence)
                diagnostic_regions["success"].append(
                    diagnostic_region(region, status="parsed", text=text)
                )
            if crop_evidence.get("structure_candidate"):
                characteristic.evidence["structure_candidate"] = crop_evidence["structure_candidate"]
            characteristic.evidence["detector_label"] = region.label
            results.append(characteristic)
    diagnostics: dict[str, Any] = {
        "parsed": parsed_count,
        "unparsed": unparsed,
        "diagnostic_regions": diagnostic_regions,
    }
    if note_count or any(region.label in {"note", "note_block"} for region in regions):
        diagnostics.update({"notes": note_count, "note_splits": note_splits})
    if ocr_calls:
        diagnostics["ocr_calls"] = ocr_calls
    return results, diagnostics


def recognize_structure_candidate(
    image: Image.Image, page: int, region: DetectedRegion, options: OcrOptions,
    temp_dir: Path, index: int, *, baseline_text: str,
    baseline_items: list[TextBox] | None = None,
) -> tuple[dict[str, Any], int]:
    # Supplemental calls must not silently increase cloud usage.
    local_ocr = options.provider in {"local_paddle", "mock"}
    calls = 0
    try:
        from app.structure_recognition import assemble_candidate, gdt_cells, tolerance_parts

        crop, _, transform = rectify_polygon_crop_with_transform(image, region.polygon, scale=2.0)
        parts = gdt_cells(crop) if region.label == "gdt_frame" else tolerance_parts(crop)
        if not parts:
            return {}, 0
        for part_index, part in enumerate(parts):
            left, top, right, bottom = part["bbox"]
            part["polygon"] = [list(map_crop_point(x, y, transform)) for x, y in
                               ((left, top), (right, top), (right, bottom), (left, bottom))]
            if local_ocr:
                path = temp_dir / f"structure-{page}-{index}-{part_index}.png"
                crop.crop((left, top, right, bottom)).save(path)
                calls += 1
                items = recognize_with_timeout(path, page, options, OCR_TIMEOUT_SECONDS)
            else:
                # A whole-frame OCR box must not be assigned to a single cell.
                items = [item for item in (baseline_items or []) if len(item.bbox) == 4 and all(
                    point_in_polygon(x, y, part["polygon"])
                    for x, y in ((item.bbox[0], item.bbox[1]), (item.bbox[2], item.bbox[1]),
                                 (item.bbox[2], item.bbox[3]), (item.bbox[0], item.bbox[3]))) ]
            part["text"] = join_text_items(items)
            part["confidence"] = average_confidence(items)
        candidate = assemble_candidate(region.label, parts)
        compact = lambda value: "".join(normalize_characteristic_text(value).split("|"))
        return {
            "version": "geometry-shadow-v1", "status": "needs_review",
            "recognition_source": "local_subcrop_ocr" if local_ocr else "existing_text_boxes",
            "baseline_text": baseline_text, "parts": parts,
            "crop_size": [crop.width, crop.height], "crop_polygon": region.polygon,
            "different_from_baseline": compact(candidate["text"]) != compact(baseline_text),
            **candidate,
        }, calls
    except Exception as exc:
        # Baseline remains usable when optional segmentation/OCR fails.
        return {"version": "geometry-shadow-v1", "status": "failed",
                "baseline_text": baseline_text, "error_type": type(exc).__name__}, calls


def special_hit_matches_label(hit: GdtDimensionHit, label: str) -> bool:
    if label == "surface_roughness":
        return hit.category == "surface_roughness" or hit.annotation_type == "surface_roughness"
    return bool(hit.gdt_symbol) or hit.annotation_type == "geometric_tolerance"


def empty_special_hit(*, page: int, label: str, text: str, bbox: list[float]) -> GdtDimensionHit:
    roughness = label == "surface_roughness"
    return GdtDimensionHit(
        bubble_number=1,
        page=page,
        text=text.strip(),
        category="surface_roughness" if roughness else "geometric_tolerance",
        annotation_type="surface_roughness" if roughness else "geometric_tolerance",
        bbox=bbox,
        source_text=text,
        properties={"parser_incomplete": True},
    )


def diagnostic_region(
    region: DetectedRegion,
    *,
    status: str = "detected",
    text: str = "",
) -> dict[str, Any]:
    return {
        "source": "detector",
        "label": region.label,
        "confidence": round(float(region.score), 4),
        "status": status,
        "text": text,
        "bbox": region.bbox,
        "polygon": [[float(x), float(y)] for x, y in region.polygon],
    }


def expand_polygon_for_crop(
    polygon: list[list[float]],
    *,
    image_width: int,
    image_height: int,
    padding_ratio: float = 0.18,
    minimum_padding: int = 8,
) -> list[list[float]]:
    bbox = polygon_to_bbox(polygon)
    if len(bbox) != 4:
        return polygon
    left, top, right, bottom = bbox
    padding_x = max(float(minimum_padding), (right - left) * padding_ratio)
    padding_y = max(float(minimum_padding), (bottom - top) * padding_ratio)
    return bbox_to_polygon(
        [
            max(0.0, left - padding_x),
            max(0.0, top - padding_y),
            min(float(image_width), right + padding_x),
            min(float(image_height), bottom + padding_y),
        ]
    )


def recognize_dimension_region_with_retries(
    image: Image.Image,
    page: int,
    region: DetectedRegion,
    options: OcrOptions,
    temp_dir: Path,
    index: int,
) -> tuple[list[TextBox], int, dict[str, Any]]:
    crop_polygon = expand_polygon_for_crop(
        region.polygon,
        image_width=image.width,
        image_height=image.height,
    )
    crop, _, transform = rectify_polygon_crop_with_transform(image, crop_polygon, scale=2.0)
    attempts: list[tuple[float, list[TextBox], CropTransform, str, str]] = []
    calls = 0

    def run_attempt(candidate: Image.Image, name: str, attempt_transform: CropTransform) -> None:
        nonlocal calls
        crop_path = temp_dir / f"page-{page}-region-{index}-{name}.png"
        candidate.save(crop_path)
        items = recognize_with_timeout(crop_path, page, options, OCR_TIMEOUT_SECONDS)
        calls += 1
        text = join_text_items(items)
        attempts.append((engineering_text_score(text, average_confidence(items)), items, attempt_transform, name, text))

    run_attempt(crop, "original", transform)
    if transform.rotated:
        run_attempt(crop.rotate(180, expand=False), "original-180", replace(transform, flipped_180=True))

    best = max(attempts, key=lambda attempt: attempt[0])
    if not is_plausible_engineering_text(best[4]):
        cleaned = remove_long_lines(crop)
        run_attempt(cleaned, "line-suppressed", transform)
        if transform.rotated:
            run_attempt(
                cleaned.rotate(180, expand=False),
                "line-suppressed-180",
                replace(transform, flipped_180=True),
            )
        best = max(attempts, key=lambda attempt: attempt[0])

    _, selected_items, selected_transform, selected_name, selected_text = best
    mapped = map_crop_text_items_to_page(selected_items, selected_transform, page=page)
    return mapped, calls, {
        "text_source": "region_ocr",
        "crop_polygon": crop_polygon,
        "ocr_variant": selected_name,
        "ocr_attempts": [
            {"variant": name, "text": text, "score": round(score, 4)}
            for score, _, _, name, text in attempts
        ],
        "ocr_text_plausible": is_plausible_engineering_text(selected_text),
    }


def engineering_text_score(text: str, confidence: float | None) -> float:
    normalized = normalize_characteristic_text(text)
    if not normalized:
        return -10.0
    score = float(confidence or 0.0)
    if re.search(r"\d", normalized):
        score += 0.5
    if re.search(r"[.±+\-/⌀R]", normalized, re.IGNORECASE):
        score += 0.35
    if is_plausible_engineering_text(normalized):
        score += 1.5
    else:
        score -= 1.0
    return score


def is_plausible_engineering_text(text: str) -> bool:
    normalized = normalize_characteristic_text(text)
    if not normalized or re.search(r"\d", normalized) is None:
        return False
    if re.match(r"^[ZQ]\d", normalized, re.IGNORECASE):
        return False
    if re.search(r"[^0-9A-Za-z.±+\-/\\⌀°'\"⌖⌒⏥⊥∥◎○⌯⌭⌰⌒]", normalized):
        return False
    return parse_characteristic_text(normalized, page=1, bbox=[0, 0, 1, 1]) is not None


def rectify_polygon_crop(image: Image.Image, polygon: list[list[float]], *, scale: float = 1.0) -> tuple[Image.Image, float]:
    crop, orientation, _ = rectify_polygon_crop_with_transform(image, polygon, scale=scale)
    return crop, orientation


def rectify_polygon_crop_with_transform(
    image: Image.Image,
    polygon: list[list[float]],
    *,
    scale: float = 1.0,
) -> tuple[Image.Image, float, CropTransform]:
    points = ordered_polygon(polygon)
    if len(points) != 4:
        raise ValueError("旋转框必须包含四个点")
    top_left, top_right, bottom_right, bottom_left = points
    width = max(1, round(max(distance(top_left, top_right), distance(bottom_left, bottom_right)) * scale))
    height = max(1, round(max(distance(top_left, bottom_left), distance(top_right, bottom_right)) * scale))
    quad = (*top_left, *bottom_left, *bottom_right, *top_right)
    crop = image.transform(
        (width, height),
        Image.Transform.QUAD,
        data=quad,
        resample=Image.Resampling.BICUBIC,
    )
    orientation = polygon_orientation(points)
    rotated = False
    if crop.height > crop.width * 1.4:
        crop = crop.rotate(90, expand=True)
        rotated = True
    return crop, orientation, CropTransform(
        polygon=points,
        output_width=crop.width,
        output_height=crop.height,
        rotated=rotated,
    )


def remove_long_lines(image: Image.Image) -> Image.Image:
    """Remove long dimension/extension lines while preserving compact glyph strokes."""
    try:
        import cv2
        import numpy as np
    except ImportError:  # pragma: no cover - PaddleX installations include OpenCV
        return image
    gray = np.array(image.convert("L"))
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    horizontal_length = max(12, image.width // 6)
    vertical_length = max(12, image.height // 2)
    horizontal = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (horizontal_length, 1)),
    )
    vertical = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (1, vertical_length)),
    )
    mask = cv2.bitwise_or(horizontal, vertical)
    cleaned = gray.copy()
    cleaned[mask > 0] = 255
    return Image.fromarray(cleaned).convert("RGB")


def ordered_polygon(polygon: list[list[float]]) -> list[tuple[float, float]]:
    if len(polygon) != 4:
        return []
    points = [(float(point[0]), float(point[1])) for point in polygon]
    center_x = sum(point[0] for point in points) / 4
    center_y = sum(point[1] for point in points) / 4
    ordered = sorted(points, key=lambda point: atan2(point[1] - center_y, point[0] - center_x))
    start = min(range(4), key=lambda index: ordered[index][0] + ordered[index][1])
    ordered = ordered[start:] + ordered[:start]
    if ordered[1][0] < ordered[-1][0]:
        ordered = [ordered[0], ordered[-1], ordered[-2], ordered[1]]
    return ordered


def polygon_orientation(polygon: list[list[float]] | list[tuple[float, float]]) -> float:
    points = ordered_polygon([[point[0], point[1]] for point in polygon])
    if len(points) != 4:
        return 0.0
    next_point = points[1] if distance(points[0], points[1]) >= distance(points[0], points[-1]) else points[-1]
    angle = degrees(atan2(next_point[1] - points[0][1], next_point[0] - points[0][0]))
    return round(angle % 180, 2)


def distance(first: tuple[float, float], second: tuple[float, float]) -> float:
    return hypot(second[0] - first[0], second[1] - first[1])


def map_crop_text_items_to_page(
    items: list[TextBox],
    transform: CropTransform,
    *,
    page: int,
) -> list[TextBox]:
    mapped: list[TextBox] = []
    for item in items:
        if len(item.bbox) != 4:
            continue
        left, top, right, bottom = [float(value) for value in item.bbox]
        points = [
            map_crop_point(left, top, transform),
            map_crop_point(right, top, transform),
            map_crop_point(right, bottom, transform),
            map_crop_point(left, bottom, transform),
        ]
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        mapped.append(
            TextBox(
                page=page,
                text=item.text,
                confidence=item.confidence,
                bbox=[min(xs), min(ys), max(xs), max(ys)],
                block=item.block,
            )
        )
    return mapped


def map_crop_point(x: float, y: float, transform: CropTransform) -> tuple[float, float]:
    width = max(1.0, float(transform.output_width))
    height = max(1.0, float(transform.output_height))
    if transform.flipped_180:
        x = width - float(x)
        y = height - float(y)
    if transform.rotated:
        u = 1.0 - float(y) / height
        v = float(x) / width
    else:
        u = float(x) / width
        v = float(y) / height
    u = min(1.0, max(0.0, u))
    v = min(1.0, max(0.0, v))
    top_left, top_right, bottom_right, bottom_left = transform.polygon
    top_x = top_left[0] + (top_right[0] - top_left[0]) * u
    top_y = top_left[1] + (top_right[1] - top_left[1]) * u
    bottom_x = bottom_left[0] + (bottom_right[0] - bottom_left[0]) * u
    bottom_y = bottom_left[1] + (bottom_right[1] - bottom_left[1]) * u
    return top_x + (bottom_x - top_x) * v, top_y + (bottom_y - top_y) * v


def text_items_in_polygon(items: list[TextBox], polygon: list[list[float]]) -> list[TextBox]:
    if len(polygon) != 4:
        return []
    return [
        item
        for item in items
        if len(item.bbox) == 4
        and point_in_polygon(
            (item.bbox[0] + item.bbox[2]) / 2,
            (item.bbox[1] + item.bbox[3]) / 2,
            polygon,
        )
    ]


def point_in_polygon(x: float, y: float, polygon: list[list[float]]) -> bool:
    inside = False
    previous = len(polygon) - 1
    for index, point in enumerate(polygon):
        current_x, current_y = float(point[0]), float(point[1])
        previous_x, previous_y = float(polygon[previous][0]), float(polygon[previous][1])
        crosses = (current_y > y) != (previous_y > y)
        if crosses:
            boundary_x = (previous_x - current_x) * (y - current_y) / (previous_y - current_y) + current_x
            if x < boundary_x:
                inside = not inside
        previous = index
    return inside


def join_text_items(items: list[TextBox]) -> str:
    ordered = sorted(items, key=lambda item: (round(item.bbox[1] / 8) if item.bbox else 0, item.bbox[0] if item.bbox else 0))
    return "".join(item.text.strip() for item in ordered if item.text.strip())


NOTE_ITEM_START_RE = re.compile(
    r"^\s*(?:\(?\d{1,3}\s*[.、)）]|[（(]\d{1,3}[）)]|[一二三四五六七八九十]+[、.)）]|"
    r"[①②③④⑤⑥⑦⑧⑨⑩]|[-•·▪])\s*"
)
NOTE_HEADER_RE = re.compile(r"(?:NOTES?|GENERAL\s+NOTES?|技术要求|备注|说明)\s*[:：]?", re.IGNORECASE)


def split_note_line_groups(items: list[TextBox]) -> list[list[TextBox]]:
    ordered = sorted(
        (item for item in items if item.text.strip()),
        key=lambda item: (item.bbox[1] if len(item.bbox) == 4 else 0, item.bbox[0] if len(item.bbox) == 4 else 0),
    )
    content = [item for item in ordered if not NOTE_HEADER_RE.fullmatch(normalize_note_text(item.text))]
    if not content:
        return []
    has_markers = any(NOTE_ITEM_START_RE.match(item.text) for item in content)
    if not has_markers:
        return [content]
    groups: list[list[TextBox]] = []
    current: list[TextBox] = []
    for item in content:
        if NOTE_ITEM_START_RE.match(item.text) and current:
            groups.append(current)
            current = []
        current.append(item)
    if current:
        groups.append(current)
    return groups


def join_note_text_items(items: list[TextBox]) -> str:
    return " ".join(normalize_note_text(item.text) for item in items if normalize_note_text(item.text))


def union_text_bbox(items: list[TextBox]) -> list[float]:
    boxes = [item.bbox for item in items if len(item.bbox) == 4]
    if not boxes:
        return []
    return [
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    ]


def average_confidence(items: list[TextBox]) -> float | None:
    scores = [float(item.confidence) for item in items if item.confidence is not None]
    return round(sum(scores) / len(scores), 4) if scores else None


def fuse_model_and_legacy(
    model_items: list[Characteristic],
    legacy_hits: list[GdtDimensionHit],
) -> list[Characteristic]:
    legacy_items = characteristics_from_gdt(legacy_hits)
    fused = [item.model_copy(deep=True) for item in model_items]
    for legacy in legacy_items:
        overlaps = [
            item
            for item in fused
            if item.page == legacy.page
            and item.type == legacy.type
            and polygon_iou(item.polygon, legacy.polygon) >= 0.3
        ]
        if not overlaps:
            fused.append(legacy)
            continue
        for model_item in overlaps:
            if not same_characteristic_value(model_item, legacy):
                model_item.evidence["legacy_conflict"] = legacy.normalized_text
    return number_characteristics(fused)


def fuse_model_and_legacy_hits(
    model_items: list[Characteristic],
    legacy_hits: list[GdtDimensionHit],
) -> list[GdtDimensionHit]:
    fused = [hit.model_copy(deep=True) for hit in gdt_from_characteristics(model_items)]
    for legacy_source in legacy_hits:
        legacy = legacy_source.model_copy(deep=True)
        overlaps = [
            index
            for index, model_hit in enumerate(fused)
            if model_hit.page == legacy.page
            and same_hit_kind(model_hit, legacy)
            and bbox_overlap_over_smaller(model_hit.bbox, legacy.bbox) >= 0.35
        ]
        if not overlaps:
            legacy.properties = dict(legacy.properties)
            legacy.properties["diagnostic_source"] = "local_rule"
            fused.append(legacy)
            continue

        model_index = overlaps[0]
        model_hit = fused[model_index]
        if should_prefer_legacy_hit(model_hit, legacy):
            legacy.properties = dict(legacy.properties)
            legacy.properties["diagnostic_source"] = "local_rule_replacement"
            legacy.properties["model_ocr_text"] = model_hit.source_text or model_hit.text
            if model_hit.properties.get("structure_candidate"):
                legacy.properties["structure_candidate"] = model_hit.properties["structure_candidate"]
            fused[model_index] = legacy
            continue

        model_characteristic = characteristics_from_gdt([model_hit])
        legacy_characteristic = characteristics_from_gdt([legacy])
        if (
            model_characteristic
            and legacy_characteristic
            and not same_characteristic_value(model_characteristic[0], legacy_characteristic[0])
        ):
            model_hit.properties = dict(model_hit.properties)
            model_hit.properties["legacy_conflict"] = legacy.text

    return fused


def same_hit_kind(first: GdtDimensionHit, second: GdtDimensionHit) -> bool:
    first_note = first.annotation_type == "note"
    second_note = second.annotation_type == "note"
    return first_note == second_note


def should_prefer_legacy_hit(model_hit: GdtDimensionHit, legacy_hit: GdtDimensionHit) -> bool:
    if not model_hit.nominal and legacy_hit.nominal:
        return True
    model_plausible = model_hit.properties.get("ocr_text_plausible")
    if model_plausible is False:
        return True
    legacy_is_gdt = legacy_hit.annotation_type == "geometric_tolerance" or legacy_hit.category in {
        "position",
        "flatness",
        "straightness",
        "circularity",
        "cylindricity",
        "perpendicularity",
        "parallelism",
        "angularity",
        "symmetry",
        "concentricity",
        "circular_runout",
        "total_runout",
        "profile_line",
        "profile_surface",
    }
    model_is_gdt = model_hit.annotation_type == "geometric_tolerance"
    return legacy_is_gdt and not model_is_gdt


def bbox_overlap_over_smaller(first: list[float], second: list[float]) -> float:
    if len(first) != 4 or len(second) != 4:
        return 0.0
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[2], second[2])
    bottom = min(first[3], second[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    first_area = max(0.0, first[2] - first[0]) * max(0.0, first[3] - first[1])
    second_area = max(0.0, second[2] - second[0]) * max(0.0, second[3] - second[1])
    smaller = min(first_area, second_area)
    return intersection / smaller if smaller > 0 else 0.0


def number_characteristics(items: list[Characteristic]) -> list[Characteristic]:
    ordered = sorted(items, key=lambda item: (item.page, item.bbox[1] if item.bbox else 0, item.bbox[0] if item.bbox else 0))
    for index, item in enumerate(ordered, start=1):
        item.bubble_number = index
    return ordered


def bbox_iou(first: list[float], second: list[float]) -> float:
    if len(first) != 4 or len(second) != 4:
        return 0.0
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[2], second[2])
    bottom = min(first[3], second[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    first_area = max(0.0, first[2] - first[0]) * max(0.0, first[3] - first[1])
    second_area = max(0.0, second[2] - second[0]) * max(0.0, second[3] - second[1])
    union = first_area + second_area - intersection
    return intersection / union if union > 0 else 0.0


def polygon_iou(first: list[list[float]], second: list[list[float]]) -> float:
    if len(first) != 4 or len(second) != 4:
        return bbox_iou(polygon_to_bbox(first), polygon_to_bbox(second))
    try:
        import cv2
        import numpy as np
    except ImportError:  # pragma: no cover - PaddleX installations include OpenCV
        return bbox_iou(polygon_to_bbox(first), polygon_to_bbox(second))
    first_contour = np.asarray(first, dtype="float32")
    second_contour = np.asarray(second, dtype="float32")
    first_area = abs(float(cv2.contourArea(first_contour)))
    second_area = abs(float(cv2.contourArea(second_contour)))
    intersection, _ = cv2.intersectConvexConvex(first_contour, second_contour)
    union = first_area + second_area - float(intersection)
    return float(intersection) / union if union > 0 else 0.0


def same_characteristic_value(first: Characteristic, second: Characteristic) -> bool:
    if first.type != second.type:
        return False
    if first.type == "note":
        first_text = normalize_note_text(first.normalized_text or first.raw_text).casefold()
        second_text = normalize_note_text(second.normalized_text or second.raw_text).casefold()
        return bool(first_text and second_text) and (
            first_text == second_text or SequenceMatcher(None, first_text, second_text).ratio() >= 0.85
        )

    def numeric(value: str | None) -> float | None:
        try:
            return float(value) if value is not None else None
        except ValueError:
            return None

    return (
        first.subtype == second.subtype
        and numeric(first.nominal) == numeric(second.nominal)
        and numeric(first.upper) == numeric(second.upper)
        and numeric(first.lower) == numeric(second.lower)
    )


def dedupe_regions(regions: list[DetectedRegion]) -> list[DetectedRegion]:
    selected: list[DetectedRegion] = []
    for region in sorted(regions, key=lambda item: item.score, reverse=True):
        if any(
            region.label == existing.label and polygon_iou(region.polygon, existing.polygon) >= 0.5
            for existing in selected
        ):
            continue
        selected.append(region)
    return selected
