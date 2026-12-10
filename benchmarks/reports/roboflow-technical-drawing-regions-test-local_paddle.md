# roboflow-technical-drawing-regions drawing-region baseline

- Split: `test`
- Prediction source: `local_paddle`
- IoU threshold: `0.5`
- Samples: 20
- Missing prediction files: 0
- Processing errors: 0
- Ground-truth regions: 283
- Predictions: 266
- Precision / recall / F1: 45.9% / 43.1% / 44.4%
- mAP@50: 20.6%
- Class-agnostic localization precision / recall / F1: 49.6% / 46.6% / 48.1%
- Category accuracy on localized frames: 92.4%

| Category | Truth | Predicted | Precision | Recall | F1 | AP@50 |
|---|---:|---:|---:|---:|---:|---:|
| dimension_region | 233 | 198 | 54.0% | 45.9% | 49.7% | 31.0% |
| gdt_region | 5 | 18 | 16.7% | 60.0% | 26.1% | 36.0% |
| note | 5 | 2 | 0.0% | 0.0% | 0.0% | 0.0% |
| part_type | 1 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| surface_roughness | 13 | 7 | 71.4% | 38.5% | 50.0% | 30.1% |
| table | 9 | 17 | 23.5% | 44.4% | 30.8% | 31.3% |
| thread_callout | 3 | 1 | 100.0% | 33.3% | 50.0% | 33.3% |
| tolerance_region | 14 | 23 | 8.7% | 14.3% | 10.8% | 3.0% |

> This auxiliary benchmark measures bounding-box localization only; it does not measure OCR text accuracy.
