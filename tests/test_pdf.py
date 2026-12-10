from pathlib import Path

from PIL import Image

from app.pdf import _split_pdf_line_chars, extract_pdf_text_items, pdf_to_images, render_pdf_preview


def write_text_pdf(
    path: Path,
    pages: list[tuple[float, float, list[str]]],
    rotations: list[int] | None = None,
) -> None:
    objects: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    page_refs: list[str] = []
    for page_index, (width, height, lines) in enumerate(pages):
        page_object = 4 + page_index * 2
        content_object = page_object + 1
        page_refs.append(f"{page_object} 0 R")
        commands = ["BT", "/F1 12 Tf", f"20 {height - 40:g} Td"]
        for line_index, line in enumerate(lines):
            if line_index:
                commands.append("0 -20 Td")
            escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.append(f"({escaped}) Tj")
        commands.append("ET")
        content = "\n".join(commands).encode("ascii")
        rotation = rotations[page_index] if rotations else 0
        rotation_entry = f" /Rotate {rotation}" if rotation else ""
        objects[page_object] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width:g} {height:g}]{rotation_entry} "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_object} 0 R >>"
        ).encode("ascii")
        objects[content_object] = f"<< /Length {len(content)} >>\nstream\n".encode("ascii") + content + b"\nendstream"
    objects[2] = f"<< /Type /Pages /Kids [{' '.join(page_refs)}] /Count {len(pages)} >>".encode("ascii")

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_number in range(1, max(objects) + 1):
        offsets.append(len(output))
        output.extend(f"{object_number} 0 obj\n".encode("ascii"))
        output.extend(objects[object_number])
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    path.write_bytes(output)


def test_extract_pdf_text_items_uses_text_layer(tmp_path: Path) -> None:
    pdf_path = tmp_path / "text-layer.pdf"
    write_text_pdf(
        pdf_path,
        [(200, 140, ["18.3 +/-0.03", "7.95 +/-0.04", "R3", "DATUM A", "DATUM B"])],
    )

    items_by_page = extract_pdf_text_items(pdf_path, dpi=144)

    assert 1 in items_by_page
    texts = [item.text for item in items_by_page[1]]
    assert "18.3 +/-0.03" in texts
    assert "7.95 +/-0.04" in texts
    first = items_by_page[1][0]
    assert first.page == 1
    assert first.confidence == 1.0
    assert first.bbox[0] >= 35


def test_pdf_line_is_split_by_character_positions_instead_of_text_order() -> None:
    chars: list[tuple[int, str, list[float]]] = []

    def add_text(text: str, left: float) -> None:
        for char in text:
            index = len(chars)
            if char != " ":
                chars.append((index, char, [left, 0, left + 7, 10]))
            else:
                chars.append((index, char, [left, 0, left, 0]))
            left += 8

    add_text("O 95.25", 0)
    add_text("O 85.09 ±0.076", 500)
    add_text("0-0.127", 65)
    add_text("O 69.85 ±0.127", 175)

    items = _split_pdf_line_chars([char for char in chars if char[1].strip()], page_number=3)

    assert [item.text for item in items] == [
        "O 95.25 0-0.127",
        "O 85.09 ±0.076",
        "O 69.85 ±0.127",
    ]
    assert items[0].bbox == [0, 0, 120, 10]
    assert items[0].bbox[2] < items[2].bbox[0]


def test_pdf_vertical_decimal_point_stays_with_its_number() -> None:
    items = _split_pdf_line_chars(
        [
            (0, "0", [0, 60, 24, 70]),
            (1, ".", [23.5, 50, 26.5, 52.5]),
            (2, "0", [0, 35, 24, 45]),
            (3, "2", [0, 20, 24, 30]),
            (5, "A", [0, 0, 24, 10]),
        ],
        page_number=1,
    )

    assert [(item.text, item.bbox) for item in items] == [("0.02 A", [0, 0, 26.5, 70])]


def test_selected_pdf_pages_keep_original_page_numbers(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "multi-page.pdf"
    write_text_pdf(
        pdf_path,
        [
            (
                300,
                200,
                [f"PAGE {page_number} 18.3 +/-0.03", "7.95 +/-0.04", "R3", "DATUM A", "DATUM B"],
            )
            for page_number in range(1, 4)
        ],
    )
    monkeypatch.setattr("app.pdf.OUTPUT_DIR", tmp_path / "output")

    images = pdf_to_images(pdf_path, "selected-pages", 72, selected_pages=[2, 3])
    text_items = extract_pdf_text_items(pdf_path, dpi=72, selected_pages=[2, 3])

    assert [path.name for path in images] == ["page-2.png", "page-3.png"]
    assert set(text_items) == {2, 3}
    assert all(item.page == page for page, items in text_items.items() for item in items)


def test_render_pdf_preview_returns_one_thumbnail_per_page(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "preview.pdf"
    write_text_pdf(pdf_path, [(300, 200, []), (200, 300, [])])
    monkeypatch.setattr("app.pdf.OUTPUT_DIR", tmp_path / "output")

    pages = render_pdf_preview(pdf_path, "preview123")

    assert [page.page for page in pages] == [1, 2]
    assert pages[0].thumbnail_url.endswith("/preview123/page-1.png")
    assert (tmp_path / "output" / "pdf-previews" / "preview123" / "page-2.png").exists()


def test_rotated_pdf_text_boxes_match_rendered_image_coordinates(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("app.pdf.OUTPUT_DIR", tmp_path / "output")
    expected_sizes = {0: (300, 200), 90: (200, 300), 180: (300, 200), 270: (200, 300)}

    for rotation, expected_size in expected_sizes.items():
        pdf_path = tmp_path / f"rotated-{rotation}.pdf"
        write_text_pdf(
            pdf_path,
            [(300, 200, ["18.3 +/-0.03", "7.95 +/-0.04", "R3", "DATUM A", "DATUM B"])],
            rotations=[rotation],
        )

        image_path = pdf_to_images(pdf_path, f"rotated-{rotation}", 72)[0]
        items = extract_pdf_text_items(pdf_path, dpi=72)[1]

        with Image.open(image_path) as image:
            assert image.size == expected_size
        for item in items:
            x0, y0, x1, y1 = item.bbox
            assert 0 <= x0 < x1 <= expected_size[0]
            assert 0 <= y0 < y1 <= expected_size[1]


A0_PT = (2383.94, 3370.39)  # 841 x 1189 mm
A1_PT = (1683.78, 2383.94)  # 594 x 841 mm
A3_PT = (841.89, 1190.55)  # 297 x 420 mm


def test_effective_render_dpi_keeps_small_sheets_and_caps_large_sheets() -> None:
    from math import ceil

    from app.pdf import effective_render_dpi

    assert effective_render_dpi(*A3_PT, dpi=300, max_pixels=50_000_000) == 300
    for width_pt, height_pt in (A1_PT, A0_PT):
        dpi = effective_render_dpi(width_pt, height_pt, dpi=300, max_pixels=50_000_000)
        assert 150 <= dpi < 300
        assert ceil(width_pt * dpi / 72) * ceil(height_pt * dpi / 72) <= 50_000_000
        # Highest DPI that fits: one step up must overflow the budget.
        assert ceil(width_pt * (dpi + 1) / 72) * ceil(height_pt * (dpi + 1) / 72) > 50_000_000


def test_large_sheet_renders_within_budget_and_text_coordinates_match(tmp_path: Path, monkeypatch) -> None:
    import app.pdf as pdf_module
    from app.ingest.vector_pdf import extract_vector_pdf_pages
    from app.pdf import resolve_page_render_dpis

    monkeypatch.setattr(pdf_module, "PDF_RENDER_MAX_PIXELS", 2_000_000)
    pdf_path = tmp_path / "a0-sheet.pdf"
    write_text_pdf(pdf_path, [(*A0_PT, ["20.00 +0.05/-0.02", "4X R5", "38 H12", "M8x1.25", "DATUM A"])])

    dpis = resolve_page_render_dpis(pdf_path, 300)
    assert dpis[1] < 300

    image_path = pdf_to_images(pdf_path, "a0-sheet", 300)[0]
    with Image.open(image_path) as image:
        width, height = image.size
    assert width * height <= 2_000_000
    assert abs(width - A0_PT[0] * dpis[1] / 72) <= 1
    assert abs(height - A0_PT[1] * dpis[1] / 72) <= 1

    text_items = extract_pdf_text_items(pdf_path, dpi=300)[1]
    vector_items = extract_vector_pdf_pages(pdf_path, dpi=300)[1].items
    for bbox in [item.bbox for item in text_items] + [item.bbox for item in vector_items]:
        assert 0 <= bbox[0] < bbox[2] <= width
        assert 0 <= bbox[1] < bbox[3] <= height
    # Text sits ~20pt from the left and ~40pt from the top in PDF space.
    expected_left = 20 * dpis[1] / 72
    assert any(abs(item.bbox[0] - expected_left) <= 4 for item in text_items)
    assert any(abs(item.bbox[0] - expected_left) <= 4 for item in vector_items)


def test_oversized_raster_upload_is_shrunk_to_pixel_budget(tmp_path, monkeypatch):
    from PIL import Image

    from app import pdf

    monkeypatch.setattr(pdf, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(pdf, "PDF_RENDER_MAX_PIXELS", 1_000_000)
    source = tmp_path / "scan.tif"
    Image.new("1", (2000, 1500), 1).save(source)
    out = pdf.normalize_image(source, "job")
    with Image.open(out) as image:
        assert image.mode == "RGB"
        assert image.width * image.height <= 1_000_000
        assert abs(image.width / image.height - 2000 / 1500) < 0.01
