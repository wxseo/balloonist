# eskd-drawings-yolo baseline

- OCR provider: `rapidocr`
- IoU threshold: `0.3`
- Samples: 25
- Ground-truth dimensions: 248
- Predictions: 236
- Detection precision / recall / F1: 54.7% / 52.0% / 53.3%
- Normalized text accuracy on detected items: 65.9%
- End-to-end precision / recall / F1: 36.0% / 34.3% / 35.1%
- Mean matched IoU: 0.642

| Sample | Truth | Predicted | Detection F1 | Text accuracy | End-to-end F1 |
|---|---:|---:|---:|---:|---:|
| 070004 | 7 | 8 | 93.3% | 71.4% | 66.7% |
| 070009 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| 070022 | 8 | 9 | 70.6% | 83.3% | 58.8% |
| 070023 | 9 | 11 | 70.0% | 71.4% | 50.0% |
| 070029 | 13 | 3 | 12.5% | 0.0% | 0.0% |
| 070047 | 8 | 12 | 30.0% | 100.0% | 30.0% |
| 070061 | 9 | 7 | 62.5% | 0.0% | 0.0% |
| 070062 | 9 | 3 | 33.3% | 0.0% | 0.0% |
| 070073 | 9 | 8 | 58.8% | 80.0% | 47.1% |
| 070091 | 10 | 14 | 25.0% | 66.7% | 16.7% |
| 070098 | 11 | 13 | 66.7% | 50.0% | 33.3% |
| 070102 | 5 | 6 | 54.5% | 100.0% | 54.5% |
| 070108 | 13 | 14 | 81.5% | 54.5% | 44.4% |
| 070121 | 9 | 12 | 66.7% | 85.7% | 57.1% |
| 070127 | 9 | 10 | 52.6% | 40.0% | 21.1% |
| 070131 | 9 | 5 | 42.9% | 100.0% | 42.9% |
| 070136 | 9 | 6 | 66.7% | 80.0% | 53.3% |
| 070149 | 10 | 11 | 9.5% | 0.0% | 0.0% |
| 070159 | 10 | 9 | 84.2% | 100.0% | 84.2% |
| 070173 | 9 | 8 | 58.8% | 60.0% | 35.3% |
| 070196 | 10 | 11 | 47.6% | 80.0% | 38.1% |
| 070204 | 19 | 21 | 65.0% | 76.9% | 50.0% |
| 070208 | 9 | 10 | 10.5% | 0.0% | 0.0% |
| 070209 | 12 | 15 | 59.3% | 37.5% | 22.2% |
| 070225 | 12 | 10 | 63.6% | 71.4% | 45.5% |

## Recall by ground-truth category

False-positive precision is reported only at the overall level because an unmatched prediction has no reliable ground-truth category.

| Category | Truth | Detected | Detection recall | Text-correct | End-to-end recall |
|---|---:|---:|---:|---:|---:|
| deviation | 19 | 2 | 10.5% | 1 | 5.3% |
| dimension | 188 | 117 | 62.2% | 80 | 42.6% |
| gdt_frame | 11 | 5 | 45.5% | 0 | 0.0% |
| roughness | 30 | 5 | 16.7% | 4 | 13.3% |
