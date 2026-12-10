from PIL import Image

from app.models import TextBox
from app.vision import crop_reader
from app.vision.crop_reader import (
    accept_vlm_text,
    clean_vlm_text,
    cluster_items,
    crop_annotation,
    is_uncertain,
    reread_page_items,
)


def box(text, bbox, confidence=0.99, page=1):
    return TextBox(page=page, text=text, bbox=bbox, confidence=confidence)


def page_image(tmp_path, size=(1000, 800)):
    path = tmp_path / "page.png"
    Image.new("RGB", size, "white").save(path)
    return path


def test_cluster_joins_same_line_fragments_and_stacked_deviations():
    items = [
        box("160,", [100, 100, 160, 130]),
        box("10", [165, 100, 195, 130]),  # same line, tiny gap -> one annotation
        box("35.36", [400, 100, 480, 130]),
        box("+0.03", [485, 92, 530, 110]),  # stacked deviations right of the main size
        box("-0.03", [485, 114, 530, 132]),
        box("20", [700, 400, 730, 430]),  # far away -> its own annotation
    ]
    assert cluster_items(items) == [[0, 1], [2, 3, 4], [5]]


def test_cluster_skips_notes_and_separates_rows_of_chain_dimensions():
    items = [
        box("未注倒角C0.5", [100, 100, 300, 130]),
        box("12", [100, 300, 130, 330]),
        box("30", [100, 345, 130, 375]),  # next row, gap 0.5 x text height -> separate
    ]
    assert cluster_items(items) == [[1], [2]]


def test_cluster_vertical_text_uses_reading_frame():
    # Vertical (rotated 90° CCW) stack: main size with deviations to its right in image space.
    items = [
        box("25.00", [100, 200, 130, 300]),
        box("+0.1", [134, 150, 150, 195]),
        box("50", [400, 200, 430, 260]),
    ]
    assert cluster_items(items) == [[0, 1], [2]]


def test_uncertain_mode_skips_clean_confident_horizontal_numbers():
    assert not is_uncertain([box("25.5", [0, 0, 60, 30], confidence=0.99)])
    assert is_uncertain([box("042", [0, 0, 60, 30], confidence=0.99)])  # ⌀ misread as 0
    assert is_uncertain([box("45%", [0, 0, 60, 30], confidence=0.99)])
    assert is_uncertain([box("25.5", [0, 0, 60, 30], confidence=0.8)])
    assert is_uncertain([box("25.5", [0, 0, 30, 60], confidence=0.99)])  # vertical
    assert is_uncertain([box("160,", [0, 0, 60, 30]), box("10", [62, 0, 90, 30])])


def test_crop_annotation_pads_upscales_and_turns_vertical_text_upright(tmp_path):
    image = Image.new("RGB", (1000, 800), "white")
    horizontal = crop_annotation(image, [100, 100, 200, 120], vertical=False)
    assert horizontal.height >= 64 and horizontal.width > horizontal.height
    vertical = crop_annotation(image, [100, 100, 120, 200], vertical=True)
    assert vertical.width > vertical.height  # rotated so the text reads left-to-right


def test_clean_vlm_text_fixes_line_dashes_and_cad_stroke_ones():
    assert clean_vlm_text("-63.5-") == "63.5"
    assert clean_vlm_text("-6.35 ±0.25") == "6.35 ±0.25"
    assert clean_vlm_text("⌀ 6|2.89±I.52") == "⌀ 612.89±1.52"
    assert clean_vlm_text("∅21,5±0,1") == "⌀21,5±0,1"
    assert clean_vlm_text("+0,02\n0,00") == "+0,02 0,00"
    assert clean_vlm_text("-0.20") == "-0.20"  # a lone negative deviation keeps its sign
    assert clean_vlm_text("`R10,00`") == "R10,00"


def test_accept_vlm_text_rejects_unrelated_or_runaway_replies():
    assert accept_vlm_text("042", "⌀42")
    assert accept_vlm_text("459", "45°")
    assert accept_vlm_text("0,10 160,", "160,10")
    assert not accept_vlm_text("25.4", "")
    assert not accept_vlm_text("25.4", "no text")
    assert not accept_vlm_text("25.4", "873")
    assert not accept_vlm_text("12", "1" * 60)


def test_reread_replaces_cluster_boxes_with_one_vlm_reading(tmp_path):
    path = page_image(tmp_path)
    items = [
        box("0,10", [165, 100, 210, 130]),
        box("160,", [100, 100, 160, 130]),
        box("TITLE", [600, 700, 700, 730]),
        box("P60", [400, 300, 460, 330]),
    ]
    replies = iter(["160,10", "⌀60"])
    result, stats = reread_page_items(path, items, mode="all", reader=lambda crop: next(replies), concurrency=1)
    assert [item.text for item in result] == ["160,10", "TITLE", "⌀60"]
    assert result[0].bbox == [100, 100, 210, 130]
    assert stats["sent"] == 2 and stats["replaced"] == 2 and stats["failed"] == 0


def test_reread_keeps_ocr_when_reply_is_rejected_or_reader_fails(tmp_path):
    path = page_image(tmp_path)
    items = [box("25.4", [100, 100, 160, 130]), box("12", [400, 300, 430, 330])]

    def reader(crop):
        if crop.width > 0 and reader.calls == 0:
            reader.calls += 1
            return "completely unrelated"
        raise TimeoutError("slow")

    reader.calls = 0
    result, stats = reread_page_items(path, items, mode="all", reader=reader, concurrency=1)
    assert [item.text for item in result] == ["25.4", "12"]
    assert stats["rejected"] == 1 and stats["failed"] == 1


def test_reread_gives_up_after_repeated_failures(tmp_path):
    path = page_image(tmp_path)
    items = [box(str(10 + i), [100, 40 * i + 10, 130, 40 * i + 30]) for i in range(0, 12, 2)]

    def reader(crop):
        raise ConnectionRefusedError("down")

    result, stats = reread_page_items(path, items, mode="all", reader=reader, concurrency=1)
    assert [item.text for item in result] == [item.text for item in items]
    assert "down" in stats["error"]


def test_reread_off_mode_and_uncertain_mode(tmp_path):
    path = page_image(tmp_path)
    items = [box("25.5", [100, 100, 160, 130]), box("042", [400, 300, 460, 330])]
    unchanged, stats = reread_page_items(path, items, mode="off", reader=lambda crop: "x")
    assert unchanged == items and stats["sent"] == 0
    result, stats = reread_page_items(path, items, mode="uncertain", reader=lambda crop: "⌀42", concurrency=1)
    assert [item.text for item in result] == ["25.5", "⌀42"]
    assert stats["sent"] == 1


def test_vlm_reader_uses_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(crop_reader.config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(crop_reader.config, "OCR_CACHE_ENABLED", True)
    monkeypatch.setattr("app.vision.vlm_assistant.VLM_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setattr("app.vision.vlm_assistant.VLM_MODEL", "test-vlm")
    calls = []

    def transport(url, payload, headers, timeout):
        calls.append(url)
        return "⌀42"

    read = crop_reader.make_vlm_reader(transport=transport)
    crop = Image.new("RGB", (80, 64), "white")
    assert read(crop) == "⌀42"
    assert read(crop) == "⌀42"
    assert len(calls) == 1
