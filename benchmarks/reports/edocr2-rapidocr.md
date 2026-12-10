# edocr2 baseline

- OCR provider: `rapidocr`
- IoU threshold: `0.3`
- Samples: 7
- Ground-truth dimensions: 80
- Predictions: 102
- Detection precision / recall / F1: 70.6% / 90.0% / 79.1%
- Normalized text accuracy on detected items: 72.2%
- End-to-end precision / recall / F1: 51.0% / 65.0% / 57.1%
- Mean matched IoU: 0.750

| Sample | Truth | Predicted | Detection F1 | Text accuracy | End-to-end F1 |
|---|---:|---:|---:|---:|---:|
| Adapterplatte | 12 | 17 | 82.8% | 100.0% | 82.8% |
| BM_part | 18 | 16 | 82.4% | 71.4% | 58.8% |
| Candle_holder | 12 | 12 | 100.0% | 91.7% | 91.7% |
| Gripper | 11 | 14 | 72.0% | 22.2% | 16.0% |
| LIU0010 | 16 | 17 | 84.8% | 85.7% | 72.7% |
| example_dwg | 5 | 10 | 66.7% | 60.0% | 40.0% |
| halter | 6 | 16 | 54.5% | 33.3% | 18.2% |

## Recall by ground-truth category

False-positive precision is reported only at the overall level because an unmatched prediction has no reliable ground-truth category.

| Category | Truth | Detected | Detection recall | Text-correct | End-to-end recall |
|---|---:|---:|---:|---:|---:|
| dimension | 80 | 72 | 90.0% | 52 | 65.0% |
