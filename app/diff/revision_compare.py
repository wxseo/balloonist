"""Layer 5: Drawing Revision Comparison (ECN) & Balloon Inheritance Engine.

Supports:
1. OpenCV ORB feature-registration homography to align old vs. new drawing pages
   (handling scan shifts, slight scaling, or border layout adjustments) plus optional
   3-color visual diff overlay PNG generation.
2. Entity/coordinate matching across old & new characteristics with 3-color ECN tagging:
   - ``unchanged``: 100% inherits old verified balloon_number, gage, review_state, properties.
   - ``modified`` (yellow): same spatial location, changed nominal/tolerance/GD&T -> retains
     original balloon number and updates values.
   - ``deleted`` (red): existed in old drawing, absent in new -> supports ``keep_gap``
     (preserve empty slot) or ``renumber`` (compact sequential renumbering).
   - ``added`` (green): newly added in new drawing -> appends sequential numbers after max old.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import math
from pathlib import Path
from typing import Any, Literal

import cv2
import numpy as np


@dataclass
class RevisionDiffSummary:
    unchanged: int = 0
    modified: int = 0
    added: int = 0
    deleted: int = 0
    deleted_policy: str = "keep_gap"
    homography_used: bool = False
    overlay_image_ref: str | None = None


@dataclass
class RevisionDiffResult:
    updated_characteristics: list[dict[str, Any]] = field(default_factory=list)
    deleted_characteristics: list[dict[str, Any]] = field(default_factory=list)
    summary: RevisionDiffSummary = field(default_factory=RevisionDiffSummary)


def estimate_drawing_homography(old_image_path: Path | None, new_image_path: Path | None) -> np.ndarray | None:
    """Estimate 3x3 homography mapping old drawing pixel coordinates onto new drawing coordinates."""
    if not old_image_path or not new_image_path or not old_image_path.is_file() or not new_image_path.is_file():
        return None
    img1 = cv2.imread(str(old_image_path), cv2.IMREAD_GRAYSCALE)
    img2 = cv2.imread(str(new_image_path), cv2.IMREAD_GRAYSCALE)
    if img1 is None or img2 is None:
        return None

    orb = cv2.ORB_create(nfeatures=1500)
    kp1, des1 = orb.detectAndCompute(img1, None)
    kp2, des2 = orb.detectAndCompute(img2, None)
    if des1 is None or des2 is None or len(kp1) < 12 or len(kp2) < 12:
        return None

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = sorted(matcher.match(des1, des2), key=lambda m: m.distance)[:150]
    if len(matches) < 10:
        return None

    src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
    dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
    matrix, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
    if matrix is None or mask is None or int(mask.sum()) < 8:
        return None
    return matrix


def _warp_bbox(bbox: list[float], homography: np.ndarray | None) -> list[float]:
    if len(bbox) != 4 or homography is None:
        return list(bbox)
    pts = np.float32(
        [[bbox[0], bbox[1]], [bbox[2], bbox[1]], [bbox[2], bbox[3]], [bbox[0], bbox[3]]]
    ).reshape(-1, 1, 2)
    warped = cv2.perspectiveTransform(pts, homography).reshape(-1, 2)
    return [
        float(warped[:, 0].min()),
        float(warped[:, 1].min()),
        float(warped[:, 0].max()),
        float(warped[:, 1].max()),
    ]


def _bbox_center(bbox: list[float]) -> tuple[float, float]:
    if len(bbox) != 4:
        return 0.0, 0.0
    return (bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0


def _bbox_iou(a: list[float], b: list[float]) -> float:
    if len(a) != 4 or len(b) != 4:
        return 0.0
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    area_a = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / max(1e-6, area_a + area_b - inter)


def _spec_signature(item: dict[str, Any]) -> tuple:
    parsed = item.get("parsed") or {}
    return (
        item.get("category"),
        parsed.get("quantity", 1),
        parsed.get("nominal"),
        parsed.get("upper_tol"),
        parsed.get("lower_tol"),
        parsed.get("fit_code"),
        (parsed.get("gdt_frame") or {}).get("symbol") if isinstance(parsed.get("gdt_frame"), dict) else None,
        (item.get("raw_text") or "").strip(),
    )


def _parse_int_balloon(value: Any) -> int | None:
    try:
        return int(str(value).split(".")[0])
    except (TypeError, ValueError):
        return None


def render_diff_overlay_image(
    new_image_path: Path,
    updated_items: list[dict[str, Any]],
    deleted_items: list[dict[str, Any]],
    output_path: Path,
) -> Path | None:
    """Render 3-color ECN diff overlay PNG (Red=deleted, Yellow=modified, Green=added)."""
    img = cv2.imread(str(new_image_path))
    if img is None:
        return None
    overlay = img.copy()
    colors = {
        "deleted": (40, 40, 235),    # Red (BGR)
        "modified": (0, 195, 255),   # Yellow/Amber (BGR)
        "added": (60, 200, 60),      # Green (BGR)
    }

    for item in updated_items:
        tag = (item.get("review_state") or {}).get("revision_diff_tag") or "unchanged"
        if tag not in colors:
            continue
        bbox = (item.get("geometry") or {}).get("bbox") or []
        if len(bbox) != 4:
            continue
        x1, y1, x2, y2 = [int(round(v)) for v in bbox]
        cv2.rectangle(overlay, (x1, y1), (x2, y2), colors[tag], 3)
        cv2.putText(
            overlay,
            f"#{item.get('balloon_number')} [{tag.upper()}]",
            (x1, max(18, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            colors[tag],
            2,
            cv2.LINE_AA,
        )

    for item in deleted_items:
        bbox = (item.get("geometry") or {}).get("bbox") or []
        if len(bbox) != 4:
            continue
        x1, y1, x2, y2 = [int(round(v)) for v in bbox]
        cv2.rectangle(overlay, (x1, y1), (x2, y2), colors["deleted"], 3)
        cv2.line(overlay, (x1, y1), (x2, y2), colors["deleted"], 2)
        cv2.putText(
            overlay,
            f"#{item.get('balloon_number')} [DELETED]",
            (x1, max(18, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            colors["deleted"],
            2,
            cv2.LINE_AA,
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), overlay)
    return output_path


def compare_drawing_revisions(
    old_characteristics: list[dict[str, Any]],
    new_characteristics: list[dict[str, Any]],
    *,
    old_image_path: Path | None = None,
    new_image_path: Path | None = None,
    overlay_output_path: Path | None = None,
    deleted_policy: Literal["keep_gap", "renumber"] = "keep_gap",
    max_center_distance_px: float = 95.0,
) -> RevisionDiffResult:
    """Compare old & new revisions, tag unchanged/modified/added/deleted, and inherit balloons."""
    homography = estimate_drawing_homography(old_image_path, new_image_path)

    warped_old: list[tuple[int, dict[str, Any], list[float]]] = []
    for idx, old in enumerate(old_characteristics):
        bbox = (old.get("geometry") or {}).get("bbox") or []
        warped_old.append((idx, old, _warp_bbox(bbox, homography)))

    matched_old_indices: set[int] = set()
    matched_new_to_old: dict[int, int] = {}

    # Greedy best spatial match (prefer IoU, then close centroid + same page)
    candidate_pairs: list[tuple[float, int, int]] = []
    for new_idx, new_item in enumerate(new_characteristics):
        new_bbox = (new_item.get("geometry") or {}).get("bbox") or []
        new_page = int(new_item.get("page_index") or 0)
        ncx, ncy = _bbox_center(new_bbox)
        for old_idx, old_item, old_bbox in warped_old:
            if int(old_item.get("page_index") or 0) != new_page:
                continue
            iou = _bbox_iou(old_bbox, new_bbox)
            ocx, ocy = _bbox_center(old_bbox)
            dist = math.hypot(ncx - ocx, ncy - ocy)
            if iou >= 0.25 or dist <= max_center_distance_px:
                same_text_bonus = 0.25 if _spec_signature(old_item) == _spec_signature(new_item) else 0.0
                score = iou + max(0.0, 1.0 - dist / max(1.0, max_center_distance_px)) + same_text_bonus
                candidate_pairs.append((score, new_idx, old_idx))

    candidate_pairs.sort(key=lambda item: item[0], reverse=True)
    for _, new_idx, old_idx in candidate_pairs:
        if new_idx in matched_new_to_old or old_idx in matched_old_indices:
            continue
        matched_new_to_old[new_idx] = old_idx
        matched_old_indices.add(old_idx)

    max_old_balloon = max(
        (_parse_int_balloon(old.get("balloon_number")) or 0 for old in old_characteristics),
        default=0,
    )
    next_new_balloon = max_old_balloon + 1

    updated: list[dict[str, Any]] = []
    summary = RevisionDiffSummary(deleted_policy=deleted_policy, homography_used=homography is not None)

    for new_idx, new_item in enumerate(new_characteristics):
        clone = deepcopy(new_item)
        clone.setdefault("review_state", {"status": "needs_review", "edited_by_user": False, "revision_diff_tag": "unchanged"})
        if new_idx in matched_new_to_old:
            old_item = old_characteristics[matched_new_to_old[new_idx]]
            inherited_balloon = str(old_item.get("balloon_number") or clone.get("balloon_number"))
            clone["balloon_number"] = inherited_balloon
            if _spec_signature(old_item) == _spec_signature(new_item):
                # 100% inheritance of previously verified inspection fields
                old_review = deepcopy(old_item.get("review_state") or {})
                old_review["revision_diff_tag"] = "unchanged"
                clone["review_state"] = old_review
                if "gage" in old_item:
                    clone["gage"] = old_item["gage"]
                summary.unchanged += 1
            else:
                # Modified (yellow): retain balloon number, update value & flag diff
                clone["review_state"]["revision_diff_tag"] = "modified"
                clone["review_state"]["status"] = "needs_review"
                clone["revision_previous_text"] = old_item.get("raw_text")
                summary.modified += 1
        else:
            # Added (green): assign next sequential number
            clone["balloon_number"] = str(next_new_balloon)
            next_new_balloon += 1
            clone["review_state"]["revision_diff_tag"] = "added"
            summary.added += 1
        updated.append(clone)

    deleted_list: list[dict[str, Any]] = []
    for old_idx, old_item, warped_bbox in warped_old:
        if old_idx in matched_old_indices:
            continue
        del_clone = deepcopy(old_item)
        del_clone.setdefault("geometry", {})["bbox"] = [round(v, 2) for v in warped_bbox]
        del_clone.setdefault("review_state", {})["revision_diff_tag"] = "deleted"
        deleted_list.append(del_clone)
        summary.deleted += 1

    # Apply renumbering policy if requested instead of keep_gap
    if deleted_policy == "renumber":
        updated.sort(key=lambda item: (_parse_int_balloon(item.get("balloon_number")) or 10**9))
        for seq, item in enumerate(updated, start=1):
            item["balloon_number"] = str(seq)

    if overlay_output_path is not None and new_image_path is not None:
        rendered = render_diff_overlay_image(new_image_path, updated, deleted_list, overlay_output_path)
        if rendered is not None:
            summary.overlay_image_ref = f"diff/{rendered.name}"

    return RevisionDiffResult(
        updated_characteristics=updated,
        deleted_characteristics=deleted_list,
        summary=summary,
    )
