# Balloonist — 100% 本地离线运行的工程图纸智能气泡标注与检验表生成工具

[![CI](https://github.com/wxseo/balloonist/actions/workflows/ci.yml/badge.svg)](https://github.com/wxseo/balloonist/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11-3776AB.svg)](#方式二本地-python-310--311-启动)
[![Offline First](https://img.shields.io/badge/Privacy-100%25%20%E6%9C%AC%E5%9C%B0%E7%A6%BB%E7%BA%BF-10b981.svg)](#隐私与数据安全承诺)

**Balloonist** 是一套面向制造业一线质量、工艺与检验工程师的 **100% 本地离线可运行** 工程图纸解析工具。图纸全程只在你自己的电脑里运行，**断网也能算**，帮你自动完成图纸气泡编号（Ballooning）、尺寸与形位公差（GD&T）结构化提取、人工复核，并导出 FAI / PPAP / 中文检验表。

支持 **原生 CAD / 3D PMI（DXF / DWG / STEP AP242 / QIF）**、**矢量 PDF（含 `PDFSHX=1` 批注与 `PDFSHX=2` 隐藏文字层）** 以及 **扫描件 / 光栅图片（PDF / PNG / JPG / TIFF / BMP / WebP）**。

---

## 为什么要做这个工具，又为什么要开源？

> 来自「**八小时之外**」的一名十几年汽车制造从业者：

很多人看到图纸 AI 识别工具，第一句话不是夸，而是问：**「厂里图纸都涉密，你敢往 AI 上传？」**

干了十几年汽车制造，这条红线我们比谁都清楚——**公司的真图纸，一张都不能裸奔传公网。** 所以这个项目从一开始就做了两个决定：**纯本地离线运行**，并且 **完全开源**：

1. **制造业用工具，信任比功能值钱**：代码全部摆在明面上，图纸解析、气泡标注和 Excel 导出全程在你自己的电脑（或内网服务器）里完成，断网也能算，不用猜后台有没有偷偷上传。
2. **一个人的经验覆盖不了整个制造业**：机加工、冲压、模具、钣金、注塑、铸造……每个行业画图和标公差的习惯都不一样。过去很多工业软件不好用，是因为天天在产线抄检验表的人不会写代码，而会写软件的人往往没进过一天车间。现在借助 AI，这堵墙第一次被推倒——终于轮到真正懂需求、懂现场的内行人，一起把顺手的好工具造出来。

当然，它现在还远远不够完美，演示与仓库自带样图（`assets/sample.jpg`）也都是虚构图纸。但每一版迭代、每一个踩过的坑，都会在这里持续公开沉淀。

---

## 欢迎一起参与共建（不会写代码也能帮大忙）

开源不是为了炫技，而是把这扇门推开。**你不是来看热闹的，欢迎一起来造工具！**

### 如果你是制造业同行（质量 / 工艺 / SQE / 检验 / 绘图，无需写代码）

- **说出你手里最难认的标注**：直接到 [GitHub Issues](https://github.com/wxseo/balloonist/issues) 留言——你最头疼的是**什么功能和使用场景**？**呼声最高的优先往工具里加。**
- **提交难例样图与预期结果**：遇到漏识别、错识别或公式算错，欢迎贴出对比截图与正确结果，帮助我们补齐规则和回归用例。
- **补充行业习惯与模板需求**：欢迎分享你所在行业（冲压 / 模具 / 机加 / 钣金等）的常用公差标法、量具映射习惯，或希望支持的 Excel 检验表模板格式。

> ⚠️ **保密红线提醒**：提交 Issue、截图或测试样图前，**请务必使用自制虚构图或完成彻底脱敏**，切勿上传任何包含公司名称、图号、客户标识或涉密结构的真实生产图纸。

### 如果你是开发者（Python / FastAPI / CV / 前端）

欢迎 Fork 后提交 Pull Request，以下几个方向最容易切入：

| 模块路径 | 适合贡献的内容 |
|---|---|
| `app/extractors.py` | 尺寸、公差、螺纹、倒角、表面粗糙度、GD&T 框格解析规则与正则补强 |
| `app/rules/` | ISO / GB / ASME 未注公差表、孔轴配合查表与逻辑冲突校验规则 |
| `app/ingest/` | DXF / DWG / STEP / QIF / 矢量 PDF 特殊实体与字体解码 |
| `app/template_export.py` | 更多行业标准检验表模板（FAI / PPAP / IQC / OQC / 客户自定义格式） |
| `static/` | 气泡复核工作台交互体验、快捷键与多语言完善 |

提交 PR 前建议在本地运行基础测试确认无回归：

```bash
pytest -q
python scripts/run_regression_suite.py
```

---

## 隐私与数据安全承诺

- **默认 100% 离线**：开箱默认 `AUTH_REQUIRED=false`、`DEFAULT_OCR_PROVIDER=rapidocr`（本地 ONNX 推理），全程无强制账号登录、无遥测统计、无公网图纸上传。
- **数据完全留存本地**：上传图纸、历史任务数据库与 OCR 缓存仅保存在本地 `data/` 目录，可随时在界面或通过清理接口删除。
- **可选扩展完全由你控制**：仅当你主动在页面「配置 OCR / VLM 模型」弹窗或 `.env` 中填写了外部端点 / API Key 并切换至对应引擎时，才会向你指定的地址发起请求（同样支持指向本机或内网的 Ollama / LM Studio / mlx-vlm / vLLM）。

---

## 快速启动

### 方式一：Docker Compose 一键部署（推荐，100% 离线可用）

```bash
git clone https://github.com/wxseo/balloonist.git
cd balloonist
docker compose up -d --build
```

启动后浏览器访问 **http://127.0.0.1:8000** 即可使用（默认免登录、默认离线 RapidOCR 引擎）。

国内环境构建可传入镜像源加速：

```bash
APT_MIRROR=https://mirrors.tuna.tsinghua.edu.cn/debian \
PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
docker compose build
```

### 方式二：本地 Python 3.10 / 3.11 启动

```bash
git clone https://github.com/wxseo/balloonist.git
cd balloonist
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

AUTH_REQUIRED=false DEFAULT_OCR_PROVIDER=rapidocr uvicorn app.main:app --host 127.0.0.1 --port 8000
```

> 如需在车间或办公室局域网内共享给同事访问，将 `--host 127.0.0.1` 改为 `--host 0.0.0.0` 即可。

---

## 核心架构与能力

```text
上传图纸 (DXF / DWG / STEP / QIF / Vector PDF / Scanned PDF / PNG / JPG / TIFF)
  ├─> Channel A: 原生 CAD / 3D PMI 解析 (app/ingest/dxf_reader.py, step_pmi_reader.py)
  ├─> Channel B: 矢量 PDF 三层文本 + GDT/AMGDT 字体解码 (app/ingest/vector_pdf.py)
  └─> Channel C: 图幅/表格/FCF 版面分割与排除区涂白 (app/segmentation.py)
        └─> 本地离线 RapidOCR (默认) / PaddleOCR / 可选本地或云端 VLM 局部复核
  └─> 确定性规则引擎 (app/rules/): ISO 2768-f/m/c/v + ISO 286 孔轴配合查表 + 逻辑冲突红灯拦截
  └─> 标准特征 Schema + ISO 5457 / ASME Y14.1 图幅分区 Zone 计算 (app/schema/characteristic.py)
  └─> HITL 人工复核工作台 (static/):
        ├─ 绿/黄/红三色质量门禁 + Tab 快捷跳转 + 原图局部切片对比 + 90° 局部重识别
        ├─ 画布框选补标、点击落泡、气泡拖拽重排、右键快捷编辑与页面刷新状态保持
        ├─ 排除区（Protected Area）画布框选涂白重跑
        ├─ ECN 新旧版本比对（ORB 空间配准 + 气泡继承 + 三色差异叠加图 + ECN 差异 Excel）
        ├─ 企业自定义 OCR 符号纠偏字典 & 界面内置 OCR / VLM 模型可视化配置
        └─ 批量图纸队列与 ZIP 汇总包导出
  └─> 专业报告导出 (app/template_export.py):
        ├─ AS9102 Form 3 (FAI，含 Page/Zone、局部截图内嵌、数量展开 1.1/1.2)
        ├─ AIAG PPAP Dimensional Results
        ├─ 中文标准版检验表 / 尺寸检测报告 / 自定义列导出
        └─ ECN 差异对比报告 (.xlsx) & 批量 ZIP 汇总包
```

---

## 可选本地 VLM 增强（局部复核 + 标题栏自动抽取）

对于模糊扫描件、竖排复杂公差或标题栏信息抽取，可以接入本机或局域网内的 OpenAI 兼容视觉大模型（例如 **Ollama**、**LM Studio**、Apple Silicon 上的 **`mlx-vlm`** 或 **`vLLM`**，推荐 `Qwen3-VL-8B-Instruct` 等模型）。

**两种配置方式任选其一**：

1. **页面内可视化配置（推荐，免改文件）**：点击工作台顶部识别引擎菜单或首页的 **「配置模型」**，选择预设（Ollama / LM Studio / mlx-vlm / vLLM）或填写地址，点击测试连接并保存即可实时生效。
2. **环境变量配置**：

```bash
# 可选：自定义本地 VLM 地址（不设时自动探测 http://127.0.0.1:8090/v1）
export VLM_BASE_URL="http://127.0.0.1:8090/v1"
export VLM_MODEL="mlx-community/Qwen3-VL-8B-Instruct-4bit"
```

检测到 VLM 在线后，可按任务开关低置信裁图复核（`vlm_crop_reread=uncertain`）并自动回填标题栏 `part_number`、`material`、`part_name` 及默认未注公差标准。

---

## 核心 API 速览

| 接口 | 说明 |
|---|---|
| `GET /api/health` | 健康检查探针 |
| `GET /api/config` | 运行时配置、可用引擎/格式及本地 VLM 在线探测 |
| `GET/PUT /api/settings/models` | 查询与热更新本地 OCR / VLM 模型配置 |
| `POST /api/process` | 上传单张图纸（支持 DXF/STEP/QIF/PDF/图片及 `protected_areas`、`vlm_crop_reread`） |
| `POST /api/jobs/{job_id}/reprocess` | 复用已上传原图应用新的排除区（Protected Areas）重新识别 |
| `GET /api/jobs/{job_id}` | 轮询任务状态、识别特征、质量门禁与标题栏元数据 |
| `GET /api/jobs/{job_id}/excel` | 导出正式模板（`?template=standard\|size_report\|as9102_form3\|ppap\|custom&embed_crops=true&expand_quantity=true`），未处置红灯项默认返回 HTTP `409` 拦截 |
| `POST /api/jobs/{job_id}/compare/{old_job_id}` | Layer 5 ECN 新旧图纸比对、气泡继承与三色差异图生成 |
| `GET /api/jobs/{job_id}/compare/{old_job_id}/excel` | 下载三色高亮 ECN 差异对比报告（`.xlsx`） |
| `POST /api/batches` / `GET /api/batches` | 创建与查询批量图纸队列（单次最多 50 张） |
| `GET /api/batches/{batch_id}/export-zip` | 按模板打包下载批次内全部检验表 + `batch_summary.xlsx` |
| `GET/POST/DELETE /api/custom-dictionary` | 企业自定义 OCR 符号纠偏字典 CRUD |

---

## 评测基准与测试验证

### 运行单元测试与离线回归门禁

```bash
# 全量单元测试（550+ 用例）
pytest -q

# 合成回归门禁（DXF Text Override + ISO 2768/286 + 矢量 PDF 三层 SHX + 红灯冲突拦截 + STEP AP242 PMI）
python scripts/run_regression_suite.py
```

### 公开工程图数据集基线成绩（`benchmarks/reports/`）

| 数据集 | 评测模式 | Det F1 | Text Acc | **E2E F1 / Recall** | 备注 |
|---|---|---|---|---|---|
| 合成回归门禁（DXF / Vector PDF / STEP） | 离线确定性 | — | — | **100.0% Recall (4/4)** | CI 强门禁 |
| `cadsy` (`validation`, 66 张) | RapidOCR 离线 | 85.9% | 86.1% | **73.9% E2E F1** | FCF 召回 98.7% |
| `cadsy` (`val16`) | RapidOCR + 本地 Qwen3-VL-8B | — | — | **79.1% E2E F1** | 召回 81.5% |
| `edocr2` (7 张) | RapidOCR 离线 | 79.1% | 72.2% | **57.1% E2E F1** | 含复杂 GD&T |
| `eskd-drawings-yolo` (`val25`) | RapidOCR 离线 | 53.3% | 65.9% | **35.1% E2E F1** | 退化扫描图 + ESKD 规则 |
| `nist-gdt-pmi-vlm` (`validation`, 11 页) | RapidOCR 离线 | — | — | **30.7% Exact / 42.0% Nominal** | 文本级基线 |
| `ecado-rfq` 标题栏抽取 (`n=10`) | 本地 Qwen3-VL-8B | — | — | **Part No. 100% / Material 100%** | 标题栏自动回填 |

---

## 环境变量说明

完整配置模板见 [`.env.example`](.env.example)。核心常用项：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `DEPLOYMENT_EDITION` | `oss` | 开源离线版默认模式 |
| `AUTH_REQUIRED` | `false` | 是否启用登录鉴权（本地离线版默认关闭） |
| `DEFAULT_OCR_PROVIDER` | `rapidocr` | 默认识别引擎（`rapidocr` / `local_paddle` / `cloud_baidu` / `cloud_aliyun` / `qwen3_vl_30b_a3b`） |
| `QUALITY_GATE_GREEN_THRESHOLD` | `0.90` | 质量门禁绿灯置信度阈值 |
| `QUALITY_GATE_YELLOW_THRESHOLD` | `0.70` | 质量门禁黄灯置信度阈值（低于则标红阻断正式导出） |
| `VLM_BASE_URL` / `VLM_MODEL` | 自动探测 `:8090` | 可选本地或远程 OpenAI 兼容 VLM 端点 |
| `OCR_CACHE_ENABLED` | `true` | 是否开启基于图片内容哈希的 OCR 磁盘缓存 |

---

## License

Apache License 2.0 — 详见 [LICENSE](LICENSE) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
