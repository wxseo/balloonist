from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "static" / "app.js").read_text(encoding="utf-8")


def test_recognized_gdt_symbol_controls_the_tolerance_category() -> None:
    assert "function normalizeRecognizedGdtCategory(hit)" in SCRIPT
    assert "gdtConfig?.symbolToCategory?.[symbol]" in SCRIPT
    assert "hit.category = symbolCategory;" in SCRIPT
    assert "hit.annotation_type = \"geometric_tolerance\";" in SCRIPT


def test_unknown_gdt_type_does_not_default_to_straightness() -> None:
    assert 'config.category === "geometric_tolerance" ? ""' in SCRIPT
