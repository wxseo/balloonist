# roboflow-technical-drawing-regions error analysis

- Provider / split: `local_paddle` / `test`
- Samples / truth / predictions: 20 / 283 / 266
- TP / FN / FP: 122 / 161 / 144
- Reason classification uses prediction, OCR Raw, and candidate evidence; it is diagnostic, not new human ground truth.

## False-negative reasons

| Reason | Count | Share of FN | Meaning |
|---|---:|---:|---|
| `rule_filtered` | 77 | 47.8% | OCR text exists but was rejected or not extracted |
| `bbox_mismatch` | 38 | 23.6% | same-category prediction overlaps but IoU is below threshold |
| `ocr_not_detected` | 23 | 14.3% | no overlapping OCR text box |
| `category_mismatch` | 10 | 6.2% | localized but classified as another category |
| `annotation_granularity` | 8 | 5.0% | prediction text lies inside a much broader ground-truth region |
| `region_not_proposed` | 5 | 3.1% | no matching non-text region proposal |

Rule-filter detail: relevant rejected candidates = 1, OCR boxes with no relevant candidate = 76.

## Category × reason

| Category | Truth | rule_filtered | bbox_mismatch | ocr_not_detected | category_mismatch | annotation_granularity | region_not_proposed |
|---|---:|---:|---:|---:|---:|---:|---:|
| dimension_region | 233 | 60 | 33 | 23 | 2 | 8 | 0 |
| gdt_region | 5 | 0 | 1 | 0 | 1 | 0 | 0 |
| note | 5 | 4 | 1 | 0 | 0 | 0 | 0 |
| part_type | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| surface_roughness | 13 | 2 | 2 | 0 | 4 | 0 | 0 |
| table | 9 | 0 | 0 | 0 | 0 | 0 | 5 |
| thread_callout | 3 | 1 | 0 | 0 | 1 | 0 | 0 |
| tolerance_region | 14 | 9 | 1 | 0 | 2 | 0 | 0 |

## Samples with most false negatives

| Sample | Truth | TP | FN | FP | Processing error |
|---|---:|---:|---:|---:|---|
| `train-00081-Examen-Autocad-Nivel-III_jpeg-rf-92fe4be094c45658bdc62e57fed56773` | 57 | 18 | 39 | 31 |  |
| `train-00052-SolidWorks-tutorial-for-beginners-Exercise-210_jpeg-rf-efd14cad1a1ab85f38ff00d42e19faae` | 50 | 24 | 26 | 28 |  |
| `valid-00008-Autodesk-Inventor-2025-Tutorial-Exercise-31-Shaft-Support-Base-_jpeg-rf-42c090a18da7e61ecf389bffd047f179` | 27 | 7 | 20 | 10 |  |
| `train-00041-GD-T-Runout_jpeg-rf-3722652dd524b83d136db52069368292` | 32 | 20 | 12 | 12 |  |
| `train-00076-Practica-de-Clase_jpeg-rf-6a3c9262e93057587dc159a85174b449` | 16 | 4 | 12 | 8 |  |
| `test-00003-342555115424183841_jpeg-rf-a1cd9f099f40be3c9a9467909b0563e7` | 17 | 9 | 8 | 7 |  |
| `train-00003-indir-2-_jpeg-rf-f5381454047e37faeae8c4ee1aedec45` | 15 | 7 | 8 | 7 |  |
| `test-00004-ind_jpeg-rf-1d038a5e6071c2af869ab38d0f9d0cf4` | 16 | 11 | 5 | 4 |  |
| `train-00059-Teknik-Resim-Gorunus-Cikarma-Ornekleri-2-Makine-Egitimi_jpeg-rf-8504d34421b161a4d8e256c92eaecb65` | 19 | 14 | 5 | 5 |  |
| `train-00030-413dqkOFEML_jpg-rf-bf1314266a52824aa1884b0c13e8d017` | 4 | 0 | 4 | 5 |  |
