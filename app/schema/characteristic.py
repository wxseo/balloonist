"""Standard Characteristic JSON Schema (Spec Section 5.1) + crop snapshot generator.

Serves as the single source of truth shared across canvas rendering, HITL review
queue, and Excel export.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import math
from pathlib import Path
import re
from typing import Any, Literal
from uuid import uuid4

from PIL import Image
from pydantic import BaseModel, Field

from app.config import OUTPUT_DIR, QUALITY_GATE_GREEN_THRESHOLD, QUALITY_GATE_YELLOW_THRESHOLD
from app.models import GdtDimensionHit
from app.rules.confidence import CALIBRATION_VERSION, compute_quality_gate
from app.rules.iso2768 import GeneralToleranceSpec, parse_iso2768_standard
from app.rules.parser import parse_engineering_text
from app.rules.validator import (
    compute_page_median_nominal,
    expand_quantity_sub_balloons,
    filter_non_inspection_items,
    validate_single_characteristic,
)


DECIMAL_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])(\d+(?:[.,]\d+)?|[.,]\d+)")


def _decimal_str_and_places(raw_value: str | None, fallback_float: float | None = None) -> tuple[str | None, int | None]:
    """Preserve exact decimal string representation (including trailing zeros like '20.00')."""
    if raw_value is not None:
        cleaned = str(raw_value).strip().replace(",", ".")
        if cleaned.startswith("+"):
            cleaned = cleaned[1:]
        try:
            Decimal(cleaned)
            decimals = len(cleaned.split(".", 1)[1]) if "." in cleaned else 0
            return cleaned, decimals
        except InvalidOperation:
            pass
    if fallback_float is not None:
        try:
            d = Decimal(str(fallback_float)).normalize()
            text = format(d, "f")
            decimals = len(text.split(".", 1)[1]) if "." in text else 0
            return text, decimals
        except InvalidOperation:
            pass
    return None, None


def _extract_raw_nominal_token(raw_text: str, nominal_float: float | None) -> str | None:
    """Find the exact nominal substring in raw_text matching nominal_float to preserve trailing zeros."""
    if not raw_text or nominal_float is None:
        return None
    # Strip optional leading count like "4X " so we don't match the quantity instead of the nominal
    stripped = re.sub(r"^\s*\d{1,2}\s*[xX×]\s*", "", raw_text.strip())
    for match in DECIMAL_TOKEN_RE.finditer(stripped):
        tok = match.group(1).replace(",", ".")
        try:
            if abs(float(tok) - nominal_float) <= 1e-6:
                return tok
        except ValueError:
            continue
    return None


def _exact_decimal_limit(nominal_str: str | None, tol_str: str | None, fallback_float: float | None = None) -> str | None:
    """Compute exact nominal + tolerance using Decimal without binary float drift."""
    if nominal_str is not None and tol_str is not None:
        try:
            d_nom = Decimal(nominal_str)
            d_tol = Decimal(tol_str)
            res = d_nom + d_tol
            places = max(
                len(nominal_str.split(".", 1)[1]) if "." in nominal_str else 0,
                len(tol_str.split(".", 1)[1]) if "." in tol_str else 0,
            )
            return f"{res:.{places}f}" if places > 0 else str(res)
        except InvalidOperation:
            pass
    if fallback_float is not None:
        try:
            return format(Decimal(str(round(fallback_float, 6))).normalize(), "f")
        except InvalidOperation:
            pass
    return None


class ParsedCharacteristic(BaseModel):
    quantity: int = 1
    symbol: str | None = None
    nominal: float | None = None
    nominal_str: str | None = None
    decimals: int | None = None
    tolerance_type: str = "none"
    upper_tol: float | None = None
    lower_tol: float | None = None
    upper_tol_str: str | None = None
    lower_tol_str: str | None = None
    upper_limit: float | None = None
    lower_limit: float | None = None
    upper_limit_str: str | None = None
    lower_limit_str: str | None = None
    fit_code: str | None = None
    general_tol_applied: bool = False
    unit: str = "mm"
    gdt_frame: dict[str, Any] | None = None


class CharacteristicGeometry(BaseModel):
    bbox: list[float] = Field(default_factory=list)
    obb_polygon: list[list[float]] = Field(default_factory=list)
    rotation_deg: float = 0.0
    balloon_anchor: list[float] = Field(default_factory=list)
    crop_image_ref: str | None = None
    zone: str | None = None


class QualityGateModel(BaseModel):
    ocr_score: float = 1.0
    syntax_score: float = 1.0
    rule_check_passed: bool = True
    combined_confidence: float = 1.0
    gate_status: Literal["green", "yellow", "red"] = "green"
    validation_warnings: list[str] = Field(default_factory=list)
    calibration_version: str = CALIBRATION_VERSION


class ReviewStateModel(BaseModel):
    status: Literal["auto_accepted", "needs_review", "confirmed", "rejected"] = "auto_accepted"
    edited_by_user: bool = False
    revision_diff_tag: Literal["unchanged", "added", "modified", "deleted"] = "unchanged"


class StandardCharacteristic(BaseModel):
    characteristic_id: str = Field(default_factory=lambda: str(uuid4()))
    balloon_number: str
    sub_balloon: str | None = None
    page_index: int = 0
    source_route: str = "raster_ocr"
    category: str = "linear"
    is_reference: bool = False
    is_basic: bool = False
    raw_text: str = ""
    parsed: ParsedCharacteristic = Field(default_factory=ParsedCharacteristic)
    geometry: CharacteristicGeometry = Field(default_factory=CharacteristicGeometry)
    quality_gate: QualityGateModel = Field(default_factory=QualityGateModel)
    review_state: ReviewStateModel = Field(default_factory=ReviewStateModel)


def save_characteristic_crop(
    page_image_path: Path | None,
    bbox: list[float],
    *,
    job_id: str,
    page_index: int,
    balloon_number: str,
    margin_px: int = 24,
) -> str | None:
    """Save a high-res context crop around the characteristic for HITL review & Excel embedding."""
    if page_image_path is None or not page_image_path.is_file() or len(bbox) != 4:
        return None
    try:
        with Image.open(page_image_path) as image:
            w, h = image.size
            x1 = max(0, int(math.floor(min(bbox[0], bbox[2]))) - margin_px)
            y1 = max(0, int(math.floor(min(bbox[1], bbox[3]))) - margin_px)
            x2 = min(w, int(math.ceil(max(bbox[0], bbox[2]))) + margin_px)
            y2 = min(h, int(math.ceil(max(bbox[1], bbox[3]))) + margin_px)
            if x2 - x1 < 4 or y2 - y1 < 4:
                return None
            crop = image.crop((x1, y1, x2, y2))
            crops_dir = OUTPUT_DIR / job_id / "crops"
            crops_dir.mkdir(parents=True, exist_ok=True)
            safe_balloon = "".join(ch for ch in str(balloon_number) if ch.isalnum() or ch in {"_", "-", "."}) or "0"
            filename = f"page{page_index}_char{safe_balloon}.png"
            crop.save(crops_dir / filename)
            return f"crops/{filename}"
    except Exception:
        return None


def _obb_from_bbox(bbox: list[float]) -> list[list[float]]:
    if len(bbox) != 4:
        return []
    x1, y1, x2, y2 = [round(float(v), 2) for v in bbox]
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def _default_balloon_anchor(bbox: list[float]) -> list[float]:
    if len(bbox) != 4:
        return []
    return [round(float(bbox[2]) + 18.0, 2), round(max(0.0, float(bbox[1]) - 10.0), 2)]


def detect_general_tolerance_from_texts(texts: list[str]) -> GeneralToleranceSpec | None:
    for text in texts:
        spec = parse_iso2768_standard(text)
        if spec is not None:
            return spec
    return None


def compute_drawing_zone(
    bbox: list[float],
    page_size: tuple[float, float] | None,
    frame_bbox: list[float] | None = None,
) -> str | None:
    """Compute ISO 5457 / ASME Y14.1 sheet reference zone (e.g. 'B3') for AS9102 Form 3."""
    if len(bbox) != 4:
        return None
    if frame_bbox and len(frame_bbox) == 4 and frame_bbox[2] > frame_bbox[0] and frame_bbox[3] > frame_bbox[1]:
        x0, y0, x1, y1 = [float(v) for v in frame_bbox]
    elif page_size and page_size[0] > 0 and page_size[1] > 0:
        x0, y0, x1, y1 = 0.0, 0.0, float(page_size[0]), float(page_size[1])
    else:
        return None

    cx = (float(bbox[0]) + float(bbox[2])) / 2.0
    cy = (float(bbox[1]) + float(bbox[3])) / 2.0
    rx = min(0.9999, max(0.0, (cx - x0) / max(1.0, x1 - x0)))
    ry = min(0.9999, max(0.0, (cy - y0) / max(1.0, y1 - y0)))

    # Standard A3/A4 landscape uses 4 rows (A-D) x 8 cols (1-8); portrait uses 6 rows x 4 cols
    width = x1 - x0
    height = y1 - y0
    if width >= height:
        rows = ("A", "B", "C", "D")
        cols = 8
    else:
        rows = ("A", "B", "C", "D", "E", "F")
        cols = 4
    row_letter = rows[min(len(rows) - 1, int(ry * len(rows)))]
    col_number = min(cols, int(rx * cols) + 1)
    return f"{row_letter}{col_number}"


def build_standard_characteristics(
    hits: list[GdtDimensionHit],
    *,
    job_id: str,
    page_images: dict[int, Path],
    page_sizes_by_page: dict[int, tuple[float, float]] | None = None,
    frame_bbox_by_page: dict[int, list[float]] | None = None,
    source_route_by_page: dict[int, str] | None = None,
    item_routes_by_text: dict[tuple[int, str], str] | None = None,
    item_basic_by_text: dict[tuple[int, str], bool] | None = None,
    general_tolerance_standard: str | None = None,
    all_page_texts: list[str] | None = None,
    exclude_reference: bool = False,
    exclude_basic: bool = False,
    expand_quantity: bool = False,
    green_threshold: float = QUALITY_GATE_GREEN_THRESHOLD,
    yellow_threshold: float = QUALITY_GATE_YELLOW_THRESHOLD,
) -> tuple[list[dict[str, Any]], list[GdtDimensionHit]]:
    """Build 5.1 StandardCharacteristic dicts and synchronize enriched fields back onto GdtDimensionHit."""
    gen_tol = parse_iso2768_standard(general_tolerance_standard)
    if gen_tol is None and all_page_texts:
        gen_tol = detect_general_tolerance_from_texts(all_page_texts)

    # First pass: parse all items and compute page median nominal for magnitude anomaly checks
    preliminary: list[dict[str, Any]] = []
    source_route_by_page = source_route_by_page or {}
    item_routes_by_text = item_routes_by_text or {}
    item_basic_by_text = item_basic_by_text or {}

    for hit in hits:
        raw_text = (hit.source_text or hit.text or "").strip()
        props = dict(hit.properties or {})
        page_idx = max(0, int(hit.page) - 1)
        route = (
            str(props.get("source_route") or "")
            or item_routes_by_text.get((hit.page, raw_text))
            or ("manual" if hit.manual else source_route_by_page.get(hit.page, "raster_ocr"))
        )
        is_basic_box = bool(
            props.get("is_basic")
            or item_basic_by_text.get((hit.page, raw_text), False)
            or hit.category in {"basic", "basic_dimension", "basic_linear", "basic_angle"}
        )

        parsed_spec = parse_engineering_text(
            raw_text or hit.text,
            is_basic_box=is_basic_box,
            general_tolerance=gen_tol,
            default_unit=hit.unit or "mm",
        )
        # Respect explicit parsed fields from upstream extractors if parser didn't find them
        if parsed_spec.nominal is None and hit.nominal is not None:
            try:
                parsed_spec.nominal = float(str(hit.nominal).replace(",", "."))
            except ValueError:
                pass
        if parsed_spec.upper_tol is None and hit.upper is not None:
            try:
                parsed_spec.upper_tol = float(str(hit.upper).replace(",", "."))
            except ValueError:
                pass
        if parsed_spec.lower_tol is None and hit.lower is not None:
            try:
                parsed_spec.lower_tol = float(str(hit.lower).replace(",", "."))
            except ValueError:
                pass
        if parsed_spec.nominal is not None:
            if parsed_spec.upper_tol is not None and parsed_spec.upper_limit is None:
                parsed_spec.upper_limit = round(parsed_spec.nominal + parsed_spec.upper_tol, 6)
            if parsed_spec.lower_tol is not None and parsed_spec.lower_limit is None:
                parsed_spec.lower_limit = round(parsed_spec.nominal + parsed_spec.lower_tol, 6)
        if hit.quantity and hit.quantity > parsed_spec.quantity:
            parsed_spec.quantity = int(hit.quantity)

        preliminary.append(
            {
                "hit": hit,
                "raw_text": raw_text,
                "page_index": page_idx,
                "route": route,
                "parsed_spec": parsed_spec,
                "category": parsed_spec.category if parsed_spec.category != "note" else (hit.category or "note"),
                "parsed": {"nominal": parsed_spec.nominal},
            }
        )

    # Page median nominal for missing-decimal outlier checks
    by_page_prelim: dict[int, list[dict[str, Any]]] = {}
    for entry in preliminary:
        by_page_prelim.setdefault(entry["page_index"], []).append(entry)
    median_by_page = {p: compute_page_median_nominal(entries) for p, entries in by_page_prelim.items()}

    standard_dicts: list[dict[str, Any]] = []
    retained_hits: list[GdtDimensionHit] = []

    for entry in preliminary:
        hit: GdtDimensionHit = entry["hit"]
        parsed_spec = entry["parsed_spec"]
        page_idx = entry["page_index"]
        route = entry["route"]
        raw_text = entry["raw_text"]
        props = dict(hit.properties or {})

        if exclude_reference and parsed_spec.is_reference:
            continue
        if exclude_basic and parsed_spec.is_basic:
            continue

        val_outcome = validate_single_characteristic(
            raw_text,
            nominal=parsed_spec.nominal,
            upper_tol=parsed_spec.upper_tol,
            lower_tol=parsed_spec.lower_tol,
            upper_limit=parsed_spec.upper_limit,
            lower_limit=parsed_spec.lower_limit,
            category=parsed_spec.category,
            page_median_nominal=median_by_page.get(page_idx),
        )

        ocr_conf = props.get("ocr_confidence")
        if ocr_conf is None:
            ocr_conf = props.get("confidence")
        gate = compute_quality_gate(
            source_route=route,
            ocr_score=float(ocr_conf) if ocr_conf is not None else None,
            syntax_score=parsed_spec.syntax_score,
            rule_check_passed=val_outcome.passed,
            validation_warnings=val_outcome.warnings,
            vlm_only=bool(props.get("vlm_only")) or route.startswith("vlm_"),
            char_corrected=bool(props.get("char_corrected") or props.get("dictionary_corrected")),
            green_threshold=green_threshold,
            yellow_threshold=yellow_threshold,
        )

        char_id = str(props.get("characteristic_id") or uuid4())
        balloon_str = str(hit.bubble_number)
        crop_ref = props.get("crop_image_ref") or save_characteristic_crop(
            page_images.get(hit.page),
            hit.bbox,
            job_id=job_id,
            page_index=page_idx,
            balloon_number=balloon_str,
        )

        edited = bool(hit.manual or props.get("edited_by_user"))
        review_status_raw = props.get("review_status")
        if review_status_raw in {"confirmed", "rejected"}:
            review_status = review_status_raw
        elif edited:
            review_status = "confirmed"
        elif gate.gate_status == "green":
            review_status = "auto_accepted"
        else:
            review_status = "needs_review"

        obb = props.get("polygon") if isinstance(props.get("polygon"), list) and len(props["polygon"]) == 4 else _obb_from_bbox(hit.bbox)
        anchor = props.get("balloon_anchor") if isinstance(props.get("balloon_anchor"), list) and len(props["balloon_anchor"]) == 2 else _default_balloon_anchor(hit.bbox)

        raw_nom_tok = _extract_raw_nominal_token(raw_text or hit.text, parsed_spec.nominal) or (
            str(hit.nominal) if hit.nominal is not None else None
        )
        nominal_str, decimals = _decimal_str_and_places(raw_nom_tok, parsed_spec.nominal)
        upper_tol_str, _ = _decimal_str_and_places(hit.upper if parsed_spec.upper_tol is not None else None, parsed_spec.upper_tol)
        lower_tol_str, _ = _decimal_str_and_places(hit.lower if parsed_spec.lower_tol is not None else None, parsed_spec.lower_tol)
        upper_limit_str = _exact_decimal_limit(nominal_str, upper_tol_str, parsed_spec.upper_limit)
        lower_limit_str = _exact_decimal_limit(nominal_str, lower_tol_str, parsed_spec.lower_limit)

        zone = str(props.get("zone")) if props.get("zone") else compute_drawing_zone(
            hit.bbox,
            (page_sizes_by_page or {}).get(hit.page),
            (frame_bbox_by_page or {}).get(hit.page),
        )

        std = StandardCharacteristic(
            characteristic_id=char_id,
            balloon_number=balloon_str,
            sub_balloon=f"{balloon_str}.1" if (expand_quantity and parsed_spec.quantity > 1) else None,
            page_index=page_idx,
            source_route=route,
            category=parsed_spec.category,
            is_reference=parsed_spec.is_reference,
            is_basic=parsed_spec.is_basic,
            raw_text=raw_text or hit.text,
            parsed=ParsedCharacteristic(
                quantity=parsed_spec.quantity,
                symbol=parsed_spec.symbol,
                nominal=parsed_spec.nominal,
                nominal_str=nominal_str,
                decimals=decimals,
                tolerance_type=parsed_spec.tolerance_type,
                upper_tol=parsed_spec.upper_tol,
                lower_tol=parsed_spec.lower_tol,
                upper_tol_str=upper_tol_str,
                lower_tol_str=lower_tol_str,
                upper_limit=parsed_spec.upper_limit,
                lower_limit=parsed_spec.lower_limit,
                upper_limit_str=upper_limit_str,
                lower_limit_str=lower_limit_str,
                fit_code=parsed_spec.fit_code,
                general_tol_applied=parsed_spec.general_tol_applied,
                unit=parsed_spec.unit,
                gdt_frame=parsed_spec.gdt_frame,
            ),
            geometry=CharacteristicGeometry(
                bbox=[round(float(v), 2) for v in hit.bbox] if len(hit.bbox) == 4 else [],
                obb_polygon=obb,
                rotation_deg=float(hit.angle or props.get("orientation") or 0.0),
                balloon_anchor=anchor,
                crop_image_ref=crop_ref,
                zone=zone,
            ),
            quality_gate=QualityGateModel(
                ocr_score=gate.ocr_score,
                syntax_score=gate.syntax_score,
                rule_check_passed=gate.rule_check_passed,
                combined_confidence=gate.combined_confidence,
                gate_status=gate.gate_status,  # type: ignore[arg-type]
                validation_warnings=gate.validation_warnings,
                calibration_version=gate.calibration_version,
            ),
            review_state=ReviewStateModel(
                status=review_status,  # type: ignore[arg-type]
                edited_by_user=edited,
                revision_diff_tag=str(props.get("revision_diff_tag") or "unchanged"),  # type: ignore[arg-type]
            ),
        )
        std_dict = std.model_dump(mode="json")
        standard_dicts.append(std_dict)

        # Synchronize enriched deterministic fields back onto GdtDimensionHit for unified display/export
        updated_hit = hit.model_copy(deep=True)
        if updated_hit.upper is None and parsed_spec.upper_tol is not None:
            updated_hit.upper = str(parsed_spec.upper_tol)
        if updated_hit.lower is None and parsed_spec.lower_tol is not None:
            updated_hit.lower = str(parsed_spec.lower_tol)
        if updated_hit.quantity is None and parsed_spec.quantity > 1:
            updated_hit.quantity = parsed_spec.quantity
        updated_hit.properties.update(
            {
                "characteristic_id": char_id,
                "source_route": route,
                "is_reference": parsed_spec.is_reference,
                "is_basic": parsed_spec.is_basic,
                "fit_code": parsed_spec.fit_code,
                "general_tol_applied": parsed_spec.general_tol_applied,
                "general_tolerance_source": gen_tol.label if (gen_tol and parsed_spec.general_tol_applied) else None,
                "crop_image_ref": crop_ref,
                "zone": zone,
                "quality_gate": std_dict["quality_gate"],
                "review_state": std_dict["review_state"],
                "confidence": gate.combined_confidence,
                "ocr_confidence": gate.ocr_score,
            }
        )
        retained_hits.append(updated_hit)

    # Apply filter & optional quantity sub-balloon expansion
    standard_dicts = filter_non_inspection_items(
        standard_dicts,
        exclude_reference=exclude_reference,
        exclude_basic=exclude_basic,
    )
    standard_dicts = expand_quantity_sub_balloons(standard_dicts, expand_quantity=expand_quantity)

    # Renumber retained hits cleanly
    for idx, hit in enumerate(retained_hits, start=1):
        hit.bubble_number = idx

    return standard_dicts, retained_hits
