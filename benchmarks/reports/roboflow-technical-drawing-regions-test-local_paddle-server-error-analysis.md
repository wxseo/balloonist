# roboflow-technical-drawing-regions error analysis

- Provider / split: `local_paddle` / `test`
- Samples / truth / predictions: 20 / 283 / 174
- TP / FN / FP: 30 / 253 / 144
- Reason classification uses prediction, OCR Raw, and candidate evidence; it is diagnostic, not new human ground truth.

## False-negative reasons

| Reason | Count | Share of FN | Meaning |
|---|---:|---:|---|
| `rule_filtered` | 114 | 45.1% | OCR text exists but was rejected or not extracted |
| `timeout` | 87 | 34.4% | OCR processing timeout |
| `ocr_not_detected` | 24 | 9.5% | no overlapping OCR text box |
| `bbox_mismatch` | 21 | 8.3% | same-category prediction overlaps but IoU is below threshold |
| `category_mismatch` | 4 | 1.6% | localized but classified as another category |
| `region_not_proposed` | 3 | 1.2% | no matching non-text region proposal |

Rule-filter detail: relevant rejected candidates = 1, OCR boxes with no relevant candidate = 113.

## Category × reason

| Category | Truth | rule_filtered | timeout | ocr_not_detected | bbox_mismatch | category_mismatch | region_not_proposed |
|---|---:|---:|---:|---:|---:|---:|---:|
| dimension_region | 233 | 99 | 70 | 23 | 16 | 2 | 0 |
| gdt_region | 5 | 0 | 0 | 0 | 0 | 1 | 0 |
| note | 5 | 3 | 1 | 0 | 1 | 0 | 0 |
| part_type | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| surface_roughness | 13 | 7 | 5 | 1 | 0 | 0 | 0 |
| table | 9 | 0 | 3 | 0 | 0 | 0 | 3 |
| thread_callout | 3 | 1 | 1 | 0 | 0 | 1 | 0 |
| tolerance_region | 14 | 3 | 7 | 0 | 4 | 0 | 0 |

## Samples with most false negatives

| Sample | Truth | TP | FN | FP | Processing error |
|---|---:|---:|---:|---:|---|
| `train-00081-Examen-Autocad-Nivel-III_jpeg-rf-92fe4be094c45658bdc62e57fed56773` | 57 | 0 | 57 | 0 | TimeoutError: OCR 超过 60 秒未完成。建议切换快速模式、降低倍率，或裁剪后只识别局部区域。 |
| `train-00052-SolidWorks-tutorial-for-beginners-Exercise-210_jpeg-rf-efd14cad1a1ab85f38ff00d42e19faae` | 50 | 5 | 45 | 37 |  |
| `train-00041-GD-T-Runout_jpeg-rf-3722652dd524b83d136db52069368292` | 32 | 8 | 24 | 19 |  |
| `valid-00008-Autodesk-Inventor-2025-Tutorial-Exercise-31-Shaft-Support-Base-_jpeg-rf-42c090a18da7e61ecf389bffd047f179` | 27 | 3 | 24 | 14 |  |
| `test-00004-ind_jpeg-rf-1d038a5e6071c2af869ab38d0f9d0cf4` | 16 | 0 | 16 | 4 |  |
| `train-00076-Practica-de-Clase_jpeg-rf-6a3c9262e93057587dc159a85174b449` | 16 | 0 | 16 | 0 | TimeoutError: OCR 超过 60 秒未完成。建议切换快速模式、降低倍率，或裁剪后只识别局部区域。 |
| `test-00003-342555115424183841_jpeg-rf-a1cd9f099f40be3c9a9467909b0563e7` | 17 | 2 | 15 | 18 |  |
| `train-00003-indir-2-_jpeg-rf-f5381454047e37faeae8c4ee1aedec45` | 15 | 1 | 14 | 24 |  |
| `train-00078-By-Sven-Gleich-Own-work_png-rf-ea2b8cf5f290e0bfa7b56911776a1d7b` | 11 | 0 | 11 | 0 | TimeoutError: OCR 超过 60 秒未完成。建议切换快速模式、降低倍率，或裁剪后只识别局部区域。 |
| `train-00059-Teknik-Resim-Gorunus-Cikarma-Ornekleri-2-Makine-Egitimi_jpeg-rf-8504d34421b161a4d8e256c92eaecb65` | 19 | 9 | 10 | 4 |  |
