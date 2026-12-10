"""Annotation-level crop re-read: RapidOCR finds where the text is, a VLM reads what it says.

Generic OCR misreads drawing symbols (⌀→0/Q/P, °→9/%), splits decimal-comma numbers ("160," + "10") and
returns each line of a stacked tolerance as its own box. Here the OCR boxes of one annotation are grouped
(same-line fragments + stacked deviation lines), the group is cropped from the page at native resolution,
turned upright if vertical, and transcribed by an OpenAI-compatible VLM (VLM_BASE_URL). The reply replaces
the group's OCR boxes; the OCR text is kept whenever the VLM fails or its reply looks unrelated.

Measured on cropped annotations (eDOCr2 + four customer vector PDFs, Qwen3-VL-8B 4-bit local): reading
accuracy ~94% vs ~54–70% for RapidOCR. See benchmarks/reports/edocr2-rapidocr-miss-attribution.md.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import time
from typing import Callable

from PIL import Image

from app import config
from app.extractors import _reading_frame, is_vertical_bbox
from app.models import TextBox
from app.vision.vlm_assistant import VlmTransport, call_openai_vlm_text

PROMPT_VERSION = "crop-reread-v3"
CROP_READ_PROMPT = (
    "This image is a crop from a mechanical engineering drawing. It contains one dimension annotation, "
    "possibly rotated. Transcribe the annotation text exactly as printed. Keep decimal commas as commas. "
    "Use these symbols: ⌀ for diameter, ° for degrees, ± for plus-minus, x for multiplication (e.g. 2x). "
    "If there are stacked upper/lower tolerances, write the main value then the upper then the lower deviation, "
    "separated by spaces. Ignore dimension lines, arrows and partial strokes at the crop border. "
    "Write ± only if the ± sign is printed; when the deviations are stacked and one of them is 0, keep the 0 "
    "(e.g. '⌀10 +0.1 0'). If the image shows no dimension text (only lines, shapes, symbols or hatching), "
    "output NONE. Output only the annotation text, nothing else."
)

MAX_CLUSTER_ITEMS = 5
MIN_CROP_SHORT_SIDE = 64
MAX_CROP_LONG_SIDE = 1280
CJK_RE = re.compile(r"[㐀-鿿]")
LETTER_RE = re.compile(r"[A-Za-z]")
DIGIT_RE = re.compile(r"\d")
PLAIN_NUMBER_RE = re.compile(r"^[1-9]\d*(?:[.,]\d+)?$")
# CAD fonts draw "1" as a bare stroke the VLM reads as "|" or "I" ("6|2.89", "±I.52").
STROKE_ONE_RE = re.compile(r"(?<=[\d±R\s.])[|I](?=[\d.])|(?<=\d)[|I](?=\s|$)")
# A dimension line touching the text is read as a leading/trailing dash ("-63.5-"); sizes are never negative.
LEADING_LINE_DASH_RE = re.compile(r"^-\s*(?=(?:\d+\s*[xX×]\s*)?[⌀ΦØR]?\s*[1-9])")

CropReaderFn = Callable[[Image.Image], str | None]


def is_rereadable(item: TextBox) -> bool:
    """Dimension-like OCR text: has digits, short, no CJK notes or long words."""
    text = item.text.strip()
    return (
        len(item.bbox) == 4
        and bool(DIGIT_RE.search(text))
        and len(text) <= 40
        and not CJK_RE.search(text)
        and len(LETTER_RE.findall(text)) <= 6
    )


def _text_height(bbox: list[float], vertical: bool) -> float:
    return max(1.0, (bbox[2] - bbox[0]) if vertical else (bbox[3] - bbox[1]))


def _connected(a: TextBox, b: TextBox) -> bool:
    vertical = is_vertical_bbox(a.bbox)
    if vertical != is_vertical_bbox(b.bbox):
        return False
    ha, hb = _text_height(a.bbox, vertical), _text_height(b.bbox, vertical)
    if not 0.4 <= ha / hb <= 2.5:
        return False
    height = max(ha, hb)
    a0, a1, c0, c1 = _reading_frame(a.bbox, vertical)
    b0, b1, d0, d1 = _reading_frame(b.bbox, vertical)
    along_gap = max(b0 - a1, a0 - b1)
    across_gap = max(d0 - c1, c0 - d1)
    # Same-line fragments ("160," + "10", "2x" + "⌀4.80") or stacked deviation / limit lines.
    return along_gap <= 0.6 * height and across_gap <= 0.25 * height


def cluster_items(items: list[TextBox]) -> list[list[int]]:
    """Group indices of re-readable boxes that belong to one annotation (union-find over neighbours)."""
    candidates = [index for index, item in enumerate(items) if is_rereadable(item)]
    parent = {index: index for index in candidates}

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for position, first in enumerate(candidates):
        for second in candidates[position + 1 :]:
            if items[first].page == items[second].page and _connected(items[first], items[second]):
                parent[find(first)] = find(second)
    groups: dict[int, list[int]] = {}
    for index in candidates:
        groups.setdefault(find(index), []).append(index)
    clusters: list[list[int]] = []
    for members in groups.values():
        if len(members) > MAX_CLUSTER_ITEMS:  # a run-away chain (table, dense chain dims): read boxes one by one
            clusters.extend([member] for member in members)
        else:
            clusters.append(sorted(members))
    return sorted(clusters, key=lambda members: members[0])


def union_bbox(boxes: list[list[float]]) -> list[float]:
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def _area(bbox: list[float]) -> float:
    return max(0.0, bbox[2] - bbox[0]) * max(0.0, bbox[3] - bbox[1])


def _inside(inner: list[float], outer: list[float], ratio: float = 0.8) -> bool:
    x1, y1 = max(inner[0], outer[0]), max(inner[1], outer[1])
    x2, y2 = min(inner[2], outer[2]), min(inner[3], outer[3])
    return max(0.0, x2 - x1) * max(0.0, y2 - y1) >= ratio * max(1e-6, _area(inner))


def is_uncertain(members: list[TextBox]) -> bool:
    """Worth a VLM call in "uncertain" mode: multi-box, vertical, single-digit (truncation risk), low confidence or non-plain."""
    if len(members) > 1 or any(is_vertical_bbox(item.bbox) for item in members):
        return True
    item = members[0]
    text = item.text.strip()
    if len(text) == 1 and text.isdigit():
        return True
    if item.confidence is not None and item.confidence < 0.95:
        return True
    return not PLAIN_NUMBER_RE.fullmatch(text)


def crop_annotation(image: Image.Image, bbox: list[float], vertical: bool) -> Image.Image | None:
    x1, y1, x2, y2 = bbox
    pad = max(6.0, 0.3 * min(x2 - x1, y2 - y1))
    box = (
        max(0, int(x1 - pad)),
        max(0, int(y1 - pad)),
        min(image.width, int(x2 + pad + 0.999)),
        min(image.height, int(y2 + pad + 0.999)),
    )
    if box[2] - box[0] < 4 or box[3] - box[1] < 4:
        return None
    crop = image.crop(box)
    short, long = min(crop.size), max(crop.size)
    scale = 1.0
    if short < MIN_CROP_SHORT_SIDE:
        scale = MIN_CROP_SHORT_SIDE / short
    if long * scale > MAX_CROP_LONG_SIDE:
        scale = MAX_CROP_LONG_SIDE / long
    if scale != 1.0:
        crop = crop.resize((max(1, round(crop.width * scale)), max(1, round(crop.height * scale))), Image.LANCZOS)
    # Aligned-system vertical dimensions read bottom-to-top; rotate clockwise so the VLM sees upright text.
    return crop.transpose(Image.ROTATE_270) if vertical else crop


def clean_vlm_text(text: str | None) -> str:
    value = (text or "").strip().strip("`'\"").strip()
    value = re.sub(r"\s+", " ", value).replace("∅", "⌀")
    value = STROKE_ONE_RE.sub("1", value)
    value = LEADING_LINE_DASH_RE.sub("", value)
    return re.sub(r"\s*-$", "", value).strip()


def accept_vlm_text(ocr_text: str, vlm_text: str) -> bool:
    """Reject empty, runaway or unrelated replies (hallucinations); the OCR text is kept instead."""
    if not vlm_text or vlm_text.upper().startswith("NONE") or len(vlm_text) > max(48, 3 * len(ocr_text) + 8):
        return False
    vlm_digits = "".join(DIGIT_RE.findall(vlm_text))
    ocr_digits = "".join(DIGIT_RE.findall(ocr_text))
    if not vlm_digits:
        return False
    return not ocr_digits or SequenceMatcher(None, ocr_digits, vlm_digits).ratio() >= 0.34


def _cache_path(crop: Image.Image, model: str) -> Path:
    buffer = BytesIO()
    crop.save(buffer, format="PNG")
    digest = hashlib.sha256(buffer.getvalue() + f"|{model}|{PROMPT_VERSION}".encode()).hexdigest()
    return config.CACHE_DIR / "crop-vlm" / f"{digest}.json"


def make_vlm_reader(
    transport: VlmTransport | None = None,
    timeout: float | None = None,
    *,
    base_url: str = "",
    model: str = "",
) -> CropReaderFn:
    eff_model = (model or config.VLM_MODEL).strip()
    def read(crop: Image.Image) -> str | None:
        cache_path = _cache_path(crop, eff_model) if config.OCR_CACHE_ENABLED else None
        if cache_path is not None and cache_path.is_file():
            return json.loads(cache_path.read_text(encoding="utf-8")).get("text")
        text = call_openai_vlm_text(
            crop,
            CROP_READ_PROMPT,
            base_url=base_url,
            model=model,
            timeout=float(timeout or config.VLM_CROP_TIMEOUT_SECONDS),
            max_tokens=48,
            transport=transport,
        )
        if cache_path is not None and text is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps({"text": text}, ensure_ascii=False), encoding="utf-8")
        return text

    return read


def reread_page_items(
    image_path: Path,
    items: list[TextBox],
    *,
    mode: str | None = None,
    reader: CropReaderFn | None = None,
    concurrency: int | None = None,
    max_crops: int | None = None,
    base_url: str = "",
    model: str = "",
) -> tuple[list[TextBox], dict]:
    """Replace annotation OCR boxes with VLM readings of their crops. Returns (items, stats)."""
    mode = mode or config.VLM_CROP_REREAD
    stats = {"mode": mode, "clusters": 0, "sent": 0, "replaced": 0, "rejected": 0, "failed": 0, "skipped": 0, "seconds": 0.0}
    if mode == "off" or not items or not image_path.is_file():
        return items, stats
    started = time.monotonic()
    clusters = cluster_items(items)
    stats["clusters"] = len(clusters)
    selected = [members for members in clusters if mode == "all" or is_uncertain([items[i] for i in members])]
    # A fragment lying inside a bigger annotation's box (a small stacked "0" next to "2x⌀19,9 -0,1") is read
    # as part of that annotation; reading it alone only invites a hallucinated neighbour reading.
    union_boxes = [union_bbox([items[i].bbox for i in members]) for members in selected]
    selected = [
        members
        for position, members in enumerate(selected)
        if not any(
            other != position and _area(union_boxes[other]) > _area(union_boxes[position]) and _inside(union_boxes[position], union_boxes[other])
            for other in range(len(selected))
        )
    ]
    limit = max_crops or config.VLM_CROP_MAX_PER_PAGE
    stats["skipped"] = max(0, len(selected) - limit)
    selected = selected[:limit]

    with Image.open(image_path) as source:
        page_image = source.convert("RGB")
    jobs = []
    for members in selected:
        boxes = [items[i].bbox for i in members]
        bbox = union_bbox(boxes)
        vertical = any(is_vertical_bbox(box) for box in boxes) and (bbox[3] - bbox[1]) > (bbox[2] - bbox[0])
        crop = crop_annotation(page_image, bbox, vertical)
        if crop is not None:
            jobs.append((members, bbox, crop))
    stats["sent"] = len(jobs)

    read = reader or make_vlm_reader(base_url=base_url, model=model)
    consecutive_failures = 0

    def run(job):
        try:
            return read(job[2]), None
        except Exception as exc:  # network / server errors must never fail the job
            return None, exc

    replacements: dict[int, TextBox] = {}
    removed: set[int] = set()
    with ThreadPoolExecutor(max_workers=max(1, concurrency or config.VLM_CROP_CONCURRENCY)) as pool:
        for (members, bbox, _), (reply, error) in zip(jobs, pool.map(run, jobs)):
            if error is not None or reply is None:
                stats["failed"] += 1
                consecutive_failures += 1
                if consecutive_failures >= 3 and stats["replaced"] == 0 and stats["rejected"] == 0:
                    stats["error"] = str(error or "empty reply")[:200]
                    pool.shutdown(wait=False, cancel_futures=True)
                    break
                continue
            consecutive_failures = 0
            ocr_text = " ".join(items[i].text for i in members)
            text = clean_vlm_text(reply)
            if not accept_vlm_text(ocr_text, text):
                stats["rejected"] += 1
                continue
            confidences = [items[i].confidence for i in members if items[i].confidence is not None]
            replacements[members[0]] = TextBox(
                page=items[members[0]].page,
                text=text,
                confidence=max(confidences) if confidences else None,
                bbox=bbox,
                block=items[members[0]].block,
            )
            removed.update(members[1:])
            # Leftover fragments inside the re-read annotation are now part of its text.
            removed.update(
                index
                for index, item in enumerate(items)
                if index not in members and len(item.bbox) == 4 and _inside(item.bbox, bbox) and _area(item.bbox) < _area(bbox)
            )
            stats["replaced"] += 1
    stats["seconds"] = round(time.monotonic() - started, 2)
    result = [replacements.get(index, item) for index, item in enumerate(items) if index not in removed]
    return result, stats
