import json
from pathlib import Path
from threading import Barrier, Event, Lock

import pytest
from fastapi import HTTPException
from PIL import Image

from app import config, main, pipeline, vlm_recognition as vlm
from app.auth import CurrentUser
from app.job_store import JobRecord, init_job_store, load_job, save_job
from app.models import (AnnotationStateRequest, InspectionItemsPatchRequestV2, OcrOptions,
                        ProcessingOptions, RegionOcrRequest)


@pytest.fixture
def drawing(monkeypatch, tmp_path):
    path = tmp_path / 'page.png'
    image = Image.new('RGB', (300, 100))
    for index in range(3):
        image.paste((index, 0, 0), (index*100, 0, (index+1)*100, 100))
    image.save(path)
    monkeypatch.setattr(config, 'OUTPUT_DIR', tmp_path)
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'test-key')
    monkeypatch.setattr(vlm, 'VLM_TILE_CONCURRENCY', 2)
    monkeypatch.setattr(vlm, 'prepare_vlm_image', lambda image, provider: (image.copy(), 1))
    monkeypatch.setattr(vlm, 'iter_tiles', lambda *args: [(0,0,100,100),(100,0,200,100),(200,0,300,100)])
    return path


def qwen_options() -> ProcessingOptions:
    return ProcessingOptions(ocr=OcrOptions(provider='qwen3_vl_30b_a3b'))


def tile_response(index):
    return json.dumps({'items':[{'text':str(20+index),'bbox':[100,100,200,200]}]})


def test_concurrency_is_bounded_and_fast_tile_publishes_before_slow_tile(monkeypatch, drawing):
    rendezvous = Barrier(2)
    published = Event()
    lock = Lock()
    active = maximum = 0
    snapshots = []
    def request(image, settings):
        nonlocal active, maximum
        index = image.getpixel((0,0))[0]
        with lock:
            active += 1
            maximum = max(maximum, active)
        try:
            if index < 2:
                rendezvous.wait(timeout=3)
            if index == 0:
                assert published.wait(3), 'slow first tile must not block partial publication'
            return tile_response(index)
        finally:
            with lock:
                active -= 1
    def partial(result, message, progress):
        snapshots.append(result)
        if result.diagnostics['pages'][0]['completed_tiles'] == 1:
            assert result.gdt_dimensions[0].text == '21'
            assert not Path(result.excel_path).exists()
            published.set()
    monkeypatch.setattr(vlm, 'request_tile', request)
    result = vlm.process_vlm_pages({3:drawing}, job_id='parallel', original_filename='drawing.png',
                                  options=qwen_options(), partial_result_callback=partial)
    assert maximum == 2
    assert [item.text for item in result.gdt_dimensions] == ['20','21','22']
    assert [item.bubble_number for item in result.gdt_dimensions] == [1,2,3]
    assert [snapshot.diagnostics['pages'][0]['completed_tiles'] for snapshot in snapshots] == [0,1,2,3]
    assert snapshots[1].gdt_dimensions[0].text == '21'  # immutable old snapshot
    assert not result.diagnostics['is_partial']
    assert Path(result.excel_path).exists()


def test_serial_configuration_and_multi_page_progress(monkeypatch, drawing):
    monkeypatch.setattr(vlm, 'VLM_TILE_CONCURRENCY', 1)
    seen = []
    def request(image, settings):
        index = image.getpixel((0,0))[0]
        seen.append(index)
        return tile_response(index)
    monkeypatch.setattr(vlm, 'request_tile', request)
    updates = []
    result = vlm.process_vlm_pages({2:drawing,5:drawing}, job_id='serial', original_filename='drawing.pdf',
        options=qwen_options(), partial_result_callback=lambda result,message,progress: updates.append((result,progress)))
    assert seen == [0,1,2,0,1,2]
    assert [progress for _,progress in updates] == sorted(progress for _,progress in updates)
    assert len(result.gdt_dimensions) == 6
    assert {item.page for item in result.gdt_dimensions} == {2,5}
    assert len(updates[4][0].gdt_dimensions) == 3  # earlier page survives next-page preview


def test_overlap_deduplication_does_not_accumulate_evidence(monkeypatch, drawing):
    monkeypatch.setattr(vlm, 'iter_tiles', lambda *args: [(0,0,100,100)]*3)
    monkeypatch.setattr(vlm, 'request_tile', lambda *args: tile_response(0))
    snapshots = []
    result = vlm.process_vlm_pages({1:drawing}, job_id='overlap', original_filename='drawing.png',
        options=qwen_options(), partial_result_callback=lambda result,*args: snapshots.append(result))
    assert len(result.gdt_dimensions) == 1
    assert len(result.gdt_dimensions[0].properties['vlm_evidence']) == 3
    assert len(snapshots[1].gdt_dimensions[0].properties['vlm_evidence']) == 1


def test_qwen_metadata_is_filtered_before_numbering(monkeypatch, drawing):
    monkeypatch.setattr(vlm, 'iter_tiles', lambda *args: [(0, 0, 300, 100)])
    monkeypatch.setattr(vlm, 'request_tile', lambda *args: json.dumps({'items': [
        {'text': 'MATERIAL: Allegheny', 'bbox': [800, 100, 950, 200]},
        {'text': 'Ludlum 309S Austenitic', 'bbox': [800, 210, 950, 310]},
        {'text': '4.445', 'bbox': [500, 300, 600, 400]},
    ]}))
    result = vlm.process_vlm_pages({1: drawing}, job_id='filtered-metadata',
                                   original_filename='drawing.png', options=qwen_options())
    assert [(hit.bubble_number, hit.text) for hit in result.gdt_dimensions] == [(1, '4.445')]
    assert result.diagnostics['pages'][0]['target_filter']['rejected'] == 2


def test_job_persists_partial_result_and_keeps_it_when_later_tile_fails(monkeypatch, drawing, tmp_path):
    monkeypatch.setattr(vlm, 'VLM_TILE_CONCURRENCY', 1)
    monkeypatch.setattr(pipeline, 'file_to_images', lambda *args,**kwargs: [drawing])
    def request(image, settings):
        if image.getpixel((0,0))[0] == 1:
            raise RuntimeError('provider unavailable')
        return tile_response(0)
    monkeypatch.setattr(vlm, 'request_tile', request)
    database = tmp_path / 'jobs.sqlite3'
    init_job_store(database)
    record = JobRecord(job_id='partialfailure', status='queued', message='', progress=0,
                       created_at=1, updated_at=1, user_id='test-user')
    monkeypatch.setattr(main, 'jobs', {record.job_id:record})
    monkeypatch.setattr(main, 'save_job', lambda record: save_job(record, database))
    monkeypatch.setattr(main, 'load_job', lambda key: load_job(key, database))
    monkeypatch.setattr(main, 'sync_vnext_job', lambda *args: None)
    monkeypatch.setattr(main, 'archive_job_artifacts', lambda *args: pytest.fail('must not archive partial result'))
    main.run_job(record.job_id, drawing, 'drawing.png', qwen_options(), [3])
    stored = load_job(record.job_id, database)
    assert stored.status == 'failed'
    assert stored.result.diagnostics['is_partial']
    assert stored.result.diagnostics['pages'][0]['completed_tiles'] == 1
    assert len(stored.result.gdt_dimensions) == 1
    response = main.job_response(stored)
    assert response.excel_url is None
    assert len(response.gdt_dimensions) == 1
    assert not Path(stored.result.excel_path).exists()
    user = CurrentUser(user_id='test-user', openid='test-user')
    for action in (
        lambda: main.download_excel(record.job_id, user, template=None),
        lambda: main.save_annotation_state(record.job_id, AnnotationStateRequest(), user),
        lambda: main.patch_inspection_items_v2(record.job_id, InspectionItemsPatchRequestV2(items=[]), user),
        lambda: main.run_region_ocr(record.job_id, RegionOcrRequest(page=3,bbox=[0,0,10,10]), user),
    ):
        with pytest.raises(HTTPException) as error:
            action()
        assert error.value.status_code == 409
