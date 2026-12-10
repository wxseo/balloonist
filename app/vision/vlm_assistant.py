"""Phase 2.4: Lightweight OpenAI-Compatible VLM Assistant (strictly scoped per Spec 1 & 3.3).

Per Anti-Pattern #2, VLM is NEVER used for zero-shot whole-drawing transcription here.
It is strictly scoped to:
1. Cropped title-block & technical-notes semantic extraction (material, general_tolerance_standard,
   part_number, part_name, revision, surface_finish).
2. Targeted Revisit triggered ONLY when Layer 3 rule validation flags a conflict (red item):
   crops 2.5x zoomed around that single bbox for secondary verification.

Supports any OpenAI-compatible endpoint (local Ollama Qwen2.5-VL / vLLM / SiliconFlow / OpenRouter).
When VLM_BASE_URL / VLM_MODEL is not configured, gracefully degrades without external network calls.
"""

from __future__ import annotations

import base64
from io import BytesIO
import json
import math
from pathlib import Path
import re
import time
from typing import Any, Callable
from urllib.request import Request, urlopen

from PIL import Image

from app.config import VLM_API_KEY, VLM_BASE_URL, VLM_MODEL
from app.ocr_providers import get_ocr_provider
from app.preprocess import enhance_fine_stroke_crop
from app.rules.parser import parse_engineering_text
from app.rules.validator import validate_single_characteristic


TITLE_BLOCK_PROMPT = (
    "You are reading a cropped engineering drawing title block and technical notes. "
    "Return ONLY valid JSON with keys: "
    '{"material": null, "general_tolerance_standard": null, "part_number": null, '
    '"part_name": null, "revision": null, "surface_finish": null}. '
    "For general_tolerance_standard, extract exact standards like 'ISO 2768-mK' or 'GB/T 1804-m' if present. "
    "Use null for any field not clearly visible."
)

TARGETED_REVISIT_PROMPT = (
    "You are re-reading a single high-magnification cropped engineering dimension that failed "
    "deterministic rule validation (e.g. inverted tolerance, O/l/I confusion, or missing decimal point). "
    'Return ONLY JSON {"text": "exact visible dimension text", "confidence": 0.95}. '
    "Do not invent values; transcribe exact visible symbols, signs, and decimal points."
)

VlmTransport = Callable[[str, dict[str, Any], dict[str, str], float], str]


_LOCAL_VLM_PROBE_CACHE: dict[str, Any] = {"checked_at": 0.0, "result": None}
DEFAULT_LOCAL_VLM_CANDIDATES = ("http://127.0.0.1:8090/v1",)


def is_vlm_configured(base_url: str = "", model: str = "") -> bool:
    return bool((base_url or VLM_BASE_URL).strip() and (model or VLM_MODEL).strip())


def probe_local_vlm_status(*, timeout: float = 0.35, force: bool = False) -> dict[str, Any]:
    """Quickly detect whether a local/configured OpenAI-compatible VLM endpoint is online."""
    now = time.monotonic()
    if not force and _LOCAL_VLM_PROBE_CACHE["result"] is not None and (now - _LOCAL_VLM_PROBE_CACHE["checked_at"]) < 5.0:
        return dict(_LOCAL_VLM_PROBE_CACHE["result"])

    candidates: list[tuple[str, str]] = []
    if VLM_BASE_URL:
        candidates.append((VLM_BASE_URL.rstrip("/"), VLM_MODEL))
    for url in DEFAULT_LOCAL_VLM_CANDIDATES:
        if not any(c[0] == url for c in candidates):
            candidates.append((url, ""))

    result: dict[str, Any] = {"available": False, "base_url": "", "model": "", "source": "none"}
    for base_url, preferred_model in candidates:
        models_url = base_url[:-len("/chat/completions")] + "/models" if base_url.endswith("/chat/completions") else f"{base_url}/models"
        try:
            req = Request(models_url, method="GET")
            if VLM_API_KEY and base_url == VLM_BASE_URL.rstrip("/"):
                req.add_header("Authorization", f"Bearer {VLM_API_KEY}")
            with urlopen(req, timeout=timeout) as resp:  # noqa: S310
                payload = json.loads(resp.read().decode("utf-8"))
            data = payload.get("data") or []
            detected_model = preferred_model or (str(data[0].get("id") or "") if data and isinstance(data[0], dict) else "")
            if detected_model:
                result = {
                    "available": True,
                    "base_url": base_url,
                    "model": detected_model,
                    "source": "configured" if base_url == VLM_BASE_URL.rstrip("/") else "local_autodetect",
                }
                break
        except Exception:
            continue

    _LOCAL_VLM_PROBE_CACHE["checked_at"] = now
    _LOCAL_VLM_PROBE_CACHE["result"] = result
    return dict(result)


def _default_openai_transport(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float) -> str:
    req = Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310 - configured endpoint
        data = json.loads(resp.read().decode("utf-8"))
    return str(data["choices"][0]["message"]["content"])


def call_openai_vlm_text(
    image: Image.Image,
    prompt: str,
    *,
    base_url: str = "",
    api_key: str = "",
    model: str = "",
    timeout: float = 30.0,
    max_tokens: int = 512,
    transport: VlmTransport | None = None,
) -> str | None:
    """Send one image + prompt to an OpenAI-compatible chat endpoint and return the raw reply text."""
    eff_base = (base_url or VLM_BASE_URL).strip().rstrip("/")
    eff_model = (model or VLM_MODEL).strip()
    eff_key = (api_key or VLM_API_KEY).strip()
    if not eff_base or not eff_model:
        return None

    url = eff_base if eff_base.endswith("/chat/completions") else f"{eff_base}/chat/completions"
    buf = BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    payload = {
        "model": eff_model,
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    }
    headers = {"Content-Type": "application/json"}
    if eff_key:
        headers["Authorization"] = f"Bearer {eff_key}"

    fn = transport or _default_openai_transport
    return fn(url, payload, headers, timeout)


def _call_openai_vlm(
    image: Image.Image,
    prompt: str,
    *,
    base_url: str = "",
    api_key: str = "",
    model: str = "",
    timeout: float = 30.0,
    transport: VlmTransport | None = None,
) -> dict[str, Any] | None:
    try:
        raw = call_openai_vlm_text(
            image, prompt, base_url=base_url, api_key=api_key, model=model, timeout=timeout, transport=transport
        )
    except (OSError, KeyError, IndexError, ValueError):  # URLError/HTTPError/timeouts: degrade, never fail the job
        return None
    if raw is None:
        return None
    text = raw.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.IGNORECASE | re.DOTALL)
    if fenced:
        text = fenced.group(1)
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
                return parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def extract_title_block_metadata(
    image_path: Path,
    title_bbox: list[float] | None = None,
    *,
    base_url: str = "",
    api_key: str = "",
    model: str = "",
    transport: VlmTransport | None = None,
) -> dict[str, str]:
    """Crop the title block (or bottom-right 45%x30% default) and extract metadata via lightweight VLM."""
    if not is_vlm_configured(base_url, model) and transport is None:
        return {}
    if not image_path.is_file():
        return {}

    with Image.open(image_path) as source:
        w, h = source.size
        if title_bbox and len(title_bbox) == 4:
            box = (
                max(0, int(round(title_bbox[0]))),
                max(0, int(round(title_bbox[1]))),
                min(w, int(round(title_bbox[2]))),
                min(h, int(round(title_bbox[3]))),
            )
        else:
            box = (int(w * 0.55), int(h * 0.70), w, h)
        if box[2] - box[0] < 16 or box[3] - box[1] < 16:
            return {}
        crop = source.crop(box)

    parsed = _call_openai_vlm(
        crop,
        TITLE_BLOCK_PROMPT,
        base_url=base_url or VLM_BASE_URL or "http://local-vlm/v1",
        api_key=api_key,
        model=model or VLM_MODEL or "qwen2-vl-7b",
        transport=transport,
    )
    if not parsed:
        return {}

    allowed_keys = (
        "material",
        "general_tolerance_standard",
        "part_number",
        "part_name",
        "revision",
        "surface_finish",
    )
    return {k: str(parsed[k]).strip() for k in allowed_keys if parsed.get(k) not in (None, "")}


def targeted_conflict_revisit(
    page_image_path: Path,
    characteristic: dict[str, Any],
    *,
    zoom_scale: float = 2.5,
    base_url: str = "",
    api_key: str = "",
    model: str = "",
    transport: VlmTransport | None = None,
) -> dict[str, Any]:
    """Zoom 2.5x on a single Layer-3-flagged red item and re-read via VLM (or local enhanced RapidOCR).

    Returns a dict describing whether the conflict was resolved and the candidate revised text.
    """
    bbox = (characteristic.get("geometry") or {}).get("bbox") or []
    if len(bbox) != 4 or not page_image_path.is_file():
        return {"revisited": False, "resolved": False, "reason": "missing_bbox_or_image"}

    with Image.open(page_image_path) as source:
        w, h = source.size
        pad = 24
        x1 = max(0, int(math.floor(bbox[0])) - pad)
        y1 = max(0, int(math.floor(bbox[1])) - pad)
        x2 = min(w, int(math.ceil(bbox[2])) + pad)
        y2 = min(h, int(math.ceil(bbox[3])) + pad)
        if x2 - x1 < 6 or y2 - y1 < 6:
            return {"revisited": False, "resolved": False, "reason": "empty_crop"}
        crop = source.crop((x1, y1, x2, y2)).convert("RGB")
        zoomed = crop.resize(
            (max(1, int(crop.width * zoom_scale)), max(1, int(crop.height * zoom_scale))),
            Image.Resampling.LANCZOS,
        )

    revised_text = ""
    method = "none"

    if is_vlm_configured(base_url, model) or transport is not None:
        vlm_res = _call_openai_vlm(
            zoomed,
            TARGETED_REVISIT_PROMPT,
            base_url=base_url or VLM_BASE_URL or "http://local-vlm/v1",
            api_key=api_key,
            model=model or VLM_MODEL or "qwen2-vl-7b",
            transport=transport,
        )
        if vlm_res and vlm_res.get("text"):
            revised_text = str(vlm_res["text"]).strip()
            method = "vlm_targeted_revisit"

    if not revised_text:
        # Local offline fallback: fine-stroke dilation + RapidOCR on 2.5x zoomed crop
        import numpy as np
        enhanced, _ = enhance_fine_stroke_crop(zoomed, padding_px=14)
        provider = get_ocr_provider("rapidocr")
        if hasattr(provider, "recognize_array"):
            boxes = provider.recognize_array(np.asarray(enhanced), int(characteristic.get("page_index", 0)) + 1)  # type: ignore[attr-defined]
            revised_text = " ".join(b.text.strip() for b in boxes if b.text.strip()).strip()
            method = "rapidocr_zoom_revisit"

    if not revised_text:
        return {"revisited": True, "resolved": False, "method": method, "revised_text": ""}

    parsed = parse_engineering_text(revised_text)
    validation = validate_single_characteristic(
        revised_text,
        nominal=parsed.nominal,
        upper_tol=parsed.upper_tol,
        lower_tol=parsed.lower_tol,
        upper_limit=parsed.upper_limit,
        lower_limit=parsed.lower_limit,
        category=parsed.category,
    )
    return {
        "revisited": True,
        "resolved": validation.passed,
        "method": method,
        "revised_text": revised_text,
        "validation_warnings": validation.warnings,
        "parsed": {
            "nominal": parsed.nominal,
            "upper_tol": parsed.upper_tol,
            "lower_tol": parsed.lower_tol,
            "upper_limit": parsed.upper_limit,
            "lower_limit": parsed.lower_limit,
        },
    }
