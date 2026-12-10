from app.symbol_benchmarking import SymbolDetectionItem
from scripts.analyze_region_benchmark import EvidenceBox, _classify_miss, _match_items


def item(item_id, category, bbox):
    return SymbolDetectionItem(
        item_id=item_id,
        sample_id="sample",
        category=category,
        bbox=bbox,
    )


def test_match_items_requires_category_when_requested():
    truth = [item("truth", "dimension_region", (0, 0, 10, 10))]
    predictions = [item("prediction", "gdt_region", (0, 0, 10, 10))]

    matches, unmatched_truth, unmatched_predictions = _match_items(
        truth,
        predictions,
        iou_threshold=0.5,
        require_category=True,
    )

    assert matches == []
    assert unmatched_truth == {0}
    assert unmatched_predictions == {0}


def test_classify_miss_distinguishes_ocr_miss_from_rule_filter():
    truth = item("truth", "dimension_region", (0, 0, 10, 10))

    reason, _ = _classify_miss(
        truth,
        [],
        processing_error="",
        workbook_exists=True,
        ocr_boxes=[],
        candidate_boxes=[],
        iou_threshold=0.5,
    )
    assert reason == "ocr_not_detected"

    reason, detail = _classify_miss(
        truth,
        [],
        processing_error="",
        workbook_exists=True,
        ocr_boxes=[EvidenceBox((1, 1, 9, 9), "10")],
        candidate_boxes=[
            EvidenceBox(
                (1, 1, 9, 9),
                "10",
                "rejected",
                "plain_precision_context_rejected",
                "context filter",
            )
        ],
        iou_threshold=0.5,
    )
    assert reason == "rule_filtered"
    assert "rejected relevant candidate" in detail


def test_classify_miss_prioritizes_timeout_and_bbox_mismatch():
    truth = item("truth", "dimension_region", (0, 0, 10, 10))
    prediction = item("prediction", "dimension_region", (7, 0, 17, 10))

    reason, _ = _classify_miss(
        truth,
        [prediction],
        processing_error="",
        workbook_exists=True,
        ocr_boxes=[],
        candidate_boxes=[],
        iou_threshold=0.5,
    )
    assert reason == "bbox_mismatch"

    reason, _ = _classify_miss(
        truth,
        [prediction],
        processing_error="TimeoutError",
        workbook_exists=False,
        ocr_boxes=[],
        candidate_boxes=[],
        iou_threshold=0.5,
    )
    assert reason == "timeout"


def test_classify_miss_separates_broad_truth_annotation_from_rule_filter():
    truth = item("truth", "dimension_region", (0, 0, 100, 100))
    prediction = item("prediction", "dimension_region", (45, 45, 55, 55))

    reason, detail = _classify_miss(
        truth,
        [prediction],
        processing_error="",
        workbook_exists=True,
        ocr_boxes=[EvidenceBox((45, 45, 55, 55), "20cm")],
        candidate_boxes=[],
        iou_threshold=0.5,
    )

    assert reason == "annotation_granularity"
    assert "broader truth region" in detail
