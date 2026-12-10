from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_annotation_quick_actions_are_rendered_with_tooltips() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")

    for action_id in ("annotation-add-standard", "annotation-edit", "annotation-delete"):
        assert f'id="{action_id}"' in html
    assert html.count("data-i18n-tooltip=") == 3


def test_annotation_quick_actions_are_connected_to_existing_workflows() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'annotationAddStandardButton?.addEventListener("click", startPanelAddAnnotation)' in script
    assert 'annotationEditButton?.addEventListener("click", () => startPanelRowAction("edit"))' in script
    assert 'annotationDeleteButton?.addEventListener("click", () => startPanelRowAction("delete"))' in script
