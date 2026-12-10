import json
from types import SimpleNamespace

from app.models import GdtDimensionHit
from scripts.run_region_benchmark import _region_category_for_hit, _region_predictions, run_region_benchmark


def test_region_category_for_hit_maps_supported_callouts():
    base = {
        "bubble_number": 1,
        "page": 1,
        "text": "value",
        "bbox": [1, 2, 11, 12],
        "source_text": "value",
    }

    assert _region_category_for_hit(GdtDimensionHit(**base, category="position", gdt_symbol="⌖")) == "gdt_region"
    assert _region_category_for_hit(GdtDimensionHit(**base, category="roughness")) == "surface_roughness"
    assert _region_category_for_hit(GdtDimensionHit(**base, category="thread")) == "thread_callout"
    assert _region_category_for_hit(GdtDimensionHit(**base, category="process_note")) == "note"
    assert _region_category_for_hit(GdtDimensionHit(**base, category="diameter")) == "dimension_region"


def test_region_predictions_deduplicates_same_category_and_box():
    duplicate_box = [1, 2, 11, 12]
    result = SimpleNamespace(
        dimensions=[SimpleNamespace(bbox=duplicate_box)],
        tolerances=[],
        gdt_dimensions=[
            GdtDimensionHit(
                bubble_number=1,
                page=1,
                text="10",
                category="diameter",
                bbox=duplicate_box,
                source_text="10",
            )
        ],
        page_artifacts=[SimpleNamespace(page=1, segmentation_regions=[])],
    )

    predictions = _region_predictions(result)

    assert predictions == [
        {
            "id": "dimension-1",
            "category": "dimension_region",
            "score": 1.0,
            "bbox": duplicate_box,
        }
    ]


def test_region_predictions_do_not_treat_internal_dimension_boxes_as_text_regions():
    result = SimpleNamespace(
        dimensions=[],
        tolerances=[],
        gdt_dimensions=[],
        page_artifacts=[
            SimpleNamespace(
                page=1,
                segmentation_regions=[
                    SimpleNamespace(kind="dimension_box", bbox=[1, 2, 11, 12]),
                    SimpleNamespace(kind="table", bbox=[20, 20, 60, 60]),
                ],
            )
        ],
    )

    assert _region_predictions(result) == [
        {
            "id": "segment-1-2",
            "category": "table",
            "score": 1.0,
            "bbox": [20, 20, 60, 60],
        }
    ]


def test_region_benchmark_sample_filter_does_not_leak_between_loop_iterations(tmp_path):
    dataset_dir = tmp_path / "dataset"
    truth_dir = dataset_dir / "ground_truth"
    truth_dir.mkdir(parents=True)
    for sample_id in ("sample-a", "sample-b"):
        payload = {
            "sample_id": sample_id,
            "benchmark_split": "test",
            "annotations": [
                {
                    "id": f"{sample_id}-truth",
                    "category": "dimension_region",
                    "polygon": [[0, 0], [10, 0], [10, 10], [0, 10]],
                }
            ],
        }
        (truth_dir / f"{sample_id}.json").write_text(json.dumps(payload), encoding="utf-8")

    common = {
        "dataset_dir": dataset_dir,
        "predictions_dir": tmp_path / "predictions",
        "reports_root": tmp_path / "reports",
        "split": "test",
        "iou_threshold": 0.5,
        "provider": None,
        "evaluate_only": True,
        "force": False,
    }
    assert run_region_benchmark(**common, sample_id=None)["sample_count"] == 2
    assert run_region_benchmark(**common, sample_id="sample-b")["sample_count"] == 1
