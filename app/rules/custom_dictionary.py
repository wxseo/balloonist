"""Phase 3.3: Lightweight enterprise custom font/symbol OCR dictionary.

Allows users to bind 3-5 repeatedly misread plant-specific characters/symbols or
text patterns to ground-truth values at the project/customer level, eliminating
recurring misreads without retraining models.
"""

from __future__ import annotations

import json
from pathlib import Path
from time import time
from typing import Any
from uuid import uuid4

import cv2
import numpy as np
from PIL import Image

from app.config import DATA_DIR
from app.gdt_vision import normalize_symbol_mask, symbol_template_distance
from app.models import TextBox


DEFAULT_DICTIONARY_PATH = DATA_DIR / "custom-dictionary.json"


def _load_raw(path: Path = DEFAULT_DICTIONARY_PATH) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _save_raw(entries: list[dict[str, Any]], path: Path = DEFAULT_DICTIONARY_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def list_dictionary_entries(
    *,
    project_id: str | None = None,
    path: Path = DEFAULT_DICTIONARY_PATH,
) -> list[dict[str, Any]]:
    entries = _load_raw(path)
    if project_id:
        return [e for e in entries if e.get("project_id") in {None, "", "default", project_id}]
    return entries


def add_dictionary_entry(
    *,
    misread_text: str,
    ground_truth: str,
    project_id: str = "default",
    sample_crop_paths: list[Path] | None = None,
    path: Path = DEFAULT_DICTIONARY_PATH,
) -> dict[str, Any]:
    """Add a text-alias or visual-sample custom OCR correction rule."""
    misread = (misread_text or "").strip()
    truth = (ground_truth or "").strip()
    if not truth:
        raise ValueError("ground_truth 不能为空。")
    if not misread and not sample_crop_paths:
        raise ValueError("必须提供 misread_text 或至少 1 个视觉样本裁图。")

    visual_samples: list[list[list[int]]] = []
    for sample_path in (sample_crop_paths or [])[:5]:
        if not sample_path.is_file():
            continue
        gray = cv2.imread(str(sample_path), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            continue
        _, binary = cv2.threshold(gray, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        mask = normalize_symbol_mask(binary)
        if mask is not None:
            # Downsample 64x64 mask to compact 16x16 descriptor for fast JSON persistence
            compact = cv2.resize(mask.astype("uint8"), (16, 16), interpolation=cv2.INTER_NEAREST)
            visual_samples.append(compact.tolist())

    entry = {
        "entry_id": uuid4().hex[:12],
        "project_id": project_id or "default",
        "misread_text": misread,
        "ground_truth": truth,
        "visual_sample_count": len(visual_samples),
        "visual_samples": visual_samples,
        "created_at": time(),
    }
    entries = _load_raw(path)
    entries.append(entry)
    _save_raw(entries, path)
    return entry


def delete_dictionary_entry(entry_id: str, *, path: Path = DEFAULT_DICTIONARY_PATH) -> bool:
    entries = _load_raw(path)
    filtered = [e for e in entries if e.get("entry_id") != entry_id]
    if len(filtered) == len(entries):
        return False
    _save_raw(filtered, path)
    return True


def apply_custom_dictionary_to_text(
    text: str,
    *,
    project_id: str | None = None,
    path: Path = DEFAULT_DICTIONARY_PATH,
) -> tuple[str, bool]:
    """Apply saved text-alias rules to an OCR string."""
    if not text:
        return text, False
    entries = list_dictionary_entries(project_id=project_id, path=path)
    updated = text
    applied = False
    # Longer misread patterns first to prevent partial shadowing
    text_entries = sorted(
        (e for e in entries if e.get("misread_text")),
        key=lambda e: len(str(e["misread_text"])),
        reverse=True,
    )
    for entry in text_entries:
        src = str(entry["misread_text"])
        dst = str(entry["ground_truth"])
        if src in updated:
            updated = updated.replace(src, dst)
            applied = True
    return updated, applied


def match_visual_dictionary_crop(
    crop: Image.Image,
    *,
    project_id: str | None = None,
    path: Path = DEFAULT_DICTIONARY_PATH,
    max_distance: float = 0.08,
) -> str | None:
    """Match a single glyph/callout crop against user-registered 3-5 sample visual templates."""
    entries = [e for e in list_dictionary_entries(project_id=project_id, path=path) if e.get("visual_samples")]
    if not entries:
        return None
    gray = np.asarray(crop.convert("L"))
    _, binary = cv2.threshold(gray, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    mask = normalize_symbol_mask(binary)
    if mask is None:
        return None

    best_dist = float("inf")
    best_truth: str | None = None
    for entry in entries:
        for raw_sample in entry["visual_samples"]:
            sample_small = np.asarray(raw_sample, dtype="uint8")
            sample_64 = cv2.resize(sample_small, (64, 64), interpolation=cv2.INTER_NEAREST)
            if not sample_64.any():
                continue
            dist = symbol_template_distance(mask, sample_64)
            if dist < best_dist:
                best_dist = dist
                best_truth = str(entry["ground_truth"])
    return best_truth if best_dist <= max_distance else None


def apply_custom_dictionary_to_boxes(
    items: list[TextBox],
    *,
    project_id: str | None = None,
    path: Path = DEFAULT_DICTIONARY_PATH,
) -> list[TextBox]:
    entries = list_dictionary_entries(project_id=project_id, path=path)
    if not entries:
        return items
    output: list[TextBox] = []
    for item in items:
        corrected, changed = apply_custom_dictionary_to_text(item.text, project_id=project_id, path=path)
        if changed:
            copy = item.model_copy(deep=True)
            copy.text = corrected
            output.append(copy)
        else:
            output.append(item)
    return output
