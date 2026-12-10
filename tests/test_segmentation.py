import cv2
import numpy as np

from app.segmentation import detect_frame_zone_regions, segment_drawing_regions


def test_segment_drawing_regions_detects_engineering_regions(tmp_path):
    image = np.full((700, 1000, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (40, 40), (960, 660), (0, 0, 0), 2)
    cv2.rectangle(image, (690, 545), (940, 650), (0, 0, 0), 2)
    cv2.rectangle(image, (710, 570), (920, 610), (0, 0, 0), 1)
    cv2.rectangle(image, (120, 160), (190, 182), (0, 0, 0), 1)
    cv2.rectangle(image, (300, 240), (370, 262), (0, 0, 0), 1)
    cv2.rectangle(image, (500, 320), (545, 342), (0, 0, 0), 1)
    cv2.rectangle(image, (560, 320), (610, 342), (0, 0, 0), 1)
    cv2.rectangle(image, (625, 320), (675, 342), (0, 0, 0), 1)
    path = tmp_path / "drawing.png"
    cv2.imwrite(str(path), image)

    regions = segment_drawing_regions(path)
    kinds = [region.kind for region in regions]

    assert "frame" in kinds
    assert "table" in kinds
    assert "gdt_frame" in kinds
    assert "dimension_box" in kinds


def test_detect_frame_zone_regions_uses_actual_nested_frame_lines():
    image = np.full((800, 1200, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (80, 60), (1120, 740), (0, 0, 0), 2)
    cv2.rectangle(image, (150, 90), (1060, 710), (0, 0, 0), 2)

    zones = detect_frame_zone_regions(image)

    assert [region.bbox for region in zones] == [
        [80.0, 60.0, 1120.0, 90.0],
        [80.0, 710.0, 1120.0, 740.0],
        [80.0, 90.0, 150.0, 710.0],
        [1060.0, 90.0, 1120.0, 710.0],
    ]


def test_detect_frame_zone_regions_requires_two_complete_frames():
    image = np.full((800, 1200, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (80, 60), (1120, 740), (0, 0, 0), 2)
    assert detect_frame_zone_regions(image) == []


def test_segment_drawing_regions_filters_labels_outside_single_frame(tmp_path):
    image = np.full((552, 865, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (20, 34), (862, 540), (0, 0, 0), 2)
    path = tmp_path / 'single-frame.png'
    cv2.imwrite(str(path), image)
    zones = [region.bbox for region in segment_drawing_regions(path) if region.kind == 'frame_zone']
    assert len(zones) == 4
    assert zones[0][3] >= 34
    assert zones[2][2] >= 20
    assert zones[2][2] < 30


def test_detect_frame_zone_regions_accepts_partial_border_lines():
    image = np.full((800, 1200, 3), 255, dtype=np.uint8)
    for x in (40, 60):
        cv2.line(image, (x, 40), (x, 760), (0, 0, 0), 1)
        cv2.line(image, (1200 - x, 40), (1200 - x, 760), (0, 0, 0), 1)
    for y in (30, 50, 660, 750, 770):
        cv2.line(image, (200, y), (800, y), (0, 0, 0), 1)
    zones = detect_frame_zone_regions(image)
    assert len(zones) == 4
    assert zones[2].bbox == [40.0, 50.0, 60.0, 750.0]


def test_detect_frame_zone_regions_includes_all_nested_border_lines():
    image = np.full((640, 640, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (2, 4), (632, 636), (0, 0, 0), 1)
    cv2.rectangle(image, (18, 12), (627, 629), (0, 0, 0), 1)
    cv2.rectangle(image, (23, 19), (622, 622), (0, 0, 0), 1)

    zones = detect_frame_zone_regions(image)

    assert [region.bbox for region in zones] == [
        [2.0, 4.0, 632.0, 19.0],
        [2.0, 622.0, 632.0, 636.0],
        [2.0, 19.0, 23.0, 622.0],
        [622.0, 19.0, 632.0, 622.0],
    ]


def test_floating_rectangle_cluster_is_a_part_view_not_a_table(tmp_path):
    image = np.full((700, 1000, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (40, 40), (960, 660), (0, 0, 0), 2)
    # Part outline with features, floating in the middle of the sheet (≥ 2% of the page, ≥ 2 rectangles).
    cv2.rectangle(image, (300, 200), (600, 450), (0, 0, 0), 2)
    cv2.rectangle(image, (320, 200), (360, 230), (0, 0, 0), 2)
    cv2.rectangle(image, (380, 200), (420, 230), (0, 0, 0), 2)
    path = tmp_path / "drawing.png"
    cv2.imwrite(str(path), image)
    assert "table" not in [region.kind for region in segment_drawing_regions(path)]


def test_thick_single_box_is_a_basic_dimension_not_a_feature_control_frame(tmp_path):
    image = np.full((700, 1000, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (40, 40), (960, 660), (0, 0, 0), 2)
    cv2.rectangle(image, (400, 300), (520, 360), (0, 0, 0), 6)  # one box drawn with a thick line
    path = tmp_path / "drawing.png"
    cv2.imwrite(str(path), image)
    kinds = [region.kind for region in segment_drawing_regions(path)]
    assert "gdt_frame" not in kinds
