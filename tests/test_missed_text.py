import cv2
import numpy as np

from app.models import SegmentationRegion, TextBox
from app.vision.missed_text import estimate_text_height, find_uncovered_text_groups, recover_missed_text


def drawing_with_labels(tmp_path):
    image = np.full((600, 900, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (10, 10), (890, 590), (0, 0, 0), 2)  # frame
    cv2.putText(image, "25.4", (100, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2)  # already OCR'd
    cv2.putText(image, "50", (400, 300), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2)  # missed by page OCR
    cv2.line(image, (100, 450), (800, 450), (0, 0, 0), 2)  # dimension line: too long to be a character
    cv2.circle(image, (700, 150), 3, (0, 0, 0), -1)  # dot: too small
    cv2.putText(image, "77", (700, 520), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2)  # inside an ignored table
    path = tmp_path / "page.png"
    cv2.imwrite(str(path), image)
    return path


REGIONS = [
    SegmentationRegion(kind="frame", bbox=[10, 10, 890, 590]),
    SegmentationRegion(kind="table", bbox=[650, 480, 890, 590]),
]
KNOWN = [TextBox(page=1, text="25.4", confidence=0.99, bbox=[98, 75, 170, 102])] * 3


def test_text_height_comes_from_numeric_ocr_boxes():
    assert estimate_text_height(KNOWN, (600, 900)) == 27
    assert estimate_text_height([], (600, 900)) == 12


def test_only_uncovered_character_clusters_outside_ignored_regions_are_candidates(tmp_path):
    gray = cv2.imread(str(drawing_with_labels(tmp_path)), cv2.IMREAD_GRAYSCALE)
    groups = find_uncovered_text_groups(gray, KNOWN, REGIONS, text_height=27)
    assert len(groups) == 1
    x1, y1, x2, y2 = groups[0]
    assert 395 <= x1 and x2 <= 450 and 270 <= y1 and y2 <= 305  # the "50"


def test_recovered_text_gets_a_page_box_and_low_confidence_or_digitless_reads_are_dropped(tmp_path):
    path = drawing_with_labels(tmp_path)

    def ocr(array):
        h, w = array.shape[:2]
        return [TextBox(page=1, text="50", confidence=0.95, bbox=[w * 0.25, h * 0.25, w * 0.75, h * 0.75])]

    items, stats = recover_missed_text(path, KNOWN, REGIONS, 1, ocr=ocr)
    assert stats["groups"] == 1 and stats["recovered"] == 1
    recovered = items[-1]
    assert recovered.text == "50" and recovered.page == 1
    assert 380 <= recovered.bbox[0] < recovered.bbox[2] <= 470

    for reply in ([TextBox(page=1, text="—", confidence=0.99, bbox=[0, 0, 5, 5])], [TextBox(page=1, text="50", confidence=0.4, bbox=[0, 0, 5, 5])]):
        items, stats = recover_missed_text(path, KNOWN, REGIONS, 1, ocr=lambda array, reply=reply: reply)
        assert stats["recovered"] == 0 and len(items) == len(KNOWN)
