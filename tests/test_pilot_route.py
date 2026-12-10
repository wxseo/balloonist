from PIL import Image
import pytest
from app import main, model_recognition, vnext
from app.auth import CurrentUser
from app.models import AnnotationStateRequest, InspectionItemPatchV2, OcrOptions, TextBox
from test_v2_api import install_record


def test_native_digits_do_not_hide_visual_diameter(tmp_path, monkeypatch):
    monkeypatch.setattr(model_recognition, 'PILOT_REVIEW_ONLY', True)
    path = tmp_path / 'page.png'
    Image.new('RGB', (200, 100), 'white').save(path)
    calls = []
    def recognize(*args):
        calls.append(args)
        return [TextBox(page=1, text='⌀20', bbox=[10,10,60,30], confidence=.99)]
    monkeypatch.setattr(model_recognition, 'recognize_with_timeout', recognize)
    region = model_recognition.DetectedRegion([[10,10],[100,10],[100,50],[10,50]], .99)
    items, diagnostics = model_recognition.recognize_detected_regions(path, 1, [region],
        [TextBox(page=1, text='20', bbox=[20,20,80,40])], OcrOptions(provider='mock'), model_version='test')
    assert len(calls) == 1
    assert items[0].normalized_text == '⌀20'
    assert items[0].evidence['native_text_candidate'] == '20'
    assert items[0].evidence['native_visual_conflict']


def test_high_confidence_machine_output_stays_unconfirmed(tmp_path, monkeypatch):
    user = CurrentUser(user_id='pilot', openid='pilot')
    record = install_record('pilotguard', user, tmp_path)
    try:
        hit = record.result.gdt_dimensions[0]
        hit.properties.update(confidence=1, calibration_version='validated-test')
        item = vnext.inspection_item_from_hit(hit, {1:(1000,500)})
        # Default state is unset — no auto-pass / no needs_review.
        assert item.review_status is None
        assert vnext.apply_inspection_item_patches([item], [InspectionItemPatchV2(id=item.id, review_status='confirmed')])[0].review_status == 'confirmed'
    finally:
        main.jobs.pop('pilotguard', None)


def test_legacy_edit_and_delete_replace_initial_v2_snapshot(tmp_path, monkeypatch):
    user = CurrentUser(user_id='pilot', openid='pilot')
    record = install_record('pilotedit', user, tmp_path)
    record.result.inspection_items_v2 = main.v2_items_for_record(record)
    events = []
    monkeypatch.setattr(main, 'save_job', lambda *args: None)
    monkeypatch.setattr(main, 'save_annotation_revision', lambda *args: None)
    monkeypatch.setattr(main, 'append_training_feedback', lambda *args: events.append(args))
    try:
        edited = record.result.gdt_dimensions[0].model_copy(deep=True)
        edited.nominal = '21'
        edited.properties['review_status'] = 'confirmed'
        main.save_annotation_state(record.job_id, AnnotationStateRequest(gdt_dimensions=[edited]), user)
        assert main.v2_items_for_record(record)[0].nominal == '21'
        assert main.v2_items_for_record(record)[0].review_status == 'confirmed'
        main.save_annotation_state(record.job_id, AnnotationStateRequest(gdt_dimensions=[]), user)
        assert main.v2_items_for_record(record) == []
        assert main.job_response(record).gdt_dimensions == []
        assert main.job_response(record).summary['total_inspection_items'] == 0
        assert record.annotation_state['characteristics'] == []
        # Old saved state without V2 is also authoritative when empty.
        record.annotation_state = {'gdt_dimensions': []}
        assert main.v2_items_for_record(record) == []
        assert len(events) == 2
    finally:
        main.jobs.pop(record.job_id, None)


def test_excel_does_not_restore_deleted_items(tmp_path, monkeypatch):
    user = CurrentUser(user_id='pilot', openid='pilot')
    record = install_record('pilotexcel', user, tmp_path)
    record.annotation_state = {'gdt_dimensions': [], 'characteristics': []}
    captured = []
    monkeypatch.setattr(main, 'owned_job_or_404', lambda *args: record)
    monkeypatch.setattr(main, 'OUTPUT_DIR', tmp_path)
    def export(template, hits, metadata, path):
        captured.extend(hits)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'test')
    monkeypatch.setattr(main, 'export_with_template', export)
    try:
        main.download_excel(record.job_id, user, template='standard')
        assert captured == []
    finally:
        main.jobs.pop(record.job_id, None)
