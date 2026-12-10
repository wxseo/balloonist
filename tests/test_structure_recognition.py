from PIL import Image, ImageDraw
import pytest

from app import model_recognition as recognition
from app.characteristics import gdt_from_characteristics
from app.models import OcrOptions, TextBox
from app.structure_recognition import assemble_candidate, gdt_cells, tolerance_parts
from app.vnext import inspection_item_from_hit


def frame(rows=1):
    image = Image.new("RGB", (240, 50 * rows + 10), "white")
    draw = ImageDraw.Draw(image)
    for y in range(5, 50 * rows + 6, 50):
        draw.line((5, y, 235, y), fill="black", width=2)
    for x in (5, 65, 175, 235):
        draw.line((x, 5, x, 50 * rows + 5), fill="black", width=2)
    return image


def stacked():
    image = Image.new("RGB", (160, 60), "white")
    draw = ImageDraw.Draw(image)
    for box in [(8,16,20,45), (28,16,40,45), (72,5,82,18),
                (89,5,99,18), (72,40,82,53), (89,40,99,53)]:
        draw.rectangle(box, fill="black")
    return image


@pytest.mark.parametrize("rows", [1, 2])
def test_frame_order(rows):
    cells = gdt_cells(frame(rows))
    assert [(c['row'], c['column']) for c in cells] == [(r, c) for r in range(rows) for c in range(3)]


def test_blank_and_open_frame_rejected():
    blank = Image.new("RGB", (240, 100), "white")
    assert not gdt_cells(blank)
    assert not tolerance_parts(blank)
    image = frame()
    ImageDraw.Draw(image).rectangle((0, 0, 239, 9), fill="white")
    assert not gdt_cells(image)


def test_stacked_geometry_and_single_line_negative():
    assert [p['role'] for p in tolerance_parts(stacked())] == ['nominal', 'upper', 'lower']
    image = Image.new("RGB", (160, 60), "white")
    draw = ImageDraw.Draw(image)
    for x in (10, 30, 50, 90):
        draw.rectangle((x, 15, x + 10, 40), fill="black")
    assert not tolerance_parts(image)


@pytest.mark.parametrize("upper,lower,status", [
    ('+0.02', '-0.01', 'valid_candidate'), ('0.02', '-0.01', 'missing_sign_or_invalid_deviation'),
    ('-0.02', '+0.01', 'invalid_deviation_order'), ('+0.02', '0.00', 'valid_candidate'),
])
def test_signed_tolerance_validation(upper, lower, status):
    parts = [{'role': role, 'text': text} for role, text in zip(
        ('nominal', 'upper', 'lower'), ('⌀6.5', upper, lower))]
    assert assemble_candidate('dimension_callout', parts)['parse_status'] == status


def test_pipeline_preserves_baseline_and_propagates_candidate(tmp_path, monkeypatch):
    monkeypatch.setattr(recognition, "PILOT_REVIEW_ONLY", False)
    image = stacked()
    path = tmp_path / 'page.png'
    image.save(path)
    region = recognition.DetectedRegion([[0,0],[160,0],[160,60],[0,60]], .99)
    outputs = iter(['6.5', '+0.02', '-0.01'])
    monkeypatch.setattr(recognition, 'recognize_with_timeout', lambda *args: [
        TextBox(page=1, text=next(outputs), bbox=[0,0,10,10], confidence=.99)])
    items, diagnostics = recognition.recognize_detected_regions(path, 1, [region],
        [TextBox(page=1, text='6.5', bbox=[10,15,40,45], confidence=.99)],
        OcrOptions(provider='mock'), model_version='test')
    assert items[0].nominal == '6.5'
    assert items[0].upper is None  # no silent overwrite
    # review_status is unset — annotations await human review.
    assert items[0].review_status is None
    hit = gdt_from_characteristics(items)[0]
    candidate = hit.properties['structure_candidate']
    assert candidate['fields']['upper'] == '+0.02'
    assert candidate['different_from_baseline']
    assert diagnostics['ocr_calls'] == 3
    for part in candidate['parts']:
        assert len(part['polygon']) == 4
        assert all(0 <= x <= 160 and 0 <= y <= 60 for x, y in part['polygon'])
    v2 = inspection_item_from_hit(hit, {1:(160,60)})
    assert v2.review_status is None
    assert v2.evidence.get('legacy_conflict') is None  # review_reasons removed; evidence only.


def test_cloud_no_extra_calls_and_failure_falls_back(tmp_path, monkeypatch):
    region = recognition.DetectedRegion([[0,0],[160,0],[160,60],[0,60]], .99)
    def fail(*args):
        raise TimeoutError('test')
    monkeypatch.setattr(recognition, 'recognize_with_timeout', fail)
    result, calls = recognition.recognize_structure_candidate(stacked(), 1, region,
        OcrOptions(provider='cloud_baidu'), tmp_path, 1, baseline_text='6.5')
    assert calls == 0
    assert result['recognition_source'] == 'existing_text_boxes'
    assert all(part['text'] == '' for part in result['parts'])
    result, calls = recognition.recognize_structure_candidate(stacked(), 1, region,
        OcrOptions(provider='mock'), tmp_path, 1, baseline_text='6.5')
    assert calls == 1
    assert result['status'] == 'failed'
    assert result['baseline_text'] == '6.5'


def test_gdt_candidate_preserves_cell_order(tmp_path, monkeypatch):
    image = frame(2)
    region = recognition.DetectedRegion([[0,0],[240,0],[240,110],[0,110]], .99, 'gdt_frame')
    outputs = iter(['⌖', '⌀0.2', 'A', '⌖', '0.1', 'BⓂ'])
    monkeypatch.setattr(recognition, 'recognize_with_timeout', lambda *args: [
        TextBox(page=1, text=next(outputs), bbox=[0,0,5,5], confidence=.9)])
    candidate, calls = recognition.recognize_structure_candidate(image, 1, region,
        OcrOptions(provider='mock'), tmp_path, 1, baseline_text='original')
    assert calls == 6
    assert candidate['text'] == '⌖ | ⌀0.2 | A\n⌖ | 0.1 | BⓂ'
    assert candidate['parse_status'] == 'requires_symbol_validation'


def test_gdt_cells_skips_margin_line_and_supports_narrower_second_row():
    image = Image.new("RGB", (200, 112), "white")
    draw = ImageDraw.Draw(image)
    # Stray horizontal neighbor line in top margin (y=1) should not abort cell splitting.
    draw.line((0, 1, 199, 1), fill="black", width=1)
    # Row 0: 3 cells spanning x=4..188
    draw.line((4, 5, 188, 5), fill="black", width=2)
    draw.line((4, 55, 188, 55), fill="black", width=2)
    for x in (4, 54, 138, 188):
        draw.line((x, 5, x, 55), fill="black", width=2)
    # Row 1: narrower 2 cells spanning x=4..114
    draw.line((4, 105, 114, 105), fill="black", width=2)
    for x in (4, 54, 114):
        draw.line((x, 55, x, 105), fill="black", width=2)

    cells = gdt_cells(image)
    assert [(c["row"], c["column"]) for c in cells] == [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)]


def test_cloud_reuses_only_contained_boxes(tmp_path, monkeypatch):
    image = frame()
    region = recognition.DetectedRegion([[0,0],[240,0],[240,60],[0,60]], .99, 'gdt_frame')
    def no_call(*args):
        raise AssertionError('cloud must not be called')
    monkeypatch.setattr(recognition, 'recognize_with_timeout', no_call)
    candidate, calls = recognition.recognize_structure_candidate(image, 1, region,
        OcrOptions(provider='cloud_baidu'), tmp_path, 1, baseline_text='⌖0.2A', baseline_items=[
            TextBox(page=1, text='⌖', bbox=[20,20,40,35]),
            TextBox(page=1, text='0.2', bbox=[90,20,130,35]),
            TextBox(page=1, text='A', bbox=[190,20,210,35]),
            TextBox(page=1, text='whole region', bbox=[5,5,235,55]),
        ])
    assert calls == 0
    assert candidate['text'] == '⌖ | 0.2 | A'
