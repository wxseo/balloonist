from app.models import GdtDimensionHit
from app.template_export import STANDARD_DATA_COLUMNS, _hit_row_values


def test_template_row_can_keep_source_page_for_merged_export() -> None:
    hit = GdtDimensionHit(
        bubble_number=2,
        page=3,
        text="18.3±0.03",
        category="linear",
        nominal="18.3",
        upper="0.03",
        lower="-0.03",
        bbox=[1, 2, 3, 4],
        source_text="18.3 +/-0.03",
    )

    merged_row = _hit_row_values(hit, STANDARD_DATA_COLUMNS, include_page=True)
    single_page_row = _hit_row_values(hit, STANDARD_DATA_COLUMNS, include_page=False)

    assert merged_row[-1] == "第 3 页"
    assert single_page_row[-1] == ""
