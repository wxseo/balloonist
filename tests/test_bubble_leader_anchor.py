from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "static" / "app.js").read_text(encoding="utf-8")


def test_canvas_leader_ends_at_annotation_box_center() -> None:
    assert 'line.setAttribute("x2", `${targetCenter.x}`);' in SCRIPT
    assert 'line.setAttribute("y2", `${targetCenter.y}`);' in SCRIPT
    assert "callout._leaderTargetX = targetCenter.x;" in SCRIPT
    assert "callout._leaderTargetY = targetCenter.y;" in SCRIPT


def test_dragged_bubble_keeps_the_annotation_center_anchor() -> None:
    assert 'line.setAttribute("x2", `${callout._leaderTargetX}`);' in SCRIPT
    assert 'line.setAttribute("y2", `${callout._leaderTargetY}`);' in SCRIPT


def test_png_and_pdf_leaders_end_at_annotation_box_center() -> None:
    assert "drawExportLeader(ctx, bubbleEdge, targetCenter, exportScale);" in SCRIPT
    assert "pdfLeaderCommand(bubbleEdge, targetCenter, height, exportScale)" in SCRIPT
    assert "function lineRectIntersection" not in SCRIPT
    assert "function extendLineEndpoint" not in SCRIPT
