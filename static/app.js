const form = document.querySelector("#upload-form");
const fileInput = document.querySelector("#file-input");
const fileName = document.querySelector("#file-name");
const statusText = document.querySelector("#status");
const statusBanner = document.querySelector("#status-banner");
const resultPanel = document.querySelector("#result");
const summaryPanel = document.querySelector("#summary-panel");
const idleState = document.querySelector("#idle-state");
const idleSampleButton = document.querySelector("#idle-sample-button");
const sidebarIdleSampleButton = document.querySelector("#sidebar-idle-sample-button");
const idleUploadZone = document.querySelector(".idle-upload-zone");
const idleHistoryButton = document.querySelector("#idle-history-button");
const idleHistoryCount = document.querySelector("#idle-history-count");
const idleActionGrid = document.querySelector(".idle-action-grid");
const idleGuideButton = document.querySelector("#idle-guide-button");
const idleGuidePanel = document.querySelector("#idle-guide-panel");
const sampleHistoryConfirmOverlay = document.querySelector("#sample-history-confirm-overlay");
const sampleHistoryConfirmDialog = document.querySelector("#sample-history-confirm-dialog");
const sampleHistoryConfirmClose = document.querySelector("#sample-history-confirm-close");
const sampleHistoryConfirmCancel = document.querySelector("#sample-history-confirm-cancel");
const sampleHistoryConfirmContinue = document.querySelector("#sample-history-confirm-continue");
const sampleHistoryConfirmOpen = document.querySelector("#sample-history-confirm-open");
const historyLibraryModal = document.querySelector("#history-library-modal");
const historyLibraryCount = document.querySelector("#history-library-count");
const historyLibraryRefresh = document.querySelector("#history-library-refresh");
const historyLibraryClose = document.querySelector("#history-library-close");
const historyLibraryFooterClose = document.querySelector("#history-library-footer-close");
const historyLibrarySearch = document.querySelector("#history-library-search");
const historyLibraryStatusFilter = document.querySelector("#history-library-status-filter");
const historyLibrarySortTime = document.querySelector("#history-library-sort-time");
const historyLibrarySortStatus = document.querySelector("#history-library-sort-status");
const historyLibraryList = document.querySelector("#history-library-list");
const historyLibraryEmpty = document.querySelector("#history-library-empty");
const headerHistoryLibraryButton = document.querySelector("#header-history-library");
const newDrawingButton = document.querySelector("#new-drawing-button");
const historyLibrarySelectDelete = document.querySelector("#history-library-select-delete");
const historyLibraryCancelSelect = document.querySelector("#history-library-cancel-select");
const historyLibraryClearSelection = document.querySelector("#history-library-clear-selection");
const historyLibrarySelectedCount = document.querySelector("#history-library-selected-count");
const historyLibraryDeleteSelected = document.querySelector("#history-library-delete-selected");
const canvasPanel = document.querySelector(".canvas-panel");
const drawingHeader = document.querySelector(".drawing-header");
const canvasToolbar = document.querySelector(".canvas-toolbar");
const canvasFixedControls = document.querySelector(".canvas-fixed-controls");
const drawingInfoOpen = document.querySelector("#drawing-info-open");
const rawExcelDownloadButton = document.querySelector("#raw-excel-download");
const drawingInfoModal = document.querySelector("#drawing-info-modal");
const drawingInfoForm = document.querySelector("#drawing-info-form");
const drawingInfoClose = document.querySelector("#drawing-info-close");
const drawingInfoCancel = document.querySelector("#drawing-info-cancel");
const dataPanel = document.querySelector(".data-panel");
const canvasScanner = document.querySelector("#canvas-scanner");
const scannerStage = document.querySelector("#scanner-stage");
const scannerDetail = document.querySelector("#scanner-detail");
const scannerBarFill = document.querySelector("#scanner-bar-fill");
const scannerPercent = document.querySelector("#scanner-percent");
const downloadLink = document.querySelector("#download-link");
const previewList = document.querySelector("#preview-list");
const gdtTableBody = document.querySelector("#gdt-table-body");
const candidateTableBody = document.querySelector("#candidate-table-body");
const ocrRawList = document.querySelector("#ocr-raw-list");
const activeFileName = document.querySelector("#active-file-name");
const saveStatus = document.querySelector("#save-status");
const annotationTotal = document.querySelector("#annotation-total");
const annotationNumbered = document.querySelector("#annotation-numbered");
const annotationSelectModeButton = document.querySelector("#annotation-select-mode");
const annotationSplitNoteButton = document.querySelector("#annotation-split-note");
const annotationMergeNotesButton = document.querySelector("#annotation-merge-notes");
const noteSplitModal = document.querySelector("#note-split-modal");
const noteSplitLines = document.querySelector("#note-split-lines");
const noteSplitClose = document.querySelector("#note-split-close");
const noteSplitCancel = document.querySelector("#note-split-cancel");
const noteSplitConfirm = document.querySelector("#note-split-confirm");
const annotationBubbleSortRuleButton = document.querySelector("#annotation-bubble-sort-rule");
const annotationBulkGageButton = document.querySelector("#annotation-bulk-gage");
const annotationBulkGageMenu = document.querySelector("#annotation-bulk-gage-menu");
const annotationBulkGageSelect = document.querySelector("#annotation-bulk-gage-select");
const annotationBulkGageApply = document.querySelector("#annotation-bulk-gage-apply");
const bulkGageModal = document.querySelector("#bulk-gage-modal");
const bulkGageClose = document.querySelector("#bulk-gage-close");
const bulkGageCancel = document.querySelector("#bulk-gage-cancel");
const bulkGageApply = document.querySelector("#bulk-gage-apply");
const bulkGageList = document.querySelector("#bulk-gage-list");
const bulkGageEmpty = document.querySelector("#bulk-gage-empty");
const bulkGageProgressSet = document.querySelector("#bulk-gage-progress-set");
const bulkGageProgressTotal = document.querySelector("#bulk-gage-progress-total");
const bulkGageManage = document.querySelector("#bulk-gage-manage");
const bulkGageEmptyLink = document.querySelector("#bulk-gage-empty-link");

const BULK_GAGE_CATEGORY_LABEL_KEYS = {
  linear: "modal.typeLinear",
  basic_dimension: "modal.typeBasicDimension",
  diameter: "modal.typeDiameter",
  radius: "modal.typeRadius",
  angle: "modal.typeAngle",
  chamfer: "modal.typeChamfer",
  thread: "modal.typeThread",
  hole: "modal.typeHole",
  geometric_tolerance: "modal.typeGdt",
  taper: "modal.typeTaper",
  roughness: "modal.typeRoughness",
  fit: "modal.typeFit",
  weld: "modal.typeWeld",
  other: "modal.typeNote",
  datum: "modal.typeDatum",
  quantity_linear: "modal.typeLinear",
  quantity_diameter: "modal.typeDiameter",
  quantity_linear_tolerance: "modal.typeLinear",
  diameter_tolerance: "modal.typeDiameter",
  radius_tolerance: "modal.typeRadius",
  linear_tolerance: "modal.typeLinear",
  inferred_diameter: "modal.typeDiameter",
  position: "modal.typeGdt",
  flatness: "modal.typeGdt",
  straightness: "modal.typeGdt",
  circularity: "modal.typeGdt",
  cylindricity: "modal.typeGdt",
  perpendicularity: "modal.typeGdt",
  parallelism: "modal.typeGdt",
  angularity: "modal.typeGdt",
  symmetry: "modal.typeGdt",
  concentricity: "modal.typeGdt",
  circular_runout: "modal.typeGdt",
  total_runout: "modal.typeGdt",
  profile_line: "modal.typeGdt",
  profile_surface: "modal.typeGdt",
};

const BULK_GAGE_DEFAULT_BY_CATEGORY = {
  linear: "caliper",
  basic_dimension: "visual",
  diameter: "caliper",
  radius: "caliper",
  angle: "protractor",
  chamfer: "caliper",
  thread: "thread_gage",
  hole: "cmm",
  geometric_tolerance: "cmm",
  taper: "caliper",
  roughness: "roughness_tester",
  fit: "caliper",
  weld: "visual",
  other: "visual",
  datum: "visual",
  quantity_linear: "caliper",
  quantity_diameter: "caliper",
  quantity_linear_tolerance: "caliper",
  diameter_tolerance: "caliper",
  radius_tolerance: "caliper",
  linear_tolerance: "caliper",
  inferred_diameter: "caliper",
  position: "cmm",
  flatness: "cmm",
  straightness: "cmm",
  circularity: "cmm",
  cylindricity: "cmm",
  perpendicularity: "cmm",
  parallelism: "cmm",
  angularity: "cmm",
  symmetry: "cmm",
  concentricity: "cmm",
  circular_runout: "cmm",
  total_runout: "cmm",
  profile_line: "cmm",
  profile_surface: "cmm",
};

const BULK_GAGE_OPTIONS = [
  { value: "caliper", labelKey: "modal.gageCaliper" },
  { value: "micrometer", labelKey: "modal.gageMicrometer" },
  { value: "height_gage", labelKey: "modal.gageHeight" },
  { value: "pin_gage", labelKey: "modal.gagePin" },
  { value: "thread_gage", labelKey: "modal.gageThread" },
  { value: "roughness_tester", labelKey: "modal.gageRoughness" },
  { value: "cmm", labelKey: "modal.gageCmm" },
  { value: "protractor", labelKey: "modal.gageProtractor" },
  { value: "visual", labelKey: "modal.gageVisual" },
];
const annotationExportExcelButton = document.querySelector("#annotation-export-excel");
const exportTemplateModal = document.querySelector("#export-template-modal");
const exportTemplateClose = document.querySelector("#export-template-close");
const exportTemplateCancel = document.querySelector("#export-template-cancel");
const exportTemplateConfirm = document.querySelector("#export-template-confirm");
const exportTemplateForm = document.querySelector("#export-template-form");
const exportTemplatePreview = document.querySelector("#export-template-preview");
const exportTemplateError = document.querySelector("#export-template-error");
const exportTemplateErrorMessage = document.querySelector("#export-template-error-message");
const exportTemplateReview = document.querySelector("#export-template-review");
const pdfPageModal = document.querySelector("#pdf-page-modal");
const pdfPageClose = document.querySelector("#pdf-page-close");
const pdfPageCancel = document.querySelector("#pdf-page-cancel");
const pdfPageConfirm = document.querySelector("#pdf-page-confirm");
const pdfPageSelectAll = document.querySelector("#pdf-page-select-all");
const pdfPageHint = document.querySelector("#pdf-page-hint");
const pdfPageGrid = document.querySelector("#pdf-page-grid");
const pdfPageSummary = document.querySelector("#pdf-page-summary");
const annotationBulkBar = document.querySelector("#annotation-bulk-bar");
const categoryFilterModal = document.querySelector("#category-filter-modal");
const categoryFilterList = document.querySelector("#category-filter-list");
const categoryFilterClose = document.querySelector("#category-filter-close");
const categoryFilterReset = document.querySelector("#category-filter-reset");
const categoryFilterConfirm = document.querySelector("#category-filter-confirm");
const categoryFilterShowAll = document.querySelector("#category-filter-show-all");
const categoryFilterHideAll = document.querySelector("#category-filter-hide-all");
const categoryFilterCurrentCount = document.querySelector("#category-filter-current-count");
const categoryFilterHiddenList = document.querySelector("#category-filter-hidden-list");
const bubbleSortModal = document.querySelector("#bubble-sort-modal");
const bubbleSortClose = document.querySelector("#bubble-sort-close");
const bubbleSortCancel = document.querySelector("#bubble-sort-cancel");
const bubbleSortReset = document.querySelector("#bubble-sort-reset");
const bubbleSortApply = document.querySelector("#bubble-sort-apply");
const bubbleSortRuleList = document.querySelector("#bubble-sort-rule-list");
const bubbleSortPreviewBody = document.querySelector("#bubble-sort-preview-body");
const bubbleSortTotal = document.querySelector("#bubble-sort-total");
const bubbleSortChangeCount = document.querySelector("#bubble-sort-change-count");
[bulkGageModal, bubbleSortModal, categoryFilterModal].forEach((modal) => {
  if (modal) {
    document.body.append(modal);
  }
});
const annotationSelectAllButton = document.querySelector("#annotation-select-all");
const annotationSelectedCount = document.querySelector("#annotation-selected-count");
const annotationDeleteSelectedButton = document.querySelector("#annotation-delete-selected");
const annotationCancelSelectButton = document.querySelector("#annotation-cancel-select");
const annotationAddStandardButton = document.querySelector("#annotation-add-standard");
const annotationEditButton = document.querySelector("#annotation-edit");
const annotationDeleteButton = document.querySelector("#annotation-delete");
const annotationTooltip = document.querySelector("#annotation-tooltip");
const viewOriginalButton = document.querySelector("#view-original");
const viewOcrButton = document.querySelector("#view-ocr");
const toggleBubbles = document.querySelector("#toggle-bubbles");
const toggleBorders = document.querySelector("#toggle-borders");
const toggleDiagnostics = document.querySelector("#toggle-diagnostics");
const diagnosticLegend = document.querySelector(".diagnostic-legend");
const manualAnnotationToggle = document.querySelector("#manual-annotation-toggle");
const manualModeBanner = document.querySelector("#manual-mode-banner");
const manualModeExitButton = document.querySelector("#manual-mode-exit");
const zoomOutButton = document.querySelector("#zoom-out");
const zoomInButton = document.querySelector("#zoom-in");
const zoomLabel = document.querySelector("#zoom-label");
const fitCanvasButton = document.querySelector("#fit-canvas");
const undoAnnotationButton = document.querySelector("#undo-annotation");
const redoAnnotationButton = document.querySelector("#redo-annotation");
const bubbleExportToggle = document.querySelector("#bubble-export-toggle");
const bubbleExportOptions = document.querySelector("#bubble-export-options");
const bubbleExportPngButton = document.querySelector("#bubble-export-png");
const bubbleExportPdfButton = document.querySelector("#bubble-export-pdf");
const feedbackOpenButton = document.querySelector("#feedback-open");
const feedbackOverlay = document.querySelector("#feedback-overlay");
const feedbackPanel = document.querySelector("#feedback-panel");
const feedbackCloseButton = document.querySelector("#feedback-close");
const feedbackForm = document.querySelector("#feedback-form");
const feedbackMessage = document.querySelector("#feedback-message");
const feedbackContact = document.querySelector("#feedback-contact");
const feedbackSubmit = document.querySelector("#feedback-submit");
const feedbackStatus = document.querySelector("#feedback-status");
const feedbackThreads = document.querySelector("#feedback-threads");
const feedbackUnreadBadge = document.querySelector("#feedback-unread-badge");
const feedbackAttachmentsInput = document.querySelector("#feedback-attachments-input");
const feedbackAttachmentsList = document.querySelector("#feedback-attachments-list");

const FEEDBACK_MAX_ATTACHMENTS = 5;
const FEEDBACK_MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024;
const FEEDBACK_ALLOWED_IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp", "image/gif"];
let feedbackAttachmentFiles = [];

// Edit modal elements
const gdtEditModal = document.querySelector("#gdt-edit-modal");
const editBubbleNumber = document.querySelector("#edit-bubble-number");
const editDimensionText = document.querySelector("#edit-dimension-text");
const editAnnotationType = document.querySelector("#edit-annotation-type");
const editGage = document.querySelector("#edit-gage");
const editQuantity = document.querySelector("#edit-quantity");
const editNominal = document.querySelector("#edit-nominal");
const editUpper = document.querySelector("#edit-upper");
const editLower = document.querySelector("#edit-lower");
const editSymmetric = document.querySelector("#edit-symmetric");
const editUnit = document.querySelector("#edit-unit");
const editDatumsA = document.querySelector("#edit-datums-a");
const editDatumsB = document.querySelector("#edit-datums-b");
const editDatumsC = document.querySelector("#edit-datums-c");
const editDatumAModifier = document.querySelector("#edit-datum-a-modifier");
const editDatumBModifier = document.querySelector("#edit-datum-b-modifier");
const editDatumCModifier = document.querySelector("#edit-datum-c-modifier");
const editGdtDiameterZone = document.querySelector("#edit-gdt-diameter-zone");
const editGdtExtended = document.querySelector("#edit-gdt-extended");
const editGdtTangent = document.querySelector("#edit-gdt-tangent");
const editGdtFree = document.querySelector("#edit-gdt-free");
const editGdtFull = document.querySelector("#edit-gdt-full");
const editCategory = document.querySelector("#edit-category");
const editThreadType = document.querySelector("#edit-thread-type");
const editThreadPitch = document.querySelector("#edit-thread-pitch");
const editThreadTolerance = document.querySelector("#edit-thread-tolerance");
const editThreadDirection = document.querySelector("#edit-thread-direction");
const editHoleType = document.querySelector("#edit-hole-type");
const editHoleDepthType = document.querySelector("#edit-hole-depth-type");
const editHoleDepth = document.querySelector("#edit-hole-depth");
const editHoleSecondaryDiameter = document.querySelector("#edit-hole-secondary-diameter");
const editHoleSecondaryDepth = document.querySelector("#edit-hole-secondary-depth");
const editHoleCountersinkAngle = document.querySelector("#edit-hole-countersink-angle");
const editNominalLabel = document.querySelector("#edit-nominal-label");
const editUpperLabel = document.querySelector("#edit-upper-label");
const editLowerLabel = document.querySelector("#edit-lower-label");
const editCategoryLabel = document.querySelector("#edit-category-label");
const editRefreshText = document.querySelector("#edit-refresh-text");

// Extended form field elements (new for enhanced annotation types)
const editAngleUnit = document.querySelector("#edit-angle-unit");
const editChamferType = document.querySelector("#edit-chamfer-type");
const editChamferAngle = document.querySelector("#edit-chamfer-angle");
const editThreadToleranceGrade = document.querySelector("#edit-thread-tolerance-grade");
const editHoleToleranceGrade = document.querySelector("#edit-hole-tolerance-grade");
const editRoughnessParameter = document.querySelector("#edit-roughness-parameter");
const editRoughnessUnit = document.querySelector("#edit-roughness-unit");
const editFitType = document.querySelector("#edit-fit-type");
const editHoleToleranceGradeFit = document.querySelector("#edit-hole-tolerance-grade-fit");
const editShaftToleranceGrade = document.querySelector("#edit-shaft-tolerance-grade");
const editWeldType = document.querySelector("#edit-weld-type");
const editNoteTemplate = document.querySelector("#edit-note-template");
const editGdtMaterialCondition = document.querySelector("#edit-gdt-material-condition");
const manualEntryHint = document.querySelector("#manual-entry-hint");
const modalCloseBtn = document.querySelector("#modal-close-btn");
const modalCancelBtn = document.querySelector("#modal-cancel-btn");
const modalSaveBtn = document.querySelector("#modal-save-btn");
const manualCandidateModal = document.querySelector("#manual-candidate-modal");
const manualCandidateList = document.querySelector("#manual-candidate-list");
const candidateModalClose = document.querySelector("#candidate-modal-close");
const candidateModalCancel = document.querySelector("#candidate-modal-cancel");
const candidateModalAdd = document.querySelector("#candidate-modal-add");

const ANNOTATION_PROPERTY_FIELD_DEFS = [
  { key: "symmetric", element: () => editSymmetric, field: "tolerance", type: "text" },
  { key: "gdt_diameter_zone", element: () => editGdtDiameterZone, field: "gdt", type: "checkbox" },
  { key: "gdt_extended", element: () => editGdtExtended, field: "gdt", type: "checkbox" },
  { key: "gdt_tangent", element: () => editGdtTangent, field: "gdt", type: "checkbox" },
  { key: "gdt_free", element: () => editGdtFree, field: "gdt", type: "checkbox" },
  { key: "gdt_full", element: () => editGdtFull, field: "gdt", type: "checkbox" },
  { key: "gdt_material_condition", element: () => editGdtMaterialCondition, field: "gdt", type: "select" },
  { key: "thread_type", element: () => editThreadType, field: "thread", type: "select", defaultValue: "M" },
  { key: "thread_pitch", element: () => editThreadPitch, field: "thread", type: "select" },
  { key: "thread_tolerance", element: () => editThreadTolerance, field: "thread", type: "select" },
  { key: "thread_direction", element: () => editThreadDirection, field: "thread", type: "select" },
  { key: "hole_type", element: () => editHoleType, field: "hole", type: "select", defaultValue: "plain" },
  { key: "hole_depth_type", element: () => editHoleDepthType, field: "hole", type: "select", defaultValue: "thru" },
  { key: "hole_depth", element: () => editHoleDepth, field: "hole", type: "text" },
  { key: "hole_secondary_diameter", element: () => editHoleSecondaryDiameter, field: "hole", type: "text" },
  { key: "hole_secondary_depth", element: () => editHoleSecondaryDepth, field: "hole", type: "text" },
  { key: "hole_countersink_angle", element: () => editHoleCountersinkAngle, field: "hole", type: "text" },
  { key: "hole_tolerance_grade", element: () => editHoleToleranceGrade, field: "hole", type: "select" },
  { key: "hole_tolerance_grade", element: () => editHoleToleranceGradeFit, field: "fit_type", type: "select", defaultValue: "H7" },
  { key: "chamfer_type", element: () => editChamferType, field: "chamfer_type", type: "select", defaultValue: "equal" },
  { key: "chamfer_angle", element: () => editChamferAngle, field: "chamfer_angle", type: "select", defaultValue: "45" },
  { key: "angle_unit", element: () => editAngleUnit, field: "angle_unit", type: "select", defaultValue: "°" },
  { key: "roughness_parameter", element: () => editRoughnessParameter, field: "roughness_parameter", type: "select", defaultValue: "Ra" },
  { key: "roughness_unit", element: () => editRoughnessUnit, field: "roughness_unit", type: "select", defaultValue: "μm" },
  { key: "fit_type", element: () => editFitType, field: "fit_type", type: "select", defaultValue: "hole-shaft" },
  { key: "shaft_tolerance_grade", element: () => editShaftToleranceGrade, field: "shaft_tolerance_grade", type: "select", defaultValue: "h7" },
  { key: "weld_type", element: () => editWeldType, field: "weld_type", type: "select", defaultValue: "fillet" },
  { key: "note_template", element: () => editNoteTemplate, field: "note_template", type: "select" },
];
const ANNOTATION_PROPERTY_KEYS = new Set(ANNOTATION_PROPERTY_FIELD_DEFS.map((field) => field.key));
const GAGE_LABEL_KEYS = {
  caliper: "modal.gageCaliper",
  micrometer: "modal.gageMicrometer",
  height_gage: "modal.gageHeight",
  pin_gage: "modal.gagePin",
  thread_gage: "modal.gageThread",
  roughness_tester: "modal.gageRoughness",
  cmm: "modal.gageCmm",
  visual: "modal.gageVisual",
  protractor: "modal.gageProtractor",
};
const CATEGORY_FILTER_GROUPS = [
  { key: "linear", labelKey: "modal.typeLinear", symbol: "线", descriptionKey: "modal.categoryFilterLinearHint" },
  { key: "basic_dimension", labelKey: "modal.typeBasicDimension", symbol: "基", descriptionKey: "modal.categoryFilterBasicDimensionHint" },
  { key: "diameter", labelKey: "modal.typeDiameter", symbol: "径", descriptionKey: "modal.categoryFilterDiameterHint" },
  { key: "radius", labelKey: "modal.typeRadius", symbol: "半", descriptionKey: "modal.categoryFilterRadiusHint" },
  { key: "angle", labelKey: "modal.typeAngle", symbol: "角", descriptionKey: "modal.categoryFilterAngleHint" },
  { key: "chamfer", labelKey: "modal.typeChamfer", symbol: "倒", descriptionKey: "modal.categoryFilterChamferHint" },
  { key: "thread", labelKey: "modal.typeThread", symbol: "螺", descriptionKey: "modal.categoryFilterThreadHint" },
  { key: "hole", labelKey: "modal.typeHole", symbol: "孔", descriptionKey: "modal.categoryFilterHoleHint" },
  { key: "geometric_tolerance", labelKey: "modal.typeGdt", symbol: "几", descriptionKey: "modal.categoryFilterGdtHint" },
  { key: "taper", labelKey: "modal.typeTaper", symbol: "锥", descriptionKey: "modal.categoryFilterTaperHint" },
  { key: "roughness", labelKey: "modal.typeRoughness", symbol: "粗", descriptionKey: "modal.categoryFilterRoughnessHint" },
  { key: "fit", labelKey: "modal.typeFit", symbol: "配", descriptionKey: "modal.categoryFilterFitHint" },
  { key: "weld", labelKey: "modal.typeWeld", symbol: "焊", descriptionKey: "modal.categoryFilterWeldHint" },
  { key: "other", labelKey: "modal.typeNote", symbol: "注", descriptionKey: "modal.categoryFilterNoteHint" },
  { key: "datum", labelKey: "modal.typeDatum", symbol: "准", descriptionKey: "modal.categoryFilterDatumHint" },
];
const CATEGORY_FILTER_GROUP_ALIASES = {
  quantity_linear: "linear",
  quantity_linear_tolerance: "linear",
  quantity_diameter_tolerance: "diameter",
  quantity_radius: "radius",
  quantity_radius_tolerance: "radius",
  inferred_diameter: "diameter",
  geometric_datum_chain: "geometric_tolerance",
  angularity: "geometric_tolerance",
  circular_runout: "geometric_tolerance",
  note: "other",
};
const CATEGORY_FILTER_GROUP_MAP = buildCategoryFilterGroupMap();
const DEFAULT_BUBBLE_SORT_RULES = ["category", "top_to_bottom", "left_to_right"];
const BUBBLE_SORT_RULE_DEFS = {
  category: { labelKey: "modal.bubbleSortRuleCategory" },
  top_to_bottom: { labelKey: "modal.bubbleSortRuleTopToBottom" },
  left_to_right: { labelKey: "modal.bubbleSortRuleLeftToRight" },
};

// Tooltip element
const rowTooltip = document.querySelector("#row-tooltip");

// Context menu elements
const contextMenu = document.querySelector("#context-menu");
const contextEditBtn = document.querySelector("#context-edit-btn");
const contextResizeBtn = document.querySelector("#context-resize-btn");
const contextMergeNextNoteBtn = document.querySelector("#context-merge-next-note-btn");
const contextDeleteBtn = document.querySelector("#context-delete-btn");
let currentContextIndex = -1; // Track which item is selected for context menu
let currentContextSource = null; // 'sidebar' or 'bubble'
let activeAnnotationResizeNumber = null;
let selectedBubbleNumber = null;
let actionTooltipTimer = null;
let pendingActionTooltip = null;

// Current editing item
let currentEditingIndex = -1;
let currentEditingMode = "edit";
let pendingManualAnnotation = null;
let pendingCandidateHits = [];
let pendingCandidateResolve = null;
const rotateCanvasButton = document.querySelector("#rotate-canvas");
const appFrame = document.querySelector(".app-frame");
const toggleTopbarButton = document.querySelector("#toggle-topbar");
const themeToggleButton = document.querySelector("#theme-toggle");
const languageToggleButton = document.querySelector("#language-toggle");
const languageToggleGlyph = languageToggleButton?.querySelector("span[aria-hidden='true']");
const languageToggleLabel = document.querySelector("#language-toggle-label");
const workspace = document.querySelector(".workspace");
const sideResizer = document.querySelector("#side-resizer");
const toggleSidePanelButton = document.querySelector("#toggle-side-panel");
const historyPanel = document.querySelector("#history-panel");
const historyList = document.querySelector("#history-list");
const refreshHistoryButton = document.querySelector("#refresh-history");
const workflowNewDrawingButton = document.querySelector("#workflow-new-drawing");
const authGate = document.querySelector("#auth-gate");
const authLoginBtn = document.querySelector("#auth-login-btn");
const authUserMenu = document.querySelector("#auth-user-menu");
const authUserBtn = document.querySelector("#auth-user-btn");
const authUserName = document.querySelector("#auth-user-name");
const authUserAvatarImage = document.querySelector("#auth-user-avatar-image");
const authUserAvatarFallback = document.querySelector("#auth-user-avatar-fallback");
const authUserDropdown = document.querySelector("#auth-user-dropdown");
const logoutButton = document.querySelector("#logout-button");
const adminNavLink = document.querySelector("#admin-nav-link");
const authQrShell = document.querySelector(".auth-qr-shell");
const authQrLoading = document.querySelector("#auth-qr-loading");
const authQrPlaceholder = document.querySelector("#auth-qr-placeholder");
const authQrSpinner = document.querySelector("#auth-qr-spinner");
const authStatus = document.querySelector("#auth-status");
const authRefresh = document.querySelector("#auth-refresh");
let defaultOcrProvider = "rapidocr";

const nativeFetch = window.fetch.bind(window);

function apiErrorMessage(payload, fallback) {
  const detail = payload?.detail;
  if (typeof detail === "string") return detail;
  if (detail && typeof detail.message === "string") return detail.message;
  return fallback;
}

window.fetch = async (...args) => {
  const response = await nativeFetch(...args);
  const url = typeof args[0] === "string" ? args[0] : args[0]?.url || "";
  if (response.status === 401 && !url.includes("/api/auth/")) {
    handleLoggedOut();
  }
  return response;
};

// Show scrollbars only while the user is actively scrolling (or hovering a scrollable area).
const SCROLL_VISIBLE_CLASS = "is-scrolling";
const SCROLL_IDLE_MS = 700;
const scrollIdleTimers = new WeakMap();

function markScrolling(el) {
  if (!(el instanceof Element)) return;
  el.classList.add(SCROLL_VISIBLE_CLASS);
  const prev = scrollIdleTimers.get(el);
  if (prev) clearTimeout(prev);
  const timer = setTimeout(() => {
    el.classList.remove(SCROLL_VISIBLE_CLASS);
    scrollIdleTimers.delete(el);
  }, SCROLL_IDLE_MS);
  scrollIdleTimers.set(el, timer);
}

function setupScrollbarAutoHide() {
  document.addEventListener(
    "scroll",
    (event) => markScrolling(event.target),
    { passive: true, capture: true },
  );
  document.addEventListener(
    "wheel",
    (event) => {
      let node = event.target;
      while (node && node !== document) {
        if (node instanceof Element) {
          const style = getComputedStyle(node);
          const overflow =
            style.overflow + style.overflowX + style.overflowY;
          if (/(auto|scroll|overlay)/.test(overflow) && node.scrollHeight > node.clientHeight + 1) {
            markScrolling(node);
            return;
          }
        }
        node = node.parentElement;
      }
    },
    { passive: true, capture: true },
  );
  document.addEventListener(
    "keydown",
    (event) => {
      const scrollKeys = ["PageUp", "PageDown", "Home", "End", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "];
      if (!scrollKeys.includes(event.key)) return;
      let node = document.activeElement;
      while (node && node !== document.body) {
        if (node instanceof Element) {
          const style = getComputedStyle(node);
          const overflow =
            style.overflow + style.overflowX + style.overflowY;
          if (/(auto|scroll|overlay)/.test(overflow) && node.scrollHeight > node.clientHeight + 1) {
            markScrolling(node);
            return;
          }
        }
        node = node.parentElement;
      }
    },
    { passive: true, capture: true },
  );
}
setupScrollbarAutoHide();

// Build base headers for API requests.
function _apiHeaders(extra = {}) {
  return { ...extra };
}

function initializeApiKeyFromLocationHash() {
  if (!window.location.hash) {
    return;
  }
  const params = new URLSearchParams(window.location.hash.slice(1));
  if (!params.get("api_key") && !params.get("apiKey")) {
    return;
  }
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
}

initializeApiKeyFromLocationHash();
let currentUser = null;
let sampleExperienceSession = false;
let authRequired = true;
let wechatAuthEnabled = false;
let adminPanelEnabled = false;
let availableOcrProviders = [];
let pendingSampleReplacement = null;
let authPollTimer = null;
let authStartTimer = null;
let activeLoginId = null;
let authQrCreating = false;
let authPollInFlight = false;
let wxLoginCleanup = null;
let historyLibraryJobs = [];
let historyTotal = 0;
let historyLibrarySortMode = "time";
let historyLibrarySelectionMode = false;
const historyLibrarySelectedJobs = new Set();
const AUTH_AUTO_START_DELAY_MS = 2000;

async function loadAppConfig() {
  try {
    const response = await fetch("/api/config", { headers: _apiHeaders() });
    if (!response.ok) {
      return;
    }
    const config = await response.json();
    authRequired = Boolean(config.auth_required);
    wechatAuthEnabled = Boolean(config.enable_wechat_auth);
    adminPanelEnabled = Boolean(config.enable_admin_panel);
    availableOcrProviders = Array.isArray(config.available_ocr_providers) ? config.available_ocr_providers : [];
    if (config.default_ocr_provider) {
      defaultOcrProvider = config.default_ocr_provider;
      setSelectValue("#recognition-route", defaultOcrProvider);
      setSelectValue("#ocr-provider", defaultOcrProvider);
    }
    hydrateGdtSymbolConfig(config.gdt_symbols);
  } catch (_) {
    // Keep the bundled default if the config endpoint is unavailable.
  }
}

let appInitialized = false;

function readJobStateFromUrl() {
  try {
    const params = new URLSearchParams(window.location.search);
    const jobId = (params.get("job") || "").trim();
    const rawPage = Number(params.get("page"));
    const page = Number.isInteger(rawPage) && rawPage > 0 ? rawPage : null;
    return { jobId, page };
  } catch (_) {
    return { jobId: "", page: null };
  }
}

function syncActiveJobUrl(jobId, pageNumber = null) {
  try {
    const url = new URL(window.location.href);
    if (jobId) {
      url.searchParams.set("job", String(jobId));
      if (pageNumber != null && Number.isInteger(Number(pageNumber)) && currentArtifacts.length > 1) {
        url.searchParams.set("page", String(pageNumber));
      } else {
        url.searchParams.delete("page");
      }
    } else {
      url.searchParams.delete("job");
      url.searchParams.delete("page");
    }
    const nextUrl = `${url.pathname}${url.search}${url.hash}`;
    const currentUrl = `${window.location.pathname}${window.location.search}${window.location.hash}`;
    if (nextUrl !== currentUrl) {
      window.history.replaceState(null, "", nextUrl);
    }
  } catch (_) {
    // Ignore history API restrictions.
  }
}

async function initializeApp() {
  try {
    await loadAppConfig();
    await refreshAuthState();
    const query = new URLSearchParams(window.location.search);
    if (!currentUser && query.get("login") === "1") {
      const cleanUrl = new URL(window.location.href);
      cleanUrl.searchParams.delete("login");
      window.history.replaceState(null, "", `${cleanUrl.pathname}${cleanUrl.search}${cleanUrl.hash}`);
      startWechatLogin();
    }
    if (currentUser && query.get("feedback")) {
      await openFeedbackDeepLink(query.get("feedback"));
    } else if (currentUser || sampleExperienceSession) {
      const { jobId, page } = readJobStateFromUrl();
      if (jobId) {
        await openHistoryJob(jobId, { initialPage: page, restoreFromUrl: true });
      }
    }
  } finally {
    appInitialized = true;
    document.body.classList.remove("coss-restoring-job");
  }
}

async function refreshAuthState() {
  try {
    const response = await fetch("/api/auth/me");
    const payload = await response.json();
    currentUser = payload.authenticated ? payload.user : null;
    sampleExperienceSession = Boolean(payload.sample_experience);
  } catch {
    currentUser = null;
    sampleExperienceSession = false;
  }
  applyAuthState();
}

function applyAuthState() {
  const isAuthenticated = Boolean(currentUser);
  const showAuthUi = authRequired || wechatAuthEnabled;
  const displayName = currentUser?.nickname || currentUser?.unionid || currentUser?.openid || "";
  // authGate modal 只在明确触发时显示，不在这里自动弹出
  if (authLoginBtn) {
    authLoginBtn.hidden = !showAuthUi || isAuthenticated;
  }
  if (authUserMenu) {
    authUserMenu.hidden = !showAuthUi || !isAuthenticated;
    authUserName.textContent = displayName;
  }
  applyAuthAvatar(currentUser?.avatar_url, displayName);
  if (!isAuthenticated || !showAuthUi) {
    setAuthUserMenuOpen(false);
  }
  if (logoutButton) {
    logoutButton.hidden = !showAuthUi || !isAuthenticated;
  }
  if (adminNavLink) {
    adminNavLink.hidden = !currentUser?.is_admin;
    if (!adminPanelEnabled) {
      adminNavLink.hidden = true;
    }
  }
  syncRawExcelDownloadVisibility();
  if (fileInput) {
    fileInput.disabled = recognitionRunning;
  }
  if (isAuthenticated) {
    stopAuthPolling();
    cleanupWechatLoginFrame();
    setHidden(authGate, true);
    loadHistory();
    refreshFeedbackUnread();
    setStatus("status.idle");
    if (appInitialized && !currentJobId && !recognitionRunning) {
      const { jobId, page } = readJobStateFromUrl();
      if (jobId) {
        openHistoryJob(jobId, { initialPage: page, restoreFromUrl: true });
      }
    }
  } else {
    updateFeedbackUnreadBadge(0);
    feedbackThreads?.replaceChildren();
    setHidden(feedbackThreads, true);
    renderHistory([]);
    clearCurrentWorkspace();
    if (sampleExperienceSession) {
      loadHistory();
    }
  }
}

function applyAuthAvatar(avatarUrl, displayName) {
  if (!authUserAvatarImage || !authUserAvatarFallback) return;
  const fallbackText = Array.from(displayName.trim())[0] || "";
  authUserAvatarFallback.textContent = fallbackText;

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
    authUserAvatarImage.hidden = true;
    authUserAvatarFallback.hidden = false;
  };
  if (!normalizedUrl) {
    authUserAvatarImage.removeAttribute("src");
    showFallback();
    return;
  }

  authUserAvatarFallback.hidden = true;
  authUserAvatarImage.hidden = false;
  authUserAvatarImage.onload = () => {
    authUserAvatarImage.hidden = false;
    authUserAvatarFallback.hidden = true;
  };
  authUserAvatarImage.onerror = showFallback;
  authUserAvatarImage.src = normalizedUrl;
}

function handleLoggedOut() {
  if (!currentUser) {
    return;
  }
  currentUser = null;
  currentStatusKey = null;
  statusText.textContent = t("auth.required");
  applyAuthState();
}

function setAuthQrLoading(loading) {
  authQrLoading?.classList.toggle("is-loading", loading);
  setHidden(authQrLoading, !loading);
  setHidden(authQrSpinner, !loading);
  authQrShell?.setAttribute("aria-busy", String(loading));
}

function showAuthQrMessage(message) {
  authQrLoading?.classList.remove("is-loading");
  setHidden(authQrLoading, false);
  setHidden(authQrSpinner, true);
  authQrShell?.setAttribute("aria-busy", "false");
  if (authQrPlaceholder) authQrPlaceholder.textContent = message;
}

function scheduleWechatLogin(delayMs = AUTH_AUTO_START_DELAY_MS) {
  if (!wechatAuthEnabled || !authGate || currentUser || activeLoginId || authQrCreating || authStartTimer) {
    return;
  }
  setHidden(authGate, false);
  setHidden(authQrPlaceholder, false);
  setAuthQrLoading(true);
  if (authQrPlaceholder) authQrPlaceholder.textContent = t("auth.loading");
  if (authStatus) authStatus.textContent = t("auth.loading");
  authStartTimer = window.setTimeout(() => {
    authStartTimer = null;
    startWechatLogin();
  }, delayMs);
}

async function startWechatLogin() {
  if (!wechatAuthEnabled || !authGate || currentUser || authQrCreating) {
    return;
  }
  stopAuthPolling();
  cleanupWechatLoginFrame();
  authQrCreating = true;
  setHidden(authGate, false);
  setHidden(authQrPlaceholder, false);
  setAuthQrLoading(true);
  if (authQrPlaceholder) authQrPlaceholder.textContent = t("auth.loading");
  if (authStatus) authStatus.textContent = t("auth.loading");
  try {
    const response = await fetch("/api/auth/wechat/qr", { method: "POST" });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("auth.qrFailed")));
    }
    activeLoginId = payload.login_id;
    const qrDiv = document.createElement("div");
    qrDiv.id = "wechat-qr-container";
    authGate.querySelector(".auth-qr-shell").appendChild(qrDiv);
    if (typeof WxLogin === "undefined") {
      throw new Error(t("auth.sdkLoadFailed") || "微信登录 SDK 加载失败，请刷新重试");
    }
    const urlInfo = new URL(payload.qr_url);
    const appid = urlInfo.searchParams.get("appid") || "";
    // WxLogin 会直接拼接 redirect_uri，因此必须保留后端生成的 URL 编码。
    const redirectUri = payload.qr_url.match(/[?&]redirect_uri=([^&]+)/)?.[1] || "";
    const state = urlInfo.searchParams.get("state") || "";
    if (!appid || !redirectUri || !state) {
      throw new Error(t("auth.qrFailed"));
    }
    const wxLoginOptions = {
      id: "wechat-qr-container",
      self_redirect: true,
      appid,
      redirect_uri: redirectUri,
      scope: "snsapi_login",
      state,
      style: "black",
      stylelite: 1,
      fast_login: 0,
      color_scheme: document.body.classList.contains("theme-light") ? "light" : "dark",
      onReady: () => {
        if (authStatus) authStatus.textContent = t("auth.loading");
      },
      onQRcodeReady: () => {
        setAuthQrLoading(false);
        if (authStatus) authStatus.textContent = t("auth.scanHint");
      },
    };
    new WxLogin(wxLoginOptions);
    wxLoginCleanup = wxLoginOptions.onCleanup || null;
    authPollTimer = window.setInterval(pollWechatLogin, 1000);
  } catch (error) {
    stopAuthPolling();
    cleanupWechatLoginFrame();
    showAuthQrMessage(t("auth.qrUnavailable"));
    if (authStatus) authStatus.textContent = error.message || t("auth.qrFailed");
  } finally {
    authQrCreating = false;
  }
}

async function pollWechatLogin() {
  if (!activeLoginId || authPollInFlight) return;
  const loginId = activeLoginId;
  authPollInFlight = true;
  try {
    const response = await fetch(`/api/auth/wechat/qr/${loginId}/status`);
    const payload = await response.json();
    if (activeLoginId !== loginId) return;
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("auth.qrFailed")));
    }
    if (payload.status === "confirmed" && payload.user) {
      stopAuthPolling();
      currentUser = payload.user;
      sampleExperienceSession = false;
      applyAuthState();
      return;
    }
    if (payload.status === "expired") {
      stopAuthPolling();
      showQrExpiredOverlay();
    }
    if (payload.status === "disabled") {
      stopAuthPolling();
      cleanupWechatLoginFrame();
      showAuthQrMessage(t("auth.accountDisabled"));
      if (authStatus) authStatus.textContent = t("auth.accountDisabled");
    }
  } catch {
    // 忽略错误，继续轮询
  } finally {
    authPollInFlight = false;
  }
}

function cleanupWechatLoginFrame() {
  wxLoginCleanup?.();
  wxLoginCleanup = null;
  document.getElementById("wechat-qr-container")?.remove();
  authGate?.querySelector(".qr-expired-overlay")?.remove();
}

function showQrExpiredOverlay() {
  const qrShell = authGate?.querySelector(".auth-qr-shell");
  if (!qrShell) return;
  // 移除旧的覆盖层（避免重复）
  qrShell.querySelector(".qr-expired-overlay")?.remove();
  const overlay = document.createElement("div");
  overlay.className = "qr-expired-overlay";
  overlay.innerHTML = `
    <div class="qr-expired-content">
      <div class="qr-expired-icon">↻</div>
      <div class="qr-expired-text">${t("auth.expired")}</div>
      <div class="qr-expired-sub">${t("auth.expiredHint")}</div>
    </div>
  `;
  overlay.addEventListener("click", () => {
    startWechatLogin();
  });
  qrShell.appendChild(overlay);
}

function stopAuthPolling() {
  if (authStartTimer) {
    window.clearTimeout(authStartTimer);
    authStartTimer = null;
  }
  if (authPollTimer) {
    window.clearInterval(authPollTimer);
    authPollTimer = null;
  }
  activeLoginId = null;
}

async function logout() {
  if (!authRequired && !wechatAuthEnabled) {
    return;
  }
  await fetch("/api/auth/logout", { method: "POST" }).catch(() => {});
  currentUser = null;
  sampleExperienceSession = false;
  syncActiveJobUrl(null);
  applyAuthState();
}

function clearCurrentWorkspace({ clearUrl = false } = {}) {
  const hadActiveJob = Boolean(currentJobId);
  currentJobId = null;
  if (hadActiveJob || clearUrl) {
    syncActiveJobUrl(null);
  }
  currentArtifacts = [];
  currentGdtDimensions = [];
  currentGdtCandidates = [];
  currentOcrItems = [];
  currentPageNumber = null;
  currentDrawingMetadata = emptyDrawingMetadata();
  annotationBulkSelectMode = false;
  selectedAnnotationNumbers.clear();
  hiddenCategories.clear();
  bubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
  draftBubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
  hideBulkGageMenu();
  bubbleDragState.clear();
  draggingBubbles.clear();
  resetAnnotationHistory();
  previewList.replaceChildren();
  renderGdtTable([]);
  renderCandidateTable([]);
  renderOcrRaw([]);
  feedbackPanelOpen = false;
  syncFeedbackPanelVisibility();
  setHidden(summaryPanel, true);
  setHidden(dataPanel, true);
  setHidden(idleState, false);
  setHidden(drawingHeader, true);
  setHidden(canvasToolbar, true);
  document.body.classList.remove("show-overlay-controls");
  syncRawExcelDownloadVisibility();
  activeFileName.textContent = t("canvas.noFile");
}


function syncRawExcelDownloadVisibility() {
  if (rawExcelDownloadButton) {
    rawExcelDownloadButton.hidden = !(currentJobId && currentUser?.is_admin);
  }
}


function setHidden(element, hidden) {
  if (element) {
    element.hidden = hidden;
  }
}

function setText(selector, value) {
  const element = document.querySelector(selector);
  if (element) {
    element.textContent = value;
  }
}


let currentArtifacts = [];
let currentGdtDimensions = [];
let currentJobId = null;

// Expose live state to ES-module workbench enhancements (quality-gate.js, phase2-3-tools.js)
Object.defineProperty(window, "currentGdtDimensions", {
  configurable: true,
  get: () => currentGdtDimensions,
});
Object.defineProperty(window, "currentJobId", {
  configurable: true,
  get: () => currentJobId,
});
window.reloadCurrentJob = () => (currentJobId ? openHistoryJob(currentJobId) : Promise.resolve());
let currentGdtCandidates = [];
let currentOcrItems = [];
let currentPageNumber = null;
let pendingPdfPreview = null;
let pendingPdfSelectedPages = new Set();
let pdfPreviewLoading = false;
let annotationBulkSelectMode = false;
// Review queue UI removed — all annotations are pending human review by default.
let pendingPanelAnnotationAction = null;
let annotationRowHoverTimer = null;
const ANNOTATION_ROW_HOVER_SELECT_MS = 2000;
let draggingAnnotationRowHit = null;
let selectedAnnotationNumbers = new Set();
let currentSplitNote = null;
let hiddenCategories = new Set(); // categories hidden via the filter modal
let bubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
let draftBubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
let draggingBubbleSortRuleIndex = null;
// currentJobId is declared above and exposed via window.currentJobId getter.
let currentOriginalFilename = "";
let feedbackPanelOpen = false;
let annotationSaveTimer = null;
let annotationSaveInFlight = false;
let annotationSavePending = false;
let annotationSaveFailed = false;
let suppressAnnotationSave = false;
let suppressAnnotationHistory = false;
let currentView = "original";
let zoomLevel = 1;
let canvasRotation = 0;
let nextFitMode = "height";
let activeCanvasFigure = null;
let isSpacePressed = false;
let isShiftPressed = false;
let manualAnnotationMode = false;
if (toggleDiagnostics) {
  toggleDiagnostics.checked = window.localStorage.getItem("drawingOcrDiagnostics") === "true";
}
// bubbleDragState: Map<bubbleNumber, {x, y}> stores user-moved positions
const bubbleDragState = new Map();
// Set of bubble numbers currently being dragged (suppresses relayout)
const draggingBubbles = new Set();
const annotationUndoStack = [];
const annotationRedoStack = [];
const MAX_ANNOTATION_HISTORY = 50;
const topbarHeight = 48;
const DEFAULT_SIDE_PANEL_WIDTH = 388;
const LEGACY_DEFAULT_SIDE_PANEL_WIDTH = 312;
let topbarCollapsed = false;
const storedSidePanelWidth = Number(window.localStorage.getItem("drawingOcrSidePanelWidth"));
let sidePanelWidth = storedSidePanelWidth || DEFAULT_SIDE_PANEL_WIDTH;
if (sidePanelWidth === LEGACY_DEFAULT_SIDE_PANEL_WIDTH) {
  sidePanelWidth = DEFAULT_SIDE_PANEL_WIDTH;
  window.localStorage.setItem("drawingOcrSidePanelWidth", String(sidePanelWidth));
}
let sidePanelCollapsed = window.localStorage.getItem("drawingOcrSidePanelCollapsed") === "true";
let processingPreviewUrl = null;
let processingHideTimer = null;
let recognitionRunning = false;
let partialResultReadOnly = false;
let partialRenderedJobId = null;
let partialRenderedRevision = -1;
let currentTheme = window.localStorage.getItem("drawingOcrTheme") || "light";
let currentLanguage = window.localStorage.getItem("drawingOcrLanguage") || "zh";
let currentStatusKey = "status.idle";
let statusSuccessTimer = null;
let bubbleStyle = window.localStorage.getItem("drawingOcrBubbleStyle") || "teardrop"; // "teardrop" | "circle"
window._bubbleStyle = () => bubbleStyle; // debug

const BUBBLE_SCALE_MIN = 0.5;
const BUBBLE_SCALE_MAX = 2.0;
const BUBBLE_SCALE_STEP = 0.1;
const AUTO_BUBBLE_SIZE_MIN = 30;
const AUTO_BUBBLE_SIZE_MAX = 56;
const AUTO_BUBBLE_TEXT_RATIO = 2.8;
const MAX_UPLOAD_BYTES = 100 * 1024 * 1024;
const ALLOWED_UPLOAD_EXTENSIONS = new Set([
  ".dxf", ".dwg", ".stp", ".step", ".qif",
  ".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp",
]);
let bubbleScale = parseFloat(window.localStorage.getItem("drawingOcrBubbleScale")) || 1.0;
window._bubbleScale = () => bubbleScale; // debug

const DRAWING_METADATA_FIELDS = [
  "drawing_number",
  "revision",
  "part_name",
  "part_number",
  "company_name",
  "material",
  "material_hardness",
  "document_number",
  "inspection_date",
];

const DRAWING_METADATA_OCR_LABELS = {
  drawing_number: ["图纸编号", "图号", "图样代号", "drawing number", "drawing no", "dwg no"],
  revision: ["图纸版本", "版本", "版次", "revision", "rev", "edition"],
  part_name: ["零件名称", "产品名称", "名称", "品名", "part name", "part title", "page title", "title"],
  part_number: ["零件号", "零件编号", "物料编号", "料号", "part number", "part no", "p/n"],
  company_name: ["公司名称", "公司", "company name", "company"],
  material: ["物料材质", "材料材质", "材料", "材质", "material", "material spec"],
  material_hardness: ["材料硬度", "硬度", "hardness"],
  document_number: ["文件编号", "文件号", "document number", "document no", "document id", "doc no"],
};
const DRAWING_METADATA_OCR_NON_VALUE_LABELS = [
  "page number",
  "state symbol",
  "stafe symbol",
  "scale",
  "sheet",
  "size",
  "assy",
  "checked",
  "approved",
  "mfg",
  "drawn",
  "审核",
  "批准",
  "设计",
  "比例",
  "页码",
];
const DRAWING_METADATA_PREFER_BELOW_FIELDS = new Set([
  "drawing_number",
  "revision",
  "part_number",
  "document_number",
]);
const DRAWING_METADATA_MIN_OCR_CONFIDENCE = 0.65;
let currentDrawingMetadata = emptyDrawingMetadata();

applyTheme();
applyLanguage({ rerender: false });
applyTopbarState();
applySidePanelState();
setWorkflowState("idle");
applyBubbleStyle();
applyBubbleScale();
document.body.classList.toggle("show-overlay-controls", currentView === "bubble");
applyManualSelectReadyState();
initializeApp();

toggleSidePanelButton?.addEventListener("click", toggleSidePanel);
sideResizer?.addEventListener("dblclick", resetSidePanelWidth);
sideResizer?.addEventListener("pointerdown", startSidePanelResize);
document.addEventListener(
  "click",
  (event) => {
    if (!event.target.closest?.("#toggle-side-panel")) {
      return;
    }
    toggleSidePanel(event);
  },
  true,
);

refreshHistoryButton?.addEventListener("click", () => {
  loadHistory();
});

workflowNewDrawingButton?.addEventListener("click", requestDrawingUpload);

idleSampleButton?.addEventListener("click", requestSampleDrawing);
sidebarIdleSampleButton?.addEventListener("click", requestSampleDrawing);
idleUploadZone?.addEventListener("click", requestDrawingUpload);
idleHistoryButton?.addEventListener("click", openHistoryLibrary);
idleGuideButton?.addEventListener("click", toggleIdleGuide);
headerHistoryLibraryButton?.addEventListener("click", openHistoryLibrary);
newDrawingButton?.addEventListener("click", requestDrawingUpload);
feedbackOpenButton?.addEventListener("click", openFeedbackPanel);
feedbackCloseButton?.addEventListener("click", closeFeedbackPanel);
feedbackOverlay?.addEventListener("click", (event) => {
  if (event.target === feedbackOverlay) {
    closeFeedbackPanel();
  }
});
historyLibraryRefresh?.addEventListener("click", refreshHistoryLibrary);
historyLibraryClose?.addEventListener("click", closeHistoryLibrary);
historyLibraryFooterClose?.addEventListener("click", closeHistoryLibrary);
historyLibrarySearch?.addEventListener("input", renderHistoryLibrary);
historyLibraryStatusFilter?.addEventListener("change", renderHistoryLibrary);
historyLibrarySortTime?.addEventListener("click", () => setHistoryLibrarySortMode("time"));
historyLibrarySortStatus?.addEventListener("click", () => setHistoryLibrarySortMode("status"));
historyLibrarySelectDelete?.addEventListener("click", () => setHistoryLibrarySelectionMode(true));
historyLibraryCancelSelect?.addEventListener("click", () => setHistoryLibrarySelectionMode(false));
historyLibraryClearSelection?.addEventListener("click", clearHistoryLibrarySelection);
historyLibraryDeleteSelected?.addEventListener("click", deleteSelectedHistoryJobs);

authRefresh?.addEventListener("click", () => {
  startWechatLogin();
});

document.querySelector("#auth-close-btn")?.addEventListener("click", () => {
  stopAuthPolling();
  cleanupWechatLoginFrame();
  setHidden(authGate, true);
});

logoutButton?.addEventListener("click", logout);

authLoginBtn?.addEventListener("click", () => {
  setHidden(authGate, false);
  startWechatLogin();
});

function setAuthUserMenuOpen(open, restoreFocus = false) {
  if (!authUserBtn || !authUserDropdown) {
    return;
  }
  setHidden(authUserDropdown, !open);
  authUserBtn.setAttribute("aria-expanded", String(open));
  if (open) {
    window.requestAnimationFrame(() => logoutButton?.focus());
  } else if (restoreFocus) {
    authUserBtn.focus();
  }
}

authUserBtn?.addEventListener("click", (e) => {
  e.stopPropagation();
  setAuthUserMenuOpen(authUserDropdown.hidden);
});

document.addEventListener("click", () => {
  if (authUserDropdown && !authUserDropdown.hidden) {
    setAuthUserMenuOpen(false);
  }
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && authUserDropdown && !authUserDropdown.hidden) {
    e.preventDefault();
    setAuthUserMenuOpen(false, true);
  }
});

authUserDropdown?.addEventListener("click", (e) => e.stopPropagation());

fileInput?.addEventListener("change", () => {
  if (!currentUser) {
    fileInput.value = "";
    currentStatusKey = null;
    statusText.textContent = t("auth.required");
    startWechatLogin();
    return;
  }
  const selectedName = fileInput.files[0]?.name || t("upload.placeholder");
  fileName.textContent = selectedName;
  activeFileName.textContent = fileInput.files[0]?.name || t("canvas.noFile");
  if (fileInput.files.length) {
    if (!validateSelectedFile()) {
      return;
    }
    const selectedFile = fileInput.files[0];
    if (selectedFile.type === "application/pdf" || selectedFile.name.toLowerCase().endsWith(".pdf")) {
      preparePdfPageSelection(selectedFile);
    } else {
      pendingPdfPreview = null;
      pendingPdfSelectedPages.clear();
      startRecognition();
    }
  }
});

form?.addEventListener("submit", (event) => {
  event.preventDefault();
});

feedbackForm?.addEventListener("submit", submitFeedback);
feedbackAttachmentsInput?.addEventListener("change", handleFeedbackAttachmentChange);
sampleHistoryConfirmClose?.addEventListener("click", closeSampleHistoryConfirm);
sampleHistoryConfirmCancel?.addEventListener("click", closeSampleHistoryConfirm);
sampleHistoryConfirmContinue?.addEventListener("click", confirmSampleHistoryReplacement);
sampleHistoryConfirmOpen?.addEventListener("click", openExistingSampleHistory);
sampleHistoryConfirmOverlay?.addEventListener("click", (event) => {
  if (event.target === sampleHistoryConfirmOverlay) {
    closeSampleHistoryConfirm();
  }
});
pdfPageClose?.addEventListener("click", cancelPdfPageSelection);
pdfPageCancel?.addEventListener("click", cancelPdfPageSelection);
pdfPageConfirm?.addEventListener("click", confirmPdfPageSelection);
pdfPageSelectAll?.addEventListener("click", toggleAllPdfPages);
pdfPageModal?.addEventListener("click", (event) => {
  if (event.target === pdfPageModal) {
    cancelPdfPageSelection();
  }
});

function requestDrawingUpload(event) {
  event?.preventDefault();
  if (!currentUser) {
    currentStatusKey = null;
    statusText.textContent = t("auth.required");
    startWechatLogin();
    return;
  }
  fileInput?.click();
}

async function preparePdfPageSelection(file) {
  if (pdfPreviewLoading || recognitionRunning) return;
  pdfPreviewLoading = true;
  fileInput.disabled = true;
  currentStatusKey = null;
  statusText.textContent = t("pdfPages.previewing");
  const formData = new FormData();
  formData.append("file", file);
  try {
    const response = await fetch("/api/pdf-previews", {
      method: "POST",
      headers: _apiHeaders(),
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("pdfPages.previewFailed")));
    }
    pendingPdfPreview = payload;
    pendingPdfSelectedPages = new Set([1]);
    if (payload.page_count <= 1) {
      await startRecognition();
      return;
    }
    renderPdfPageSelection();
    pdfPageModal.hidden = false;
    window.requestAnimationFrame(() => pdfPageConfirm?.focus());
  } catch (error) {
    pendingPdfPreview = null;
    pendingPdfSelectedPages.clear();
    currentStatusKey = null;
    statusText.textContent = error.message || t("pdfPages.previewFailed");
  } finally {
    pdfPreviewLoading = false;
    if (!recognitionRunning) fileInput.disabled = false;
  }
}

function renderPdfPageSelection() {
  if (!pendingPdfPreview || !pdfPageGrid) return;
  pdfPageHint.textContent = t("pdfPages.fileInfo", {
    filename: pendingPdfPreview.original_filename,
    count: pendingPdfPreview.page_count,
  });
  pdfPageGrid.replaceChildren();
  for (const page of pendingPdfPreview.pages || []) {
    const option = document.createElement("button");
    option.type = "button";
    option.className = "pdf-page-option";
    option.classList.toggle("selected", pendingPdfSelectedPages.has(page.page));
    option.setAttribute("aria-pressed", String(pendingPdfSelectedPages.has(page.page)));
    option.addEventListener("click", () => {
      if (pendingPdfSelectedPages.has(page.page)) {
        pendingPdfSelectedPages.delete(page.page);
      } else {
        pendingPdfSelectedPages.add(page.page);
      }
      renderPdfPageSelection();
    });
    const image = document.createElement("img");
    image.src = page.thumbnail_url;
    image.alt = t("pdfPages.page", { page: page.page });
    const label = document.createElement("span");
    label.className = "pdf-page-option-label";
    label.textContent = t("pdfPages.page", { page: page.page });
    const check = document.createElement("span");
    check.className = "pdf-page-option-check";
    check.textContent = "✓";
    option.append(image, label, check);
    pdfPageGrid.append(option);
  }
  const selected = [...pendingPdfSelectedPages].sort((a, b) => a - b);
  if (!selected.length) {
    pdfPageSummary.textContent = t("pdfPages.noneSelected");
  } else if (selected.length === 1) {
    pdfPageSummary.textContent = t("pdfPages.selectedOne", { pages: selected.join(", ") });
  } else {
    pdfPageSummary.textContent = t("pdfPages.selectedMany", { count: selected.length, pages: selected.join(", ") });
  }
  pdfPageConfirm.disabled = selected.length === 0;
  const allSelected = selected.length === pendingPdfPreview.page_count;
  pdfPageSelectAll.textContent = t(allSelected ? "pdfPages.clearAll" : "pdfPages.selectAll");
}

function toggleAllPdfPages() {
  if (!pendingPdfPreview) return;
  if (pendingPdfSelectedPages.size === pendingPdfPreview.page_count) {
    pendingPdfSelectedPages.clear();
  } else {
    pendingPdfSelectedPages = new Set((pendingPdfPreview.pages || []).map((page) => page.page));
  }
  renderPdfPageSelection();
}

function cancelPdfPageSelection() {
  if (pdfPageModal) pdfPageModal.hidden = true;
  pendingPdfPreview = null;
  pendingPdfSelectedPages.clear();
  if (fileInput) fileInput.value = "";
  fileName.textContent = t("upload.placeholder");
  activeFileName.textContent = t("canvas.noFile");
  setStatus("status.idle");
}

function confirmPdfPageSelection() {
  if (!pendingPdfSelectedPages.size) return;
  if (pdfPageModal) pdfPageModal.hidden = true;
  startRecognition();
}

async function startRecognition({ sampleExperience = false, replaceSample = false } = {}) {
  if (!currentUser && !sampleExperience) {
    currentStatusKey = null;
    statusText.textContent = t("auth.required");
    startWechatLogin();
    return;
  }
  if (recognitionRunning) {
    return;
  }
  if (!fileInput.files.length) {
    setStatus("status.selectFile");
    return;
  }
  if (!validateSelectedFile()) {
    return;
  }
  applyAutomaticRecognitionParameters();

  const formData = new FormData();
  if (pendingPdfPreview?.upload_token) {
    formData.append("upload_token", pendingPdfPreview.upload_token);
    formData.append("selected_pages", [...pendingPdfSelectedPages].sort((a, b) => a - b).join(","));
  } else {
    formData.append("file", fileInput.files[0]);
  }
  const recognitionRoute = document.querySelector("#recognition-route")?.value;
  formData.append("ocr_provider", recognitionRoute || defaultOcrProvider);
  const vlmRereadToggle = document.querySelector("#vlm-crop-reread-toggle");
  if (vlmRereadToggle && !document.querySelector("#vlm-crop-reread-wrap")?.hidden) {
    formData.append("vlm_crop_reread", vlmRereadToggle.checked ? "uncertain" : "off");
  }
  formData.append("lang", document.querySelector("#lang").value);
  formData.append("ocr_version", "PP-OCRv5");
  formData.append("device", document.querySelector("#device").value);
  formData.append("scale", document.querySelector("#scale").value);
  appendCheckbox(formData, "preprocess_enabled", "#preprocess-enabled");
  appendCheckbox(formData, "grayscale", "#grayscale");
  appendCheckbox(formData, "autocontrast", "#autocontrast");
  appendCheckbox(formData, "threshold", "#threshold");
  appendCheckbox(formData, "sharpen", "#sharpen");
  appendCheckbox(formData, "use_doc_orientation_classify", "#use-doc-orientation");
  appendCheckbox(formData, "use_doc_unwarping", "#use-doc-unwarping");
  appendCheckbox(formData, "use_textline_orientation", "#use-textline-orientation");
  formData.append("sample_experience", String(sampleExperience));
  formData.append("replace_sample", String(replaceSample));

  recognitionRunning = true;
  partialRenderedJobId = null;
  partialRenderedRevision = -1;
  setPartialResultReadOnly(true);
  if (annotationSaveTimer) window.clearTimeout(annotationSaveTimer);
  annotationSaveTimer = null;
  annotationSavePending = false;
  updateStatusPresentation("processing");
  currentJobId = null;
  manualAnnotationMode = false;
  applyManualSelectReadyState();
  fileInput.disabled = true;
  document.body.classList.add("recognition-active");
  document.body.classList.remove("recognition-complete");
  if (dataPanel) {
    dataPanel.hidden = true;
  }
  setHidden(saveStatus, true);
  setWorkflowState("uploading");
  renderProcessingPreview(fileInput.files[0]);
  showProcessing("upload", 8, t("processing.uploadTitle"), t("processing.uploadDetail"));
  setHidden(summaryPanel, true);
  setHidden(idleState, true);
  feedbackPanelOpen = false;
  syncFeedbackPanelVisibility();

  try {
    const response = await fetch("/api/process", {
      method: "POST",
      headers: _apiHeaders(),
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("errors.processFailed")));
    }
    pendingPdfPreview = null;
    pendingPdfSelectedPages.clear();
    currentJobId = payload.job_id || null;
    if (currentJobId) {
      syncActiveJobUrl(currentJobId);
    }

    showProcessing("preview", 28, t("processing.previewTitle"), t("processing.previewDetail"));
    setWorkflowState("recognizing");
    const result = await pollJob(payload.job_id);
    setWorkflowState("rendering", result);
    showProcessing("render", 92, t("processing.renderTitle"), t("processing.renderDetail"));
    renderResult(result);
    setWorkflowState("done", result);
    showProcessing("render", 100, t("processing.doneTitle"),
      result.gdt_dimensions?.length ? t("processing.doneDetail") : t("processing.noAnnotations"), "done");
    processingHideTimer = window.setTimeout(hideProcessing, 450);
    loadHistory();
    const diagnosticSummary = formatDiagnosticsSummary(result);
    if (!result.gdt_dimensions?.length) {
      currentStatusKey = null;
      statusText.textContent = t("processing.noAnnotations");
    } else if (diagnosticSummary) {
      currentStatusKey = null;
      statusText.textContent = diagnosticSummary;
    } else {
      setStatus("status.done");
    }
  } catch (error) {
    showProcessing("recognize", 100, t("processing.failedTitle"), error.message, "error");
    processingHideTimer = window.setTimeout(hideProcessing, 1200);
    currentStatusKey = null;
    statusText.textContent = error.message;
    setWorkflowState("failed");
    showFeedbackForCurrentJob();
    loadHistory();
  } finally {
    recognitionRunning = false;
    updateStatusPresentation();
    fileInput.disabled = false;
    document.body.classList.remove("recognition-active");
    applyManualSelectReadyState();
  }
}

function applyAutomaticRecognitionParameters() {
  setSelectValue("#recognition-route", defaultOcrProvider);
  setSelectValue("#ocr-provider", defaultOcrProvider);
  setSelectValue("#lang", "ch");
  setSelectValue("#device", "cpu");
  setSelectValue("#scale", "1");
  setCheckboxValue("#preprocess-enabled", false);
  setCheckboxValue("#grayscale", false);
  setCheckboxValue("#autocontrast", false);
  setCheckboxValue("#threshold", false);
  setCheckboxValue("#sharpen", false);
  setCheckboxValue("#use-doc-orientation", false);
  setCheckboxValue("#use-doc-unwarping", false);
  setCheckboxValue("#use-textline-orientation", false);
}

function setSelectValue(selector, value) {
  const element = document.querySelector(selector);
  if (element) {
    element.value = value;
  }
}

function setCheckboxValue(selector, checked) {
  const element = document.querySelector(selector);
  if (element) {
    element.checked = checked;
  }
}

async function loadHistory(limit = 20) {
  const jobs = await fetchHistoryJobs(limit);
  renderHistory(jobs);
  return jobs;
}

async function fetchHistoryJobs(limit = 20) {
  try {
    const response = await fetch(`/api/jobs?limit=${limit}`, { headers: _apiHeaders() });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("errors.jobQueryFailed")));
    }
    const jobs = payload.jobs || [];
    historyTotal = Number.isFinite(payload.total) ? payload.total : jobs.length;
    return jobs;
  } catch (error) {
    console.warn("Failed to load history jobs", error);
    historyTotal = 0;
    return [];
  }
}

function renderHistory(jobs) {
  if (idleHistoryCount) {
    idleHistoryCount.textContent = historyTotal ? t("idle.historyCount", { count: historyTotal }) : t("idle.historyEmptySuffix");
  }
  // Keep sample drawing accessible even when history exists; emphasize sample for new users
  // and history for returning users.
  if (idleSampleButton) {
    idleSampleButton.hidden = false;
    idleSampleButton.classList.toggle("primary", historyTotal === 0);
  }
  if (idleHistoryButton) {
    idleHistoryButton.classList.toggle("primary", historyTotal > 0);
  }
  if (!historyPanel || !historyList) {
    return;
  }
  historyList.replaceChildren();
  historyPanel.hidden = jobs.length === 0;
  if (!jobs.length) {
    const empty = document.createElement("p");
    empty.className = "history-empty";
    empty.textContent = t("history.empty");
    historyList.append(empty);
    return;
  }
  for (const job of jobs) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "history-item";
    button.disabled = recognitionRunning;
    button.addEventListener("click", () => openHistoryJob(job.job_id));

    const title = document.createElement("strong");
    title.textContent = job.original_filename || job.job_id;
    const meta = document.createElement("span");
    meta.textContent = historyMeta(job);
    const badge = document.createElement("em");
    badge.textContent = historyStatus(job.status);
    badge.dataset.status = job.status;

    button.append(title, meta, badge);
    historyList.append(button);
  }
}

function isSampleHistoryJob(job) {
  const filename = (job?.original_filename || "").trim().toLowerCase();
  return Boolean(job?.is_sample_drawing) || filename === "sample.jpg";
}

async function requestSampleDrawing() {
  if (recognitionRunning) {
    return;
  }
  const jobs = await fetchHistoryJobs(100);
  const existingSample = jobs.find(isSampleHistoryJob);
  if (existingSample) {
    pendingSampleReplacement = existingSample;
    setHidden(sampleHistoryConfirmOverlay, false);
    (sampleHistoryConfirmOpen || sampleHistoryConfirmContinue)?.focus();
    return;
  }
  await loadSampleDrawing();
}

function closeSampleHistoryConfirm() {
  pendingSampleReplacement = null;
  setHidden(sampleHistoryConfirmOverlay, true);
}

async function openExistingSampleHistory() {
  const existingSample = pendingSampleReplacement;
  closeSampleHistoryConfirm();
  if (!existingSample?.job_id) {
    return;
  }
  await openHistoryJob(existingSample.job_id);
}

async function confirmSampleHistoryReplacement() {
  const existingSample = pendingSampleReplacement;
  if (!existingSample) {
    closeSampleHistoryConfirm();
    return;
  }
  closeSampleHistoryConfirm();
  await loadSampleDrawing({ replaceSample: true });
}

async function loadSampleDrawing({ replaceSample = false } = {}) {
  try {
    [idleSampleButton, sidebarIdleSampleButton].filter(Boolean).forEach((button) => {
      button.disabled = true;
    });
    // Respect whichever recognition engine the user currently selected in the UI.
    const idleMirrorRoute = document.querySelector("#coss-idle-route-mirror")?.value;
    const selectedRoute = idleMirrorRoute || document.querySelector("#recognition-route")?.value || defaultOcrProvider;
    document.querySelectorAll("#recognition-route, #ocr-provider, #coss-idle-route-mirror").forEach((select) => {
      if (select && Array.from(select.options).some((opt) => opt.value === selectedRoute)) {
        select.value = selectedRoute;
      }
    });
    currentStatusKey = null;
    statusText.textContent = t("idle.sampleLoading");
    if (!currentUser) {
      const sessionResponse = await fetch("/api/auth/sample", {
        method: "POST",
        headers: _apiHeaders(),
      });
      if (!sessionResponse.ok) {
        const payload = await sessionResponse.json().catch(() => ({}));
        throw new Error(apiErrorMessage(payload, t("idle.sampleFailed")));
      }
      sampleExperienceSession = true;
    }
    const response = await fetch("/api/sample-drawing", { headers: _apiHeaders() });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(apiErrorMessage(payload, t("idle.sampleFailed")));
    }
    const blob = await response.blob();
    const sampleFile = new File([blob], "sample.jpg", { type: blob.type || "image/jpeg" });
    const transfer = new DataTransfer();
    transfer.items.add(sampleFile);
    fileInput.files = transfer.files;
    fileName.textContent = sampleFile.name;
    activeFileName.textContent = sampleFile.name;
    await startRecognition({ sampleExperience: !currentUser, replaceSample });
  } catch (error) {
    currentStatusKey = null;
    statusText.textContent = error.message || t("idle.sampleFailed");
  } finally {
    [idleSampleButton, sidebarIdleSampleButton].filter(Boolean).forEach((button) => {
      button.disabled = false;
    });
  }
}

async function openHistoryLibrary() {
  if (!currentUser && !sampleExperienceSession) {
    currentStatusKey = null;
    statusText.textContent = t("auth.required");
    startWechatLogin();
    return;
  }
  setHidden(historyLibraryModal, false);
  historyLibrarySearch?.focus();
  await refreshHistoryLibrary();
}

function toggleIdleGuide() {
  if (!idleGuidePanel || !idleGuideButton) {
    return;
  }
  const show = idleGuidePanel.hidden;
  idleGuidePanel.hidden = !show;
  idleGuideButton.setAttribute("aria-expanded", String(show));
  if (show) {
    requestAnimationFrame(() => {
      idleGuidePanel.scrollIntoView({ behavior: "smooth", block: "end" });
    });
  }
}

async function refreshHistoryLibrary() {
  if (!historyLibraryModal || !historyLibraryList) {
    return;
  }
  if (historyLibraryRefresh) {
    historyLibraryRefresh.disabled = true;
  }
  historyLibraryJobs = await fetchHistoryJobs(50);
  renderHistory(historyLibraryJobs);
  renderHistoryLibrary();
  if (!historyLibraryJobs.length) {
    currentStatusKey = null;
    statusText.textContent = t("idle.historyEmpty");
  }
  if (historyLibraryRefresh) {
    historyLibraryRefresh.disabled = false;
  }
}

function closeHistoryLibrary() {
  setHidden(historyLibraryModal, true);
}

function setHistoryLibrarySortMode(mode) {
  historyLibrarySortMode = mode;
  historyLibrarySortTime?.classList.toggle("active", mode === "time");
  historyLibrarySortStatus?.classList.toggle("active", mode === "status");
  renderHistoryLibrary();
}

function renderHistoryLibrary() {
  if (!historyLibraryList) {
    return;
  }
  const query = (historyLibrarySearch?.value || "").trim().toLowerCase();
  const status = historyLibraryStatusFilter?.value || "";
  let jobs = historyLibraryJobs.filter((job) => {
    const searchable = `${job.original_filename || ""} ${job.job_id || ""} ${historyStatus(job.status)}`.toLowerCase();
    return (!query || searchable.includes(query)) && (!status || job.status === status);
  });
  jobs = jobs.slice().sort((a, b) => {
    const dayDelta = startOfHistoryDay(b.updated_at) - startOfHistoryDay(a.updated_at);
    if (dayDelta !== 0) {
      return dayDelta;
    }
    if (historyLibrarySortMode === "status") {
      return historyStatus(a.status).localeCompare(historyStatus(b.status), currentLanguage === "en" ? "en-US" : "zh-CN") || (b.updated_at || 0) - (a.updated_at || 0);
    }
    return (b.updated_at || 0) - (a.updated_at || 0);
  });

  if (historyLibraryCount) {
    historyLibraryCount.textContent = `(${jobs.length}/${historyTotal || historyLibraryJobs.length})`;
  }
  historyLibraryList.replaceChildren();
  setHidden(historyLibraryEmpty, jobs.length > 0);
  let lastDateKey = "";
  for (const job of jobs) {
    const dateKey = historyDateKey(job.updated_at);
    if (dateKey !== lastDateKey) {
      historyLibraryList.append(createHistoryLibraryDateHeader(dateKey, jobs.filter((item) => historyDateKey(item.updated_at) === dateKey).length));
      lastDateKey = dateKey;
    }
    historyLibraryList.append(createHistoryLibraryItem(job));
  }
  updateHistoryLibrarySelectionControls();
}

function createHistoryLibraryItem(job) {
  const item = document.createElement("article");
  item.className = "history-library-item";
  item.classList.toggle("selecting", historyLibrarySelectionMode);
  item.classList.toggle("selected", historyLibrarySelectedJobs.has(job.job_id));

  const selectLabel = document.createElement("label");
  selectLabel.className = "history-library-select";
  selectLabel.hidden = !historyLibrarySelectionMode;
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.checked = historyLibrarySelectedJobs.has(job.job_id);
  checkbox.addEventListener("change", () => {
    if (checkbox.checked) {
      historyLibrarySelectedJobs.add(job.job_id);
    } else {
      historyLibrarySelectedJobs.delete(job.job_id);
    }
    renderHistoryLibrary();
  });
  selectLabel.append(checkbox);

  const content = document.createElement("div");
  content.className = "history-library-item-content";

  const title = document.createElement("strong");
  title.textContent = job.original_filename || job.job_id;

  const titleRow = document.createElement("div");
  titleRow.className = "history-library-title-row";

  const id = document.createElement("span");
  id.className = "history-library-id";
  id.textContent = `ID: ${job.job_id}`;

  const statusTag = document.createElement("span");
  statusTag.className = "history-library-tag";
  statusTag.dataset.status = job.status;
  statusTag.textContent = historyStatus(job.status);
  titleRow.append(title, statusTag);

  const meta = document.createElement("div");
  meta.className = "history-library-meta";
  const updated = document.createElement("span");
  updated.textContent = `${t("historyLibrary.updatedAt")}: ${formatFullHistoryTime(job.updated_at) || "-"}`;
  const count = document.createElement("span");
  count.textContent = `${t("historyLibrary.bubbleCount")}: ${job.gdt_dimensions || job.dimensions || 0}`;
  meta.append(updated, count);

  content.append(titleRow, id, meta);

  const actions = document.createElement("div");
  actions.className = "history-library-item-actions";
  const open = document.createElement("button");
  open.type = "button";
  open.className = "pill-button";
  open.disabled = recognitionRunning;
  open.textContent = t("historyLibrary.openDrawing");
  open.addEventListener("click", async () => {
    closeHistoryLibrary();
    await openHistoryJob(job.job_id);
  });
  actions.append(open);

  item.append(selectLabel, content, actions);
  return item;
}

function createHistoryLibraryDateHeader(dateKey, count) {
  const header = document.createElement("div");
  header.className = "history-library-date-header";
  const label = document.createElement("strong");
  label.textContent = dateKey;
  const amount = document.createElement("span");
  amount.textContent = t("historyLibrary.dateCount", { count });
  header.append(label, amount);
  return header;
}

function setHistoryLibrarySelectionMode(enabled) {
  historyLibrarySelectionMode = enabled;
  if (!enabled) {
    historyLibrarySelectedJobs.clear();
  }
  renderHistoryLibrary();
}

function clearHistoryLibrarySelection() {
  historyLibrarySelectedJobs.clear();
  renderHistoryLibrary();
}

function updateHistoryLibrarySelectionControls() {
  const selectedCount = historyLibrarySelectedJobs.size;
  setHidden(historyLibrarySelectDelete, historyLibrarySelectionMode);
  setHidden(historyLibraryCancelSelect, !historyLibrarySelectionMode);
  setHidden(historyLibraryClearSelection, !historyLibrarySelectionMode || selectedCount === 0);
  setHidden(historyLibrarySelectedCount, !historyLibrarySelectionMode);
  setHidden(historyLibraryDeleteSelected, !historyLibrarySelectionMode);
  if (historyLibrarySelectedCount) {
    historyLibrarySelectedCount.textContent = t("historyLibrary.selectedCount", { count: selectedCount });
  }
  if (historyLibraryDeleteSelected) {
    historyLibraryDeleteSelected.disabled = selectedCount === 0;
    historyLibraryDeleteSelected.textContent = t("historyLibrary.deleteSelected", { count: selectedCount });
  }
}

async function deleteSelectedHistoryJobs() {
  const jobIds = [...historyLibrarySelectedJobs];
  if (!jobIds.length) {
    return;
  }
  if (!window.confirm(t("historyLibrary.deleteConfirm", { count: jobIds.length }))) {
    return;
  }
  historyLibraryDeleteSelected.disabled = true;
  try {
    for (const jobId of jobIds) {
      const response = await fetch(`/api/jobs/${jobId}`, { method: "DELETE", headers: _apiHeaders() });
      if (!response.ok && response.status !== 404) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(apiErrorMessage(payload, t("historyLibrary.deleteFailed")));
      }
    }
    if (currentJobId && historyLibrarySelectedJobs.has(currentJobId)) {
      clearCurrentWorkspace();
      setWorkflowState("idle");
    }
    historyLibrarySelectedJobs.clear();
    await refreshHistoryLibrary();
    setHistoryLibrarySelectionMode(false);
    currentStatusKey = null;
    statusText.textContent = t("historyLibrary.deleteDone", { count: jobIds.length });
  } catch (error) {
    currentStatusKey = null;
    statusText.textContent = error.message || t("historyLibrary.deleteFailed");
    updateHistoryLibrarySelectionControls();
  }
}

function historyMeta(job) {
  const parts = [formatHistoryTime(job.updated_at)];
  if (job.gdt_dimensions || job.dimensions) {
    parts.push(t("history.dimensions", { count: job.gdt_dimensions || job.dimensions }));
  } else if (job.message) {
    parts.push(job.message);
  }
  return parts.filter(Boolean).join(" · ");
}

function historyStatus(status) {
  const key = `history.${status}`;
  return t(key) === key ? status : t(key);
}

function formatHistoryTime(timestamp) {
  if (!timestamp) {
    return "";
  }
  const date = new Date(timestamp * 1000);
  return date.toLocaleString(currentLanguage === "en" ? "en-US" : "zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatFullHistoryTime(timestamp) {
  if (!timestamp) {
    return "";
  }
  const date = new Date(timestamp * 1000);
  return date.toLocaleString(currentLanguage === "en" ? "en-US" : "zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function historyDateKey(timestamp) {
  if (!timestamp) {
    return t("historyLibrary.unknownDate");
  }
  const date = new Date(timestamp * 1000);
  const today = new Date();
  const yesterday = new Date();
  yesterday.setDate(today.getDate() - 1);
  if (date.toDateString() === today.toDateString()) {
    return t("historyLibrary.today");
  }
  if (date.toDateString() === yesterday.toDateString()) {
    return t("historyLibrary.yesterday");
  }
  return date.toLocaleDateString(currentLanguage === "en" ? "en-US" : "zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
}

function startOfHistoryDay(timestamp) {
  if (!timestamp) {
    return 0;
  }
  const date = new Date(timestamp * 1000);
  date.setHours(0, 0, 0, 0);
  return date.getTime();
}

async function openHistoryJob(jobId, { initialPage = null, restoreFromUrl = false } = {}) {
  if (recognitionRunning) return;
  try {
    const response = await fetch(`/api/jobs/${jobId}`, { headers: _apiHeaders() });
    let payload = await response.json();
    if (!response.ok) {
      if (restoreFromUrl) {
        syncActiveJobUrl(null);
        return;
      }
      throw new Error(apiErrorMessage(payload, t("errors.jobQueryFailed")));
    }
    if (payload.status === "queued" || payload.status === "running") {
      recognitionRunning = true;
      fileInput.disabled = true;
      currentJobId = jobId;
      syncActiveJobUrl(jobId);
      partialRenderedJobId = null;
      partialRenderedRevision = -1;
      setPartialResultReadOnly(true);
      document.body.classList.add("recognition-active");
      try {
        if (payload.page_artifacts?.length) renderPartialResult(payload);
        payload = await pollJob(jobId);
      } finally {
        recognitionRunning = false;
        fileInput.disabled = false;
        document.body.classList.remove("recognition-active");
        hideProcessing();
        applyManualSelectReadyState();
      }
    }
    if (payload.status === "done") {
      renderResult(payload);
      if (initialPage != null && currentArtifacts.some((artifact) => artifact.page === initialPage)) {
        setActiveDrawingPage(initialPage);
      }
      setWorkflowState("done", payload);
      activeFileName.textContent = payload.original_filename || activeFileName.textContent;
      if (!payload.gdt_dimensions?.length) {
        currentStatusKey = null;
        statusText.textContent = t("processing.noAnnotations");
      } else {
        setStatus("status.done");
      }
    } else if (payload.diagnostics?.is_partial && payload.page_artifacts?.length) {
      renderPartialResult(payload);
      statusText.textContent = payload.message;
      setWorkflowState("failed");
    } else if (restoreFromUrl) {
      syncActiveJobUrl(null);
    } else {
      renderFailedHistoryJob(payload, jobId);
    }
  } catch (error) {
    if (restoreFromUrl) {
      syncActiveJobUrl(null);
      return;
    }
    currentStatusKey = null;
    statusText.textContent = error.message;
  }
}

function renderFailedHistoryJob(payload, fallbackJobId) {
  setPartialResultReadOnly(false);
  currentJobId = payload.job_id || fallbackJobId;
  currentArtifacts = [];
  currentGdtDimensions = [];
  currentGdtCandidates = [];
  currentOcrItems = [];
  bubbleDragState.clear();
  draggingBubbles.clear();
  resetAnnotationHistory();
  previewList.replaceChildren();
  renderGdtTable([]);
  renderCandidateTable([]);
  renderOcrRaw([]);
  if (downloadLink) {
    downloadLink.href = "#";
  }
  activeFileName.textContent = payload.original_filename || t("canvas.noFile");
  setHidden(summaryPanel, true);
  setHidden(idleState, true);
  if (dataPanel) {
    dataPanel.hidden = true;
  }
  setHidden(saveStatus, true);
  document.body.classList.remove("recognition-complete", "show-overlay-controls");
  showFeedbackForCurrentJob();
  currentStatusKey = null;
  statusText.textContent = payload.message || t("errors.jobFailed");
  setWorkflowState("failed");
  applyManualSelectReadyState();
  updateAnnotationHistoryControls();
}

function appendCheckbox(formData, name, selector) {
  formData.append(name, document.querySelector(selector).checked ? "true" : "false");
}

function validateSelectedFile() {
  const file = fileInput.files[0];
  if (!file) {
    setStatus("status.selectFile");
    return false;
  }
  const extension = file.name.includes(".") ? `.${file.name.split(".").pop().toLowerCase()}` : "";
  if (!ALLOWED_UPLOAD_EXTENSIONS.has(extension)) {
    currentStatusKey = null;
    statusText.textContent = t("upload.unsupportedType");
    setWorkflowState("failed");
    feedbackPanelOpen = false;
    syncFeedbackPanelVisibility();
    return false;
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    currentStatusKey = null;
    statusText.textContent = t("upload.tooLarge");
    setWorkflowState("failed");
    feedbackPanelOpen = false;
    syncFeedbackPanelVisibility();
    return false;
  }
  return true;
}

async function pollJob(jobId) {
  while (true) {
    await delay(1500);
    const response = await fetch(`/api/jobs/${jobId}`, { headers: _apiHeaders() });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("errors.jobQueryFailed")));
    }

    const progress = Number.isFinite(payload.progress) ? payload.progress : 0;
    const mappedProgress = Math.min(88, Math.max(35, Math.round(35 + progress * 0.5)));
    const jobMessage = translateJobMessage(payload.message) || t("processing.recognizeDetail");
    if (payload.diagnostics?.is_partial && payload.page_artifacts?.length) {
      renderPartialResult(payload);
    }
    showProcessing("recognize", mappedProgress, t("processing.recognizeTitle"), jobMessage);
    setWorkflowState("recognizing", payload);
    currentStatusKey = null;
    statusText.textContent = `${jobMessage} ${progress}%`;

    if (payload.status === "done") {
      return payload;
    }
    if (payload.status === "failed") {
      throw new Error(translateJobMessage(payload.message) || t("errors.jobFailed"));
    }
  }
}

function delay(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

function emptyDrawingMetadata() {
  return Object.fromEntries(DRAWING_METADATA_FIELDS.map((field) => [field, ""]));
}

function normalizeDrawingMetadata(metadata) {
  const normalized = emptyDrawingMetadata();
  if (!metadata || typeof metadata !== "object" || Array.isArray(metadata)) {
    return normalized;
  }
  for (const field of DRAWING_METADATA_FIELDS) {
    const value = metadata[field];
    normalized[field] = value == null ? "" : String(value).trim().slice(0, 200);
  }
  return normalized;
}

function normalizeMetadataLabelText(value) {
  return String(value || "")
    .trim()
    .toLowerCase()
    .replace(/[：:#]/g, "")
    .replace(/[.。]/g, "")
    .replace(/\s+/g, " ");
}

function isDrawingMetadataLabelText(value) {
  const normalized = normalizeMetadataLabelText(value);
  return (
    Object.values(DRAWING_METADATA_OCR_LABELS).some((labels) =>
      labels.some((label) => normalized === normalizeMetadataLabelText(label))
    ) ||
    DRAWING_METADATA_OCR_NON_VALUE_LABELS.some(
      (label) => normalized === normalizeMetadataLabelText(label)
    )
  );
}

function metadataInlineValue(text, label) {
  const source = String(text || "").trim();
  const escapedLabel = label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\s+/g, "\\s*");
  const match = source.match(new RegExp(`^${escapedLabel}\\.?\\s*(?:[:：#]\\s*)?(.+)$`, "i"));
  if (!match) {
    return "";
  }
  const value = match[1].trim().replace(/^[\s:：#-]+/, "").slice(0, 200);
  return value && !isDrawingMetadataLabelText(value) ? value : "";
}

function metadataBox(item) {
  const bbox = Array.isArray(item?.bbox) ? item.bbox.map(Number) : [];
  if (bbox.length < 4 || !bbox.every(Number.isFinite)) {
    return null;
  }
  const [x1, y1, x2, y2] = bbox;
  return {
    x1: Math.min(x1, x2),
    y1: Math.min(y1, y2),
    x2: Math.max(x1, x2),
    y2: Math.max(y1, y2),
    width: Math.max(1, Math.abs(x2 - x1)),
    height: Math.max(1, Math.abs(y2 - y1)),
    centerX: (x1 + x2) / 2,
    centerY: (y1 + y2) / 2,
  };
}

function metadataNeighborValue(labelItem, ocrItems, field) {
  const labelBox = metadataBox(labelItem);
  if (!labelBox) {
    return "";
  }
  const page = Number(labelItem.page || 1);
  const candidates = ocrItems
    .filter((item) => item !== labelItem && Number(item.page || 1) === page)
    .map((item) => ({ item, box: metadataBox(item), text: String(item.text || "").trim() }))
    .filter(({ box, text }) => box && text && !isDrawingMetadataLabelText(text))
    .map((candidate) => {
      const { box } = candidate;
      const rowDistance = Math.abs(box.centerY - labelBox.centerY);
      const rightGap = box.x1 - labelBox.x2;
      const sameRow = rightGap >= -labelBox.height && rowDistance <= Math.max(labelBox.height, box.height) * 1.2;
      if (sameRow && rightGap <= Math.max(160, labelBox.height * 14)) {
        return { ...candidate, placement: "right", score: Math.max(0, rightGap) + rowDistance * 2 };
      }
      const belowGap = box.y1 - labelBox.y2;
      const aligned = box.x2 >= labelBox.x1 && box.x1 <= labelBox.x2 + labelBox.width;
      if (belowGap >= -labelBox.height * 0.25 && belowGap <= Math.max(100, labelBox.height * 5) && aligned) {
        return {
          ...candidate,
          placement: "below",
          score: 500 + Math.max(0, belowGap) + Math.abs(box.centerX - labelBox.centerX),
        };
      }
      return null;
    })
    .filter(Boolean)
    .sort((left, right) => left.score - right.score);
  const preferred = DRAWING_METADATA_PREFER_BELOW_FIELDS.has(field)
    ? candidates.find((candidate) => candidate.placement === "below")
    : null;
  return (preferred || candidates[0])?.text.slice(0, 200) || "";
}

function isReliableDrawingMetadataOcrItem(item) {
  if (item?.confidence == null) {
    return true;
  }
  const confidence = Number(item.confidence);
  return Number.isFinite(confidence) && confidence >= DRAWING_METADATA_MIN_OCR_CONFIDENCE;
}

function firstPageTitleBlockOcrItems(ocrItems, pageArtifacts) {
  if (!Array.isArray(ocrItems)) {
    return [];
  }
  const firstPageItems = ocrItems.filter(
    (item) => Number(item?.page || 1) === 1 && isReliableDrawingMetadataOcrItem(item)
  );
  const firstPageArtifact = Array.isArray(pageArtifacts)
    ? pageArtifacts.find((artifact) => Number(artifact?.page || 1) === 1)
    : null;
  const fallbackWidth = Math.max(...firstPageItems.map((item) => metadataBox(item)?.x2 || 0), 0);
  const fallbackHeight = Math.max(...firstPageItems.map((item) => metadataBox(item)?.y2 || 0), 0);
  const pageWidth = Number(firstPageArtifact?.width) || fallbackWidth;
  const pageHeight = Number(firstPageArtifact?.height) || fallbackHeight;

  return firstPageItems.filter((item) => {
    if (item.block === "title_block") {
      return true;
    }
    const box = metadataBox(item);
    if (!box || pageWidth <= 0 || pageHeight <= 0) {
      return false;
    }
    return box.centerX >= pageWidth * 0.5 && box.centerY >= pageHeight * 0.52;
  });
}

function extractDrawingMetadataFromOcr(ocrItems, pageArtifacts) {
  const metadata = emptyDrawingMetadata();
  const titleBlockItems = firstPageTitleBlockOcrItems(ocrItems, pageArtifacts);
  if (!titleBlockItems.length) {
    return metadata;
  }
  for (const [field, labels] of Object.entries(DRAWING_METADATA_OCR_LABELS)) {
    for (const item of titleBlockItems) {
      for (const label of labels) {
        const inlineValue = metadataInlineValue(item.text, label);
        if (inlineValue) {
          metadata[field] = inlineValue;
          break;
        }
        if (normalizeMetadataLabelText(item.text) === normalizeMetadataLabelText(label)) {
          const neighborValue = metadataNeighborValue(item, titleBlockItems, field);
          if (neighborValue) {
            metadata[field] = neighborValue;
            break;
          }
        }
      }
      if (metadata[field]) {
        break;
      }
    }
  }
  return metadata;
}

function populateDrawingInfoForm() {
  if (!drawingInfoForm) {
    return;
  }
  for (const field of DRAWING_METADATA_FIELDS) {
    const input = drawingInfoForm.elements.namedItem(field);
    if (input) {
      input.value = currentDrawingMetadata[field] || "";
    }
  }
}

function openDrawingInfoModal() {
  if (!currentJobId || !drawingInfoModal) {
    return;
  }
  populateDrawingInfoForm();
  drawingInfoModal.hidden = false;
  window.requestAnimationFrame(() => drawingInfoForm?.elements.namedItem("drawing_number")?.focus());
}

function closeDrawingInfoModal() {
  if (drawingInfoModal) {
    drawingInfoModal.hidden = true;
  }
}

function saveDrawingInfo(event) {
  event?.preventDefault();
  if (!drawingInfoForm || !currentJobId) {
    return;
  }
  const metadata = emptyDrawingMetadata();
  for (const field of DRAWING_METADATA_FIELDS) {
    metadata[field] = String(drawingInfoForm.elements.namedItem(field)?.value || "").trim().slice(0, 200);
  }
  currentDrawingMetadata = metadata;
  closeDrawingInfoModal();
  scheduleAnnotationStateSave();
}

function setPartialResultReadOnly(readOnly) {
  partialResultReadOnly = readOnly;
  if (dataPanel) dataPanel.inert = readOnly;
  if (canvasFixedControls) canvasFixedControls.inert = readOnly;
  if (canvasToolbar) canvasToolbar.inert = readOnly;
  document.querySelectorAll(".drawing-stage").forEach((stage) => { stage.inert = readOnly; });
  setHidden(document.querySelector("#partial-result-notice"), !readOnly);
  resultPanel?.classList.toggle("partial-result", readOnly);
}

function renderPartialResult(payload) {
  const revision = payload.diagnostics?.partial_revision ?? 0;
  if (partialRenderedJobId === payload.job_id && partialRenderedRevision === revision) return;
  const previousPage = currentPageNumber;
  if (partialRenderedJobId !== payload.job_id || currentArtifacts.length !== payload.page_artifacts.length) {
    renderResult(payload);
    if (currentArtifacts.some((artifact) => artifact.page === previousPage)) setActiveDrawingPage(previousPage);
  } else {
    currentArtifacts = payload.page_artifacts;
    currentGdtDimensions = sortedGdtDimensions(payload.gdt_dimensions || []);
    renderGdtTable(currentGdtDimensions);
    updateAnnotationSummaryCounts();
    requestBubbleRelayout();
  }
  partialRenderedJobId = payload.job_id;
  partialRenderedRevision = revision;
  setPartialResultReadOnly(true);
  setHidden(saveStatus, true);
}

function renderResult(payload) {
  setPartialResultReadOnly(Boolean(payload.diagnostics?.is_partial));
  suppressAnnotationSave = true;
  suppressAnnotationHistory = true;
  resetAnnotationHistory();
  annotationBulkSelectMode = false;
  selectedAnnotationNumbers.clear();
  hiddenCategories.clear();
  bubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
  draftBubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
  hideBulkGageMenu();
  bubbleDragState.clear();
  draggingBubbles.clear();
  revokeProcessingPreviewUrl();
  currentJobId = payload.job_id || null;
  currentOriginalFilename = payload.original_filename || currentOriginalFilename;
  setText("#pages", payload.summary.pages || 0);
  setText("#ocr-items", payload.summary.ocr_items || 0);
  setText("#dimensions", payload.summary.dimensions || 0);
  setText("#tolerances", payload.summary.tolerances || 0);
  setText("#gdt-dimensions", payload.summary.gdt_dimensions || 0);
  setText("#gdt-candidates", payload.summary.gdt_candidates || 0);
  if (downloadLink) {
    downloadLink.href = payload.excel_url || "#";
  }
  currentArtifacts = payload.page_artifacts || [];
  currentPageNumber = currentArtifacts[0]?.page ?? null;
  if (currentJobId) {
    syncActiveJobUrl(currentJobId, currentPageNumber);
  }
  currentGdtDimensions = sortedGdtDimensions(payload.gdt_dimensions || []);
  currentGdtCandidates = payload.gdt_candidates || [];
  currentOcrItems = payload.ocr_items || [];
  currentDrawingMetadata = extractDrawingMetadataFromOcr(currentOcrItems, currentArtifacts);
  const vlmMeta = payload.diagnostics?.title_block_metadata;
  if (vlmMeta && typeof vlmMeta === "object") {
    for (const [k, v] of Object.entries(vlmMeta)) {
      if (v && !currentDrawingMetadata[k]) {
        currentDrawingMetadata[k] = String(v);
      }
    }
  }
  applySavedAnnotationState(payload.annotation_state);
  currentView = "bubble";
  viewOriginalButton.classList.remove("active");
  viewOcrButton.classList.add("active");
  document.body.classList.add("show-overlay-controls");
  renderPreviews(currentArtifacts, currentGdtDimensions);
  renderGdtTable(currentGdtDimensions);
  renderCandidateTable(currentGdtCandidates.filter((item) => currentArtifacts.length <= 1 || item.page === currentPageNumber));
  renderOcrRaw(currentOcrItems.filter((item) => currentArtifacts.length <= 1 || item.page === currentPageNumber));
  setHidden(summaryPanel, false);
  setHidden(idleState, true);
  setHidden(resultPanel, false);
  setHidden(drawingHeader, false);
  syncRawExcelDownloadVisibility();
  setHidden(canvasToolbar, false);
  feedbackPanelOpen = false;
  syncFeedbackPanelVisibility();
  document.body.classList.toggle("recognition-complete", !partialResultReadOnly);
  if (dataPanel) {
    dataPanel.hidden = false;
  }
  setAnnotationSaveStatus("saved");
  applyManualSelectReadyState();
  suppressAnnotationSave = false;
  suppressAnnotationHistory = false;
  updateAnnotationHistoryControls();
  setPartialResultReadOnly(partialResultReadOnly);
}

function applySavedAnnotationState(state) {
  if (!state || typeof state !== "object") {
    return;
  }
  if (Array.isArray(state.gdt_dimensions)) {
    currentGdtDimensions = sortedGdtDimensions(state.gdt_dimensions);
    updateAnnotationSummaryCounts();
  }
  if (Object.prototype.hasOwnProperty.call(state, "drawing_metadata")) {
    currentDrawingMetadata = normalizeDrawingMetadata(state.drawing_metadata);
  }
  if (Array.isArray(state.bubble_sort_rules)) {
    bubbleSortRules = normalizeBubbleSortRules(state.bubble_sort_rules);
  } else {
    bubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
  }
  const positions = state.bubble_positions || {};
  for (const [bubbleNumber, position] of Object.entries(positions)) {
    if (position && Number.isFinite(position.xPercent) && Number.isFinite(position.yPercent)) {
      bubbleDragState.set(Number(bubbleNumber), {
        xPercent: position.xPercent,
        yPercent: position.yPercent,
      });
    }
  }
  if (state.bubble_style === "teardrop" || state.bubble_style === "circle") {
    bubbleStyle = state.bubble_style;
    window.localStorage.setItem("drawingOcrBubbleStyle", bubbleStyle);
    applyBubbleStyle();
  }
  if (Number.isFinite(state.bubble_scale)) {
    bubbleScale = Math.min(BUBBLE_SCALE_MAX, Math.max(BUBBLE_SCALE_MIN, Number(state.bubble_scale)));
    window.localStorage.setItem("drawingOcrBubbleScale", bubbleScale);
    applyBubbleScale();
  }
  if (typeof state.show_bubbles === "boolean") {
    toggleBubbles.checked = state.show_bubbles;
  }
  if (typeof state.show_borders === "boolean") {
    toggleBorders.checked = state.show_borders;
  }
  applyCanvasToggles();
}

function scheduleAnnotationStateSave() {
  if (suppressAnnotationSave || !currentJobId || partialResultReadOnly) {
    return;
  }
  annotationSaveFailed = false;
  setAnnotationSaveStatus("saving");
  if (annotationSaveTimer) {
    window.clearTimeout(annotationSaveTimer);
  }
  annotationSaveTimer = window.setTimeout(saveAnnotationState, 600);
}

async function saveAnnotationState() {
  annotationSaveTimer = null;
  if (!currentJobId || partialResultReadOnly) {
    return;
  }
  if (annotationSaveInFlight) {
    annotationSavePending = true;
    return;
  }
  annotationSaveInFlight = true;
  try {
    const response = await fetch(`/api/jobs/${currentJobId}/annotations`, {
      method: "PUT",
      headers: _apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(currentAnnotationStatePayload()),
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(apiErrorMessage(payload, t("errors.processFailed")));
    }
    annotationSaveFailed = false;
    setAnnotationSaveStatus("saved");
  } catch (error) {
    annotationSaveFailed = true;
    setAnnotationSaveStatus("failed");
    currentStatusKey = null;
    statusText.textContent = error.message;
  } finally {
    annotationSaveInFlight = false;
    if (annotationSavePending) {
      annotationSavePending = false;
      scheduleAnnotationStateSave();
    }
  }
}

async function flushAnnotationStateBeforeExport() {
  if (!currentJobId || partialResultReadOnly) {
    return false;
  }
  if (annotationSaveTimer) {
    window.clearTimeout(annotationSaveTimer);
    annotationSaveTimer = null;
  }
  annotationSavePending = false;
  await saveAnnotationState();
  if (annotationSaveFailed) {
    currentStatusKey = null;
    statusText.textContent = t("canvas.exportSaveFailed");
    return false;
  }
  return true;
}

function saveAnnotationStateOnPageExit() {
  if (partialResultReadOnly || !currentJobId || (!annotationSaveTimer && !annotationSavePending && !annotationSaveFailed)) {
    return false;
  }
  if (annotationSaveTimer) {
    window.clearTimeout(annotationSaveTimer);
    annotationSaveTimer = null;
  }
  annotationSavePending = false;
  const payload = JSON.stringify(currentAnnotationStatePayload());
  const headers = _apiHeaders({ "Content-Type": "application/json" });
  fetch(`/api/jobs/${currentJobId}/annotations`, {
    method: "PUT",
    headers,
    body: payload,
    keepalive: true,
  }).catch(() => {});
  return true;
}

function setAnnotationSaveStatus(state) {
  if (!saveStatus) {
    return;
  }
  saveStatus.hidden = false;
  saveStatus.classList.toggle("saving", state === "saving");
  saveStatus.classList.toggle("failed", state === "failed");
  if (state === "saving") {
    saveStatus.textContent = t("canvas.saving");
  } else if (state === "failed") {
    saveStatus.textContent = t("canvas.saveFailed");
  } else {
    saveStatus.textContent = t("canvas.saved");
  }
}

function refreshAnnotationSaveStatusText() {
  if (!saveStatus || saveStatus.hidden) {
    return;
  }
  if (saveStatus.classList.contains("saving")) {
    saveStatus.textContent = t("canvas.saving");
  } else if (saveStatus.classList.contains("failed")) {
    saveStatus.textContent = t("canvas.saveFailed");
  } else {
    saveStatus.textContent = t("canvas.saved");
  }
}

function currentAnnotationStatePayload() {
  return {
    gdt_dimensions: sortedGdtDimensions(currentGdtDimensions),
    bubble_positions: Object.fromEntries(
      Array.from(bubbleDragState.entries()).map(([bubbleNumber, position]) => [String(bubbleNumber), position])
    ),
    drawing_metadata: { ...currentDrawingMetadata },
    bubble_style: bubbleStyle,
    bubble_scale: bubbleScale,
    bubble_sort_rules: [...bubbleSortRules],
    show_bubbles: toggleBubbles.checked,
    show_borders: toggleBorders.checked,
  };
}

function showFeedbackForCurrentJob() {
  if (!currentJobId || !feedbackOverlay || !resultPanel) {
    return;
  }
  setHidden(resultPanel, false);
  setHidden(drawingHeader, false);
  setHidden(canvasToolbar, false);
  feedbackPanelOpen = true;
  syncFeedbackPanelVisibility();
  setFeedbackStatus("", "");
}

function syncFeedbackPanelVisibility() {
  const hasFeedbackContext = Boolean(currentJobId);
  setHidden(feedbackOpenButton, !hasFeedbackContext);
  setHidden(feedbackOverlay, !hasFeedbackContext || !feedbackPanelOpen);
  feedbackOpenButton?.setAttribute("aria-expanded", String(!feedbackOverlay?.hidden));
}

function openFeedbackPanel() {
  if (!currentJobId) {
    return;
  }
  feedbackPanelOpen = true;
  syncFeedbackPanelVisibility();
  loadFeedbackThreads(currentJobId);
  feedbackMessage?.focus();
}

function closeFeedbackPanel() {
  feedbackPanelOpen = false;
  syncFeedbackPanelVisibility();
  document.getElementById("coss-tools-toggle")?.focus({ preventScroll: true });
}

async function submitFeedback(event) {
  event.preventDefault();
  if (!currentJobId || !feedbackForm) {
    return;
  }
  const formData = new FormData(feedbackForm);
  const rating = formData.get("rating") || "ok";
  const message = (feedbackMessage?.value || "").trim();
  const contact = feedbackContact?.value || "";
  if (rating === "bad" && !message) {
    setFeedbackStatus("error", t("feedback.messageRequired"));
    feedbackMessage?.focus();
    return;
  }
  setFeedbackStatus("sending", t("feedback.sending"));
  if (feedbackSubmit) {
    feedbackSubmit.disabled = true;
  }
  const pendingAttachments = feedbackAttachmentFiles.slice();
  try {
    const response = await fetch(`/api/jobs/${currentJobId}/feedback`, {
      method: "POST",
      headers: _apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ rating, message, contact }),
    });
    if (!response.ok) {
      const errorPayload = await response.json().catch(() => ({}));
      throw new Error(errorPayload.detail || t("feedback.failed"));
    }
    const result = await response.json();
    const feedbackId = result?.feedback?.feedback_id;
    if (feedbackId && pendingAttachments.length) {
      for (const file of pendingAttachments) {
        const attachForm = new FormData();
        attachForm.append("attachment", file, file.name);
        const attachResponse = await fetch(`/api/feedback/${feedbackId}/attachment`, {
          method: "POST",
          headers: _apiHeaders(),
          body: attachForm,
        });
        if (!attachResponse.ok) {
          const errorPayload = await attachResponse.json().catch(() => ({}));
          throw new Error(errorPayload.detail || t("feedback.failed"));
        }
      }
    }
    if (feedbackMessage) {
      feedbackMessage.value = "";
    }
    clearFeedbackAttachments();
    setFeedbackStatus("success", t("feedback.saved"));
    await loadFeedbackThreads(currentJobId);
  } catch (error) {
    setFeedbackStatus("error", error.message || t("feedback.failed"));
  } finally {
    if (feedbackSubmit) {
      feedbackSubmit.disabled = false;
    }
  }
}

function updateFeedbackUnreadBadge(unread) {
  if (!feedbackUnreadBadge) {
    return;
  }
  const count = Math.max(0, Number(unread) || 0);
  feedbackUnreadBadge.textContent = count > 99 ? "99+" : String(count);
  feedbackUnreadBadge.hidden = count === 0;
}

async function refreshFeedbackUnread() {
  if (!currentUser) {
    updateFeedbackUnreadBadge(0);
    return;
  }
  try {
    const response = await fetch("/api/support/feedback/unread", { headers: _apiHeaders() });
    if (!response.ok) {
      return;
    }
    const payload = await response.json();
    updateFeedbackUnreadBadge(payload.unread);
  } catch (_) {
    // The workbench remains usable if unread state cannot be refreshed.
  }
}

function feedbackStatusLabel(status) {
  return t(`feedback.status.${status || "pending"}`);
}

function feedbackMessageElement(body, role, createdAt, labelKey) {
  const article = document.createElement("article");
  article.className = `feedback-thread-message${role === "admin" ? " admin" : ""}`;
  const label = document.createElement("small");
  label.textContent = `${t(labelKey)} · ${formatHistoryTime(createdAt)}`;
  const text = document.createElement("span");
  text.textContent = body || "—";
  article.append(label, text);
  return article;
}

function renderFeedbackThreads(records) {
  if (!feedbackThreads) {
    return;
  }
  feedbackThreads.replaceChildren();
  feedbackThreads.hidden = records.length === 0;
  for (const record of records) {
    const thread = document.createElement("section");
    thread.className = "feedback-thread";
    thread.dataset.feedbackId = String(record.feedback_id);

    const head = document.createElement("div");
    head.className = "feedback-thread-head";
    const status = document.createElement("strong");
    status.className = "feedback-thread-status";
    status.textContent = feedbackStatusLabel(record.status);
    const time = document.createElement("span");
    time.className = "feedback-thread-time";
    time.textContent = formatHistoryTime(record.updated_at || record.created_at);
    head.append(status, time);
    thread.append(head);
    thread.append(feedbackMessageElement(record.message, "user", record.created_at, "feedback.initial"));

    for (const message of record.messages || []) {
      thread.append(
        feedbackMessageElement(
          message.body,
          message.sender_role,
          message.created_at,
          message.sender_role === "admin" ? "feedback.adminReply" : "feedback.userReply",
        ),
      );
    }

    const reply = document.createElement("textarea");
    reply.className = "feedback-thread-reply";
    reply.maxLength = 4000;
    reply.placeholder = t("feedback.replyPlaceholder");
    const actions = document.createElement("div");
    actions.className = "feedback-thread-reply-actions";
    const replyStatus = document.createElement("span");
    replyStatus.className = "feedback-status";
    const send = document.createElement("button");
    send.type = "button";
    send.className = "pill-button";
    send.textContent = t("feedback.reply");
    send.addEventListener("click", async () => {
      const body = reply.value.trim();
      if (!body) {
        reply.focus();
        return;
      }
      send.disabled = true;
      replyStatus.textContent = t("feedback.replySending");
      try {
        const response = await fetch(`/api/support/feedback/${record.feedback_id}/messages`, {
          method: "POST",
          headers: _apiHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({ body }),
        });
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) {
          throw new Error(apiErrorMessage(payload, t("feedback.failed")));
        }
        reply.value = "";
        await loadFeedbackThreads(currentJobId);
        setFeedbackStatus("success", t("feedback.replySaved"));
      } catch (error) {
        replyStatus.textContent = error.message || t("feedback.failed");
      } finally {
        send.disabled = false;
      }
    });
    actions.append(replyStatus, send);
    thread.append(reply, actions);
    feedbackThreads.append(thread);
  }
}

async function loadFeedbackThreads(jobId) {
  if (!currentUser || !jobId || !feedbackThreads) {
    renderFeedbackThreads([]);
    return;
  }
  try {
    const response = await fetch(`/api/support/feedback?job_id=${encodeURIComponent(jobId)}`, {
      headers: _apiHeaders(),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("feedback.failed")));
    }
    let records = payload.feedback || [];
    const unreadRecords = records.filter((record) => record.user_unread);
    if (unreadRecords.length) {
      const refreshed = await Promise.all(
        unreadRecords.map(async (record) => {
          const detailResponse = await fetch(`/api/support/feedback/${record.feedback_id}`, {
            headers: _apiHeaders(),
          });
          if (!detailResponse.ok) {
            return record;
          }
          const detail = await detailResponse.json();
          return detail.feedback || record;
        }),
      );
      const refreshedById = new Map(refreshed.map((record) => [record.feedback_id, record]));
      records = records.map((record) => refreshedById.get(record.feedback_id) || record);
    }
    renderFeedbackThreads(records);
    await refreshFeedbackUnread();
  } catch (_) {
    renderFeedbackThreads([]);
  }
}

async function openFeedbackDeepLink(feedbackId) {
  try {
    const response = await fetch(`/api/support/feedback/${encodeURIComponent(feedbackId)}`, {
      headers: _apiHeaders(),
    });
    if (!response.ok) {
      return;
    }
    const payload = await response.json();
    if (!payload.feedback?.job_id) {
      return;
    }
    await openHistoryJob(payload.feedback.job_id);
    openFeedbackPanel();
    const cleanUrl = new URL(window.location.href);
    cleanUrl.searchParams.delete("feedback");
    window.history.replaceState(null, "", `${cleanUrl.pathname}${cleanUrl.search}${cleanUrl.hash}`);
  } finally {
    refreshFeedbackUnread();
  }
}

function clearFeedbackAttachments() {
  feedbackAttachmentFiles = [];
  if (feedbackAttachmentsInput) {
    feedbackAttachmentsInput.value = "";
  }
  renderFeedbackAttachments();
}

function renderFeedbackAttachments() {
  if (!feedbackAttachmentsList) {
    return;
  }
  feedbackAttachmentsList.replaceChildren();
  if (!feedbackAttachmentFiles.length) {
    feedbackAttachmentsList.hidden = true;
    return;
  }
  feedbackAttachmentsList.hidden = false;
  feedbackAttachmentFiles.forEach((file, index) => {
    const li = document.createElement("li");
    li.className = "feedback-attachment-item";

    const img = document.createElement("img");
    img.alt = file.name;
    const reader = new FileReader();
    reader.onload = (event) => {
      img.src = String(event.target?.result || "");
    };
    reader.readAsDataURL(file);

    const name = document.createElement("span");
    name.className = "feedback-attachment-name";
    name.textContent = file.name;

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "feedback-attachment-remove";
    remove.setAttribute("aria-label", t("feedback.attachmentRemove"));
    remove.title = t("feedback.attachmentRemove");
    remove.textContent = "×";
    remove.addEventListener("click", () => {
      feedbackAttachmentFiles.splice(index, 1);
      renderFeedbackAttachments();
    });

    li.append(img, name, remove);
    feedbackAttachmentsList.append(li);
  });
}

function handleFeedbackAttachmentChange(event) {
  const files = Array.from(event.target?.files || []);
  if (!files.length) {
    return;
  }
  const remaining = FEEDBACK_MAX_ATTACHMENTS - feedbackAttachmentFiles.length;
  if (remaining <= 0) {
    setFeedbackStatus("error", t("feedback.attachmentTooMany"));
    event.target.value = "";
    return;
  }
  const accepted = [];
  let firstError = null;
  for (const file of files) {
    if (accepted.length >= remaining) {
      firstError = firstError || t("feedback.attachmentTooMany");
      break;
    }
    if (!FEEDBACK_ALLOWED_IMAGE_TYPES.includes(file.type)) {
      firstError = firstError || t("feedback.attachmentInvalidType");
      continue;
    }
    if (file.size > FEEDBACK_MAX_ATTACHMENT_BYTES) {
      firstError = firstError || t("feedback.attachmentTooLarge");
      continue;
    }
    accepted.push(file);
  }
  feedbackAttachmentFiles = feedbackAttachmentFiles.concat(accepted);
  if (firstError) {
    setFeedbackStatus("error", firstError);
  } else {
    setFeedbackStatus("", "");
  }
  event.target.value = "";
  renderFeedbackAttachments();
}

function setFeedbackStatus(state, message) {
  if (!feedbackStatus) {
    return;
  }
  feedbackStatus.textContent = message;
  feedbackStatus.classList.toggle("success", state === "success");
  feedbackStatus.classList.toggle("error", state === "error");
}

function cloneAnnotationState() {
  return JSON.parse(JSON.stringify(currentAnnotationStatePayload()));
}

function captureAnnotationHistory() {
  if (suppressAnnotationHistory || !currentJobId) {
    return;
  }
  pushAnnotationHistorySnapshot(cloneAnnotationState());
}

function pushAnnotationHistorySnapshot(snapshot) {
  if (suppressAnnotationHistory || !currentJobId) {
    return;
  }
  annotationUndoStack.push(snapshot);
  if (annotationUndoStack.length > MAX_ANNOTATION_HISTORY) {
    annotationUndoStack.shift();
  }
  annotationRedoStack.length = 0;
  updateAnnotationHistoryControls();
}

function resetAnnotationHistory() {
  annotationUndoStack.length = 0;
  annotationRedoStack.length = 0;
  updateAnnotationHistoryControls();
}

function restoreAnnotationStateSnapshot(state) {
  suppressAnnotationHistory = true;
  currentGdtDimensions = sortedGdtDimensions(state.gdt_dimensions || []);
  selectedBubbleNumber = null;
  if (Array.isArray(state.bubble_sort_rules)) {
    bubbleSortRules = normalizeBubbleSortRules(state.bubble_sort_rules);
  } else {
    bubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
  }
  annotationBulkSelectMode = false;
  selectedAnnotationNumbers.clear();
  hideBulkGageMenu();
  activeAnnotationResizeNumber = null;
  bubbleDragState.clear();
  for (const [bubbleNumber, position] of Object.entries(state.bubble_positions || {})) {
    bubbleDragState.set(Number(bubbleNumber), position);
  }
  if (state.bubble_style === "teardrop" || state.bubble_style === "circle") {
    bubbleStyle = state.bubble_style;
    window.localStorage.setItem("drawingOcrBubbleStyle", bubbleStyle);
    applyBubbleStyle();
  }
  if (Number.isFinite(state.bubble_scale)) {
    bubbleScale = Math.min(BUBBLE_SCALE_MAX, Math.max(BUBBLE_SCALE_MIN, Number(state.bubble_scale)));
    window.localStorage.setItem("drawingOcrBubbleScale", bubbleScale);
    applyBubbleScale();
  }
  if (typeof state.show_bubbles === "boolean") {
    toggleBubbles.checked = state.show_bubbles;
  }
  if (typeof state.show_borders === "boolean") {
    toggleBorders.checked = state.show_borders;
  }
  applyCanvasToggles();
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  suppressAnnotationHistory = false;
  scheduleAnnotationStateSave();
}

function undoAnnotationEdit() {
  if (!annotationUndoStack.length) {
    return;
  }
  annotationRedoStack.push(cloneAnnotationState());
  const snapshot = annotationUndoStack.pop();
  restoreAnnotationStateSnapshot(snapshot);
  updateAnnotationHistoryControls();
}

function redoAnnotationEdit() {
  if (!annotationRedoStack.length) {
    return;
  }
  annotationUndoStack.push(cloneAnnotationState());
  const snapshot = annotationRedoStack.pop();
  restoreAnnotationStateSnapshot(snapshot);
  updateAnnotationHistoryControls();
}

function updateAnnotationHistoryControls() {
  if (undoAnnotationButton) {
    undoAnnotationButton.disabled = annotationUndoStack.length === 0;
    undoAnnotationButton.setAttribute("aria-label", t("canvas.undoAnnotation"));
    undoAnnotationButton.setAttribute("title", t("canvas.undoAnnotation"));
  }
  if (redoAnnotationButton) {
    redoAnnotationButton.disabled = annotationRedoStack.length === 0;
    redoAnnotationButton.setAttribute("aria-label", t("canvas.redoAnnotation"));
    redoAnnotationButton.setAttribute("title", t("canvas.redoAnnotation"));
  }
}

downloadLink?.addEventListener("click", async (event) => {
  if (!currentJobId || !downloadLink.href || downloadLink.getAttribute("href") === "#") {
    return;
  }
  event.preventDefault();
  if (!(await flushAnnotationStateBeforeExport())) {
    return;
  }
  window.location.href = downloadLink.href;
});

annotationSelectModeButton?.addEventListener("click", () => {
  setAnnotationBulkSelectMode(!annotationBulkSelectMode);
});

// Review-queue toggle removed: all annotations now require human review by default.

annotationBubbleSortRuleButton?.addEventListener("click", openBubbleSortModal);
bubbleSortClose?.addEventListener("click", closeBubbleSortModal);
bubbleSortCancel?.addEventListener("click", closeBubbleSortModal);
bubbleSortReset?.addEventListener("click", resetBubbleSortModal);
bubbleSortApply?.addEventListener("click", applyBubbleSortRules);
bubbleSortModal?.addEventListener("click", (event) => {
  if (event.target === bubbleSortModal) {
    closeBubbleSortModal();
  }
});
annotationBulkGageButton?.addEventListener("click", (event) => {
  event.stopPropagation();
  openBulkGageModal();
});
annotationBulkGageApply?.addEventListener("click", applyBulkGage);

bulkGageClose?.addEventListener("click", closeBulkGageModal);
bulkGageCancel?.addEventListener("click", closeBulkGageModal);
bulkGageApply?.addEventListener("click", applyBulkGageFromModal);
bulkGageManage?.addEventListener("click", () => {
  currentStatusKey = null;
  statusText.textContent = t("bulkGage.manage") + " (TODO)";
});
bulkGageEmptyLink?.addEventListener("click", () => {
  bulkGageManage?.click();
});
bulkGageModal?.addEventListener("click", (event) => {
  if (event.target === bulkGageModal) {
    closeBulkGageModal();
  }
});

annotationExportExcelButton?.addEventListener("click", () => {
  if (!currentJobId) {
    return;
  }
  openExportTemplateModal();
});

function exportTemplateFilenameSuffix() {
  const date = new Date();
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  return `${yyyy}${mm}${dd}`;
}

function exportTemplateDrawingStem() {
  const partName = (currentDrawingMetadata?.part_name || "").trim();
  if (partName) return partName;
  const number = (currentDrawingMetadata?.drawing_number || "").trim();
  if (number) return number;
  const original = (currentOriginalFilename || "").trim();
  if (original) return original.replace(/\.[^.]+$/, "");
  return currentJobId || "drawing";
}

function safeExportTemplateStem(stem) {
  const cleaned = String(stem || "")
    .replace(/[\\/:*?"<>|\r\n\t]+/g, "_")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 80);
  return cleaned || (currentJobId || "drawing");
}

function buildExportTemplateFilename(templateKey) {
  const stem = safeExportTemplateStem(exportTemplateDrawingStem());
  const suffix = exportTemplateFilenameSuffix();
  const variant = templateKey === "size_report" ? "尺寸报告" : "标准版";
  return `${stem}_${variant}_${suffix}.xlsx`;
}

function renderExportTemplatePreview() {
  if (!exportTemplatePreview) return;
  const checked = exportTemplateForm?.querySelector('input[name="export_template"]:checked');
  const templateKey = checked?.value || "size_report";
  const filename = buildExportTemplateFilename(templateKey);
  const prefix = t("exportTemplate.preview");
  exportTemplatePreview.replaceChildren();
  const prefixNode = document.createTextNode(prefix);
  const filenameNode = document.createElement("strong");
  filenameNode.textContent = filename;
  exportTemplatePreview.append(prefixNode, filenameNode);
  if (!exportTemplateDrawingStem()) {
    const note = document.createElement("br");
    const noteSpan = document.createElement("span");
    noteSpan.className = "export-template-preview-note";
    noteSpan.textContent = t("exportTemplate.missingFilename");
    exportTemplatePreview.append(note, noteSpan);
  }
}

function showExportTemplateError(message = "", bubbleNumber = null) {
  setHidden(exportTemplateError, !message);
  exportTemplateErrorMessage.textContent = message;

  const canReview = bubbleNumber != null &&
    currentGdtDimensions.some((hit) => String(hit.bubble_number) === String(bubbleNumber));
  exportTemplateReview.hidden = !canReview;
  exportTemplateReview.dataset.bubbleNumber = canReview ? String(bubbleNumber) : "";
  exportTemplateReview.textContent = canReview ? t("exportTemplate.reviewBubble", { number: bubbleNumber }) : "";

  if (message && !exportTemplateModal.hidden) {
    exportTemplateErrorMessage.focus();
  }
}

function openExportTemplateModal() {
  if (!exportTemplateModal || !currentJobId) return;
  showExportTemplateError();
  renderExportTemplatePreview();
  exportTemplateModal.hidden = false;
  window.requestAnimationFrame(() => exportTemplateConfirm?.focus());
}

function closeExportTemplateModal() {
  if (exportTemplateModal) {
    exportTemplateModal.hidden = true;
  }
}

async function confirmExportTemplate() {
  if (!currentJobId || !exportTemplateConfirm || exportTemplateConfirm.disabled) return;
  const jobId = currentJobId;
  const checked = exportTemplateForm?.querySelector('input[name="export_template"]:checked');
  const templateKey = checked?.value || "size_report";
  const embedCrops = Boolean(document.getElementById("export-embed-crops")?.checked);
  const expandQuantity = Boolean(document.getElementById("export-expand-quantity")?.checked);
  exportTemplateConfirm.disabled = true;
  exportTemplateConfirm.textContent = t("exportTemplate.exporting");
  showExportTemplateError();
  try {
    const saved = await flushAnnotationStateBeforeExport();
    if (jobId !== currentJobId || exportTemplateModal.hidden) return;
    if (!saved) {
      showExportTemplateError(t("canvas.exportSaveFailed"));
      return;
    }
    const query = new URLSearchParams({ template: templateKey });
    if (embedCrops) query.set("embed_crops", "true");
    if (expandQuantity) query.set("expand_quantity", "true");
    const response = await fetch(
      `/api/jobs/${jobId}/excel?${query.toString()}`,
      { method: "GET", credentials: "include" },
    );
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      if (jobId !== currentJobId || exportTemplateModal.hidden) return;
      const detail = payload?.detail;
      const blockers = response.status === 409 && detail?.code === "unresolved_red_quality_gate"
        ? detail.unresolved_red
        : null;
      const firstRed = Array.isArray(blockers) ? blockers[0] : null;
      showExportTemplateError(apiErrorMessage(payload, t("exportTemplate.failed")), firstRed?.bubble_number);
      return;
    }
    const blob = await response.blob();
    if (jobId !== currentJobId || exportTemplateModal.hidden) return;
    const downloadName = buildExportTemplateFilename(templateKey);
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = downloadName;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(() => URL.revokeObjectURL(url), 1500);
    closeExportTemplateModal();
  } catch (err) {
    console.error("export template failed", err);
    if (jobId === currentJobId && !exportTemplateModal.hidden) {
      showExportTemplateError(t("exportTemplate.failed"));
    }
  } finally {
    exportTemplateConfirm.disabled = false;
    exportTemplateConfirm.textContent = t("exportTemplate.confirm");
  }
}

exportTemplateClose?.addEventListener("click", closeExportTemplateModal);
exportTemplateCancel?.addEventListener("click", closeExportTemplateModal);
exportTemplateConfirm?.addEventListener("click", confirmExportTemplate);
exportTemplateReview?.addEventListener("click", () => {
  if (openEditModalForBubble(exportTemplateReview.dataset.bubbleNumber)) {
    closeExportTemplateModal();
  }
});
exportTemplateForm?.addEventListener("change", renderExportTemplatePreview);
exportTemplateModal?.addEventListener("click", (event) => {
  if (event.target === exportTemplateModal) {
    closeExportTemplateModal();
  }
});
annotationSelectAllButton?.addEventListener("click", toggleSelectAllAnnotations);
annotationDeleteSelectedButton?.addEventListener("click", deleteSelectedAnnotations);
annotationCancelSelectButton?.addEventListener("click", () => setAnnotationBulkSelectMode(false));
annotationSplitNoteButton?.addEventListener("click", openNoteSplitModal);
annotationMergeNotesButton?.addEventListener("click", mergeSelectedNotes);
noteSplitClose?.addEventListener("click", closeNoteSplitModal);
noteSplitCancel?.addEventListener("click", closeNoteSplitModal);
noteSplitConfirm?.addEventListener("click", confirmNoteSplit);
noteSplitModal?.addEventListener("click", (event) => {
  if (event.target === noteSplitModal) closeNoteSplitModal();
});
// annotationAddStandardButton?.addEventListener("click", startPanelAddAnnotation);
// annotationEditButton?.addEventListener("click", () => startPanelRowAction("edit"));
// annotationDeleteButton?.addEventListener("click", () => startPanelRowAction("delete"));

// Tooltip for quick action buttons
[annotationAddStandardButton, annotationEditButton, annotationDeleteButton].forEach((btn) => {
  if (!btn) return;
  btn.addEventListener("mouseenter", () => {
    const key = btn.dataset.i18nTooltip;
    if (key) {
      annotationTooltip.textContent = t(key).replace(/\\n/g, "\n");
      annotationTooltip.classList.add("visible");
    }
  });
  btn.addEventListener("mouseleave", () => {
    annotationTooltip.classList.remove("visible");
  });
});

function setPendingPanelAnnotationAction(action = null) {
  pendingPanelAnnotationAction = action;
  annotationEditButton?.classList.toggle("active", action === "edit");
  annotationDeleteButton?.classList.toggle("active", action === "delete");
  dataPanel?.classList.toggle("annotation-row-action-pending", Boolean(action));
}

function selectedPanelAnnotationHit() {
  if (selectedAnnotationNumbers.size === 1) {
    const [number] = selectedAnnotationNumbers;
    return currentGdtDimensions.find((hit) => String(hit.bubble_number) === String(number)) || null;
  }
  if (hasSelectedAnnotation()) {
    return currentGdtDimensions.find((hit) => String(hit.bubble_number) === String(selectedBubbleNumber)) || null;
  }
  return null;
}

function startPanelAddAnnotation() {
  setPendingPanelAnnotationAction(null);
  if (!manualAnnotationMode) {
    manualAnnotationToggle?.click();
  }
  currentStatusKey = null;
  statusText.textContent = t("annotation.addStandardTip");
}

function startPanelRowAction(action) {
  const selectedHit = selectedPanelAnnotationHit();
  if (selectedHit) {
    const index = currentGdtDimensions.indexOf(selectedHit);
    if (action === "edit") {
      openEditModal(index, selectedHit);
    } else {
      deleteAnnotation(selectedHit);
    }
    setPendingPanelAnnotationAction(null);
    return;
  }
  if (action === "delete" && selectedAnnotationNumbers.size > 1) {
    deleteSelectedAnnotations();
    setPendingPanelAnnotationAction(null);
    return;
  }
  setPendingPanelAnnotationAction(action);
  currentStatusKey = null;
  statusText.textContent = t(action === "edit" ? "annotation.editTip" : "annotation.deleteTip");
}

document.addEventListener("click", (event) => {
  if (!annotationBulkGageMenu || annotationBulkGageMenu.hidden) {
    return;
  }
  if (annotationBulkGageMenu.contains(event.target) || annotationBulkGageButton?.contains(event.target)) {
    return;
  }
  hideBulkGageMenu();
});

// Category Filter Modal
const annotationLinkConfigButton = document.querySelector("#annotation-link-config");

annotationLinkConfigButton?.addEventListener("click", () => {
  openCategoryFilterModal();
});

categoryFilterClose?.addEventListener("click", closeCategoryFilterModal);
categoryFilterReset?.addEventListener("click", resetCategoryFilterModal);
categoryFilterShowAll?.addEventListener("click", () => setCategoryFilterModalChecks(true));
categoryFilterHideAll?.addEventListener("click", () => setCategoryFilterModalChecks(false));
categoryFilterConfirm?.addEventListener("click", applyCategoryFilterModal);

categoryFilterModal?.addEventListener("click", (event) => {
  if (event.target === categoryFilterModal) {
    closeCategoryFilterModal();
  }
});

saveStatus?.addEventListener("click", () => {
  if (!annotationSaveFailed) {
    return;
  }
  annotationSaveFailed = false;
  setAnnotationSaveStatus("saving");
  saveAnnotationState();
});

function setWorkflowState(state, payload = {}) {
  const counts = payload.summary || {};
  const dimensionCount = counts.gdt_dimensions || counts.dimensions || currentGdtDimensions.length || 0;
  const stepConfig = {
    idle: {
      upload: ["active", ""],
    },
    uploading: {
      upload: ["active", t("processing.uploadDetail")],
    },
    recognizing: {
      upload: ["done", t("workflow.uploadDone")],
      recognize: ["active", t("workflow.ocrRunning")],
    },
    rendering: {
      upload: ["done", t("workflow.uploadDone")],
      recognize: ["done", t("workflow.ocrDone", { count: dimensionCount })],
      bubble: ["active", t("workflow.bubbleRunning")],
    },
    done: {
      upload: ["done", t("workflow.uploadDone")],
      recognize: ["done", t("workflow.ocrDone", { count: dimensionCount })],
      bubble: ["done", t("workflow.bubbleDone", { count: dimensionCount })],
      review: ["active", t("workflow.reviewHint")],
      export: ["pending-accent", t("workflow.exportHint")],
    },
    failed: {
      upload: ["done", t("workflow.uploadDone")],
      recognize: ["active", t("processing.failedTitle")],
    },
  }[state] || {};

  document.querySelectorAll(".workflow-step").forEach((step) => {
    const [status, text] = stepConfig[step.dataset.workflowStep] || ["pending", ""];
    step.classList.remove("done", "active", "pending", "pending-accent");
    step.classList.add(status);
    const label = step.querySelector("[data-step-status]");
    if (label) {
      label.textContent = text;
    }
  });
}

function showProcessing(stepKey, progress, _title, detail, state = null) {
  if (processingHideTimer) window.clearTimeout(processingHideTimer);
  processingHideTimer = null;
  canvasPanel.classList.add("processing-canvas");
  const clampedProgress = Math.max(0, Math.min(100, progress));
  const resolvedState = state || (stepKey === "render" && clampedProgress >= 100 ? "done" : "active");
  currentStatusKey = null;
  statusText.textContent = detail;

  // Mirror the same step / progress onto the in-canvas scanner overlay so the
  // user sees motion over the drawing itself.
  if (canvasScanner) {
    const figure = previewList.querySelector(".drawing-figure");
    if (figure) figure.append(canvasScanner);
    canvasScanner.hidden = !figure;
    canvasScanner.setAttribute("aria-hidden", String(!figure));
    canvasScanner.dataset.stage = stepKey;
    canvasScanner.dataset.state = resolvedState;
    if (scannerStage) {
      if (resolvedState === "error") {
        scannerStage.textContent = t("processing.failedTitle");
      } else if (resolvedState === "done") {
        scannerStage.textContent = t("processing.doneTitle");
      } else {
        scannerStage.textContent = t(`processing.${stepKey}Stage`);
      }
    }
    if (scannerDetail) scannerDetail.textContent = detail;
    if (scannerBarFill) scannerBarFill.style.width = `${clampedProgress}%`;
    if (scannerPercent) scannerPercent.textContent = `${Math.round(clampedProgress)}%`;
  }
}

function hideProcessing() {
  if (processingHideTimer) window.clearTimeout(processingHideTimer);
  processingHideTimer = null;
  canvasPanel.classList.remove("processing-canvas");
  if (canvasScanner) {
    canvasScanner.hidden = true;
    canvasScanner.setAttribute("aria-hidden", "true");
    canvasScanner.removeAttribute("data-stage");
    canvasScanner.removeAttribute("data-state");
    if (scannerBarFill) scannerBarFill.style.width = "0%";
    if (scannerPercent) scannerPercent.textContent = "0%";
  }
}

function revokeProcessingPreviewUrl() {
  if (processingPreviewUrl) {
    URL.revokeObjectURL(processingPreviewUrl);
    processingPreviewUrl = null;
  }
}

function renderProcessingPreview(file) {
  revokeProcessingPreviewUrl();
  previewList.replaceChildren();
  const item = document.createElement("article");
  item.className = "preview-item";

  const title = document.createElement("h2");
  title.textContent = file.name;

  const figure = document.createElement("div");
  figure.className = "drawing-figure";
  figure.style.setProperty("--zoom", zoomLevel);
  figure.style.setProperty("--rotation", `${canvasRotation}deg`);
  bindCanvasInteractions(figure);

  if (file.type.startsWith("image/")) {
    const stage = createDrawingStage(figure);
    processingPreviewUrl = URL.createObjectURL(file);
    const image = document.createElement("img");
    image.src = processingPreviewUrl;
    image.alt = t("preview.uploadAlt");
    image.addEventListener("load", () => {
      figure.style.setProperty("--source-ratio", image.naturalHeight && image.naturalWidth ? image.naturalHeight / image.naturalWidth : 1);
      updateCanvasPanState(figure);
    });
    stage.append(image);
    figure.append(stage);
  } else {
    const placeholder = document.createElement("div");
    placeholder.className = "processing-placeholder";
    placeholder.innerHTML = `<div><strong>${file.name}</strong><span>${t("preview.fileQueued")}</span></div>`;
    figure.append(placeholder);
  }

  item.append(title, figure);
  previewList.append(item);
  figure.append(canvasScanner);
  setHidden(resultPanel, false);
  setHidden(drawingHeader, false);
  setHidden(canvasToolbar, false);
  setHidden(idleState, true);
}

function renderPreviews(artifacts, gdtDimensions) {
  previewList.replaceChildren();
  previewList.classList.toggle("has-page-tabs", artifacts.length > 1);
  if (artifacts.length > 1) {
    const tabs = document.createElement("nav");
    tabs.className = "workbench-page-tabs";
    tabs.setAttribute("aria-label", t("pdfPages.title"));
    for (const artifact of artifacts) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "workbench-page-tab";
      button.classList.toggle("active", artifact.page === currentPageNumber);
      const thumbnail = document.createElement("img");
      thumbnail.src = artifact.original_image_url;
      thumbnail.alt = "";
      const label = document.createElement("span");
      label.textContent = t("pdfPages.page", { page: artifact.page });
      button.append(thumbnail, label);
      button.addEventListener("click", () => setActiveDrawingPage(artifact.page));
      tabs.append(button);
    }
    previewList.append(tabs);
  }
  const activeArtifact = artifacts.find((artifact) => artifact.page === currentPageNumber) || artifacts[0];
  for (const artifact of activeArtifact ? [activeArtifact] : []) {
    const item = document.createElement("article");
    item.className = "preview-item";
    item.dataset.page = String(artifact.page);

    const figureShell = document.createElement("div");
    figureShell.className = "drawing-figure-shell";

    const title = document.createElement("h2");
    title.textContent = pageTitle(artifact);

    const figure = document.createElement("div");
    figure.className = "drawing-figure";
    figure.style.setProperty("--source-width", artifact.width || 1);
    figure.style.setProperty("--source-height", artifact.height || 1);
    figure.style.setProperty("--source-ratio", artifact.height && artifact.width ? artifact.height / artifact.width : 1);
    figure.style.setProperty("--zoom", zoomLevel);
    figure.style.setProperty("--rotation", `${canvasRotation}deg`);
    bindCanvasInteractions(figure);

    const stage = createDrawingStage(figure);
    const image = document.createElement("img");
    image.src = artifact.original_image_url;
    image.alt = t("preview.pageAlt", { page: artifact.page });
    image.addEventListener("load", () => {
      updateCanvasPanState(figure);
      if (currentView === "bubble") {
        placeBubbles(stage, image, artifact, currentGdtDimensions);
      }
    });
    stage.append(image);
    figure.append(stage);
    figureShell.append(figure);
    if (recognitionRunning) figure.append(canvasScanner);
    mountCanvasOverlayControls(figureShell);

    const link = document.createElement("a");
    link.href = artifact.ocr_image_url;
    link.textContent = artifact.preprocessed ? t("preview.viewOcrInput") : t("preview.viewOriginal");
    link.target = "_blank";
    link.rel = "noreferrer";

    const diagnostics = renderArtifactDiagnostics(artifact);
    item.append(title, figureShell, diagnostics, link);
    previewList.append(item);
  }
  applyCanvasToggles();
}

function mountCanvasOverlayControls(figure) {
  if (canvasFixedControls) figure.append(canvasFixedControls);
}

function setActiveDrawingPage(pageNumber) {
  if (pageNumber === currentPageNumber || !currentArtifacts.some((artifact) => artifact.page === pageNumber)) return;
  currentPageNumber = pageNumber;
  if (currentJobId) {
    syncActiveJobUrl(currentJobId, currentPageNumber);
  }
  selectedBubbleNumber = null;
  selectedAnnotationNumbers.clear();
  hideContextMenu();
  hideRowTooltip();
  renderPreviews(currentArtifacts, currentGdtDimensions);
  renderGdtTable(currentGdtDimensions);
  renderCandidateTable(currentGdtCandidates.filter((item) => item.page === currentPageNumber));
  renderOcrRaw(currentOcrItems.filter((item) => item.page === currentPageNumber));
}

function renderArtifactDiagnostics(artifact) {
  const details = document.createElement("div");
  details.className = "preview-diagnostics";
  const tags = artifactDiagnosticTags(artifact);
  details.hidden = tags.length === 0;
  for (const tag of tags) {
    const item = document.createElement("span");
    item.textContent = tag;
    details.append(item);
  }
  return details;
}

function artifactDiagnosticTags(artifact) {
  const tags = [];
  const requested = Number(artifact.requested_scale || 1);
  const effective = Number(artifact.effective_scale || 1);
  if (artifact.processing_mode === "fast") {
    tags.push(t("diagnostics.fastMode"));
  }
  if (artifact.ocr_strategy === "tiled") {
    tags.push(t("diagnostics.tiledOcr", { count: artifact.tile_count || 0 }));
  }
  if (artifact.from_cache) {
    tags.push(t("diagnostics.cache"));
  }
  if (requested > effective + 0.01) {
    tags.push(t("diagnostics.scaleAdjusted", { requested: formatScale(requested), effective: formatScale(effective) }));
  } else if (effective > 1.01) {
    tags.push(t("diagnostics.effectiveScale", { scale: formatScale(effective) }));
  }
  if (artifact.source_pixels) {
    tags.push(t("diagnostics.pixelCount", { count: Math.round(artifact.source_pixels / 10000) }));
  }
  for (const notice of artifact.notices || []) {
    tags.push(notice);
  }
  return tags;
}

function formatDiagnosticsSummary(payload) {
  const pages = payload.page_artifacts || [];
  const tags = [];
  if (pages.some((artifact) => artifact.processing_mode === "fast")) {
    tags.push(t("diagnostics.fastMode"));
  }
  const tiled = pages.find((artifact) => artifact.ocr_strategy === "tiled");
  if (tiled) {
    tags.push(t("diagnostics.tiledOcr", { count: tiled.tile_count || 0 }));
  }
  if (pages.some((artifact) => artifact.from_cache)) {
    tags.push(t("diagnostics.cache"));
  }
  const adjusted = pages.find((artifact) => Number(artifact.requested_scale || 1) > Number(artifact.effective_scale || 1) + 0.01);
  if (adjusted) {
    tags.push(t("diagnostics.scaleAdjusted", {
      requested: formatScale(adjusted.requested_scale || 1),
      effective: formatScale(adjusted.effective_scale || 1),
    }));
  }
  return tags.length ? `${t("status.done")} · ${tags.join(" · ")}` : "";
}

function formatScale(value) {
  const number = Number(value) || 1;
  return Number.isInteger(number) ? String(number) : number.toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
}

function createDrawingStage(figure) {
  const stage = document.createElement("div");
  stage.className = "drawing-stage";
  stage.inert = partialResultReadOnly;
  stage.style.setProperty("--zoom", zoomLevel);
  stage.style.setProperty("--rotation", `${canvasRotation}deg`);
  stage.style.setProperty("--pan-x", "0px");
  stage.style.setProperty("--pan-y", "0px");
  return stage;
}

function medianNumber(values) {
  if (!values.length) return null;
  const ordered = [...values].sort((first, second) => first - second);
  const middle = Math.floor(ordered.length / 2);
  return ordered.length % 2 === 0
    ? (ordered[middle - 1] + ordered[middle]) / 2
    : ordered[middle];
}

function annotationTextDisplayHeight(hit, scaleX, scaleY) {
  if (!Array.isArray(hit?.bbox) || hit.bbox.length !== 4) return null;
  const width = Math.abs(Number(hit.bbox[2]) - Number(hit.bbox[0])) * scaleX;
  const height = Math.abs(Number(hit.bbox[3]) - Number(hit.bbox[1])) * scaleY;
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) return null;
  const angle = ((Math.abs(Number(hit.angle) || 0) % 180) + 180) % 180;
  const isVertical = (angle > 45 && angle < 135) || height > width * 1.8;
  return isVertical ? width : height;
}

function annotationTextDisplayHeights(hit, scaleX, scaleY) {
  const lines = getAnnotationProperty(hit, "ocr_lines", []);
  if (Array.isArray(lines) && lines.length) {
    const lineHeights = lines
      .map((line) => annotationTextDisplayHeight(line, scaleX, scaleY))
      .filter((height) => Number.isFinite(height));
    if (lineHeights.length) return lineHeights;
  }
  return isNoteAnnotation(hit) ? [] : [annotationTextDisplayHeight(hit, scaleX, scaleY)].filter(Number.isFinite);
}

function automaticBubbleBaseSize(hits, scaleX, scaleY) {
  const textHeights = hits
    .flatMap((hit) => annotationTextDisplayHeights(hit, scaleX, scaleY))
    .filter((height) => height >= 3 && height <= 40);
  const typicalTextHeight = medianNumber(textHeights);
  if (typicalTextHeight === null) return 48;
  return Math.min(
    AUTO_BUBBLE_SIZE_MAX,
    Math.max(AUTO_BUBBLE_SIZE_MIN, typicalTextHeight * AUTO_BUBBLE_TEXT_RATIO),
  );
}

function currentDisplayBubbleSize(hits, scaleX, scaleY) {
  return automaticBubbleBaseSize(hits, scaleX, scaleY) * bubbleScale * zoomLevel;
}

function placeBubbles(stage, image, artifact, gdtDimensions) {
  stage.querySelectorAll(".bubble-callout").forEach((bubble) => bubble.remove());
  stage.querySelectorAll(".bubble-leader-svg").forEach((svg) => svg.remove());
  stage.querySelectorAll(".dimension-highlight").forEach((highlight) => highlight.remove());
  const existingCanvas = stage.querySelector(".highlight-canvas");
  if (existingCanvas) existingCanvas.remove();
  const existingDiagnosticCanvas = stage.querySelector(".diagnostic-canvas");
  if (existingDiagnosticCanvas) existingDiagnosticCanvas.remove();
  const width = artifact.width || image.naturalWidth || 1;
  const height = artifact.height || image.naturalHeight || 1;
  const displayWidth = image.clientWidth || image.naturalWidth || 1;
  const displayHeight = image.clientHeight || image.naturalHeight || 1;
  const scaleX = displayWidth / width;
  const scaleY = displayHeight / height;
  const hits = gdtDimensions.filter((hit) => hit.page === artifact.page && hit.bbox?.length === 4);
  const displayBubbleSize = currentDisplayBubbleSize(hits, scaleX, scaleY);
  const targetInflate = Math.max(4, displayBubbleSize * 0.16);
  const targetRects = hits.map((hit) => sourceBboxToDisplayRect(hit.bbox, scaleX, scaleY, targetInflate));
  const placedRects = [];

  const diagnosticCanvas = document.createElement("canvas");
  diagnosticCanvas.className = "diagnostic-canvas";
  diagnosticCanvas.width = displayWidth;
  diagnosticCanvas.height = displayHeight;
  stage.appendChild(diagnosticCanvas);
  drawDiagnosticCanvas(diagnosticCanvas, artifact.diagnostic_regions || {}, scaleX, scaleY);

  // Create canvas overlay for rotated highlight rectangles
  const canvas = document.createElement("canvas");
  canvas.className = "highlight-canvas";
  canvas.style.position = "absolute";
  canvas.style.left = "0";
  canvas.style.top = "0";
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  canvas.style.pointerEvents = "auto";
  canvas.style.zIndex = "2";
  canvas.width = displayWidth;
  canvas.height = displayHeight;
  stage.appendChild(canvas);
  drawHighlightCanvas(canvas, hits, scaleX, scaleY);

  // Canvas event handling for rotated highlights
  let highlightClickTimer = null;
  let lastHighlightPointerDownAt = 0;
  let skipHighlightClick = false;
  let hoveredHighlightNumber = null;

  const handleCanvasMouseMove = (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    if (activeAnnotationResizeNumber !== null) {
      const activeHit = hits.find((hit) => String(hit.bubble_number) === String(activeAnnotationResizeNumber));
      if (activeHit) {
        const activeRect = highlightRectForHit(activeHit, scaleX, scaleY);
        const activeAngle = activeHit.angle || 0;
        if (findRotationHandleAtPoint(x, y, activeRect, activeAngle, 16)) {
          canvas.style.cursor = "grab";
          scheduleActionTooltip(e.clientX, e.clientY, t("tooltip.rotateActions"));
          return;
        }
        const handleDir = findHandleAtPoint(x, y, activeRect, activeAngle, 14);
        if (handleDir) {
          canvas.style.cursor = resizeCursorForHandle(handleDir);
          scheduleActionTooltip(e.clientX, e.clientY, t("tooltip.resizeActions"));
          return;
        }
      }
    }
    const hit = findHitAtPoint(x, y, hits, scaleX, scaleY);
    const activeHitHovered = hit && String(hit.bubble_number) === String(activeAnnotationResizeNumber);
    canvas.style.cursor = activeHitHovered ? "move" : hit ? "pointer" : (manualAnnotationMode || e.shiftKey ? "crosshair" : "grab");
    if (hit && String(hoveredHighlightNumber) !== String(hit.bubble_number)) {
      if (hoveredHighlightNumber !== null) {
        clearBubbleHoverHighlight(hoveredHighlightNumber);
      }
      hoveredHighlightNumber = hit.bubble_number;
      previewBubbleHoverHighlight(hit.bubble_number);
      scheduleActionTooltip(
        e.clientX,
        e.clientY,
        t(activeHitHovered ? "tooltip.moveActions" : "tooltip.annotationActions")
      );
    } else if (hit) {
      positionActionTooltip(e.clientX, e.clientY);
    } else if (!hit) {
      if (hoveredHighlightNumber !== null) {
        clearBubbleHoverHighlight(hoveredHighlightNumber);
      }
      hoveredHighlightNumber = null;
      cancelActionTooltip();
    }
  };

  canvas.addEventListener("mouseleave", () => {
    if (hoveredHighlightNumber !== null) {
      clearBubbleHoverHighlight(hoveredHighlightNumber);
    }
    hoveredHighlightNumber = null;
    canvas.style.cursor = "grab";
    cancelActionTooltip();
  });

  canvas.addEventListener("mousemove", handleCanvasMouseMove);

  canvas.addEventListener("pointerdown", (e) => {
    cancelActionTooltip();
    if (e.button !== 0) return;
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    // Check if clicking on a resize handle of the active annotation
    if (activeAnnotationResizeNumber !== null) {
      const activeHit = hits.find((h) => String(h.bubble_number) === String(activeAnnotationResizeNumber));
      if (activeHit) {
        const activeRect = highlightRectForHit(activeHit, scaleX, scaleY);
        const activeAngle = activeHit.angle || 0;
        if (findRotationHandleAtPoint(x, y, activeRect, activeAngle, 16)) {
          e.preventDefault();
          e.stopPropagation();
          startCanvasAnnotationRotateDrag(e, activeHit, scaleX, scaleY, hits);
          return;
        }
        const handleDir = findHandleAtPoint(x, y, activeRect, activeAngle, 14);
        if (handleDir) {
          e.preventDefault();
          e.stopPropagation();
          // Start resize drag for canvas-rendered highlight
          startCanvasAnnotationResizeDrag(e, activeHit, handleDir, scaleX, scaleY, displayWidth, displayHeight, hits);
          return;
        }
      }
    }

    const hit = findHitAtPoint(x, y, hits, scaleX, scaleY);
    if (!hit) return;
    e.stopPropagation();
    if (String(hit.bubble_number) === String(activeAnnotationResizeNumber)) {
      e.preventDefault();
      startCanvasAnnotationMoveDrag(e, hit, scaleX, scaleY, displayWidth, displayHeight, hits);
      return;
    }
    const now = Date.now();
    if (now - lastHighlightPointerDownAt <= 500) {
      e.preventDefault();
      e.stopPropagation();
      skipHighlightClick = true;
      if (highlightClickTimer) {
        window.clearTimeout(highlightClickTimer);
        highlightClickTimer = null;
      }
      startAnnotationBoxResize(hit.bubble_number);
    }
    lastHighlightPointerDownAt = now;
  });

  canvas.addEventListener("click", (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const hit = findHitAtPoint(x, y, hits, scaleX, scaleY);
    if (!hit) return;
    e.preventDefault();
    e.stopPropagation();
    if (skipHighlightClick) {
      skipHighlightClick = false;
      return;
    }
    if (e.detail >= 2) {
      if (highlightClickTimer) {
        window.clearTimeout(highlightClickTimer);
        highlightClickTimer = null;
      }
      startAnnotationBoxResize(hit.bubble_number);
      return;
    }
    if (highlightClickTimer) {
      window.clearTimeout(highlightClickTimer);
    }
    highlightClickTimer = window.setTimeout(() => {
      highlightClickTimer = null;
      selectBubbleFromRow(hit.bubble_number);
    }, 500);
  });

  canvas.addEventListener("dblclick", (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const hit = findHitAtPoint(x, y, hits, scaleX, scaleY);
    if (!hit) return;
    e.preventDefault();
    e.stopPropagation();
    if (highlightClickTimer) {
      window.clearTimeout(highlightClickTimer);
      highlightClickTimer = null;
    }
    startAnnotationBoxResize(hit.bubble_number);
  });

  canvas.addEventListener("contextmenu", (e) => {
    cancelActionTooltip();
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const hit = findHitAtPoint(x, y, hits, scaleX, scaleY);
    if (!hit) return;
    e.preventDefault();
    e.stopPropagation();
    showContextMenu(e.clientX, e.clientY, hit.bubble_number, "annotation");
  });

  for (const hit of hits) {
    const target = sourceBboxToDisplayRect(hit.bbox, scaleX, scaleY, targetInflate);

    const targetCenter = {
      x: ((hit.bbox[0] + hit.bbox[2]) / 2) * scaleX,
      y: ((hit.bbox[1] + hit.bbox[3]) / 2) * scaleY,
    };
    const placement = chooseBubblePlacement(targetCenter, displayWidth, displayHeight, targetRects, placedRects, displayBubbleSize);
    placedRects.push(placement.rect);

    const callout = document.createElement("span");
    callout.className = `bubble-callout${bubbleStyle === "circle" ? " bubble-style-circle" : ""}`;
    callout.dataset.bubbleNumber = String(hit.bubble_number);
    callout.title = `${hit.bubble_number}. ${hit.text}`;
    const storedPos = bubbleDragState.get(hit.bubble_number);
    // Convert stored percentage to pixel position based on current display dimensions
    // storedPos can be either {x, y} (legacy pixel format) or {xPercent, yPercent} (percentage format)
    const getStoredPixelPos = () => {
      if (!storedPos) return null;
      if (storedPos.xPercent !== undefined) {
        return { x: storedPos.xPercent * displayWidth, y: storedPos.yPercent * displayHeight };
      }
      return storedPos; // Legacy pixel format
    };
    const storedPixelPos = getStoredPixelPos();
    if (bubbleStyle === "circle") {
      // Circular style: bubble centered at placement.center
      const bx = storedPixelPos ? storedPixelPos.x : placement.center.x;
      const by = storedPixelPos ? storedPixelPos.y : placement.center.y;
      const bubbleSize = displayBubbleSize;
      callout.style.width = `${bubbleSize}px`;
      callout.style.height = `${bubbleSize}px`;
      callout.style.left = `${bx - bubbleSize / 2}px`;
      callout.style.top = `${by - bubbleSize / 2}px`;

      // Leader line SVG connecting the bubble edge to the annotation-box center.
      const lineSvg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      lineSvg.classList.add("bubble-leader-svg");
      lineSvg.style.position = "absolute";
      lineSvg.style.left = "0";
      lineSvg.style.top = "0";
      lineSvg.style.width = "100%";
      lineSvg.style.height = "100%";
      lineSvg.style.overflow = "visible";
      lineSvg.style.pointerEvents = "none";
      lineSvg.style.zIndex = "2";

      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      const bubbleEdgePt = lineCircleIntersection(bx, by, targetCenter.x, targetCenter.y, bubbleSize / 3);
      line.setAttribute("x1", `${bubbleEdgePt.x}`);
      line.setAttribute("y1", `${bubbleEdgePt.y}`);
      line.setAttribute("x2", `${targetCenter.x}`);
      line.setAttribute("y2", `${targetCenter.y}`);
      line.setAttribute("stroke", "#d92727");
      line.setAttribute("stroke-width", "1.8");
      line.setAttribute("stroke-dasharray", "4,3");
      line.setAttribute("opacity", "0.85");
      lineSvg.appendChild(line);
      stage.appendChild(lineSvg);

      // Store reference on callout so drag handler can update just this one
      callout._leaderSvg = lineSvg;
      callout._leaderTargetX = targetCenter.x;
      callout._leaderTargetY = targetCenter.y;

      const pin = createBubblePin(hit.bubble_number, 0, "circle");
      callout.appendChild(pin);
    } else {
      // Teardrop style: positioned at placement.rect (top-left of bubble)
      // storedPixelPos stores center position, so we subtract half the bubble size
      const bubbleSize = displayBubbleSize;
      const bubbleLeft = storedPixelPos ? storedPixelPos.x - bubbleSize / 2 : placement.rect.x;
      const bubbleTop = storedPixelPos ? storedPixelPos.y - bubbleSize / 2 : placement.rect.y;
      const bubbleCenter = {
        x: bubbleLeft + bubbleSize / 2,
        y: bubbleTop + bubbleSize / 2,
      };
      callout.style.width = `${bubbleSize}px`;
      callout.style.height = `${bubbleSize}px`;
      callout.style.left = `${bubbleLeft}px`;
      callout.style.top = `${bubbleTop}px`;
      callout._teardropTargetX = targetCenter.x;
      callout._teardropTargetY = targetCenter.y;
      const pin = createBubblePin(hit.bubble_number, angleToTarget(bubbleCenter, targetCenter), "teardrop");
      callout.appendChild(pin);
    }

    callout.addEventListener("mouseenter", (event) => {
      previewBubbleHoverHighlight(hit.bubble_number);
      scheduleActionTooltip(event.clientX, event.clientY, t("tooltip.bubbleActions"));
    });
    callout.addEventListener("mousemove", (event) => {
      positionActionTooltip(event.clientX, event.clientY);
    });
    callout.addEventListener("mouseleave", () => {
      clearBubbleHoverHighlight(hit.bubble_number);
      cancelActionTooltip();
    });
    callout.addEventListener("click", (event) => {
      cancelActionTooltip();
      event.preventDefault();
      event.stopPropagation();
      selectBubbleFromRow(hit.bubble_number);
    });
    callout.addEventListener("dblclick", (event) => {
      cancelActionTooltip();
      event.preventDefault();
      event.stopPropagation();
      openEditModalForBubble(hit.bubble_number);
    });

    // Right-click context menu
    callout.addEventListener("contextmenu", (e) => {
      cancelActionTooltip();
      e.preventDefault();
      e.stopPropagation();
      showContextMenu(e.clientX, e.clientY, hit.bubble_number, "bubble");
    });

    // Drag-to-move bubble
    callout.addEventListener("pointerdown", (event) => {
      cancelActionTooltip();
      if (event.button !== 0) return;
      event.preventDefault();
      event.stopPropagation();

      const startX = event.clientX;
      const startY = event.clientY;
      const startLeft = callout.offsetLeft;
      const startTop = callout.offsetTop;
      let dragStarted = false;


      const onMove = (moveEvent) => {
        const dx = moveEvent.clientX - startX;
        const dy = moveEvent.clientY - startY;
        if (!dragStarted && Math.hypot(dx, dy) < 4) {
          return;
        }
        if (!dragStarted) {
          dragStarted = true;
          captureAnnotationHistory();
          callout.classList.add("is-dragging");
          draggingBubbles.add(hit.bubble_number);
        }
        const bubbleSize = displayBubbleSize;
        callout.style.left = `${startLeft + dx}px`;
        callout.style.top = `${startTop + dy}px`;
        // Update leader line in circular mode - only move bubble end, keep dimension end fixed
        if (bubbleStyle === "circle" && callout._leaderSvg) {
          const bx = startLeft + dx + bubbleSize / 2;
          const by = startTop + dy + bubbleSize / 2;
          const line = callout._leaderSvg.querySelector("line");
          const bubbleEdgePt = lineCircleIntersection(bx, by, callout._leaderTargetX, callout._leaderTargetY, bubbleSize / 3);
          line.setAttribute("x1", `${bubbleEdgePt.x}`);
          line.setAttribute("y1", `${bubbleEdgePt.y}`);
          line.setAttribute("x2", `${callout._leaderTargetX}`);
          line.setAttribute("y2", `${callout._leaderTargetY}`);
        } else if (bubbleStyle === "teardrop") {
          updateTeardropPointerAngle(
            callout,
            startLeft + dx + bubbleSize / 2,
            startTop + dy + bubbleSize / 2
          );
        }
      };

      const onUp = () => {
        callout.classList.remove("is-dragging");
        draggingBubbles.delete(hit.bubble_number);
        if (!dragStarted) {
          callout.removeEventListener("pointermove", onMove);
          callout.removeEventListener("pointerup", onUp);
          callout.removeEventListener("pointercancel", onUp);
          return;
        }
        const bubbleSize = displayBubbleSize;
        const cx = callout.offsetLeft + bubbleSize / 2;
        const cy = callout.offsetTop + bubbleSize / 2;
        // Store as percentage of stage dimensions so position scales with zoom
        const stageWidth = stage.clientWidth || 1;
        const stageHeight = stage.clientHeight || 1;
        bubbleDragState.set(hit.bubble_number, {
          xPercent: cx / stageWidth,
          yPercent: cy / stageHeight,
        });
        scheduleAnnotationStateSave();
        callout.removeEventListener("pointermove", onMove);
        callout.removeEventListener("pointerup", onUp);
        callout.removeEventListener("pointercancel", onUp);
      };

      callout.addEventListener("pointermove", onMove);
      callout.addEventListener("pointerup", onUp);
      callout.addEventListener("pointercancel", onUp);
    });

    stage.appendChild(callout);
  }
}

function highlightRectForHit(hit, scaleX, scaleY) {
  return sourceBboxToDisplayRect(hit.bbox, scaleX, scaleY, 0);
}

function drawHighlightCanvas(canvas, hits, scaleX, scaleY) {
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    return;
  }
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (const hit of hits) {
    ctx.save();
    ctx.fillStyle = "rgba(67, 224, 137, 0.14)";
    ctx.strokeStyle = "#00a86d";
    ctx.lineWidth = 2;
    drawHitOutline(ctx, hit, scaleX, scaleY);
    ctx.restore();
  }
  if (activeAnnotationResizeNumber === null) {
    return;
  }
  const activeHit = hits.find((hit) => String(hit.bubble_number) === String(activeAnnotationResizeNumber));
  if (!activeHit) {
    return;
  }
  const activeRect = highlightRectForHit(activeHit, scaleX, scaleY);
  const activeAngle = activeHit.angle || 0;
  ctx.save();
  ctx.fillStyle = "rgba(47, 124, 255, 0.10)";
  ctx.strokeStyle = "#0066cc";
  ctx.lineWidth = 2;
  ctx.setLineDash([5, 3]);
  drawHitOutline(ctx, activeHit, scaleX, scaleY);
  ctx.restore();
  drawResizedHandles(ctx, activeRect, activeAngle, 10);
}

function drawDiagnosticCanvas(canvas, layers, scaleX, scaleY) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const styles = {
    detector: { color: "#5AA7FF", dash: [8, 5] },
    success: { color: "#00A86D", dash: [] },
    failed: { color: "#E1B34F", dash: [] },
    local_candidates: { color: "#8B5CF6", dash: [8, 5] },
  };
  // Draw outcome borders wider, then place the detector dashes on top so both
  // stages remain visible when their polygons are identical.
  for (const layerName of ["local_candidates", "success", "failed", "detector"]) {
    const style = styles[layerName];
    for (const region of layers[layerName] || []) {
      const polygon = Array.isArray(region.polygon) && region.polygon.length === 4
        ? region.polygon
        : bboxPolygon(region.bbox);
      if (!polygon.length) continue;
      ctx.save();
      ctx.strokeStyle = style.color;
      ctx.lineWidth = ["success", "failed"].includes(layerName) ? 4 : 2;
      ctx.setLineDash(style.dash);
      ctx.beginPath();
      polygon.forEach((point, index) => {
        const x = Number(point[0]) * scaleX;
        const y = Number(point[1]) * scaleY;
        if (index === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.stroke();
      ctx.restore();
    }
  }
}

function bboxPolygon(bbox) {
  if (!Array.isArray(bbox) || bbox.length !== 4) return [];
  const [left, top, right, bottom] = bbox.map(Number);
  return [[left, top], [right, top], [right, bottom], [left, bottom]];
}

function hitPolygon(hit) {
  const polygon = getAnnotationProperty(hit, "polygon", []);
  return Array.isArray(polygon) && polygon.length === 4
    && polygon.every((point) => Array.isArray(point) && point.length >= 2)
    ? polygon
    : [];
}

function highlightOutlineForHit(hit, scaleX, scaleY) {
  const polygon = hitPolygon(hit);
  if (polygon.length) {
    return polygon.map(([x, y]) => ({ x: Number(x) * scaleX, y: Number(y) * scaleY }));
  }
  const { x, y, width, height } = highlightRectForHit(hit, scaleX, scaleY);
  const cx = x + width / 2;
  const cy = y + height / 2;
  const angle = hit.angle || 0;
  return bboxPolygon([x, y, x + width, y + height])
    .map(([cornerX, cornerY]) => rotatePoint({ x: cornerX, y: cornerY }, cx, cy, angle));
}

function drawHitOutline(ctx, hit, scaleX, scaleY) {
  const [first, ...rest] = highlightOutlineForHit(hit, scaleX, scaleY);
  ctx.beginPath();
  ctx.moveTo(first.x, first.y);
  for (const point of rest) ctx.lineTo(point.x, point.y);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
}

function findHitAtPoint(x, y, hits, scaleX, scaleY) {
  for (const hit of hits) {
    const polygon = hitPolygon(hit).map((point) => ({
      x: Number(point[0]) * scaleX,
      y: Number(point[1]) * scaleY,
    }));
    if (polygon.length && pointInPolygon(x, y, polygon)) {
      return hit;
    }
    const rect = highlightRectForHit(hit, scaleX, scaleY);
    const angle = hit.angle || 0;
    if (angle === 0) {
      // Simple axis-aligned hit test
      if (x >= rect.x && x <= rect.x + rect.width && y >= rect.y && y <= rect.y + rect.height) {
        return hit;
      }
    } else {
      // Rotated hit test - transform point to bbox local coordinates
      const cx = rect.x + rect.width / 2;
      const cy = rect.y + rect.height / 2;
      const rad = -angle * Math.PI / 180;
      const cos = Math.cos(rad);
      const sin = Math.sin(rad);
      const dx = x - cx;
      const dy = y - cy;
      const localX = cos * dx - sin * dy + rect.width / 2;
      const localY = sin * dx + cos * dy + rect.height / 2;
      if (localX >= 0 && localX <= rect.width && localY >= 0 && localY <= rect.height) {
        return hit;
      }
    }
  }
  return null;
}

function pointInPolygon(x, y, polygon) {
  let inside = false;
  for (let index = 0, previous = polygon.length - 1; index < polygon.length; previous = index, index += 1) {
    const currentPoint = polygon[index];
    const previousPoint = polygon[previous];
    const intersects = ((currentPoint.y > y) !== (previousPoint.y > y))
      && (x < ((previousPoint.x - currentPoint.x) * (y - currentPoint.y))
        / ((previousPoint.y - currentPoint.y) || Number.EPSILON) + currentPoint.x);
    if (intersects) inside = !inside;
  }
  return inside;
}

function getRotatedHandlePositions(rect, angle) {
  const cx = rect.x + rect.width / 2;
  const cy = rect.y + rect.height / 2;
  const handles = {
    nw: { x: rect.x, y: rect.y },
    n: { x: rect.x + rect.width / 2, y: rect.y },
    ne: { x: rect.x + rect.width, y: rect.y },
    e: { x: rect.x + rect.width, y: rect.y + rect.height / 2 },
    se: { x: rect.x + rect.width, y: rect.y + rect.height },
    s: { x: rect.x + rect.width / 2, y: rect.y + rect.height },
    sw: { x: rect.x, y: rect.y + rect.height },
    w: { x: rect.x, y: rect.y + rect.height / 2 },
  };
  if (angle === 0) return handles;
  const rad = (angle * Math.PI) / 180;
  const cos = Math.cos(rad);
  const sin = Math.sin(rad);
  const result = {};
  for (const [key, pt] of Object.entries(handles)) {
    const dx = pt.x - cx;
    const dy = pt.y - cy;
    result[key] = {
      x: cos * dx - sin * dy + cx,
      y: sin * dx + cos * dy + cy,
    };
  }
  return result;
}

function rotationHandlePosition(rect, angle) {
  const handles = getRotatedHandlePositions(rect, angle);
  const top = handles.n;
  const cx = rect.x + rect.width / 2;
  const cy = rect.y + rect.height / 2;
  const length = 28;
  const dx = top.x - cx;
  const dy = top.y - cy;
  const distance = Math.max(1, Math.hypot(dx, dy));
  return {
    x: top.x + (dx / distance) * length,
    y: top.y + (dy / distance) * length,
    anchorX: top.x,
    anchorY: top.y,
  };
}

function findRotationHandleAtPoint(x, y, rect, angle, handleSize = 14) {
  const handle = rotationHandlePosition(rect, angle);
  const half = handleSize / 2;
  return x >= handle.x - half && x <= handle.x + half && y >= handle.y - half && y <= handle.y + half;
}

function findHandleAtPoint(x, y, rect, angle, handleSize = 8) {
  const handles = getRotatedHandlePositions(rect, angle);
  for (const [direction, pt] of Object.entries(handles)) {
    const half = handleSize / 2;
    if (x >= pt.x - half && x <= pt.x + half && y >= pt.y - half && y <= pt.y + half) {
      return direction;
    }
  }
  return null;
}

function resizeCursorForHandle(direction) {
  const cursors = {
    nw: "nwse-resize",
    se: "nwse-resize",
    ne: "nesw-resize",
    sw: "nesw-resize",
    n: "ns-resize",
    s: "ns-resize",
    e: "ew-resize",
    w: "ew-resize",
  };
  return cursors[direction] || "move";
}

function drawResizedHandles(ctx, rect, angle, handleSize = 8) {
  const handles = getRotatedHandlePositions(rect, angle);
  const rotateHandle = rotationHandlePosition(rect, angle);
  ctx.save();
  ctx.fillStyle = "#ffffff";
  ctx.strokeStyle = "#0066cc";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(rotateHandle.anchorX, rotateHandle.anchorY);
  ctx.lineTo(rotateHandle.x, rotateHandle.y);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(rotateHandle.x, rotateHandle.y, handleSize / 2 + 2, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  for (const pt of Object.values(handles)) {
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, handleSize / 2, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }
  ctx.restore();
}

function startAnnotationBoxResize(bubbleNumber) {
  activeAnnotationResizeNumber = bubbleNumber;
  selectGdtRow(bubbleNumber);
  hideContextMenu();
  hideRowTooltip();
  currentStatusKey = null;
  statusText.textContent = t("annotation.resizeHint");
  requestBubbleRelayout();
}

function finishAnnotationBoxResize() {
  if (activeAnnotationResizeNumber === null) {
    return;
  }
  activeAnnotationResizeNumber = null;
  setStatus("status.done");
  requestBubbleRelayout();
}

function appendAnnotationResizeHandles(highlight, hit, scaleX, scaleY, displayWidth, displayHeight) {
  highlight.classList.add("is-resizing-box");
  const directions = ["nw", "n", "ne", "e", "se", "s", "sw", "w"];
  for (const direction of directions) {
    const handle = document.createElement("span");
    handle.className = `annotation-resize-handle handle-${direction}`;
    handle.dataset.direction = direction;
    handle.addEventListener("pointerdown", (event) => {
      event.preventDefault();
      event.stopPropagation();
      startAnnotationResizeDrag(event, highlight, hit, direction, scaleX, scaleY, displayWidth, displayHeight);
    });
    highlight.appendChild(handle);
  }
}

function startAnnotationResizeDrag(event, highlight, hit, direction, scaleX, scaleY, displayWidth, displayHeight) {
  captureAnnotationHistory();
  const startX = event.clientX;
  const startY = event.clientY;
  const startRect = {
    left: parseFloat(highlight.style.left) || 0,
    top: parseFloat(highlight.style.top) || 0,
    width: parseFloat(highlight.style.width) || highlight.offsetWidth || 1,
    height: parseFloat(highlight.style.height) || highlight.offsetHeight || 1,
  };
  const minSize = 8;
  highlight.setPointerCapture?.(event.pointerId);
  highlight.classList.add("is-resize-dragging");

  const applyRect = (rect) => {
    highlight.style.left = `${rect.left}px`;
    highlight.style.top = `${rect.top}px`;
    highlight.style.width = `${rect.width}px`;
    highlight.style.height = `${rect.height}px`;
    hit.bbox = displayRectToBbox(rect, scaleX, scaleY, displayWidth, displayHeight);
    clearStoredPolygon(hit);
  };

  const onMove = (moveEvent) => {
    moveEvent.preventDefault();
    const dx = moveEvent.clientX - startX;
    const dy = moveEvent.clientY - startY;
    applyRect(resizedAnnotationRect(startRect, direction, dx, dy, displayWidth, displayHeight, minSize));
  };

  const onUp = (upEvent) => {
    highlight.classList.remove("is-resize-dragging");
    highlight.releasePointerCapture?.(upEvent.pointerId);
    highlight.removeEventListener("pointermove", onMove);
    highlight.removeEventListener("pointerup", onUp);
    highlight.removeEventListener("pointercancel", onUp);
    markAnnotationConfirmed(hit);
    finalizeAnnotationChange(hit.bubble_number);
  };

  highlight.addEventListener("pointermove", onMove);
  highlight.addEventListener("pointerup", onUp);
  highlight.addEventListener("pointercancel", onUp);
}

function startCanvasAnnotationResizeDrag(event, hit, direction, scaleX, scaleY, displayWidth, displayHeight, hits) {
  captureAnnotationHistory();
  const stage = event.target.closest(".drawing-stage");
  const canvas = stage?.querySelector(".highlight-canvas");
  if (!canvas) return;

  const startX = event.clientX;
  const startY = event.clientY;
  const highlightRect = highlightRectForHit(hit, scaleX, scaleY);
  const startRect = {
    left: highlightRect.x,
    top: highlightRect.y,
    width: highlightRect.width,
    height: highlightRect.height,
  };
  const minSize = 8;

  canvas.setPointerCapture?.(event.pointerId);

  const applyRect = (rect) => {
    hit.bbox = displayRectToBbox(rect, scaleX, scaleY, displayWidth, displayHeight);
    clearStoredPolygon(hit);
    drawHighlightCanvas(canvas, hits, scaleX, scaleY);
  };

  const onMove = (moveEvent) => {
    moveEvent.preventDefault();
    const dx = moveEvent.clientX - startX;
    const dy = moveEvent.clientY - startY;
    applyRect(resizedAnnotationRect(startRect, direction, dx, dy, displayWidth, displayHeight, minSize));
  };

  const onUp = (upEvent) => {
    canvas.releasePointerCapture?.(upEvent.pointerId);
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    window.removeEventListener("pointercancel", onUp);
    markAnnotationConfirmed(hit);
    finalizeAnnotationChange(hit.bubble_number);
  };

  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);
}

function startCanvasAnnotationMoveDrag(event, hit, scaleX, scaleY, displayWidth, displayHeight, hits) {
  const stage = event.target.closest(".drawing-stage");
  const canvas = stage?.querySelector(".highlight-canvas");
  if (!canvas) return;

  const startX = event.clientX;
  const startY = event.clientY;
  const startRect = highlightRectForHit(hit, scaleX, scaleY);
  let dragStarted = false;
  canvas.setPointerCapture?.(event.pointerId);
  canvas.style.cursor = "grabbing";

  const onMove = (moveEvent) => {
    moveEvent.preventDefault();
    const dx = moveEvent.clientX - startX;
    const dy = moveEvent.clientY - startY;
    if (!dragStarted && Math.hypot(dx, dy) < 3) {
      return;
    }
    if (!dragStarted) {
      dragStarted = true;
      captureAnnotationHistory();
    }
    const movedRect = {
      left: Math.max(0, Math.min(startRect.x + dx, displayWidth - startRect.width)),
      top: Math.max(0, Math.min(startRect.y + dy, displayHeight - startRect.height)),
      width: startRect.width,
      height: startRect.height,
    };
    hit.bbox = displayRectToBbox(movedRect, scaleX, scaleY, displayWidth, displayHeight);
    clearStoredPolygon(hit);
    drawHighlightCanvas(canvas, hits, scaleX, scaleY);
  };

  const onUp = (upEvent) => {
    canvas.style.cursor = "move";
    canvas.releasePointerCapture?.(upEvent.pointerId);
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    window.removeEventListener("pointercancel", onUp);
    if (dragStarted) {
      markAnnotationConfirmed(hit);
      finalizeAnnotationChange(hit.bubble_number);
    }
  };

  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);
}

function startCanvasAnnotationRotateDrag(event, hit, scaleX, scaleY, hits) {
  captureAnnotationHistory();
  const stage = event.target.closest(".drawing-stage");
  const canvas = stage?.querySelector(".highlight-canvas");
  if (!canvas) return;

  const rect = highlightRectForHit(hit, scaleX, scaleY);
  const center = {
    x: rect.x + rect.width / 2,
    y: rect.y + rect.height / 2,
  };
  const canvasRect = canvas.getBoundingClientRect();
  const startPointerAngle = Math.atan2(
    event.clientY - canvasRect.top - center.y,
    event.clientX - canvasRect.left - center.x
  ) * 180 / Math.PI;
  const startHitAngle = Number(hit.angle || 0);
  canvas.setPointerCapture?.(event.pointerId);
  canvas.style.cursor = "grabbing";

  const onMove = (moveEvent) => {
    moveEvent.preventDefault();
    const nextCanvasRect = canvas.getBoundingClientRect();
    const pointerAngle = Math.atan2(
      moveEvent.clientY - nextCanvasRect.top - center.y,
      moveEvent.clientX - nextCanvasRect.left - center.x
    ) * 180 / Math.PI;
    hit.angle = normalizeAnnotationAngle(startHitAngle + pointerAngle - startPointerAngle);
    drawHighlightCanvas(canvas, hits, scaleX, scaleY);
  };

  const onUp = (upEvent) => {
    canvas.style.cursor = "grab";
    canvas.releasePointerCapture?.(upEvent.pointerId);
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    window.removeEventListener("pointercancel", onUp);
    finalizeAnnotationChange(hit.bubble_number);
  };

  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);
}

function normalizeAnnotationAngle(angle) {
  const normalized = ((angle % 360) + 360) % 360;
  const snapped = Math.round(normalized);
  return snapped > 180 ? snapped - 360 : snapped;
}

function resizedAnnotationRect(startRect, direction, dx, dy, maxWidth, maxHeight, minSize) {
  let left = startRect.left;
  let top = startRect.top;
  let right = startRect.left + startRect.width;
  let bottom = startRect.top + startRect.height;

  if (direction.includes("w")) left += dx;
  if (direction.includes("e")) right += dx;
  if (direction.includes("n")) top += dy;
  if (direction.includes("s")) bottom += dy;

  left = Math.max(0, Math.min(left, maxWidth - minSize));
  top = Math.max(0, Math.min(top, maxHeight - minSize));
  right = Math.max(minSize, Math.min(right, maxWidth));
  bottom = Math.max(minSize, Math.min(bottom, maxHeight));

  if (right - left < minSize) {
    if (direction.includes("w")) left = right - minSize;
    else right = left + minSize;
  }
  if (bottom - top < minSize) {
    if (direction.includes("n")) top = bottom - minSize;
    else bottom = top + minSize;
  }

  left = Math.max(0, left);
  top = Math.max(0, top);
  right = Math.min(maxWidth, right);
  bottom = Math.min(maxHeight, bottom);

  return {
    left,
    top,
    width: Math.max(minSize, right - left),
    height: Math.max(minSize, bottom - top),
  };
}

function displayRectToBbox(rect, scaleX, scaleY, displayWidth, displayHeight) {
  const left = Math.max(0, Math.min(rect.left, displayWidth));
  const top = Math.max(0, Math.min(rect.top, displayHeight));
  const right = Math.max(left + 1, Math.min(rect.left + rect.width, displayWidth));
  const bottom = Math.max(top + 1, Math.min(rect.top + rect.height, displayHeight));
  return [
    roundBboxValue(left / scaleX),
    roundBboxValue(top / scaleY),
    roundBboxValue(right / scaleX),
    roundBboxValue(bottom / scaleY),
  ];
}

function roundBboxValue(value) {
  return Math.round(value * 100) / 100;
}

function lineCircleIntersection(cx, cy, targetX, targetY, radius) {
  const dx = targetX - cx;
  const dy = targetY - cy;
  const length = Math.hypot(dx, dy);
  if (!length) {
    return { x: cx, y: cy };
  }
  return {
    x: cx + (dx / length) * radius,
    y: cy + (dy / length) * radius,
  };
}

function createBubblePin(number, angleToTarget, style) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.classList.add("bubble-pin");
  svg.setAttribute("viewBox", "0 0 48 48");
  svg.setAttribute("aria-hidden", "true");

  if (style === "circle") {
    // Traditional circular bubble
    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", "24");
    circle.setAttribute("cy", "24");
    circle.setAttribute("r", "16");
    circle.setAttribute("fill", "rgba(255,255,255,0.95)");
    circle.setAttribute("stroke", "#d92727");
    circle.setAttribute("stroke-width", "2.5");

    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("x", "24");
    text.setAttribute("y", "25");
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("dominant-baseline", "central");
    text.textContent = number;
    text.setAttribute("fill", "#d92727");
    text.setAttribute("font-size", "18px");
    text.setAttribute("font-weight", "600");
    text.setAttribute("font-family", "Inter,ui-sans-serif,system-ui,sans-serif");

    svg.append(circle, text);
  } else {
    // Teardrop bubble with pointer
    const pointer = document.createElementNS("http://www.w3.org/2000/svg", "polygon");
    pointer.classList.add("bubble-pointer");
    pointer.setAttribute("points", "47,24 30,12 30,36");
    pointer.setAttribute("fill", "#d92727");
    pointer.setAttribute("transform", `rotate(${angleToTarget} 24 24)`);

    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", "24");
    circle.setAttribute("cy", "24");
    circle.setAttribute("r", "16");
    circle.setAttribute("fill", "rgba(255,255,255,0.92)");
    circle.setAttribute("stroke", "#d92727");
    circle.setAttribute("stroke-width", "3.4");

    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("x", "24");
    text.setAttribute("y", "25");
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("dominant-baseline", "central");
    text.textContent = number;

    svg.append(pointer, circle, text);
  }

  return svg;
}

function angleToTarget(center, targetCenter) {
  return (Math.atan2(targetCenter.y - center.y, targetCenter.x - center.x) * 180) / Math.PI;
}

function updateTeardropPointerAngle(callout, centerX, centerY) {
  const targetX = Number(callout._teardropTargetX);
  const targetY = Number(callout._teardropTargetY);
  if (!Number.isFinite(targetX) || !Number.isFinite(targetY)) {
    return;
  }
  const pointer = callout.querySelector(".bubble-pointer");
  if (!pointer) {
    return;
  }
  const angle = angleToTarget({ x: centerX, y: centerY }, { x: targetX, y: targetY });
  pointer.setAttribute("transform", `rotate(${angle} 24 24)`);
}

function sourceBboxToDisplayRect(bbox, scaleX, scaleY, inflate = 0) {
  const x = bbox[0] * scaleX - inflate;
  const y = bbox[1] * scaleY - inflate;
  const width = Math.max(1, (bbox[2] - bbox[0]) * scaleX + inflate * 2);
  const height = Math.max(1, (bbox[3] - bbox[1]) * scaleY + inflate * 2);
  return { x, y, width, height };
}

function chooseBubblePlacement(targetCenter, displayWidth, displayHeight, targetRects, placedRects, size = 48) {
  const margin = 4;
  const angles = [-90, -45, -135, 0, 180, 45, 135, 90, -20, -160, 20, 160, 70, 110, -70, -110];
  const distances = [size, size * 1.33, size * 1.71, size * 2.17];
  let best = null;

  for (const distance of distances) {
    for (const angle of angles) {
      const radians = (angle * Math.PI) / 180;
      const center = {
        x: targetCenter.x + Math.cos(radians) * distance,
        y: targetCenter.y + Math.sin(radians) * distance,
      };
      const rect = {
        x: center.x - size / 2,
        y: center.y - size / 2,
        width: size,
        height: size,
      };
      const score = placementScore(rect, displayWidth, displayHeight, targetRects, placedRects, margin);
      const angleToTarget = (Math.atan2(targetCenter.y - center.y, targetCenter.x - center.x) * 180) / Math.PI;
      const candidate = { center, rect, score, angleToTarget };
      if (!best || score < best.score) {
        best = candidate;
      }
      if (score === 0) {
        return candidate;
      }
    }
  }

  return best;
}

function placementScore(rect, displayWidth, displayHeight, targetRects, placedRects, margin) {
  let score = 0;
  if (rect.x < margin) score += (margin - rect.x) * 20;
  if (rect.y < margin) score += (margin - rect.y) * 20;
  if (rect.x + rect.width > displayWidth - margin) score += (rect.x + rect.width - displayWidth + margin) * 20;
  if (rect.y + rect.height > displayHeight - margin) score += (rect.y + rect.height - displayHeight + margin) * 20;

  for (const target of targetRects) {
    score += intersectionArea(rect, target) * 8;
  }
  for (const placed of placedRects) {
    score += intersectionArea(rect, placed) * 12;
  }
  return Math.round(score);
}

function intersectionArea(a, b) {
  const x = Math.max(0, Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x));
  const y = Math.max(0, Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y));
  return x * y;
}

async function exportBubbleDrawing(format) {
  hideExportMenu();
  const artifact = currentArtifacts.find((item) => item.page === currentPageNumber) || currentArtifacts[0];
  if (!artifact || !currentGdtDimensions.length) {
    currentStatusKey = null;
    statusText.textContent = t("canvas.exportNoDrawing");
    return;
  }
  if (!(await flushAnnotationStateBeforeExport())) {
    return;
  }

  const filename = exportFilename(artifact, format);
  try {
    if (format === "pdf") {
      const artifacts = [...currentArtifacts].sort((a, b) => a.page - b.page);
      const blob = await renderEditableBubblePdfBlob(artifacts);
      downloadBlob(blob, filename);
    } else {
      const canvas = await renderBubbleDrawingCanvas(artifact);
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
      if (!blob) {
        throw new Error("Canvas export returned an empty image.");
      }
      downloadBlob(blob, filename);
    }
  } catch (error) {
    currentStatusKey = null;
    statusText.textContent = error.message ? `${t("canvas.exportFailed")} (${error.message})` : t("canvas.exportFailed");
  }
}

async function renderBubbleDrawingCanvas(artifact) {
  const image = await loadExportImage(artifact.original_image_url);
  const width = artifact.width || image.naturalWidth || image.width || 1;
  const height = artifact.height || image.naturalHeight || image.height || 1;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(image, 0, 0, width, height);
  drawExportAnnotations(ctx, artifact, width, height);
  return canvas;
}

function loadExportImage(src) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("Failed to load export image."));
    image.src = src;
  });
}

function drawExportAnnotations(ctx, artifact, width, height) {
  const hits = currentGdtDimensions.filter((hit) => hit.page === artifact.page && hit.bbox?.length === 4);
  const exportScale = exportDrawingScale(width);
  const size = automaticBubbleBaseSize(hits, 1 / exportScale, 1 / exportScale) * bubbleScale * exportScale;
  const targetInflate = Math.max(4 * exportScale, size * 0.16);
  const targetRects = hits.map((hit) => sourceBboxToDisplayRect(hit.bbox, 1, 1, targetInflate));
  const placedRects = [];

  for (const hit of hits) {
    const target = sourceBboxToDisplayRect(hit.bbox, 1, 1, targetInflate);
    if (toggleBorders.checked) {
      drawExportHighlight(ctx, hit, exportScale);
    }

    if (!toggleBubbles.checked) {
      continue;
    }

    const targetCenter = {
      x: (hit.bbox[0] + hit.bbox[2]) / 2,
      y: (hit.bbox[1] + hit.bbox[3]) / 2,
    };
    const placement = chooseBubblePlacement(targetCenter, width, height, targetRects, placedRects, size);
    placedRects.push(placement.rect);
    const stored = exportStoredBubbleCenter(hit.bubble_number, width, height);
    const center = stored || (bubbleStyle === "circle" ? placement.center : {
      x: placement.rect.x + size / 2,
      y: placement.rect.y + size / 2,
    });

    if (bubbleStyle === "circle") {
      const bubbleEdge = lineCircleIntersection(center.x, center.y, targetCenter.x, targetCenter.y, size / 3);
      drawExportLeader(ctx, bubbleEdge, targetCenter, exportScale);
      drawExportCircleBubble(ctx, center.x, center.y, size, hit.bubble_number);
    } else {
      const left = stored ? center.x - size / 2 : placement.rect.x;
      const top = stored ? center.y - size / 2 : placement.rect.y;
      const bubbleCenter = { x: left + size / 2, y: top + size / 2 };
      drawExportTeardropBubble(ctx, left, top, size, angleToTarget(bubbleCenter, targetCenter), hit.bubble_number);
    }
  }
}

function exportDrawingScale(sourceWidth) {
  const activeFigure = activeCanvasFigure?.isConnected ? activeCanvasFigure : document.querySelector(".drawing-figure");
  const displayWidthAt100Percent = activeFigure?.clientWidth || sourceWidth;
  return sourceWidth / Math.max(1, displayWidthAt100Percent);
}

function exportStoredBubbleCenter(bubbleNumber, width, height) {
  const stored = bubbleDragState.get(bubbleNumber);
  if (!stored) {
    return null;
  }
  if (stored.xPercent !== undefined) {
    return { x: stored.xPercent * width, y: stored.yPercent * height };
  }
  if (stored.x !== undefined && stored.y !== undefined) {
    return { x: stored.x, y: stored.y };
  }
  return null;
}

function drawExportHighlight(ctx, hit, exportScale) {
  ctx.save();
  ctx.strokeStyle = "rgba(21, 181, 99, 0.95)";
  ctx.fillStyle = "rgba(67, 224, 137, 0.16)";
  ctx.lineWidth = 1.5 * exportScale;
  drawHitOutline(ctx, hit, 1, 1);
  ctx.restore();
}

function drawExportLeader(ctx, start, end, exportScale) {
  ctx.save();
  ctx.strokeStyle = "#d92727";
  ctx.lineWidth = 1.8 * exportScale;
  ctx.setLineDash([4 * exportScale, 3 * exportScale]);
  ctx.globalAlpha = 0.85;
  ctx.beginPath();
  ctx.moveTo(start.x, start.y);
  ctx.lineTo(end.x, end.y);
  ctx.stroke();
  ctx.restore();
}

function drawExportCircleBubble(ctx, cx, cy, size, number) {
  ctx.save();
  ctx.fillStyle = "#ffffff";
  ctx.strokeStyle = "#d92727";
  ctx.lineWidth = 2.5 * (size / 48);
  ctx.beginPath();
  ctx.arc(cx, cy, size * 0.38, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  drawExportBubbleText(ctx, cx, cy, size, number);
  ctx.restore();
}

function drawExportTeardropBubble(ctx, left, top, size, angleToTarget, number) {
  const cx = left + size / 2;
  const cy = top + size / 2;
  const scale = size / 48;
  const radius = 16 * scale;
  const mapPoint = (x, y) => ({
    x: left + x * scale,
    y: top + y * scale,
  });
  const pointer = [
    mapPoint(47, 24),
    mapPoint(30, 12),
    mapPoint(30, 36),
  ];
  const rotated = pointer.map((point) => rotatePoint(point, cx, cy, angleToTarget));

  ctx.save();
  ctx.fillStyle = "#ffffff";
  ctx.strokeStyle = "#d92727";
  ctx.lineWidth = 3.4 * scale;
  ctx.beginPath();
  ctx.moveTo(rotated[0].x, rotated[0].y);
  ctx.lineTo(rotated[1].x, rotated[1].y);
  ctx.lineTo(rotated[2].x, rotated[2].y);
  ctx.closePath();
  ctx.fillStyle = "#d92727";
  ctx.fill();
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(255, 255, 255, 0.92)";
  ctx.fill();
  ctx.stroke();
  drawExportBubbleText(ctx, cx, cy, size, number);
  ctx.restore();
}

function drawExportBubbleText(ctx, cx, cy, size, number) {
  ctx.fillStyle = "#d92727";
  ctx.font = `600 ${Math.max(12, size * 0.34)}px Inter, Arial, sans-serif`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(String(number), cx, cy);
}

function rotatePoint(point, cx, cy, degrees) {
  const radians = (degrees * Math.PI) / 180;
  const dx = point.x - cx;
  const dy = point.y - cy;
  return {
    x: cx + dx * Math.cos(radians) - dy * Math.sin(radians),
    y: cy + dx * Math.sin(radians) + dy * Math.cos(radians),
  };
}

async function renderEditableBubblePdfBlob(artifacts) {
  const pages = [];
  for (const artifact of artifacts) {
    const canvas = await renderBaseDrawingCanvas(artifact);
    const dataUrl = canvas.toDataURL("image/jpeg", 0.92);
    pages.push({
      imageBytes: dataUrlToBinaryString(dataUrl),
      width: canvas.width,
      height: canvas.height,
      overlayContent: buildPdfAnnotationOverlay(artifact, canvas.width, canvas.height),
    });
  }
  const pdf = buildEditableBubblePdf(pages);
  return new Blob([pdf], { type: "application/pdf" });
}

async function renderBaseDrawingCanvas(artifact) {
  const image = await loadExportImage(artifact.original_image_url);
  const width = artifact.width || image.naturalWidth || image.width || 1;
  const height = artifact.height || image.naturalHeight || image.height || 1;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(image, 0, 0, width, height);
  return canvas;
}

function buildPdfAnnotationOverlay(artifact, width, height) {
  const commands = [];
  const hits = currentGdtDimensions.filter((hit) => hit.page === artifact.page && hit.bbox?.length === 4);
  const exportScale = exportDrawingScale(width);
  const size = automaticBubbleBaseSize(hits, 1 / exportScale, 1 / exportScale) * bubbleScale * exportScale;
  const targetInflate = Math.max(4 * exportScale, size * 0.16);
  const targetRects = hits.map((hit) => sourceBboxToDisplayRect(hit.bbox, 1, 1, targetInflate));
  const placedRects = [];

  for (const hit of hits) {
    const target = sourceBboxToDisplayRect(hit.bbox, 1, 1, targetInflate);
    if (toggleBorders.checked) {
      commands.push(pdfHighlightCommand(highlightOutlineForHit(hit, 1, 1), height, exportScale));
    }

    if (!toggleBubbles.checked) {
      continue;
    }

    const targetCenter = {
      x: (hit.bbox[0] + hit.bbox[2]) / 2,
      y: (hit.bbox[1] + hit.bbox[3]) / 2,
    };
    const placement = chooseBubblePlacement(targetCenter, width, height, targetRects, placedRects, size);
    placedRects.push(placement.rect);
    const stored = exportStoredBubbleCenter(hit.bubble_number, width, height);
    const center = stored || (bubbleStyle === "circle" ? placement.center : {
      x: placement.rect.x + size / 2,
      y: placement.rect.y + size / 2,
    });

    if (bubbleStyle === "circle") {
      const bubbleEdge = lineCircleIntersection(center.x, center.y, targetCenter.x, targetCenter.y, size / 3);
      commands.push(pdfLeaderCommand(bubbleEdge, targetCenter, height, exportScale));
      commands.push(pdfCircleBubbleCommand(center.x, center.y, size, hit.bubble_number, height));
    } else {
      const left = stored ? center.x - size / 2 : placement.rect.x;
      const top = stored ? center.y - size / 2 : placement.rect.y;
      const bubbleCenter = { x: left + size / 2, y: top + size / 2 };
      commands.push(pdfTeardropBubbleCommand(left, top, size, angleToTarget(bubbleCenter, targetCenter), hit.bubble_number, height));
    }
  }

  return commands.filter(Boolean).join("\n");
}

function dataUrlToBinaryString(dataUrl) {
  const base64 = dataUrl.split(",")[1] || "";
  return atob(base64);
}

function buildEditableBubblePdf(pages) {
  const objects = [];
  const fontObjectId = 3 + pages.length * 3;
  const extGStateObjectId = fontObjectId + 1;
  const pageObjectIds = pages.map((_, index) => 3 + index * 3);
  objects.push("<< /Type /Catalog /Pages 2 0 R >>");
  objects.push(`<< /Type /Pages /Kids [${pageObjectIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${pages.length} >>`);
  pages.forEach((page, index) => {
    const pageObjectId = pageObjectIds[index];
    const imageObjectId = pageObjectId + 1;
    const contentObjectId = pageObjectId + 2;
    objects.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${pdfNumber(page.width)} ${pdfNumber(page.height)}] /Resources << /XObject << /Im0 ${imageObjectId} 0 R >> /Font << /F1 ${fontObjectId} 0 R >> /ExtGState << /GS1 ${extGStateObjectId} 0 R >> >> /Contents ${contentObjectId} 0 R >>`);
    objects.push(`<< /Type /XObject /Subtype /Image /Width ${page.width} /Height ${page.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${page.imageBytes.length} >>\nstream\n${page.imageBytes}\nendstream`);
    const content = `q\n${pdfNumber(page.width)} 0 0 ${pdfNumber(page.height)} 0 0 cm\n/Im0 Do\nQ\n${page.overlayContent}`;
    objects.push(`<< /Length ${content.length} >>\nstream\n${content}\nendstream`);
  });
  objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
  objects.push("<< /Type /ExtGState /ca 0.16 /CA 0.95 >>");

  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  objects.forEach((object, index) => {
    offsets.push(pdf.length);
    pdf += `${index + 1} 0 obj\n${object}\nendobj\n`;
  });
  const xrefOffset = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  for (let index = 1; index < offsets.length; index += 1) {
    pdf += `${String(offsets[index]).padStart(10, "0")} 00000 n \n`;
  }
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF`;
  const bytes = new Uint8Array(pdf.length);
  for (let index = 0; index < pdf.length; index += 1) {
    bytes[index] = pdf.charCodeAt(index) & 0xff;
  }
  return bytes;
}

function pdfHighlightCommand(outline, pageHeight, exportScale) {
  return [
    "q",
    "0.263 0.878 0.537 rg",
    "/GS1 gs",
    "0.082 0.710 0.388 RG",
    `${pdfNumber(1.5 * exportScale)} w`,
    ...outline.map(({ x, y }, index) => `${pdfNumber(x)} ${pdfNumber(pageHeight - y)} ${index === 0 ? "m" : "l"}`),
    "h B",
    "Q",
  ].join("\n");
}

function pdfLeaderCommand(start, end, pageHeight, exportScale) {
  return [
    "q",
    "0.851 0.153 0.153 RG",
    `${pdfNumber(1.8 * exportScale)} w`,
    `[${pdfNumber(4 * exportScale)} ${pdfNumber(3 * exportScale)}] 0 d`,
    `${pdfNumber(start.x)} ${pdfNumber(pageHeight - start.y)} m`,
    `${pdfNumber(end.x)} ${pdfNumber(pageHeight - end.y)} l S`,
    "Q",
  ].join("\n");
}

function pdfCircleBubbleCommand(cx, cy, size, number, pageHeight) {
  const radius = size * 0.38;
  return [
    "q",
    "1 1 1 rg",
    "0.851 0.153 0.153 RG",
    `${pdfNumber(2.5 * (size / 48))} w`,
    pdfCirclePath(cx, pageHeight - cy, radius),
    "B",
    pdfCenteredTextCommand(number, cx, pageHeight - cy, Math.max(12, size * 0.34)),
    "Q",
  ].join("\n");
}

function pdfTeardropBubbleCommand(left, top, size, angleToTarget, number, pageHeight) {
  const cx = left + size / 2;
  const cy = top + size / 2;
  const scale = size / 48;
  const radius = 16 * scale;
  const mapPoint = (x, y) => ({ x: left + x * scale, y: top + y * scale });
  const pointer = [
    mapPoint(47, 24),
    mapPoint(30, 12),
    mapPoint(30, 36),
  ].map((point) => rotatePoint(point, cx, cy, angleToTarget));
  return [
    "q",
    "0.851 0.153 0.153 rg",
    `${pdfNumber(pointer[0].x)} ${pdfNumber(pageHeight - pointer[0].y)} m`,
    `${pdfNumber(pointer[1].x)} ${pdfNumber(pageHeight - pointer[1].y)} l`,
    `${pdfNumber(pointer[2].x)} ${pdfNumber(pageHeight - pointer[2].y)} l`,
    "h f",
    "1 1 1 rg",
    "0.851 0.153 0.153 RG",
    `${pdfNumber(3.4 * scale)} w`,
    pdfCirclePath(cx, pageHeight - cy, radius),
    "B",
    pdfCenteredTextCommand(number, cx, pageHeight - cy, Math.max(12, size * 0.34)),
    "Q",
  ].join("\n");
}

function pdfCirclePath(cx, cy, radius) {
  const kappa = 0.5522847498;
  const c = radius * kappa;
  return [
    `${pdfNumber(cx + radius)} ${pdfNumber(cy)} m`,
    `${pdfNumber(cx + radius)} ${pdfNumber(cy + c)} ${pdfNumber(cx + c)} ${pdfNumber(cy + radius)} ${pdfNumber(cx)} ${pdfNumber(cy + radius)} c`,
    `${pdfNumber(cx - c)} ${pdfNumber(cy + radius)} ${pdfNumber(cx - radius)} ${pdfNumber(cy + c)} ${pdfNumber(cx - radius)} ${pdfNumber(cy)} c`,
    `${pdfNumber(cx - radius)} ${pdfNumber(cy - c)} ${pdfNumber(cx - c)} ${pdfNumber(cy - radius)} ${pdfNumber(cx)} ${pdfNumber(cy - radius)} c`,
    `${pdfNumber(cx + c)} ${pdfNumber(cy - radius)} ${pdfNumber(cx + radius)} ${pdfNumber(cy - c)} ${pdfNumber(cx + radius)} ${pdfNumber(cy)} c`,
    "h",
  ].join("\n");
}

function pdfCenteredTextCommand(text, cx, cy, fontSize) {
  const value = String(text);
  const estimatedWidth = value.length * fontSize * 0.58;
  const x = cx - estimatedWidth / 2;
  const y = cy - fontSize * 0.35;
  return [
    "0.851 0.153 0.153 rg",
    "BT",
    `/F1 ${pdfNumber(fontSize)} Tf`,
    `${pdfNumber(x)} ${pdfNumber(y)} Td`,
    `(${pdfEscape(value)}) Tj`,
    "ET",
  ].join("\n");
}

function pdfEscape(value) {
  return String(value).replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
}

function pdfNumber(value) {
  return Number(value).toFixed(3).replace(/\.?0+$/, "");
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportFilename(artifact, format) {
  const base = (activeFileName.textContent || `page-${artifact.page}`)
    .replace(/\.[^.]+$/, "")
    .replace(/[\\/:*?"<>|]+/g, "-")
    .trim() || `page-${artifact.page}`;
  return `${base}-bubble.${format === "pdf" ? "pdf" : "png"}`;
}

function toggleExportMenu() {
  if (!bubbleExportOptions || !bubbleExportToggle) {
    return;
  }
  const nextHidden = !bubbleExportOptions.hidden;
  bubbleExportOptions.hidden = nextHidden;
  bubbleExportToggle.setAttribute("aria-expanded", String(!nextHidden));
}

function hideExportMenu() {
  if (!bubbleExportOptions || !bubbleExportToggle) {
    return;
  }
  bubbleExportOptions.hidden = true;
  bubbleExportToggle.setAttribute("aria-expanded", "false");
}

function renderGdtTable(gdtDimensions) {
  window.clearTimeout(annotationRowHoverTimer);
  annotationRowHoverTimer = null;
  gdtTableBody.replaceChildren();
  const pageDimensions = currentArtifacts.length > 1 && currentPageNumber != null
    ? gdtDimensions.filter((hit) => hit.page === currentPageNumber)
    : gdtDimensions;
  const sortedRows = sortedGdtDimensions(pageDimensions);
  let rows = sortedRows;
  if (hiddenCategories.size > 0) {
    rows = rows.filter((hit) => !hiddenCategories.has(categoryFilterGroupForHit(hit)));
  }
  const visibleNumbers = new Set(rows.map((hit) => String(hit.bubble_number)));
  selectedAnnotationNumbers = new Set(
    [...selectedAnnotationNumbers].filter((bubbleNumber) => visibleNumbers.has(String(bubbleNumber)))
  );
  gdtTableBody.closest(".gdt-table")?.classList.toggle("bulk-select-active", annotationBulkSelectMode);
  for (const [index, hit] of rows.entries()) {
    const sourceIndex = currentGdtDimensions.indexOf(hit);
    const sortedIndex = sortedRows.indexOf(hit);
    const row = document.createElement("tr");
    row.dataset.bubbleNumber = String(hit.bubble_number);
    row.dataset.index = String(sourceIndex);
    const expandedGdtDimension = isGdtControlFrameHit(hit);
    row.classList.toggle("gdt-expanded-row", expandedGdtDimension);
    row.classList.toggle("note-row", isNoteAnnotation(hit));
    const rowSelected = String(selectedBubbleNumber) === String(hit.bubble_number);
    row.classList.toggle("selected-row", rowSelected);
    row.setAttribute("aria-selected", String(rowSelected));
    row.draggable = rowSelected && !annotationBulkSelectMode;
    row.addEventListener("dragstart", (event) => startAnnotationRowDrag(event, hit, row));
    row.addEventListener("dragover", (event) => previewAnnotationRowDrop(event, hit, row));
    row.addEventListener("dragleave", () => row.classList.remove("drag-over-before", "drag-over-after"));
    row.addEventListener("drop", (event) => dropAnnotationRow(event, hit, row));
    row.addEventListener("dragend", clearAnnotationRowDragState);
    row.addEventListener("mouseenter", () => {
      showRowTooltip(hit, row);
      window.clearTimeout(annotationRowHoverTimer);
      annotationRowHoverTimer = window.setTimeout(() => {
        annotationRowHoverTimer = null;
        if (row.matches(":hover") && row.isConnected) {
          selectBubbleFromRow(hit.bubble_number);
          currentStatusKey = null;
          statusText.textContent = t("annotation.rowDragReady", { number: hit.bubble_number });
        }
      }, ANNOTATION_ROW_HOVER_SELECT_MS);
    });
    row.addEventListener("mouseleave", () => {
      window.clearTimeout(annotationRowHoverTimer);
      annotationRowHoverTimer = null;
      hideRowTooltip();
    });
    row.addEventListener("click", (event) => {
      if (event.target.closest("input, button, a")) {
        return;
      }
      window.clearTimeout(annotationRowHoverTimer);
      annotationRowHoverTimer = null;
      if (pendingPanelAnnotationAction) {
        const action = pendingPanelAnnotationAction;
        setPendingPanelAnnotationAction(null);
        if (action === "edit") {
          openEditModal(sourceIndex, hit);
        } else {
          deleteAnnotation(hit);
        }
        return;
      }
      if (annotationBulkSelectMode) {
        selectCheckbox.checked = !selectCheckbox.checked;
        toggleAnnotationRowSelection(hit.bubble_number, selectCheckbox.checked);
        return;
      }
      selectBubbleFromRow(hit.bubble_number);
      currentStatusKey = null;
      statusText.textContent = t("annotation.rowDragReady", { number: hit.bubble_number });
    });
    row.addEventListener("dblclick", () => openEditModal(sourceIndex, hit));
    row.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      e.stopPropagation();
      hideRowTooltip();
      showContextMenu(e.clientX, e.clientY, sourceIndex, "sidebar");
    });
    const selectCell = document.createElement("td");
    selectCell.className = "select-cell";
    const selectCheckbox = document.createElement("input");
    selectCheckbox.type = "checkbox";
    selectCheckbox.checked = selectedAnnotationNumbers.has(String(hit.bubble_number));
    selectCheckbox.setAttribute("aria-label", t("annotation.selectRow", { number: hit.bubble_number }));
    selectCheckbox.addEventListener("click", (event) => {
      event.stopPropagation();
      toggleAnnotationRowSelection(hit.bubble_number, selectCheckbox.checked);
    });
    selectCell.append(selectCheckbox);
    row.append(selectCell);

    const bubbleCell = document.createElement("td");
    bubbleCell.className = "bubble-cell";
    bubbleCell.textContent = hit.bubble_number;
    row.append(bubbleCell);

    const dimensionCell = document.createElement("td");
    dimensionCell.className = "dimension-cell";
    if (expandedGdtDimension) {
      dimensionCell.classList.add("gdt-expanded-dimension");
      dimensionCell.colSpan = 3;
    }
    dimensionCell.title = hit.text || "";
    appendAnnotationDisplay(dimensionCell, hit);
    if (isNoteAnnotation(hit)) {
      const noteBadge = document.createElement("span");
      noteBadge.className = "annotation-kind-badge note";
      noteBadge.textContent = t("annotation.noteBadge");
      dimensionCell.insertBefore(noteBadge, dimensionCell.firstChild);
    }
    appendRecognitionMeta(dimensionCell, hit);
    row.append(dimensionCell);

    if (!expandedGdtDimension) {
      const upperCell = document.createElement("td");
      upperCell.className = "upper-cell";
      upperCell.textContent = tolerancePanelText(hit.upper, hit);
      row.append(upperCell);

      const lowerCell = document.createElement("td");
      lowerCell.className = "lower-cell";
      lowerCell.textContent = tolerancePanelText(hit.lower, hit);
      row.append(lowerCell);
    }

    const gageCell = document.createElement("td");
    gageCell.className = "gage-cell";
    gageCell.textContent = gageLabel(hit.gage);
    gageCell.title = gageCell.textContent;
    row.append(gageCell);

    const categoryCell = document.createElement("td");
    categoryCell.className = "category-cell";
    categoryCell.textContent = categoryGroupLabel(hit);
    // Narrow columns ellipsize long labels; keep the full text on hover.
    categoryCell.title = categoryCell.textContent;
    row.append(categoryCell);

    const adjustCell = document.createElement("td");
    adjustCell.className = "adjust-cell";
    const upButton = createAdjustButton("up", sortedIndex === 0, () => swapGdtBubbleNumber(sortedIndex, -1));
    const downButton = createAdjustButton("down", sortedIndex === sortedRows.length - 1, () => swapGdtBubbleNumber(sortedIndex, 1));
    adjustCell.append(upButton, downButton);
    row.append(adjustCell);
    gdtTableBody.append(row);
  }
  if (annotationTotal) {
    annotationTotal.textContent = t("annotation.total", { count: pageDimensions.length });
  }
  if (annotationNumbered) {
    annotationNumbered.textContent = t("annotation.numbered", { count: pageDimensions.length });
  }
  updateAnnotationBulkControls();
}

function appendRecognitionMeta(cell, hit) {
  const confidence = Number(getAnnotationProperty(hit, "confidence", NaN));
  if (!Number.isFinite(confidence)) {
    return;
  }
  const meta = document.createElement("span");
  meta.className = "recognition-meta";
  const score = document.createElement("span");
  score.className = "recognition-badge confidence";
  score.textContent = t("annotation.confidence", { value: Math.round(confidence * 100) });
  meta.append(score);
  cell.append(meta);
}

function sortedGdtDimensions(items) {
  return [...items]
    .map((hit) => normalizeRecognizedGdtCategory(hit))
    .sort((a, b) => (Number(a.bubble_number) || 0) - (Number(b.bubble_number) || 0));
}

function normalizeRecognizedGdtCategory(hit) {
  if (!hit || typeof hit !== "object") {
    return hit;
  }
  if (["radius", "radius_tolerance"].includes(hit.category) && /\bTHRU\b/i.test(hit.text || "")) {
    const match = String(hit.text || "").match(/(\d+(?:[.,]\d+)?)\s*(THRU(?:\s+[A-Z]+)*)/i);
    if (match) {
      const nominal = match[1].replace(",", ".");
      const note = match[2].replace(/\s+/g, " ").toUpperCase();
      hit.text = `⌀${nominal} ${note}`;
      hit.category = "hole";
      hit.annotation_type = "hole";
      hit.nominal = nominal;
      hit.unit = hit.unit || "mm";
      hit.properties = { ...(hit.properties || {}), hole_type: "plain", hole_depth_type: "thru", hole_note: note };
    }
  }
  if (hit.category === "inferred_diameter") {
    hit.category = "diameter";
    hit.annotation_type = hit.annotation_type || "diameter";
  }
  const legacyQuantityCategories = {
    quantity_linear: "linear",
    quantity_linear_tolerance: "linear_tolerance",
    quantity_diameter: "diameter",
    quantity_diameter_tolerance: "diameter_tolerance",
    quantity_radius: "radius",
    quantity_radius_tolerance: "radius_tolerance",
  };
  if (legacyQuantityCategories[hit.category]) {
    hit.category = legacyQuantityCategories[hit.category];
  }
  const diameterNominal = String(hit.nominal || "").trim();
  const misreadDiameter = diameterNominal.match(/^0([1-9]\d{0,3}\.\d{3})$/);
  if (hit.category === "diameter" && misreadDiameter && String(hit.text || "").trim() === diameterNominal) {
    hit.nominal = misreadDiameter[1];
    hit.text = `⌀${misreadDiameter[1]}`;
    hit.annotation_type = hit.annotation_type || "diameter";
  }
  if (hit.category === "angularity") {
    hit.category = "inclination";
  }
  if (hit.category === "circular_runout") {
    hit.category = "runout";
  }
  if (hit.category === "geometric_datum_chain") {
    hit.category = "geometric_tolerance";
    hit.annotation_type = "geometric_tolerance";
  }
  const gdtConfig = annotationTypeConfig("geometric_tolerance");
  const symbol = hit.gdt_symbol || gdtSymbolFromText(hit.text);
  const symbolCategory = symbol ? gdtConfig?.symbolToCategory?.[symbol] : "";
  if (symbolCategory) {
    hit.category = symbolCategory;
    hit.annotation_type = "geometric_tolerance";
  }
  return hit;
}

function createAdjustButton(direction, disabled, onClick) {
  const button = document.createElement("button");
  button.className = "adjust-order-button";
  button.type = "button";
  button.disabled = disabled;
  button.textContent = direction === "up" ? "↑" : "↓";
  button.setAttribute("aria-label", direction === "up" ? "上移编号" : "下移编号");
  button.title = direction === "up" ? "上移编号" : "下移编号";
  button.addEventListener("click", (event) => {
    event.stopPropagation();
    onClick();
  });
  return button;
}

function swapGdtBubbleNumber(index, direction) {
  currentGdtDimensions = sortedGdtDimensions(currentGdtDimensions);
  const targetIndex = index + direction;
  if (targetIndex < 0 || targetIndex >= currentGdtDimensions.length) {
    return;
  }
  captureAnnotationHistory();
  const [moved] = currentGdtDimensions.splice(index, 1);
  currentGdtDimensions.splice(targetIndex, 0, moved);
  renumberGdtDimensions(currentGdtDimensions);
  renderGdtTable(currentGdtDimensions);
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  window.requestAnimationFrame(() => {
    highlightGdtSelection(moved.bubble_number);
    scrollGdtRowIntoView(moved.bubble_number);
  });
}

function renumberGdtDimensions(items) {
  const remappedPositions = new Map();
  const numberMap = new Map();
  items.forEach((hit, index) => {
    const oldNumber = hit.bubble_number;
    const nextNumber = index + 1;
    numberMap.set(String(oldNumber), nextNumber);
    if (bubbleDragState.has(oldNumber)) {
      remappedPositions.set(nextNumber, bubbleDragState.get(oldNumber));
    }
    hit.bubble_number = nextNumber;
  });
  bubbleDragState.clear();
  remappedPositions.forEach((position, bubbleNumber) => bubbleDragState.set(bubbleNumber, position));
  selectedAnnotationNumbers = new Set(
    [...selectedAnnotationNumbers].map((number) => String(numberMap.get(String(number)) ?? number))
  );
  if (selectedBubbleNumber !== null) {
    selectedBubbleNumber = numberMap.get(String(selectedBubbleNumber)) ?? null;
  }
  if (activeAnnotationResizeNumber !== null) {
    activeAnnotationResizeNumber = numberMap.get(String(activeAnnotationResizeNumber)) ?? null;
  }
  const remappedDraggingBubbles = [...draggingBubbles]
    .map((number) => numberMap.get(String(number)))
    .filter((number) => number !== undefined);
  draggingBubbles.clear();
  remappedDraggingBubbles.forEach((number) => draggingBubbles.add(number));
}

function normalizeBubbleSortRules(rules) {
  const allowed = new Set(DEFAULT_BUBBLE_SORT_RULES);
  const normalized = [];
  for (const rule of Array.isArray(rules) ? rules : []) {
    if (allowed.has(rule) && !normalized.includes(rule)) {
      normalized.push(rule);
    }
  }
  for (const rule of DEFAULT_BUBBLE_SORT_RULES) {
    if (!normalized.includes(rule)) {
      normalized.push(rule);
    }
  }
  return normalized;
}

function openBubbleSortModal() {
  if (!bubbleSortModal || !bubbleSortRuleList) {
    return;
  }
  draftBubbleSortRules = normalizeBubbleSortRules(bubbleSortRules);
  renderBubbleSortModal();
  bubbleSortModal.hidden = false;
}

function closeBubbleSortModal() {
  if (bubbleSortModal) {
    bubbleSortModal.hidden = true;
  }
}

function resetBubbleSortModal() {
  draftBubbleSortRules = [...DEFAULT_BUBBLE_SORT_RULES];
  renderBubbleSortModal();
}

function renderBubbleSortModal() {
  renderBubbleSortRules();
  renderBubbleSortPreview();
}

function renderBubbleSortRules() {
  bubbleSortRuleList.replaceChildren();
  draftBubbleSortRules.forEach((rule, index) => {
    const item = document.createElement("div");
    item.className = "bubble-sort-rule-item";
    item.draggable = true;
    item.dataset.index = String(index);
    item.addEventListener("dragstart", (event) => startBubbleSortRuleDrag(event, index));
    item.addEventListener("dragover", (event) => previewBubbleSortRuleDrop(event, index));
    item.addEventListener("dragleave", () => item.classList.remove("drag-over"));
    item.addEventListener("drop", (event) => dropBubbleSortRule(event, index));
    item.addEventListener("dragend", clearBubbleSortRuleDragState);
    const grip = document.createElement("span");
    grip.className = "bubble-sort-rule-grip";
    grip.textContent = "⠿";

    const order = document.createElement("span");
    order.className = "bubble-sort-rule-order";
    order.textContent = String(index + 1);

    const label = document.createElement("strong");
    label.textContent = t(BUBBLE_SORT_RULE_DEFS[rule].labelKey);

    const actions = document.createElement("div");
    actions.className = "bubble-sort-rule-actions";
    const up = createBubbleSortRuleButton("↑", "modal.bubbleSortMoveUp", index === 0, () => moveBubbleSortRule(index, -1));
    const down = createBubbleSortRuleButton("↓", "modal.bubbleSortMoveDown", index === draftBubbleSortRules.length - 1, () => moveBubbleSortRule(index, 1));
    actions.append(up, down);

    item.append(grip, order, label, actions);
    bubbleSortRuleList.append(item);
  });
}

function startBubbleSortRuleDrag(event, index) {
  draggingBubbleSortRuleIndex = index;
  event.dataTransfer.effectAllowed = "move";
  event.dataTransfer.setData("text/plain", String(index));
  event.currentTarget.classList.add("is-dragging");
}

function previewBubbleSortRuleDrop(event, index) {
  event.preventDefault();
  if (draggingBubbleSortRuleIndex === null || draggingBubbleSortRuleIndex === index) {
    return;
  }
  event.dataTransfer.dropEffect = "move";
  document.querySelectorAll(".bubble-sort-rule-item.drag-over").forEach((item) => {
    if (item !== event.currentTarget) {
      item.classList.remove("drag-over");
    }
  });
  event.currentTarget.classList.add("drag-over");
}

function dropBubbleSortRule(event, targetIndex) {
  event.preventDefault();
  const sourceIndex = draggingBubbleSortRuleIndex ?? Number(event.dataTransfer.getData("text/plain"));
  if (!Number.isInteger(sourceIndex) || sourceIndex === targetIndex) {
    clearBubbleSortRuleDragState();
    return;
  }
  moveBubbleSortRuleToIndex(sourceIndex, targetIndex);
  clearBubbleSortRuleDragState();
}

function clearBubbleSortRuleDragState() {
  draggingBubbleSortRuleIndex = null;
  document.querySelectorAll(".bubble-sort-rule-item.is-dragging, .bubble-sort-rule-item.drag-over").forEach((item) => {
    item.classList.remove("is-dragging", "drag-over");
  });
}

function createBubbleSortRuleButton(text, labelKey, disabled, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text;
  button.disabled = disabled;
  button.setAttribute("aria-label", t(labelKey));
  button.title = t(labelKey);
  button.addEventListener("click", (event) => {
    event.stopPropagation();
    onClick();
  });
  return button;
}

function moveBubbleSortRule(index, direction) {
  const target = index + direction;
  if (target < 0 || target >= draftBubbleSortRules.length) {
    return;
  }
  moveBubbleSortRuleToIndex(index, target);
}

function moveBubbleSortRuleToIndex(index, target) {
  if (index < 0 || target < 0 || index >= draftBubbleSortRules.length || target >= draftBubbleSortRules.length) {
    return;
  }
  const [rule] = draftBubbleSortRules.splice(index, 1);
  draftBubbleSortRules.splice(target, 0, rule);
  renderBubbleSortModal();
}

function applyBubbleSortRules() {
  const sorted = sortedByBubbleSortRules(currentGdtDimensions, draftBubbleSortRules);
  const changed = sorted.some((hit, index) => Number(hit.bubble_number) !== index + 1);
  bubbleSortRules = normalizeBubbleSortRules(draftBubbleSortRules);
  closeBubbleSortModal();
  if (!changed) {
    scheduleAnnotationStateSave();
    return;
  }
  captureAnnotationHistory();
  const selectedHits = currentGdtDimensions.filter((hit) => selectedAnnotationNumbers.has(String(hit.bubble_number)));
  currentGdtDimensions = sorted;
  renumberGdtDimensions(currentGdtDimensions);
  selectedAnnotationNumbers = new Set(selectedHits.map((hit) => String(hit.bubble_number)));
  renderGdtTable(currentGdtDimensions);
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
}

function sortedByBubbleSortRules(items, rules) {
  const normalizedRules = normalizeBubbleSortRules(rules);
  const originalIndex = new Map(items.map((hit, index) => [hit, index]));
  return [...items].sort((a, b) => {
    for (const rule of normalizedRules) {
      const result = compareByBubbleSortRule(a, b, rule);
      if (result !== 0) {
        return result;
      }
    }
    return (Number(a.bubble_number) || 0) - (Number(b.bubble_number) || 0)
      || (originalIndex.get(a) || 0) - (originalIndex.get(b) || 0);
  });
}

function compareByBubbleSortRule(a, b, rule) {
  if (rule === "category") {
    return categorySortIndex(a) - categorySortIndex(b);
  }
  if (rule === "top_to_bottom") {
    return comparePositionValue(a, b, "y");
  }
  if (rule === "left_to_right") {
    return comparePositionValue(a, b, "x");
  }
  return 0;
}

function categorySortIndex(hit) {
  const group = categoryFilterGroupForHit(hit);
  const index = CATEGORY_FILTER_GROUPS.findIndex((item) => item.key === group);
  return index === -1 ? CATEGORY_FILTER_GROUPS.length : index;
}

function comparePositionValue(a, b, axis) {
  const pageDiff = (Number(a.page) || 1) - (Number(b.page) || 1);
  if (pageDiff !== 0) {
    return pageDiff;
  }
  const aCenter = hitSortCenter(a);
  const bCenter = hitSortCenter(b);
  const key = axis === "y" ? 1 : 0;
  const aValue = Number.isFinite(aCenter[key]) ? aCenter[key] : Number.POSITIVE_INFINITY;
  const bValue = Number.isFinite(bCenter[key]) ? bCenter[key] : Number.POSITIVE_INFINITY;
  return aValue - bValue;
}

function hitSortCenter(hit) {
  if (hit?.bbox?.length === 4) {
    return [(Number(hit.bbox[0]) + Number(hit.bbox[2])) / 2, (Number(hit.bbox[1]) + Number(hit.bbox[3])) / 2];
  }
  return [Number.POSITIVE_INFINITY, Number.POSITIVE_INFINITY];
}

function renderBubbleSortPreview() {
  if (!bubbleSortPreviewBody) {
    return;
  }
  const sorted = sortedByBubbleSortRules(currentGdtDimensions, draftBubbleSortRules);
  const changedCount = sorted.reduce((count, hit, index) => count + (Number(hit.bubble_number) !== index + 1 ? 1 : 0), 0);
  if (bubbleSortTotal) {
    bubbleSortTotal.textContent = t("modal.bubbleSortTotal", { count: currentGdtDimensions.length });
  }
  if (bubbleSortChangeCount) {
    bubbleSortChangeCount.textContent = t("modal.bubbleSortChangeCount", { count: changedCount });
  }
  if (bubbleSortApply) {
    bubbleSortApply.disabled = currentGdtDimensions.length === 0;
  }
  bubbleSortPreviewBody.replaceChildren();
  sorted.forEach((hit, index) => {
    const row = document.createElement("tr");
    const [x, y] = hitSortCenter(hit);
    for (const value of [
      hit.bubble_number,
      index + 1,
      t(CATEGORY_FILTER_GROUPS.find((group) => group.key === categoryFilterGroupForHit(hit))?.labelKey || "modal.typeNote"),
      Number.isFinite(x) && Number.isFinite(y) ? `(${Math.round(x)}, ${Math.round(y)})` : "-",
      hit.text || "",
    ]) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    bubbleSortPreviewBody.append(row);
  });
}

function currentAnnotationNumbers() {
  return visibleGdtDimensions().map((hit) => String(hit.bubble_number));
}

function visibleGdtDimensions() {
  const rows = sortedGdtDimensions(currentGdtDimensions);
  if (hiddenCategories.size === 0) {
    return rows;
  }
  return rows.filter((hit) => !hiddenCategories.has(categoryFilterGroupForHit(hit)));
}

function isNoteAnnotation(hit) {
  const type = normalizeAnnotationType(hit?.annotation_type || annotationTypeFromCategory(hit?.category, hit?.text));
  return type === "note";
}

function selectedNoteActionHits() {
  const selected = new Set([...selectedAnnotationNumbers].map(String));
  let hits = currentGdtDimensions.filter((hit) => selected.has(String(hit.bubble_number)));
  if (!hits.length && selectedBubbleNumber !== null) {
    const active = currentGdtDimensions.find((hit) => String(hit.bubble_number) === String(selectedBubbleNumber));
    if (active) hits = [active];
  }
  return hits;
}

function noteOcrLines(hit) {
  const lines = getAnnotationProperty(hit, "ocr_lines", []);
  if (!Array.isArray(lines)) return [];
  return lines.filter((line) => line && String(line.text || "").trim() && Array.isArray(line.bbox) && line.bbox.length === 4);
}

function updateAnnotationBulkControls() {
  const total = visibleGdtDimensions().length;
  const selectedCount = selectedAnnotationNumbers.size;
  if (annotationSelectModeButton) {
    annotationSelectModeButton.classList.toggle("active", annotationBulkSelectMode);
    annotationSelectModeButton.setAttribute("aria-pressed", String(annotationBulkSelectMode));
    annotationSelectModeButton.disabled = total === 0;
  }
  if (annotationBubbleSortRuleButton) {
    annotationBubbleSortRuleButton.disabled = total === 0;
  }
  if (annotationBulkGageButton) {
    // The bulk-gage modal groups all annotations by category, so the
    // button should be enabled whenever the drawing has any annotations.
    annotationBulkGageButton.disabled = total === 0;
  }
  if (annotationExportExcelButton) {
    annotationExportExcelButton.disabled = !currentJobId;
  }
  const noteActionHits = selectedNoteActionHits();
  if (annotationSplitNoteButton) {
    annotationSplitNoteButton.disabled = !(
      noteActionHits.length === 1
      && isNoteAnnotation(noteActionHits[0])
    );
  }
  if (annotationMergeNotesButton) {
    annotationMergeNotesButton.disabled = !(
      noteActionHits.length >= 2
      && noteActionHits.every(isNoteAnnotation)
      && new Set(noteActionHits.map((hit) => hit.page)).size === 1
    );
  }
  if (annotationBulkBar) {
    annotationBulkBar.hidden = !annotationBulkSelectMode;
  }
  if (annotationSelectedCount) {
    annotationSelectedCount.textContent = t("annotation.selectedCount", { count: selectedCount });
  }
  if (annotationSelectAllButton) {
    const allSelected = total > 0 && selectedCount === total;
    annotationSelectAllButton.textContent = allSelected
      ? t("annotation.clearSelection")
      : t("annotation.selectAll", { count: total });
    annotationSelectAllButton.disabled = total === 0;
  }
  if (annotationDeleteSelectedButton) {
    annotationDeleteSelectedButton.textContent = t("annotation.deleteSelected", { count: selectedCount });
    annotationDeleteSelectedButton.disabled = selectedCount === 0;
  }
}

function setAnnotationBulkSelectMode(enabled) {
  annotationBulkSelectMode = Boolean(enabled);
  if (!annotationBulkSelectMode) {
    selectedAnnotationNumbers.clear();
    hideBulkGageMenu();
  }
  renderGdtTable(currentGdtDimensions);
}

function toggleAnnotationRowSelection(bubbleNumber, selected) {
  const key = String(bubbleNumber);
  if (selected) {
    selectedAnnotationNumbers.add(key);
  } else {
    selectedAnnotationNumbers.delete(key);
  }
  updateAnnotationBulkControls();
}

function toggleSelectAllAnnotations() {
  const numbers = currentAnnotationNumbers();
  if (numbers.length > 0 && selectedAnnotationNumbers.size === numbers.length) {
    selectedAnnotationNumbers.clear();
  } else {
    selectedAnnotationNumbers = new Set(numbers);
  }
  renderGdtTable(currentGdtDimensions);
}

const NOTE_ITEM_START_PATTERN = /^\s*(?:\(?\d{1,3}\s*[.、)）]|[（(]\d{1,3}[）)]|[一二三四五六七八九十]+[、.)）]|[①②③④⑤⑥⑦⑧⑨⑩]|[-•·▪])\s*/;

function openNoteSplitModal() {
  const [hit] = selectedNoteActionHits();
  const lines = hit && isNoteAnnotation(hit) ? noteOcrLines(hit) : [];
  if (!hit || lines.length < 2 || !noteSplitModal || !noteSplitLines) {
    currentStatusKey = null;
    statusText.textContent = t("annotation.splitNoteUnavailable");
    return;
  }
  currentSplitNote = hit;
  noteSplitLines.replaceChildren();
  lines.forEach((line, index) => {
    const row = document.createElement("label");
    row.className = "note-split-line";
    const boundary = document.createElement("input");
    boundary.type = "checkbox";
    boundary.dataset.lineIndex = String(index);
    boundary.checked = index === 0 || NOTE_ITEM_START_PATTERN.test(String(line.text || ""));
    boundary.disabled = index === 0;
    const marker = document.createElement("span");
    marker.className = "note-split-boundary";
    marker.textContent = t("annotation.splitFromLine");
    const text = document.createElement("span");
    text.className = "note-split-text";
    text.textContent = String(line.text || "").trim();
    row.append(boundary, marker, text);
    noteSplitLines.append(row);
  });
  noteSplitModal.hidden = false;
  noteSplitLines.querySelector("input:not(:disabled)")?.focus();
}

function closeNoteSplitModal() {
  if (noteSplitModal) noteSplitModal.hidden = true;
  currentSplitNote = null;
}

function confirmNoteSplit() {
  if (!currentSplitNote || !noteSplitLines) return;
  const lines = noteOcrLines(currentSplitNote);
  const boundaries = new Set(
    [...noteSplitLines.querySelectorAll('input[type="checkbox"]')]
      .filter((input) => input.checked)
      .map((input) => Number(input.dataset.lineIndex)),
  );
  const groups = [];
  let group = [];
  lines.forEach((line, index) => {
    if (boundaries.has(index) && group.length) {
      groups.push(group);
      group = [];
    }
    group.push(line);
  });
  if (group.length) groups.push(group);
  if (groups.length < 2) {
    statusText.textContent = t("annotation.splitNeedsBoundary");
    return;
  }

  const source = currentSplitNote;
  const ordered = sortedGdtDimensions(currentGdtDimensions);
  const sourceIndex = ordered.indexOf(source);
  if (sourceIndex === -1) {
    closeNoteSplitModal();
    return;
  }
  captureAnnotationHistory();
  const replacements = groups.map((linesGroup, index) => buildManualNoteFromLines(source, linesGroup, `split-${index + 1}`));
  ordered.splice(sourceIndex, 1, ...replacements);
  currentGdtDimensions = ordered;
  renumberGdtDimensions(currentGdtDimensions);
  selectedAnnotationNumbers.clear();
  selectedBubbleNumber = replacements[0].bubble_number;
  closeNoteSplitModal();
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  statusText.textContent = t("annotation.splitComplete", { count: replacements.length });
  window.requestAnimationFrame(() => selectGdtRow(replacements[0].bubble_number));
}

function compareAnnotationReadingOrder(first, second) {
  if (first.page !== second.page) return first.page - second.page;
  return (first.bbox?.[1] || 0) - (second.bbox?.[1] || 0)
    || (first.bbox?.[0] || 0) - (second.bbox?.[0] || 0);
}

function nextNoteOnSamePage(hit) {
  if (!hit || !isNoteAnnotation(hit)) return null;
  const notes = currentGdtDimensions
    .filter((candidate) => candidate.page === hit.page && isNoteAnnotation(candidate))
    .sort(compareAnnotationReadingOrder);
  const index = notes.indexOf(hit);
  return index >= 0 ? notes[index + 1] || null : null;
}

function mergeSelectedNotes() {
  return mergeNotes(selectedNoteActionHits());
}

function mergeNotes(hits) {
  if (
    hits.length < 2
    || !hits.every(isNoteAnnotation)
    || new Set(hits.map((hit) => hit.page)).size !== 1
  ) {
    statusText.textContent = t("annotation.mergeNotesUnavailable");
    return false;
  }
  if (!window.confirm(t("annotation.mergeNotesConfirm", { count: hits.length }))) return false;
  captureAnnotationHistory();
  const selected = new Set(hits);
  const ordered = sortedGdtDimensions(currentGdtDimensions);
  const insertionIndex = Math.min(...hits.map((hit) => ordered.indexOf(hit)).filter((index) => index >= 0));
  const readingOrder = [...hits].sort(compareAnnotationReadingOrder);
  const mergedLines = readingOrder.flatMap(noteOcrLines);
  const merged = buildManualNote(
    readingOrder[0],
    readingOrder.map((hit) => String(hit.text || "").trim()).filter(Boolean).join("\n"),
    unionAnnotationBbox(readingOrder),
    mergedLines,
    "merge",
  );
  for (const hit of hits.slice(1)) bubbleDragState.delete(hit.bubble_number);
  currentGdtDimensions = ordered.filter((hit) => !selected.has(hit));
  currentGdtDimensions.splice(insertionIndex, 0, merged);
  renumberGdtDimensions(currentGdtDimensions);
  selectedAnnotationNumbers = new Set([String(merged.bubble_number)]);
  selectedBubbleNumber = merged.bubble_number;
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  statusText.textContent = t("annotation.mergeNotesComplete", { count: hits.length });
  window.requestAnimationFrame(() => selectGdtRow(merged.bubble_number));
  return true;
}

function buildManualNoteFromLines(source, lines, suffix) {
  const text = lines.map((line) => String(line.text || "").trim()).filter(Boolean).join(" ");
  return buildManualNote(source, text, unionAnnotationBbox(lines), lines, suffix);
}

function buildManualNote(source, text, bbox, lines, suffix) {
  const resolvedBbox = bbox.length === 4 ? bbox : [...(source.bbox || [])];
  const properties = {
    ...(source.properties || {}),
    characteristic_id: manualCharacteristicId(suffix),
    normalized_text: text.replace(/\s+/g, " ").trim(),
    review_status: "confirmed",
    polygon: bboxPolygon(resolvedBbox),
    ocr_lines: lines,
  };
  return {
    ...source,
    text,
    source_text: text,
    nominal: text,
    upper: null,
    lower: null,
    unit: null,
    annotation_type: "note",
    bbox: resolvedBbox,
    manual: true,
    properties,
  };
}

function unionAnnotationBbox(items) {
  const boxes = items.map((item) => item?.bbox).filter((bbox) => Array.isArray(bbox) && bbox.length === 4);
  if (!boxes.length) return [];
  return [
    Math.min(...boxes.map((bbox) => Number(bbox[0]))),
    Math.min(...boxes.map((bbox) => Number(bbox[1]))),
    Math.max(...boxes.map((bbox) => Number(bbox[2]))),
    Math.max(...boxes.map((bbox) => Number(bbox[3]))),
  ];
}

function bboxPolygon(bbox) {
  if (!Array.isArray(bbox) || bbox.length !== 4) return [];
  return [[bbox[0], bbox[1]], [bbox[2], bbox[1]], [bbox[2], bbox[3]], [bbox[0], bbox[3]]];
}

function manualCharacteristicId(suffix) {
  const random = globalThis.crypto?.randomUUID?.() || Math.random().toString(36).slice(2);
  return `manual-note-${suffix}-${random}`;
}

function renumberAllAnnotations() {
  if (!currentGdtDimensions.length) {
    return;
  }
  captureAnnotationHistory();
  const selectedHits = currentGdtDimensions.filter((hit) => selectedAnnotationNumbers.has(String(hit.bubble_number)));
  currentGdtDimensions = sortedGdtDimensions(currentGdtDimensions);
  renumberGdtDimensions(currentGdtDimensions);
  selectedAnnotationNumbers = new Set(selectedHits.map((hit) => String(hit.bubble_number)));
  renderGdtTable(currentGdtDimensions);
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
}

function hideBulkGageMenu() {
  if (!annotationBulkGageMenu || !annotationBulkGageButton) {
    return;
  }
  annotationBulkGageMenu.hidden = true;
  annotationBulkGageButton.setAttribute("aria-expanded", "false");
}

function toggleBulkGageMenu() {
  if (!annotationBulkGageMenu || !annotationBulkGageButton || selectedAnnotationNumbers.size === 0) {
    statusText.textContent = t("annotation.selectFirst");
    return;
  }
  const nextHidden = !annotationBulkGageMenu.hidden;
  annotationBulkGageMenu.hidden = nextHidden;
  annotationBulkGageButton.setAttribute("aria-expanded", String(!nextHidden));
}

function applyBulkGage() {
  if (!selectedAnnotationNumbers.size) {
    statusText.textContent = t("annotation.selectFirst");
    return;
  }
  captureAnnotationHistory();
  const selected = new Set([...selectedAnnotationNumbers].map(String));
  const nextGage = annotationBulkGageSelect?.value || null;
  currentGdtDimensions.forEach((hit) => {
    if (selected.has(String(hit.bubble_number))) {
      hit.gage = nextGage;
    }
  });
  hideBulkGageMenu();
  renderGdtTable(currentGdtDimensions);
  scheduleAnnotationStateSave();
}

// ---------------------------------------------------------------------------
// Bulk gage modal — assign gages by annotation category
// ---------------------------------------------------------------------------

function bulkGageLabelKey(category) {
  return BULK_GAGE_CATEGORY_LABEL_KEYS[category] || null;
}

function bulkGageDefaultGage(category) {
  return BULK_GAGE_DEFAULT_BY_CATEGORY[category] || "";
}

function bulkGageIconSvg() {
  return `
    <svg viewBox="0 0 32 24" aria-hidden="true">
      <path d="M2 7h28M5 3v13a4 4 0 0 0 4 4h1M19 11v5a4 4 0 0 1-4 4h-2"></path>
      <rect x="15" y="4" width="8" height="7" rx="1"></rect>
      <path d="M18 4V2M22 4V2M25 7v3M28 7v2"></path>
    </svg>
  `;
}

function buildBulkGageRows() {
  if (!bulkGageList) return [];
  const grouped = new Map();
  for (const hit of currentGdtDimensions || []) {
    const category = categoryFilterGroupForHit(hit);
    if (!grouped.has(category)) {
      grouped.set(category, {
        category,
        labelKey: bulkGageLabelKey(category),
        defaultGage: bulkGageDefaultGage(category),
        currentGages: new Set(),
        count: 0,
      });
    }
    const entry = grouped.get(category);
    entry.count += 1;
    if (hit.gage) entry.currentGages.add(hit.gage);
  }
  return [...grouped.values()].sort((a, b) => a.category.localeCompare(b.category));
}

function renderBulkGageRows() {
  if (!bulkGageList) return;
  bulkGageList.replaceChildren();
  const rows = buildBulkGageRows();
  rows.forEach((row) => {
    const wrapper = document.createElement("div");
    wrapper.className = "bulk-gage-row";
    wrapper.dataset.category = row.category;

    const icon = document.createElement("div");
    icon.className = "bulk-gage-row-icon";
    icon.innerHTML = bulkGageIconSvg();
    wrapper.appendChild(icon);

    const body = document.createElement("div");
    body.className = "bulk-gage-row-body";

    const titleLine = document.createElement("div");
    titleLine.className = "bulk-gage-row-title";
    const labelText = row.labelKey ? t(row.labelKey) : row.category;
    titleLine.append(document.createTextNode(labelText));
    body.appendChild(titleLine);

    const select = document.createElement("select");
    select.className = "bulk-gage-row-select";
    select.dataset.category = row.category;

    const unsetOption = document.createElement("option");
    unsetOption.value = "";
    unsetOption.textContent = t("modal.gageUnset");
    select.appendChild(unsetOption);

    for (const opt of BULK_GAGE_OPTIONS) {
      const optionEl = document.createElement("option");
      optionEl.value = opt.value;
      optionEl.textContent = t(opt.labelKey);
      select.appendChild(optionEl);
    }

    // Decide initial value: existing unique gage → keep; otherwise default by category
    let initial = "";
    if (row.currentGages.size === 1) {
      initial = [...row.currentGages][0];
    } else if (row.currentGages.size === 0) {
      initial = row.defaultGage;
    }
    select.value = initial;

    select.addEventListener("change", () => {
      updateBulkGageRowStatus(wrapper, select);
      updateBulkGageProgress();
    });

    body.appendChild(select);
    wrapper.appendChild(body);

    const statusTag = document.createElement("div");
    statusTag.className = "bulk-gage-row-status-tag";
    const statusBadge = document.createElement("span");
    statusBadge.className = "bulk-gage-row-status";
    statusBadge.textContent = t("bulkGage.pending");
    statusTag.appendChild(statusBadge);
    wrapper.appendChild(statusTag);

    updateBulkGageRowStatus(wrapper, select);
    bulkGageList.appendChild(wrapper);
  });
  updateBulkGageProgress();
  if (bulkGageEmpty) bulkGageEmpty.hidden = rows.length > 0;
}

function updateBulkGageRowStatus(rowEl, selectEl) {
  const configured = Boolean(selectEl.value);
  rowEl.classList.toggle("is-configured", configured);
  const badge = rowEl.querySelector(".bulk-gage-row-status");
  if (badge) {
    badge.textContent = configured ? t("bulkGage.applied") : t("bulkGage.pending");
  }
}

function updateBulkGageProgress() {
  if (!bulkGageList || !bulkGageProgressSet || !bulkGageProgressTotal) return;
  const rows = bulkGageList.querySelectorAll(".bulk-gage-row");
  let configured = 0;
  rows.forEach((row) => {
    const select = row.querySelector("select");
    if (select && select.value) configured += 1;
  });
  bulkGageProgressSet.textContent = String(configured);
  bulkGageProgressTotal.textContent = String(rows.length);
}

function openBulkGageModal() {
  if (!bulkGageModal) return;
  if (!currentGdtDimensions || currentGdtDimensions.length === 0) {
    currentStatusKey = null;
    statusText.textContent = t("bulkGage.emptyDrawing");
    return;
  }
  hideBulkGageMenu();
  renderBulkGageRows();
  bulkGageModal.hidden = false;
  window.requestAnimationFrame(() => bulkGageApply?.focus());
}

function closeBulkGageModal() {
  if (bulkGageModal) bulkGageModal.hidden = true;
}

function applyBulkGageFromModal() {
  if (!bulkGageList || !currentGdtDimensions?.length) {
    closeBulkGageModal();
    return;
  }
  const selections = new Map();
  bulkGageList.querySelectorAll(".bulk-gage-row").forEach((row) => {
    const select = row.querySelector("select");
    if (!select) return;
    selections.set(row.dataset.category, select.value || null);
  });
  if (selections.size === 0) {
    closeBulkGageModal();
    return;
  }
  let updatedCount = 0;
  captureAnnotationHistory();
  currentGdtDimensions.forEach((hit) => {
    const next = selections.get(categoryFilterGroupForHit(hit));
    if (next === undefined) return;
    if ((hit.gage || null) !== next) {
      hit.gage = next;
      updatedCount += 1;
    }
  });
  if (updatedCount > 0) {
    renderGdtTable(currentGdtDimensions);
    scheduleAnnotationStateSave();
  }
  closeBulkGageModal();
  currentStatusKey = null;
  statusText.textContent = t("bulkGage.appliedToast", { count: updatedCount });
}

function buildCategoryFilterGroupMap() {
  const map = new Map();
  for (const [typeKey, config] of Object.entries(ANNOTATION_TYPE_CONFIG || {})) {
    const groupKey = config.category || typeKey;
    map.set(groupKey, groupKey);
    for (const subtype of flattenAnnotationSubtypes(config.subtypes || [])) {
      if (subtype) {
        map.set(subtype, groupKey);
      }
    }
  }
  return map;
}

function flattenAnnotationSubtypes(subtypes) {
  const values = [];
  for (const item of subtypes) {
    if (Array.isArray(item)) {
      values.push(item[0]);
    } else if (item && Array.isArray(item.options)) {
      values.push(...flattenAnnotationSubtypes(item.options));
    } else if (item?.value) {
      values.push(item.value);
    }
  }
  return values;
}

function categoryFilterGroupForHit(hit) {
  const category = hit?.category || "other";
  return CATEGORY_FILTER_GROUP_ALIASES[category] || CATEGORY_FILTER_GROUP_MAP.get(category) || category;
}

function categoryGroupLabel(hit) {
  const groupKey = categoryFilterGroupForHit(hit);
  const group = CATEGORY_FILTER_GROUPS.find((item) => item.key === groupKey);
  return group ? t(group.labelKey) : categoryLabel(hit?.category || groupKey);
}

function currentCategoryFilterGroups() {
  const counts = new Map();
  for (const hit of currentGdtDimensions) {
    const groupKey = categoryFilterGroupForHit(hit);
    counts.set(groupKey, (counts.get(groupKey) || 0) + 1);
  }
  return CATEGORY_FILTER_GROUPS
    .filter((group) => counts.has(group.key))
    .map((group) => ({ ...group, count: counts.get(group.key) || 0 }));
}

function openCategoryFilterModal() {
  if (!categoryFilterModal || !categoryFilterList) {
    return;
  }
  renderCategoryFilterList();
  categoryFilterModal.hidden = false;
}

function closeCategoryFilterModal() {
  if (categoryFilterModal) {
    categoryFilterModal.hidden = true;
  }
}

function renderCategoryFilterList() {
  const groups = currentCategoryFilterGroups();
  categoryFilterList.replaceChildren();
  if (categoryFilterCurrentCount) {
    categoryFilterCurrentCount.textContent = t("modal.categoryFilterCurrentCount", { count: groups.length });
  }
  for (const group of groups) {
    const item = document.createElement("label");
    item.className = "category-filter-card";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.value = group.key;
    input.checked = !hiddenCategories.has(group.key);
    input.addEventListener("change", updateCategoryFilterPreviewState);

    const symbol = document.createElement("span");
    symbol.className = "category-filter-symbol";
    symbol.textContent = group.symbol;

    const text = document.createElement("span");
    text.className = "category-filter-text";
    const title = document.createElement("strong");
    title.textContent = t(group.labelKey);
    const description = document.createElement("small");
    description.textContent = t(group.descriptionKey);
    text.append(title, description);

    const count = document.createElement("span");
    count.className = "category-filter-count";
    count.textContent = String(group.count);

    const hiddenBadge = document.createElement("span");
    hiddenBadge.className = "category-filter-hidden-badge";
    hiddenBadge.textContent = t("modal.categoryFilterHiddenBadge");

    item.append(input, symbol, text, count, hiddenBadge);
    categoryFilterList.append(item);
  }
  updateCategoryFilterPreviewState();
}

function resetCategoryFilterModal() {
  hiddenCategories.clear();
  setCategoryFilterModalChecks(true);
  renderGdtTable(currentGdtDimensions);
}

function setCategoryFilterModalChecks(checked) {
  categoryFilterList?.querySelectorAll("input[type=checkbox]").forEach((checkbox) => {
    checkbox.checked = checked;
  });
  updateCategoryFilterPreviewState();
}

function updateCategoryFilterPreviewState() {
  const hiddenLabels = [];
  categoryFilterList?.querySelectorAll(".category-filter-card").forEach((item) => {
    const checkbox = item.querySelector("input[type=checkbox]");
    const hidden = Boolean(checkbox && !checkbox.checked);
    item.classList.toggle("is-hidden", hidden);
    if (hidden) {
      hiddenLabels.push(item.querySelector(".category-filter-text strong")?.textContent || checkbox.value);
    }
  });
  if (!categoryFilterHiddenList) {
    return;
  }
  categoryFilterHiddenList.replaceChildren();
  if (!hiddenLabels.length) {
    const empty = document.createElement("span");
    empty.className = "category-filter-hidden-empty";
    empty.textContent = t("modal.categoryFilterNoneHidden");
    categoryFilterHiddenList.append(empty);
    return;
  }
  for (const label of hiddenLabels) {
    const chip = document.createElement("span");
    chip.className = "category-filter-hidden-chip";
    chip.textContent = label;
    categoryFilterHiddenList.append(chip);
  }
}

function applyCategoryFilterModal() {
  hiddenCategories.clear();
  categoryFilterList.querySelectorAll("input[type=checkbox]").forEach((checkbox) => {
    if (!checkbox.checked) {
      hiddenCategories.add(checkbox.value);
    }
  });
  closeCategoryFilterModal();
  renderGdtTable(currentGdtDimensions);
}

function deleteSelectedAnnotations() {
  if (!selectedAnnotationNumbers.size) {
    return false;
  }
  const selected = new Set([...selectedAnnotationNumbers].map(String));
  const hits = currentGdtDimensions.filter((hit) => selected.has(String(hit.bubble_number)));
  if (!hits.length || !confirm(t("annotation.deleteSelectedConfirm", { count: hits.length }))) {
    return false;
  }
  captureAnnotationHistory();
  for (const hit of hits) {
    removeAnnotationHit(hit);
  }
  selectedAnnotationNumbers.clear();
  compactAnnotationBubbleNumbers();
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  return true;
}

function selectGdtRow(bubbleNumber) {
  activateTab("gdt");
  highlightGdtSelection(bubbleNumber);
  scrollGdtRowIntoView(bubbleNumber);
}

function selectBubbleFromRow(bubbleNumber) {
  highlightGdtSelection(bubbleNumber);
  if (currentView !== "bubble") {
    currentView = "bubble";
    viewOriginalButton.classList.remove("active");
    viewOcrButton.classList.add("active");
    document.body.classList.add("show-overlay-controls");
    renderPreviews(currentArtifacts, currentGdtDimensions);
    window.requestAnimationFrame(() => scrollBubbleIntoView(bubbleNumber));
    return;
  }
  scrollBubbleIntoView(bubbleNumber);
}

function openEditModalForBubble(bubbleNumber) {
  const index = currentGdtDimensions.findIndex((item) => String(item.bubble_number) === String(bubbleNumber));
  if (index === -1) return false;
  openEditModal(index, currentGdtDimensions[index]);
  return true;
}
window.openEditModalForBubble = openEditModalForBubble;

function highlightGdtSelection(bubbleNumber) {
  selectedBubbleNumber = bubbleNumber;
  document.querySelectorAll("#gdt-table-body tr").forEach((row) => {
    const selected = row.dataset.bubbleNumber === String(bubbleNumber);
    row.classList.toggle("selected-row", selected);
    row.setAttribute("aria-selected", String(selected));
    row.draggable = selected && !annotationBulkSelectMode;
  });
  document.querySelectorAll(".bubble-callout").forEach((bubble) => {
    bubble.classList.toggle("selected-bubble", bubble.dataset.bubbleNumber === String(bubbleNumber));
  });
  document.querySelectorAll(".dimension-highlight").forEach((highlight) => {
    highlight.classList.toggle("selected-highlight", highlight.dataset.bubbleNumber === String(bubbleNumber));
  });
  updateAnnotationBulkControls();
}

function startAnnotationRowDrag(event, hit, row) {
  if (!row.classList.contains("selected-row") || annotationBulkSelectMode) {
    event.preventDefault();
    return;
  }
  window.clearTimeout(annotationRowHoverTimer);
  annotationRowHoverTimer = null;
  draggingAnnotationRowHit = hit;
  event.dataTransfer.effectAllowed = "move";
  event.dataTransfer.setData("text/plain", String(hit.bubble_number));
  row.classList.add("is-dragging");
}

function previewAnnotationRowDrop(event, targetHit, row) {
  if (!draggingAnnotationRowHit || draggingAnnotationRowHit === targetHit) {
    return;
  }
  event.preventDefault();
  event.dataTransfer.dropEffect = "move";
  clearAnnotationRowDropIndicators(row);
  row.classList.remove("drag-over-before", "drag-over-after");
  const before = event.clientY < row.getBoundingClientRect().top + row.offsetHeight / 2;
  row.classList.add(before ? "drag-over-before" : "drag-over-after");
}

function dropAnnotationRow(event, targetHit, row) {
  if (!draggingAnnotationRowHit || draggingAnnotationRowHit === targetHit) {
    clearAnnotationRowDragState();
    return;
  }
  event.preventDefault();
  const before = event.clientY < row.getBoundingClientRect().top + row.offsetHeight / 2;
  const ordered = sortedGdtDimensions(currentGdtDimensions);
  const movedHit = draggingAnnotationRowHit;
  const originalIndex = ordered.indexOf(movedHit);
  ordered.splice(originalIndex, 1);
  let targetIndex = ordered.indexOf(targetHit);
  if (!before) {
    targetIndex += 1;
  }
  if (targetIndex === originalIndex) {
    clearAnnotationRowDragState();
    return;
  }
  captureAnnotationHistory();
  const selectedHits = currentGdtDimensions.filter((hit) => selectedAnnotationNumbers.has(String(hit.bubble_number)));
  const activeHit = currentGdtDimensions.find((hit) => String(hit.bubble_number) === String(selectedBubbleNumber)) || movedHit;
  ordered.splice(targetIndex, 0, movedHit);
  currentGdtDimensions = ordered;
  renumberGdtDimensions(currentGdtDimensions);
  selectedAnnotationNumbers = new Set(selectedHits.map((hit) => String(hit.bubble_number)));
  selectedBubbleNumber = activeHit.bubble_number;
  clearAnnotationRowDragState();
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  currentStatusKey = null;
  statusText.textContent = t("annotation.reordered");
  window.requestAnimationFrame(() => {
    highlightGdtSelection(movedHit.bubble_number);
    scrollGdtRowIntoView(movedHit.bubble_number);
  });
}

function clearAnnotationRowDropIndicators(except = null) {
  document.querySelectorAll("#gdt-table-body tr.drag-over-before, #gdt-table-body tr.drag-over-after").forEach((row) => {
    if (row !== except) {
      row.classList.remove("drag-over-before", "drag-over-after");
    }
  });
}

function clearAnnotationRowDragState() {
  draggingAnnotationRowHit = null;
  document.querySelectorAll("#gdt-table-body tr.is-dragging, #gdt-table-body tr.drag-over-before, #gdt-table-body tr.drag-over-after").forEach((row) => {
    row.classList.remove("is-dragging", "drag-over-before", "drag-over-after");
  });
}

function previewBubbleHoverHighlight(bubbleNumber) {
  activateTab("gdt");
  document.querySelectorAll("#gdt-table-body tr").forEach((row) => {
    row.classList.toggle("selected-row", row.dataset.bubbleNumber === String(bubbleNumber));
  });
  document.querySelectorAll(".bubble-callout").forEach((bubble) => {
    bubble.classList.toggle("selected-bubble", bubble.dataset.bubbleNumber === String(bubbleNumber));
  });
  scrollGdtRowIntoView(bubbleNumber);
}

function clearBubbleHoverHighlight(bubbleNumber) {
  document.querySelectorAll("#gdt-table-body tr").forEach((row) => {
    if (row.dataset.bubbleNumber === String(bubbleNumber)) {
      row.classList.remove("selected-row");
    }
  });
  document.querySelectorAll(".bubble-callout").forEach((bubble) => {
    if (bubble.dataset.bubbleNumber === String(bubbleNumber)) {
      bubble.classList.remove("selected-bubble");
    }
  });
}

function scrollGdtRowIntoView(bubbleNumber) {
  const row = document.querySelector(`#gdt-table-body tr[data-bubble-number="${bubbleNumber}"]`);
  if (row) {
    row.scrollIntoView({ block: "center", inline: "nearest", behavior: "smooth" });
  }
}

function scrollBubbleIntoView(bubbleNumber) {
  const bubble = document.querySelector(`.bubble-callout[data-bubble-number="${bubbleNumber}"]`);
  if (!bubble) {
    return;
  }
  const figure = bubble.closest(".drawing-figure");
  if (!figure) {
    return;
  }
  const stage = figure.querySelector(".drawing-stage");
  const panX = Number.parseFloat(stage?.style.getPropertyValue("--pan-x")) || 0;
  const panY = Number.parseFloat(stage?.style.getPropertyValue("--pan-y")) || 0;
  const bubbleCenterX = bubble.offsetLeft + bubble.offsetWidth / 2;
  const bubbleCenterY = bubble.offsetTop + bubble.offsetHeight / 2;
  const maxX = Math.max(0, figure.scrollWidth - figure.clientWidth);
  const maxY = Math.max(0, figure.scrollHeight - figure.clientHeight);
  const targetX = bubbleCenterX + panX - figure.clientWidth / 2;
  const targetY = bubbleCenterY + panY - figure.clientHeight / 2;
  figure.scrollTo({
    left: Math.min(maxX, Math.max(0, targetX)),
    top: Math.min(maxY, Math.max(0, targetY)),
    behavior: "smooth",
  });
}

function renderCandidateTable(candidates) {
  candidateTableBody.replaceChildren();
  const sorted = [...candidates].sort((a, b) => {
    if (a.status !== b.status) return a.status === "selected" ? -1 : 1;
    if (b.score !== a.score) return b.score - a.score;
    return (a.page || 0) - (b.page || 0);
  });

  const reasonSeparator = currentLanguage === "zh" ? "；" : "; ";

  for (const candidate of sorted.slice(0, 250)) {
    const isSelected = candidate.status === "selected";
    const row = document.createElement("tr");
    row.className = isSelected ? "candidate-selected" : "candidate-rejected";

    const statusCell = document.createElement("td");
    statusCell.className = "cand-status";
    const statusBadge = document.createElement("span");
    statusBadge.className = `cand-badge ${isSelected ? "is-selected" : "is-rejected"}`;
    statusBadge.textContent = isSelected ? t("candidate.selected") : t("candidate.rejected");
    statusCell.append(statusBadge);

    const scoreCell = document.createElement("td");
    scoreCell.className = "cand-score";
    const scoreValue = candidate.score ?? "";
    scoreCell.textContent = String(scoreValue);
    scoreCell.title = `${t("table.score")}: ${scoreValue}`;

    const pageCell = document.createElement("td");
    pageCell.className = "cand-page";
    const pageValue = candidate.page ?? "";
    pageCell.textContent = String(pageValue);
    pageCell.title = `${t("table.page")}: ${pageValue}`;

    const textCell = document.createElement("td");
    textCell.className = "cand-text";
    const textValue = candidate.text ?? "";
    textCell.textContent = textValue;
    textCell.title = textValue;

    const categoryCell = document.createElement("td");
    categoryCell.className = "cand-category";
    const categoryText = categoryLabel(candidate.category) || "";
    if (categoryText) {
      const catPill = document.createElement("span");
      catPill.className = "cand-category-pill";
      catPill.textContent = categoryText;
      categoryCell.append(catPill);
    }

    const reasonCell = document.createElement("td");
    reasonCell.className = "cand-reason";
    const translatedReasons = (candidate.reasons || [])
      .map(translateCandidateReason)
      .filter(Boolean);
    if (translatedReasons.length) {
      reasonCell.title = translatedReasons.join(reasonSeparator);
      const reasonWrap = document.createElement("div");
      reasonWrap.className = "cand-reason-list";
      for (const reason of translatedReasons) {
        const chip = document.createElement("span");
        chip.className = "cand-reason-chip";
        chip.textContent = reason;
        reasonWrap.append(chip);
      }
      reasonCell.append(reasonWrap);
    }

    row.append(statusCell, scoreCell, pageCell, textCell, categoryCell, reasonCell);
    candidateTableBody.append(row);
  }
}

function renderOcrRaw(items) {
  ocrRawList.replaceChildren();
  const byPage = new Map();
  for (const item of items) {
    const page = item.page || 1;
    if (!byPage.has(page)) byPage.set(page, []);
    byPage.get(page).push(item);
  }

  for (const [page, pageItems] of [...byPage.entries()].sort((a, b) => a[0] - b[0])) {
    const details = document.createElement("details");
    details.open = page === 1;
    const summary = document.createElement("summary");
    summary.textContent = t("ocrRaw.summary", { page, count: pageItems.length });
    const list = document.createElement("ol");
    for (const item of pageItems.slice(0, 300)) {
      const li = document.createElement("li");
      const confidence = item.confidence == null ? "" : ` · ${(item.confidence * 100).toFixed(1)}%`;
      li.textContent = `${item.text}${confidence}`;
      list.append(li);
    }
    details.append(summary, list);
    ocrRawList.append(details);
  }
}

function categoryLabel(category) {
  return CATEGORY_LABELS[currentLanguage]?.[category] || category;
}

function gageLabel(gage) {
  if (!gage) return "-";
  const labelKey = GAGE_LABEL_KEYS[gage];
  if (!labelKey) return "-";
  const translated = t(labelKey);
  return translated || "-";
}

function setView(view) {
  currentView = view;
  viewOriginalButton.classList.toggle("active", view === "original");
  viewOcrButton.classList.toggle("active", view === "bubble");
  document.body.classList.toggle("show-overlay-controls", view === "bubble");
  applyManualSelectReadyState();
  renderPreviews(currentArtifacts, currentGdtDimensions);
}

function setZoom(nextZoom) {
  zoomLevel = clampZoom(nextZoom);
  zoomLabel.textContent = `${Math.round(zoomLevel * 100)}%`;
  document.querySelectorAll(".drawing-figure").forEach((figure) => {
    figure.style.setProperty("--zoom", zoomLevel);
    figure.querySelector(".drawing-stage")?.style.setProperty("--zoom", zoomLevel);
  });
  window.requestAnimationFrame(updateAllCanvasPanStates);
  requestBubbleRelayout();
}

function fitCanvasToViewport(mode = nextFitMode) {
  const figure = activeCanvasFigure || document.querySelector(".drawing-figure");
  const image = figure?.querySelector("img");
  if (!figure || !image) {
    return;
  }

  const ratio = image.naturalHeight && image.naturalWidth ? image.naturalHeight / image.naturalWidth : Number(figure.style.getPropertyValue("--source-ratio")) || 1;
  const baseWidth = figure.clientWidth;
  const baseHeight = baseWidth * ratio;
  const rotated = Math.abs(canvasRotation / 90) % 2 === 1;
  const rotatedWidth = rotated ? baseHeight : baseWidth;
  const rotatedHeight = rotated ? baseWidth : baseHeight;
  const widthZoom = figure.clientWidth / Math.max(1, rotatedWidth);
  const heightZoom = figure.clientHeight / Math.max(1, rotatedHeight);
  const nextZoom = mode === "width" ? widthZoom : heightZoom;
  setZoom(nextZoom);
  nextFitMode = mode === "width" ? "height" : "width";
  updateFitCanvasButton();
  window.requestAnimationFrame(() => {
    centerCanvasFigure(figure);
  });
}

function updateFitCanvasButton() {
  const isHeightMode = nextFitMode === "height";
  fitCanvasButton.setAttribute("aria-label", isHeightMode ? t("aria.fitHeight") : t("aria.fitWidth"));
  fitCanvasButton.setAttribute("title", isHeightMode ? t("aria.fitHeight") : t("aria.fitWidth"));
  fitCanvasButton.innerHTML = isHeightMode ? fitHeightIcon() : fitWidthIcon();
}

function fitHeightIcon() {
  return `
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <rect x="6" y="3" width="12" height="18" rx="2"></rect>
      <path d="M12 7v10M9 10l3-3 3 3M9 14l3 3 3-3"></path>
    </svg>
  `;
}

function fitWidthIcon() {
  return `
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <rect x="3" y="6" width="18" height="12" rx="2"></rect>
      <path d="M7 12h10M10 9l-3 3 3 3M14 9l3 3-3 3"></path>
    </svg>
  `;
}

function rotateCanvas() {
  canvasRotation = (canvasRotation + 90) % 360;
  document.querySelectorAll(".drawing-figure").forEach((figure) => {
    figure.style.setProperty("--rotation", `${canvasRotation}deg`);
    figure.querySelector(".drawing-stage")?.style.setProperty("--rotation", `${canvasRotation}deg`);
  });
  window.requestAnimationFrame(() => {
    updateAllCanvasPanStates();
    const currentFitMode = nextFitMode === "height" ? "width" : "height";
    fitCanvasToViewport(currentFitMode);
    requestBubbleRelayout();
  });
}

function centerCanvasFigure(figure) {
  figure.scrollTo({
    left: Math.max(0, (figure.scrollWidth - figure.clientWidth) / 2),
    top: Math.max(0, (figure.scrollHeight - figure.clientHeight) / 2),
    behavior: "smooth",
  });
}

function zoomCanvasAt(figure, nextZoom, clientX, clientY) {
  if (!figure) {
    setZoom(nextZoom);
    return;
  }
  const oldZoom = zoomLevel;
  const newZoom = clampZoom(nextZoom);
  if (newZoom === oldZoom) {
    return;
  }
  const rect = figure.getBoundingClientRect();
  const offsetX = clientX - rect.left;
  const offsetY = clientY - rect.top;
  const contentX = (figure.scrollLeft + offsetX) / oldZoom;
  const contentY = (figure.scrollTop + offsetY) / oldZoom;
  setZoom(newZoom);
  window.requestAnimationFrame(() => {
    figure.scrollLeft = Math.max(0, contentX * newZoom - offsetX);
    figure.scrollTop = Math.max(0, contentY * newZoom - offsetY);
    updateCanvasPanState(figure);
    requestBubbleRelayout();
  });
}

function zoomCanvasFromCenter(nextZoom) {
  const figure = activeCanvasFigure || document.querySelector(".drawing-figure");
  if (!figure) {
    setZoom(nextZoom);
    return;
  }
  const rect = figure.getBoundingClientRect();
  zoomCanvasAt(figure, nextZoom, rect.left + rect.width / 2, rect.top + rect.height / 2);
}

function clampZoom(value) {
  return Math.min(4, Math.max(0.25, Number(value) || 1));
}

function applyCanvasToggles() {
  document.body.classList.toggle("hide-bubbles", !toggleBubbles.checked);
  document.body.classList.toggle("hide-borders", !toggleBorders.checked);
  const diagnosticsVisible = Boolean(toggleDiagnostics?.checked);
  document.body.classList.toggle("hide-diagnostics", !diagnosticsVisible);
  if (diagnosticLegend) diagnosticLegend.hidden = !diagnosticsVisible;
}

function bindCanvasInteractions(figure) {
  if (figure.dataset.canvasBound === "true") {
    return;
  }
  figure.dataset.canvasBound = "true";
  figure.tabIndex = 0;
  figure.addEventListener("mouseenter", () => {
    activeCanvasFigure = figure;
    updateCanvasPanState(figure);
  });
  figure.addEventListener("focusin", () => {
    activeCanvasFigure = figure;
  });
  figure.addEventListener(
    "wheel",
    (event) => {
      cancelActionTooltip();
      event.preventDefault();
      // Scroll up = zoom in, scroll down = zoom out
      const factor = event.deltaY < 0 ? 1.12 : 1 / 1.12;
      zoomCanvasAt(figure, zoomLevel * factor, event.clientX, event.clientY);
    },
    { passive: false }
  );
  figure.addEventListener(
    "pointerdown",
    (event) => {
      if (!shouldStartManualAnnotationSelection(event)) {
        return;
      }
      event.stopImmediatePropagation();
      startManualAnnotationSelection(event, figure);
    },
    { capture: true }
  );
  figure.addEventListener("pointerdown", (event) => {
    cancelActionTooltip();
    updateCanvasPanState(figure);
    if (event.button === 0 && activeAnnotationResizeNumber !== null) {
      const interactiveTarget = event.target.closest(
        ".dimension-highlight, .annotation-resize-handle, .bubble-callout, .context-menu"
      );
      if (!interactiveTarget) {
        finishAnnotationBoxResize();
        return;
      }
    }
    if (
      event.button === 1
      || (
        event.button === 0
        && (!window.drawingOcrClickBalloonMode || isSpacePressed)
        && !event.target.closest(".bubble-callout, .context-menu")
      )
    ) {
      startCanvasPan(event, figure);
    }
  });
  figure.addEventListener("scroll", () => updateCanvasPanState(figure), { passive: true });
  window.requestAnimationFrame(() => updateCanvasPanState(figure));
}

function shouldStartManualAnnotationSelection(event) {
  return (
    !partialResultReadOnly
    && !recognitionRunning
    && event.button === 0
    && (event.shiftKey || manualAnnotationMode || Boolean(window.drawingOcrProtectedAreaMode))
  );
}

function startCanvasPan(event, figure) {
  cancelActionTooltip();
  event.preventDefault();
  activeCanvasFigure = figure;
  if (figure.setPointerCapture) {
    figure.setPointerCapture(event.pointerId);
  }
  const startX = event.clientX;
  const startY = event.clientY;
  const startScrollLeft = figure.scrollLeft;
  const startScrollTop = figure.scrollTop;
  const startPan = getCanvasPan(figure);
  const canScrollX = figure.scrollWidth > figure.clientWidth + 1;
  const canScrollY = figure.scrollHeight > figure.clientHeight + 1;
  figure.classList.add("is-panning");
  document.body.classList.add("canvas-panning");

  const onMove = (moveEvent) => {
    const dx = moveEvent.clientX - startX;
    const dy = moveEvent.clientY - startY;
    figure.dataset.panTouched = "true";
    if (canScrollX) {
      figure.scrollLeft = startScrollLeft - dx;
    } else {
      setCanvasPan(figure, startPan.x + dx, getCanvasPan(figure).y);
    }
    if (canScrollY) {
      figure.scrollTop = startScrollTop - dy;
    } else {
      setCanvasPan(figure, getCanvasPan(figure).x, startPan.y + dy);
    }
  };
  const onUp = () => {
    figure.classList.remove("is-panning");
    document.body.classList.remove("canvas-panning");
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    window.removeEventListener("pointercancel", onUp);
  };

  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);
}

function getCanvasPan(figure) {
  const stage = figure.querySelector(".drawing-stage");
  return {
    x: Number.parseFloat(stage?.style.getPropertyValue("--pan-x")) || 0,
    y: Number.parseFloat(stage?.style.getPropertyValue("--pan-y")) || 0,
  };
}

function setCanvasPan(figure, x, y) {
  const stage = figure.querySelector(".drawing-stage");
  if (!stage) {
    return;
  }
  stage.style.setProperty("--pan-x", `${Math.round(x)}px`);
  stage.style.setProperty("--pan-y", `${Math.round(y)}px`);
}

function startManualAnnotationSelection(event, figure) {
  const stage = figure.querySelector(".drawing-stage");
  const image = stage?.querySelector("img");
  const artifact = artifactForFigure(figure);
  if (!stage || !image || !artifact) {
    currentStatusKey = null;
    statusText.textContent = t("manual.canvasNotReady");
    return;
  }
  event.preventDefault();
  event.stopPropagation();
  activeCanvasFigure = figure;
  currentView = "bubble";
  viewOriginalButton.classList.remove("active");
  viewOcrButton.classList.add("active");
  document.body.classList.add("show-overlay-controls", "manual-selecting");

  const isProtectedAreaDraw = Boolean(window.drawingOcrProtectedAreaMode) && !manualAnnotationMode;
  const start = clientPointToImagePoint(event, image);
  const selection = document.createElement("span");
  selection.className = isProtectedAreaDraw
    ? "manual-selection-rect protected-area-selecting"
    : "manual-selection-rect";
  stage.append(selection);
  updateManualSelectionRect(selection, start, start);

  const onMove = (moveEvent) => {
    updateManualSelectionRect(selection, start, clientPointToImagePoint(moveEvent, image));
  };
  const onUp = async (upEvent) => {
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    window.removeEventListener("pointercancel", onUp);
    document.body.classList.remove("manual-selecting");

    const end = clientPointToImagePoint(upEvent, image);
    const rect = normalizedDisplayRect(start, end);
    selection.remove();
    if (rect.width < 8 || rect.height < 8) {
      currentStatusKey = null;
      statusText.textContent = t("manual.selectTooSmall");
      return;
    }
    if (isProtectedAreaDraw) {
      const sr = displayRectToSourceRect(artifact, image, rect);
      const bbox = [
        Math.round(sr.x),
        Math.round(sr.y),
        Math.round(sr.x + sr.width),
        Math.round(sr.y + sr.height),
      ];
      const idx = typeof window.addDrawingOcrProtectedArea === "function"
        ? window.addDrawingOcrProtectedArea(artifact.page, bbox, rect)
        : -1;
      const box = document.createElement("div");
      box.className = "protected-area-box";
      box.dataset.protectedAreaIdx = String(idx);
      box.style.left = `${rect.x}px`;
      box.style.top = `${rect.y}px`;
      box.style.width = `${rect.width}px`;
      box.style.height = `${rect.height}px`;
      box.innerHTML = '<span class="protected-area-tag">排除区</span><button type="button" class="protected-area-remove" title="移除此排除区">×</button>';
      box.querySelector(".protected-area-remove")?.addEventListener("click", (ev) => {
        ev.stopPropagation();
        box.remove();
        if (typeof window.removeDrawingOcrProtectedArea === "function") {
          window.removeDrawingOcrProtectedArea(idx);
        }
      });
      stage.append(box);
      currentStatusKey = null;
      statusText.textContent = `已添加排除区 #${Math.max(1, idx + 1)}，点击“应用重识别”生效。`;
      return;
    }
    if (await createManualAnnotationsFromSelection(artifact, image, rect)) {
      return;
    }
    const localOcrAdded = await createManualAnnotationsFromRegionOcr(artifact, image, rect);
    if (!localOcrAdded) {
      currentStatusKey = null;
      statusText.textContent = t("manual.noOcrInSelection");
      openManualAnnotationModal(artifact, image, rect, statusText.textContent || t("manual.entryHint"));
    }
  };

  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);
}

function updateManualSelectionRect(selection, start, end) {
  const rect = normalizedDisplayRect(start, end);
  selection.style.left = `${rect.x}px`;
  selection.style.top = `${rect.y}px`;
  selection.style.width = `${rect.width}px`;
  selection.style.height = `${rect.height}px`;
}

function normalizedDisplayRect(start, end) {
  const x1 = Math.min(start.x, end.x);
  const y1 = Math.min(start.y, end.y);
  const x2 = Math.max(start.x, end.x);
  const y2 = Math.max(start.y, end.y);
  return { x: x1, y: y1, width: x2 - x1, height: y2 - y1 };
}

function clientPointToImagePoint(event, image) {
  const stage = image.closest(".drawing-stage");
  const stageRect = stage?.getBoundingClientRect();
  if (!stage || !stageRect) {
    const rect = image.getBoundingClientRect();
    return {
      x: Math.max(0, Math.min(rect.width, event.clientX - rect.left)),
      y: Math.max(0, Math.min(rect.height, event.clientY - rect.top)),
    };
  }
  const width = image.clientWidth || image.naturalWidth || 1;
  const height = image.clientHeight || image.naturalHeight || 1;
  const centerX = stageRect.left + stageRect.width / 2;
  const centerY = stageRect.top + stageRect.height / 2;
  const dx = event.clientX - centerX;
  const dy = event.clientY - centerY;
  const radians = (-canvasRotation * Math.PI) / 180;
  const localX = width / 2 + dx * Math.cos(radians) - dy * Math.sin(radians);
  const localY = height / 2 + dx * Math.sin(radians) + dy * Math.cos(radians);
  return {
    x: Math.max(0, Math.min(width, localX)),
    y: Math.max(0, Math.min(height, localY)),
  };
}

function artifactForFigure(figure) {
  const page = figure.closest(".preview-item")?.dataset.page;
  return currentArtifacts.find((item) => String(item.page) === String(page));
}

async function createManualAnnotationsFromSelection(artifact, image, displayRect) {
  const sourceRect = displayRectToSourceRect(artifact, image, displayRect);
  const candidates = selectableOcrItemsInRect(artifact.page, sourceRect);
  if (candidates.length === 0) {
    return false;
  }
  return addManualAnnotationCandidates(candidates.map((item) => manualAnnotationHit(item, sourceRect)));
}

function manualAnnotationHit(item, sourceRect) {
  const sourceText = String(item.text || "").trim();
  const thruHole = sourceText.match(/^(?:(\d+)\s*[xX×]\s*)?[φΦøØ⌀]?\s*(\d+(?:[.,]\d+)?)\s*(THRU(?:\s+[A-Z]+)*)$/i);
  if (thruHole) {
    const quantity = thruHole[1] ? Number.parseInt(thruHole[1], 10) : null;
    const nominal = thruHole[2].replace(",", ".");
    const note = thruHole[3].replace(/\s+/g, " ").toUpperCase();
    return {
      page: item.page,
      text: `${quantity ? `${quantity}×` : ""}⌀${nominal} ${note}`,
      category: "hole",
      annotation_type: "hole",
      quantity,
      nominal,
      upper: null,
      lower: null,
      unit: "mm",
      properties: { hole_type: "plain", hole_depth_type: "thru", hole_note: note },
      bbox: manualAnnotationBbox(item, sourceRect),
      source_text: sourceText,
    };
  }
  return {
    page: item.page,
    text: sourceText,
    category: inferManualCategory(sourceText),
    nominal: null,
    upper: null,
    lower: null,
    unit: null,
    bbox: manualAnnotationBbox(item, sourceRect),
    source_text: sourceText,
  };
}

async function createManualAnnotationsFromRegionOcr(artifact, image, displayRect) {
  if (!currentJobId) {
    return false;
  }
  const sourceRect = displayRectToSourceRect(artifact, image, displayRect);
  if (sourceRect.width * sourceRect.height > 1200000) {
    currentStatusKey = null;
    statusText.textContent = t("manual.regionTooLarge");
    return false;
  }
  const stopProgress = showManualRegionOcrProgress(image.closest(".drawing-figure"));
  currentStatusKey = null;
  try {
    const response = await fetch(`/api/jobs/${currentJobId}/region-ocr`, {
      method: "POST",
      headers: _apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        page: artifact.page,
        bbox: [sourceRect.x, sourceRect.y, sourceRect.x + sourceRect.width, sourceRect.y + sourceRect.height],
      }),
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(apiErrorMessage(payload, t("errors.processFailed")));
    }
    if (payload.error) {
      statusText.textContent = payload.error;
      return false;
    }
    if (payload.diagnostics?.from_cache) {
      statusText.textContent = t("manual.localOcrCached");
    } else if (Number.isFinite(payload.diagnostics?.elapsed_ms)) {
      statusText.textContent = t("manual.localOcrDone", { time: (payload.diagnostics.elapsed_ms / 1000).toFixed(1) });
    }
    currentOcrItems.push(...(payload.ocr_items || []));
    const dimensions = (payload.gdt_dimensions || []).filter((hit) => !isAlreadyAnnotatedHit(hit));
    if (!dimensions.length) {
      statusText.textContent = t("manual.localOcrFallback");
      return false;
    }
    return addManualAnnotationCandidates(dimensions);
  } catch (error) {
    statusText.textContent = t("manual.localOcrFallback");
    return false;
  } finally {
    stopProgress();
  }
}

function showManualRegionOcrProgress(container) {
  const loading = document.createElement("span");
  loading.className = "manual-region-loading";
  document.body.append(loading);
  const startedAt = Date.now();
  const updatePosition = () => positionManualRegionLoading(loading, container);
  const update = () => {
    const elapsedSeconds = Math.floor((Date.now() - startedAt) / 1000);
    const text = t("manual.localOcrRunning", { seconds: elapsedSeconds });
    statusText.textContent = text;
    loading.textContent = text;
    updatePosition();
  };
  update();
  const intervalId = window.setInterval(update, 1000);
  window.addEventListener("resize", updatePosition);
  container?.addEventListener("scroll", updatePosition, { passive: true });
  return () => {
    window.clearInterval(intervalId);
    window.removeEventListener("resize", updatePosition);
    container?.removeEventListener("scroll", updatePosition);
    loading.remove();
  };
}

function positionManualRegionLoading(loading, container) {
  const rect = container?.getBoundingClientRect();
  if (!rect || rect.width <= 0 || rect.height <= 0) {
    loading.style.left = "50vw";
    loading.style.top = "50vh";
    return;
  }
  loading.style.left = `${rect.left + rect.width / 2}px`;
  loading.style.top = `${rect.top + rect.height / 2}px`;
}

async function addManualAnnotationCandidates(hits) {
  const available = hits.filter((hit) => !isAlreadyAnnotatedHit(hit));
  if (!available.length) {
    return false;
  }
  if (available.length === 1) {
    return addManualAnnotationHits(available);
  }
  const selected = await openManualCandidateModal(available);
  if (selected === null) {
    return true;
  }
  if (!selected.length) {
    currentStatusKey = null;
    statusText.textContent = t("manual.noCandidateSelected");
    return true;
  }
  addManualAnnotationHits(selected);
  return true;
}

function openManualCandidateModal(hits) {
  if (!manualCandidateModal || !manualCandidateList) {
    return Promise.resolve(hits);
  }
  pendingCandidateHits = hits;
  manualCandidateList.replaceChildren();
  hits.forEach((hit, index) => {
    const label = document.createElement("label");
    label.className = "candidate-item";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = true;
    checkbox.dataset.index = String(index);

    const text = document.createElement("span");
    text.className = "candidate-text";
    text.textContent = hit.text || hit.source_text || "-";
    text.title = text.textContent;

    const category = document.createElement("span");
    category.className = "candidate-category";
    category.textContent = categoryGroupLabel(hit);

    label.append(checkbox, text, category);
    manualCandidateList.append(label);
  });
  manualCandidateModal.hidden = false;
  candidateModalAdd?.focus();
  return new Promise((resolve) => {
    pendingCandidateResolve = resolve;
  });
}

function closeManualCandidateModal(result) {
  if (manualCandidateModal) {
    manualCandidateModal.hidden = true;
  }
  const resolve = pendingCandidateResolve;
  pendingCandidateResolve = null;
  pendingCandidateHits = [];
  manualCandidateList?.replaceChildren();
  if (resolve) {
    resolve(result);
  }
}

function confirmManualCandidateSelection() {
  const selected = [];
  manualCandidateList?.querySelectorAll("input[type='checkbox']").forEach((checkbox) => {
    if (!checkbox.checked) {
      return;
    }
    const hit = pendingCandidateHits[Number(checkbox.dataset.index)];
    if (hit) {
      selected.push(hit);
    }
  });
  closeManualCandidateModal(selected);
}

function addManualAnnotationHits(hits) {
  if (!hits.length) {
    return false;
  }
  captureAnnotationHistory();
  let nextNumber = nextBubbleNumber();
  const added = [];
  for (const hit of hits) {
    const category = hit.category || inferManualCategory(hit.text);
    const annotationType = hit.annotation_type || annotationTypeFromCategory(category, hit.text);
    const isGeometricTolerance = annotationType === "geometric_tolerance";
    const annotation = {
      bubble_number: nextNumber++,
      page: hit.page,
      text: hit.text,
      category,
      annotation_type: annotationType,
      gage: hit.gage || null,
      quantity: hit.quantity || null,
      nominal: hit.nominal || null,
      upper: hit.upper || null,
      lower: hit.lower || null,
      unit: hit.unit || null,
      gdt_symbol: isGeometricTolerance ? hit.gdt_symbol || gdtSymbolFromText(hit.text) || null : null,
      datums: isGeometricTolerance ? hit.datums || datumsFromText(hit.text) || null : null,
      modifier: isGeometricTolerance ? hit.modifier || null : null,
      bbox: [...hit.bbox],
      source_text: hit.source_text || hit.text,
      manual: true,
      properties: { ...(hit.properties || {}) },
    };
    currentGdtDimensions.push(annotation);
    added.push(annotation);
  }
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  currentStatusKey = null;
  statusText.textContent = t("manual.batchCreated", { count: added.length });
  window.requestAnimationFrame(() => {
    highlightGdtSelection(added[0].bubble_number);
    scrollGdtRowIntoView(added[0].bubble_number);
  });
  return true;
}

function isAlreadyAnnotatedHit(hit) {
  return currentGdtDimensions.some((existing) => {
    if (existing.page !== hit.page) {
      return false;
    }
    if (existing.bbox?.length === 4 && hit.bbox?.length === 4 && bboxOverlapRatio(existing.bbox, hit.bbox) > 0.55) {
      return true;
    }
    return normalizeAnnotationText(existing.source_text || existing.text) === normalizeAnnotationText(hit.source_text || hit.text);
  });
}

function displayRectToSourceRect(artifact, image, displayRect) {
  const sourceWidth = artifact.width || image.naturalWidth || 1;
  const sourceHeight = artifact.height || image.naturalHeight || 1;
  const displayWidth = image.clientWidth || image.naturalWidth || 1;
  const displayHeight = image.clientHeight || image.naturalHeight || 1;
  const scaleX = sourceWidth / Math.max(1, displayWidth);
  const scaleY = sourceHeight / Math.max(1, displayHeight);
  return {
    x: displayRect.x * scaleX,
    y: displayRect.y * scaleY,
    width: displayRect.width * scaleX,
    height: displayRect.height * scaleY,
  };
}

function selectableOcrItemsInRect(page, rect) {
  const selected = [];
  for (const item of currentOcrItems) {
    if (item.page !== page || !item.bbox || item.bbox.length !== 4) {
      continue;
    }
    if (!isLikelyDimensionText(item.text) || isAlreadyAnnotatedOcr(item)) {
      continue;
    }
    const [cx, cy] = bboxCenter(item.bbox);
    if (cx >= rect.x && cx <= rect.x + rect.width && cy >= rect.y && cy <= rect.y + rect.height) {
      selected.push(item);
    }
  }
  return selected.sort((a, b) => (a.bbox[1] - b.bbox[1]) || (a.bbox[0] - b.bbox[0]));
}

function manualAnnotationBbox(item, selectionRect) {
  const bbox = normalizedBbox(item.bbox);
  if (!shouldFixManualHorizontalBbox(item.text, bbox, selectionRect)) {
    return bbox;
  }
  const [cx, cy] = bboxCenter(bbox);
  const originalWidth = Math.max(1, bbox[2] - bbox[0]);
  const originalHeight = Math.max(1, bbox[3] - bbox[1]);
  const fixedHeight = Math.max(8, Math.min(originalHeight, originalWidth * 1.35));
  const fixedWidth = estimateHorizontalTextWidth(item.text, fixedHeight, originalHeight);
  return [
    roundBboxValue(cx - fixedWidth / 2),
    roundBboxValue(cy - fixedHeight / 2),
    roundBboxValue(cx + fixedWidth / 2),
    roundBboxValue(cy + fixedHeight / 2),
  ];
}

function normalizedBbox(bbox) {
  const x1 = Math.min(bbox[0], bbox[2]);
  const y1 = Math.min(bbox[1], bbox[3]);
  const x2 = Math.max(bbox[0], bbox[2]);
  const y2 = Math.max(bbox[1], bbox[3]);
  return [x1, y1, x2, y2].map(roundBboxValue);
}

function shouldFixManualHorizontalBbox(text, bbox, selectionRect) {
  const value = String(text || "").replace(/\s+/g, "");
  if (value.length < 3) {
    return false;
  }
  const width = Math.max(1, bbox[2] - bbox[0]);
  const height = Math.max(1, bbox[3] - bbox[1]);
  const selectionIsHorizontal = selectionRect.width > selectionRect.height * 1.15;
  return selectionIsHorizontal && height > width * 1.45;
}

function estimateHorizontalTextWidth(text, textHeight, fallbackWidth) {
  const value = String(text || "").replace(/\s+/g, "");
  const charUnits = Array.from(value).reduce((total, char) => {
    if (/[1Iil|]/.test(char)) return total + 0.42;
    if (/[+\-.,:]/.test(char)) return total + 0.36;
    if (/[()]/.test(char)) return total + 0.34;
    if (/[°]/.test(char)) return total + 0.45;
    return total + 0.62;
  }, 0);
  return Math.max(fallbackWidth, textHeight * Math.max(2.2, charUnits + 0.8));
}

function isAlreadyAnnotatedOcr(item) {
  const normalized = normalizeAnnotationText(item.text);
  return currentGdtDimensions.some((hit) => {
    if (hit.page !== item.page) {
      return false;
    }
    if (hit.bbox?.length === 4 && bboxOverlapRatio(hit.bbox, item.bbox) > 0.55) {
      return true;
    }
    return normalizeAnnotationText(hit.source_text || hit.text) === normalized;
  });
}

function isLikelyDimensionText(text) {
  const value = String(text || "").trim();
  if (!value || value.length > 48) {
    return false;
  }
  return /(?:[φΦøØRr]|M\d|±|\+\/-|[0-9]\s*(?:°|x|X|×)|\d+\.\d+|\d+\s*(?:\+|-|~|\/))/.test(value);
}

function inferManualCategory(text) {
  const value = String(text || "");
  if (/\bTHRU\b/i.test(value)) return "hole";
  if (/[φΦøØ]/.test(value)) return "diameter";
  if (/^\s*(?:\d+\s*[xX×]\s*)?R\s*\d/i.test(value)) return "radius";
  if (/°/.test(value)) return "angle";
  return "linear";
}

function normalizeAnnotationText(text) {
  return String(text || "").replace(/\s+/g, "").toLowerCase();
}

function bboxCenter(bbox) {
  return [(bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2];
}

function bboxOverlapRatio(a, b) {
  const left = Math.max(a[0], b[0]);
  const top = Math.max(a[1], b[1]);
  const right = Math.min(a[2], b[2]);
  const bottom = Math.min(a[3], b[3]);
  const area = Math.max(0, right - left) * Math.max(0, bottom - top);
  const bArea = Math.max(1, (b[2] - b[0]) * (b[3] - b[1]));
  return area / bArea;
}

function isTypingTarget(target) {
  return Boolean(target?.closest?.("input, textarea, select, [contenteditable='true']"));
}

function updateCanvasPanState(figure) {
  const canPan = figure.scrollWidth > figure.clientWidth + 1 || figure.scrollHeight > figure.clientHeight + 1;
  figure.classList.toggle("can-pan", canPan);
  centerCanvasIfUntouched(figure);
  return canPan;
}

function centerCanvasIfUntouched(figure) {
  if (figure.dataset.panTouched === "true") {
    return;
  }
  const stage = figure.querySelector(".drawing-stage");
  if (!stage) {
    return;
  }
  const panX = stage.offsetWidth < figure.clientWidth ? (figure.clientWidth - stage.offsetWidth) / 2 : 0;
  const panY = stage.offsetHeight < figure.clientHeight ? (figure.clientHeight - stage.offsetHeight) / 2 : 0;
  setCanvasPan(figure, panX, panY);
}

function updateAllCanvasPanStates() {
  document.querySelectorAll(".drawing-figure").forEach(updateCanvasPanState);
}

function applyManualSelectReadyState() {
  const isReady = (isShiftPressed || manualAnnotationMode) && currentArtifacts.length > 0 && !recognitionRunning && !partialResultReadOnly;
  document.body.classList.toggle("manual-select-ready", isReady);
  document.body.classList.toggle("manual-annotation-active", manualAnnotationMode && isReady);
  if (manualModeBanner) {
    manualModeBanner.hidden = !(manualAnnotationMode && isReady);
  }
  manualAnnotationToggle?.classList.toggle("active", manualAnnotationMode);
  manualAnnotationToggle?.setAttribute("aria-pressed", String(manualAnnotationMode));
  if (manualAnnotationToggle) {
    manualAnnotationToggle.disabled = currentArtifacts.length === 0 || recognitionRunning || partialResultReadOnly;
  }
}

function exitManualAnnotationMode() {
  if (!manualAnnotationMode) {
    return;
  }
  manualAnnotationMode = false;
  currentStatusKey = null;
  statusText.textContent = t("status.done");
  applyManualSelectReadyState();
}

viewOriginalButton.addEventListener("click", () => setView("original"));
viewOcrButton.addEventListener("click", () => setView("bubble"));
undoAnnotationButton?.addEventListener("click", undoAnnotationEdit);
redoAnnotationButton?.addEventListener("click", redoAnnotationEdit);
manualAnnotationToggle?.addEventListener("click", () => {
  if (currentArtifacts.length === 0 || recognitionRunning) {
    return;
  }
  manualAnnotationMode = !manualAnnotationMode;
  currentStatusKey = null;
  statusText.textContent = manualAnnotationMode ? t("manual.toolbarReady") : t("status.done");
  applyManualSelectReadyState();
});
manualModeExitButton?.addEventListener("click", () => {
  exitManualAnnotationMode();
});
zoomOutButton.addEventListener("click", () => zoomCanvasFromCenter(zoomLevel / 1.15));
zoomInButton.addEventListener("click", () => zoomCanvasFromCenter(zoomLevel * 1.15));
fitCanvasButton.addEventListener("click", () => fitCanvasToViewport());
rotateCanvasButton.addEventListener("click", rotateCanvas);
bubbleExportToggle?.addEventListener("click", (event) => {
  event.stopPropagation();
  toggleExportMenu();
});
bubbleExportPngButton?.addEventListener("click", () => exportBubbleDrawing("png"));
bubbleExportPdfButton?.addEventListener("click", () => exportBubbleDrawing("pdf"));
document.addEventListener("click", (event) => {
  if (!event.target.closest?.("#bubble-export-menu")) {
    hideExportMenu();
  }
});
toggleBubbles.addEventListener("change", () => {
  const previousState = cloneAnnotationState();
  previousState.show_bubbles = !toggleBubbles.checked;
  pushAnnotationHistorySnapshot(previousState);
  applyCanvasToggles();
  scheduleAnnotationStateSave();
});
toggleBorders.addEventListener("change", () => {
  const previousState = cloneAnnotationState();
  previousState.show_borders = !toggleBorders.checked;
  pushAnnotationHistorySnapshot(previousState);
  applyCanvasToggles();
  scheduleAnnotationStateSave();
});
toggleDiagnostics?.addEventListener("change", () => {
  window.localStorage.setItem("drawingOcrDiagnostics", String(toggleDiagnostics.checked));
  applyCanvasToggles();
});

function applyBubbleStyle() {
  const teardropBtn = document.getElementById("bubble-style-teardrop");
  const circleBtn = document.getElementById("bubble-style-circle");
  teardropBtn?.classList.toggle("active", bubbleStyle === "teardrop");
  circleBtn?.classList.toggle("active", bubbleStyle === "circle");
  // Update button titles for hover tooltips
  if (teardropBtn) teardropBtn.title = t("bubbleStyle.teardrop");
  if (circleBtn) circleBtn.title = t("bubbleStyle.circle");
  if (currentArtifacts.length > 0) {
    requestBubbleRelayout();
  }
}

function applyBubbleScale() {
  // Update the CSS variable on root element
  document.documentElement.style.setProperty("--bubble-scale", bubbleScale);
  // Update label - use "x" notation to differentiate from zoom percentage
  const bubbleSizeLabel = document.getElementById("bubble-size-label");
  if (bubbleSizeLabel) {
    bubbleSizeLabel.textContent = `${bubbleScale.toFixed(1)}x`;
  }
  // Re-render bubbles to update positions based on new scale
  if (currentArtifacts.length > 0) {
    requestBubbleRelayout();
  }
}

document.getElementById("bubble-style-teardrop")?.addEventListener("click", () => {
  if (bubbleStyle === "teardrop") {
    return;
  }
  captureAnnotationHistory();
  bubbleStyle = "teardrop";
  window.localStorage.setItem("drawingOcrBubbleStyle", bubbleStyle);
  applyBubbleStyle();
  scheduleAnnotationStateSave();
});

document.getElementById("bubble-style-circle")?.addEventListener("click", () => {
  if (bubbleStyle === "circle") {
    return;
  }
  captureAnnotationHistory();
  bubbleStyle = "circle";
  window.localStorage.setItem("drawingOcrBubbleStyle", bubbleStyle);
  applyBubbleStyle();
  scheduleAnnotationStateSave();
});

// Bubble size controls
document.getElementById("bubble-size-down")?.addEventListener("click", () => {
  const nextScale = Math.max(BUBBLE_SCALE_MIN, bubbleScale - BUBBLE_SCALE_STEP);
  if (nextScale === bubbleScale) {
    return;
  }
  captureAnnotationHistory();
  bubbleScale = nextScale;
  window.localStorage.setItem("drawingOcrBubbleScale", bubbleScale);
  applyBubbleScale();
  scheduleAnnotationStateSave();
});

document.getElementById("bubble-size-up")?.addEventListener("click", () => {
  const nextScale = Math.min(BUBBLE_SCALE_MAX, bubbleScale + BUBBLE_SCALE_STEP);
  if (nextScale === bubbleScale) {
    return;
  }
  captureAnnotationHistory();
  bubbleScale = nextScale;
  window.localStorage.setItem("drawingOcrBubbleScale", bubbleScale);
  applyBubbleScale();
  scheduleAnnotationStateSave();
});

toggleTopbarButton.addEventListener("click", toggleTopbar);
themeToggleButton.addEventListener("click", toggleTheme);
languageToggleButton.addEventListener("click", toggleLanguage);
window.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && historyLibraryModal && !historyLibraryModal.hidden) {
    event.preventDefault();
    closeHistoryLibrary();
    return;
  }
  if (event.key === "Escape" && feedbackOverlay && !feedbackOverlay.hidden) {
    event.preventDefault();
    closeFeedbackPanel();
    return;
  }
  if (isTypingTarget(event.target)) {
    return;
  }
  if (partialResultReadOnly) return;
  if (event.key === "Escape" && manualAnnotationMode) {
    event.preventDefault();
    exitManualAnnotationMode();
    return;
  }
  if (event.code === "Space") {
    event.preventDefault();
    isSpacePressed = true;
    document.body.classList.add("canvas-space-down");
    return;
  }
  if (event.key === "Shift") {
    isShiftPressed = true;
    applyManualSelectReadyState();
    return;
  }
  if ((event.key === "Delete" || event.key === "Backspace") && gdtEditModal.hidden && hasSelectedAnnotation()) {
    event.preventDefault();
    if (deleteSelectedAnnotation()) {
      hideContextMenu();
      hideRowTooltip();
    }
    return;
  }
  if (!(event.ctrlKey || event.metaKey)) {
    return;
  }
  if (event.key.toLowerCase() === "z") {
    event.preventDefault();
    if (event.shiftKey) {
      redoAnnotationEdit();
    } else {
      undoAnnotationEdit();
    }
    return;
  }
  if (event.key.toLowerCase() === "y") {
    event.preventDefault();
    redoAnnotationEdit();
    return;
  }
  if (event.key === "+" || event.key === "=") {
    event.preventDefault();
    zoomCanvasFromCenter(zoomLevel * 1.15);
  } else if (event.key === "-" || event.key === "_") {
    event.preventDefault();
    zoomCanvasFromCenter(zoomLevel / 1.15);
  } else if (event.key === "0") {
    event.preventDefault();
    zoomCanvasFromCenter(1);
  }
});

window.addEventListener("keyup", (event) => {
  if (event.code === "Space") {
    isSpacePressed = false;
    document.body.classList.remove("canvas-space-down");
  }
  if (event.key === "Shift") {
    isShiftPressed = false;
    applyManualSelectReadyState();
  }
});

window.addEventListener("blur", () => {
  isSpacePressed = false;
  isShiftPressed = false;
  document.body.classList.remove("canvas-space-down", "manual-select-ready", "manual-selecting");
  applyManualSelectReadyState();
});

document.querySelectorAll(".tab-button").forEach((button) => {
  button.addEventListener("click", () => {
    activateTab(button.dataset.tab);
  });
});

function activateTab(tab) {
  document.querySelectorAll(".tab-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === tab);
  });
  document.querySelectorAll(".tab-page").forEach((page) => {
    page.classList.toggle("active", page.dataset.tabPage === tab);
  });
}

function t(key, params = {}) {
  const dictionary = I18N[currentLanguage] || I18N.zh;
  const fallback = I18N.zh[key] || key;
  let text = dictionary[key] || fallback;
  for (const [name, value] of Object.entries(params)) {
    text = text.replaceAll(`{${name}}`, value);
  }
  return text;
}

function setStatus(key) {
  currentStatusKey = key;
  statusText.textContent = t(key);
}

function statusPresentationState(text) {
  const normalized = String(text || "").trim().toLowerCase();
  if (!normalized) {
    return "neutral";
  }
  if (/失败|错误|不支持|过大|未配置|超时|failed|error|unsupported|too large|timeout/.test(normalized)) {
    return "error";
  }
  if (/请|需要|未登录|无法|没有|required|please|cannot|no drawing|select a|choose a|log in|sign in|scan with wechat/.test(normalized)) {
    return "warning";
  }
  if (recognitionRunning || /正在|加载|处理中|识别中|上传中|保存中|\d+%|loading|processing|recognizing|uploading|saving/.test(normalized)) {
    return "processing";
  }
  if (/完成|成功|已创建|已删除|已缓存|complete|success|saved|created|deleted|cached/.test(normalized)) {
    return "success";
  }
  return "neutral";
}

function updateStatusPresentation(stateOverride = null) {
  if (!statusBanner || !statusText) {
    return;
  }
  const text = statusText.textContent?.trim() || "";
  const state = stateOverride || statusPresentationState(text);
  statusBanner.dataset.state = state;
  statusBanner.title = text;
  window.clearTimeout(statusSuccessTimer);
  if (state === "success") {
    const snapshot = text;
    statusSuccessTimer = window.setTimeout(() => {
      if (statusText.textContent?.trim() === snapshot && statusBanner.dataset.state === "success") {
        statusBanner.dataset.state = "neutral";
      }
    }, 3600);
  }
}

if (statusText) {
  new MutationObserver(() => updateStatusPresentation()).observe(statusText, {
    childList: true,
    characterData: true,
    subtree: true,
  });
  updateStatusPresentation();
}

function applyLanguage({ rerender = true } = {}) {
  const language = currentLanguage === "en" ? "en" : "zh";
  document.documentElement.lang = language === "en" ? "en" : "zh-CN";
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    if (element === statusText || element === idleHistoryCount) {
      return;
    }
    const value = t(element.dataset.i18n);
    if (element.dataset.i18nHtml === "1" || /[<&]/.test(value)) {
      element.innerHTML = value;
    } else {
      element.textContent = value;
    }
  });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((element) => {
    element.setAttribute("aria-label", t(element.dataset.i18nAriaLabel));
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.setAttribute("placeholder", t(element.dataset.i18nPlaceholder));
  });
  document.querySelectorAll("[data-i18n-title]").forEach((element) => {
    element.setAttribute("title", t(element.dataset.i18nTitle));
  });
  document.querySelectorAll("[data-i18n-tooltip]").forEach((element) => {
    element.dataset.tooltip = t(element.dataset.i18nTooltip);
  });
  document.querySelectorAll("[data-i18n-alt]").forEach((element) => {
    element.setAttribute("alt", t(element.dataset.i18nAlt));
  });
  document.title = language === "en" ? "Drawing OCR Workbench" : "Drawing OCR Workbench";
  languageToggleLabel.textContent = language === "en" ? "中" : "EN";
  if (languageToggleGlyph) {
    languageToggleGlyph.textContent = language === "en" ? "中" : "文";
  }
  languageToggleButton.setAttribute("aria-label", t("language.switch"));
  languageToggleButton.setAttribute("title", t("language.switch"));
  updateFitCanvasButton();
  rotateCanvasButton.setAttribute("aria-label", t("aria.rotateCanvas"));
  rotateCanvasButton.setAttribute("title", t("aria.rotateCanvas"));
  if (!fileInput?.files.length) {
    fileName.textContent = t("upload.placeholder");
    activeFileName.textContent = t("canvas.noFile");
  }
  if (currentStatusKey) {
    statusText.textContent = t(currentStatusKey);
  }
  applyTheme();
  applyTopbarState();
  applySidePanelState();
  applyBubbleStyle();
  refreshAnnotationSaveStatusText();
  updateAnnotationHistoryControls();
  if (gdtEditModal && !gdtEditModal.hidden) {
    applyAnnotationTypeFormState();
  }
  if (bubbleSortModal && !bubbleSortModal.hidden) {
    renderBubbleSortModal();
  }
  if (pdfPageModal && !pdfPageModal.hidden) {
    renderPdfPageSelection();
  }
  // Update modal category select options using CATEGORY_LABELS
  if (editCategory) {
    const categoryOptions = editCategory.querySelectorAll("option");
    categoryOptions.forEach((option) => {
      const label = CATEGORY_LABELS[currentLanguage]?.[option.value] || CATEGORY_LABELS.zh[option.value] || option.textContent;
      option.textContent = label;
    });
  }
  if (rerender && !recognitionRunning) {
    renderPreviews(currentArtifacts, currentGdtDimensions);
    renderGdtTable(currentGdtDimensions);
    renderCandidateTable(currentGdtCandidates.filter((item) => currentArtifacts.length <= 1 || item.page === currentPageNumber));
    renderOcrRaw(currentOcrItems.filter((item) => currentArtifacts.length <= 1 || item.page === currentPageNumber));
    setWorkflowState(document.body.classList.contains("recognition-complete") ? "done" : "idle", {
      summary: { gdt_dimensions: currentGdtDimensions.length },
    });
  }
  // `idleHistoryCount` is excluded from the data-i18n rewrite above (it's
  // a dynamic count, not a static label). Refresh it now so the suffix
  // re-renders in the active language ("（32）" vs "（none）").
  if (idleHistoryCount) {
    idleHistoryCount.textContent = historyTotal
      ? t("idle.historyCount", { count: historyTotal })
      : t("idle.historyEmptySuffix");
  }
}

function toggleLanguage() {
  currentLanguage = currentLanguage === "en" ? "zh" : "en";
  window.localStorage.setItem("drawingOcrLanguage", currentLanguage);
  applyLanguage();
}

function pageTitle(artifact) {
  const title = t("preview.pageTitle", { page: artifact.page });
  return artifact.preprocessed ? `${title} · ${t("preview.preprocessed")}` : title;
}

function translateJobMessage(message) {
  if (!message) {
    return "";
  }
  const knownMessages = {
    正在排队: "Queued",
    正在加载文件: "Loading file",
    正在识别: "Recognizing",
    正在导出: "Exporting",
    处理完成: "Processing complete",
  };
  return currentLanguage === "en" ? knownMessages[message] || message : message;
}

function translateCandidateReason(reason) {
  if (currentLanguage !== "en" || !reason) {
    return reason || "";
  }
  const knownReasons = {
    "匹配尺寸模式": "Matches dimension pattern",
    "匹配形位公差框": "Matches GD&T frame",
    "疑似坐标噪声": "Likely coordinate noise",
    "置信度过低": "Low confidence",
    "缺少上下文": "Missing context",
  };
  return knownReasons[reason] || reason;
}

function applyTheme() {
  const theme = currentTheme === "light" ? "light" : "dark";
  document.body.classList.toggle("theme-light", theme === "light");
  document.body.classList.toggle("theme-dark", theme === "dark");
  themeToggleButton.setAttribute("aria-label", theme === "light" ? t("theme.toDark") : t("theme.toLight"));
  themeToggleButton.setAttribute("title", theme === "light" ? t("theme.toDark") : t("theme.toLight"));
}

function toggleTheme() {
  currentTheme = currentTheme === "light" ? "dark" : "light";
  window.localStorage.setItem("drawingOcrTheme", currentTheme);
  applyTheme();
}

function applyTopbarState() {
  document.documentElement.style.setProperty("--topbar-height", `${topbarHeight}px`);
  appFrame.classList.toggle("topbar-collapsed", topbarCollapsed);
  toggleTopbarButton.setAttribute("aria-label", topbarCollapsed ? t("topbar.show") : t("topbar.hide"));
  toggleTopbarButton.textContent = topbarCollapsed ? "⌄" : "⌃";
}

function applySidePanelState() {
  sidePanelWidth = clampSidePanelWidth(sidePanelWidth);
  document.documentElement.style.setProperty("--side-panel-width", `${sidePanelWidth}px`);
  workspace.classList.toggle("side-collapsed", sidePanelCollapsed);
  toggleSidePanelButton.setAttribute("aria-label", sidePanelCollapsed ? t("sidePanel.show") : t("sidePanel.hide"));
  toggleSidePanelButton.setAttribute("aria-expanded", String(!sidePanelCollapsed));
  const isBottomDock = document.body.classList.contains("coss-dock-bottom");
  if (isBottomDock) {
    toggleSidePanelButton.textContent = sidePanelCollapsed ? "⌃" : "⌄";
  } else {
    toggleSidePanelButton.textContent = sidePanelCollapsed ? "‹" : "›";
  }
}

function toggleTopbar(event) {
  event?.stopPropagation();
  topbarCollapsed = !topbarCollapsed;
  window.localStorage.setItem("drawingOcrTopbarCollapsed", String(topbarCollapsed));
  applyTopbarState();
  requestBubbleRelayout();
  updateAllCanvasPanStates();
}

function toggleSidePanel(event) {
  event?.preventDefault();
  event?.stopPropagation();
  sidePanelCollapsed = !sidePanelCollapsed;
  window.localStorage.setItem("drawingOcrSidePanelCollapsed", String(sidePanelCollapsed));
  applySidePanelState();
  requestBubbleRelayout();
  updateAllCanvasPanStates();
}

function resetSidePanelWidth() {
  sidePanelCollapsed = false;
  sidePanelWidth = DEFAULT_SIDE_PANEL_WIDTH;
  window.localStorage.setItem("drawingOcrSidePanelCollapsed", "false");
  window.localStorage.setItem("drawingOcrSidePanelWidth", String(sidePanelWidth));
  applySidePanelState();
  requestBubbleRelayout();
}

function startSidePanelResize(event) {
  if (event.target.closest?.("#toggle-side-panel")) {
    return;
  }
  if (sidePanelCollapsed) {
    return;
  }
  event.preventDefault();
  sidePanelCollapsed = false;
  if (sideResizer.setPointerCapture) {
    sideResizer.setPointerCapture(event.pointerId);
  }
  sideResizer.classList.add("is-dragging");
  document.body.classList.add("resizing-panel");

  const onMove = (moveEvent) => {
    const workspaceRect = workspace.getBoundingClientRect();
    if (document.body.classList.contains("coss-dock-bottom")) {
      const nextHeight = Math.min(
        Math.round(workspaceRect.height * 0.62),
        Math.max(180, Math.round(workspaceRect.bottom - moveEvent.clientY - sideResizer.offsetHeight / 2)),
      );
      document.documentElement.style.setProperty("--bottom-panel-height", `${nextHeight}px`);
      window.localStorage.setItem("drawingOcrBottomPanelHeight", String(nextHeight));
      window.localStorage.setItem("drawingOcrSidePanelCollapsed", "false");
      applySidePanelState();
      requestBubbleRelayout();
      return;
    }
    sidePanelWidth = clampSidePanelWidth(workspaceRect.right - moveEvent.clientX - sideResizer.offsetWidth / 2);
    window.localStorage.setItem("drawingOcrSidePanelWidth", String(Math.round(sidePanelWidth)));
    window.localStorage.setItem("drawingOcrSidePanelCollapsed", "false");
    applySidePanelState();
    requestBubbleRelayout();
  };

  const onUp = () => {
    sideResizer.classList.remove("is-dragging");
    document.body.classList.remove("resizing-panel");
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    window.removeEventListener("pointercancel", onUp);
  };

  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);
}

function clampSidePanelWidth(width) {
  const maxWidth = Math.max(320, Math.round(window.innerWidth * 0.48));
  return Math.min(maxWidth, Math.max(260, width));
}

function requestBubbleRelayout() {
  window.requestAnimationFrame(() => {
    // Skip relayout while a bubble is being dragged to avoid destroying the drag target
    if (draggingBubbles.size > 0) return;
    document.querySelectorAll(".drawing-figure").forEach((figure) => {
      updateCanvasPanState(figure);
      const image = figure.querySelector("img");
      const stage = figure.querySelector(".drawing-stage");
      const artifact = currentArtifacts.find((item) => figure.closest(".preview-item")?.dataset.page === String(item.page));
      if (stage && image && artifact && currentView === "bubble") {
        placeBubbles(stage, image, artifact, currentGdtDimensions);
      }
    });
  });
}

// === GD&T Edit Modal Functions ===

function openManualAnnotationModal(artifact, image, displayRect, reason = "") {
  const sourceRect = displayRectToSourceRect(artifact, image, displayRect);
  const bubbleNumber = nextBubbleNumber();
  pendingManualAnnotation = {
    bubble_number: bubbleNumber,
    page: artifact.page,
    text: "",
    annotation_type: DEFAULT_ANNOTATION_TYPE,
    category: "linear",
    gage: null,
    quantity: null,
    nominal: null,
    upper: null,
    lower: null,
    unit: null,
    bbox: [
      sourceRect.x,
      sourceRect.y,
      sourceRect.x + sourceRect.width,
      sourceRect.y + sourceRect.height,
    ],
    source_text: "",
    manual: true,
  };
  currentEditingMode = "create";
  currentEditingIndex = -1;
  document.querySelector("#modal-title").textContent = t("modal.createTitle");
  setManualEntryHint(reason || t("manual.entryHint"));
  editBubbleNumber.value = bubbleNumber;
  populateAnnotationEditFields(pendingManualAnnotation);
  if (modalDialog) {
    modalDialog.style.left = "";
    modalDialog.style.top = "";
    modalDialog.style.right = "";
    modalDialog.style.bottom = "";
  }
  gdtEditModal.hidden = false;
  editDimensionText.focus();
}

window.addEventListener("drawing-ocr:click-drop-balloon", (event) => {
  if (partialResultReadOnly || recognitionRunning) {
    return;
  }
  const detail = event.detail || {};
  const figure = detail.figure || activeCanvasFigure || document.querySelector(".drawing-figure");
  const image = figure?.querySelector(".drawing-stage img") || figure?.querySelector("img");
  const artifact = figure ? artifactForFigure(figure) : null;
  if (!figure || !image || !artifact) {
    return;
  }
  currentView = "bubble";
  viewOriginalButton.classList.remove("active");
  viewOcrButton.classList.add("active");
  document.body.classList.add("show-overlay-controls");

  const imgW = image.clientWidth || image.naturalWidth || 1;
  const imgH = image.clientHeight || image.naturalHeight || 1;
  const half = Math.max(12, Math.min(imgW, imgH) * 0.016);
  let cx = imgW / 2;
  let cy = imgH / 2;
  if (Number.isFinite(detail.clientX) && Number.isFinite(detail.clientY)) {
    const pt = clientPointToImagePoint(detail, image);
    cx = pt.x;
    cy = pt.y;
  } else if (Array.isArray(detail.bbox) && detail.bbox.length === 4) {
    const scaleX = imgW / Math.max(1, artifact.width || image.naturalWidth || imgW);
    const scaleY = imgH / Math.max(1, artifact.height || image.naturalHeight || imgH);
    cx = ((detail.bbox[0] + detail.bbox[2]) / 2) * scaleX;
    cy = ((detail.bbox[1] + detail.bbox[3]) / 2) * scaleY;
  }
  const x = Math.max(0, Math.min(imgW - half * 2, cx - half));
  const y = Math.max(0, Math.min(imgH - half * 2, cy - half));
  const displayRect = {
    x,
    y,
    width: Math.min(half * 2, imgW - x),
    height: Math.min(half * 2, imgH - y),
  };
  openManualAnnotationModal(
    artifact,
    image,
    displayRect,
    currentLanguage === "en"
      ? "Click-to-drop balloon: enter dimension or tolerance and save."
      : "点击落泡速录：请直接输入尺寸/公差文本并保存。",
  );
});

function openEditModal(index, hit) {
  currentEditingMode = "edit";
  pendingManualAnnotation = null;
  currentEditingIndex = index;
  document.querySelector("#modal-title").textContent = t("modal.editTitle");
  setManualEntryHint("");
  editBubbleNumber.value = hit.bubble_number;
  populateAnnotationEditFields(hit);
  // Center modal dialog on open
  if (modalDialog) {
    modalDialog.style.left = "";
    modalDialog.style.top = "";
    modalDialog.style.right = "";
    modalDialog.style.bottom = "";
  }
  gdtEditModal.hidden = false;
  editDimensionText.focus();
}

function closeEditModal() {
  gdtEditModal.hidden = true;
  // Reset modal position to center on next open
  if (modalDialog) {
    modalDialog.style.left = "";
    modalDialog.style.top = "";
    modalDialog.style.right = "";
    modalDialog.style.bottom = "";
  }
  // Reset symbol quick input to collapsed state
  const symbolWrapper = document.querySelector(".symbol-quick-input");
  if (symbolWrapper) symbolWrapper.classList.remove("expanded");
  currentEditingIndex = -1;
  currentEditingMode = "edit";
  pendingManualAnnotation = null;
  setManualEntryHint("");
}

function setManualEntryHint(message) {
  if (!manualEntryHint) {
    return;
  }
  const text = (message || "").trim();
  manualEntryHint.hidden = !text;
  manualEntryHint.textContent = text;
}

function annotationProperties(hit) {
  return hit?.properties && typeof hit.properties === "object" ? hit.properties : {};
}

function getAnnotationProperty(hit, key, fallback = "") {
  const properties = annotationProperties(hit);
  if (properties[key] !== undefined && properties[key] !== null) {
    return properties[key];
  }
  if (hit?.[key] !== undefined && hit[key] !== null) {
    return hit[key];
  }
  return fallback;
}

function setFieldValue(field, value, type) {
  if (!field) {
    return;
  }
  if (type === "checkbox") {
    field.checked = Boolean(value);
    return;
  }
  field.value = value ?? "";
}

function fieldValue(field, type) {
  if (!field) {
    return null;
  }
  if (type === "checkbox") {
    return Boolean(field.checked);
  }
  return String(field.value || "").trim();
}

function populateAnnotationProperties(hit) {
  for (const fieldDef of ANNOTATION_PROPERTY_FIELD_DEFS) {
    const field = fieldDef.element();
    const fallback = fieldDef.defaultValue ?? (fieldDef.type === "checkbox" ? false : "");
    setFieldValue(field, getAnnotationProperty(hit, fieldDef.key, fallback), fieldDef.type);
  }
}

function collectAnnotationPropertiesFromForm(config) {
  const properties = {};
  for (const fieldDef of ANNOTATION_PROPERTY_FIELD_DEFS) {
    if (!config.fields[fieldDef.field]) {
      continue;
    }
    const value = fieldValue(fieldDef.element(), fieldDef.type);
    if (fieldDef.type === "checkbox") {
      if (value) {
        properties[fieldDef.key] = true;
      }
      continue;
    }
    if (value) {
      properties[fieldDef.key] = value;
    }
  }
  return properties;
}

function applyAnnotationProperties(hit, properties) {
  hit.properties = properties;
  for (const key of ANNOTATION_PROPERTY_KEYS) {
    delete hit[key];
  }
}

function clearStoredPolygon(hit) {
  if (hit?.properties && Object.prototype.hasOwnProperty.call(hit.properties, "polygon")) {
    delete hit.properties.polygon;
  }
  if (hit && Object.prototype.hasOwnProperty.call(hit, "polygon")) {
    delete hit.polygon;
  }
}

function markAnnotationConfirmed(hit) {
  if (!hit) return;
  hit.manual = true;
  hit.properties = { ...(hit.properties || {}), review_status: "confirmed" };
}

function saveEditModal() {
  const text = annotationTextForSave();
  if (!text) {
    currentStatusKey = null;
    statusText.textContent = t("manual.inputRequired");
    editDimensionText.focus();
    return;
  }

  if (currentEditingMode === "create") {
    if (!pendingManualAnnotation) return;
    captureAnnotationHistory();
    const hit = pendingManualAnnotation;
    applyAnnotationEditForm(hit, text);
    currentGdtDimensions.push(hit);
    finalizeAnnotationChange(hit.bubble_number);
    currentStatusKey = null;
    statusText.textContent = manualAnnotationMode ? t("manual.continueReady") : t("manual.created");
    closeEditModal();
    applyManualSelectReadyState();
    return;
  }

  if (currentEditingIndex === -1) return;
  const hit = currentGdtDimensions[currentEditingIndex];
  if (!hit) return;
  captureAnnotationHistory();

  applyAnnotationEditForm(hit, text);
  if (!hit.properties || typeof hit.properties !== "object") {
    hit.properties = {};
  }
  hit.properties.review_status = "confirmed";
  hit.properties.review_state = {
    ...(hit.properties.review_state || {}),
    status: "confirmed",
    edited_by_user: true,
  };

  finalizeAnnotationChange(hit.bubble_number);
  closeEditModal();
}

function populateAnnotationEditFields(hit) {
  const structurePanel = document.getElementById("edit-structure-evidence");
  const structureText = document.getElementById("edit-structure-evidence-text");
  const structure = getAnnotationProperty(hit, "structure_candidate", null);
  if (structurePanel && structureText) {
    structurePanel.hidden = !structure;
    structurePanel.open = Boolean(structure);
    const parts = Array.isArray(structure?.parts) ? structure.parts : [];
    structureText.textContent = structure ? [
      `${t("modal.structureBaseline")}: ${structure.baseline_text || "—"}`,
      `${t("modal.structureCandidate")}: ${structure.text || t("modal.structureFailed")}`,
      ...parts.map((part, index) => `${index + 1}. ${part.text || "?"}`),
    ].join("\n") : "";
  }
  normalizeRecognizedGdtCategory(hit);
  const annotationType = normalizeAnnotationType(hit.annotation_type || annotationTypeFromCategory(hit.category, hit.text));
  editAnnotationType.value = annotationType;
  if (editGage) {
    editGage.value = hit.gage || "";
  }
  editQuantity.value = hit.quantity || "";
  editNominal.value = hit.nominal || nominalFromText(hit.text, annotationType);
  editUpper.value = hit.upper || "";
  editLower.value = hit.lower || "";
  if (editUnit) {
    editUnit.value = hit.unit || defaultUnitForAnnotationType(annotationType);
  }
  // 填充三个基准输入框和修饰符下拉
  const datumsStr = hit.datums || datumsFromText(hit.text);
  const datumsArr = datumsStr.split(/\s+/).filter(d => d);
  // Helper: extract letter and modifier from datum value like "AⓂ" or "A"
  const modifiers = ["Ⓜ", "Ⓛ", "Ⓢ"];
  const extractDatumParts = (val) => {
    if (!val) return { letter: "", modifier: "" };
    // Find the last character that could be a modifier
    for (let i = val.length - 1; i >= 0; i--) {
      if (modifiers.includes(val[i])) {
        return { letter: val.slice(0, i), modifier: val[i] };
      }
    }
    return { letter: val, modifier: "" };
  };
  const datum0Parts = extractDatumParts(datumsArr[0] || "");
  const datum1Parts = extractDatumParts(datumsArr[1] || "");
  const datum2Parts = extractDatumParts(datumsArr[2] || "");
  editDatumsA.value = datum0Parts.letter;
  editDatumsB.value = datum1Parts.letter;
  editDatumsC.value = datum2Parts.letter;
  if (editDatumAModifier) editDatumAModifier.value = datum0Parts.modifier || "—";
  if (editDatumBModifier) editDatumBModifier.value = datum1Parts.modifier || "—";
  if (editDatumCModifier) editDatumCModifier.value = datum2Parts.modifier || "—";
  populateAnnotationProperties(hit);
  if (editGdtDiameterZone && !getAnnotationProperty(hit, "gdt_diameter_zone", false)) {
    editGdtDiameterZone.checked = Boolean(/^.+[⌀ØΦ]/.test(hit.text || ""));
  }
  populateThreadFields(hit, annotationType);
  populateHoleFields(hit, annotationType);
  applyAnnotationTypeFormState(hit.category || categoryFromAnnotationType(annotationType), {
    preserveCategory: true,
    preserveGdtDiameterZone: true,
  });
  editDimensionText.value = hit.text || buildAnnotationDisplayTextFromForm();
  editDimensionText.dataset.manual = getAnnotationProperty(hit, "display_text_manual", false) ? "true" : "false";
}

function applyAnnotationEditForm(hit, text) {
  const annotationType = normalizeAnnotationType(editAnnotationType.value || annotationTypeFromCategory(editCategory.value, text));
  const config = annotationTypeConfig(annotationType);
  hit.annotation_type = annotationType;
  hit.gage = editGage?.value || null;
  hit.quantity = config.fields.quantity ? parseOptionalPositiveInt(editQuantity.value) : null;
  hit.nominal = config.fields.nominal ? editNominal.value.trim() || null : null;
  hit.upper = config.fields.tolerance ? symmetricUpper(editSymmetric?.value) || editUpper.value.trim() || null : null;
  hit.lower = config.fields.tolerance ? symmetricLower(editSymmetric?.value) || editLower.value.trim() || null : null;
  hit.unit = config.fields.unit && editUnit ? editUnit.value || null : null;
  const properties = collectAnnotationPropertiesFromForm(config);
  for (const key of [
    "characteristic_id",
    "confidence",
    "detector_confidence",
    "ocr_confidence",
    "model_version",
    "polygon",
    "detector_label",
    "parent_detector_polygon",
    "ocr_lines",
    "note_group_index",
  ]) {
    const value = getAnnotationProperty(hit, key, null);
    if (value !== null && value !== "") {
      properties[key] = value;
    }
  }
  properties.normalized_text = text;
  properties.review_status = "confirmed";
  for (const key of ["limit_upper", "limit_lower", "hole_note"]) {
    if (hit.properties?.[key] && properties[key] === undefined) {
      properties[key] = hit.properties[key];
    }
  }
  if (editDimensionText.dataset.manual === "true") {
    properties.display_text_manual = true;
  }
  applyAnnotationProperties(hit, properties);
  // For GDT, derive symbol from category
  if (config.fields.gdt && annotationType === "geometric_tolerance") {
    const gdtConfig = annotationTypeConfig("geometric_tolerance");
    hit.gdt_symbol = gdtConfig?.categoryToSymbol?.[editCategory?.value] || null;
  }
  const formDatums = normalizeDatums(getCombinedDatums());
  hit.datums = config.fields.gdt ? formDatums || datumsFromText(text) || null : null;
  hit.modifier = config.fields.gdt ? properties.gdt_material_condition || null : null;
  hit.category = editCategory?.value || categoryFromAnnotationType(annotationType);
  hit.text = text;
  hit.source_text = text;
  hit.manual = true;
}

function applyAnnotationTypeFormState(selectedCategory = null, options = {}) {
  const type = normalizeAnnotationType(editAnnotationType?.value || DEFAULT_ANNOTATION_TYPE);
  const config = annotationTypeConfig(type);
  editCategory?.classList.toggle("gdt-symbol-select", type === "geometric_tolerance");
  rebuildCategoryOptions(config, selectedCategory || editCategory?.value, options);
  if (editUnit) {
    const defaultUnit = defaultUnitForAnnotationType(type);
    if (defaultUnit || editUnit.value === "°" || !config.fields.unit) {
      editUnit.value = defaultUnit;
    }
  }
  if (editNominalLabel) {
    editNominalLabel.textContent = modalConfigLabel(config.nominalLabel, "modal.nominal");
  }
  if (editUpperLabel) {
    editUpperLabel.textContent = modalConfigLabel(config.upperLabel, "modal.upper");
  }
  if (editLowerLabel) {
    editLowerLabel.textContent = modalConfigLabel(config.lowerLabel, "modal.lower");
  }
  if (editCategoryLabel) {
    editCategoryLabel.textContent = modalConfigLabel(config.categoryLabel, "modal.category");
  }
  editQuantity.closest(".form-row").hidden = !config.fields.quantity;
  editNominal.closest(".form-row").hidden = !config.fields.nominal;
  if (editUnit) {
    editUnit.closest(".form-row").hidden = !config.fields.unit;
  }
  // 显示/隐藏基准输入区（主、次、三基准）
  const datumsRow = document.querySelector(".form-row-group.datums-group");
  if (datumsRow) {
    datumsRow.hidden = !config.fields.gdt;
  }
  // 显示/隐藏符号快捷输入区（仅几何公差显示）
  const symbolQuickInput = document.querySelector(".symbol-quick-input");
  if (symbolQuickInput) {
    symbolQuickInput.hidden = (type !== "geometric_tolerance");
  }
  document.querySelectorAll("[data-field-group='gdt']").forEach((element) => {
    element.hidden = !config.fields.gdt;
  });
  document.querySelectorAll("[data-field-group='thread']").forEach((element) => {
    element.hidden = !config.fields.thread;
  });
  document.querySelectorAll("[data-field-group='hole']").forEach((element) => {
    element.hidden = !config.fields.hole;
  });
  document.querySelectorAll("[data-field-group='tolerance']").forEach((element) => {
    element.hidden = !config.fields.tolerance;
  });
  // Handle new field groups
  document.querySelectorAll("[data-field-group='chamfer_type']").forEach((element) => {
    element.hidden = !config.fields.chamfer_type;
  });
  document.querySelectorAll("[data-field-group='chamfer_angle']").forEach((element) => {
    element.hidden = !config.fields.chamfer_angle;
  });
  document.querySelectorAll("[data-field-group='angle_unit']").forEach((element) => {
    element.hidden = !config.fields.angle_unit;
  });
  document.querySelectorAll("[data-field-group='roughness']").forEach((element) => {
    element.hidden = !config.fields.roughness_parameter;
  });
  document.querySelectorAll("[data-field-group='fit']").forEach((element) => {
    element.hidden = !config.fields.fit_type;
  });
  document.querySelectorAll("[data-field-group='fit_tolerance_grade']").forEach((element) => {
    element.hidden = !config.fields.fit_type;
  });
  document.querySelectorAll("[data-field-group='weld']").forEach((element) => {
    element.hidden = !config.fields.weld_type;
  });
  document.querySelectorAll("[data-field-group='note']").forEach((element) => {
    element.hidden = !config.fields.note_template;
  });
  document.querySelectorAll("[data-field-group='hole_tolerance_grade']").forEach((element) => {
    element.hidden = !config.fields.hole_tolerance_grade;
  });
  document.querySelectorAll("[data-field-group='hole_tolerance_grade_fit']").forEach((element) => {
    element.hidden = !config.fields.fit_type;
  });
  document.querySelectorAll("[data-field-group='shaft_tolerance_grade']").forEach((element) => {
    element.hidden = !config.fields.shaft_tolerance_grade;
  });

  // Apply dynamic visibility rules based on field values
  applyDynamicFieldVisibility(type);

  // For geometric_tolerance, move "公差类型" dropdown to the placeholder
  const placeholder = document.getElementById("gdt-category-placeholder");
  const inlineRow = document.querySelector(".form-row-group.gdt-nominal-row");
  const categoryRow = editCategory?.closest(".form-row");
  if (placeholder && categoryRow && inlineRow) {
    if (type === "geometric_tolerance") {
      // Insert category row at the beginning of inline-row (before 公差值)
      inlineRow.insertBefore(categoryRow, inlineRow.firstChild);
      categoryRow.hidden = false;
    } else {
      // Restore to placeholder location
      placeholder.appendChild(categoryRow);
      categoryRow.hidden = true;
    }
  }
  if (!options.preserveGdtDiameterZone) {
    syncGdtSymbolFromCategory(type);
  }
}

function annotationTextForSave() {
  return editDimensionText.value.trim() || buildAnnotationDisplayTextFromForm();
}

/**
 * Apply dynamic field visibility rules based on current field values.
 * These rules define which fields should be shown/hidden depending on other field values.
 */
function applyDynamicFieldVisibility(type) {
  const config = annotationTypeConfig(type);
  if (!config.visibility) return;

  // Get current form data for evaluating visibility conditions
  const formData = getCurrentFormData(type);

  // Apply each visibility rule
  for (const [fieldGroup, conditionFn] of Object.entries(config.visibility)) {
    const elements = document.querySelectorAll(`[data-field-group='${fieldGroup}']`);
    if (elements.length > 0) {
      const shouldShow = conditionFn(formData);
      elements.forEach((element) => {
        element.hidden = !shouldShow;
      });
    }
  }
}

/**
 * Get current form data for evaluating visibility conditions.
 */
function getCurrentFormData(type) {
  return {
    chamfer_type: editChamferType?.value || "",
    hole_type: editHoleType?.value || "",
    hole_depth_type: editHoleDepthType?.value || "",
    fit_type: editFitType?.value || "",
    annotation_category: editCategory?.value || "",
    gdt_category: type === "geometric_tolerance" ? editCategory?.value || "" : "",
  };
}

function modalConfigLabel(label, fallbackKey) {
  if (!label) {
    return t(fallbackKey);
  }
  if (currentLanguage !== "en") {
    return label;
  }
  const labels = {
    名义尺寸: "Nominal",
    尺寸形式: "Dimension Form",
    上偏差: "Upper",
    下偏差: "Lower",
    直径: "Diameter",
    直径类型: "Diameter Type",
    半径: "Radius",
    半径类型: "Radius Type",
    角度: "Angle",
    角度类型: "Angle Type",
    倒角尺寸: "Chamfer Size",
    倒角类型: "Chamfer Type",
    螺纹直径: "Thread Diameter",
    螺纹类型: "Thread Type",
    "孔尺寸/规格": "Hole Size / Specification",
    孔特征: "Hole Feature",
    公差值: "Tolerance Value",
    公差类型: "Tolerance Type",
    锥度: "Taper",
    锥度类型: "Taper Type",
    粗糙度值: "Roughness Value",
    粗糙度类型: "Roughness Type",
    配合代号: "Fit Code",
    配合类型: "Fit Type",
    "焊接符号/说明": "Weld Symbol / Note",
    焊接类型: "Weld Type",
    工程标注: "Engineering Note",
    标注类型: "Annotation Type",
    理论正确尺寸: "Theoretically Exact Dimension",
    基本尺寸类型: "Basic Dimension Type",
    基准标识: "Datum Identifier",
    基准类型: "Datum Type",
  };
  return labels[label] || label;
}

function translateGdtOptionGroupLabel(label) {
  const groupLabels = {
    "形状公差（无基准）": {
      zh: "形状公差（无基准）",
      en: "Form Tolerances (No Datum)",
    },
    "轮廓度（基准可选）": {
      zh: "轮廓度（基准可选）",
      en: "Profile Tolerances (Datum Optional)",
    },
    方向公差: {
      zh: "方向公差",
      en: "Orientation Tolerances",
    },
    位置公差: {
      zh: "位置公差",
      en: "Location Tolerances",
    },
    跳动公差: {
      zh: "跳动公差",
      en: "Runout Tolerances",
    },
    请选择公差类型: {
      zh: "请选择公差类型",
      en: "Select tolerance type",
    },
  };
  return groupLabels[label]?.[currentLanguage] || label;
}

function rebuildCategoryOptions(config, selectedCategory, options = {}) {
  if (!editCategory) return;
  const previous = selectedCategory || editCategory.value;
  const subtypes = config.subtypes || [[config.category, config.categoryLabel || config.category]];
  const flatSubtypes = [];
  editCategory.replaceChildren();
  const appendOption = (parent, [value, label]) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = categoryOptionLabel(config, value, label);
    parent.append(option);
    if (value) {
      flatSubtypes.push([value, label]);
    }
  };
  subtypes.forEach((entry) => {
    if (Array.isArray(entry)) {
      appendOption(editCategory, entry);
      return;
    }
    if (entry?.options) {
      const group = document.createElement("optgroup");
      group.label = translateGdtOptionGroupLabel(entry.label);
      entry.options.forEach((option) => appendOption(group, option));
      editCategory.append(group);
      return;
    }
    const option = document.createElement("option");
    option.value = entry.value || "";
    option.textContent = translateGdtOptionGroupLabel(entry.label || "");
    option.disabled = Boolean(entry.disabled);
    editCategory.append(option);
  });
  const hasPrevious = flatSubtypes.some(([value]) => value === previous);
  const fallbackCategory = config.category === "geometric_tolerance" ? "" : flatSubtypes[0]?.[0] || "";
  editCategory.value = hasPrevious ? previous : fallbackCategory;
  if (!hasPrevious && options.preserveCategory && previous && previous !== config.category) {
    const option = document.createElement("option");
    option.value = previous;
    option.textContent = categoryLabel(previous);
    editCategory.append(option);
    editCategory.value = previous;
  }
}

function categoryOptionLabel(config, value, fallbackLabel) {
  const label = CATEGORY_LABELS[currentLanguage]?.[value] || CATEGORY_LABELS.zh[value] || fallbackLabel;
  const symbol = config?.categoryToSymbol?.[value];
  if (!symbol || !label) {
    return label;
  }
  const normalizedLabel = String(label).trim();
  return normalizedLabel.startsWith(symbol) ? normalizedLabel : `${symbol} ${normalizedLabel}`;
}

function syncGdtSymbolFromCategory(type) {
  if (type !== "geometric_tolerance") {
    return;
  }
  // Use config's categoryToSymbol mapping to sync diameter zone checkbox
  const gdtConfig = annotationTypeConfig("geometric_tolerance");
  // Set default diameter zone checkbox based on tolerance type
  if (editGdtDiameterZone && gdtConfig?.defaultDiameterZoneTypes?.includes(editCategory?.value)) {
    editGdtDiameterZone.checked = true;
  } else if (editGdtDiameterZone) {
    editGdtDiameterZone.checked = false;
  }
}

function refreshAnnotationDisplayText() {
  const text = buildAnnotationDisplayTextFromForm();
  if (text) {
    editDimensionText.value = text;
    editDimensionText.dataset.manual = "false";
  }
}

function buildAnnotationDisplayTextFromForm() {
  const annotationType = normalizeAnnotationType(editAnnotationType?.value || DEFAULT_ANNOTATION_TYPE);
  const config = annotationTypeConfig(annotationType);
  // For GDT, get symbol from category using categoryToSymbol mapping
  let gdt_symbol = "";
  if (config.fields.gdt && annotationType === "geometric_tolerance") {
    const gdtConfig = annotationTypeConfig("geometric_tolerance");
    gdt_symbol = gdtConfig?.categoryToSymbol?.[editCategory?.value] || "";
  }
  return buildAnnotationDisplayText({
    annotation_type: annotationType,
    category: editCategory?.value || categoryFromAnnotationType(annotationType),
    quantity: config.fields.quantity ? parseOptionalPositiveInt(editQuantity?.value) : null,
    nominal: editNominal?.value.trim() || editDimensionText?.value.trim() || "",
    symmetric: config.fields.tolerance ? editSymmetric?.value.trim() || "" : "",
    upper: config.fields.tolerance ? symmetricUpper(editSymmetric?.value) || editUpper?.value.trim() || "" : "",
    lower: config.fields.tolerance ? symmetricLower(editSymmetric?.value) || editLower?.value.trim() || "" : "",
    unit: config.fields.unit ? editUnit?.value || "" : "",
    gdt_category: config.fields.gdt ? editCategory?.value || "" : "",
    gdt_symbol: config.fields.gdt ? gdt_symbol : "",
    gdt_diameter_zone: config.fields.gdt ? Boolean(editGdtDiameterZone?.checked) : false,
    gdt_extended: config.fields.gdt ? Boolean(editGdtExtended?.checked) : false,
    gdt_tangent: config.fields.gdt ? Boolean(editGdtTangent?.checked) : false,
    gdt_free: config.fields.gdt ? Boolean(editGdtFree?.checked) : false,
    gdt_full: config.fields.gdt ? Boolean(editGdtFull?.checked) : false,
    datums: config.fields.gdt ? normalizeDatums(getCombinedDatums()) : "",
    modifier: config.fields.gdt ? editGdtMaterialCondition?.value || "" : "",
    gdt_material_condition: config.fields.gdt ? editGdtMaterialCondition?.value || "" : "",
    thread_type: config.fields.thread ? editThreadType?.value || "" : "",
    thread_pitch: config.fields.thread ? editThreadPitch?.value.trim() || "" : "",
    thread_tolerance: config.fields.thread ? editThreadTolerance?.value || "" : "",
    thread_direction: config.fields.thread ? editThreadDirection?.value || "" : "",
    hole_type: config.fields.hole ? editHoleType?.value || "" : "",
    hole_depth_type: config.fields.hole ? editHoleDepthType?.value || "" : "",
    hole_depth: config.fields.hole ? editHoleDepth?.value.trim() || "" : "",
    hole_secondary_diameter: config.fields.hole ? editHoleSecondaryDiameter?.value.trim() || "" : "",
    hole_secondary_depth: config.fields.hole ? editHoleSecondaryDepth?.value.trim() || "" : "",
    hole_countersink_angle: config.fields.hole ? editHoleCountersinkAngle?.value.trim() || "" : "",
    hole_tolerance_grade: config.fields.fit_type ? editHoleToleranceGradeFit?.value || "" : config.fields.hole ? editHoleToleranceGrade?.value || "" : "",
    chamfer_type: config.fields.chamfer_type ? editChamferType?.value || "" : "",
    chamfer_angle: config.fields.chamfer_angle ? editChamferAngle?.value || "" : "",
    angle_unit: config.fields.angle_unit ? editAngleUnit?.value || "" : "",
    roughness_parameter: config.fields.roughness_parameter ? editRoughnessParameter?.value || "" : "",
    roughness_unit: config.fields.roughness_unit ? editRoughnessUnit?.value || "" : "",
    fit_type: config.fields.fit_type ? editFitType?.value || "" : "",
    shaft_tolerance_grade: config.fields.shaft_tolerance_grade ? editShaftToleranceGrade?.value || "" : "",
    weld_type: config.fields.weld_type ? editWeldType?.value || "" : "",
    note_template: config.fields.note_template ? editNoteTemplate?.value || "" : "",
  });
}

function buildAnnotationDisplayText(data) {
  const nominal = String(data.nominal || "").trim();
  const quantity = data.quantity && data.quantity >= 2 ? `${data.quantity}×` : "";
  const symmetric = String(data.symmetric || "").trim();
  const upper = String(data.upper || "").trim();
  const lower = String(data.lower || "").trim();
  const unit = String(data.unit || "").trim();
  const signedLower = lower.startsWith("+") || lower.startsWith("-") ? lower : `-${lower}`;
  const tolerance = symmetric ? `±${stripLeadingPlus(symmetric)}` : upper && lower ? `+${stripLeadingPlus(upper)}/${signedLower}` : upper ? `±${stripLeadingPlus(upper)}` : "";
  const valueWithTolerance = `${nominal}${tolerance}${unit}`;
  switch (normalizeAnnotationType(data.annotation_type)) {
    case "linear":
      return nominal ? `${quantity}${valueWithTolerance}` : "";
    case "basic_dimension":
      return nominal ? `${quantity}[${nominal}${data.category === "basic_angle" ? data.angle_unit || "°" : unit}]` : "";
    case "diameter":
      return nominal ? `${quantity}Φ${valueWithTolerance}` : "";
    case "hole":
      return formatHoleText(data, quantity, valueWithTolerance);
    case "radius":
      return nominal ? `${quantity}R${valueWithTolerance}` : "";
    case "angle":
      return formatAngleText(data, quantity, nominal, tolerance);
    case "chamfer":
      return formatChamferText(data, quantity, valueWithTolerance);
    case "thread":
      return formatThreadText(data, quantity, nominal);
    case "geometric_tolerance": {
      const symbol = data.gdt_symbol || "";
      const zone = data.gdt_diameter_zone ? "⌀" : "";
      const modifier = data.gdt_material_condition || data.modifier || "";
      const extras = [
        modifier,
        data.gdt_extended ? "Ⓟ" : "",
        data.gdt_tangent ? "Ⓣ" : "",
        data.gdt_free ? "Ⓕ" : "",
        data.gdt_full ? "全周" : "",
      ].filter(Boolean).join(" ");
      const toleranceCell = `${zone}${nominal}${unit}${extras ? ` ${extras}` : ""}`.trim();
      const cells = [symbol, toleranceCell, ...normalizeDatums(data.datums).split(/\s+/).filter(Boolean)].filter(Boolean);
      return cells.length ? cells.join(" | ") : "";
    }
    case "roughness":
      return formatRoughnessText(data, quantity);
    case "taper":
      return nominal ? `${quantity}${nominal}` : "";
    case "fit":
      return formatFitText(data);
    case "weld":
      return formatWeldText(data, quantity);
    case "note":
      return formatNoteText(data);
    case "datum":
      return nominal ? (data.category === "datum_target" ? `目标 ${nominal.toUpperCase()}` : `[${nominal.toUpperCase()}]`) : "";
    default:
      return nominal;
  }
}

function formatAngleText(data, quantity, nominal, tolerance) {
  const angleUnit = data.angle_unit || "°";
  if (angleUnit === "°") {
    return nominal ? `${quantity}${nominal}${tolerance}°` : "";
  }
  return nominal ? `${quantity}${nominal}${tolerance}${angleUnit}` : "";
}

function formatChamferText(data, quantity, valueWithTolerance) {
  if (!data.nominal) return "";
  const chamferType = data.chamfer_type || "equal";
  if (chamferType === "equal") {
    return `${quantity}C${valueWithTolerance}`;
  } else if (chamferType === "angle") {
    const angle = data.chamfer_angle || "";
    return `${quantity}×${angle}°`;
  } else if (chamferType === "unequal") {
    return `${quantity}×${valueWithTolerance}`;
  }
  return `${quantity}C${valueWithTolerance}`;
}

function formatRoughnessText(data, quantity) {
  const parameter = data.roughness_parameter || "Ra";
  const unit = data.roughness_unit || "μm";
  const value = data.nominal || "";
  if (!value) return "";
  if (unit === "μm" || !unit) {
    return `${quantity}${parameter} ${value}`;
  }
  return `${quantity}${parameter} ${value} ${unit}`;
}

function formatFitText(data) {
  const fitType = data.fit_type || "";
  const nominal = data.nominal || "";
  const holeGrade = data.hole_tolerance_grade || "";
  const shaftGrade = data.shaft_tolerance_grade || "";

  if (fitType === "hole-shaft" && holeGrade && shaftGrade) {
    return `${nominal.toUpperCase()} ${holeGrade}/${shaftGrade}`;
  } else if (fitType === "hole-only" && holeGrade) {
    return `${nominal.toUpperCase()} ${holeGrade}`;
  } else if (fitType === "shaft-only" && shaftGrade) {
    return `${nominal.toUpperCase()} ${shaftGrade}`;
  }
  return nominal ? nominal.toUpperCase() : "";
}

function formatWeldText(data, quantity) {
  const weldType = data.weld_type || "";
  const nominal = data.nominal || "";
  const weldSymbols = {
    fillet: "⋈",
    butt: "⌐",
    plug: "⊚",
    spot: "⊙",
    seam: "⌒",
  };
  const symbol = weldSymbols[weldType] || "";
  return nominal ? `${quantity}${symbol}${nominal}` : "";
}

function formatNoteText(data) {
  const template = data.note_template || "";
  const nominal = data.nominal || "";
  const templates = {
    gb_standard: "GB标准件",
    deburr: "去毛刺",
    heat_treat: "热处理",
    surface_coat: "表面涂层",
    weld_note: "焊接说明",
    assembly: "装配说明",
    inspection: "检验要求",
    tolerance_note: "公差说明",
    material: "材料说明",
  };
  const templateLabel = templates[template] || "";
  return templateLabel ? `${templateLabel} ${nominal}`.trim() : nominal;
}

function formatThreadText(data, quantity, nominal) {
  if (!nominal) return "";
  const raw = nominal.trim();
  const threadType = String(data.thread_type || "M").trim();
  const prefix = /^[A-Z]+/i.test(raw) ? "" : threadType;
  const pitch = data.thread_pitch ? `×${data.thread_pitch.replace(/^x|^×/i, "")}` : "";
  const tolerance = data.thread_tolerance ? `-${data.thread_tolerance}` : "";
  const direction = data.thread_direction ? `-${data.thread_direction}` : "";
  return `${quantity}${prefix}${raw}${pitch}${tolerance}${direction}`;
}

function formatHoleText(data, quantity, valueWithTolerance) {
  if (!valueWithTolerance) return "";
  const holeType = data.hole_type || "plain";
  const mainDepth = data.hole_depth_type === "blind"
    ? (data.hole_depth ? ` 深${data.hole_depth}` : " 盲孔")
    : " THRU";
  if (holeType === "threaded") {
    return `${quantity}${valueWithTolerance}${mainDepth}`.trim();
  }
  const labels = {
    plain: "孔",
    counterbore: "沉孔",
    countersink: "沉头孔",
    slot: "槽孔",
  };
  const secondaryDiameter = data.hole_secondary_diameter ? ` / Φ${data.hole_secondary_diameter}` : "";
  const secondaryDepth = holeType === "counterbore" && data.hole_secondary_depth ? ` 深${data.hole_secondary_depth}` : "";
  const countersinkAngle = holeType === "countersink" && data.hole_countersink_angle ? `×${data.hole_countersink_angle}°` : "";
  return `${quantity}${labels[holeType] || "孔"} Φ${valueWithTolerance}${secondaryDiameter}${countersinkAngle}${secondaryDepth}${mainDepth}`.trim();
}

function symmetricUpper(value) {
  const symmetric = String(value || "").trim();
  return symmetric ? stripLeadingPlus(symmetric) : "";
}

function symmetricLower(value) {
  const symmetric = String(value || "").trim();
  return symmetric ? `-${stripLeadingPlus(symmetric).replace(/^-/, "")}` : "";
}

function stripLeadingPlus(value) {
  return String(value || "").trim().replace(/^\+/, "");
}

function populateThreadFields(hit, annotationType) {
  if (!editThreadType) return;
  const text = String(hit.text || "");
  editThreadType.value = getAnnotationProperty(hit, "thread_type", text.match(/^(UNC|UNF|G|M)/i)?.[1]?.toUpperCase() || "M");
  editThreadPitch.value = getAnnotationProperty(hit, "thread_pitch", text.match(/[×x]([\d.]+)/i)?.[1] || "");
  editThreadTolerance.value = getAnnotationProperty(hit, "thread_tolerance", text.match(/-([67][HhgG])\b/)?.[1] || "");
  editThreadDirection.value = getAnnotationProperty(hit, "thread_direction", /-LH\b/i.test(text) ? "LH" : "");
  if (annotationType !== "thread") {
    editThreadPitch.value = "";
    editThreadTolerance.value = "";
    editThreadDirection.value = "";
  }
}

function populateHoleFields(hit, annotationType) {
  if (!editHoleType) return;
  const text = String(hit.text || "");
  editHoleType.value = getAnnotationProperty(hit, "hole_type", /^M\d/i.test(text) ? "threaded" : "plain");
  editHoleDepthType.value = getAnnotationProperty(hit, "hole_depth_type", /BLIND|深/i.test(text) ? "blind" : "thru");
  if (annotationType !== "hole") {
    editHoleType.value = "plain";
    editHoleDepthType.value = "thru";
  }
}

function annotationTypeFromCategory(category, text = "") {
  const normalized = String(category || "").toLowerCase();
  const geometricCategories = new Set([
    "position",
    "flatness",
    "straightness",
    "perpendicularity",
    "parallelism",
    "inclination",
    "profile",
    "profile_line",
    "profile_surface",
    "circularity",
    "cylindricity",
    "runout",
    "total_runout",
    "concentricity",
    "concentricity_old",
    "symmetry",
  ]);
  if (geometricCategories.has(normalized)) return "geometric_tolerance";
  if (normalized.includes("basic")) return "basic_dimension";
  if (normalized === "datum" || normalized.includes("datum_target")) return "datum";
  if (normalized === "other" || normalized.endsWith("_note")) return "note";
  if (normalized.includes("hole")) return "hole";
  if (normalized.includes("diameter")) return "diameter";
  if (normalized.includes("radius")) return "radius";
  if (normalized.includes("angle")) return "angle";
  if (normalized.includes("chamfer")) return "chamfer";
  if (normalized.includes("geometric")) return "geometric_tolerance";
  if (normalized.includes("roughness")) return "roughness";
  if (normalized.includes("thread")) return "thread";
  if (normalized.includes("weld")) return "weld";
  if (normalized.includes("fit") || normalized.includes("limit")) return "fit";
  if (normalized.includes("taper")) return "taper";
  const source = String(text || "").trim();
  if (/^孔|HOLE/i.test(source)) return "hole";
  if (/^[ΦφØ⌀]/.test(source)) return "diameter";
  if (/^R/i.test(source)) return "radius";
  if (/°/.test(source)) return "angle";
  if (/^C\s*\d/i.test(source)) return "chamfer";
  if (/^M\s*\d/i.test(source)) return "thread";
  if (/^Ra|^Rz/i.test(source)) return "roughness";
  if (/\b[HhGgFf][0-9]\b/.test(source)) return "fit";
  return DEFAULT_ANNOTATION_TYPE;
}

function categoryFromAnnotationType(type) {
  return annotationTypeConfig(type).category;
}

function defaultUnitForAnnotationType(type) {
  return annotationTypeConfig(type).unit || "";
}

function normalizeAnnotationType(type) {
  const value = String(type || "").trim();
  return ANNOTATION_TYPE_CONFIG[value] ? value : DEFAULT_ANNOTATION_TYPE;
}

function annotationTypeConfig(type) {
  return ANNOTATION_TYPE_CONFIG[normalizeAnnotationType(type)] || ANNOTATION_TYPE_CONFIG[DEFAULT_ANNOTATION_TYPE];
}

function parseOptionalPositiveInt(value) {
  const parsed = Number.parseInt(value, 10);
  return Number.isFinite(parsed) && parsed >= 1 ? parsed : null;
}

function normalizeDatums(value) {
  return String(value || "")
    .trim()
    .replace(/[,，]+/g, " ")
    .replace(/\s*-\s*/g, "-")
    .replace(/(^|\s)-(?=[A-Z])/gi, "$1")
    .replace(/\s+/g, " ")
    .toUpperCase();
}

/** 从三个基准输入框和修饰符下拉获取合并的基准字符串 */
function getCombinedDatums() {
  const datums = [];
  const inputs = [
    { input: editDatumsA, modifier: editDatumAModifier },
    { input: editDatumsB, modifier: editDatumBModifier },
    { input: editDatumsC, modifier: editDatumCModifier },
  ];
  for (const { input, modifier } of inputs) {
    const val = input?.value?.trim();
    if (val) {
      const mod = modifier?.value && modifier.value !== "—" ? modifier.value : "";
      datums.push(val.toUpperCase() + mod);
    }
  }
  return datums.length > 0 ? datums.join(" ") : "";
}

function gdtSymbolFromText(text = "") {
  const config = annotationTypeConfig("geometric_tolerance");
  const tokens = Object.keys(config.symbolToCategory || {}).sort((left, right) => right.length - left.length);
  const normalized = String(text).replace(/[\uFE0E\uFE0F]/g, "");
  return tokens.find((token) => normalized.includes(token.replace(/[\uFE0E\uFE0F]/g, ""))) || "";
}

function datumsFromText(text = "") {
  const source = String(text || "");
  if (source.includes("|")) {
    const parts = source.split("|").map((part) => part.trim()).filter(Boolean);
    const datumParts = parts.slice(2).join(" ");
    const datumTokens = datumParts.match(/\b[A-Z](?:-[A-Z]){0,3}(?:[ⓂⓁⓈ])?\b|[A-Z](?:-[A-Z]){0,3}[ⓂⓁⓈ]/g);
    if (datumTokens) {
      return datumTokens.join(" ");
    }
  }
  const commonDatumMatch = source.replace(/\s+/g, "").match(/(?:\d+(?:\.\d+)?|\.\d+)[^A-Z]*([A-Z](?:-[A-Z]){1,3})$/i);
  if (commonDatumMatch) {
    return commonDatumMatch[1].toUpperCase();
  }
  const tokens = source.match(/\b[A-Z]\b/g);
  if (tokens) {
    return tokens.slice(-4).join(" ");
  }
  const compactDatumMatch = source.replace(/\s+/g, "").match(/(?:\d+(?:\.\d+)?|\.\d+)[^A-Z]*([A-Z]{1,4})$/i);
  if (!compactDatumMatch) {
    return "";
  }
  let compactDatums = compactDatumMatch[1].toUpperCase();
  if (compactDatums.length > 1 && compactDatums.startsWith("M")) {
    compactDatums = compactDatums.slice(1);
  }
  return [...compactDatums].join(" ");
}

function nominalFromText(text = "", annotationType = "linear") {
  const source = String(text || "");
  if (annotationType === "thread") {
    const match = source.match(/M\s*[\d.]+(?:x[\d.]+)?/i);
    return match ? match[0] : source;
  }
  const match = source.match(/\d+(?:\.\d+)?|\.\d+/);
  return match ? match[0] : source;
}

function nextBubbleNumber() {
  return currentGdtDimensions.reduce((max, hit) => Math.max(max, Number(hit.bubble_number) || 0), 0) + 1;
}

function finalizeAnnotationChange(bubbleNumber) {
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  window.requestAnimationFrame(() => {
    highlightGdtSelection(bubbleNumber);
    scrollGdtRowIntoView(bubbleNumber);
  });
}

function updateAnnotationSummaryCounts() {
  setText("#gdt-dimensions", currentGdtDimensions.length);
  const dimensionsCount = document.querySelector("#dimensions");
  setText("#dimensions", Math.max(
    Number(dimensionsCount?.textContent) || 0,
    currentGdtDimensions.length
  ));
}

function showRowTooltip(hit, row) {
  const rect = row.getBoundingClientRect();
  const lines = [
    { label: t("tooltip.bubble"), value: hit.bubble_number },
    { label: t("tooltip.dimension"), value: hit.text || "-", annotation: hit },
    { label: t("modal.upper"), value: hit.upper || "-" },
    { label: t("modal.lower"), value: hit.lower || "-" },
    { label: t("modal.category"), value: categoryGroupLabel(hit) || "-" },
  ];
  if (hit.page !== undefined) lines.push({ label: t("tooltip.page"), value: hit.page });
  if (hit.score !== undefined) lines.push({ label: t("tooltip.score"), value: hit.score });

  rowTooltip.replaceChildren();
  for (const line of lines) {
    const rowElement = document.createElement("div");
    rowElement.className = "tooltip-row";
    const label = document.createElement("span");
    label.className = "tooltip-label";
    label.textContent = `${line.label}:`;
    const value = document.createElement("span");
    value.className = "tooltip-value";
    if (line.annotation) {
      appendAnnotationDisplay(value, line.annotation, line.value);
    } else {
      value.textContent = line.value;
    }
    rowElement.append(label, value);
    rowTooltip.append(rowElement);
  }

  rowTooltip.style.left = `${rect.right + 10}px`;
  rowTooltip.style.top = `${rect.top}px`;
  rowTooltip.hidden = false;
}

function hideRowTooltip() {
  rowTooltip.hidden = true;
}

function appendAnnotationDisplay(container, hit, fallbackText = "") {
  const frame = createGdtControlFrame(hit);
  if (frame) {
    container.append(frame);
    return;
  }
  if (getAnnotationProperty(hit, "display_text_manual", false)) {
    container.textContent = hit.text || fallbackText;
    return;
  }
  // Keep the nominal's semantic symbols; upper/lower columns show the tolerance values.
  if (hit?.nominal && (hit.upper || hit.lower)) {
    container.textContent = dimensionPanelNominal(hit);
    return;
  }
  container.textContent = fallbackText || hit?.text || "";
}

function tolerancePanelText(value, hit) {
  return value ? `${value}${angleUnitSymbol(hit)}` : "";
}

function dimensionPanelNominal(hit) {
  const type = normalizeAnnotationType(hit?.annotation_type || annotationTypeFromCategory(hit?.category, hit?.text));
  const quantity = Number(hit?.quantity) >= 2 ? `${hit.quantity}×` : "";
  switch (type) {
    case "diameter": {
      const prefix = String(hit?.text || "").match(/[ΦφØ⌀]/)?.[0] || "Φ";
      return `${quantity}${prefix}${hit.nominal}`;
    }
    case "radius":
      return `${quantity}R${hit.nominal}`;
    case "angle":
      return `${quantity}${hit.nominal}°`;
    case "chamfer":
      return `${quantity}C${hit.nominal}`;
    case "hole":
      return hit.text || `${quantity}孔 Φ${hit.nominal}`;
    case "basic_dimension":
      return `${quantity}[${hit.nominal}${angleUnitSymbol(hit)}]`;
    default:
      return `${quantity}${hit.nominal}${angleUnitSymbol(hit)}`;
  }
}

function angleUnitSymbol(hit) {
  if (hit?.unit === "deg" || hit?.unit === "°") return "°";
  const type = normalizeAnnotationType(hit?.annotation_type || annotationTypeFromCategory(hit?.category, hit?.text));
  return type === "angle" ? "°" : "";
}

function appendGdtStyledText(container, text) {
  const value = String(text || "");
  const tokens = typeof gdtFontSymbolTokens === "function" ? gdtFontSymbolTokens() : [];
  if (!tokens.length) {
    container.textContent = value;
    return;
  }
  let cursor = 0;
  while (cursor < value.length) {
    let matched = "";
    for (const token of tokens) {
      if (value.startsWith(token, cursor)) {
        matched = token;
        break;
      }
    }
    if (!matched) {
      const next = tokens
        .map((token) => value.indexOf(token, cursor + 1))
        .filter((index) => index >= 0)
        .sort((left, right) => left - right)[0] ?? value.length;
      container.append(document.createTextNode(value.slice(cursor, next)));
      cursor = next;
      continue;
    }
    const glyph = gdtFontGlyphForSymbol(matched);
    const span = document.createElement("span");
    span.className = "gdt-symbol-font";
    span.textContent = glyph || matched;
    span.setAttribute("aria-label", matched);
    span.title = matched;
    container.append(span);
    cursor += matched.length;
  }
}

function createGdtControlFrame(hit) {
  if (!hit || !isGdtControlFrameHit(hit)) {
    return null;
  }
  const gdtConfig = annotationTypeConfig("geometric_tolerance");
  const symbol = hit.gdt_symbol || gdtConfig?.categoryToSymbol?.[hit.category] || gdtSymbolFromText(hit.text);
  const nominal = String(hit.nominal || nominalFromText(hit.text, "geometric_tolerance") || "").trim();
  const unit = String(hit.unit || "").trim();
  const zone = getAnnotationProperty(hit, "gdt_diameter_zone", false) || /[⌀ΦφØ]\s*\d/.test(hit.text || "") ? "⌀" : "";
  const modifier = String(getAnnotationProperty(hit, "gdt_material_condition", "") || hit.modifier || "").trim();
  const extras = [
    getAnnotationProperty(hit, "gdt_extended", false) ? "Ⓟ" : "",
    getAnnotationProperty(hit, "gdt_tangent", false) ? "Ⓣ" : "",
    getAnnotationProperty(hit, "gdt_free", false) ? "Ⓕ" : "",
    getAnnotationProperty(hit, "gdt_full", false) ? t("modal.gdtFull") : "",
  ].filter(Boolean).join(" ");
  const tolerance = `${zone}${nominal}${unit}${modifier ? ` ${modifier}` : ""}${extras ? ` ${extras}` : ""}`.trim();
  const datums = normalizeDatums(hit.datums || datumsFromText(hit.text)).split(/\s+/).filter(Boolean);
  const cells = [symbol, tolerance, ...datums].filter(Boolean);
  if (cells.length < 2) {
    return null;
  }
  const frame = document.createElement("span");
  frame.className = "gdt-control-frame";
  frame.setAttribute("aria-label", hit.text || cells.join(" "));
  for (const cellText of cells) {
    const cell = document.createElement("span");
    cell.className = "gdt-control-frame-cell";
    appendGdtStyledText(cell, cellText);
    frame.append(cell);
  }
  return frame;
}

function isGdtControlFrameHit(hit) {
  return normalizeAnnotationType(hit.annotation_type) === "geometric_tolerance"
    || annotationTypeFromCategory(hit.category, hit.text) === "geometric_tolerance"
    || Boolean(hit.gdt_symbol || gdtSymbolFromText(hit.text));
}

function scheduleActionTooltip(clientX, clientY, text) {
  pendingActionTooltip = { clientX, clientY, text };
  if (actionTooltipTimer !== null) {
    return;
  }
  actionTooltipTimer = window.setTimeout(() => {
    actionTooltipTimer = null;
    if (!pendingActionTooltip) {
      return;
    }
    showActionTooltip(pendingActionTooltip.clientX, pendingActionTooltip.clientY, pendingActionTooltip.text);
  }, 1000);
}

function cancelActionTooltip() {
  pendingActionTooltip = null;
  if (actionTooltipTimer !== null) {
    window.clearTimeout(actionTooltipTimer);
    actionTooltipTimer = null;
  }
  hideRowTooltip();
}

function showActionTooltip(clientX, clientY, text) {
  rowTooltip.replaceChildren();
  const row = document.createElement("div");
  row.className = "tooltip-row";
  const value = document.createElement("span");
  value.className = "tooltip-value";
  value.textContent = text;
  row.append(value);
  rowTooltip.append(row);
  rowTooltip.hidden = false;
  positionActionTooltip(clientX, clientY);
}

function positionActionTooltip(clientX, clientY) {
  if (pendingActionTooltip) {
    pendingActionTooltip.clientX = clientX;
    pendingActionTooltip.clientY = clientY;
  }
  if (rowTooltip.hidden) {
    return;
  }
  const offset = 14;
  rowTooltip.style.left = `${clientX + offset}px`;
  rowTooltip.style.top = `${clientY + offset}px`;
  const rect = rowTooltip.getBoundingClientRect();
  if (rect.right > window.innerWidth - 8) {
    rowTooltip.style.left = `${Math.max(8, clientX - rect.width - offset)}px`;
  }
  if (rect.bottom > window.innerHeight - 8) {
    rowTooltip.style.top = `${Math.max(8, clientY - rect.height - offset)}px`;
  }
}

// === Context Menu Functions ===

function showContextMenu(x, y, index, source) {
  currentContextIndex = index;
  currentContextSource = source;
  if (contextResizeBtn) {
    contextResizeBtn.hidden = source !== "annotation";
  }
  if (contextMergeNextNoteBtn) {
    let hit = null;
    if (source === "sidebar") {
      hit = currentGdtDimensions[index];
    } else if (source === "bubble" || source === "annotation") {
      hit = currentGdtDimensions.find((item) => item.bubble_number === index) || null;
    }
    contextMergeNextNoteBtn.hidden = !nextNoteOnSamePage(hit);
  }
  contextMenu.style.left = `${x}px`;
  contextMenu.style.top = `${y}px`;
  contextMenu.hidden = false;

  // Adjust position if menu would go off screen
  const rect = contextMenu.getBoundingClientRect();
  if (rect.right > window.innerWidth) {
    contextMenu.style.left = `${x - rect.width}px`;
  }
  if (rect.bottom > window.innerHeight) {
    contextMenu.style.top = `${y - rect.height}px`;
  }
}

function hideContextMenu() {
  contextMenu.hidden = true;
  currentContextIndex = -1;
  currentContextSource = null;
}

function editFromContextMenu() {
  if (currentContextIndex === -1) return;
  let hit;
  if (currentContextSource === "sidebar") {
    hit = currentGdtDimensions[currentContextIndex];
  } else if (currentContextSource === "bubble" || currentContextSource === "annotation") {
    hit = currentGdtDimensions.find((d) => d.bubble_number === currentContextIndex);
  }
  if (hit) {
    const index = currentGdtDimensions.indexOf(hit);
    hideContextMenu();
    hideRowTooltip();
    openEditModal(index, hit);
  }
}

function resizeFromContextMenu() {
  if (currentContextIndex === -1 || currentContextSource !== "annotation") return;
  startAnnotationBoxResize(currentContextIndex);
}

function mergeNextNoteFromContextMenu() {
  if (currentContextIndex === -1) return false;
  let hit = null;
  if (currentContextSource === "sidebar") {
    hit = currentGdtDimensions[currentContextIndex];
  } else if (currentContextSource === "bubble" || currentContextSource === "annotation") {
    hit = currentGdtDimensions.find((item) => item.bubble_number === currentContextIndex) || null;
  }
  const next = nextNoteOnSamePage(hit);
  hideContextMenu();
  if (!hit || !next) {
    statusText.textContent = t("annotation.mergeNextNoteUnavailable");
    return false;
  }
  return mergeNotes([hit, next]);
}

function deleteFromContextMenu() {
  if (currentContextIndex === -1) return;
  let hit;
  if (currentContextSource === "sidebar") {
    hit = currentGdtDimensions[currentContextIndex];
  } else if (currentContextSource === "bubble" || currentContextSource === "annotation") {
    hit = currentGdtDimensions.find((d) => d.bubble_number === currentContextIndex);
  }
  deleteAnnotation(hit);
  hideContextMenu();
}

function deleteAnnotation(hit) {
  if (!hit || !confirm(t("annotation.deleteConfirm", { number: hit.bubble_number, text: hit.text || "" }))) {
    return false;
  }
  captureAnnotationHistory();
  if (!removeAnnotationHit(hit)) {
    return false;
  }
  compactAnnotationBubbleNumbers();
  renderGdtTable(currentGdtDimensions);
  updateAnnotationSummaryCounts();
  requestBubbleRelayout();
  scheduleAnnotationStateSave();
  return true;
}

function removeAnnotationHit(hit) {
  const index = currentGdtDimensions.indexOf(hit);
  if (index === -1) {
    return false;
  }
  currentGdtDimensions.splice(index, 1);
  bubbleDragState.delete(hit.bubble_number);
  selectedAnnotationNumbers.delete(String(hit.bubble_number));
  if (String(selectedBubbleNumber) === String(hit.bubble_number)) {
    selectedBubbleNumber = null;
  }
  if (String(activeAnnotationResizeNumber) === String(hit.bubble_number)) {
    activeAnnotationResizeNumber = null;
  }
  return true;
}

function compactAnnotationBubbleNumbers() {
  currentGdtDimensions = sortedGdtDimensions(currentGdtDimensions);
  renumberGdtDimensions(currentGdtDimensions);
}

function deleteSelectedAnnotation() {
  if (selectedBubbleNumber === null) {
    return false;
  }
  const hit = currentGdtDimensions.find((item) => String(item.bubble_number) === String(selectedBubbleNumber));
  return deleteAnnotation(hit);
}

function hasSelectedAnnotation() {
  return selectedBubbleNumber !== null
    && currentGdtDimensions.some((item) => String(item.bubble_number) === String(selectedBubbleNumber));
}

// Context menu event listeners
contextEditBtn.addEventListener("click", editFromContextMenu);
contextResizeBtn?.addEventListener("click", resizeFromContextMenu);
contextMergeNextNoteBtn?.addEventListener("click", mergeNextNoteFromContextMenu);
contextDeleteBtn.addEventListener("click", deleteFromContextMenu);
editAnnotationType?.addEventListener("change", () => {
  applyAnnotationTypeFormState();
  if (normalizeAnnotationType(editAnnotationType?.value) === "thread") {
    populateThreadFields({ text: editDimensionText.value }, "thread");
  }
  if (normalizeAnnotationType(editAnnotationType?.value) === "hole") {
    populateHoleFields({ text: editDimensionText.value }, "hole");
  }
  refreshAnnotationDisplayText();
});
editCategory?.addEventListener("change", () => {
  const type = normalizeAnnotationType(editAnnotationType?.value);
  if (type === "geometric_tolerance") {
    syncGdtSymbolFromCategory("geometric_tolerance");
  }
  applyDynamicFieldVisibility(type);
  refreshAnnotationDisplayText();
});
editRefreshText?.addEventListener("click", refreshAnnotationDisplayText);
editDimensionText?.addEventListener("input", () => {
  editDimensionText.dataset.manual = "true";
});
[editQuantity, editNominal, editUpper, editLower, editSymmetric, editUnit, editDatumsA, editDatumsB, editDatumsC, editDatumAModifier, editDatumBModifier, editDatumCModifier, editGdtDiameterZone, editGdtExtended, editGdtTangent, editGdtFree, editGdtFull, editThreadType, editThreadPitch, editThreadTolerance, editThreadDirection, editHoleType, editHoleDepthType, editHoleDepth, editHoleSecondaryDiameter, editHoleSecondaryDepth, editHoleCountersinkAngle].forEach((field) => {
  field?.addEventListener("change", () => {
    refreshAnnotationDisplayText();
  });
  // 实时输入时自动刷新
  if (field && (field.tagName === "INPUT" || field.tagName === "TEXTAREA")) {
    field.addEventListener("input", () => {
      refreshAnnotationDisplayText();
    });
  }
});

// 对称公差自动填入上偏差/下偏差
editSymmetric?.addEventListener("input", () => {
  const type = normalizeAnnotationType(editAnnotationType?.value);
  const config = annotationTypeConfig(type);
  if (config.fields.tolerance) {
    const val = editSymmetric.value.trim();
    if (val) {
      editUpper.value = symmetricUpper(val);
      editLower.value = symmetricLower(val);
    } else {
      // 清空对称公差时，清空上下偏差（仅当它们是由对称公差计算得出时）
      const currentUpper = editUpper.value.trim();
      const currentLower = editLower.value.trim();
      // 如果上下偏差互为正负且相等，说明是对称公差计算来的，清空它们
      if (currentUpper && currentLower &&
          currentUpper.replace(/^\+/, "") === currentLower.replace(/^-/, "") &&
          currentUpper !== currentLower) {
        editUpper.value = "";
        editLower.value = "";
      }
    }
  }
});

// Dynamic visibility event listeners for new fields
editChamferType?.addEventListener("change", () => {
  const type = normalizeAnnotationType(editAnnotationType?.value);
  applyDynamicFieldVisibility(type);
  refreshAnnotationDisplayText();
});
editChamferType?.addEventListener("input", () => {
  refreshAnnotationDisplayText();
});
editHoleType?.addEventListener("change", () => {
  const type = normalizeAnnotationType(editAnnotationType?.value);
  applyDynamicFieldVisibility(type);
  refreshAnnotationDisplayText();
});
editHoleType?.addEventListener("input", () => {
  refreshAnnotationDisplayText();
});
editHoleDepthType?.addEventListener("change", () => {
  const type = normalizeAnnotationType(editAnnotationType?.value);
  applyDynamicFieldVisibility(type);
  refreshAnnotationDisplayText();
});
editFitType?.addEventListener("change", () => {
  const type = normalizeAnnotationType(editAnnotationType?.value);
  applyDynamicFieldVisibility(type);
  refreshAnnotationDisplayText();
});
editFitType?.addEventListener("input", () => {
  refreshAnnotationDisplayText();
});
editAngleUnit?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editChamferAngle?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editChamferAngle?.addEventListener("input", () => {
  refreshAnnotationDisplayText();
});
editRoughnessParameter?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editRoughnessParameter?.addEventListener("input", () => {
  refreshAnnotationDisplayText();
});
editRoughnessUnit?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editWeldType?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editNoteTemplate?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editNoteTemplate?.addEventListener("input", () => {
  refreshAnnotationDisplayText();
});
editGdtMaterialCondition?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editHoleToleranceGrade?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editHoleToleranceGradeFit?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});
editShaftToleranceGrade?.addEventListener("change", () => {
  refreshAnnotationDisplayText();
});

// 符号快捷输入按钮点击事件
document.querySelectorAll(".symbol-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const symbol = btn.getAttribute("data-symbol");
    if (symbol && editDimensionText) {
      const cursorPos = editDimensionText.selectionStart;
      const textBefore = editDimensionText.value.substring(0, cursorPos);
      const textAfter = editDimensionText.value.substring(cursorPos);
      editDimensionText.value = textBefore + symbol + textAfter;
      editDimensionText.dataset.manual = "true";
      // 将光标移到插入符号之后
      const newPos = cursorPos + symbol.length;
      editDimensionText.setSelectionRange(newPos, newPos);
      editDimensionText.focus();
    }
  });
});

document.addEventListener("click", (e) => {
  cancelActionTooltip();
  if (!contextMenu.hidden && !contextMenu.contains(e.target)) {
    hideContextMenu();
  }
});

document.addEventListener("contextmenu", (e) => {
  cancelActionTooltip();
  if (!contextMenu.hidden) {
    hideContextMenu();
  }
});

// Modal event listeners
drawingInfoOpen?.addEventListener("click", openDrawingInfoModal);

async function downloadRawExcel() {
  if (!currentJobId || !rawExcelDownloadButton) return;
  if (!(await flushAnnotationStateBeforeExport())) {
    return;
  }
  const originalLabel = rawExcelDownloadButton.getAttribute("aria-label") || "";
  rawExcelDownloadButton.disabled = true;
  try {
    const response = await fetch(`/api/jobs/${currentJobId}/excel`, {
      method: "GET",
      credentials: "include",
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = buildRawExcelFilename();
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  } catch (err) {
    console.error("raw excel download failed", err);
    window.alert(t("exportTemplate.failed"));
  } finally {
    rawExcelDownloadButton.disabled = false;
    if (originalLabel) rawExcelDownloadButton.setAttribute("aria-label", originalLabel);
  }
}

function buildRawExcelFilename() {
  const stem = safeExportTemplateStem(exportTemplateDrawingStem());
  const date = new Date();
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  return `${stem}_raw_${yyyy}${mm}${dd}.xlsx`;
}

rawExcelDownloadButton?.addEventListener("click", downloadRawExcel);
drawingInfoClose?.addEventListener("click", closeDrawingInfoModal);
drawingInfoCancel?.addEventListener("click", closeDrawingInfoModal);
drawingInfoForm?.addEventListener("submit", saveDrawingInfo);
drawingInfoModal?.addEventListener("click", (event) => {
  if (event.target === drawingInfoModal) {
    closeDrawingInfoModal();
  }
});
modalCloseBtn.addEventListener("click", closeEditModal);
modalCancelBtn.addEventListener("click", closeEditModal);
modalSaveBtn.addEventListener("click", saveEditModal);
candidateModalClose?.addEventListener("click", () => closeManualCandidateModal(null));
candidateModalCancel?.addEventListener("click", () => closeManualCandidateModal(null));
candidateModalAdd?.addEventListener("click", confirmManualCandidateSelection);

// Collapsible symbol quick input
const symbolQuickInputHeader = document.querySelector(".symbol-quick-input-header");
if (symbolQuickInputHeader) {
  symbolQuickInputHeader.addEventListener("click", () => {
    const wrapper = symbolQuickInputHeader.closest(".symbol-quick-input");
    if (wrapper?.classList.contains("expanded")) {
      wrapper.classList.remove("expanded");
    } else {
      wrapper?.classList.add("expanded");
    }
  });
}

// Draggable modal dialog
let isDraggingModal = false;
let dragOffsetX = 0;
let dragOffsetY = 0;
const modalDialog = gdtEditModal?.querySelector(".modal-dialog");
const modalHeader = gdtEditModal?.querySelector(".modal-header");

if (modalHeader && modalDialog) {
  modalHeader.addEventListener("mousedown", (e) => {
    if (e.button !== 0) return; // Only left click
    isDraggingModal = true;
    const rect = modalDialog.getBoundingClientRect();
    dragOffsetX = e.clientX - rect.left;
    dragOffsetY = e.clientY - rect.top;
    modalHeader.style.cursor = "grabbing";
    e.preventDefault();
  });

  document.addEventListener("mousemove", (e) => {
    if (!isDraggingModal) return;
    const x = e.clientX - dragOffsetX;
    const y = e.clientY - dragOffsetY;
    // Keep within viewport bounds
    const maxX = window.innerWidth - modalDialog.offsetWidth - 8;
    const maxY = window.innerHeight - modalDialog.offsetHeight - 8;
    modalDialog.style.left = `${Math.max(8, Math.min(x, maxX))}px`;
    modalDialog.style.top = `${Math.max(8, Math.min(y, maxY))}px`;
    modalDialog.style.right = "auto";
    modalDialog.style.bottom = "auto";
  });

  document.addEventListener("mouseup", () => {
    if (isDraggingModal) {
      isDraggingModal = false;
      modalHeader.style.cursor = "grab";
    }
  });
}

manualCandidateModal?.addEventListener("click", (e) => {
  if (e.target === manualCandidateModal) closeManualCandidateModal(null);
});

document.addEventListener("keydown", (e) => {
  cancelActionTooltip();
  if (drawingInfoModal && !drawingInfoModal.hidden && e.key === "Escape") {
    closeDrawingInfoModal();
    return;
  }
  if (!gdtEditModal.hidden) {
    if (e.key === "Escape") closeEditModal();
    if (e.key === "Enter" && e.ctrlKey) saveEditModal();
  }
  if (manualCandidateModal && !manualCandidateModal.hidden) {
    if (e.key === "Escape") closeManualCandidateModal(null);
    if (e.key === "Enter" && e.ctrlKey) confirmManualCandidateSelection();
  }
});

window.addEventListener("resize", () => {
  sidePanelWidth = clampSidePanelWidth(sidePanelWidth);
  applyTopbarState();
  applySidePanelState();
  requestBubbleRelayout();
  updateAllCanvasPanStates();
});

window.addEventListener("beforeunload", (event) => {
  const exitSaveStarted = saveAnnotationStateOnPageExit();
  if (!annotationSaveInFlight && !annotationSaveTimer && !annotationSaveFailed) {
    return;
  }
  if (exitSaveStarted && !annotationSaveInFlight && !annotationSaveFailed) {
    return;
  }
  event.preventDefault();
  event.returnValue = "";
});

window.addEventListener("pagehide", () => {
  saveAnnotationStateOnPageExit();
});
