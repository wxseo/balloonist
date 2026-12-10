const ANNOTATION_TYPE_CONFIG = {
  linear: {
    category: "linear",
    unit: "",
    nominalLabel: "名义尺寸",
    categoryLabel: "尺寸形式",
    upperLabel: "上偏差",
    lowerLabel: "下偏差",
    fields: { quantity: true, nominal: true, unit: true, tolerance: true, gdt: false },
    subtypes: [
      ["linear", "线性尺寸"],
      ["linear_tolerance", "线性尺寸 + 公差"],
      ["ordinate", "坐标/基准尺寸"],
      ["reference_linear", "参考尺寸"],
    ],
  },
  basic_dimension: {
    category: "basic_dimension",
    unit: "mm",
    nominalLabel: "理论正确尺寸",
    categoryLabel: "基本尺寸类型",
    fields: { quantity: true, nominal: true, unit: true, tolerance: false, gdt: false, angle_unit: true },
    subtypes: [
      ["basic_dimension", "基本尺寸"],
      ["basic_linear", "基本线性尺寸"],
      ["basic_angle", "基本角度尺寸"],
    ],
    visibility: {
      unit: (formData) => formData.annotation_category !== "basic_angle",
      angle_unit: (formData) => formData.annotation_category === "basic_angle",
    },
  },
  diameter: {
    category: "diameter",
    unit: "mm",
    nominalLabel: "直径",
    categoryLabel: "直径类型",
    upperLabel: "上偏差",
    lowerLabel: "下偏差",
    fields: { quantity: true, nominal: true, unit: true, tolerance: true, gdt: false },
    subtypes: [
      ["diameter", "直径"],
      ["diameter_tolerance", "直径 + 公差"],
      ["quantity_diameter", "多处直径"],
    ],
  },
  radius: {
    category: "radius",
    unit: "mm",
    nominalLabel: "半径",
    categoryLabel: "半径类型",
    upperLabel: "上偏差",
    lowerLabel: "下偏差",
    fields: { quantity: true, nominal: true, unit: true, tolerance: true, gdt: false },
    subtypes: [
      ["radius", "半径"],
      ["radius_tolerance", "半径 + 公差"],
      ["fillet_radius", "圆角半径"],
      ["reference_radius", "参考半径"],
    ],
  },
  angle: {
    category: "angle",
    unit: "°",
    nominalLabel: "角度",
    categoryLabel: "角度类型",
    upperLabel: "上偏差",
    lowerLabel: "下偏差",
    fields: { quantity: true, nominal: true, unit: false, tolerance: true, gdt: false, angle_unit: true },
    subtypes: [
      ["angle", "角度"],
      ["angle_tolerance", "角度 + 公差"],
      ["chamfer_angle", "倒角角度"],
      ["reference_angle", "参考角度"],
    ],
    // 下拉选项
    options: {
      angle_unit: [
        { value: "°", label: "度 (°)" },
        { value: "rad", label: "弧度 (rad)" },
        { value: "′", label: "分 (′)" },
        { value: "″", label: "秒 (″)" },
      ],
    },
  },
  chamfer: {
    category: "chamfer",
    unit: "mm",
    nominalLabel: "倒角尺寸",
    categoryLabel: "倒角类型",
    upperLabel: "上偏差",
    lowerLabel: "下偏差",
    fields: { quantity: true, nominal: true, unit: true, tolerance: false, gdt: false, chamfer_type: true, chamfer_angle: true },
    subtypes: [
      ["chamfer", "倒角 C"],
      ["chamfer_angle", "倒角角度"],
      ["chamfer_size_angle", "尺寸 × 角度"],
    ],
    // 下拉选项
    options: {
      chamfer_type: [
        { value: "equal", label: "等边倒角 (C×)" },
        { value: "angle", label: "角度倒角 (×角度)" },
        { value: "unequal", label: "不等边倒角 (×尺寸)" },
      ],
      chamfer_angle: [
        { value: "30", label: "30°" },
        { value: "45", label: "45°" },
        { value: "60", label: "60°" },
        { value: "90", label: "90°" },
        { value: "120", label: "120°" },
        { value: "custom", label: "自定义" },
      ],
    },
    // 动态字段显示规则
    visibility: {
      chamfer_angle: (formData) => formData.chamfer_type === "angle",
    },
  },
  thread: {
    category: "thread",
    unit: "",
    nominalLabel: "螺纹直径",
    fields: { quantity: true, nominal: true, unit: false, tolerance: false, gdt: false, thread: true, thread_pitch_grade: true },
    categoryLabel: "螺纹类型",
    subtypes: [
      ["thread", "公制螺纹"],
      ["internal_thread", "内螺纹"],
      ["external_thread", "外螺纹"],
      ["thread_depth", "螺纹深度"],
    ],
    // 下拉选项
    options: {
      thread_type: [
        { value: "M", label: "公制螺纹 (M)" },
        { value: "G", label: "管螺纹 (G)" },
        { value: "UNC", label: "统一粗牙 (UNC)" },
        { value: "UNF", label: "统一细牙 (UNF)" },
      ],
      thread_pitch: [
        { value: "", label: "自动（标准螺距）" },
        { value: "0.5", label: "0.5" },
        { value: "0.7", label: "0.7" },
        { value: "0.8", label: "0.8" },
        { value: "1.0", label: "1.0" },
        { value: "1.25", label: "1.25" },
        { value: "1.5", label: "1.5" },
        { value: "1.75", label: "1.75" },
        { value: "2.0", label: "2.0" },
        { value: "2.5", label: "2.5" },
        { value: "3.0", label: "3.0" },
        { value: "3.5", label: "3.5" },
        { value: "custom", label: "自定义" },
      ],
      thread_tolerance: [
        { value: "", label: "无（标准公差）" },
        { value: "5H", label: "5H 内螺纹" },
        { value: "6H", label: "6H 内螺纹" },
        { value: "7H", label: "7H 内螺纹" },
        { value: "8H", label: "8H 内螺纹" },
        { value: "5G", label: "5G 内螺纹" },
        { value: "6G", label: "6G 内螺纹" },
        { value: "3g", label: "3g 外螺纹" },
        { value: "4g", label: "4g 外螺纹" },
        { value: "5g", label: "5g 外螺纹" },
        { value: "6g", label: "6g 外螺纹" },
        { value: "7g", label: "7g 外螺纹" },
        { value: "8g", label: "8g 外螺纹" },
        { value: "4h", label: "4h 外螺纹" },
        { value: "6h", label: "6h 外螺纹" },
      ],
      thread_direction: [
        { value: "", label: "右旋（默认）" },
        { value: "LH", label: "左旋 (LH)" },
      ],
    },
  },
  hole: {
    category: "hole",
    unit: "mm",
    nominalLabel: "孔尺寸/规格",
    categoryLabel: "孔特征",
    upperLabel: "上偏差",
    lowerLabel: "下偏差",
    fields: { quantity: true, nominal: true, unit: true, tolerance: true, gdt: false, hole: true, hole_tolerance_grade: true },
    subtypes: [
      ["hole", "通孔/普通孔"],
      ["blind_hole", "盲孔"],
      ["counterbore", "沉孔"],
      ["countersink", "沉头孔"],
      ["slot", "槽孔"],
    ],
    // 下拉选项
    options: {
      hole_type: [
        { value: "plain", label: "普通孔" },
        { value: "threaded", label: "螺纹孔（带螺纹）" },
        { value: "counterbore", label: "沉孔" },
        { value: "countersink", label: "沉头孔" },
        { value: "slot", label: "槽孔" },
      ],
      hole_depth_type: [
        { value: "thru", label: "通孔（贯穿）" },
        { value: "blind", label: "盲孔（不贯穿）" },
      ],
      hole_tolerance_grade: [
        { value: "", label: "无（标准公差）" },
        { value: "H6", label: "H6" },
        { value: "H7", label: "H7" },
        { value: "H8", label: "H8" },
        { value: "H9", label: "H9" },
        { value: "H11", label: "H11" },
        { value: "F7", label: "F7" },
        { value: "F8", label: "F8" },
        { value: "N6", label: "N6" },
        { value: "N7", label: "N7" },
      ],
    },
    // H7 等孔公差用于普通孔、沉孔和沉头孔；螺纹公差由螺纹类型处理。
    visibility: {
      hole_tolerance_grade: (formData) => ["plain", "counterbore", "countersink"].includes(formData.hole_type),
      hole_depth: (formData) => formData.hole_depth_type === "blind",
      hole_secondary_diameter: (formData) => ["counterbore", "countersink"].includes(formData.hole_type),
      hole_secondary_depth: (formData) => formData.hole_type === "counterbore",
      hole_countersink_angle: (formData) => formData.hole_type === "countersink",
    },
  },
  geometric_tolerance: {
    category: "geometric_tolerance",
    unit: "mm",
    nominalLabel: "公差值",
    categoryLabel: "公差类型",
    fields: { quantity: false, nominal: true, unit: false, tolerance: false, gdt: true, gdt_material_condition: true, gdt_datum_system: true },
    subtypes: [
      { value: "", label: "请选择公差类型", disabled: true },
      {
        label: "形状公差（无基准）",
        options: [
          ["straightness", "直线度 —"],
          ["flatness", "平面度 ▱"],
          ["circularity", "圆度 ○"],
          ["cylindricity", "圆柱度 ⌭"],
        ],
      },
      {
        label: "轮廓度（基准可选）",
        options: [
          ["profile_line", "线轮廓度 ⌒"],
          ["profile_surface", "面轮廓度 ⌓"],
        ],
      },
      {
        label: "方向公差",
        options: [
          ["parallelism", "平行度 ∥"],
          ["perpendicularity", "垂直度 ⊥"],
          ["inclination", "倾斜度 ∠"],
        ],
      },
      {
        label: "位置公差",
        options: [
          ["position", "位置度 ⌖"],
          ["concentricity", "同轴度 ◎"],
          ["concentricity_old", "同心度 ◎（旧标准）"],
          ["symmetry", "对称度 ⌯"],
        ],
      },
      {
        label: "跳动公差",
        options: [
          ["runout", "圆跳动 ↗"],
          ["total_runout", "全跳动 ↗↗"],
        ],
      },
    ],
    // 下拉选项
    options: {
      gdt_symbol: [
        { value: "⏤", label: "⏤ 直线度" },
        { value: "⏥", label: "⏥ 平面度" },
        { value: "○", label: "○ 圆度" },
        { value: "⌭", label: "⌭ 圆柱度" },
        { value: "⌒", label: "⌒ 线轮廓度" },
        { value: "⌓", label: "⌓ 面轮廓度" },
        { value: "∥", label: "∥ 平行度" },
        { value: "⊥", label: "⊥ 垂直度" },
        { value: "∠", label: "∠ 倾斜度" },
        { value: "⌖", label: "⌖ 位置度" },
        { value: "◎", label: "◎ 同心度（旧标准）" },
        { value: "◎", label: "◎ 同轴度" },
        { value: "⌯", label: "⌯ 对称度" },
        { value: "↗︎", label: "↗︎ 圆跳动" },
        { value: "↗︎↗︎", label: "↗︎↗︎ 全跳动" },
      ],
      gdt_material_condition: [
        { value: "", label: "无" },
        { value: "Ⓜ", label: "最大实体 Ⓜ︎" },
        { value: "Ⓛ", label: "最小实体 Ⓛ" },
        { value: "Ⓢ", label: "无关状态 Ⓢ" },
      ],
    },
    // 由 /api/config 返回的后端标准目录在启动时填充。
    symbolToCategory: {},
    categoryToSymbol: {},
    categoryToFontGlyph: {},
    // 哪些公差类型默认启用圆/圆柱公差带 checkbox
    defaultDiameterZoneTypes: ["position", "concentricity", "concentricity_old", "symmetry"],
    // 形状公差类型（无基准）
    shapeToleranceTypes: ["straightness", "flatness", "circularity", "cylindricity"],
    // 动态字段显示规则
    visibility: {
      // 基准体系：形状公差隐藏，其他显示
      datum_system: (formData) => !["straightness", "flatness", "circularity", "cylindricity"].includes(formData.gdt_category),
    },
  },
  taper: {
    category: "taper",
    unit: "",
    nominalLabel: "锥度",
    categoryLabel: "锥度类型",
    upperLabel: "上偏差",
    lowerLabel: "下偏差",
    fields: { quantity: true, nominal: true, unit: false, tolerance: false, gdt: false },
    subtypes: [
      ["taper", "锥度"],
      ["slope", "斜度"],
      ["cone_angle", "锥角"],
    ],
  },
  roughness: {
    category: "roughness",
    unit: "μm",
    nominalLabel: "粗糙度值",
    fields: { quantity: false, nominal: true, unit: false, tolerance: false, gdt: false, roughness_parameter: true, roughness_unit: true },
    categoryLabel: "粗糙度类型",
    subtypes: [
      ["roughness", "Ra"],
      ["roughness_rz", "Rz"],
      ["roughness_ry", "Ry"],
      ["surface_texture", "表面纹理符号"],
    ],
    // 下拉选项
    options: {
      roughness_parameter: [
        { value: "Ra", label: "Ra (轮廓算术平均偏差)" },
        { value: "Rz", label: "Rz (最大高度)" },
        { value: "Rq", label: "Rq (轮廓均方根偏差)" },
        { value: "Rt", label: "Rt (轮廓最大高度)" },
        { value: "Rp", label: "Rp (轮廓最大峰高)" },
        { value: "Rv", label: "Rv (轮廓最大谷深)" },
        { value: "Rsk", label: "Rsk (轮廓偏斜度)" },
        { value: "Rku", label: "Rku (轮廓峰度)" },
        { value: "RzJIS", label: "RzJIS (日本工业标准)" },
        { value: "VDI", label: "VDI (德国工程标准)" },
        { value: "CLA", label: "CLA (中心线平均)" },
        { value: "RMS", label: "RMS (均方根)" },
      ],
      roughness_unit: [
        { value: "μm", label: "μm" },
        { value: "nm", label: "nm" },
        { value: "mm", label: "mm" },
      ],
    },
  },
  fit: {
    category: "fit",
    unit: "",
    nominalLabel: "配合代号",
    fields: { quantity: false, nominal: true, unit: false, tolerance: false, gdt: false, fit_type: true, hole_tolerance_grade: true, shaft_tolerance_grade: true },
    categoryLabel: "配合类型",
    subtypes: [
      ["fit", "配合公差"],
      ["hole_fit", "孔配合"],
      ["shaft_fit", "轴配合"],
      ["limit_dimension", "极限尺寸"],
    ],
    // 下拉选项
    options: {
      fit_type: [
        { value: "hole-shaft", label: "孔轴配合 (H/s)" },
        { value: "hole-only", label: "仅孔 (H)" },
        { value: "shaft-only", label: "仅轴 (s)" },
        { value: "custom", label: "自定义极限" },
      ],
      hole_tolerance_grade: [
        { value: "H6", label: "H6" },
        { value: "H7", label: "H7" },
        { value: "H8", label: "H8" },
        { value: "H9", label: "H9" },
        { value: "H11", label: "H11" },
        { value: "F7", label: "F7" },
        { value: "F8", label: "F8" },
        { value: "N6", label: "N6" },
        { value: "N7", label: "N7" },
      ],
      shaft_tolerance_grade: [
        { value: "f6", label: "f6" },
        { value: "f7", label: "f7" },
        { value: "g6", label: "g6" },
        { value: "g7", label: "g7" },
        { value: "h6", label: "h6" },
        { value: "h7", label: "h7" },
        { value: "h8", label: "h8" },
        { value: "h9", label: "h9" },
        { value: "h11", label: "h11" },
        { value: "k6", label: "k6" },
        { value: "k7", label: "k7" },
        { value: "m6", label: "m6" },
        { value: "n6", label: "n6" },
        { value: "p6", label: "p6" },
        { value: "r6", label: "r6" },
        { value: "s6", label: "s6" },
      ],
    },
    // 动态字段显示规则
    visibility: {
      hole_tolerance_grade_fit: (formData) => formData.fit_type === "hole-shaft" || formData.fit_type === "hole-only",
      shaft_tolerance_grade: (formData) => formData.fit_type === "hole-shaft" || formData.fit_type === "shaft-only",
    },
  },
  weld: {
    category: "weld",
    unit: "",
    nominalLabel: "焊接符号/说明",
    fields: { quantity: false, nominal: true, unit: false, tolerance: false, gdt: false, weld_type: true },
    categoryLabel: "焊接类型",
    subtypes: [
      ["weld", "焊接符号"],
      ["fillet_weld", "角焊缝"],
      ["groove_weld", "坡口焊"],
      ["spot_weld", "点焊"],
    ],
    // 下拉选项
    options: {
      weld_type: [
        { value: "fillet", label: "角焊缝 (⋈)" },
        { value: "butt", label: "对接焊缝 (⌐)" },
        { value: "plug", label: "塞焊 (⊚)" },
        { value: "spot", label: "点焊 (⊙)" },
        { value: "seam", label: "缝焊 (⌒)" },
        { value: "custom", label: "自定义" },
      ],
    },
  },
  note: {
    category: "other",
    unit: "",
    nominalLabel: "工程标注",
    fields: { quantity: false, nominal: true, unit: false, tolerance: false, gdt: false, note_template: true },
    categoryLabel: "标注类型",
    subtypes: [
      ["other", "工程标注"],
      ["process_note", "工艺说明"],
      ["inspection_note", "检验说明"],
      ["datum_note", "基准说明"],
    ],
    // 下拉选项
    options: {
      note_template: [
        { value: "", label: "（无模板）" },
        { value: "gb_standard", label: "GB标准件" },
        { value: "deburr", label: "去毛刺" },
        { value: "heat_treat", label: "热处理" },
        { value: "surface_coat", label: "表面涂层" },
        { value: "weld_note", label: "焊接说明" },
        { value: "assembly", label: "装配说明" },
        { value: "inspection", label: "检验要求" },
        { value: "tolerance_note", label: "公差说明" },
        { value: "material", label: "材料说明" },
      ],
    },
  },
  datum: {
    category: "datum",
    unit: "",
    nominalLabel: "基准标识",
    categoryLabel: "基准类型",
    fields: { quantity: false, nominal: true, unit: false, tolerance: false, gdt: false },
    subtypes: [
      ["datum", "基准要素"],
      ["datum_target", "基准目标"],
    ],
  },
};

const DEFAULT_ANNOTATION_TYPE = "linear";
const GDT_FONT_GLYPH_BY_SYMBOL = new Map();

function hydrateGdtSymbolConfig(catalog) {
  if (!Array.isArray(catalog)) return false;
  const config = ANNOTATION_TYPE_CONFIG.geometric_tolerance;
  const controls = expandLegacyGdtCatalog(catalog)
    .filter((entry) => entry?.kind === "control" && entry.key && entry.symbols?.length);
  if (!controls.length) return false;
  config.categoryToSymbol = {};
  config.categoryToFontGlyph = {};
  config.symbolToCategory = {};
  GDT_FONT_GLYPH_BY_SYMBOL.clear();
  for (const entry of catalog) {
    const fontGlyph = entry?.font_glyph || "";
    if (!fontGlyph) continue;
    for (const token of [...(entry.symbols || []), ...(entry.aliases || [])]) {
      if (token && !GDT_FONT_GLYPH_BY_SYMBOL.has(token)) {
        GDT_FONT_GLYPH_BY_SYMBOL.set(token, fontGlyph);
      }
    }
  }
  for (const entry of controls) {
    const canonical = entry.symbols[0];
    config.categoryToSymbol[entry.key] = canonical;
    config.categoryToFontGlyph[entry.key] = entry.font_glyph || canonical;
    for (const token of [...entry.symbols, ...(entry.aliases || [])]) {
      if (token && !config.symbolToCategory[token]) {
        config.symbolToCategory[token] = entry.key;
      }
    }
  }
  if (config.categoryToSymbol.concentricity) {
    config.categoryToSymbol.concentricity_old = config.categoryToSymbol.concentricity;
    config.categoryToFontGlyph.concentricity_old = config.categoryToFontGlyph.concentricity;
  }
  applyGdtFontGlyphsToDocument();
  return true;
}

function gdtFontGlyphForSymbol(symbol) {
  return GDT_FONT_GLYPH_BY_SYMBOL.get(symbol) || "";
}

function gdtFontSymbolTokens() {
  return [...GDT_FONT_GLYPH_BY_SYMBOL.keys()].sort((left, right) => right.length - left.length);
}

function applyGdtFontGlyphsToDocument() {
  document.querySelectorAll(".symbol-btn[data-symbol]").forEach((button) => {
    const glyph = gdtFontGlyphForSymbol(button.dataset.symbol || "");
    button.classList.toggle("gdt-symbol-font", Boolean(glyph));
    if (glyph) button.textContent = glyph;
  });
}

function expandLegacyGdtCatalog(catalog) {
  const entries = [];
  for (const entry of catalog) {
    if (entry?.key === "angularity") {
      entries.push({ ...entry, key: "inclination" });
      continue;
    }
    if (entry?.key === "profile") {
      const symbols = entry.symbols || [];
      if (symbols.includes("⌒")) entries.push({ ...entry, key: "profile_line", symbols: ["⌒"] });
      if (symbols.includes("⌓")) entries.push({ ...entry, key: "profile_surface", symbols: ["⌓"] });
      continue;
    }
    entries.push(entry);
  }
  return entries;
}

function hydrateGdtSymbolConfigFromDocument() {
  const element = document.querySelector("#gdt-symbol-catalog");
  if (!element?.textContent || element.textContent.includes("__GDT_SYMBOL_CATALOG__")) return false;
  try {
    return hydrateGdtSymbolConfig(JSON.parse(element.textContent));
  } catch (_) {
    return false;
  }
}

hydrateGdtSymbolConfigFromDocument();

const CATEGORY_LABELS = {
  zh: {
    linear: "线性",
    linear_tolerance: "线性公差",
    quantity_linear: "线性尺寸",
    quantity_linear_tolerance: "线性尺寸",
    ordinate: "坐标/基准尺寸",
    reference_linear: "参考尺寸",
    basic_dimension: "基本尺寸",
    basic_linear: "基本线性尺寸",
    basic_angle: "基本角度尺寸",
    diameter: "直径",
    diameter_tolerance: "直径公差",
    quantity_diameter_tolerance: "数量直径公差",
    quantity_diameter: "多处直径",
    inferred_diameter: "直径",
    radius: "半径",
    radius_tolerance: "半径公差",
    fillet_radius: "圆角半径",
    reference_radius: "参考半径",
    angle: "角度",
    angle_tolerance: "角度公差",
    chamfer_angle: "倒角角度",
    reference_angle: "参考角度",
    chamfer: "倒角",
    chamfer_size_angle: "尺寸 × 角度",
    thread: "螺纹",
    internal_thread: "内螺纹",
    external_thread: "外螺纹",
    thread_depth: "螺纹深度",
    hole: "孔特征",
    blind_hole: "盲孔",
    counterbore: "沉孔",
    countersink: "沉头孔",
    slot: "槽孔",
    taper: "锥度",
    slope: "斜度",
    cone_angle: "锥角",
    roughness: "表面粗糙度",
    roughness_rz: "Rz 粗糙度",
    roughness_ry: "Ry 粗糙度",
    surface_texture: "表面纹理符号",
    fit: "配合公差",
    hole_fit: "孔配合",
    shaft_fit: "轴配合",
    weld: "焊接符号",
    fillet_weld: "角焊缝",
    groove_weld: "坡口焊",
    spot_weld: "点焊",
    note: "工程标注",
    process_note: "工艺说明",
    inspection_note: "检验说明",
    datum_note: "基准说明",
    datum: "基准要素",
    datum_target: "基准目标",
    position: "位置度",
    flatness: "平面度",
    straightness: "直线度",
    perpendicularity: "垂直度",
    parallelism: "平行度",
    inclination: "倾斜度",
    profile: "轮廓度",
    profile_line: "线轮廓度",
    profile_surface: "面轮廓度",
    circularity: "圆度",
    cylindricity: "圆柱度",
    runout: "跳动",
    total_runout: "全跳动",
    concentricity: "同轴度",
    concentricity_old: "同心度（旧标准）",
    symmetry: "对称度",
    limit_dimension: "极限尺寸",
    geometric_tolerance: "形位公差",
    geometric_datum_chain: "形位基准链",
    skipped_text: "过滤文本",
    coordinate_noise: "坐标噪声",
    weak_geometric_frame: "弱形位候选",
    weak_datum_chain: "弱基准链",
    view_or_coordinate_noise: "视图/坐标噪声",
    plain_precision_context_rejected: "普通小数过滤",
    low_confidence: "低置信度",
    missing_detached_diameter_value: "缺少直径数值",
  },
  en: {
    linear: "Linear",
    linear_tolerance: "Linear Tolerance",
    quantity_linear: "Linear Dimension",
    quantity_linear_tolerance: "Linear Dimension",
    ordinate: "Ordinate Dimension",
    reference_linear: "Reference Dimension",
    basic_dimension: "Basic Dimension",
    basic_linear: "Basic Linear Dimension",
    basic_angle: "Basic Angle Dimension",
    diameter: "Diameter",
    diameter_tolerance: "Diameter Tolerance",
    inferred_diameter: "Diameter",
    quantity_diameter: "Quantity Diameter",
    quantity_diameter_tolerance: "Quantity Diameter Tolerance",
    inferred_diameter: "Diameter",
    radius: "Radius",
    radius_tolerance: "Radius Tolerance",
    fillet_radius: "Fillet Radius",
    reference_radius: "Reference Radius",
    angle: "Angle",
    angle_tolerance: "Angle Tolerance",
    chamfer_angle: "Chamfer Angle",
    reference_angle: "Reference Angle",
    chamfer: "Chamfer",
    chamfer_size_angle: "Size x Angle",
    thread: "Thread",
    internal_thread: "Internal Thread",
    external_thread: "External Thread",
    thread_depth: "Thread Depth",
    hole: "Hole Feature",
    blind_hole: "Blind Hole",
    counterbore: "Counterbore",
    countersink: "Countersink",
    slot: "Slot",
    taper: "Taper",
    slope: "Slope",
    cone_angle: "Cone Angle",
    roughness: "Surface Roughness",
    roughness_rz: "Rz Roughness",
    roughness_ry: "Ry Roughness",
    surface_texture: "Surface Texture",
    fit: "Fit",
    hole_fit: "Hole Fit",
    shaft_fit: "Shaft Fit",
    weld: "Weld",
    fillet_weld: "Fillet Weld",
    groove_weld: "Groove Weld",
    spot_weld: "Spot Weld",
    note: "Note",
    process_note: "Process Note",
    inspection_note: "Inspection Note",
    datum_note: "Datum Note",
    datum: "Datum Feature",
    datum_target: "Datum Target",
    position: "Position",
    flatness: "Flatness",
    straightness: "Straightness",
    perpendicularity: "Perpendicularity",
    parallelism: "Parallelism",
    inclination: "Angularity",
    profile: "Profile",
    profile_line: "Line Profile",
    profile_surface: "Surface Profile",
    circularity: "Circularity",
    cylindricity: "Cylindricity",
    runout: "Runout",
    total_runout: "Total Runout",
    concentricity: "Concentricity",
    concentricity_old: "Concentricity (legacy)",
    symmetry: "Symmetry",
    limit_dimension: "Limit Dimension",
    geometric_tolerance: "Geometric Tolerance",
    geometric_datum_chain: "Geometric Datum Chain",
    skipped_text: "Filtered Text",
    coordinate_noise: "Coordinate Noise",
    weak_geometric_frame: "Weak GD&T Candidate",
    weak_datum_chain: "Weak Datum Chain",
    view_or_coordinate_noise: "View / Coordinate Noise",
    plain_precision_context_rejected: "Plain Precision Filtered",
    low_confidence: "Low Confidence",
    missing_detached_diameter_value: "Missing Diameter Value",
  },
};
