# cadsy-cad-technical-drawings baseline

- OCR provider: `rapidocr`
- IoU threshold: `0.3`
- Samples: 16
- Ground-truth dimensions: 232
- Predictions: 246
- Detection precision / recall / F1: 86.6% / 91.8% / 89.1%
- Normalized text accuracy on detected items: 88.7%
- End-to-end precision / recall / F1: 76.8% / 81.5% / 79.1%
- Mean matched IoU: 0.688

| Sample | Truth | Predicted | Detection F1 | Text accuracy | End-to-end F1 |
|---|---:|---:|---:|---:|---:|
| part_0001_asme | 20 | 23 | 83.7% | 94.4% | 79.1% |
| part_0001_iso | 21 | 22 | 83.7% | 88.9% | 74.4% |
| part_0002_asme | 13 | 13 | 84.6% | 100.0% | 84.6% |
| part_0002_iso | 13 | 13 | 92.3% | 100.0% | 92.3% |
| part_0003_asme | 13 | 13 | 100.0% | 92.3% | 92.3% |
| part_0003_iso | 13 | 13 | 100.0% | 92.3% | 92.3% |
| part_0004_asme | 15 | 15 | 93.3% | 78.6% | 73.3% |
| part_0004_iso | 14 | 16 | 86.7% | 76.9% | 66.7% |
| part_0005_asme | 18 | 20 | 89.5% | 76.5% | 68.4% |
| part_0005_iso | 17 | 18 | 91.4% | 81.2% | 74.3% |
| part_0006_asme | 11 | 11 | 100.0% | 90.9% | 90.9% |
| part_0006_iso | 11 | 14 | 88.0% | 90.9% | 80.0% |
| part_0007_asme | 13 | 10 | 78.3% | 88.9% | 69.6% |
| part_0007_iso | 12 | 14 | 76.9% | 80.0% | 61.5% |
| part_0008_asme | 14 | 15 | 96.6% | 92.9% | 89.7% |
| part_0008_iso | 14 | 16 | 86.7% | 100.0% | 86.7% |

## Recall by ground-truth category

False-positive precision is reported only at the overall level because an unmatched prediction has no reliable ground-truth category.

| Category | Truth | Detected | Detection recall | Text-correct | End-to-end recall |
|---|---:|---:|---:|---:|---:|
| dimension | 196 | 177 | 90.3% | 153 | 78.1% |
| gdt_frame | 36 | 36 | 100.0% | 36 | 100.0% |
