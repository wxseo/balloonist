import json

from app.models import InspectionGeometryV2, InspectionItemV2
from app.training_feedback import append_training_feedback


def item(nominal: str) -> InspectionItemV2:
    return InspectionItemV2(
        id="item-1",
        page=1,
        kind="dimension",
        subtype="linear",
        raw_text=nominal,
        normalized_text=nominal,
        nominal=nominal,
        geometry=InspectionGeometryV2(page_width=100, page_height=100, bbox=[0.1, 0.1, 0.2, 0.2]),
    )


def test_changed_review_items_append_training_feedback(tmp_path) -> None:
    path = append_training_feedback("job123", "user123", [item("20")], [item("21")], output_dir=tmp_path)

    assert path is not None
    event = json.loads(path.read_text(encoding="utf-8"))
    assert event["changes"][0]["before"]["nominal"] == "20"
    assert event["changes"][0]["after"]["nominal"] == "21"


def test_unchanged_items_do_not_create_feedback_file(tmp_path) -> None:
    assert append_training_feedback("job123", "user123", [item("20")], [item("20")], output_dir=tmp_path) is None


def test_added_and_deleted_items_are_recorded(tmp_path):
    path = append_training_feedback('add', None, [], [item('20')], output_dir=tmp_path)
    assert json.loads(path.read_text())['changes'][0]['before'] is None
    path = append_training_feedback('delete', None, [item('20')], [], output_dir=tmp_path)
    assert json.loads(path.read_text())['changes'][0]['after'] is None
