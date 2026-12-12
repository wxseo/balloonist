from __future__ import annotations

from math import isfinite
import re
import unicodedata
from uuid import uuid4

from app.models import Characteristic, GdtDimensionHit


NUMBER = r"\d+(?:\.\d+)?"
FIT_RE = re.compile(rf"(?P<nominal>{NUMBER})(?P<fit>[A-Za-z]{{1,2}}\d{{1,2}})$")
PLUS_MINUS_RE = re.compile(rf"±(?P<value>{NUMBER})")
ASYMMETRIC_RE = re.compile(
    rf"(?P<upper>[+-]{NUMBER})(?:[/\\](?P<lower_slash>[+-]?{NUMBER})|(?P<lower_inline>[+-]{NUMBER}))"
)
NOMINAL_RE = re.compile(NUMBER)
NOTE_SUBTYPES = {"process_note", "inspection_note", "datum_note", "other"}
NOTE_HEADING_RE = re.compile(r"(?:NOTES?|GENERAL\s+NOTES?|技术要求|备注|说明)\s*[:：]?", re.IGNORECASE)


def normalize_characteristic_text(text: str) -> str:
    normalized = str(text or "").strip()
    normalized = normalized.replace("Ø", "⌀").replace("Φ", "⌀").replace("φ", "⌀")
    normalized = normalized.replace("，", ".").replace(",", ".")
    normalized = normalized.replace("＋", "+").replace("－", "-").replace("−", "-")
    normalized = normalized.replace("／", "/").replace("﹨", "\\")
    return "".join(normalized.split())


def normalize_note_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", str(text or "")).strip()
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.splitlines()]
    return "\n".join(line for line in lines if line)


def note_subtype_from_text(text: str) -> str:
    upper = normalize_note_text(text).upper()
    if any(token in upper for token in ("INSPECT", "VERIFY", "CHECK", "MEASURE", "检验", "检查", "测量", "检测")):
        return "inspection_note"
    if any(token in upper for token in ("DATUM", "REFERENCE", "基准")):
        return "datum_note"
    if any(
        token in upper
        for token in (
            "DEBURR",
            "BURR",
            "HEAT TREAT",
            "COAT",
            "PAINT",
            "PLATE",
            "WELD",
            "ASSEMB",
            "MATERIAL",
            "TOLERANCE",
            "去毛刺",
            "热处理",
            "涂层",
            "喷漆",
            "电镀",
            "焊接",
            "装配",
            "材料",
            "公差",
        )
    ):
        return "process_note"
    return "other"


def parse_note_characteristic(
    text: str,
    *,
    page: int,
    bbox: list[float],
    polygon: list[list[float]] | None = None,
    detector_confidence: float | None = None,
    ocr_confidence: float | None = None,
    model_version: str | None = None,
    source: str = "model",
    characteristic_id: str | None = None,
    review_threshold: float = 0.75,
    evidence: dict[str, object] | None = None,
) -> Characteristic | None:
    normalized = normalize_note_text(text)
    if not normalized or NOTE_HEADING_RE.fullmatch(normalized):
        return None
    subtype = note_subtype_from_text(normalized)
    confidence = fused_confidence(detector_confidence, ocr_confidence, parsed=True)
    return Characteristic(
        id=characteristic_id or uuid4().hex,
        page=page,
        type="note",
        subtype=subtype,
        raw_text=text,
        normalized_text=normalized,
        bbox=[float(value) for value in bbox],
        polygon=polygon or bbox_to_polygon(bbox),
        detector_confidence=detector_confidence,
        ocr_confidence=ocr_confidence,
        confidence=confidence,
        model_version=model_version,
        source=source,
        evidence=dict(evidence or {}),
    )


def parse_characteristic_text(
    text: str,
    *,
    page: int,
    bbox: list[float],
    polygon: list[list[float]] | None = None,
    orientation: float = 0.0,
    detector_confidence: float | None = None,
    ocr_confidence: float | None = None,
    model_version: str | None = None,
    source: str = "model",
    characteristic_id: str | None = None,
    review_threshold: float = 0.75,
) -> Characteristic | None:
    normalized = normalize_characteristic_text(text)
    if not normalized:
        return None

    subtype = "linear"
    value_text = normalized
    if normalized.startswith("⌀"):
        subtype = "diameter"
        value_text = normalized[1:]
    elif normalized[:1].upper() == "R" and len(normalized) > 1:
        subtype = "radius"
        value_text = normalized[1:]

    fit_match = FIT_RE.search(value_text)
    plus_minus = PLUS_MINUS_RE.search(value_text)
    asymmetric = ASYMMETRIC_RE.search(value_text)
    if fit_match:
        subtype = "fit"
    elif plus_minus or asymmetric:
        subtype = "tolerance"

    nominal_match = NOMINAL_RE.search(value_text)
    if nominal_match is None:
        return None

    upper = lower = None
    evidence: dict[str, object] = {"base_subtype": subtype}
    if plus_minus:
        magnitude = plus_minus.group("value")
        upper, lower = f"+{magnitude}", f"-{magnitude}"
    elif asymmetric:
        upper = asymmetric.group("upper")
        lower = asymmetric.group("lower_slash") or asymmetric.group("lower_inline")
        if lower and not lower.startswith(("+", "-")) and float(lower) != 0:
            lower = f"+{lower}"
    if fit_match:
        evidence["fit_class"] = fit_match.group("fit")

    confidence = fused_confidence(detector_confidence, ocr_confidence, parsed=True)
    resolved_polygon = polygon or bbox_to_polygon(bbox)
    return Characteristic(
        id=characteristic_id or uuid4().hex,
        page=page,
        subtype=subtype,
        raw_text=text,
        normalized_text=normalized,
        nominal=nominal_match.group(0),
        upper=upper,
        lower=lower,
        bbox=[float(value) for value in bbox],
        polygon=[[float(x), float(y)] for x, y in resolved_polygon],
        orientation=float(orientation),
        detector_confidence=detector_confidence,
        ocr_confidence=ocr_confidence,
        confidence=confidence,
        model_version=model_version,
        source=source,
        evidence=evidence,
    )


def fused_confidence(
    detector_confidence: float | None,
    ocr_confidence: float | None,
    *,
    parsed: bool,
) -> float | None:
    scores: list[tuple[float, float]] = []
    if detector_confidence is not None:
        scores.append((float(detector_confidence), 0.45))
    if ocr_confidence is not None:
        scores.append((float(ocr_confidence), 0.45))
    if scores:
        scores.append((1.0 if parsed else 0.0, 0.10))
    if not scores:
        return None
    return round(sum(score * weight for score, weight in scores), 4)


def bbox_to_polygon(bbox: list[float]) -> list[list[float]]:
    if len(bbox) != 4:
        return []
    x1, y1, x2, y2 = [float(value) for value in bbox]
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def polygon_to_bbox(polygon: list[list[float]]) -> list[float]:
    if len(polygon) < 3:
        return []
    xs = [float(point[0]) for point in polygon]
    ys = [float(point[1]) for point in polygon]
    return [min(xs), min(ys), max(xs), max(ys)]


def _optional_confidence(value: object) -> float | None:
    if not isinstance(value, (int, float, str)):
        return None
    try:
        confidence = float(value)
    except (ValueError, OverflowError):
        return None
    return confidence if isfinite(confidence) else None


def characteristic_from_gdt(hit: GdtDimensionHit, *, index: int = 0) -> Characteristic:
    item_type = "note" if is_note_hit(hit) else "dimension"
    subtype = subtype_from_gdt(hit)
    source = "manual" if hit.manual else "legacy"
    characteristic_id = str(hit.properties.get("characteristic_id") or f"legacy-{hit.page}-{hit.bubble_number or index}")
    status = (
        hit.properties.get("review_status")
        if hit.properties.get("review_status") in ("confirmed", "rejected")
        else ("confirmed" if hit.manual else None)
    )
    polygon = hit.properties.get("polygon")
    if not isinstance(polygon, list) or len(polygon) != 4:
        polygon = bbox_to_polygon(hit.bbox)
    model_version = hit.properties.get("model_version")
    if model_version:
        source = "manual" if hit.manual else "model"
    return Characteristic(
        id=characteristic_id,
        bubble_number=hit.bubble_number,
        page=hit.page,
        type=item_type,
        subtype=subtype,
        raw_text=hit.source_text or hit.text,
        normalized_text=normalize_note_text(hit.text) if item_type == "note" else normalize_characteristic_text(hit.text),
        nominal=None if item_type == "note" else hit.nominal,
        upper=None if item_type == "note" else hit.upper,
        lower=None if item_type == "note" else hit.lower,
        unit=None if item_type == "note" else hit.unit,
        bbox=[float(value) for value in hit.bbox],
        polygon=polygon,
        orientation=float(hit.angle or 0.0),
        detector_confidence=_optional_confidence(hit.properties.get("detector_confidence")),
        ocr_confidence=_optional_confidence(hit.properties.get("ocr_confidence")),
        confidence=_optional_confidence(hit.properties.get("confidence")),
        model_version=str(model_version) if model_version else None,
        source=source,
        review_status=status,
        evidence={"legacy_category": hit.category, "legacy_properties": hit.properties},
    )


def characteristics_from_gdt(hits: list[GdtDimensionHit]) -> list[Characteristic]:
    return [
        characteristic_from_gdt(hit, index=index)
        for index, hit in enumerate(hits, start=1)
        if is_core_gdt_hit(hit)
    ]


def characteristic_to_gdt(item: Characteristic, *, index: int = 0) -> GdtDimensionHit:
    properties = dict(item.evidence.get("legacy_properties") or {})
    properties.update(
        {
            "characteristic_id": item.id,
            "normalized_text": item.normalized_text,
            "review_status": item.review_status,
            "confidence": item.confidence,
            "detector_confidence": item.detector_confidence,
            "ocr_confidence": item.ocr_confidence,
            "model_version": item.model_version,
            "source": item.source,
            "polygon": item.polygon,
        }
    )
    for key in (
        "detector_label",
        "parent_detector_polygon",
        "ocr_lines",
        "note_group_index",
        "parser_error",
        "crop_polygon",
        "ocr_variant",
        "ocr_attempts",
        "structure_candidate",
        "native_text_candidate",
        "native_visual_conflict",
        "ocr_text_plausible",
        "text_source",
    ):
        if key in item.evidence:
            properties[key] = item.evidence[key]
    special_hit = item.evidence.get("special_hit")
    if isinstance(special_hit, dict):
        hit = GdtDimensionHit.model_validate(special_hit)
        hit.bubble_number = item.bubble_number or index
        hit.page = item.page
        hit.text = item.normalized_text or item.raw_text
        hit.nominal = item.nominal
        hit.upper = item.upper
        hit.lower = item.lower
        hit.unit = item.unit
        hit.angle = item.orientation
        hit.bbox = item.bbox or polygon_to_bbox(item.polygon)
        hit.source_text = item.raw_text
        hit.manual = item.source == "manual"
        hit.properties.update(properties)
        return hit
    if item.type == "note":
        category = item.subtype if item.subtype in NOTE_SUBTYPES else "other"
        return GdtDimensionHit(
            bubble_number=item.bubble_number or index,
            page=item.page,
            text=item.raw_text or item.normalized_text,
            category=category,
            annotation_type="note",
            nominal=item.raw_text or item.normalized_text,
            angle=item.orientation,
            bbox=item.bbox or polygon_to_bbox(item.polygon),
            source_text=item.raw_text,
            manual=item.source == "manual",
            properties=properties,
        )
    if item.subtype == "fit" and item.evidence.get("fit_class"):
        properties["fit_type"] = item.evidence["fit_class"]
    category = item.subtype
    annotation_type = item.subtype
    if item.subtype == "tolerance":
        base_subtype = str(item.evidence.get("base_subtype") or "linear")
        if base_subtype not in {"linear", "diameter", "radius"}:
            base_subtype = "linear"
        category = f"{base_subtype}_tolerance"
        annotation_type = base_subtype
    return GdtDimensionHit(
        bubble_number=item.bubble_number or index,
        page=item.page,
        text=item.normalized_text or item.raw_text,
        category=category,
        annotation_type=annotation_type,
        nominal=item.nominal,
        upper=item.upper,
        lower=item.lower,
        unit=item.unit,
        angle=item.orientation,
        bbox=item.bbox or polygon_to_bbox(item.polygon),
        source_text=item.raw_text,
        manual=item.source == "manual",
        properties=properties,
    )


def gdt_from_characteristics(items: list[Characteristic]) -> list[GdtDimensionHit]:
    return [characteristic_to_gdt(item, index=index) for index, item in enumerate(items, start=1)]


def subtype_from_gdt(hit: GdtDimensionHit) -> str:
    category = str(hit.category or hit.annotation_type or "").lower()
    if is_note_hit(hit):
        return category if category in NOTE_SUBTYPES else "other"
    if "diameter" in category:
        return "diameter"
    if "radius" in category:
        return "radius"
    if "fit" in category or hit.properties.get("fit_type"):
        return "fit"
    if "tolerance" in category or hit.upper is not None or hit.lower is not None:
        return "tolerance"
    return "linear"


def is_core_gdt_hit(hit: GdtDimensionHit) -> bool:
    category = str(hit.category or hit.annotation_type or "").lower()
    if is_note_hit(hit):
        return True
    if "geometric" in category:
        return False
    return category == "tolerance" or any(
        token in category for token in ("linear", "diameter", "radius", "fit")
    )


def is_note_hit(hit: GdtDimensionHit) -> bool:
    category = str(hit.category or "").lower()
    annotation_type = str(hit.annotation_type or "").lower()
    return annotation_type == "note" or category in NOTE_SUBTYPES
