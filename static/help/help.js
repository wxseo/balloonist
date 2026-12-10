const HELP_I18N = {
  zh: {
    title: "使用帮助与隐私政策｜工程图纸工作台",
    brandAria: "图纸智标首页",
    brand: "图纸智标",
    helpCenter: "AI 图纸气泡标注",
    docsTag: "使用帮助",
    searchPlaceholder: "搜索功能、快捷键或常见问题…",
    clearSearch: "清空筛选",
    searchEmptyTitle: "未找到匹配的帮助条目",
    searchEmptyDesc: "试试搜索「DXF」「快捷键」「质量门禁」「删除」或清空关键词浏览全部内容。",
    searchMatches: "找到 {count} 个相关章节",
    logout: "退出登录",
    backWorkbench: "返回工作台",

    tocStart: "快速开始",
    tocOverview: "概览",
    navGuide: "使用指南",
    tocFormats: "支持格式与通道",
    tocModels: "OCR 与 VLM 分工",
    tocWorkflow: "工作台与复核",
    tocReview: "质量门禁与复核",
    tocShortcuts: "快捷键速查",
    tocExports: "导出与进阶工具",
    tocCompliance: "隐私与支持",
    navPrivacy: "隐私说明",
    navFaq: "常见问题",

    editionOssTitle: "开源私有化模式",
    editionOssDesc: "本地离线解析 · 免登录 · 图纸默认不离开本机",
    editionSaasTitle: "公开试用云端版",
    editionSaasDesc: "微信扫码登录 · 账号历史隔离 · 每日免费额度",

    heroBadgeOss: "本地离线运行 · 开箱即用",
    heroBadgeSaas: "公开免费试用 · 扫码即用",
    heroTitle: "从一张图纸，<br /><em>到可核对的检测数据</em>",
    heroLead: "涵盖 CAD/PDF/扫描图纸解析、三色质量门禁复核、气泡编号与检验表导出操作说明，以及完整的数据处理与隐私政策。",
    startReading: "开始阅读",
    jumpShortcuts: "快捷键速查",
    viewPrivacy: "查看隐私政策 →",
    formats: "支持格式",
    fileLimit: "单文件上限",
    fileLimitValue: "100 MB / 文件",
    specRules: "内置公差标准",
    specExports: "导出交付物",
    secretTitle: "使用前提示：图纸可能包含商业秘密",
    secretText: "请确认您有权上传和处理文件，并在上传前移除与识别任务无关的个人信息、密钥或其他敏感内容。",

    quickTitle: "四步完成一次识别",
    quickLeadOss: "打开工作台即可直接上传本地图纸，或点击「示例图纸」零门槛体验完整气泡标注流程。",
    quickLeadSaas: "未登录可直接点击「示例图纸」体验完整流程；上传您自己的图纸前，请先完成微信扫码登录。",
    step1Title: "上传图纸",
    step1Text: "支持拖入 DXF、DWG、STEP/QIF、PDF 或 PNG/JPG/TIFF/BMP/WebP，单文件最大 100 MB；多页 PDF 可预览勾选页面。",
    step2Title: "多通道自动提取",
    step2TextOss: "自动路由 CAD/矢量层或本地离线 RapidOCR 提取尺寸、上下偏差、配合公差与 GD&T 形位公差，并生成编号气泡。",
    step2TextSaas: "自动路由 CAD/矢量层与云端/离线 OCR 提取尺寸、上下偏差、配合公差与 GD&T 候选，并生成编号气泡。",
    step3Title: "门禁核对与补标",
    step3Text: "按 Tab 键快速定位红/黄低置信项，结合原图切片修改数值、拖拽调整气泡、点击打点补标或框选排除区重跑。",
    step4Title: "导出交付物",
    step4Text: "一键导出带编号的气泡图纸，以及标准版、AS9102 Form 3、AIAG PPAP 或自定义列 Excel 检测表。",

    formatsTitle: "支持格式与三通道解析",
    formatsLead: "不同来源的工程图纸会自动进入对应解析通道。优先上传矢量 PDF 或原生 CAD 文件，可获得更高精度与更少人工复核量。",
    chATag: "零误差首选",
    chATitle: "原生 CAD / 3D PMI",
    chADesc: "直接读取实体标注与模型公差树，不依赖图像 OCR，自带精确坐标与公差上下限。",
    chBTag: "高精度",
    chBTitle: "矢量 PDF 三层解析",
    chBDesc: "直接抽取原生文本、AutoCAD PDFSHX 批注层与隐藏文字层，内置 GDT/AMGDT 特殊字体符号解码。",
    chCTag: "通用兼容",
    chCTitle: "扫描件与光栅图像",
    chCDesc: "自动分割图幅/标题栏/形位公差框，默认调用本地离线 RapidOCR 分块识别，可选配本地 VLM 复读疑难标注。",

    modelsTitle: "OCR 与 VLM 模型分工与配置",
    modelsLead: "扫描图纸必须依赖 OCR 完成文字定位与初识（系统已内置离线 RapidOCR，无需额外配置）；VLM 视觉大模型完全可选，用于关键区域与疑难项的精度增强。",
    modelOcrBadge: "扫描件必选 · 已内置",
    modelOcrTitle: "OCR 基础识别引擎",
    modelOcrDesc: "负责对扫描件/光栅图进行全图分块检测、精确坐标定位与初轮字符识别（原生 DXF/STEP/纯矢量 PDF 无需 OCR）。默认自带 RapidOCR 离线开箱即用，也可按需扩展 PaddleOCR、百度 OCR 或阿里云 OCR。",
    modelVlmBadge: "完全可选 · 精度增强",
    modelVlmTitle: "VLM 视觉大模型",
    modelVlmDesc: "不配置 VLM 也能完整运行全部识别与导出流程。为避免幻觉与坐标漂移，本系统绝不让 VLM 零样本通读整张图纸，而是严格限定在以下 3 个高价值局部任务中发挥作用：",
    vlmRole1Title: "标题栏与技术要求抽取",
    vlmRole1Desc: "仅裁切标题栏与技术说明区域，结构化提取图号、零件名称、材料、版本、表面粗糙度及未注公差标准（如 ISO 2768-mK、GB/T 1804-m）。",
    vlmRole2Title: "疑难标注切片复读",
    vlmRole2Desc: "RapidOCR 定位坐标后，可将低置信度、竖排旋转或上下堆叠偏差的单个标注切片交由 VLM 复读纠偏（支持关闭 / 仅低置信 / 全部三档策略）。",
    vlmRole3Title: "红灯规则冲突定向复核",
    vlmRole3Desc: "当确定性规则引擎捕获上下偏差倒挂、小数点缺失或 O/0/I 混淆等红灯冲突时，自动将对应区域放大 2.5× 后交给 VLM 二次核验。",
    modelConfigHowTitle: "如何在工作台配置扩展 OCR 与 VLM？",
    modelConfigHowDesc: "在工作台顶部点击「RapidOCR ▾」→「配置 OCR / VLM 模型…」（或首页上传栏点击「配置模型」），即可填写本地 Ollama / mlx-vlm / vLLM 或云端 API 地址、一键测试连接并保存生效（无需重启服务）。涉密图纸强烈建议使用本地 VLM，保证图纸切片不离开内网。",

    reviewTitle: "三色质量门禁与人工复核",
    reviewLead: "识别结果会受到图纸清晰度、字体、旋转角度与标注密度影响。系统用于加速整理与拦截风险，最终质量判定仍需人工复核。",
    gateGreenTitle: "绿灯 · 高置信度（≥ 90%）",
    gateGreenDesc: "提取置信度高且通过 ISO 2768 / ISO 286 规则校验，通常无需修改，可快速抽检通过。",
    gateYellowTitle: "黄灯 · 建议复核（70% – 89%）",
    gateYellowDesc: "存在轻微模糊、竖排旋转或罕见符号，建议按 Tab 键对照原图切片逐项确认。",
    gateRedTitle: "红灯 · 冲突拦截（< 70% 或逻辑异常）",
    gateRedDesc: "如上下偏差倒挂、符号解析冲突。导出正式报表前系统会提示先复核并消红，防止误数据流出。",
    feature1Title: "原图切片对比 + 90° 重识别",
    feature1Text: "点击任意气泡或表格行打开复核弹窗，直接对照原图高清局部切片修改数值；竖向文字识别不准时可一键旋转 90° 重跑局部 OCR。",
    feature2Title: "点击打点补标 & 框选补标",
    feature2Text: "开启工具栏「点击打点」模式后，在图纸任意位置单击即可直接落气泡；也可以拖拽框选区域触发局部 OCR 自动识别并入表。",
    feature3Title: "排除区（Protected Area）重跑",
    feature3Text: "遇到技术要求、图签、明细表等干扰文字时，在画布上框选排除区并点击重跑，后端会自动涂白该区域后重新识别。",
    feature4Title: "实时保存与导出前复核",
    feature4Text: "所有人工修改都会保存在当前任务记录中，历史图纸库随时可重新打开继续编辑；Excel 与气泡图始终基于当前复核结果生成。",

    shortcutsTitle: "快捷键与画布操作速查",
    shortcutsLead: "复核高密度图纸时，配合快捷键与底部宽表视图可成倍提升核对效率。",
    kbdDrag: "拖动",
    kbdWheel: "滚轮",
    kbdClick: "单击气泡",
    kbdSearch: "/",
    scTab: "依次跳转到下一个 / 上一个红黄待复核项",
    scPan: "按住空格拖拽画布平移（不误触打点或框选）",
    scZoom: "以指针为中心缩放图纸，查看微小公差细节",
    scEsc: "退出「点击打点」模式或关闭当前弹窗",
    scBubble: "联动高亮数据表对应行，双击打开编辑复核弹窗",
    scHelpSearch: "在当前帮助页快速聚焦顶部搜索框",

    exportsTitle: "导出模板与进阶工具",
    exportsLead: "除常规尺寸表外，工作台内置首件检验（FAI）、工程变更比对与批量处理能力。",
    expTemplateTitle: "多标准检验表导出",
    expTemplateDesc: "支持标准版检验表、尺寸检测报告、AS9102 Form 3（含图幅分区 Zone 与局部截图内嵌）、AIAG PPAP 及自定义字段导出。",
    expEcnTitle: "ECN 新旧图纸比对",
    expEcnDesc: "自动空间配准新旧版本图纸，继承原气泡编号并标注新增/修改/删除项，可导出三色差异气泡图与 ECN 差异 Excel。",
    expBatchTitle: "批量队列与 ZIP 汇总",
    expBatchDesc: "一次性提交多张图纸排队识别，完成后统一打包下载全套气泡图与 Excel 汇总表。",
    expDictTitle: "自定义 OCR 纠偏字典",
    expDictDesc: "针对企业常用特殊字体或符号误识（如 Φ/⌀、± 等），可维护专属映射规则，后续识别自动生效。",

    privacyTitle: "隐私政策与数据处理",
    effectiveDate: "更新日期：2026 年 12 月",
    privacyOssTitle: "当前为本地开源部署模式：默认 100% 离线处理",
    privacyOssDesc: "图纸上传、RapidOCR/CAD 解析与数据存储全部在您自己的服务器/本机完成，除非您主动配置外部云 OCR 或云端 VLM 接口，否则不会向第三方发送任何图纸数据。",
    privacySaasTitle: "当前为公开云端试用模式：按账号隔离历史数据",
    privacySaasDesc: "公开试用版通过微信开放平台确认登录身份并隔离不同用户的任务记录。涉密或严格受控的工程图纸，建议使用开源版在内网私有部署。",
    dataTitle: "我们处理哪些信息",
    drawingData: "图纸与识别结果",
    drawingDataText: "您上传的文件、生成的页面图像、识别文本、尺寸、公差、标注位置及导出文件，用于完成识别、复核编辑和报告导出。",
    feedbackData: "反馈信息",
    feedbackDataText: "您主动提交的问题描述、复核纠偏记录及可选联系方式，用于定位故障、改进识别效果和回复问题。",
    wechatData: "登录身份信息（仅公开云端版）",
    wechatDataText: "在启用微信扫码登录的公开试用版中，微信开放平台返回的用户标识、昵称和头像用于登录与隔离不同用户的历史记录；本地开源版不采集任何账号信息。",
    deleteTitle: "如何删除数据",
    deleteJob: "<strong>删除单个或多个图纸：</strong>打开「历史图纸库」，勾选记录并点击删除。该操作会永久移除任务记录、对应上传文件、输出文件及该任务下的反馈，且不可恢复。",
    deleteAccount: "<strong>清理本地数据或申请删除账户数据：</strong>私有部署可直接清理服务端 <code>data/</code> 目录或调用清理接口；公开试用版可在识别结果页通过「试用反馈」提交删除账户数据申请。",
    deleteThirdParty: "<strong>第三方侧数据：</strong>如您使用了公开试用版或自行配置了第三方云 OCR 服务商，其保留的数据需依据对应服务商的隐私政策另行申请。",
    thirdPartyTitle: "第三方处理说明",
    localGlyph: "本",
    localEngine: "本地离线引擎（开源版默认）",
    localEngineText: "默认使用本地 RapidOCR（ONNX）及内置 CAD/矢量解析器，全程在部署环境内运行，不向任何外部服务器传输图纸。",
    cloudGlyph: "云",
    cloudOptional: "可选云端服务（仅公开版或自行配置时）",
    cloudOptionalText: "仅当部署方主动启用微信扫码登录或配置第三方云 OCR / 视觉模型接口时，相关授权信息或页面切片才会发送至对应服务商。",
    viewTencent: "腾讯隐私保护平台 ↗",
    viewBaidu: "百度智能云隐私政策 ↗",
    securityTitle: "安全与您的责任",
    securityText: "对于涉密或受严格管控的工程图纸，强烈建议使用开源版进行内网离线私有部署。请勿向非授权环境上传国家秘密、受出口管制资料或无关的个人敏感信息。",

    faqTitle: "常见问题",
    faqLead: "高频使用问题与排障建议。",
    faq1QOss: "开源离线版需要登录或联网吗？",
    faq1AOss: "不需要。默认开源私有化模式（DEPLOYMENT_EDITION=oss）开箱即用，无需登录也不联网；只有公开云端演示版会启用微信扫码登录以隔离不同用户的历史记录。",
    faq1QSaas: "为什么公开试用版上传图纸前需要微信登录？",
    faq1ASaas: "登录用于确认用户身份并隔离不同用户的任务和历史记录。示例图纸体验不要求登录，也可以在历史图纸库中重新打开。",
    faq2Q: "识别结果可以直接用于最终检验吗？",
    faq2A: "不建议跳过人工复核。扫描清晰度、特殊字体、倾斜和标注密度都会影响识别结果；请利用红/黄质量门禁和 Tab 快捷跳转完成逐项确认后再用于生产或质检交付。",
    faq3Q: "竖向尺寸或标题栏识别不准怎么办？",
    faq3A: "优先上传矢量 PDF 或 DXF 文件；若只有扫描图，可在复核弹窗点击「旋转 90° 重识别」，或把干扰区域加入「排除区」后重跑，也可配置本地 VLM 开启疑难切片复读。",
    faq4Q: "导出时被提示有未复核红灯项怎么办？",
    faq4A: "这是质量门禁保护机制，用于防止公差冲突或极低置信项直接流入正式检测表。按 Tab 键定位到红色条目，核对并保存（或删除误检）后即可正常导出。",
    faq5Q: "删除历史图纸后还能恢复吗？",
    faq5A: "不能。删除操作会同时移除任务数据库记录与本地上传/输出文件，删除前请先下载需要留档的 Excel 检测表或气泡标注图。",

    ctaTitle: "准备好处理下一张图纸了吗？",
    ctaSubtitle: "回到工作台上传图纸，或用内置示例图纸直接体验气泡标注与检测表导出。",
    enterWorkbench: "进入工程图纸工作台 →",
    footerBrand: "图纸智标 · AI 图纸气泡标注",
    footerText: "CAD / PDF / OCR 解析、质量门禁复核、气泡标注与检测表导出",
    privacyPolicy: "隐私政策",
    backApp: "返回应用",
    toLight: "切换明亮模式",
    toDark: "切换深色模式",
    switchEnglish: "Switch to English",
    switchChinese: "切换到中文"
  },
  en: {
    title: "Help & Privacy Policy | Drawing Workbench",
    brandAria: "Drawing AI Markup home",
    brand: "Drawing AI Markup",
    helpCenter: "AI Drawing Bubble Annotation",
    docsTag: "Help Center",
    searchPlaceholder: "Search features, shortcuts, or FAQ…",
    clearSearch: "Clear filter",
    searchEmptyTitle: "No matching help topics",
    searchEmptyDesc: "Try searching for \"DXF\", \"shortcut\", \"quality gate\", \"delete\", or clear the filter.",
    searchMatches: "Found {count} matching section(s)",
    logout: "Log out",
    backWorkbench: "Back to Workbench",

    tocStart: "Getting Started",
    tocOverview: "Overview",
    navGuide: "User Guide",
    tocFormats: "Formats & Channels",
    tocModels: "OCR vs VLM Models",
    tocWorkflow: "Workbench & Review",
    tocReview: "Quality Gate & HITL",
    tocShortcuts: "Shortcuts",
    tocExports: "Exports & Tools",
    tocCompliance: "Privacy & Support",
    navPrivacy: "Privacy",
    navFaq: "FAQ",

    editionOssTitle: "Open-Source Self-Hosted",
    editionOssDesc: "100% local offline parsing · Zero login · Files stay on your machine",
    editionSaasTitle: "Hosted Public Trial",
    editionSaasDesc: "WeChat QR sign-in · Isolated history · Free daily quota",

    heroBadgeOss: "100% Local Offline · Zero Login",
    heroBadgeSaas: "Public Trial · Scan to Sign In",
    heroTitle: "From one drawing<br /><em>to review-ready inspection data</em>",
    heroLead: "Learn how multi-channel CAD/PDF/OCR extraction, three-color quality gates, bubble markup, and inspection exports work—plus how your data is handled.",
    startReading: "Start reading",
    jumpShortcuts: "Shortcuts",
    viewPrivacy: "Privacy policy →",
    formats: "Formats",
    fileLimit: "File limit",
    fileLimitValue: "100 MB / file",
    specRules: "Tolerance Standards",
    specExports: "Deliverables",
    secretTitle: "Before use: Drawings may contain trade secrets",
    secretText: "Confirm you are authorized to upload and process each file, and remove unrelated personal data, credentials, or sensitive annotations first.",

    quickTitle: "Complete recognition in four steps",
    quickLeadOss: "Upload local drawings directly in the workbench, or click the sample drawing to try the full workflow immediately.",
    quickLeadSaas: "Try the sample drawing without signing in. WeChat sign-in is required before uploading your own drawing.",
    step1Title: "Upload a drawing",
    step1Text: "Drop DXF, DWG, STEP/QIF, PDF, or PNG/JPG/TIFF/BMP/WebP up to 100 MB. Multi-page PDFs support page preview and selection.",
    step2Title: "Multi-channel extraction",
    step2TextOss: "Automatically routes native CAD/vector text or offline RapidOCR to extract dimensions, tolerances, fits, and GD&T callouts with numbered bubbles.",
    step2TextSaas: "Automatically routes native CAD/vector layers and cloud/local OCR to extract dimensions, tolerances, and GD&T candidates with numbered bubbles.",
    step3Title: "Quality gate review",
    step3Text: "Press Tab to jump through red/yellow items, compare cropped regions, drag bubbles, click-to-drop missing marks, or mask Protected Areas.",
    step4Title: "Export deliverables",
    step4Text: "Export numbered bubble drawings along with Standard, AS9102 Form 3, AIAG PPAP, or custom-column Excel inspection sheets.",

    formatsTitle: "Supported formats & 3-channel parsing",
    formatsLead: "Each drawing is routed to its optimal parser automatically. Prefer native CAD or vector PDFs for highest accuracy and minimal manual review.",
    chATag: "Best accuracy",
    chATitle: "Native CAD / 3D PMI",
    chADesc: "Reads entity dimensions and model tolerance trees directly without image OCR, preserving exact coordinates and tolerance bounds.",
    chBTag: "High precision",
    chBTitle: "3-Layer Vector PDF",
    chBDesc: "Extracts native PDF text, AutoCAD PDFSHX annotations, and hidden text layers with built-in GDT/AMGDT font symbol decoding.",
    chCTag: "Universal",
    chCTitle: "Scanned PDF & Raster",
    chCDesc: "Segments drawing borders, title blocks, and FCF frames, runs offline tiled RapidOCR by default, with optional local VLM crop re-read.",

    modelsTitle: "OCR vs VLM Roles & Configuration",
    modelsLead: "Scanned/raster drawings rely on an OCR engine for detection & transcription (RapidOCR is bundled offline by default). An OpenAI-compatible VLM is completely optional and strictly scoped to targeted accuracy boosts.",
    modelOcrBadge: "Required for scans · Bundled",
    modelOcrTitle: "Base OCR Engine",
    modelOcrDesc: "Performs tiled text detection, exact bounding-box localization, and first-pass transcription on raster scans (native DXF/STEP and pure vector PDFs bypass OCR). RapidOCR works offline out of the box; PaddleOCR, Baidu, and Aliyun OCR can be enabled optionally.",
    modelVlmBadge: "Optional · Accuracy Boost",
    modelVlmTitle: "Vision-Language Model (VLM)",
    modelVlmDesc: "The workbench runs end-to-end without any VLM. To avoid hallucination or bbox drift, the VLM never reads whole drawings zero-shot—it is strictly scoped to 3 targeted crop tasks:",
    vlmRole1Title: "Title-Block & Notes Extraction",
    vlmRole1Desc: "Reads cropped title blocks and technical notes to extract part number, part name, material, revision, surface finish, and general tolerance standards (e.g. ISO 2768-mK).",
    vlmRole2Title: "Uncertain Annotation Crop Re-read",
    vlmRole2Desc: "After RapidOCR locates each callout, low-confidence, vertical, or stacked-deviation crops can be re-read individually by the VLM (configurable: off / uncertain / all).",
    vlmRole3Title: "Red-Gate Conflict Revisit",
    vlmRole3Desc: "When deterministic rules detect a red conflict (e.g., inverted limits, missing decimal, or O/0 confusion), the region is zoomed 2.5× for secondary VLM verification.",
    modelConfigHowTitle: "How to configure additional OCR & VLM models?",
    modelConfigHowDesc: "Click the engine button (\"RapidOCR ▾\") → \"Configure OCR / VLM Models…\" (or \"Configure Models\" in the upload card) to enter a local Ollama / mlx-vlm / vLLM or cloud OpenAI-compatible endpoint, test connectivity, and save live without restarting. Use a local VLM for confidential drawings.",

    reviewTitle: "Quality gate & human-in-the-loop review",
    reviewLead: "Image clarity, fonts, rotation, and density can affect OCR. The workbench accelerates extraction and flags conflicts—final inspection judgment remains yours.",
    gateGreenTitle: "Green · High confidence (≥ 90%)",
    gateGreenDesc: "High extraction confidence and passed ISO 2768 / ISO 286 rule validation; typically ready for quick spot-check.",
    gateYellowTitle: "Yellow · Review suggested (70% – 89%)",
    gateYellowDesc: "Mild blur, rotated vertical text, or uncommon symbols. Press Tab to inspect each crop quickly.",
    gateRedTitle: "Red · Conflict guard (< 70% or rule conflict)",
    gateRedDesc: "Inverted limits or parsing conflicts. Formal export prompts you to resolve red items first so bad data never ships.",
    feature1Title: "Crop comparison + 90° re-OCR",
    feature1Text: "Click any bubble or table row to compare against a crisp zoomed crop of the original drawing, and rotate 90° to re-run local OCR on vertical dimensions.",
    feature2Title: "Click-to-drop & box-select markup",
    feature2Text: "Toggle Click-to-Drop Balloon mode to place bubbles with a single click, or drag a box over a missed callout to run regional OCR.",
    feature3Title: "Protected Area masking & re-run",
    feature3Text: "Draw exclusion zones over notes, legends, or BOM tables and reprocess—the backend masks those regions cleanly before extracting.",
    feature4Title: "Live save & export verification",
    feature4Text: "Edits are saved to the current task record so you can reopen from Drawing History anytime. Exports always reflect your latest reviewed state.",

    shortcutsTitle: "Keyboard shortcuts & canvas controls",
    shortcutsLead: "Combine keyboard navigation with the bottom wide-table dock to review dense drawings significantly faster.",
    kbdDrag: "Drag",
    kbdWheel: "Wheel",
    kbdClick: "Click bubble",
    kbdSearch: "/",
    scTab: "Jump to the next / previous red or yellow flagged item",
    scPan: "Hold Space and drag to pan the canvas without dropping a bubble",
    scZoom: "Zoom toward cursor to inspect tight tolerances",
    scEsc: "Exit Click-to-Drop mode or close the active modal",
    scBubble: "Highlight the linked table row; double-click to edit",
    scHelpSearch: "Focus the search bar on this help page",

    exportsTitle: "Export templates & power tools",
    exportsLead: "Beyond standard dimension tables, the workbench includes FAI templates, revision diffing, and batch processing.",
    expTemplateTitle: "Standard FAI & PPAP exports",
    expTemplateDesc: "Export Standard Inspection Sheets, Dimension Reports, AS9102 Form 3 (with drawing zones & embedded crops), AIAG PPAP, or custom columns.",
    expEcnTitle: "ECN revision comparison",
    expEcnDesc: "Spatially align new and old drawing revisions, inherit bubble IDs, highlight Added/Modified/Deleted items, and export ECN diff Excel.",
    expBatchTitle: "Batch queue & ZIP package",
    expBatchDesc: "Queue multiple drawings in one run and download a single ZIP containing all bubble drawings and summary spreadsheets.",
    expDictTitle: "Custom OCR correction dictionary",
    expDictDesc: "Define shop-specific symbol corrections (e.g. Φ/⌀, ±) that automatically normalize future recognition runs.",

    privacyTitle: "Privacy policy & data processing",
    effectiveDate: "Updated: December 2026",
    privacyOssTitle: "Open-source self-hosted mode: 100% local offline by default",
    privacyOssDesc: "Uploads, RapidOCR/CAD parsing, and storage all stay on your own machine/server. No drawing leaves your network unless you explicitly configure external cloud OCR/VLM endpoints.",
    privacySaasTitle: "Hosted trial mode: account-isolated history",
    privacySaasDesc: "The hosted trial uses WeChat Open Platform to authenticate users and isolate job history. For confidential drawings, self-host the open-source edition offline.",
    dataTitle: "Data we process",
    drawingData: "Drawings & results",
    drawingDataText: "Uploaded files, rendered pages, extracted text, dimensions, tolerances, bubble coordinates, and exports used to perform parsing, review, and export.",
    feedbackData: "Feedback",
    feedbackDataText: "Optional issue descriptions, reviewed corrections, and contact details you choose to submit for troubleshooting and accuracy improvements.",
    wechatData: "Sign-in profile (hosted SaaS only)",
    wechatDataText: "In hosted deployments with WeChat QR login enabled, WeChat identifiers, nickname, and avatar isolate user history. The open-source edition collects no account data.",
    deleteTitle: "How to delete data",
    deleteJob: "<strong>Delete drawings:</strong> Open Drawing History, select records, and delete them. This permanently removes the task, uploads, outputs, and attached feedback.",
    deleteAccount: "<strong>Local cleanup or account deletion:</strong> Self-hosted operators can remove the server <code>data/</code> directory or call the cleanup endpoint; hosted trial users can submit an account deletion request via Trial Feedback.",
    deleteThirdParty: "<strong>Third-party data:</strong> If you use hosted cloud sign-in or third-party cloud OCR providers, request deletion through their respective privacy channels.",
    thirdPartyTitle: "Third-party processing",
    localGlyph: "LO",
    localEngine: "Local offline engine (OSS default)",
    localEngineText: "Uses bundled RapidOCR (ONNX) and native CAD/vector parsers strictly inside your own deployment with zero external drawing transmission.",
    cloudGlyph: "CL",
    cloudOptional: "Optional cloud services (SaaS / opt-in only)",
    cloudOptionalText: "Only when the operator enables WeChat login or configures external cloud OCR/VLM providers are auth tokens or page crops sent to those providers.",
    viewTencent: "Tencent Privacy Platform ↗",
    viewBaidu: "Baidu AI Cloud Privacy Policy ↗",
    securityTitle: "Security and your responsibilities",
    securityText: "For confidential or export-controlled engineering drawings, run the open-source edition offline inside your private network. Never upload unauthorized or restricted documents to public instances.",

    faqTitle: "Frequently asked questions",
    faqLead: "Common questions and quick troubleshooting.",
    faq1QOss: "Does the open-source edition require login or internet access?",
    faq1AOss: "No. Default open-source mode (DEPLOYMENT_EDITION=oss) works 100% offline with zero sign-in. Only the hosted public demo enables WeChat QR login to isolate multi-user history.",
    faq1QSaas: "Why does the hosted trial require WeChat sign-in before uploading?",
    faq1ASaas: "Sign-in confirms identity and separates tasks and history between users. You can try the bundled sample drawing without signing in.",
    faq2Q: "Can recognition results be used directly for final inspection?",
    faq2A: "Not without human review. Scan quality, custom fonts, rotation, and density can affect extraction. Use the red/yellow quality gate and Tab shortcut to verify items before production release.",
    faq3Q: "What if vertical dimensions or title blocks are misread?",
    faq3A: "Upload vector PDF or DXF whenever available. For scans, click \"Rotate 90° & Re-run OCR\" inside the review modal, mask noisy areas with Protected Areas, or enable a local VLM for uncertain crops.",
    faq4Q: "Why did export pause with unresolved red items?",
    faq4A: "The Layer 4 quality gate prevents tolerance conflicts or very low-confidence items from entering official reports. Press Tab to jump to each red item, confirm or fix it, and export normally.",
    faq5Q: "Can deleted history be restored?",
    faq5A: "No. Deletion permanently removes both database rows and uploaded/exported files. Download any Excel or annotated drawings you want to keep beforehand.",

    ctaTitle: "Ready to process your next drawing?",
    ctaSubtitle: "Return to the workbench to upload a drawing or try the bundled sample.",
    enterWorkbench: "Enter Drawing Workbench →",
    footerBrand: "Drawing AI Markup · Drawing Workbench",
    footerText: "CAD / PDF / OCR extraction, quality-gate review, bubble annotation & Excel export",
    privacyPolicy: "Privacy Policy",
    backApp: "Back to app",
    toLight: "Switch to light mode",
    toDark: "Switch to dark mode",
    switchEnglish: "Switch to English",
    switchChinese: "切换到中文"
  }
};

const languageButton = document.querySelector("#help-language-toggle");
const languageLabel = document.querySelector("#help-language-label");
const themeButton = document.querySelector("#help-theme-toggle");
const userMenu = document.querySelector("#help-user-menu");
const userButton = document.querySelector("#help-user-button");
const userName = document.querySelector("#help-user-name");
const userAvatarImage = document.querySelector("#help-user-avatar-image");
const userAvatarFallback = document.querySelector("#help-user-avatar-fallback");
const userDropdown = document.querySelector("#help-user-dropdown");
const logoutButton = document.querySelector("#help-logout-button");
const searchInput = document.querySelector("#help-search-input");
const searchClear = document.querySelector("#help-search-clear");
const searchKbd = document.querySelector(".search-kbd");
const searchStatus = document.querySelector("#help-search-status");
const searchCount = document.querySelector("#help-search-count");
const searchReset = document.querySelector("#help-search-reset");
const searchEmpty = document.querySelector("#help-search-empty");

let currentLanguage = window.localStorage.getItem("drawingOcrLanguage") === "en" ? "en" : "zh";
let currentTheme = window.localStorage.getItem("drawingOcrTheme") === "dark" ? "dark" : "light";
let currentEdition = "oss";

function translate(key) {
  return HELP_I18N[currentLanguage][key] || HELP_I18N.zh[key] || key;
}

function applyEditionCopy() {
  const isSaas = currentEdition === "saas";
  const pairs = [
    ["#help-edition-title", isSaas ? "editionSaasTitle" : "editionOssTitle"],
    ["#help-edition-desc", isSaas ? "editionSaasDesc" : "editionOssDesc"],
    ["#help-hero-badge-text", isSaas ? "heroBadgeSaas" : "heroBadgeOss"],
    ["#help-quick-lead", isSaas ? "quickLeadSaas" : "quickLeadOss"],
    ["#help-step2-text", isSaas ? "step2TextSaas" : "step2TextOss"],
    ["#help-privacy-banner-title", isSaas ? "privacySaasTitle" : "privacyOssTitle"],
    ["#help-privacy-banner-desc", isSaas ? "privacySaasDesc" : "privacyOssDesc"],
    ["#help-faq1-q", isSaas ? "faq1QSaas" : "faq1QOss"],
    ["#help-faq1-a", isSaas ? "faq1ASaas" : "faq1AOss"]
  ];
  pairs.forEach(([selector, key]) => {
    const el = document.querySelector(selector);
    if (el) {
      el.dataset.i18n = key;
      el.textContent = translate(key);
    }
  });
  const banner = document.querySelector("#help-privacy-mode-banner");
  if (banner) {
    banner.classList.toggle("callout-success", !isSaas);
    banner.classList.toggle("callout-info", isSaas);
  }
}

function applyLanguage() {
  document.documentElement.lang = currentLanguage === "en" ? "en" : "zh-CN";
  document.title = translate("title");
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = translate(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-html]").forEach((element) => {
    element.innerHTML = translate(element.dataset.i18nHtml);
  });
  document.querySelectorAll("[data-i18n-aria]").forEach((element) => {
    element.setAttribute("aria-label", translate(element.dataset.i18nAria));
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.setAttribute("placeholder", translate(element.dataset.i18nPlaceholder));
  });
  applyEditionCopy();
  languageLabel.textContent = currentLanguage === "en" ? "中" : "EN";
  languageButton.setAttribute("aria-label", currentLanguage === "en" ? translate("switchChinese") : translate("switchEnglish"));
  languageButton.setAttribute("title", languageButton.getAttribute("aria-label"));
  applyTheme();
  if (searchInput?.value.trim()) {
    applySearchFilter(searchInput.value);
  }
}

function applyTheme() {
  const light = currentTheme === "light";
  document.body.classList.toggle("theme-light", light);
  document.body.classList.toggle("theme-dark", !light);
  themeButton.setAttribute("aria-label", light ? translate("toDark") : translate("toLight"));
  themeButton.setAttribute("title", themeButton.getAttribute("aria-label"));
}

async function syncEditionAndAuth() {
  try {
    const cfgResp = await fetch("/api/config");
    if (cfgResp.ok) {
      const cfg = await cfgResp.json();
      currentEdition = cfg.edition === "saas" ? "saas" : "oss";
      applyEditionCopy();
      if (currentEdition === "oss" && !cfg.auth_required) {
        userMenu.hidden = true;
        return;
      }
    }
  } catch {
    // Keep OSS default if config probe fails
  }
  await refreshAuth();
}

async function refreshAuth() {
  try {
    const response = await fetch("/api/auth/me");
    const payload = await response.json();
    const user = payload.authenticated ? payload.user : null;
    if (!user || user.user_id === "dev-local") {
      userMenu.hidden = true;
      return;
    }
    userMenu.hidden = false;
    const displayName = user.nickname || user.unionid || user.openid || "User";
    userName.textContent = displayName;
    applyUserAvatar(user.avatar_url, displayName);
  } catch {
    userMenu.hidden = true;
  }
}

function applyUserAvatar(avatarUrl, displayName) {
  if (!userAvatarImage || !userAvatarFallback) return;
  userAvatarFallback.textContent = Array.from(displayName.trim())[0] || "";

  let normalizedUrl = "";
  try {
    const parsedUrl = new URL(String(avatarUrl || "").trim());
    if (parsedUrl.protocol === "http:" || parsedUrl.protocol === "https:") {
      parsedUrl.protocol = "https:";
      normalizedUrl = parsedUrl.href;
    }
  } catch {
    normalizedUrl = "";
  }

  const showFallback = () => {
    userAvatarImage.hidden = true;
    userAvatarFallback.hidden = false;
  };
  if (!normalizedUrl) {
    userAvatarImage.removeAttribute("src");
    showFallback();
    return;
  }

  userAvatarFallback.hidden = true;
  userAvatarImage.hidden = false;
  userAvatarImage.onload = () => {
    userAvatarImage.hidden = false;
    userAvatarFallback.hidden = true;
  };
  userAvatarImage.onerror = showFallback;
  userAvatarImage.src = normalizedUrl;
}

function applySearchFilter(rawQuery) {
  const query = String(rawQuery || "").trim().toLowerCase();
  const sections = Array.from(document.querySelectorAll("[data-searchable]"));
  const faqItems = Array.from(document.querySelectorAll("[data-faq-item]"));

  if (searchClear) searchClear.hidden = !query;
  if (searchKbd) searchKbd.hidden = Boolean(query);

  if (!query) {
    sections.forEach((sec) => { sec.hidden = false; });
    faqItems.forEach((item) => { item.hidden = false; });
    if (searchStatus) searchStatus.hidden = true;
    if (searchEmpty) searchEmpty.hidden = true;
    return;
  }

  let matchedCount = 0;
  sections.forEach((sec) => {
    if (sec.id === "faq") {
      let anyFaq = false;
      faqItems.forEach((item) => {
        const hit = item.textContent.toLowerCase().includes(query);
        item.hidden = !hit;
        if (hit) {
          item.open = true;
          anyFaq = true;
        }
      });
      sec.hidden = !anyFaq;
      if (anyFaq) matchedCount += 1;
      return;
    }
    const hit = sec.textContent.toLowerCase().includes(query);
    sec.hidden = !hit;
    if (hit) matchedCount += 1;
  });

  if (searchStatus && searchCount) {
    searchStatus.hidden = matchedCount === 0;
    searchCount.textContent = translate("searchMatches").replace("{count}", String(matchedCount));
  }
  if (searchEmpty) {
    searchEmpty.hidden = matchedCount > 0;
  }
}

function setupScrollSpy() {
  if (!("IntersectionObserver" in window)) return;
  const tocLinks = Array.from(document.querySelectorAll(".toc-link[data-toc]"));
  const sections = tocLinks
    .map((link) => document.getElementById(link.dataset.toc))
    .filter(Boolean);
  if (!sections.length) return;

  const setActive = (id) => {
    tocLinks.forEach((link) => {
      link.classList.toggle("is-active", link.dataset.toc === id);
    });
  };

  const spy = new IntersectionObserver((entries) => {
    const visible = entries
      .filter((entry) => entry.isIntersecting)
      .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
    if (visible.length) {
      setActive(visible[0].target.id);
    }
  }, { rootMargin: "-15% 0px -70% 0px", threshold: 0.01 });

  sections.forEach((sec) => spy.observe(sec));
}

function setupSectionMotion() {
  if (!("IntersectionObserver" in window)) return;
  const targets = Array.from(document.querySelectorAll(".docs-section, .cta-card"));
  targets.forEach((element, index) => {
    element.dataset.motion = "reveal";
    element.style.setProperty("--motion-delay", `${Math.min(index * 40, 160)}ms`);
  });

  document.documentElement.classList.add("motion-ready");

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-visible");
      observer.unobserve(entry.target);
    });
  }, { threshold: 0.06, rootMargin: "0px 0px -4% 0px" });

  targets.forEach((element) => observer.observe(element));
}

// Event wiring
languageButton?.addEventListener("click", () => {
  currentLanguage = currentLanguage === "en" ? "zh" : "en";
  window.localStorage.setItem("drawingOcrLanguage", currentLanguage);
  applyLanguage();
});

themeButton?.addEventListener("click", () => {
  currentTheme = currentTheme === "light" ? "dark" : "light";
  window.localStorage.setItem("drawingOcrTheme", currentTheme);
  applyTheme();
});

searchInput?.addEventListener("input", (event) => {
  applySearchFilter(event.target.value);
});

const clearSearchHandler = () => {
  if (!searchInput) return;
  searchInput.value = "";
  applySearchFilter("");
  searchInput.focus();
};

searchClear?.addEventListener("click", clearSearchHandler);
searchReset?.addEventListener("click", clearSearchHandler);

document.addEventListener("keydown", (event) => {
  const tag = (document.activeElement?.tagName || "").toLowerCase();
  if (event.key === "/" && tag !== "input" && tag !== "textarea") {
    event.preventDefault();
    searchInput?.focus();
  } else if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    searchInput?.focus();
  } else if (event.key === "Escape" && document.activeElement === searchInput && searchInput.value) {
    searchInput.value = "";
    applySearchFilter("");
  }
});

userButton?.addEventListener("click", (event) => {
  event.stopPropagation();
  userDropdown.hidden = !userDropdown.hidden;
  userButton.setAttribute("aria-expanded", String(!userDropdown.hidden));
});
userDropdown?.addEventListener("click", (event) => event.stopPropagation());
document.addEventListener("click", () => {
  if (!userDropdown || !userButton) return;
  userDropdown.hidden = true;
  userButton.setAttribute("aria-expanded", "false");
});
logoutButton?.addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" }).catch(() => {});
  userDropdown.hidden = true;
  await refreshAuth();
});

// Mobile TOC drawer
(function initMobileDrawer() {
  const toggle = document.querySelector("#help-menu-toggle");
  const sidebar = document.querySelector("#help-sidebar");
  const backdrop = document.querySelector("#help-sidebar-backdrop");
  if (!toggle || !sidebar || !backdrop) return;

  const setOpen = (open) => {
    document.body.classList.toggle("sidebar-open", open);
    backdrop.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
  };

  toggle.addEventListener("click", () => setOpen(!document.body.classList.contains("sidebar-open")));
  backdrop.addEventListener("click", () => setOpen(false));
  sidebar.addEventListener("click", (event) => {
    if (event.target.closest("a")) setOpen(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && document.body.classList.contains("sidebar-open")) {
      setOpen(false);
    }
  });
})();

applyLanguage();
setupScrollSpy();
setupSectionMotion();
syncEditionAndAuth();
