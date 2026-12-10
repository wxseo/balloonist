from app.layout import assign_layout_blocks
from app.models import SegmentationRegion, TextBox


def text_at(text: str, bbox: list[float]) -> TextBox:
    return TextBox(page=1, text=text, confidence=0.99, bbox=bbox)


FRAME = SegmentationRegion(kind="frame", bbox=[100, 100, 4000, 2800])
TITLE_TABLE = SegmentationRegion(kind="table", bbox=[2800, 2300, 4000, 2800])
VIEW_MISREAD_AS_TABLE = SegmentationRegion(kind="table", bbox=[600, 900, 1400, 1600])


def blocks(items: list[TextBox], regions: list[SegmentationRegion] | None) -> dict[str, str]:
    assigned = assign_layout_blocks(items, {1: regions} if regions is not None else None)
    return {item.text: item.block for item in assigned}


def test_dimensions_in_lower_half_of_frame_stay_in_body() -> None:
    items = [
        text_at("25,00", [2600, 2040, 2670, 2180]),  # lower-right quadrant, outside the title table
        text_at("DIN ISO 2768-m", [3000, 2500, 3400, 2540]),
        text_at("SCALE 1:1", [100, 2900, 300, 2940]),  # below the frame
        text_at("Click for more drawings", [1700, 40, 3200, 90]),  # above the frame
        text_at("12,00", [700, 1000, 780, 1040]),  # inside a view mis-detected as a table
    ]

    result = blocks(items, [FRAME, TITLE_TABLE, VIEW_MISREAD_AS_TABLE])

    assert result["25,00"] == "body"
    assert result["DIN ISO 2768-m"] == "title_block"
    assert result["SCALE 1:1"] == "title_block"
    assert result["Click for more drawings"] == "header"
    assert result["12,00"] == "body"


def test_without_frame_falls_back_to_position_heuristic() -> None:
    items = [
        text_at("body", [100, 20, 200, 60]),
        text_at("corner", [900, 900, 1000, 940]),
    ]

    result = blocks(items, None)

    assert result["body"] == "header"
    assert result["corner"] == "title_block"
