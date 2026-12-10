from __future__ import annotations

from copy import deepcopy
import re
from typing import Iterable

from app.models import (
    GdtDimensionHit,
    InspectionConfidenceV2,
    InspectionDatumReferenceV2,
    InspectionGdtV2,
    InspectionGeometryV2,
    InspectionItemPatchV2,
    InspectionItemV2,
    InspectionSurfaceRoughnessV2,
    InspectionToleranceV2,
    PageArtifact,
)


def page_sizes_from_artifacts(artifacts: Iterable[PageArtifact]) -> dict[int, tuple[int, int]]:
    return {artifact.page: (max(1, artifact.width), max(1, artifact.height)) for artifact in artifacts}


def inspection_items_from_hits(
    hits: Iterable[GdtDimensionHit],
    page_sizes: dict[int, tuple[int, int]],
) -> list[InspectionItemV2]:
    return [inspection_item_from_hit(hit, page_sizes) for hit in hits]


def inspection_item_from_hit(
    hit: GdtDimensionHit,
    page_sizes: dict[int, tuple[int, int]],
) -> InspectionItemV2:
    properties = dict(hit.properties or {})
    page_width, page_height = page_sizes.get(hit.page, infer_page_size(hit.bbox))
    kind = inspection_kind(hit)

    raw_status = properties.get("review_status")
    if raw_status in {"confirmed", "rejected"}:
        review_status: str | None = raw_status
    else:
        review_status = None

    confidence = InspectionConfidenceV2(
        detector=as_probability(properties.get("detector_confidence")),
        text=as_probability(properties.get("ocr_confidence")),
        parser=1.0 if parsed_hit_is_complete(hit, kind) else 0.0,
        association=as_probability(properties.get("association_confidence")),
        agreement=0.0 if properties.get("legacy_conflict") else None,
        overall=as_probability(properties.get("confidence")),
        calibration_version=str(properties.get("calibration_version") or "unvalidated-v1"),
    )

    geometry = InspectionGeometryV2(
        page_width=page_width,
        page_height=page_height,
        bbox=normalize_bbox(hit.bbox, page_width, page_height),
        polygon=normalize_polygon(
            properties.get("polygon") or bbox_to_polygon(hit.bbox),
            page_width,
            page_height,
        ),
        orientation=float(properties.get("orientation") or 0.0),
        leader_path=normalize_polygon(properties.get("leader_path") or [], page_width, page_height),
        arrow_anchor=normalize_point(properties.get("arrow_anchor"), page_width, page_height),
        association_ambiguous=bool(properties.get("association_ambiguous")),
    )
    return InspectionItemV2(
        id=str(properties.get("inspection_item_id") or f"p{hit.page}-b{hit.bubble_number}"),
        page=hit.page,
        bubble_number=hit.bubble_number,
        kind=kind,
        subtype=hit.annotation_type or hit.category or kind,
        quantity=hit.quantity,
        raw_text=hit.source_text or hit.text,
        normalized_text=hit.text,
        nominal=hit.nominal,
        unit=hit.unit,
        tolerance=tolerance_from_hit(hit),
        gdt=gdt_from_hit(hit) if kind == "gdt" else None,
        surface_roughness=roughness_from_hit(hit) if kind == "surface_roughness" else None,
        geometry=geometry,
        confidence=confidence,
        source=source_from_hit(hit),
        model_versions=model_versions_from_hit(hit),
        review_status=review_status,
        evidence=properties,
    )


def inspection_items_to_hits(items: Iterable[InspectionItemV2]) -> list[GdtDimensionHit]:
    hits = [inspection_item_to_hit(item) for item in items if item.review_status != "rejected"]
    hits.sort(key=lambda hit: (hit.page, hit.bbox[1] if len(hit.bbox) == 4 else 0, hit.bbox[0] if hit.bbox else 0))
    for number, hit in enumerate(hits, start=1):
        hit.bubble_number = number
    return hits


def inspection_item_to_hit(item: InspectionItemV2) -> GdtDimensionHit:
    properties = deepcopy(item.evidence)
    properties.update(
        {
            "inspection_item_id": item.id,
            "review_status": item.review_status,
            "confidence": item.confidence.overall,
            "detector_confidence": item.confidence.detector,
            "ocr_confidence": item.confidence.text,
            "parser_confidence": item.confidence.parser,
            "association_confidence": item.confidence.association,
            "agreement_confidence": item.confidence.agreement,
            "calibration_version": item.confidence.calibration_version,
            "polygon": denormalize_polygon(item.geometry.polygon, item.geometry.page_width, item.geometry.page_height),
            "orientation": item.geometry.orientation,
            "leader_path": denormalize_polygon(
                item.geometry.leader_path,
                item.geometry.page_width,
                item.geometry.page_height,
            ),
            "arrow_anchor": denormalize_point(
                item.geometry.arrow_anchor,
                item.geometry.page_width,
                item.geometry.page_height,
            ),
            "association_ambiguous": item.geometry.association_ambiguous,
        }
    )
    if item.surface_roughness:
        properties["roughness_parameter"] = item.surface_roughness.parameter
        properties["roughness_unit"] = item.surface_roughness.unit
    if item.tolerance.fit_class:
        properties["fit_class"] = item.tolerance.fit_class
    if item.tolerance.inherited:
        properties["general_tolerance_source"] = item.tolerance.source

    return GdtDimensionHit(
        bubble_number=item.bubble_number or 1,
        page=item.page,
        text=item.normalized_text,
        category=legacy_category(item),
        annotation_type=legacy_annotation_type(item),
        quantity=item.quantity,
        nominal=item.nominal,
        upper=item.tolerance.upper,
        lower=item.tolerance.lower,
        unit=item.unit,
        gdt_symbol=item.gdt.characteristic if item.gdt else None,
        datums=" ".join(reference.datum for reference in item.gdt.datum_references) if item.gdt else None,
        modifier=" ".join(item.gdt.modifiers) if item.gdt and item.gdt.modifiers else None,
        bbox=denormalize_bbox(item.geometry.bbox, item.geometry.page_width, item.geometry.page_height),
        source_text=item.raw_text,
        manual=item.source == "manual" or item.review_status == "confirmed",
        properties=properties,
    )


def apply_inspection_item_patches(
    items: list[InspectionItemV2],
    patches: Iterable[InspectionItemPatchV2],
) -> list[InspectionItemV2]:
    by_id = {item.id: item.model_copy(deep=True) for item in items}
    for patch in patches:
        if patch.id not in by_id:
            raise KeyError(patch.id)
        updates = patch.model_dump(exclude={"id"}, exclude_none=True)
        current = by_id[patch.id]
        payload = current.model_dump(mode="json")
        payload.update(updates)
        updated = InspectionItemV2.model_validate(payload)
        updated.source = "manual"
        by_id[patch.id] = updated
    return [by_id[item.id] for item in items]


def inspection_kind(hit: GdtDimensionHit) -> str:
    if hit.annotation_type == "note" or hit.category in {"process_note", "inspection_note", "datum_note", "note"}:
        return "technical_requirement"
    if hit.category == "surface_roughness" or hit.annotation_type == "surface_roughness":
        return "surface_roughness"
    if hit.gdt_symbol or hit.annotation_type == "geometric_tolerance":
        return "gdt"
    return "dimension"


def tolerance_from_hit(hit: GdtDimensionHit) -> InspectionToleranceV2:
    properties = hit.properties or {}
    if properties.get("general_tolerance_source"):
        return InspectionToleranceV2(
            type="general",
            upper=hit.upper,
            lower=hit.lower,
            inherited=True,
            source=str(properties["general_tolerance_source"]),
        )
    fit_class = properties.get("fit_class") or properties.get("shaft_tolerance_grade") or properties.get("hole_tolerance_grade")
    if fit_class or "fit" in (hit.annotation_type or hit.category):
        return InspectionToleranceV2(type="fit", upper=hit.upper, lower=hit.lower, fit_class=str(fit_class or ""))
    if hit.upper is not None or hit.lower is not None:
        tolerance_type = "symmetric" if properties.get("symmetric") or deviations_are_symmetric(hit.upper, hit.lower) else "asymmetric"
        if properties.get("limit_upper") is not None or properties.get("limit_lower") is not None:
            tolerance_type = "limits"
        return InspectionToleranceV2(type=tolerance_type, upper=hit.upper, lower=hit.lower)
    if hit.category == "basic" or hit.annotation_type == "basic":
        return InspectionToleranceV2(type="basic")
    if hit.category == "reference" or hit.annotation_type == "reference":
        return InspectionToleranceV2(type="reference")
    return InspectionToleranceV2()


def deviations_are_symmetric(upper: str | None, lower: str | None) -> bool:
    try:
        return upper is not None and lower is not None and abs(float(upper)) == abs(float(lower))
    except (TypeError, ValueError):
        return False


def gdt_from_hit(hit: GdtDimensionHit) -> InspectionGdtV2:
    raw_datums = hit.datums or ""
    datum_tokens = re.findall(r"[A-Z](?:\([ML]\)|[ML])?", raw_datums.upper())
    references = []
    for token in datum_tokens:
        references.append(
            InspectionDatumReferenceV2(
                datum=token[0],
                modifier=token[1:] or None,
            )
        )
    modifiers = [value for value in re.split(r"[\s,;/]+", hit.modifier or "") if value]
    return InspectionGdtV2(
        characteristic=hit.gdt_symbol,
        tolerance_value=hit.nominal,
        zone_shape="diameter" if (hit.properties or {}).get("gdt_diameter_zone") else None,
        modifiers=modifiers,
        datum_references=references,
    )


def roughness_from_hit(hit: GdtDimensionHit) -> InspectionSurfaceRoughnessV2:
    properties = hit.properties or {}
    return InspectionSurfaceRoughnessV2(
        parameter=str(properties.get("roughness_parameter") or "Ra"),
        value=hit.nominal,
        unit=str(properties.get("roughness_unit") or hit.unit or "µm"),
    )


def parsed_hit_is_complete(hit: GdtDimensionHit, kind: str) -> bool:
    if kind == "technical_requirement":
        return bool((hit.text or hit.source_text).strip())
    if kind == "surface_roughness":
        return bool(hit.nominal)
    if kind == "gdt":
        return bool(hit.gdt_symbol and hit.nominal)
    return bool(hit.nominal)


def source_from_hit(hit: GdtDimensionHit) -> str:
    raw = str((hit.properties or {}).get("source") or ("manual" if hit.manual else "legacy"))
    return raw if raw in {"model", "legacy", "manual", "hybrid"} else "legacy"


def model_versions_from_hit(hit: GdtDimensionHit) -> dict[str, str]:
    properties = hit.properties or {}
    versions = properties.get("model_versions")
    if isinstance(versions, dict):
        return {str(key): str(value) for key, value in versions.items()}
    model_version = properties.get("model_version")
    return {"recognition": str(model_version)} if model_version else {}


def legacy_category(item: InspectionItemV2) -> str:
    if item.kind == "surface_roughness":
        return "surface_roughness"
    if item.kind == "technical_requirement":
        return item.subtype if item.subtype in {"process_note", "inspection_note", "datum_note"} else "note"
    return item.subtype or item.kind


def legacy_annotation_type(item: InspectionItemV2) -> str:
    if item.kind == "technical_requirement":
        return "note"
    if item.kind == "gdt":
        return "geometric_tolerance"
    if item.kind == "surface_roughness":
        return "surface_roughness"
    return item.subtype


def infer_page_size(bbox: list[float]) -> tuple[int, int]:
    if len(bbox) != 4:
        return 1, 1
    return max(1, int(max(bbox[0], bbox[2], 1))), max(1, int(max(bbox[1], bbox[3], 1)))


def bbox_to_polygon(bbox: list[float]) -> list[list[float]]:
    if len(bbox) != 4:
        return []
    x1, y1, x2, y2 = bbox
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def normalize_bbox(bbox: list[float], width: int, height: int) -> list[float]:
    if len(bbox) != 4:
        return []
    return [clamp01(bbox[0] / width), clamp01(bbox[1] / height), clamp01(bbox[2] / width), clamp01(bbox[3] / height)]


def denormalize_bbox(bbox: list[float], width: int, height: int) -> list[float]:
    if len(bbox) != 4:
        return []
    return [round(bbox[0] * width, 2), round(bbox[1] * height, 2), round(bbox[2] * width, 2), round(bbox[3] * height, 2)]


def normalize_polygon(points: object, width: int, height: int) -> list[list[float]]:
    if not isinstance(points, (list, tuple)):
        return []
    normalized = []
    for point in points:
        if isinstance(point, (list, tuple)) and len(point) >= 2:
            normalized.append([clamp01(float(point[0]) / width), clamp01(float(point[1]) / height)])
    return normalized


def denormalize_polygon(points: list[list[float]], width: int, height: int) -> list[list[float]]:
    return [[round(point[0] * width, 2), round(point[1] * height, 2)] for point in points if len(point) >= 2]


def normalize_point(point: object, width: int, height: int) -> list[float] | None:
    if not isinstance(point, (list, tuple)) or len(point) < 2:
        return None
    return [clamp01(float(point[0]) / width), clamp01(float(point[1]) / height)]


def denormalize_point(point: list[float] | None, width: int, height: int) -> list[float] | None:
    if point is None or len(point) < 2:
        return None
    return [round(point[0] * width, 2), round(point[1] * height, 2)]


def as_probability(value: object) -> float | None:
    try:
        return clamp01(float(value)) if value is not None else None
    except (TypeError, ValueError):
        return None


def clamp01(value: float) -> float:
    return round(max(0.0, min(1.0, float(value))), 6)