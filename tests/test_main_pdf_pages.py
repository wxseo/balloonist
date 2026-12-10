import pytest
from fastapi import HTTPException

from app.main import parse_selected_pages


def test_parse_selected_pages_sorts_and_deduplicates() -> None:
    assert parse_selected_pages("4,2,4", 5) == [2, 4]


def test_parse_selected_pages_defaults_to_all_pages() -> None:
    assert parse_selected_pages(None, 3) == [1, 2, 3]


@pytest.mark.parametrize("value", ["", "0", "1,4", "one"])
def test_parse_selected_pages_rejects_invalid_selection(value: str) -> None:
    if value == "":
        assert parse_selected_pages(value, 3) == [1, 2, 3]
        return
    with pytest.raises(HTTPException):
        parse_selected_pages(value, 3)
