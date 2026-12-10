import json
from io import BytesIO
import pytest
from PIL import Image
from urllib.error import HTTPError
from app import vlm_recognition as v, pipeline
from app.models import ProcessingOptions, OcrOptions, SegmentationRegion


def test_missing_config_fails_before_any_processing(monkeypatch):
    monkeypatch.delenv('SILICONFLOW_API_KEY', raising=False)
    monkeypatch.setattr(pipeline, 'file_to_images', lambda *a,**k: pytest.fail('must fail early'))
    with pytest.raises(ValueError, match='尚未配置'):
        pipeline.process_drawing('unused','unused',options=ProcessingOptions(ocr=OcrOptions(provider='deepseek_ocr')))


def test_siliconflow_settings(monkeypatch):
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'private-key')
    endpoint, model, key, prompt, json_mode = v.settings('deepseek_ocr')
    assert endpoint == 'https://api.siliconflow.cn/v1/chat/completions'
    assert model == 'deepseek-ai/DeepSeek-OCR'
    assert key == 'private-key'
    assert prompt == '<image>\n<|grounding|>OCR this image.'
    assert json_mode is False


def test_qwen_siliconflow_settings(monkeypatch):
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'private-key')
    endpoint, model, key, prompt, json_mode = v.settings('qwen3_vl_8b')
    assert endpoint == 'https://api.siliconflow.cn/v1/chat/completions'
    assert model == 'Qwen/Qwen3-VL-8B-Instruct'
    assert key == 'private-key'
    assert 'Return ONLY JSON' in prompt
    assert json_mode is True


def test_qwen_30b_siliconflow_settings(monkeypatch):
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'private-key')
    endpoint, model, key, prompt, json_mode = v.settings('qwen3_vl_30b_a3b')
    assert endpoint == 'https://api.siliconflow.cn/v1/chat/completions'
    assert model == 'Qwen/Qwen3-VL-30B-A3B-Instruct'
    assert key == 'private-key'
    assert prompt == v.QWEN_30B_PROMPT
    assert 'Transcribe every legible text' in prompt
    assert 'even if its arrows or dimension lines extend outside this tile' in prompt
    assert 'vertically stacked upper/lower deviations as ONE dimension label' in prompt
    assert "Omit text cut off by this tile's boundary" in prompt
    assert 'Do not interpret, classify' in prompt
    assert '"kind"' not in prompt
    assert json_mode is True


def test_paddleocr_vl_siliconflow_settings(monkeypatch):
    monkeypatch.setenv('SILICONFLOW_API_KEY', 'private-key')
    endpoint, model, key, prompt, json_mode = v.settings('paddleocr_vl_15')
    assert endpoint == 'https://api.siliconflow.cn/v1/chat/completions'
    assert model == 'PaddlePaddle/PaddleOCR-VL-1.5'
    assert key == 'private-key'
    assert prompt == 'Spotting:'
    assert json_mode is False


@pytest.mark.parametrize('value', ['plain markdown', '{"items":[{"kind":"dimension","text":"20","bbox":[0,0,1001,1]}]}'])
def test_invalid_response_rejected(value):
    with pytest.raises(ValueError, match='不兼容'):
        v.parse_items(value)


def test_grounded_response_maps_native_coordinates_and_engineering_fields():
    content = (
        '<|ref|>⌀95.25 +0/-0.127<|/ref|><|det|>[[100,200,300,260]]<|/det|>\n'
        '<|ref|>GENERAL NOTES<|/ref|><|det|>[[10,20,90,50]]<|/det|>'
    )
    items = v.parse_items(content)
    assert len(items) == 2
    assert items[0].kind == 'dimension'
    assert items[0].symbol == '⌀'
    assert items[0].nominal == '95.25'
    assert items[0].lower == '-0.127'
    assert items[0].bbox == pytest.approx([100/999, 200/999, 300/999, 260/999])
    assert items[1].kind == 'note'


def test_grounded_response_supports_multiple_boxes_for_one_text():
    items = v.parse_items('<|ref|>20<|/ref|><|det|>[[1,2,30,40],[50,60,80,90]]<|/det|>')
    assert len(items) == 2
    assert all(item.text == '20' for item in items)


def test_qwen_json_accepts_native_coordinates_numeric_fields_and_fence():
    content = '''```JSON
    {"items":[{"kind":"dimension","text":"20 ±0.1","bbox_2d":[100,200,300,260],"nominal":20,"upper":0.1,"lower":-0.1}],"model":"qwen"}
    ```'''
    item = v.parse_items(content)[0]
    assert item.bbox == pytest.approx([.1, .2, .3, .26])
    assert item.nominal == '20'
    assert item.upper == '0.1'
    assert item.lower == '-0.1'


def test_qwen_json_infers_kind_when_model_omits_it():
    item = v.parse_items('{"items":[{"text":"R5","bbox":[100,200,300,260]}]}')[0]
    assert item.kind == 'dimension'
    assert item.symbol == 'R'


@pytest.mark.parametrize('text', ['∅18.31⁺⁰.⁰⁴⁵₊₀.₀₃₅', 'φ18.31+0.045+0.035', '⌀18.31 +0.045/+0.035'])
def test_qwen_json_parses_vertical_diameter_with_stacked_tolerances(text):
    item = v.parse_items(json.dumps({'items': [{'text': text, 'bbox': [100, 200, 300, 400]}]}))[0]
    assert (item.kind, item.nominal, item.upper, item.lower, item.symbol) == (
        'dimension', '18.31', '0.045', '0.035', '⌀')


def test_qwen_json_keeps_valid_items_when_one_bbox_is_invalid():
    items = v.parse_items('{"items":[{"text":"0.05","bbox":[100,200,300,260]},'
                          '{"text":"bad","bbox":[990,700,1002,760]}]}')
    assert len(items) == 1
    assert items[0].text == '0.05'


def test_qwen_json_accepts_embedded_object_and_item_array():
    item = '{"text":"R5","bbox":[100,200,300,260]}'
    assert v.parse_items('Found labels:\n{"items":[' + item + ']}\nDone.')[0].text == 'R5'
    assert v.parse_items('[' + item + ']')[0].text == 'R5'


def test_qwen_json_discards_explicit_non_inspection_kinds():
    content = {'items': [
        {'kind': 'frame_index', 'text': 'F', 'bbox': [10, 500, 20, 520]},
        {'kind': 'metadata', 'text': 'SCALE 2:1', 'bbox': [800, 900, 900, 920]},
        {'kind': 'dimension', 'text': '⌀20', 'bbox': [300, 300, 370, 330]},
    ]}
    assert [item.text for item in v.parse_items(json.dumps(content))] == ['⌀20']
    assert v.parse_items(json.dumps({'items': content['items'][:2]})) == []


def candidate(text, kind, bbox):
    return {'item': v.VlmItem(kind=kind, text=text, bbox=[.1,.1,.2,.2]),
            'bbox': bbox, 'tile': 0, 'tile_bbox': [0,0,1000,1000]}


def test_qwen_material_panel_does_not_become_numbered_annotations():
    candidates = [
        candidate('MATERIAL: Allegheny', 'note', [760,331,842,341]),
        candidate('Ludlum 309S Austenitic', 'note', [760,341,850,351]),
        candidate('Stainless Steel', 'note', [760,351,844,361]),
        candidate('DENSITY: 8.030 g/cm^3', 'note', [762,361,849,371]),
        candidate('SECTION A-A', 'note', [657,347,730,357]),
        candidate('SCALE 1 : 1', 'note', [661,360,730,370]),
        candidate('4.445', 'dimension', [623,343,635,364]),
        candidate('DEBURR ALL EDGES', 'note', [45,475,210,490]),
    ]
    retained, rejected = v.filter_qwen_metadata(candidates, 865, 552)
    assert [entry['item'].text for entry in retained] == ['4.445', 'DEBURR ALL EDGES']
    assert [entry['text'] for entry in rejected] == [entry['item'].text for entry in candidates[:6]]


def test_qwen_frame_zone_rejects_misclassified_border_labels():
    zones = [SegmentationRegion(kind='frame_zone', bbox=[20, 100, 60, 900]),
             SegmentationRegion(kind='frame_zone', bbox=[100, 940, 900, 980])]
    candidates = [
        candidate('F', 'note', [35, 500, 45, 520]),
        candidate('1', 'dimension', [200, 950, 215, 965]),
        candidate('20', 'dimension', [100, 500, 140, 525]),
    ]
    retained, rejected = v.filter_qwen_metadata(candidates, 1000, 1000, zones)
    assert [entry['item'].text for entry in retained] == ['20']
    assert [entry['reason'] for entry in rejected] == ['frame_zone', 'frame_zone']


def test_qwen_excludes_view_identifier_scale_and_caption_even_when_misclassified():
    candidates = [
        candidate('K', 'dimension', [4656, 1063, 4679, 1098]),
        candidate('2:1', 'dimension', [4650, 1124, 4690, 1170]),
        candidate('2:1', 'dimension', [4644, 1152, 4690, 1180]),
        candidate('B-B', 'note', [3430, 2100, 3500, 2140]),
        candidate('10:1', 'dimension', [3434, 2166, 3494, 2209]),
        candidate('3D view/3D视图', 'note', [4602, 2912, 4915, 2978]),
        candidate('18.3±0.03', 'dimension', [3668, 604, 3817, 650]),
        candidate('技术要求', 'note', [396, 3270, 500, 3300]),
        candidate('D', 'note', [3894, 1439, 3908, 1464]),
    ]
    retained, rejected = v.filter_qwen_metadata(candidates, 5375, 3801)
    assert [entry['item'].text for entry in retained] == ['18.3±0.03', '技术要求', 'D']
    assert [entry['text'] for entry in rejected] == ['K', '2:1', '2:1', 'B-B', '10:1', '3D view/3D视图']


def test_qwen_excludes_detected_title_block_but_keeps_nearby_dimensions():
    table = SegmentationRegion(kind='table', bbox=[460,411,862,540])
    candidates = [
        candidate('DRAWN', 'note', [459.5,408.5,483.3,416.8]),
        candidate('DWG NO', 'note', [680.7,498.5,706.8,505.1]),
        candidate('GD&T - END PLATE', 'note', [650,457.6,799.7,473.6]),
        candidate('4/7/2011', 'note', [550.1,416.8,588.5,425.6]),
        candidate('31.600', 'dimension', [285,120,323,131]),
        candidate('44.450', 'dimension', [552,219,560,246]),
    ]
    retained, rejected = v.filter_qwen_metadata(candidates, 865, 552, [table])
    assert [entry['item'].text for entry in retained] == ['31.600', '44.450']
    assert [entry['reason'] for entry in rejected] == ['title_block'] * 4
    assert len(v.filter_qwen_metadata(candidates[2:], 865, 552, [table])[0]) == 4


def test_qwen_rejects_duplicate_text_grounded_on_blank_paper():
    image = Image.new('L', (1000, 500), 'white')
    image.paste(0, (700, 100, 780, 120))
    candidates = [
        candidate('18.3±0.03', 'dimension', [400, 100, 480, 120]),
        candidate('18.3±0.03', 'dimension', [700, 100, 780, 120]),
    ]
    retained, rejected = v.filter_qwen_metadata(candidates, 1000, 500, source_image=image)
    assert [entry['bbox'] for entry in retained] == [[700, 100, 780, 120]]
    assert rejected == [{'text': '18.3±0.03', 'bbox': [400, 100, 480, 120], 'reason': 'empty_text_box'}]


def test_qwen_rejects_line_strokes_misread_as_standalone_notes():
    image = Image.new('L', (1000, 500), 'white')
    image.paste(0, (100, 100, 110, 130))
    image.paste(0, (200, 100, 230, 130))
    candidates = [
        candidate('\\', 'note', [100, 100, 110, 130]),
        candidate('/', 'note', [200, 100, 230, 130]),
        candidate('6±0.04', 'dimension', [300, 100, 380, 130]),
    ]
    image.paste(0, (300, 100, 380, 130))
    retained, rejected = v.filter_qwen_metadata(candidates, 1000, 500, source_image=image)
    assert [entry['item'].text for entry in retained] == ['6±0.04']
    assert [entry['reason'] for entry in rejected] == ['drawing_geometry', 'drawing_geometry']


def test_qwen_rejects_tile_edge_text_grounded_on_dimension_line():
    image = Image.new('L', (1000, 500), 'white')
    image.paste(0, (950, 100, 999, 104))
    image.paste(0, (950, 200, 990, 225))
    candidates = [
        candidate('3-0.005', 'note', [950, 90, 998, 170]),
        candidate('6±0.04', 'dimension', [950, 195, 998, 235]),
    ]
    retained, rejected = v.filter_qwen_metadata(candidates, 1000, 500, source_image=image)
    assert [entry['item'].text for entry in retained] == ['6±0.04']
    assert rejected == [{'text': '3-0.005', 'bbox': [950, 90, 998, 170], 'reason': 'tile_edge_line'}]


def test_qwen_pre_mask_only_uses_frame_and_corner_title_table():
    regions = [
        SegmentationRegion(kind='frame_zone', bbox=[0,0,865,35]),
        SegmentationRegion(kind='table', bbox=[460,411,862,540]),
        SegmentationRegion(kind='table', bbox=[658,190,741,332]),
        SegmentationRegion(kind='table', bbox=[430,470,590,540]),
    ]
    assert v.qwen_pre_mask_regions(regions, 865, 552) == [regions[0].bbox, regions[1].bbox]


def test_deepseek_target_filter_keeps_inspection_items_and_technical_notes():
    candidates = [
        candidate('⌀20 ±0.1', 'dimension', [100,100,180,125]),
        candidate('技术要求', 'note', [600,100,680,125]),
        candidate('1. 去除毛刺', 'note', [600,140,740,165]),
        candidate('C 0.07', 'note', [100,300,160,325]),
        candidate('普通说明文字', 'note', [300,500,420,525]),
    ]
    retained, rejected = v.filter_deepseek_candidates(candidates, [], 1000, 1000)
    assert [entry['item'].text for entry in retained] == ['⌀20 ±0.1', '技术要求', '1. 去除毛刺', 'C 0.07']
    assert rejected == [{'text':'普通说明文字','bbox':[300,500,420,525],'reason':'non_inspection_text'}]


def test_deepseek_target_filter_rejects_numeric_items_in_non_target_table():
    table = SegmentationRegion(kind='table', bbox=[600,700,980,980])
    candidates = [
        candidate('比例 1:2', 'note', [650,750,730,775]),
        candidate('2026-09-08', 'dimension', [650,800,760,825]),
        candidate('R5', 'dimension', [200,200,250,225]),
    ]
    retained, rejected = v.filter_deepseek_candidates(candidates, [table], 1000, 1000)
    assert [entry['item'].text for entry in retained] == ['R5']
    assert [entry['reason'] for entry in rejected] == ['inside_table', 'inside_table']


def test_deepseek_target_filter_rejects_contents_of_technical_table():
    table = SegmentationRegion(kind='table', bbox=[500,100,950,500])
    candidates = [
        candidate('技术要求', 'note', [520,120,620,145]),
        candidate('1. 所有锐边倒钝', 'note', [520,170,760,195]),
    ]
    retained, rejected = v.filter_deepseek_candidates(candidates, [table], 1000, 1000)
    assert retained == []
    assert [entry['reason'] for entry in rejected] == ['inside_table', 'inside_table']


def test_page_sized_frame_table_is_ignored_but_dense_cell_cluster_is_excluded():
    regions = [SegmentationRegion(kind='table', bbox=[0,0,1000,1000])]
    regions.extend([
        SegmentationRegion(kind='dimension_box', bbox=[600,700,800,760]),
        SegmentationRegion(kind='dimension_box', bbox=[800,700,980,760]),
        SegmentationRegion(kind='dimension_box', bbox=[600,760,800,820]),
        SegmentationRegion(kind='dimension_box', bbox=[800,760,980,820]),
    ])
    tables = v.detected_table_bboxes(regions, 1000, 1000)
    assert tables == [[600,700,980,820]]
    candidates = [
        candidate('20 ±0.1', 'dimension', [100,100,180,125]),
        candidate('0.5', 'dimension', [650,730,700,750]),
    ]
    retained, rejected = v.filter_deepseek_candidates(candidates, regions, 1000, 1000)
    assert [entry['item'].text for entry in retained] == ['20 ±0.1']
    assert rejected[0]['reason'] == 'inside_table'


def test_deepseek_target_filter_rejects_only_detected_frame_zone_numbers():
    frame_zone = SegmentationRegion(kind='frame_zone', bbox=[50,900,950,950])
    candidates = [
        candidate('7', 'dimension', [490,910,510,930]),
        candidate('9', 'dimension', [490,970,510,990]),
        candidate('20 ±0.1', 'dimension', [490,200,570,225]),
    ]
    retained, rejected = v.filter_deepseek_candidates(candidates, [frame_zone], 1000, 1000)
    assert [entry['item'].text for entry in retained] == ['9', '20 ±0.1']
    assert [entry['reason'] for entry in rejected] == ['frame_zone']


def test_deepseek_target_filter_expands_bottom_title_table_to_first_row():
    table = SegmentationRegion(kind='table', bbox=[1850,2838,4132,3409])
    candidates = [candidate('表面处理', 'note', [3466,2760,3599,2808])]
    retained, rejected = v.filter_deepseek_candidates(candidates, [table], 4963, 3509)
    assert retained == []
    assert rejected[0]['reason'] == 'inside_table'


def test_deepseek_target_filter_rejects_grounding_box_on_blank_pixels():
    image = Image.new('RGB', (1000, 1000), 'white')
    candidates = [candidate('34.5 8', 'dimension', [440,360,470,490])]
    retained, rejected = v.filter_deepseek_candidates(candidates, [], 1000, 1000, image)
    assert retained == []
    assert rejected[0]['reason'] == 'empty_grounding_box'


def test_paddle_spotting_response_maps_polygon_coordinates():
    content = (
        '20.0 +/-0.1 mm<|LOC_147|><|LOC_472|><|LOC_489|><|LOC_474|>'
        '<|LOC_487|><|LOC_555|><|LOC_147|><|LOC_551|>\n'
        'FLATNESS 0.05 A<|LOC_142|><|LOC_658|><|LOC_488|><|LOC_662|>'
        '<|LOC_488|><|LOC_725|><|LOC_145|><|LOC_721|>'
    )
    items = v.parse_items(content)
    assert len(items) == 2
    assert items[0].text == '20.0 +/-0.1 mm'
    assert items[0].bbox == pytest.approx([.147, .472, .489, .555])
    assert items[1].bbox == pytest.approx([.142, .658, .488, .725])


def test_small_image_enhancement_is_model_specific():
    image = Image.new('RGB', (640, 640), '#eeeedd')
    deepseek_image, deepseek_scale = v.prepare_vlm_image(image, 'deepseek_ocr')
    qwen_image, qwen_scale = v.prepare_vlm_image(image, 'qwen3_vl_8b')
    qwen_30b_image, qwen_30b_scale = v.prepare_vlm_image(image, 'qwen3_vl_30b_a3b')
    paddle_image, paddle_scale = v.prepare_vlm_image(image, 'paddleocr_vl_15')
    assert deepseek_image.size == (1920, 1920)
    assert deepseek_scale == 3
    assert qwen_image.size == (640, 640)
    assert qwen_scale == 1
    assert qwen_30b_image.size == (1280, 1280)
    assert qwen_30b_scale == 2
    assert paddle_image.size == (1280, 1280)
    assert paddle_scale == 2


def test_small_deepseek_image_uses_enhanced_overlapping_tiles(tmp_path, monkeypatch):
    path = tmp_path/'small.png';Image.new('RGB',(640,640),'white').save(path)
    monkeypatch.setattr(v,'bbox_has_visible_ink',lambda image,bbox:True)
    monkeypatch.setattr(v,'settings',lambda provider: ('http://localhost/v1/chat/completions','test','',v.DEEPSEEK_PROMPT,False))
    monkeypatch.setattr(pipeline,'file_to_images',lambda *a,**k:[path])
    monkeypatch.setattr('app.config.OUTPUT_DIR',tmp_path)
    calls=[]
    def request(image, config):
        calls.append(image.size)
        if len(calls) == 1:
            return '{"items":[{"kind":"dimension","text":"20","bbox":[0.1,0.2,0.3,0.4],"nominal":"20"}]}'
        return '{"items":[]}'
    monkeypatch.setattr(v,'request_tile',request)
    result=pipeline.process_drawing(path,'small.png',options=ProcessingOptions(ocr=OcrOptions(provider='deepseek_ocr')),job_id='smallvlm')
    artifact=result.page_artifacts[0]
    assert len(calls)==4
    assert artifact.effective_scale==3
    assert artifact.ocr_strategy=='vlm-small-enhanced-tiles-v1'
    assert artifact.preprocessed is True
    assert result.gdt_dimensions[0].bbox==pytest.approx([51.2,102.4,153.6,204.8])


def test_small_paddle_image_uses_local_spotting_tiles(tmp_path, monkeypatch):
    path = tmp_path/'small.png';Image.new('RGB',(640,640),'white').save(path)
    monkeypatch.setattr(v,'settings',lambda provider: ('http://localhost/v1/chat/completions','test','',v.PADDLEOCR_VL_PROMPT,False))
    monkeypatch.setattr(pipeline,'file_to_images',lambda *a,**k:[path])
    monkeypatch.setattr('app.config.OUTPUT_DIR',tmp_path)
    calls=[]
    def request(image, config):
        calls.append(image.size)
        return '{"items":[]}'
    monkeypatch.setattr(v,'request_tile',request)
    result=pipeline.process_drawing(path,'small.png',options=ProcessingOptions(ocr=OcrOptions(provider='paddleocr_vl_15')),job_id='smallpaddle')
    artifact=result.page_artifacts[0]
    assert calls==[(768,768)]*4
    assert artifact.effective_scale==2
    assert artifact.tile_count==4
    assert artifact.logical_ocr_calls==4


@pytest.mark.parametrize('provider', ['deepseek_ocr', 'qwen3_vl_8b', 'qwen3_vl_30b_a3b', 'paddleocr_vl_15'])
def test_route_skips_detectors_and_maps_tiles(tmp_path, monkeypatch, provider):
    path = tmp_path/'page.png';Image.new('RGB',(1800,200),'white').save(path)
    monkeypatch.setattr(v,'bbox_has_visible_ink',lambda image,bbox:True)
    monkeypatch.setattr(v,'settings',lambda provider: ('http://localhost/v1/chat/completions','test','',v.QWEN_PROMPT,True))
    monkeypatch.setattr(pipeline,'file_to_images',lambda *a,**k:[path])
    monkeypatch.setattr(pipeline,'extract_pdf_text_items',lambda *a,**k:pytest.fail('legacy route'))
    monkeypatch.setattr('app.config.OUTPUT_DIR',tmp_path)
    calls=[]
    def request(image,config):
        calls.append(image.size)
        return json.dumps({'items':[{'kind':'dimension','text':'⌀95.25 +0/-0.127','bbox':[.2,.2,.3,.4],
            'nominal':'95.25','upper':'0','lower':'-0.127','symbol':'⌀'}]})
    monkeypatch.setattr(v,'request_tile',request)
    result=pipeline.process_drawing(path,'drawing.png',options=ProcessingOptions(ocr=OcrOptions(provider=provider)),selected_pages=[3],job_id='vlmtest')
    assert len(calls)==2
    assert result.gdt_dimensions[1].bbox[0]==pytest.approx(264+1536*.2)
    assert all(i.review_status is None for i in result.inspection_items_v2)
    assert result.gdt_dimensions[0].lower=='-0.127'
    assert result.page_artifacts[0].page==3
    assert result.page_artifacts[0].ocr_provider==provider
    assert result.diagnostics['recognition_engine']['effective_mode']=='vlm'


def test_overlap_merges_exact_duplicates_but_retains_conflicts():
    from app.models import GdtDimensionHit
    hit=GdtDimensionHit(page=1,bubble_number=1,text='20',source_text='20',category='linear',annotation_type='linear',bbox=[0,0,100,40],properties={'vlm_evidence':[{'tile':0}]})
    duplicate=hit.model_copy(deep=True); duplicate.properties['vlm_evidence']=[{'tile':1}]
    assert len(v.dedupe([hit,duplicate]))==1
    assert len(hit.properties['vlm_evidence'])==2
    conflict=hit.model_copy(deep=True);conflict.text='21'
    assert len(v.dedupe([hit,conflict]))==2
    assert hit.properties['legacy_conflict']=='21'


def test_overlap_merges_same_text_across_model_categories_and_adjacent_boxes():
    from app.models import GdtDimensionHit
    def hit(text, category, annotation_type, bbox, tile):
        return GdtDimensionHit(page=1, bubble_number=1, text=text, source_text=text,
                               category=category, annotation_type=annotation_type, bbox=bbox,
                               properties={'vlm_evidence': [{'tile': tile}]})
    gdt = hit('Ø .200 A C', 'geometric_tolerance', 'geometric_tolerance', [278.12,106.82,322.67,115.66], 0)
    diameter = hit('⌀.200A C', 'diameter', 'diameter', [276.712,105.984,318.952,115.92], 1)
    nominal = hit('Ø31.600', 'diameter', 'diameter', [285.91,120.64,322.77,130.57], 0)
    second = hit('ø31.600', 'other', 'note', [275.944,131.928,318.184,142.968], 1)
    distinct = hit('Ø31.600', 'diameter', 'diameter', [285,160,322,171], 1)
    merged = v.dedupe([gdt, diameter, nominal, second, distinct])
    assert len(merged) == 3
    assert merged[0].annotation_type == 'geometric_tolerance'
    assert merged[1].annotation_type == 'diameter'
    assert [len(item.properties['vlm_evidence']) for item in merged] == [2, 2, 1]
    vertical_a = hit('99.000', 'linear', 'linear', [100,100,110,180], 0)
    vertical_b = hit('99.000', 'linear', 'linear', [100,185,110,265], 1)
    assert len(v.dedupe([vertical_a, vertical_b])) == 2
    vertical_subset = hit('99.000', 'linear', 'linear', [101,112,109,164], 1)
    assert len(v.dedupe([vertical_a, vertical_subset])) == 1


def test_overlap_merges_stacked_diameter_fragments_from_multiple_tiles():
    from app.models import GdtDimensionHit
    def hit(text, annotation_type, bbox, tile):
        return GdtDimensionHit(page=1, bubble_number=1, text=text, source_text=text,
                               category=annotation_type, annotation_type=annotation_type, bbox=bbox,
                               properties={'vlm_evidence': [{'tile': tile}]})
    main = hit('φ18.31+0.045', 'diameter', [1391.616, 1743.36, 1434.624, 1912.32], 6)
    lower = hit('+0.035', 'linear', [1411.584, 1744.896, 1451.52, 1778.688], 6)
    complete = hit('∅18.31⁺⁰.⁰⁴⁵₊₀.₀₃₅', 'diameter', [1393.152, 1746.432, 1453.056, 1906.176], 5)
    separate = hit('φ18.31+0.045', 'diameter', [1600, 1743, 1643, 1912], 7)
    for order in ([main, lower, complete, separate], [complete, lower, main, separate]):
        merged = v.dedupe([item.model_copy(deep=True) for item in order])
        assert len(merged) == 2
        assert [item.text for item in merged].count(complete.text) == 1
        assert [len(item.properties['vlm_evidence']) for item in merged if item.text == complete.text] == [3]
        assert [item.text for item in merged].count(separate.text) == 1


def test_overlap_merges_short_dimension_fragments_cut_by_tile_boundary():
    from app.models import GdtDimensionHit
    def hit(text, bbox, tile, tile_bbox):
        return GdtDimensionHit(page=1, bubble_number=1, text=text, source_text=text,
                               category='linear', annotation_type='linear', bbox=bbox,
                               properties={'vlm_evidence': [{'tile': tile, 'tile_bbox': tile_bbox}]})
    full = hit('6±0.04', [2222.592, 1296.384, 2327.04, 1334.784], 1, [1152, 0, 2688, 1536])
    suffix = hit('04', [2304, 1293.312, 2330.112, 1333.248], 7, [2304, 1152, 3840, 2688])
    final_digit = hit('4', [2304, 1296.384, 2333.184, 1336.32], 2, [2304, 0, 3840, 1536])
    distinct = hit('4', [2400, 1296, 2430, 1336], 7, [2304, 1152, 3840, 2688])
    for order in ([full, suffix, final_digit, distinct], [suffix, final_digit, full, distinct]):
        merged = v.dedupe([item.model_copy(deep=True) for item in order])
        assert len(merged) == 2
        assert [len(item.properties['vlm_evidence']) for item in merged if item.text == '6±0.04'] == [3]
        assert [item.text for item in merged].count('4') == 1


def test_transport_contract_and_truncation(monkeypatch):
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,*args):return json.dumps({'choices':[{'finish_reason':'stop','message':{'content':'{"items":[]}'}}]}).encode()
    class Opener:
        def open(self,request,timeout):
            body=json.loads(request.data)
            assert body['model']=='deepseek-ai/DeepSeek-OCR'
            assert body['max_tokens']==4096
            assert 'response_format' not in body
            assert body['messages'][0]['content'][0]['image_url']['url'].startswith('data:image/png;base64,')
            assert body['messages'][0]['content'][1]['text'].startswith('<image>\n<|grounding|>')
            assert request.get_header('Authorization')=='Bearer private-key'
            return Response()
    monkeypatch.setattr(v,'build_opener',lambda *args:Opener())
    config = ('https://api.siliconflow.cn/v1/chat/completions', 'deepseek-ai/DeepSeek-OCR', 'private-key', v.DEEPSEEK_PROMPT, False)
    assert v.request_tile(Image.new('RGB',(20,20)),config)=='{"items":[]}'
    monkeypatch.setattr(Response,'read',lambda *args: b'{"choices":[{"finish_reason":"length","message":{"content":"{}"}}]}')
    with pytest.raises(RuntimeError,match='finish_reason=length'):
        v.request_tile(Image.new('RGB',(20,20)),config)


def test_qwen_drawing_request_uses_nonstreaming_response(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, *args):
            return json.dumps({'choices':[{'finish_reason':'stop', 'message':{
                'content':'{"items":[{"text":"R5","bbox":[100,200,300,400]}]}'}}]}).encode()
    class Opener:
        def open(self, request, timeout):
            assert json.loads(request.data)['stream'] is False
            return Response()
    monkeypatch.setattr(v, 'build_opener', lambda *args: Opener())
    config = ('https://api.siliconflow.cn/v1/chat/completions', v.QWEN_30B_MODEL,
              'private-key', v.QWEN_30B_PROMPT, True)
    items = v.parse_items(v.request_tile(Image.new('RGB',(20,20)), config))
    assert [item.text for item in items] == ['R5']


def test_transport_reports_safe_http_status(monkeypatch):
    class Opener:
        def open(self,request,timeout):
            body = BytesIO(b'{"code":20015,"message":"max_tokens is invalid"}')
            raise HTTPError(request.full_url, 400, 'bad request', {}, body)
    monkeypatch.setattr(v,'build_opener',lambda *args:Opener())
    config = ('https://api.siliconflow.cn/v1/chat/completions', 'deepseek-ai/DeepSeek-OCR', 'private-key', v.DEEPSEEK_PROMPT, False)
    with pytest.raises(RuntimeError,match='HTTP 400（请求参数不兼容）.*code=20015.*max_tokens is invalid'):
        v.request_tile(Image.new('RGB',(20,20)),config)


def test_transport_retries_transient_timeout(monkeypatch):
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,*args):return b'{"choices":[{"finish_reason":"stop","message":{"content":"ok"}}]}'
    class Opener:
        calls = 0
        def open(self,request,timeout):
            self.calls += 1
            if self.calls < 3:
                raise TimeoutError()
            return Response()
    opener = Opener()
    waits = []
    monkeypatch.setattr(v,'build_opener',lambda *args:opener)
    monkeypatch.setattr(v,'sleep',waits.append)
    config = ('https://api.siliconflow.cn/v1/chat/completions', v.DEEPSEEK_MODEL,
              'private-key', v.DEEPSEEK_PROMPT, False)
    assert v.request_tile(Image.new('RGB',(20,20)),config) == 'ok'
    assert opener.calls == 3
    assert waits == [1,3]


def test_transport_reports_timeout_after_retries(monkeypatch):
    class Opener:
        calls = 0
        def open(self,request,timeout):
            self.calls += 1
            raise TimeoutError()
    opener = Opener()
    monkeypatch.setattr(v,'build_opener',lambda *args:opener)
    monkeypatch.setattr(v,'sleep',lambda delay:None)
    config = ('https://api.siliconflow.cn/v1/chat/completions', v.DEEPSEEK_MODEL,
              'private-key', v.DEEPSEEK_PROMPT, False)
    with pytest.raises(RuntimeError,match='请求超时（已自动重试 2 次）'):
        v.request_tile(Image.new('RGB',(20,20)),config)
    assert opener.calls == 3


def test_qwen_transport_uses_json_mode(monkeypatch):
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,*args):return b'{"choices":[{"finish_reason":"stop","message":{"content":"{\\"items\\":[]}"}}]}'
    class Opener:
        def open(self,request,timeout):
            body = json.loads(request.data)
            assert body['model'] == 'Qwen/Qwen3-VL-8B-Instruct'
            assert body['response_format'] == {'type':'json_object'}
            assert 'Return ONLY JSON' in body['messages'][0]['content'][1]['text']
            return Response()
    monkeypatch.setattr(v,'build_opener',lambda *args:Opener())
    config = ('https://api.siliconflow.cn/v1/chat/completions', v.QWEN_MODEL, 'private-key', v.QWEN_PROMPT, True)
    assert v.request_tile(Image.new('RGB',(20,20)),config) == '{"items":[]}'


def test_paddleocr_vl_transport_uses_json_mode(monkeypatch):
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,*args):return b'{"choices":[{"finish_reason":"stop","message":{"content":"{\\"items\\":[]}"}}]}'
    class Opener:
        def open(self,request,timeout):
            body = json.loads(request.data)
            assert body['model'] == 'PaddlePaddle/PaddleOCR-VL-1.5'
            assert 'response_format' not in body
            assert body['messages'][0]['content'][1]['text'] == 'Spotting:'
            return Response()
    monkeypatch.setattr(v,'build_opener',lambda *args:Opener())
    config = ('https://api.siliconflow.cn/v1/chat/completions', v.PADDLEOCR_VL_MODEL,
              'private-key', v.PADDLEOCR_VL_PROMPT, False)
    assert v.request_tile(Image.new('RGB',(20,20)),config) == '{"items":[]}'
