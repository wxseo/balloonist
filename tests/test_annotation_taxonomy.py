from pathlib import Path

from fastapi.testclient import TestClient

from app import main
from app.models import GdtDimensionHit
from app.template_export import category_label


ROOT = Path(__file__).resolve().parents[1]


def test_app_config_exposes_the_canonical_gdt_catalog() -> None:
    payload = TestClient(main.app).get("/api/config").json()
    controls = {entry["key"]: entry for entry in payload["gdt_symbols"] if entry["kind"] == "control"}

    assert controls["straightness"]["symbols"][0] == "⏤"
    assert controls["position"]["aliases"] == ["@", "◆"]
    assert "profile_line" in controls
    assert "profile_surface" in controls


def test_index_embeds_the_canonical_gdt_catalog_for_offline_form_hydration() -> None:
    response = TestClient(main.app).get("/app")

    assert response.status_code == 200
    assert "__GDT_SYMBOL_CATALOG__" not in response.text
    assert 'id="gdt-symbol-catalog"' in response.text
    assert '"key": "position"' in response.text


def test_annotation_editor_includes_basic_dimension_datum_and_hole_detail_fields() -> None:
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    config = (ROOT / "static" / "annotation-form-config.js").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert '<option value="basic_dimension"' in html
    assert '<option value="datum"' in html
    for field_id in (
        "edit-hole-depth",
        "edit-hole-secondary-diameter",
        "edit-hole-secondary-depth",
        "edit-hole-countersink-angle",
    ):
        assert f'id="{field_id}"' in html
    assert 'basic_dimension: {' in config
    assert 'datum: {' in config
    assert "hydrateGdtSymbolConfig(config.gdt_symbols)" in script
    assert "hydrateGdtSymbolConfigFromDocument" in config
    assert "data-field-group=\"unit\"" in html


def test_quantity_linear_categories_use_the_linear_frontend_group() -> None:
    config = (ROOT / "static" / "annotation-form-config.js").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'quantity_linear: "linear"' in script
    assert 'quantity_linear_tolerance: "linear"' in script
    assert 'quantity_linear: "线性尺寸"' in config
    assert 'quantity_linear_tolerance: "线性尺寸"' in config
    assert 'quantity_linear: "数量线性"' not in config
    assert 'quantity_linear_tolerance: "数量线性公差"' not in config


def test_inferred_diameter_is_not_exposed_as_a_panel_category() -> None:
    config = (ROOT / "static" / "annotation-form-config.js").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert '["inferred_diameter", "推断直径"]' not in config
    assert 'inferred_diameter: "推断直径"' not in config
    assert 'if (hit.category === "inferred_diameter") {' in script
    assert 'hit.category = "diameter";' in script


def test_runtime_category_variants_use_the_fifteen_panel_groups() -> None:
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    for alias, group in {
        "quantity_diameter_tolerance": "diameter",
        "quantity_radius": "radius",
        "quantity_radius_tolerance": "radius",
        "geometric_datum_chain": "geometric_tolerance",
        "angularity": "geometric_tolerance",
        "circular_runout": "geometric_tolerance",
        "note": "other",
    }.items():
        assert f'{alias}: "{group}"' in script
    assert "categoryCell.textContent = categoryGroupLabel(hit);" in script
    assert "const category = categoryFilterGroupForHit(hit);" in script
    assert "const next = selections.get(categoryFilterGroupForHit(hit));" in script
    assert 'quantity_radius_tolerance: "radius_tolerance"' in script


def test_export_uses_the_same_top_level_category_names() -> None:
    assert category_label("quantity_radius_tolerance") == "半径"
    assert category_label("quantity_diameter_tolerance") == "直径"
    assert category_label("blind_hole") == "孔特征"
    assert category_label("position") == "几何公差"
    assert category_label("inclination") == "几何公差"
    assert category_label("runout") == "几何公差"
    assert category_label("process_note") == "工程标注"


def test_hole_detail_properties_round_trip_through_model() -> None:
    hit = GdtDimensionHit.model_validate(
        {
            "bubble_number": 1,
            "page": 1,
            "text": "沉孔 Φ10 / Φ18 深5 THRU",
            "category": "counterbore",
            "annotation_type": "hole",
            "nominal": "10",
            "source_text": "沉孔 Φ10 / Φ18 深5 THRU",
            "hole_type": "counterbore",
            "hole_depth_type": "thru",
            "hole_secondary_diameter": "18",
            "hole_secondary_depth": "5",
        }
    )

    assert hit.properties == {
        "hole_type": "counterbore",
        "hole_depth_type": "thru",
        "hole_secondary_diameter": "18",
        "hole_secondary_depth": "5",
    }
    assert "hole_secondary_diameter" not in hit.model_dump()


def test_diameter_rule_restores_ocr_zero_prefix_without_changing_linear_dimensions() -> None:
    base = {
        "bubble_number": 21,
        "page": 1,
        "text": "044.450",
        "category": "diameter",
        "nominal": "044.450",
        "unit": "mm",
        "bbox": [41.0, 336.0, 110.0, 345.0],
        "source_text": "044.450",
    }

    diameter = GdtDimensionHit.model_validate(base)
    linear = GdtDimensionHit.model_validate({**base, "category": "linear"})
    subunit = GdtDimensionHit.model_validate({**base, "text": "0.450", "nominal": "0.450"})

    assert diameter.text == "⌀44.450"
    assert diameter.nominal == "44.450"
    assert diameter.annotation_type == "diameter"
    assert linear.text == "044.450"
    assert linear.nominal == "044.450"
    assert subunit.text == "0.450"
    assert subunit.nominal == "0.450"

    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "diameterNominal.match(/^0([1-9]\\d{0,3}\\.\\d{3})$/)" in script
    assert "hit.text = `⌀${misreadDiameter[1]}`;" in script


def test_hole_features_support_limit_tolerances_in_the_editor() -> None:
    config = (ROOT / "static" / "annotation-form-config.js").read_text(encoding="utf-8")
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert "fields: { quantity: true, nominal: true, unit: true, tolerance: true, gdt: false, hole: true" in config
    assert 'for (const key of ["limit_upper", "limit_lower", "hole_note"]) {' in script
    assert 'case "hole":\n      return hit.text || `${quantity}孔 Φ${hit.nominal}`;' in script
    assert '"hole": "孔特征"' in (ROOT / "app" / "template_export.py").read_text(encoding="utf-8")
