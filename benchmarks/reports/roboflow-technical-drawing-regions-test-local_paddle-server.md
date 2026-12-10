# roboflow-technical-drawing-regions drawing-region baseline

- Split: `test`
- Prediction source: `local_paddle`
- IoU threshold: `0.5`
- Samples: 20
- Missing prediction files: 0
- Processing errors: 4
- Ground-truth regions: 283
- Predictions: 174
- Precision / recall / F1: 17.2% / 10.6% / 13.1%
- mAP@50: 10.1%
- Class-agnostic localization precision / recall / F1: 19.5% / 12.0% / 14.9%
- Category accuracy on localized frames: 88.2%

| Category | Truth | Predicted | Precision | Recall | F1 | AP@50 |
|---|---:|---:|---:|---:|---:|---:|
| dimension_region | 233 | 131 | 17.6% | 9.9% | 12.6% | 5.5% |
| gdt_region | 5 | 15 | 26.7% | 80.0% | 40.0% | 50.0% |
| note | 5 | 3 | 0.0% | 0.0% | 0.0% | 0.0% |
| part_type | 1 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| surface_roughness | 13 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| table | 9 | 10 | 30.0% | 33.3% | 31.6% | 25.0% |
| thread_callout | 3 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| tolerance_region | 14 | 15 | 0.0% | 0.0% | 0.0% | 0.0% |

> This auxiliary benchmark measures bounding-box localization only; it does not measure OCR text accuracy.
