from __future__ import annotations

import pytest

from app.models import (
    GdtDimensionHit,
    InspectionGeometryV2,
    InspectionItemPatchV2,
    InspectionToleranceV2,
)
from app.vnext import (
    apply_inspection_item_patches,
    inspection_items_from_hits,
    inspection_items_to_hits,
)


def make_hit(**updates: object) -> GdtDimensionHit:
    payload = {
        "bubble_number": 1,
        "page": 1,
        "text": "⌀20±0.1",
        "category": "diameter_tolerance",
        "annotation_type": "diameter",
        "nominal": "20",
        "upper": "0.1",
        "lower": "-0.1",
        "unit": "mm",
        "bbox": [100, 50, 200, 90],
        "source_text": "⌀20±0.1",
        "properties": {},
    }
    payload.update(updates)
    return GdtDimensionHit.model_validate(payload)


def test_v2_round_trip_preserves_dimension_and_normalizes_geometry() -> None:
    item = inspection_items_from_hits([make_hit()], {1: (1000, 500)})[0]

    assert item.kind == "dimension"
    assert item.tolerance.type == "symmetric"
    assert item.geometry.bbox == [0.1, 0.1, 0.2, 0.18]
    # Default review_status is unset — annotations await human review.
    assert item.review_status is None

    restored = inspection_items_to_hits([item])[0]
    assert restored.nominal == "20"
    assert restored.upper == "0.1"
    assert restored.lower == "-0.1"
    assert restored.bbox == [100.0, 50.0, 200.0, 90.0]


def test_gdt_keeps_ordered_datums_and_legacy_conflict_evidence() -> None:
    gdt = make_hit(
        text="⌖|⌀0.1Ⓜ|A|BⓂ|C|",
        category="position",
        annotation_type="geometric_tolerance",
        nominal="0.1",
        upper=None,
        lower=None,
        gdt_symbol="⌖",
        datums="A BⓂ C",
        modifier="Ⓜ",
        properties={"legacy_conflict": True, "gdt_diameter_zone": True},
    )
    item = inspection_items_from_hits([gdt], {1: (1000, 500)})[0]

    assert item.kind == "gdt"
    assert [reference.datum for reference in item.gdt.datum_references] == ["A", "B", "C"]
    assert item.gdt.zone_shape == "diameter"
    # legacy_conflict is preserved as evidence but no longer toggles a review state.
    assert item.evidence.get("legacy_conflict") is True


def test_patch_revalidates_nested_models_and_marks_manual() -> None:
    item = inspection_items_from_hits([make_hit()], {1: (1000, 500)})[0]
    geometry = InspectionGeometryV2(
        page_width=1000,
        page_height=500,
        bbox=[0.2, 0.2, 0.3, 0.3],
        polygon=[[0.2, 0.2], [0.3, 0.2], [0.3, 0.3], [0.2, 0.3]],
        arrow_anchor=[0.4, 0.4],
    )
    patch = InspectionItemPatchV2(
        id=item.id,
        nominal="21",
        tolerance=InspectionToleranceV2(type="asymmetric", upper="0.2", lower="-0.1"),
        geometry=geometry,
        review_status="confirmed",
    )

    updated = apply_inspection_item_patches([item], [patch])[0]

    assert updated.nominal == "21"
    assert updated.tolerance.type == "asymmetric"
    assert updated.geometry.arrow_anchor == [0.4, 0.4]
    assert updated.review_status == "confirmed"
    assert updated.source == "manual"

    with pytest.raises(KeyError):
        apply_inspection_item_patches([item], [InspectionItemPatchV2(id="missing")])