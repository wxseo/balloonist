# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Drawing OCR MVP — a pipeline that ingests PDF/drawing files and produces an Excel spreadsheet with extracted dimensions, tolerances, and GD&T (Geometric Dimensioning and Tolerancing) annotations.

**Recommended Python version: 3.10 or 3.11** (PaddleOCR/PaddlePaddle support lags behind the latest Python).

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server (development)
uvicorn app.main:app --reload

# Run tests
pytest

# Run a single test file
pytest tests/test_extractors.py

# Run a single test
pytest tests/test_extractors.py -k test_extract_dimensions
```

## Architecture

```
Upload (PDF/PNG/JPG/etc.)
  └─> app/pdf.py: file_to_images()       — renders PDF pages to images
       └─> app/preprocess.py              — optional Pillow transforms (scale, grayscale, threshold, etc.)
            └─> app/ocr.py                — tiling + timeout-wrapped OCR call
                 └─> app/ocr_providers.py — pluggable providers (Protocol-based)
                        ├─ PaddleOcrProvider   (local, PP-OCRv5)
                        ├─ BaiduOcrProvider    (cloud, OAuth token management)
                        ├─ AliyunOcrProvider  (cloud, AppCode auth)
                        └─ MockOcrProvider    (for tests)
       └─> app/layout.py                  — assigns layout blocks (title_block / body) by y-position
            └─> app/extractors.py         — regex-based rule extractors
                   ├─ extract_dimensions()     — diameter, radius, angle, linear
                   ├─ extract_tolerances()    — ± tolerance, stacked limits, fit class, geometric
                   └─ extract_gdt_candidates()— scored GD&T candidates with rejection reasons
                        └─ dedupe + number_gdt_hits() — bubble numbering, top-to-bottom ordering
  └─> app/excel.py: write_excel()        — multi-sheet output (Dimensions, Tolerances, GD&T)
```

### Job Persistence

- **SQLite** (`job_store.py`) stores job metadata and results as JSON.
- Jobs are recovered on restart; any `queued`/`running` jobs are marked `failed` with a message to re-upload.
- File cleanup runs on startup and via `POST /api/cleanup`, removing uploads/outputs older than `JOB_RETENTION_SECONDS` and cache older than `CACHE_RETENTION_SECONDS`.

### OCR Caching

- `app/ocr_cache.py` caches OCR results keyed on image content hash + OCR options.
- Cache survives restarts in `data/ocr-cache/` and is cleaned by the retention policy.

### Large Image Handling

- `HARD_MAX_OCR_PIXELS` (default 50M) rejects oversized images before processing.
- PDF pages render at `PDF_RENDER_DPI` (300), but large sheets (A1/A0) are lowered per page by `app/pdf.py: effective_render_dpi()` to fit `PDF_RENDER_MAX_PIXELS` (≤ hard max). Raster uploads larger than `PDF_RENDER_MAX_PIXELS` (e.g. A0 scans at 400 DPI) are shrunk to the same budget in `normalize_image()` instead of being rejected. Rendering, text-layer and vector-PDF coordinates all use `resolve_page_render_dpis()` so they stay aligned; never compute `dpi / 72` scale independently.
- Below `FAST_MODE_PIXEL_THRESHOLD`: full preprocessing is applied.
- Above threshold: expensive preprocessing (grayscale, autocontrast, threshold, sharpen, doc orientation/unwarping) is automatically disabled to prioritize stability.
- Above `TILE_OCR_PIXEL_THRESHOLD` (4M pixels): image is split into tiles (default 1800×1800, 240px overlap) before OCR; results are deduplicated by IoU ≥ 0.45 or centroid distance ≤ 18px.

### OCR Provider Protocol

`app/ocr_providers.py` defines `OcrProvider` as a `Protocol`. Each provider:
- Receives `(image_path, page, OcrOptions)` and returns `list[TextBox]`.
- Normalizes cloud responses (Baidu, Aliyun) into the same `TextBox` format.
- Aliyun wraps responses in up to 4 layers of `{"data": ...}` or `{"result": ...}` — `unwrap_aliyun_payload()` handles this.

### Extractor Patterns

`app/extractors.py` is entirely regex-based. Key patterns:
- `DIAMETER_RE`, `RADIUS_RE`, `ANGLE_RE`, `LINEAR_RE` for dimensions
- `PLUS_MINUS_RE`, `STACKED_RE`, `FIT_RE`, `GEOMETRIC_RE` for tolerances
- `GD_T_FRAME_COMPACT_RE` for compact GD&T frames (e.g., `①2.5±0.1ABC`)
- `extract_gdt_candidates()` scores every candidate; score ≥ 70 → `status="selected"`, otherwise `status="rejected"` with reasons
- `extract_inline_stacked_tolerance_candidates()` parses stacks flattened into one line (`35.36 +0.03 -0.03`, `16.00 15.50`) — the format the crop re-reader returns; `extract_geometric_stacked_tolerance_candidates()` merges the same stacks when OCR returns one box per line.

### Detection Safeguards (raster pages)

- **Layout masking** (`app/segmentation.py: classify_rectangles`): before OCR, `table` / `gdt_frame` / `frame_zone` regions are whitened. A rectangle cluster is a `table` only if it touches the drawing frame's edge (`is_frame_anchored`) — floating clusters are part views whose dimensions must stay visible. Nested near-identical rectangles (inner + outer edge of one thick line) are collapsed (`collapse_double_edges`) before counting cells, so a boxed basic dimension is not a `gdt_frame`.
- **Missed-text recovery** (`app/vision/missed_text.py`, `OCR_RECOVER_MISSED_TEXT`, default on, RapidOCR only): finds clusters of character-sized ink (size from the median numeric OCR box) that no OCR box covers, outside title tables / FCFs / the frame margin, and OCRs each enlarged crop; readings with digits and confidence ≥ 0.75 become new boxes. Diagnostics: `pages[i].missed_text`.
- **Outlined-text PDFs** (`app/ingest/vector_pdf.py`): a page with ≥ 1000 vector paths but < 5 numeric text strings has its dimensions exported as outlines → `fallback_to_raster`; `process_drawing` then also ignores pdfium's text items for that page, so it is OCR'd.

### VLM Crop Re-read (`app/vision/crop_reader.py`)

Raster pages only, off by default (`VLM_CROP_REREAD=off|uncertain|all`, endpoint from `VLM_BASE_URL`/`VLM_MODEL`). RapidOCR locates text; `cluster_items()` groups the boxes of one annotation (same-line fragments + stacked deviation lines, ≤5 boxes), `crop_annotation()` crops it from the page at native resolution and rotates vertical text upright, the VLM transcribes it, and the reply replaces the group's boxes. `accept_vlm_text()` keeps the OCR text when the reply is empty, `NONE` (prompt asks for it when no dimension text is visible), runaway or shares too few digits (hallucination guard); fragments inside a larger annotation's box are not read alone and are dropped once it is replaced; network errors never fail the job (3 consecutive failures → page keeps OCR). Replies are cached under `CACHE_DIR/crop-vlm/` keyed on crop bytes + model + `PROMPT_VERSION` — bump `PROMPT_VERSION` when changing the prompt. Diagnostics: `pages[i].crop_reread` and `ocr_strategy` suffix `+crop-vlm-<mode>`. Benchmarks: `benchmarks/reports/edocr2-rapidocr-miss-attribution.md`.

## Environment Variables

| Variable | Provider | Description |
|---|---|---|
| `BAIDU_OCR_API_KEY` | Baidu | OAuth client ID |
| `BAIDU_OCR_SECRET_KEY` | Baidu | OAuth client secret |
| `BAIDU_OCR_ACCESS_TOKEN` | Baidu | Pre-fetched token (optional, fetched automatically) |
| `ALIYUN_OCR_APPCODE` | Aliyun | AppCode authentication |
| `ALIYUN_OCR_ENDPOINT` | Aliyun | Custom API endpoint URL |
| `ALIYUN_OCR_REQUEST_FORMAT` | Aliyun | `json` (default) or `form` |
| `ALIYUN_OCR_CONFIGURE` | Aliyun | JSON object overriding Aliyun `configure` block |

Copy `.env.example` to `.env` for local configuration. The `.env` file is gitignored.

## API Summary

- `POST /api/process` — upload a file; returns `job_id` and starts background processing
- `GET /api/jobs/{job_id}` — poll for status/result
- `GET /api/jobs/{job_id}/excel` — download the Excel output
- `GET /api/jobs` — list recent jobs (up to 100)
- `POST /api/cleanup` — trigger file retention cleanup

## Vertical (Rotated) Text Detection

竖向尺寸文字（如工程图右侧或底部标注）需要通过补充 OCR 识别。竖向检测、整图旋转补充识别和坐标逆变换逻辑在 `app/ocr.py` 中，疑似竖排堆叠公差的局部增强重识别在 `app/region_ocr.py` 中。

### 竖向检测流程

```
原始图像
  └─> should_run_vertical_ocr()  — 通过形态学核检测是否存在竖向文字候选
       └─> 命中 >= 2 个候选区域
            ├─> recognize_with_vertical_supplement()
            │    ├─ 原图 OCR + 整图旋转 90° OCR
            │    └─ 整图旋转 270° OCR → 逆变换坐标 → 去重合并（logical_ocr_calls = 3）
            └─> refine_suspicious_vertical_dimensions()
                 └─ 针对疑似竖排堆叠公差区域执行局部增强重识别（如触发则累加 logical_ocr_calls）
```

### 竖向检测参数 (`app/ocr.py`)

```python
VERTICAL_KERNEL = (3, 7)          # 形态学核：宽3高7，检测竖向笔画
# 候选区域条件（全部满足才通过）：
#   width >= 3                  # 最小宽度
#   height >= 15                # 最小高度
#   1.2 <= height/width <= 14 # 长宽比
#   ink_ratio 0.04~0.62        # 墨水密度
#   w * h <= max(800, area * 0.015)  # 面积上限

# 触发阈值：至少 2 个候选区域（should_run_vertical_ocr）
```

### 诊断判断

上传图纸后，检查 `GET /api/jobs/{job_id}` 返回的 `diagnostics.pages[0]`：

- `ocr_strategy` 包含 `"vertical-v3"` → 已运行原图 + 90°/270° 补充 OCR，并在需要时执行竖排堆叠公差局部增强
- `logical_ocr_calls` → 本页实际规划的 provider 逻辑识别调用数（不含 OAuth 和网络重试；触发 `vertical-v3` 时至少为 3）

### 调参方法

如果竖向文字**检测不到**，按以下顺序尝试（每次调完后清缓存重测）：

```python
# app/ocr.py 中 should_run_vertical_ocr() / looks_like_vertical_text_region()

# 1. 降低长宽比阈值（最有效）
if height / max(1, width) < 1.2:  # 从 1.2 降到 1.0

# 2. 降低最小高度
if height < 15:  # 从 15 降到 10

# 3. 降低触发阈值（候选数量）
if candidates >= 1:  # 从 2 降到 1

# 4. 放宽面积上限
if width * height > max(800, image_area * 0.015):  # 系数从 0.015 调到 0.02
```

### 本地调试脚本

```python
# 调试竖向检测（替换图片路径即可）
import cv2, numpy as np
from app.ocr import should_run_vertical_ocr, VERTICAL_KERNEL

path = "docs/your-drawing.png"
print(f"VERTICAL_KERNEL: {VERTICAL_KERNEL}")
print(f"should_run_vertical_ocr: {should_run_vertical_ocr(path)}")

# 手动分析候选区域
image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
h, w = image.shape[:2]
_, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
kernel = cv2.getStructuringElement(cv2.MORPH_RECT, VERTICAL_KERNEL)
merged = cv2.dilate(binary, kernel, iterations=1)
contours, _ = cv2.findContours(merged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

for c in contours:
    x, y, cw, ch = cv2.boundingRect(c)
    aspect = ch / max(1, cw)
    passes = (cw >= 3 and ch >= 15 and 1.2 <= aspect <= 14)
    if passes:
        print(f"  PASS [{x},{y} {cw}x{ch}] aspect={aspect:.2f}")
```

### 竖向检测正常但标注框方向错误

如果 notice 显示竖向 OCR 已触发，但绿色标注框**横向显示**（应为竖向）：

1. 检查 `app/ocr.py` 中 `inverse_rotated_point` 的公式是否正确（参考 commit 历史中的修复）
2. 检查 `app/extractors.py` 中 `display_bbox_for_candidate` 是否错误修改了竖向 bbox（已移除该逻辑）

### 竖向检测正常但标注框位置错误

检查 `transform_rotated_bbox` 是否传入了正确的**旋转后**图像尺寸（而非原始尺寸）：
- `recognize_vertical_supplement` 中：`width, height` 是原始图像尺寸，旋转后尺寸通过 `rotated_w/orig_height` 逻辑计算
- `region_ocr` 中：`crop_width, crop_height` 是原始裁剪尺寸
