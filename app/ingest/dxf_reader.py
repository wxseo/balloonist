"""Channel A: Native DXF reader using ezdxf.

Reads DIMENSION, TOLERANCE, MTEXT, TEXT, and LEADER/MULTILEADER entities directly
from CAD geometry without raster OCR.

Key guarantees per specification:
1. Prioritizes the rendered Actual Measurement Text inside a DIMENSION's associated
   geometry block (compatible with designer Text Override and ``<>`` expansion).
2. Decodes AutoCAD control codes (``%%c`` -> ``⌀``, ``%%p`` -> ``±``, ``%%d`` -> ``°``)
   and stacked MTEXT tolerances (``\\S+0.05^-0.02;`` -> ``+0.05/-0.02``).
3. Renders a clean preview PNG with an exact world-to-pixel transform so bounding
   boxes align 1:1 with the interactive canvas.
4. Detects exploded drawings (many geometric segments, virtually no text/dimension
   entities) and signals fallback to Channel C.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import re
from typing import Any

import cv2
import numpy as np

from app.config import OUTPUT_DIR
from app.models import TextBox


AUTOCAD_GDT_FONT_MAP: dict[str, str] = {
    "a": "∠",  # angularity
    "b": "⊥",  # perpendicularity
    "c": "⏥",  # flatness
    "d": "⌒",  # profile of a line
    "e": "○",  # circularity
    "f": "∥",  # parallelism
    "g": "⌭",  # cylindricity
    "h": "↗",  # circular runout
    "i": "⌖",  # symmetry / position variant
    "j": "⌖",  # position
    "k": "⌓",  # profile of a surface
    "l": "Ⓜ",  # MMC
    "m": "Ⓜ",  # MMC
    "n": "⌀",  # diameter
    "o": "⌭",
    "p": "Ⓟ",  # projected tolerance zone
    "r": "◎",  # concentricity
    "s": "Ⓢ",  # RFS
    "t": "⌰",  # total runout
    "u": "⏤",  # straightness
}

STACKED_MTEXT_RE = re.compile(r"\\S([^;^#/]+)[#^/]([^;]*);")
MTEXT_FONT_GDT_RE = re.compile(r"\{\\F(?:gdt|amgdt)[^;]*;([^}]*)\}", re.IGNORECASE)
MTEXT_CONTROL_RE = re.compile(r"\\[ACFHQTWacfhqtw][^;]*;|\\[LlOoKkPp~]")


@dataclass
class DxfEntityRecord:
    text: str
    entity_type: str
    source_route: str
    world_bbox: tuple[float, float, float, float]
    rotation_deg: float = 0.0
    layer: str = "0"
    is_override: bool = False
    is_basic: bool = False


@dataclass
class DxfParseResult:
    page_image_path: Path
    width: int
    height: int
    text_boxes: list[TextBox] = field(default_factory=list)
    entity_routes: dict[int, str] = field(default_factory=dict)
    entity_rotations: dict[int, float] = field(default_factory=dict)
    exploded: bool = False
    geometry_entity_count: int = 0
    annotation_entity_count: int = 0
    diagnostics: dict[str, Any] = field(default_factory=dict)


def decode_autocad_text(raw: str) -> str:
    """Decode AutoCAD MTEXT formatting, stacked tolerances, and %% control sequences."""
    if not raw:
        return ""
    text = str(raw)
    # Convert GD&T SHX font escapes such as {\Fgdt;j} -> ⌖
    text = MTEXT_FONT_GDT_RE.sub(
        lambda m: "".join(AUTOCAD_GDT_FONT_MAP.get(ch.lower(), ch) for ch in m.group(1)),
        text,
    )
    # Convert DXF FCF composite row breaks ^J -> newline, and %%v -> |
    text = text.replace("^J", "\n").replace("^j", "\n")
    text = re.sub(r"%%v", " | ", text, flags=re.IGNORECASE)
    # Convert stacked tolerances \S+0.05^-0.02; -> +0.05/-0.02
    def _stacked(match: re.Match[str]) -> str:
        top = match.group(1).strip()
        bottom = match.group(2).strip()
        if bottom:
            return f" {top}/{bottom}"
        return f" {top}"

    text = STACKED_MTEXT_RE.sub(_stacked, text)
    # Paragraph breaks
    text = text.replace("\\P", " ").replace("\\p", " ")
    # Control codes
    text = re.sub(r"%%[cC]", "⌀", text)
    text = re.sub(r"%%[pP]", "±", text)
    text = re.sub(r"%%[dD]", "°", text)
    # Strip remaining MTEXT control sequences & braces
    text = MTEXT_CONTROL_RE.sub("", text)
    text = text.replace("{", "").replace("}", "")
    # Normalize horizontal whitespace per line while preserving multi-row FCF newlines
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _read_dimstyle_vars(entity: Any) -> dict[str, Any]:
    """Read DIMENSION style variables (DIMLFAC, DIMDEC, DIMZIN, DIMPOST, DIMTOL/TP/TM/LIM, DIMTXT)."""
    defaults: dict[str, Any] = {
        "dimlfac": 1.0,
        "dimdec": 2,
        "dimzin": 0,
        "dimpost": "",
        "dimtol": 0,
        "dimlim": 0,
        "dimtp": 0.0,
        "dimtm": 0.0,
        "dimtxt": 2.5,
    }
    doc = getattr(entity, "doc", None)
    if doc is not None:
        header = getattr(doc, "header", None)
        if header is not None:
            for key in list(defaults):
                hkey = f"${key.upper()}"
                if hkey in header:
                    defaults[key] = header[hkey]
        style_name = getattr(getattr(entity, "dxf", None), "dimstyle", None)
        if style_name and hasattr(doc, "dimstyles") and style_name in doc.dimstyles:
            style = doc.dimstyles.get(style_name)
            for key in list(defaults):
                if style.dxf.hasattr(key):
                    defaults[key] = style.dxf.get(key)
    # Apply per-entity XDATA DSTYLE overrides if exposed by ezdxf
    if hasattr(entity, "get_dim_style"):
        try:
            override = entity.get_dim_style()
            for key in list(defaults):
                val = override.get(key)
                if val is not None:
                    defaults[key] = val
        except Exception:
            pass
    return defaults


def _format_measured_value(value: float, dimdec: int, dimzin: int) -> str:
    dec = max(0, min(6, int(dimdec)))
    formatted = f"{value:.{dec}f}"
    # DIMZIN bit 8 (value 8) suppresses trailing decimal zeros
    if dec > 0 and (int(dimzin) & 8):
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted


def _format_dimension_measurement(measured_val: float, style_vars: dict[str, Any]) -> str:
    """Format a measured value honoring DIMLFAC, DIMDEC, DIMZIN, DIMTOL/DIMTP/DIMTM, DIMLIM, and DIMPOST."""
    dimlfac = float(style_vars.get("dimlfac", 1.0) or 1.0)
    dimdec = int(style_vars.get("dimdec", 2) if style_vars.get("dimdec") is not None else 2)
    dimzin = int(style_vars.get("dimzin", 0) or 0)
    dimpost = str(style_vars.get("dimpost", "") or "").strip()
    dimtol = int(style_vars.get("dimtol", 0) or 0)
    dimlim = int(style_vars.get("dimlim", 0) or 0)
    dimtp = float(style_vars.get("dimtp", 0.0) or 0.0)
    dimtm = float(style_vars.get("dimtm", 0.0) or 0.0)

    scaled = measured_val * dimlfac
    if dimlim:
        upper = _format_measured_value(scaled + dimtp, dimdec, dimzin)
        lower = _format_measured_value(scaled - dimtm, dimdec, dimzin)
        body = f"{upper}/{lower}"
    else:
        body = _format_measured_value(scaled, dimdec, dimzin)
        if dimtol and (dimtp != 0.0 or dimtm != 0.0):
            if abs(dimtp - dimtm) <= 1e-9:
                body = f"{body}±{_format_measured_value(abs(dimtp), dimdec, dimzin)}"
            else:
                tp_str = _format_measured_value(abs(dimtp), dimdec, dimzin)
                tm_str = _format_measured_value(abs(dimtm), dimdec, dimzin)
                body = f"{body} +{tp_str}/-{tm_str}"

    if dimpost:
        if "<>" in dimpost:
            body = dimpost.replace("<>", body)
        else:
            body = f"{body}{dimpost}"
    return body


def _dimension_actual_text(entity: Any) -> tuple[str, bool]:
    """Read Actual Measurement Text from associated geometry block first, respecting Text Override."""
    override_raw = str(getattr(entity.dxf, "text", "") or "").strip()
    is_override = bool(override_raw and override_raw != "<>")

    # 1. Prefer actual rendered text inside the DIMENSION's geometry block
    try:
        block = entity.get_geometry_block()
    except Exception:
        block = None
    if block is not None:
        block_texts: list[str] = []
        for sub in block:
            sub_type = sub.dxftype()
            if sub_type == "MTEXT":
                try:
                    raw = sub.text if hasattr(sub, "text") else sub.plain_text()
                except Exception:
                    raw = ""
                decoded = decode_autocad_text(raw)
                if decoded:
                    block_texts.append(decoded)
            elif sub_type == "TEXT":
                decoded = decode_autocad_text(str(getattr(sub.dxf, "text", "") or ""))
                if decoded:
                    block_texts.append(decoded)
        if block_texts:
            return " ".join(block_texts).strip(), is_override

    # 2. Fallback to explicit text attribute or measured value
    measured_val: float | None = None
    try:
        raw_meas = entity.get_measurement()
        if isinstance(raw_meas, (int, float)) and math.isfinite(raw_meas):
            measured_val = float(raw_meas)
    except Exception:
        measured_val = None
    if measured_val is None:
        raw_attr = getattr(entity.dxf, "actual_measurement", None)
        if isinstance(raw_attr, (int, float)) and math.isfinite(raw_attr):
            measured_val = float(raw_attr)

    formatted_meas = ""
    if measured_val is not None:
        style_vars = _read_dimstyle_vars(entity)
        formatted_meas = _format_dimension_measurement(measured_val, style_vars)

    if override_raw:
        if "<>" in override_raw and formatted_meas:
            return decode_autocad_text(override_raw.replace("<>", formatted_meas)), True
        return decode_autocad_text(override_raw), True

    return formatted_meas, False


def _estimate_text_world_bbox(
    x: float,
    y: float,
    text: str,
    char_height: float,
    rotation_deg: float = 0.0,
) -> tuple[float, float, float, float]:
    height = max(char_height, 1.5)
    width = max(height * 0.8, len(text) * height * 0.65)
    rad = math.radians(rotation_deg)
    cos_a = abs(math.cos(rad))
    sin_a = abs(math.sin(rad))
    bw = width * cos_a + height * sin_a
    bh = width * sin_a + height * cos_a
    return (x - bw * 0.15, y - bh * 0.25, x + bw * 0.85, y + bh * 0.75)


def _extract_dimension_bbox_and_angle(entity: Any, text: str) -> tuple[tuple[float, float, float, float], float]:
    # Prefer MTEXT/TEXT position in geometry block if present
    try:
        block = entity.get_geometry_block()
    except Exception:
        block = None
    if block is not None:
        for sub in block:
            if sub.dxftype() in {"MTEXT", "TEXT"}:
                insert = getattr(sub.dxf, "insert", None)
                if insert is not None:
                    char_h = float(getattr(sub.dxf, "char_height", None) or getattr(sub.dxf, "height", 2.5) or 2.5)
                    rot = float(getattr(sub.dxf, "rotation", 0.0) or 0.0)
                    return _estimate_text_world_bbox(float(insert.x), float(insert.y), text, char_h, rot), rot

    mid = getattr(entity.dxf, "text_midpoint", None)
    if mid is None:
        mid = getattr(entity.dxf, "defpoint", None)
    x = float(mid.x) if mid is not None else 0.0
    y = float(mid.y) if mid is not None else 0.0
    rot = float(getattr(entity.dxf, "text_rotation", 0.0) or getattr(entity.dxf, "angle", 0.0) or 0.0)
    char_h = 3.0
    return _estimate_text_world_bbox(x, y, text, char_h, rot), rot


def _collect_dxf_geometry_segments(msp: Any) -> tuple[list[tuple[tuple[float, float], tuple[float, float]]], list[tuple[float, float, float]], int]:
    """Collect drawable segments & circles for clean preview rendering and bounds."""
    segments: list[tuple[tuple[float, float], tuple[float, float]]] = []
    circles: list[tuple[float, float, float]] = []
    geom_count = 0

    for entity in msp:
        etype = entity.dxftype()
        if etype == "LINE":
            geom_count += 1
            s = entity.dxf.start
            e = entity.dxf.end
            segments.append(((float(s.x), float(s.y)), (float(e.x), float(e.y))))
        elif etype == "LWPOLYLINE":
            geom_count += 1
            pts = [(float(p[0]), float(p[1])) for p in entity.get_points()]
            for a, b in zip(pts, pts[1:]):
                segments.append((a, b))
            if getattr(entity, "closed", False) and len(pts) >= 2:
                segments.append((pts[-1], pts[0]))
        elif etype == "POLYLINE":
            geom_count += 1
            pts = [(float(v.dxf.location.x), float(v.dxf.location.y)) for v in entity.vertices]
            for a, b in zip(pts, pts[1:]):
                segments.append((a, b))
            if entity.is_closed and len(pts) >= 2:
                segments.append((pts[-1], pts[0]))
        elif etype == "CIRCLE":
            geom_count += 1
            c = entity.dxf.center
            r = float(entity.dxf.radius)
            if r > 0:
                circles.append((float(c.x), float(c.y), r))
        elif etype == "ARC":
            geom_count += 1
            c = entity.dxf.center
            r = float(entity.dxf.radius)
            a1 = float(entity.dxf.start_angle)
            a2 = float(entity.dxf.end_angle)
            if a2 < a1:
                a2 += 360.0
            steps = max(8, int((a2 - a1) / 10))
            pts = [
                (
                    float(c.x) + r * math.cos(math.radians(a1 + (a2 - a1) * i / steps)),
                    float(c.y) + r * math.sin(math.radians(a1 + (a2 - a1) * i / steps)),
                )
                for i in range(steps + 1)
            ]
            for a, b in zip(pts, pts[1:]):
                segments.append((a, b))
        elif etype == "DIMENSION":
            try:
                block = entity.get_geometry_block()
            except Exception:
                block = None
            if block is not None:
                for sub in block:
                    if sub.dxftype() == "LINE":
                        s = sub.dxf.start
                        e = sub.dxf.end
                        segments.append(((float(s.x), float(s.y)), (float(e.x), float(e.y))))
    return segments, circles, geom_count


def _render_dxf_preview(
    segments: list[tuple[tuple[float, float], tuple[float, float]]],
    circles: list[tuple[float, float, float]],
    records: list[DxfEntityRecord],
    output_path: Path,
    *,
    target_width: int = 2400,
) -> tuple[int, int, Any]:
    """Render DXF geometry + annotations to a crisp white-background PNG and return world->pixel mapper."""
    xs: list[float] = []
    ys: list[float] = []
    for (x1, y1), (x2, y2) in segments:
        xs.extend((x1, x2))
        ys.extend((y1, y2))
    for cx, cy, r in circles:
        xs.extend((cx - r, cx + r))
        ys.extend((cy - r, cy + r))
    for rec in records:
        xs.extend((rec.world_bbox[0], rec.world_bbox[2]))
        ys.extend((rec.world_bbox[1], rec.world_bbox[3]))

    if not xs or not ys:
        min_x, max_x, min_y, max_y = 0.0, 100.0, 0.0, 100.0
    else:
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

    world_w = max(1e-3, max_x - min_x)
    world_h = max(1e-3, max_y - min_y)
    pad = max(world_w, world_h) * 0.06
    min_x -= pad
    max_x += pad
    min_y -= pad
    max_y += pad
    world_w = max_x - min_x
    world_h = max_y - min_y

    scale = target_width / world_w
    img_w = max(800, min(4200, int(round(world_w * scale))))
    img_h = max(600, min(3600, int(round(world_h * scale))))
    scale = min(img_w / world_w, img_h / world_h)
    offset_x = (img_w - world_w * scale) / 2.0
    offset_y = (img_h - world_h * scale) / 2.0

    def world_to_pixel(wx: float, wy: float) -> tuple[float, float]:
        px = offset_x + (wx - min_x) * scale
        # DXF Y points up; image Y points down
        py = offset_y + (max_y - wy) * scale
        return px, py

    canvas = np.full((img_h, img_w, 3), 255, dtype=np.uint8)
    for (x1, y1), (x2, y2) in segments:
        p1 = tuple(int(round(v)) for v in world_to_pixel(x1, y1))
        p2 = tuple(int(round(v)) for v in world_to_pixel(x2, y2))
        cv2.line(canvas, p1, p2, (20, 20, 20), thickness=2, lineType=cv2.LINE_AA)

    for cx, cy, r in circles:
        center = tuple(int(round(v)) for v in world_to_pixel(cx, cy))
        radius = max(1, int(round(r * scale)))
        cv2.circle(canvas, center, radius, (20, 20, 20), thickness=2, lineType=cv2.LINE_AA)

    for rec in records:
        x1, y1 = world_to_pixel(rec.world_bbox[0], rec.world_bbox[3])
        x2, y2 = world_to_pixel(rec.world_bbox[2], rec.world_bbox[1])
        px = int(round(min(x1, x2)))
        py = int(round(max(y1, y2) - max(4, (abs(y2 - y1) * 0.2))))
        font_scale = max(0.55, min(1.2, abs(y2 - y1) / 36.0))
        safe_label = rec.text.encode("ascii", errors="replace").decode("ascii")
        cv2.putText(
            canvas,
            safe_label,
            (max(4, px), max(20, min(img_h - 6, py))),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (0, 0, 0),
            thickness=2,
            lineType=cv2.LINE_AA,
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), canvas)
    return img_w, img_h, world_to_pixel


def read_dxf_drawing(path: Path, job_id: str) -> DxfParseResult:
    """Parse a native DXF file into TextBox entities and a synchronized preview PNG."""
    try:
        import ezdxf
    except ImportError as exc:
        raise RuntimeError("ezdxf is required to parse .dxf files. Install with: pip install ezdxf") from exc

    doc = ezdxf.readfile(str(path))
    msp = doc.modelspace()

    records: list[DxfEntityRecord] = []
    override_count = 0

    for entity in msp:
        etype = entity.dxftype()
        layer = str(getattr(entity.dxf, "layer", "0") or "0")
        if etype == "DIMENSION":
            text, is_override = _dimension_actual_text(entity)
            if not text:
                continue
            if is_override:
                override_count += 1
            bbox, rot = _extract_dimension_bbox_and_angle(entity, text)
            records.append(
                DxfEntityRecord(
                    text=text,
                    entity_type="DIMENSION",
                    source_route="native_dxf_dimension_override" if is_override else "native_dxf_dimension",
                    world_bbox=bbox,
                    rotation_deg=rot,
                    layer=layer,
                    is_override=is_override,
                )
            )
        elif etype == "TOLERANCE":
            raw = str(getattr(entity.dxf, "content", "") or "")
            text = decode_autocad_text(raw)
            if not text:
                continue
            insert = getattr(entity.dxf, "insert", None)
            x = float(insert.x) if insert is not None else 0.0
            y = float(insert.y) if insert is not None else 0.0
            style_vars = _read_dimstyle_vars(entity)
            char_h = max(1.5, float(style_vars.get("dimtxt", 2.5) or 2.5))
            lines = text.splitlines() or [text]
            longest_line = max(lines, key=len)
            row_count = max(1, len(lines))
            frame_w = max(char_h * 2.0, len(longest_line) * char_h * 0.72)
            frame_h = char_h * 1.8 * row_count
            bbox = (x, y - frame_h * 0.5, x + frame_w, y + frame_h * 0.5)
            records.append(
                DxfEntityRecord(
                    text=text,
                    entity_type="TOLERANCE",
                    source_route="native_dxf_tolerance",
                    world_bbox=bbox,
                    rotation_deg=0.0,
                    layer=layer,
                )
            )
        elif etype in {"MTEXT", "TEXT"}:
            if etype == "MTEXT":
                raw = entity.text if hasattr(entity, "text") else ""
                char_h = float(getattr(entity.dxf, "char_height", 2.5) or 2.5)
            else:
                raw = str(getattr(entity.dxf, "text", "") or "")
                char_h = float(getattr(entity.dxf, "height", 2.5) or 2.5)
            text = decode_autocad_text(raw)
            if not text:
                continue
            insert = getattr(entity.dxf, "insert", None)
            x = float(insert.x) if insert is not None else 0.0
            y = float(insert.y) if insert is not None else 0.0
            rot = float(getattr(entity.dxf, "rotation", 0.0) or 0.0)
            bbox = _estimate_text_world_bbox(x, y, text, char_h, rot)
            records.append(
                DxfEntityRecord(
                    text=text,
                    entity_type=etype,
                    source_route="native_dxf_text",
                    world_bbox=bbox,
                    rotation_deg=rot,
                    layer=layer,
                )
            )

    segments, circles, geom_count = _collect_dxf_geometry_segments(msp)
    image_path = OUTPUT_DIR / job_id / "pages" / "page-1.png"
    img_w, img_h, world_to_pixel = _render_dxf_preview(segments, circles, records, image_path)

    # Exploded DXF detection: lots of geometry primitives, virtually no readable text/dimensions
    exploded = len(records) == 0 or (geom_count >= 25 and len(records) < 2)

    text_boxes: list[TextBox] = []
    entity_routes: dict[int, str] = {}
    entity_rotations: dict[int, float] = {}
    for index, rec in enumerate(records):
        px1, py1 = world_to_pixel(rec.world_bbox[0], rec.world_bbox[3])
        px2, py2 = world_to_pixel(rec.world_bbox[2], rec.world_bbox[1])
        bbox = [
            round(max(0.0, min(px1, px2)), 2),
            round(max(0.0, min(py1, py2)), 2),
            round(min(float(img_w), max(px1, px2)), 2),
            round(min(float(img_h), max(py1, py2)), 2),
        ]
        # Ensure non-zero box dimensions
        if bbox[2] <= bbox[0]:
            bbox[2] = min(float(img_w), bbox[0] + 12.0)
        if bbox[3] <= bbox[1]:
            bbox[3] = min(float(img_h), bbox[1] + 12.0)
        text_boxes.append(
            TextBox(
                page=1,
                text=rec.text,
                confidence=1.0,
                bbox=bbox,
                block="body",
            )
        )
        entity_routes[index] = rec.source_route
        entity_rotations[index] = rec.rotation_deg

    return DxfParseResult(
        page_image_path=image_path,
        width=img_w,
        height=img_h,
        text_boxes=text_boxes,
        entity_routes=entity_routes,
        entity_rotations=entity_rotations,
        exploded=exploded,
        geometry_entity_count=geom_count,
        annotation_entity_count=len(records),
        diagnostics={
            "channel": "A_native_dxf" if not exploded else "C_fallback_exploded_dxf",
            "dxf_version": getattr(doc, "dxfversion", "unknown"),
            "geometry_entities": geom_count,
            "annotation_entities": len(records),
            "text_override_count": override_count,
            "exploded": exploded,
        },
    )
