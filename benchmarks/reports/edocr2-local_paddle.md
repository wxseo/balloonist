# edocr2 baseline

- OCR provider: `local_paddle`
- IoU threshold: `0.3`
- Samples: 7
- Ground-truth dimensions: 80
- Predictions: 114
- Detection precision / recall / F1: 54.4% / 77.5% / 63.9%
- Normalized text accuracy on detected items: 59.7%
- End-to-end precision / recall / F1: 32.5% / 46.2% / 38.1%
- Mean matched IoU: 0.589

| Sample | Truth | Predicted | Detection F1 | Text accuracy | End-to-end F1 |
|---|---:|---:|---:|---:|---:|
| Adapterplatte | 12 | 20 | 68.8% | 90.9% | 62.5% |
| BM_part | 18 | 19 | 70.3% | 69.2% | 48.6% |
| Candle_holder | 12 | 12 | 91.7% | 45.5% | 41.7% |
| Gripper | 11 | 15 | 53.8% | 14.3% | 7.7% |
| LIU0010 | 16 | 15 | 71.0% | 63.6% | 45.2% |
| example_dwg | 5 | 17 | 45.5% | 60.0% | 27.3% |
| halter | 6 | 16 | 36.4% | 50.0% | 18.2% |

## Recall by ground-truth category

False-positive precision is reported only at the overall level because an unmatched prediction has no reliable ground-truth category.

| Category | Truth | Detected | Detection recall | Text-correct | End-to-end recall |
|---|---:|---:|---:|---:|---:|
| dimension | 80 | 62 | 77.5% | 37 | 46.2% |
