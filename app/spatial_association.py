from __future__ import annotations

from math import hypot, pi
from pathlib import Path

import cv2

from app.models import InspectionAnchorCandidateV2, InspectionItemV2
from app.vnext import clamp01


def find_leader_candidates(
    image_path: Path,
    annotation_bbox: list[float],
    *,
    max_candidates: int = 3,
) -> list[dict[str, object]]:
    detected = detect_page_lines(image_path)
    if detected is None or len(annotation_bbox) != 4:
        return []
    width, height, lines = detected
    return candidates_from_lines(lines, width, height, annotation_bbox, max_candidates=max_candidates)


def detect_page_lines(image_path: Path) -> tuple[int, int, list[list[float]]] | None:
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        return None
    height, width = image.shape[:2]
    edges = cv2.Canny(image, 50, 150, apertureSize=3)
    minimum_length = max(18, round(min(width, height) * 0.015))
    raw_lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=pi / 180,
        threshold=20,
        minLineLength=minimum_length,
        maxLineGap=max(6, minimum_length // 3),
    )
    if raw_lines is None:
        return width, height, []
    import numpy as np
    return width, height, [[float(value) for value in row] for row in np.asarray(raw_lines).reshape(-1, 4)]


def candidates_from_lines(
    lines: list[list[float]],
    width: int,
    height: int,
    annotation_bbox: list[float],
    *,
    max_candidates: int = 3,
) -> list[dict[str, object]]:

    diagonal = max(1.0, hypot(width, height))
    attach_limit = max(12.0, diagonal * 0.012)
    candidates: list[dict[str, object]] = []
    for line in lines:
        x1, y1, x2, y2 = line
        first_distance = distance_to_bbox(x1, y1, annotation_bbox)
        second_distance = distance_to_bbox(x2, y2, annotation_bbox)
        if min(first_distance, second_distance) > attach_limit:
            continue
        if first_distance <= second_distance:
            start, anchor, attach_distance = [x1, y1], [x2, y2], first_distance
        else:
            start, anchor, attach_distance = [x2, y2], [x1, y1], second_distance
        if point_inside_bbox(anchor, annotation_bbox):
            continue
        length = hypot(anchor[0] - start[0], anchor[1] - start[1])
        score = clamp01(0.55 + min(0.3, length / diagonal) - min(0.35, attach_distance / attach_limit * 0.35))
        candidates.append({"point": anchor, "path": [start, anchor], "score": score, "length": length})

    candidates.sort(key=lambda candidate: (float(candidate["score"]), float(candidate["length"])), reverse=True)
    return dedupe_anchor_candidates(candidates)[:max_candidates]


def attach_leader_candidates(
    items: list[InspectionItemV2],
    page_images: dict[int, Path],
) -> list[InspectionItemV2]:
    output = [item.model_copy(deep=True) for item in items]
    page_lines = {page: detect_page_lines(path) for page, path in page_images.items()}
    for item in output:
        detected = page_lines.get(item.page)
        if detected is None:
            continue
        width, height, lines = detected
        geometry = item.geometry
        pixel_bbox = [
            geometry.bbox[0] * geometry.page_width,
            geometry.bbox[1] * geometry.page_height,
            geometry.bbox[2] * geometry.page_width,
            geometry.bbox[3] * geometry.page_height,
        ] if len(geometry.bbox) == 4 else []
        candidates = candidates_from_lines(lines, width, height, pixel_bbox)
        geometry.anchor_candidates = [
            InspectionAnchorCandidateV2(
                point=[candidate["point"][0] / geometry.page_width, candidate["point"][1] / geometry.page_height],
                path=[
                    [point[0] / geometry.page_width, point[1] / geometry.page_height]
                    for point in candidate["path"]
                ],
                score=float(candidate["score"]),
            )
            for candidate in candidates
        ]
        confident = len(candidates) == 1 and float(candidates[0]["score"]) >= 0.75
        separated = (
            len(candidates) >= 2
            and float(candidates[0]["score"]) >= 0.75
            and float(candidates[0]["score"]) - float(candidates[1]["score"]) >= 0.15
        )
        if confident or separated:
            best = geometry.anchor_candidates[0]
            geometry.arrow_anchor = best.point
            geometry.leader_path = best.path
            geometry.association_ambiguous = False
            item.confidence.association = best.score
        elif candidates:
            geometry.association_ambiguous = True
            item.confidence.association = geometry.anchor_candidates[0].score
    return output


def distance_to_bbox(x: float, y: float, bbox: list[float]) -> float:
    left, top, right, bottom = bbox
    dx = max(left - x, 0.0, x - right)
    dy = max(top - y, 0.0, y - bottom)
    return hypot(dx, dy)


def point_inside_bbox(point: list[float], bbox: list[float]) -> bool:
    return bbox[0] <= point[0] <= bbox[2] and bbox[1] <= point[1] <= bbox[3]


def dedupe_anchor_candidates(candidates: list[dict[str, object]]) -> list[dict[str, object]]:
    unique: list[dict[str, object]] = []
    for candidate in candidates:
        point = candidate["point"]
        if any(hypot(point[0] - other["point"][0], point[1] - other["point"][1]) <= 12 for other in unique):
            continue
        unique.append(candidate)
    return unique
