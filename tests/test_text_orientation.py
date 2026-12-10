import cv2
import numpy as np

from app.ocr import estimate_text_orientation


def test_estimate_text_orientation_returns_rotated_text_box() -> None:
    image = np.full((240, 240), 255, dtype=np.uint8)
    cv2.line(image, (63, 193), (153, 38), 0, 3)

    result = estimate_text_orientation(image, [50, 30, 166, 201])

    assert result is not None
    angle, bbox = result
    assert angle == -60
    assert bbox[2] - bbox[0] > bbox[3] - bbox[1]
    assert (bbox[0] + bbox[2]) / 2 == 108
    assert (bbox[1] + bbox[3]) / 2 == 115.5


def test_estimate_text_orientation_keeps_horizontal_text_unchanged() -> None:
    image = np.full((120, 240), 255, dtype=np.uint8)
    cv2.line(image, (30, 60), (210, 60), 0, 3)

    assert estimate_text_orientation(image, [20, 40, 220, 80]) is None


def test_estimate_text_orientation_ignores_small_line_boxes() -> None:
    image = np.full((100, 100), 255, dtype=np.uint8)
    cv2.line(image, (50, 20), (50, 70), 0, 3)

    assert estimate_text_orientation(image, [25, 15, 75, 75]) is None
