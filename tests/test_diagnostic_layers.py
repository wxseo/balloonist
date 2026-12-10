from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
STYLES = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")


def test_workbench_exposes_diagnostic_layer_toggle_and_legend() -> None:
    assert 'id="toggle-diagnostics"' in INDEX
    assert 'class="diagnostic-legend"' in INDEX
    assert "diagnostic-detector" in INDEX
    assert "diagnostic-success" in INDEX
    assert "diagnostic-failed" in INDEX
    assert "diagnostic-local" in INDEX


def test_diagnostic_canvas_uses_requested_layer_styles() -> None:
    assert 'diagnosticCanvas.className = "diagnostic-canvas"' in SCRIPT
    assert 'detector: { color: "#5AA7FF", dash: [8, 5] }' in SCRIPT
    assert 'success: { color: "#00A86D", dash: [] }' in SCRIPT
    assert 'failed: { color: "#E1B34F", dash: [] }' in SCRIPT
    assert 'local_candidates: { color: "#8B5CF6", dash: [8, 5] }' in SCRIPT
    assert '["local_candidates", "success", "failed", "detector"]' in SCRIPT
    assert ".hide-diagnostics .diagnostic-canvas" in STYLES
