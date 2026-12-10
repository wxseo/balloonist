from app.miss_detection import find_suspected_misses
from app.models import InspectionGeometryV2, InspectionItemV2, TextBox


def test_uncovered_engineering_ocr_is_flagged_but_title_block_is_not() -> None:
    covered = InspectionItemV2(
        id="covered",
        page=1,
        kind="dimension",
        subtype="diameter",
        raw_text="⌀20",
        normalized_text="⌀20",
        nominal="20",
        geometry=InspectionGeometryV2(page_width=1000, page_height=500, bbox=[0.1, 0.1, 0.2, 0.2]),
    )
    ocr_items = [
        TextBox(page=1, text="⌀20", confidence=0.99, bbox=[100, 50, 200, 100]),
        TextBox(page=1, text="R5", confidence=0.95, bbox=[400, 200, 450, 230]),
        TextBox(page=1, text="DWG 12345", confidence=0.99, bbox=[700, 400, 850, 430], block="title_block"),
    ]

    misses = find_suspected_misses(ocr_items, [covered])

    assert [miss["text"] for miss in misses] == ["R5"]
