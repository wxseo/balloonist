# Drawing OCR benchmark

本目录用于固定识别基线，避免针对单张图纸增加规则后造成其他图纸退化。

## 第一版范围

- `eDOCr2`：7 张机械图纸，提供尺寸文本和矩形/多边形标注，可自动评测。
- `Roboflow GD&T Symbols`：固定 v9，检测框覆盖完整形位公差框，类别由框内几何特征符号决定。
- `Roboflow Technical Drawing Regions`：固定 v2，作为尺寸文字和版面区域定位的辅助评测，不含 OCR 文本真值。
- `NIST MBE PMI`：11 套官方测试件、30 页已下载并栅格化；当前处于人工复核标注阶段。
- `TechMB`：已登记为未来 OCR/VLM 辅助评测集，不参与当前尺寸框指标。

## 公开验证集与测试集（2026-11 扩展）

除上述基线外，仓库新增下载脚本 `scripts/download_public_benchmarks.py`，一键拉取并规范化以下 5 套公开验证/测试集（共 **1,113 张工程图纸**及对应 JSON 真值，统一写入 `benchmarks/data/`，不提交 Git）：

- `cadsy-cad-technical-drawings`（Apache-2.0）：65 个零件 × ASME/ISO 双制图共 130 张 PNG、130 份带像素级坐标框与文本/GD&T 框格的 JSON 真值及 STEP 模型；按 `part_id` 严格划分为 `validation`（66 张）与 `test`（64 张），完全兼容 `app.benchmarking.load_ground_truth()`。
- `ecado-rfq-engineering-drawings`：官方 `validation`（60 张）与 `test`（60 张）共 120 张 2D 工程图纸及整页结构化 JSON（含标题栏、尺寸、公差、单位、表面粗糙度、技术要求，无坐标框）。
- `nist-gdt-pmi-vlm`（NIST 使用条款）：22 页 NIST FTC 图纸及 300 条标准 GD&T/PMI 真值转录；按 `assembly_id` 严格划分为 `validation`（FTC-06..08，11 页 / 150 项）与 `test`（FTC-09..11，11 页 / 150 项），无坐标框。
- `eskd-drawings-yolo`（CC BY 4.0，署名 `eskd-vision, p4ulbr4dl3y`）：从 `dataset.tar` 提取官方 `val`（400 张）与 `test`（400 张）共 800 张图纸，覆盖纯净 CAD、扫描、复印、蓝图、水印低质压缩等退化样式，含旋转 4 点 OBB 多边形标注（8,148 尺寸、469 偏差、457 GD&T 框格、1,050 粗糙度），完全兼容 `app.benchmarking.load_ground_truth()`。
- `title-block-engineering-docs`：41 张真实超高清工程图纸（部分含中文注释与超 70M 像素大图），确定性划分为 `validation`（20 张）与 `test`（21 张），提供 86 个注释区域框用于大图压力与区域定位评测。

下载命令与目录结构：

```bash
.venv/bin/python scripts/download_public_benchmarks.py --dataset all
```

```text
benchmarks/data/
├── dev_test_index.json
├── cadsy-cad-technical-drawings/
│   ├── images/{validation,test}/
│   ├── ground_truth/{validation,test}/
│   ├── raw/
│   ├── manifest.json
│   └── source.json
├── ecado-rfq-engineering-drawings/
│   ├── images/{validation,test}/
│   ├── ground_truth/{validation,test}/
│   ├── manifest.json
│   └── source.json
├── nist-gdt-pmi-vlm/
│   ├── images/{validation,test}/
│   ├── ground_truth/{validation,test}/
│   ├── manifest.json
│   └── source.json
├── eskd-drawings-yolo/
│   ├── images/{validation,test}/
│   ├── ground_truth/{validation,test}/
│   ├── raw/
│   ├── manifest.json
│   └── source.json
└── title-block-engineering-docs/
    ├── images/{validation,test}/
    ├── ground_truth/{validation,test}/
    ├── raw/
    ├── manifest.json
    └── source.json
```

公开数据来源、固定版本和许可证见 `sources.json`。下载的数据和模型预测不会提交 Git。

## 准备数据

```bash
.venv/bin/python scripts/prepare_benchmark.py
```

数据会写入：

```text
benchmarks/data/edocr2/
├── ground_truth/
├── images/
└── source.json
```

准备 NIST 11 套测试件：

```bash
.venv/bin/python scripts/prepare_benchmark.py --dataset nist-mbe-pmi
```

会生成 220 DPI 的栅格图片和待复核建议：

```text
benchmarks/data/nist-mbe-pmi/
├── annotation_queue/   # PDF 文本层建议，不是真值
├── images/             # 30 张按页栅格化的 PNG
├── manifest.json
├── pdfs/               # 11 份官方 PDF
└── source.json
```

NIST 图纸中的 GD&T 专用字形在 PDF 文本层中并不完整，所以 `annotation_queue` 只能帮助录入，
不能直接用于计算准确率。复核时应以 PNG 的可见内容为准，将尺寸、公差框、基准分别标为
`dimension`、`gdt_frame`、`datum`，确认框、文字和类别后设置 `review_status` 为 `reviewed`，
再放入 `ground_truth/`。评测脚本会拒绝 `pending` 标注。

准备 Roboflow GD&T 公差框数据集时，任选一种方式：

```bash
# 方式一：使用 API Key 自动下载，密钥不会写入仓库
export ROBOFLOW_API_KEY="你的 Roboflow API Key"
.venv/bin/python scripts/prepare_benchmark.py --dataset roboflow-gdt-symbols

# 方式二：在网页下载 COCO JSON ZIP 后从本地导入
.venv/bin/python scripts/prepare_benchmark.py \
  --dataset roboflow-gdt-symbols \
  --roboflow-zip ~/Downloads/gd-t-symbol-detection.v9i.coco.zip
```

转换器保留 `train`、`valid`、`test` 官方划分，并生成类别数量、文件哈希、增强来源分组、
跨划分完全重复和感知哈希重复检查。下载内容写入 `benchmarks/data/roboflow-gdt-symbols/`，不提交 Git。

准备 Technical Drawing Regions 辅助集：

```bash
# 自动下载
.venv/bin/python scripts/prepare_benchmark.py --dataset roboflow-technical-drawing-regions

# 或使用网页导出的 COCO JSON ZIP
.venv/bin/python scripts/prepare_benchmark.py \
  --dataset roboflow-technical-drawing-regions \
  --roboflow-regions-zip ~/Downloads/technical-drawing.v2i.coco.zip
```

转换时将 `Dimension/width/height/depth` 归一为 `dimension_region`，并保留原始类别。
除官方划分外，还会按原图来源生成固定的 `development/test` 划分：测试集约占 20%，优先覆盖稀有类别，
同源图片不会跨组，符号说明表不会进入测试集。该数据只评测区域框，不评测尺寸文字是否识别正确。

## 运行当前流水线并生成报告

OCR 提供方必须显式指定，避免评测时意外产生云 OCR 调用：

```bash
.venv/bin/python scripts/run_benchmark.py --provider cloud_baidu
```

也可使用本地 PaddleOCR：

```bash
.venv/bin/python scripts/run_benchmark.py --provider local_paddle
```

运行结果写入：

```text
benchmarks/predictions/edocr2/<provider>/
benchmarks/reports/edocr2-<provider>.json
benchmarks/reports/edocr2-<provider>.md
```

已有预测时可跳过 OCR，只重新计算指标：

```bash
.venv/bin/python scripts/run_benchmark.py --provider cloud_baidu --evaluate-only
```

GD&T 公差框检测与类型分类使用独立评测脚本，默认只评测官方 `test` 集：

```bash
.venv/bin/python scripts/run_symbol_benchmark.py
```

每张图片对应一个预测文件：

```json
{
  "predictions": [
    {
      "category": "position",
      "score": 0.93,
      "bbox": [120, 80, 158, 118]
    }
  ]
}
```

预测框为 `[left, top, right, bottom]`。预测文件名必须与生成的真值 `sample_id` 相同，并放在
`benchmarks/predictions/roboflow-gdt-symbols/`。

Technical Drawing Regions 使用独立脚本，默认运行固定辅助测试子集：

```bash
.venv/bin/python scripts/run_region_benchmark.py --provider local_paddle
```

结果写入 `benchmarks/predictions/roboflow-technical-drawing-regions/` 和
`benchmarks/reports/roboflow-technical-drawing-regions-test-<provider>.*`。

生成逐图叠加框、HTML 图库和失败阶段统计：

```bash
.venv/bin/python scripts/analyze_region_benchmark.py --provider local_paddle
```

叠加图中绿色为 TP，橙色预测框为 FP；FN 按灰色超时、紫色类别错误、蓝色框范围不一致、
棕色规则过滤、红色 OCR 未检出区分。图片和图库保存在被 Git 忽略的数据目录，汇总报告写入
`benchmarks/reports/`。

## 指标定义

- 检测匹配：同页预测框与真值框的轴对齐 IoU 大于等于 `0.3`，按 IoU 从高到低一对一匹配。
- 检测 precision / recall / F1：只判断是否找到正确区域。
- 严格文字准确率：匹配区域中的原始字符串完全相同。
- 规范化文字准确率：统一直径符号、小数逗号、乘号和空白后完全相同。
- 端到端指标：区域匹配且规范化文字完全正确才算正确。
- 分类召回：按真值的 `category` 分别统计检出召回和端到端召回；无法可靠分类的误检仍只计入总体 precision。
- GD&T 公差框评测：类别必须相同且 IoU 大于等于 `0.5`，统计逐类 precision、recall、F1、AP@50 和 mAP@50；另统计忽略类别的框定位指标及定位后的类别准确率。
- Technical Drawing Regions：沿用 IoU 0.5 的区域检测指标；由于没有人工转录文本，不输出 OCR 文字准确率。

eDOCr2 中的 `other_info` 标注不属于尺寸，不计入当前评测。

NIST 输入必须使用生成的 PNG，不直接将含文本层的 PDF 送入识别流水线，否则会形成用官方文本层
生成真值、又用同一文本层识别的循环评测。

## 私有图纸接入原则

企业图纸应单独放在未提交 Git 的 `benchmarks/data/private/`。建议先人工复核 30–50 张图纸，并保持最终测试集不参与规则编写和模型训练。
