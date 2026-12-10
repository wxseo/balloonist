"""Phase 3.1: 3D MBD PMI Direct Reader for ISO 10303-21 STEP AP242 (.stp/.step) and QIF (.qif).

Parses semantic Product & Manufacturing Information (PMI) directly without OCR:
- STEP AP242: DIMENSIONAL_SIZE, DIMENSIONAL_LOCATION, PLUS_MINUS_TOLERANCE, LIMITS_AND_FITS,
  GEOMETRIC_TOLERANCE subtypes (FLATNESS, POSITION, PERPENDICULARITY, PARALLELISM, CONCENTRICITY,
  CIRCULARITY, CYLINDRICITY, RUNOUT, PROFILE, ANGULARITY, SYMMETRY, STRAIGHTNESS), DATUM_FEATURE.
- QIF 3.0 XML: Linear/Diameter/Radius/Angle/Position/Flatness/Perpendicularity/Roughness
  CharacteristicNominal elements with explicit PlusMinus / LimitsAndFits tolerances.

Renders a crisp interactive 2D PMI Inspection Sheet PNG so extracted 3D PMI characteristics
flow seamlessly through Layer 3 (ISO rules), Layer 4 (5.1 Schema & quality gate), canvas
ballooning, and AS9102 / PPAP Excel export.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any
import xml.etree.ElementTree as ET

import cv2
import numpy as np

from app.config import OUTPUT_DIR
from app.models import TextBox


STEP_ENTITY_RE = re.compile(r"#(\d+)\s*=\s*([A-Z0-9_]+)\s*\((.*?)\)\s*;", re.DOTALL)
STEP_GDT_SYMBOL_MAP: dict[str, str] = {
    "STRAIGHTNESS_TOLERANCE": "⏤",
    "FLATNESS_TOLERANCE": "⏥",
    "ROUNDNESS_TOLERANCE": "○",
    "CIRCULARITY_TOLERANCE": "○",
    "CYLINDRICITY_TOLERANCE": "⌭",
    "LINE_PROFILE_TOLERANCE": "⌒",
    "SURFACE_PROFILE_TOLERANCE": "⌓",
    "ANGULARITY_TOLERANCE": "∠",
    "PERPENDICULARITY_TOLERANCE": "⊥",
    "PARALLELISM_TOLERANCE": "∥",
    "POSITION_TOLERANCE": "⌖",
    "CONCENTRICITY_TOLERANCE": "◎",
    "SYMMETRY_TOLERANCE": "⌯",
    "CIRCULAR_RUNOUT_TOLERANCE": "↗",
    "TOTAL_RUNOUT_TOLERANCE": "⌰",
}


@dataclass
class PmiAnnotation:
    text: str
    category: str
    source_route: str
    entity_ref: str = ""


@dataclass
class PmiParseResult:
    page_image_path: Path
    width: int
    height: int
    text_boxes: list[TextBox] = field(default_factory=list)
    entity_routes: dict[int, str] = field(default_factory=dict)
    diagnostics: dict[str, Any] = field(default_factory=dict)


def _strip_step_quotes(token: str) -> str:
    return token.strip().strip("'\"")


def _extract_step_numbers(args: str) -> list[float]:
    return [float(m) for m in re.findall(r"(?<![#\w])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", args)]


def _extract_step_refs(args: str) -> list[str]:
    return re.findall(r"#\d+", args)


def _parse_step_ap242_pmi(path: Path) -> list[PmiAnnotation]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    entities: dict[str, tuple[str, str]] = {}
    for match in STEP_ENTITY_RE.finditer(raw):
        entities[f"#{match.group(1)}"] = (match.group(2).upper(), match.group(3).strip())

    # Index measures (LENGTH_MEASURE_WITH_UNIT, PLANE_ANGLE_MEASURE_WITH_UNIT, MEASURE_WITH_UNIT)
    measures: dict[str, tuple[float, str]] = {}
    for ref, (etype, args) in entities.items():
        if "MEASURE_WITH_UNIT" in etype or etype == "MEASURE_REPRESENTATION_ITEM":
            nums = _extract_step_numbers(args)
            if nums:
                unit = "°" if "ANGLE" in etype else "mm"
                measures[ref] = (nums[0], unit)

    # Index tolerance ranges: TOLERANCE_VALUE(#lower, #upper)
    tol_values: dict[str, tuple[float, float]] = {}
    for ref, (etype, args) in entities.items():
        if etype == "TOLERANCE_VALUE":
            refs = _extract_step_refs(args)
            if len(refs) >= 2 and refs[0] in measures and refs[1] in measures:
                tol_values[ref] = (measures[refs[0]][0], measures[refs[1]][0])
            else:
                nums = _extract_step_numbers(args)
                if len(nums) >= 2:
                    tol_values[ref] = (nums[0], nums[1])

    # Map dimension entity ref -> plus/minus or fit string
    dim_tolerances: dict[str, str] = {}
    for ref, (etype, args) in entities.items():
        if etype == "PLUS_MINUS_TOLERANCE":
            refs = _extract_step_refs(args)
            if len(refs) >= 2 and refs[0] in tol_values:
                low, high = tol_values[refs[0]]
                if abs(high + low) < 1e-6 and high > 0:
                    dim_tolerances[refs[1]] = f"±{high:g}"
                else:
                    low_str = f"{low:+g}" if low != 0 else "0"
                    dim_tolerances[refs[1]] = f"+{high:g}/{low_str}"
        elif etype == "LIMITS_AND_FITS":
            quoted = re.findall(r"'([^']+)'", args)
            fit_str = "".join(q for q in quoted if re.fullmatch(r"[A-Za-z]{1,2}\d{1,2}|[A-Za-z]{1,2}|\d{1,2}", q.strip()))
            for target_ref in _extract_step_refs(args):
                if fit_str:
                    dim_tolerances[target_ref] = fit_str

    # Collect Datum feature letters
    datums: dict[str, str] = {}
    for ref, (etype, args) in entities.items():
        if "DATUM" in etype:
            quoted = re.findall(r"'([^']+)'", args)
            for q in quoted:
                if re.fullmatch(r"[A-Z](?:-[A-Z])?", q.strip()):
                    datums[ref] = q.strip()
                    break

    annotations: list[PmiAnnotation] = []
    seen_texts: set[str] = set()

    for ref, (etype, args) in entities.items():
        # 1. Dimensional Size / Location
        if etype in {"DIMENSIONAL_SIZE", "DIMENSIONAL_LOCATION", "DIMENSIONAL_CHARACTERISTIC_REPRESENTATION"}:
            quoted = [_strip_step_quotes(q) for q in re.findall(r"'([^']*)'", args)]
            label = " ".join(q for q in quoted if q).lower()
            prefix = "⌀" if "diam" in label else ("R" if "rad" in label else "")
            val = None
            unit = "mm"
            for r in _extract_step_refs(args):
                if r in measures:
                    val, unit = measures[r]
                    break
            if val is None:
                nums = _extract_step_numbers(args)
                if nums:
                    val = nums[0]
            if val is not None:
                tol_suffix = f" {dim_tolerances[ref]}" if ref in dim_tolerances else ""
                unit_suffix = "°" if unit == "°" else ""
                text = f"{prefix}{val:g}{unit_suffix}{tol_suffix}".strip()
                if text not in seen_texts:
                    seen_texts.add(text)
                    annotations.append(
                        PmiAnnotation(
                            text=text,
                            category="diameter" if prefix == "⌀" else ("radius" if prefix == "R" else "linear"),
                            source_route="native_step_ap242_pmi",
                            entity_ref=ref,
                        )
                    )

        # 2. Geometric Tolerances (GD&T)
        elif etype in STEP_GDT_SYMBOL_MAP:
            sym = STEP_GDT_SYMBOL_MAP[etype]
            val = None
            for r in _extract_step_refs(args):
                if r in measures:
                    val = measures[r][0]
                    break
            if val is None:
                nums = _extract_step_numbers(args)
                if nums:
                    val = nums[0]
            datum_letters = [datums[r] for r in _extract_step_refs(args) if r in datums]
            if val is not None:
                datum_part = f" {' '.join(datum_letters)}" if datum_letters else ""
                text = f"{sym} {val:g}{datum_part}".strip()
                if text not in seen_texts:
                    seen_texts.add(text)
                    annotations.append(
                        PmiAnnotation(
                            text=text,
                            category="gdt",
                            source_route="native_step_ap242_pmi",
                            entity_ref=ref,
                        )
                    )

    return annotations


def _parse_qif_pmi(path: Path) -> list[PmiAnnotation]:
    tree = ET.parse(str(path))
    root = tree.getroot()
    annotations: list[PmiAnnotation] = []

    def local_name(tag: str) -> str:
        return tag.rsplit("}", 1)[-1] if "}" in tag else tag

    def child_text(elem: ET.Element, name: str) -> str | None:
        for child in elem.iter():
            if local_name(child.tag) == name and child.text and child.text.strip():
                return child.text.strip()
        return None

    for elem in root.iter():
        tag = local_name(elem.tag)
        if not tag.endswith("CharacteristicNominal"):
            continue
        target_val = child_text(elem, "TargetValue") or child_text(elem, "ToleranceValue")
        if not target_val:
            continue
        plus_tol = child_text(elem, "MaxValue") or child_text(elem, "PlusTolerance")
        minus_tol = child_text(elem, "MinValue") or child_text(elem, "MinusTolerance")
        fit_code = child_text(elem, "ToleranceClass")

        prefix = ""
        cat = "linear"
        if "Diameter" in tag:
            prefix, cat = "⌀", "diameter"
        elif "Radius" in tag:
            prefix, cat = "R", "radius"
        elif "Angle" in tag:
            cat = "angle"
        elif "Position" in tag:
            prefix, cat = "⌖ ", "gdt"
        elif "Flatness" in tag:
            prefix, cat = "⏥ ", "gdt"
        elif "Perpendicularity" in tag:
            prefix, cat = "⊥ ", "gdt"
        elif "Parallelism" in tag:
            prefix, cat = "∥ ", "gdt"
        elif "SurfaceTexture" in tag:
            prefix, cat = "Ra ", "surface_roughness"

        suffix = ""
        if fit_code:
            suffix = f" {fit_code}"
        elif plus_tol and minus_tol:
            if plus_tol == minus_tol:
                suffix = f" ±{plus_tol}"
            else:
                suffix = f" +{plus_tol}/-{minus_tol.lstrip('-')}"
        elif cat == "angle":
            suffix = "°"

        text = f"{prefix}{target_val}{suffix}".strip()
        annotations.append(
            PmiAnnotation(
                text=text,
                category=cat,
                source_route="native_qif_pmi",
                entity_ref=elem.attrib.get("id", ""),
            )
        )
    return annotations


def _render_pmi_blueprint_sheet(
    annotations: list[PmiAnnotation],
    title: str,
    output_path: Path,
) -> tuple[int, int, list[TextBox]]:
    """Render a clean, legible 2D PMI Inspection Sheet PNG with synchronized TextBox bboxes."""
    rows_per_col = 18
    cols = max(1, (len(annotations) + rows_per_col - 1) // rows_per_col)
    col_w = 560
    width = max(1200, min(2800, 120 + cols * col_w))
    height = max(900, 220 + min(rows_per_col, max(1, len(annotations))) * 44)

    canvas = np.full((height, width, 3), 255, dtype=np.uint8)
    # Draw crisp technical border & header
    cv2.rectangle(canvas, (30, 30), (width - 30, height - 30), (30, 30, 30), 2)
    cv2.rectangle(canvas, (30, 30), (width - 30, 96), (242, 246, 250), -1)
    cv2.rectangle(canvas, (30, 30), (width - 30, 96), (30, 30, 30), 2)
    cv2.putText(
        canvas,
        f"3D MBD PMI INSPECTION SHEET - {title[:48]}",
        (52, 72),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.85,
        (20, 30, 45),
        2,
        cv2.LINE_AA,
    )

    text_boxes: list[TextBox] = []
    for idx, ann in enumerate(annotations):
        col = idx // rows_per_col
        row = idx % rows_per_col
        x = 64 + col * col_w
        y = 148 + row * 44
        safe_ascii = ann.text.encode("ascii", errors="replace").decode("ascii")
        cv2.putText(
            canvas,
            f"[{idx + 1}] {safe_ascii}",
            (x, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.72,
            (10, 10, 10),
            2,
            cv2.LINE_AA,
        )
        bbox = [float(x), float(y - 26), float(min(width - 48, x + max(180, len(ann.text) * 16 + 48))), float(y + 8)]
        text_boxes.append(
            TextBox(
                page=1,
                text=ann.text,
                confidence=1.0,
                bbox=bbox,
                block="body",
            )
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), canvas)
    return width, height, text_boxes


def read_3d_pmi_file(path: Path, job_id: str) -> PmiParseResult:
    """Read STEP AP242 (.stp/.step) or QIF (.qif) 3D MBD PMI into TextBoxes + blueprint sheet PNG."""
    suffix = path.suffix.lower()
    if suffix in {".stp", ".step"}:
        annotations = _parse_step_ap242_pmi(path)
        fmt = "step_ap242"
    elif suffix == ".qif":
        annotations = _parse_qif_pmi(path)
        fmt = "qif"
    else:
        raise ValueError(f"Unsupported 3D MBD PMI format: {suffix}")

    image_path = OUTPUT_DIR / job_id / "pages" / "page-1.png"
    w, h, text_boxes = _render_pmi_blueprint_sheet(annotations, path.name, image_path)
    routes = {idx: ann.source_route for idx, ann in enumerate(annotations)}

    return PmiParseResult(
        page_image_path=image_path,
        width=w,
        height=h,
        text_boxes=text_boxes,
        entity_routes=routes,
        diagnostics={
            "channel": f"A_native_{fmt}_pmi",
            "format": fmt,
            "pmi_count": len(annotations),
        },
    )
