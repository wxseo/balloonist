from app.pipeline import plan_ocr_tiling


def test_rapidocr_tiles_pages_longer_than_its_internal_limit() -> None:
    use_tiling, tile_size, overlap = plan_ocr_tiling("rapidocr", 4961, 3508, "balanced")

    assert use_tiling is True
    assert tile_size <= 2000
    assert 0 < overlap < tile_size


def test_rapidocr_small_page_is_not_tiled() -> None:
    assert plan_ocr_tiling("rapidocr", 1600, 1200, "balanced")[0] is False


def test_other_providers_keep_mode_based_tiling() -> None:
    assert plan_ocr_tiling("cloud_baidu", 4961, 3508, "balanced")[0] is False
    assert plan_ocr_tiling("cloud_baidu", 6000, 4000, "fast")[0] is True
