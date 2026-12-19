import asyncio
import inspect
import json
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageDraw

from app import config, main, pipeline, region_ocr, segmentation, vlm_recognition as vlm
from app.auth import CurrentUser
from app.models import OcrOptions, PageArtifact, ProcessingOptions, RegionOcrRequest, SegmentationRegion


def _qwen_options() -> ProcessingOptions:
    return ProcessingOptions(ocr=OcrOptions(provider='qwen3_vl_30b_a3b'))


def test_public_defaults_and_upload_controls_offer_open_core_and_qwen():
    assert {'rapidocr', 'local_paddle', 'qwen3_vl_30b_a3b'}.issubset(config.ALLOWED_OCR_PROVIDERS)
    assert config.DEFAULT_OCR_PROVIDER == OcrOptions().provider == 'rapidocr'
    assert inspect.signature(main.process_upload).parameters['ocr_provider'].default.default == 'rapidocr'
    html = (Path(__file__).resolve().parents[1] / 'static/index.html').read_text()
    for select_id in ('recognition-route', 'ocr-provider'):
        select = html.split(f'id="{select_id}"', 1)[1].split('</select>', 1)[0]
        assert 'value="rapidocr" selected' in select
        assert 'value="qwen3_vl_30b_a3b"' in select


@pytest.mark.parametrize('provider', ['deepseek_ocr', 'qwen3_vl_8b', 'paddleocr_vl_15', 'unknown_engine'])
def test_upload_rejects_retired_providers_before_settings_or_dispatch(monkeypatch, provider):
    monkeypatch.setattr(vlm, 'settings', lambda *args: pytest.fail('must reject before provider setup'))
    monkeypatch.setattr(main, 'dispatch_processing_job', lambda *args: pytest.fail('must not dispatch'))
    with pytest.raises(HTTPException) as error:
        asyncio.run(main.process_upload(
            user=CurrentUser(user_id='qwen-test', openid='qwen-test'),
            file=UploadFile(file=BytesIO(b'image'), filename='drawing.png'),
            upload_token=None, scale=1, ocr_provider=provider, sample_experience=False,
        ))
    assert error.value.status_code == 400
    assert '不支持的识别引擎' in error.value.detail


def test_qwen_pipeline_uses_qwen_without_legacy_processing(monkeypatch, tmp_path):
    path = tmp_path / 'drawing.png'
    image = Image.new('RGB', (300, 200), 'white')
    ImageDraw.Draw(image).rectangle((40, 50, 70, 60), fill='black')
    image.save(path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    monkeypatch.setattr(pipeline, 'file_to_images', lambda *a, **kw: [path])
    monkeypatch.setattr(pipeline, 'extract_pdf_text_items', lambda *a, **kw: pytest.fail('legacy route'))
    monkeypatch.setattr(config, 'OUTPUT_DIR', tmp_path)
    def request(image, settings):
        assert settings[1] == vlm.QWEN_30B_MODEL
        assert settings[3] == vlm.QWEN_30B_PROMPT
        return json.dumps({'items': [{'text': 'R5', 'bbox': [100, 200, 300, 400]}]})
    monkeypatch.setattr(vlm, 'request_tile', request)
    result = pipeline.process_drawing(path, 'drawing.png', options=_qwen_options(), job_id='qwen-default')
    assert result.options.ocr.provider == 'qwen3_vl_30b_a3b'
    assert result.gdt_dimensions[0].bbox == pytest.approx([30, 40, 90, 80])
    assert result.inspection_items_v2[0].review_status is None
    assert Path(result.excel_path).exists()


def test_qwen_full_page_excludes_border_grid_even_if_model_calls_it_dimension(monkeypatch, tmp_path):
    path = tmp_path / 'border.png'
    image = Image.new('RGB', (1200, 800), 'white')
    draw = ImageDraw.Draw(image)
    draw.rectangle((80, 60, 1120, 740), outline='black', width=2)
    draw.rectangle((150, 90, 1060, 710), outline='black', width=2)
    draw.rectangle((490, 245, 510, 255), fill='black')
    image.save(path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    monkeypatch.setattr(pipeline, 'file_to_images', lambda *a, **kw: [path])
    monkeypatch.setattr(vlm, 'prepare_vlm_image', lambda source, provider: (source.copy(), 1.0))
    monkeypatch.setattr(config, 'OUTPUT_DIR', tmp_path)
    monkeypatch.setattr(vlm, 'request_tile', lambda image, settings: json.dumps({'items': [
        {'kind': 'dimension', 'text': '1', 'bbox': [80, 300, 110, 330]},
        {'kind': 'dimension', 'text': '20', 'bbox': [400, 300, 450, 330]},
    ]}))
    result = pipeline.process_drawing(path, 'border.png', options=_qwen_options(), job_id='border-grid')
    assert [hit.text for hit in result.gdt_dimensions] == ['20']
    assert result.diagnostics['pages'][0]['target_filter']['rejected_items'][0]['reason'] == 'frame_zone'


def test_qwen_full_page_excludes_single_frame_margin_labels(monkeypatch, tmp_path):
    path = tmp_path / 'single-border.png'
    image = Image.new('RGB', (865, 552), 'white')
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 34, 862, 540), outline='black', width=2)
    draw.rectangle((285, 124, 310, 130), fill='black')
    image.save(path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    monkeypatch.setattr(pipeline, 'file_to_images', lambda *a, **kw: [path])
    monkeypatch.setattr(vlm, 'prepare_vlm_image', lambda source, provider: (source.copy(), 1.0))
    monkeypatch.setattr(config, 'OUTPUT_DIR', tmp_path)
    monkeypatch.setattr(vlm, 'request_tile', lambda image, settings: json.dumps({'items': [
        {'text': '4', 'bbox': [120, 43, 130, 60]},
        {'text': 'L', 'bbox': [10, 250, 20, 268]},
        {'text': '31.600', 'bbox': [320, 220, 380, 240]},
    ]}))
    result = pipeline.process_drawing(path, 'single-border.png', options=_qwen_options(), job_id='single-frame-grid')
    assert [hit.text for hit in result.gdt_dimensions] == ['31.600']
    assert result.diagnostics['pages'][0]['target_filter']['frame_zone_count'] == 4


def test_qwen_masks_non_target_regions_before_tiling_without_moving_coordinates(monkeypatch, tmp_path):
    path = tmp_path / 'masked.png'
    image = Image.new('RGB', (400, 300), 'white')
    image.putpixel((5, 5), (0, 0, 0))
    image.putpixel((300, 250), (0, 0, 0))
    image.putpixel((100, 100), (0, 0, 0))
    ImageDraw.Draw(image).rectangle((95, 100, 105, 103), fill='black')
    image.save(path)
    regions = [SegmentationRegion(kind='frame_zone', bbox=[0,0,400,20]),
               SegmentationRegion(kind='table', bbox=[220,210,400,300])]
    monkeypatch.setattr(segmentation, 'segment_drawing_regions', lambda *args: regions)
    monkeypatch.setattr(pipeline, 'file_to_images', lambda *a, **kw: [path])
    monkeypatch.setattr(vlm, 'prepare_vlm_image', lambda source, provider: (source.copy(), 1.0))
    monkeypatch.setattr(config, 'OUTPUT_DIR', tmp_path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    def request(tile, settings):
        assert tile.size == (400, 300)
        assert tile.getpixel((5, 5)) == tile.getpixel((300, 250)) == (255, 255, 255)
        assert tile.getpixel((100, 100)) == (0, 0, 0)
        return json.dumps({'items':[{'text':'20','bbox':[200,300,300,400]}]})
    monkeypatch.setattr(vlm, 'request_tile', request)
    result = pipeline.process_drawing(path, 'masked.png', options=_qwen_options(), job_id='pre-mask')
    assert result.gdt_dimensions[0].bbox == pytest.approx([80,90,120,120])
    assert result.diagnostics['pages'][0]['pre_mask_regions'] == 2
    with Image.open(path) as original:
        assert original.getpixel((5, 5)) == (0, 0, 0)


def test_qwen_region_maps_enhanced_crop_back_to_original_page(monkeypatch, tmp_path):
    path = tmp_path / 'page.png'
    Image.new('RGB', (1000, 800), 'white').save(path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    monkeypatch.setattr(region_ocr, 'page_image_path', lambda *args: path)
    monkeypatch.setattr(region_ocr, 'recognize_with_timeout', lambda *a, **kw: pytest.fail('legacy OCR'))
    def request(image, settings):
        assert image.size == (800, 400)
        assert settings[1] == vlm.QWEN_30B_MODEL
        assert settings[4] is False
        return json.dumps({'items': [{'text': '⌀20 ±0.1', 'bbox': [100, 200, 500, 600]}]})
    monkeypatch.setattr(vlm, 'request_tile', request)
    items, hits, rotations, diagnostics = region_ocr.recognize_region(
        'qwen-region', 3, [200, 300, 600, 500], OcrOptions(provider='qwen3_vl_30b_a3b'),
    )
    assert hits[0].bbox == pytest.approx([240, 340, 400, 420])
    assert items[0].page == hits[0].page == 3
    assert hits[0].nominal == '20'
    assert 'review_status' not in hits[0].properties
    assert diagnostics['logical_ocr_calls'] == 1
    assert rotations == [0]


@pytest.mark.parametrize('endpoint', [main.run_region_ocr, main.reprocess_region_v2])
def test_historical_sparse_page_reprocess_falls_back_from_retired_provider_without_mutating_history(monkeypatch, endpoint):
    options = ProcessingOptions(ocr=OcrOptions(provider='qwen3_vl_8b'))
    artifact = PageArtifact(page=3, original_image_url='/page-3.png', ocr_image_url='/page-3.png',
                            preprocessed=False, width=1000, height=800)
    record = SimpleNamespace(status='done', result=SimpleNamespace(
        pages=1, options=options, page_artifacts=[artifact], ocr_items=[], diagnostics={}))
    monkeypatch.setattr(main, 'owned_job_or_404', lambda *args: record)
    def recognize(job_id, page, bbox, requested_options, **kwargs):
        assert page == 3
        assert requested_options.provider == config.DEFAULT_OCR_PROVIDER
        return [], [], [0], {}
    monkeypatch.setattr(main, 'recognize_region', recognize)
    user = CurrentUser(user_id='qwen-test', openid='qwen-test')
    endpoint('old-job', RegionOcrRequest(page=3, bbox=[10, 20, 100, 200]), user)
    assert options.ocr.provider == 'qwen3_vl_8b'
    with pytest.raises(HTTPException) as error:
        endpoint('old-job', RegionOcrRequest(page=1, bbox=[10, 20, 100, 200]), user)
    assert error.value.status_code == 400


def test_missing_qwen_key_does_not_fall_back(monkeypatch):
    monkeypatch.delenv('SILICONFLOW_API_KEY', raising=False)
    monkeypatch.setattr(pipeline, 'file_to_images', lambda *a, **kw: pytest.fail('must fail before rendering'))
    with pytest.raises(ValueError, match='SILICONFLOW_API_KEY'):
        pipeline.process_drawing(Path('unused.png'), 'unused.png', options=_qwen_options())


def test_qwen_region_tiling_preserves_page_offsets(monkeypatch, tmp_path):
    path = tmp_path / 'page.png'
    Image.new('RGB', (2200, 400), 'white').save(path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    calls = []
    def request(image, settings):
        calls.append(image.size)
        return json.dumps({'items': [{'text': '20', 'bbox': [100, 200, 200, 400]}]})
    monkeypatch.setattr(vlm, 'request_tile', request)
    _, hits, _, diagnostics = vlm.recognize_qwen_region(path, 3, (100, 50, 1900, 250))
    assert calls == [(1536, 200), (1536, 200)]
    assert hits[0].bbox == pytest.approx([253.6, 90, 407.2, 130])
    assert hits[1].bbox == pytest.approx([517.6, 90, 671.2, 130])
    assert diagnostics['logical_ocr_calls'] == 2


def test_qwen_region_failure_does_not_invoke_legacy_ocr(monkeypatch, tmp_path):
    path = tmp_path / 'page.png'
    Image.new('RGB', (300, 200), 'white').save(path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    monkeypatch.setattr(region_ocr, 'page_image_path', lambda *args: path)
    monkeypatch.setattr(region_ocr, 'recognize_with_timeout', lambda *a, **kw: pytest.fail('legacy fallback'))
    def fail(*args):
        raise RuntimeError('model unavailable')
    monkeypatch.setattr(vlm, 'request_tile', fail)
    with pytest.raises(RuntimeError, match='model unavailable'):
        region_ocr.recognize_region('qwen-failed', 1, [0, 0, 200, 100], OcrOptions(provider='qwen3_vl_30b_a3b'))


def test_qwen_protected_area_filters_partial_and_final_results(monkeypatch, tmp_path):
    path = tmp_path / 'drawing.png'
    image = Image.new('RGB', (300, 200), 'white')
    ImageDraw.Draw(image).rectangle((40, 50, 70, 60), fill='black')
    image.save(path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    monkeypatch.setattr(config, 'OUTPUT_DIR', tmp_path)
    monkeypatch.setattr(vlm, 'request_tile', lambda *args: json.dumps({
        'items': [{'text': 'R5', 'bbox': [100, 200, 300, 400]}]
    }))
    options = _qwen_options()
    options.rules.protected_areas = [{'page': 1, 'bbox': [20, 35, 100, 85]}]
    previews = []
    result = pipeline.process_drawing(path, path.name, options,
        partial_result_callback=lambda partial, *_: previews.append(partial))
    assert previews and all(not partial.gdt_dimensions for partial in previews)
    assert not result.gdt_dimensions and not result.standard_characteristics
