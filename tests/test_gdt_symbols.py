from app.gdt_symbols import gdt_symbol_catalog, load_gdt_symbols


def test_gdt_symbol_catalog_has_unique_control_tokens() -> None:
    controls = [entry for entry in gdt_symbol_catalog() if entry["kind"] == "control"]
    tokens = [token for entry in controls for token in [*entry["symbols"], *entry["aliases"]]]

    assert len(tokens) == len(set(tokens))
    assert not set("①②③④⑤⑥⑦⑧⑨") & set(tokens)


def test_gdt_symbol_catalog_keeps_controls_and_modifiers_separate() -> None:
    symbols = load_gdt_symbols()

    assert {symbol.kind for symbol in symbols} == {"control", "modifier", "auxiliary"}
    assert next(symbol for symbol in symbols if symbol.key == "position").aliases == ("@", "◆")


def test_gdt_symbol_catalog_exposes_the_y145_font_glyphs() -> None:
    catalog = {entry["key"]: entry for entry in gdt_symbol_catalog()}

    assert catalog["position"]["font_glyph"] == "¿"
    assert catalog["perpendicularity"]["font_glyph"] == "¼"
    assert catalog["modifier_mmc"]["font_glyph"] == "Ì"
    assert catalog["depth_symbol"]["kind"] == "auxiliary"
