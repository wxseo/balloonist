# edocr2 baseline

- OCR provider: `cloud_baidu`
- IoU threshold: `0.3`
- Samples: 7
- Ground-truth dimensions: 80
- Predictions: 22
- Detection precision / recall / F1: 54.5% / 15.0% / 23.5%
- Normalized text accuracy on detected items: 58.3%
- End-to-end precision / recall / F1: 31.8% / 8.8% / 13.7%
- Mean matched IoU: 0.744

| Sample | Truth | Predicted | Detection F1 | Text accuracy | End-to-end F1 |
|---|---:|---:|---:|---:|---:|
| Adapterplatte | 12 | 1 | 15.4% | 0.0% | 0.0% |
| BM_part | 18 | 2 | 10.0% | 100.0% | 10.0% |
| Candle_holder | 12 | 5 | 58.8% | 40.0% | 23.5% |
| Gripper | 11 | 4 | 13.3% | 0.0% | 0.0% |
| LIU0010 | 16 | 1 | 11.8% | 100.0% | 11.8% |
| example_dwg | 5 | 3 | 25.0% | 100.0% | 25.0% |
| halter | 6 | 6 | 33.3% | 100.0% | 33.3% |

## Recall by ground-truth category

False-positive precision is reported only at the overall level because an unmatched prediction has no reliable ground-truth category.

| Category | Truth | Detected | Detection recall | Text-correct | End-to-end recall |
|---|---:|---:|---:|---:|---:|
| dimension | 80 | 12 | 15.0% | 7 | 8.8% |
