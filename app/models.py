import re
from typing import Any, ClassVar, Literal

from pydantic import BaseModel, Field, model_validator

from app.config import DEFAULT_OCR_PROVIDER


class OcrOptions(BaseModel):
    provider: str = DEFAULT_OCR_PROVIDER
    lang: str = "ch"
    ocr_version: str = "PP-OCRv5"
    device: str = "cpu"
    use_doc_orientation_classify: bool = False
    use_doc_unwarping: bool = False
    use_textline_orientation: bool = False
    model_profile: Literal["auto", "mobile", "server"] = "auto"
    vlm_crop_reread: Literal["auto", "off", "uncertain", "all"] = "auto"


class PreprocessOptions(BaseModel):
    enabled: bool = False
    scale: float = 1.0
    grayscale: bool = False
    autocontrast: bool = False
    threshold: bool = False
    sharpen: bool = False


class RuleOptions(BaseModel):
    general_tolerance_standard: str | None = None
    expand_quantity: bool = False
    exclude_reference: bool = False
    exclude_basic: bool = False
    protected_areas: list[dict[str, Any]] = Field(default_factory=list)
    project_id: str = "default"


class RevisionCompareRequest(BaseModel):
    deleted_policy: Literal["keep_gap", "renumber"] = "keep_gap"
    apply_inheritance: bool = True


class CustomDictionaryEntryRequest(BaseModel):
    misread_text: str = ""
    ground_truth: str
    project_id: str = "default"


class ReprocessJobRequest(BaseModel):
    protected_areas: list[dict[str, Any]] = Field(default_factory=list)
    vlm_crop_reread: Literal["auto", "off", "uncertain", "all"] | None = None
    general_tolerance_standard: str | None = None


class ProcessingOptions(BaseModel):
    ocr: OcrOptions = Field(default_factory=OcrOptions)
    preprocess: PreprocessOptions = Field(default_factory=PreprocessOptions)
    rules: RuleOptions = Field(default_factory=RuleOptions)


class PageArtifact(BaseModel):
    page: int
    original_image_url: str
    ocr_image_url: str
    preprocessed: bool
    width: int
    height: int
    source_pixels: int | None = None
    requested_scale: float | None = None
    effective_scale: float | None = None
    estimated_ocr_pixels: int | None = None
    processing_mode: str | None = None
    ocr_strategy: str | None = None
    ocr_provider: str | None = None
    tile_count: int | None = None
    logical_ocr_calls: int = 0
    from_cache: bool = False
    notices: list[str] = Field(default_factory=list)
    segmentation_regions: list["SegmentationRegion"] = Field(default_factory=list)
    diagnostic_regions: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)


class SegmentationRegion(BaseModel):
    kind: str
    bbox: list[float] = Field(default_factory=list)
    polygon: list[list[float]] = Field(default_factory=list)
    score: float | None = None


class TextBox(BaseModel):
    page: int
    text: str
    confidence: float | None = None
    bbox: list[float] = Field(default_factory=list)
    block: str = "body"


class DimensionHit(BaseModel):
    page: int
    text: str
    value: str
    unit: str | None = None
    bbox: list[float] = Field(default_factory=list)
    source_text: str


class ToleranceHit(BaseModel):
    page: int
    text: str
    kind: str
    nominal: str | None = None
    upper: str | None = None
    lower: str | None = None
    bbox: list[float] = Field(default_factory=list)
    source_text: str


class GdtDimensionHit(BaseModel):
    PROPERTY_KEYS: ClassVar[set[str]] = {
        "symmetric",
        "gdt_diameter_zone",
        "gdt_extended",
        "gdt_tangent",
        "gdt_free",
        "gdt_full",
        "gdt_material_condition",
        "thread_type",
        "thread_pitch",
        "thread_tolerance",
        "thread_direction",
        "hole_type",
        "hole_depth_type",
        "hole_depth",
        "hole_secondary_diameter",
        "hole_secondary_depth",
        "hole_countersink_angle",
        "hole_tolerance_grade",
        "limit_upper",
        "limit_lower",
        "hole_note",
        "chamfer_type",
        "chamfer_angle",
        "angle_unit",
        "roughness_parameter",
        "roughness_unit",
        "fit_type",
        "shaft_tolerance_grade",
        "weld_type",
        "note_template",
    }

    bubble_number: int
    page: int
    text: str
    category: str
    annotation_type: str | None = None
    gage: str | None = None
    quantity: int | None = None
    nominal: str | None = None
    upper: str | None = None
    lower: str | None = None
    unit: str | None = None
    gdt_symbol: str | None = None
    datums: str | None = None
    modifier: str | None = None
    angle: float | None = None
    bbox: list[float] = Field(default_factory=list)
    source_text: str
    manual: bool = False
    properties: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def collect_legacy_properties(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        properties = dict(data.get("properties") or {})
        for key in cls.PROPERTY_KEYS:
            if key in data and data[key] is not None and key not in properties:
                properties[key] = data[key]
        data = dict(data)
        data["properties"] = properties
        return data

    @model_validator(mode="before")
    @classmethod
    def restore_misread_diameter_prefix(cls, data: Any) -> Any:
        if not isinstance(data, dict) or data.get("category") not in {"diameter", "inferred_diameter"}:
            return data
        nominal = str(data.get("nominal") or "").strip()
        match = re.fullmatch(r"0(?P<value>[1-9]\d{0,3}\.\d{3})", nominal)
        if match is None or str(data.get("text") or "").strip() != nominal:
            return data
        data = dict(data)
        data["nominal"] = match.group("value")
        data["text"] = f"⌀{match.group('value')}"
        data["annotation_type"] = data.get("annotation_type") or "diameter"
        return data


class Characteristic(BaseModel):
    id: str
    bubble_number: int | None = None
    page: int
    type: Literal["dimension", "note"] = "dimension"
    subtype: Literal[
        "linear",
        "diameter",
        "radius",
        "tolerance",
        "fit",
        "process_note",
        "inspection_note",
        "datum_note",
        "other",
    ]
    raw_text: str
    normalized_text: str
    nominal: str | None = None
    upper: str | None = None
    lower: str | None = None
    unit: str | None = None
    bbox: list[float] = Field(default_factory=list)
    polygon: list[list[float]] = Field(default_factory=list)
    orientation: float = 0.0
    detector_confidence: float | None = None
    ocr_confidence: float | None = None
    confidence: float | None = None
    model_version: str | None = None
    source: Literal["model", "legacy", "manual"] = "model"
    review_status: Literal["confirmed", "rejected"] | None = None
    evidence: dict[str, Any] = Field(default_factory=dict)


class InspectionToleranceV2(BaseModel):
    type: Literal[
        "none",
        "symmetric",
        "asymmetric",
        "limits",
        "fit",
        "general",
        "basic",
        "reference",
    ] = "none"
    upper: str | None = None
    lower: str | None = None
    fit_class: str | None = None
    inherited: bool = False
    source: str | None = None


class InspectionDatumReferenceV2(BaseModel):
    datum: str
    modifier: str | None = None


class InspectionGdtV2(BaseModel):
    characteristic: str | None = None
    tolerance_value: str | None = None
    zone_shape: str | None = None
    modifiers: list[str] = Field(default_factory=list)
    datum_references: list[InspectionDatumReferenceV2] = Field(default_factory=list)


class InspectionSurfaceRoughnessV2(BaseModel):
    parameter: str | None = None
    value: str | None = None
    unit: str | None = None


class InspectionAnchorCandidateV2(BaseModel):
    point: list[float]
    score: float = Field(ge=0.0, le=1.0)
    path: list[list[float]] = Field(default_factory=list)


class InspectionGeometryV2(BaseModel):
    coordinate_space: Literal["normalized_page"] = "normalized_page"
    page_width: int = Field(ge=1)
    page_height: int = Field(ge=1)
    bbox: list[float] = Field(default_factory=list)
    polygon: list[list[float]] = Field(default_factory=list)
    orientation: float = 0.0
    leader_path: list[list[float]] = Field(default_factory=list)
    arrow_anchor: list[float] | None = None
    anchor_candidates: list[InspectionAnchorCandidateV2] = Field(default_factory=list)
    association_ambiguous: bool = False


class InspectionConfidenceV2(BaseModel):
    detector: float | None = Field(default=None, ge=0.0, le=1.0)
    text: float | None = Field(default=None, ge=0.0, le=1.0)
    parser: float | None = Field(default=None, ge=0.0, le=1.0)
    association: float | None = Field(default=None, ge=0.0, le=1.0)
    agreement: float | None = Field(default=None, ge=0.0, le=1.0)
    overall: float | None = Field(default=None, ge=0.0, le=1.0)
    calibration_version: str = "unvalidated-v1"


class InspectionItemV2(BaseModel):
    schema_version: Literal["2.0"] = "2.0"
    id: str
    page: int = Field(ge=1)
    bubble_number: int | None = Field(default=None, ge=1)
    kind: Literal["dimension", "gdt", "surface_roughness", "technical_requirement"]
    subtype: str
    quantity: int | None = Field(default=None, ge=1)
    raw_text: str
    normalized_text: str
    nominal: str | None = None
    unit: str | None = None
    tolerance: InspectionToleranceV2 = Field(default_factory=InspectionToleranceV2)
    gdt: InspectionGdtV2 | None = None
    surface_roughness: InspectionSurfaceRoughnessV2 | None = None
    geometry: InspectionGeometryV2
    confidence: InspectionConfidenceV2 = Field(default_factory=InspectionConfidenceV2)
    source: Literal["model", "legacy", "manual", "hybrid"] = "legacy"
    model_versions: dict[str, str] = Field(default_factory=dict)
    review_status: Literal["confirmed", "rejected"] | None = None
    evidence: dict[str, Any] = Field(default_factory=dict)


class InspectionItemPatchV2(BaseModel):
    id: str
    raw_text: str | None = None
    normalized_text: str | None = None
    subtype: str | None = None
    quantity: int | None = Field(default=None, ge=1)
    nominal: str | None = None
    unit: str | None = None
    tolerance: InspectionToleranceV2 | None = None
    gdt: InspectionGdtV2 | None = None
    surface_roughness: InspectionSurfaceRoughnessV2 | None = None
    geometry: InspectionGeometryV2 | None = None
    review_status: Literal["confirmed", "rejected"] | None = None


class InspectionItemsPatchRequestV2(BaseModel):
    items: list[InspectionItemPatchV2]


class InspectionItemsResponseV2(BaseModel):
    schema_version: Literal["2.0"] = "2.0"
    job_id: str
    items: list[InspectionItemV2] = Field(default_factory=list)


class ReviewQueueResponseV2(BaseModel):
    job_id: str
    items: list[InspectionItemV2] = Field(default_factory=list)
    suspected_misses: list[dict[str, Any]] = Field(default_factory=list)


class V2JobResponse(BaseModel):
    schema_version: Literal["2.0"] = "2.0"
    job_id: str
    status: str
    message: str | None = None
    progress: int = 0
    summary: dict[str, int] = Field(default_factory=dict)
    stages: list[dict[str, Any]] = Field(default_factory=list)
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class GdtCandidate(BaseModel):
    page: int
    text: str
    category: str
    annotation_type: str | None = None
    gage: str | None = None
    quantity: int | None = None
    score: int
    status: str
    reasons: list[str] = Field(default_factory=list)
    nominal: str | None = None
    upper: str | None = None
    lower: str | None = None
    unit: str | None = None
    gdt_symbol: str | None = None
    datums: str | None = None
    modifier: str | None = None
    angle: float | None = None
    properties: dict[str, Any] = Field(default_factory=dict)
    bbox: list[float] = Field(default_factory=list)
    source_text: str


class PipelineResult(BaseModel):
    job_id: str
    original_filename: str
    pages: int
    options: ProcessingOptions
    page_artifacts: list[PageArtifact]
    ocr_items: list[TextBox]
    dimensions: list[DimensionHit]
    tolerances: list[ToleranceHit]
    gdt_dimensions: list[GdtDimensionHit]
    characteristics: list[Characteristic] = Field(default_factory=list)
    standard_characteristics: list[dict[str, Any]] = Field(default_factory=list)
    quality_gate_summary: dict[str, int] = Field(default_factory=dict)
    inspection_items_v2: list[InspectionItemV2] = Field(default_factory=list)
    gdt_candidates: list[GdtCandidate] = Field(default_factory=list)
    excel_path: str
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class ProcessResponse(BaseModel):
    job_id: str
    status: str
    message: str | None = None
    original_filename: str | None = None
    progress: int = 0
    excel_url: str | None = None
    summary: dict[str, int] = Field(default_factory=dict)
    page_artifacts: list[PageArtifact] = Field(default_factory=list)
    dimensions: list[DimensionHit] = Field(default_factory=list)
    tolerances: list[ToleranceHit] = Field(default_factory=list)
    gdt_dimensions: list[GdtDimensionHit] = Field(default_factory=list)
    characteristics: list[Characteristic] = Field(default_factory=list)
    standard_characteristics: list[dict[str, Any]] = Field(default_factory=list)
    quality_gate_summary: dict[str, int] = Field(default_factory=dict)
    inspection_items_v2: list[InspectionItemV2] = Field(default_factory=list)
    gdt_candidates: list[GdtCandidate] = Field(default_factory=list)
    ocr_items: list[TextBox] = Field(default_factory=list)
    diagnostics: dict[str, Any] = Field(default_factory=dict)
    annotation_state: dict[str, Any] = Field(default_factory=dict)


class PdfPreviewPage(BaseModel):
    page: int
    thumbnail_url: str
    width: int
    height: int


class PdfPreviewResponse(BaseModel):
    upload_token: str
    original_filename: str
    page_count: int
    pages: list[PdfPreviewPage] = Field(default_factory=list)


class AnnotationStateRequest(BaseModel):
    gdt_dimensions: list[GdtDimensionHit] = Field(default_factory=list)
    characteristics: list[Characteristic] = Field(default_factory=list)
    bubble_positions: dict[str, dict[str, float]] = Field(default_factory=dict)
    drawing_metadata: dict[str, str] = Field(default_factory=dict)
    bubble_style: str | None = None
    bubble_scale: float | None = None
    show_bubbles: bool | None = None
    show_borders: bool | None = None


class AnnotationStateResponse(BaseModel):
    annotation_state: dict[str, Any] = Field(default_factory=dict)


class RegionOcrRequest(BaseModel):
    page: int
    bbox: list[float]
    rotation_deg: int | None = None


class RegionOcrResponse(BaseModel):
    ocr_items: list[TextBox] = Field(default_factory=list)
    gdt_dimensions: list[GdtDimensionHit] = Field(default_factory=list)
    rotations_tried: list[int] = Field(default_factory=list)
    error: str | None = None
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class JobSummary(BaseModel):
    job_id: str
    status: str
    message: str | None = None
    progress: int = 0
    original_filename: str | None = None
    is_sample_drawing: bool = False
    created_at: float
    updated_at: float
    pages: int = 0
    dimensions: int = 0
    gdt_dimensions: int = 0
    notes: int = 0
    total_inspection_items: int = 0


class JobListResponse(BaseModel):
    jobs: list[JobSummary] = Field(default_factory=list)
    total: int = 0


class AuthUserResponse(BaseModel):
    user_id: str
    unionid: str | None = None
    openid: str | None = None
    nickname: str | None = None
    avatar_url: str | None = None
    account_status: str = "active"
    daily_task_limit: int | None = None
    is_admin: bool = False


class AuthMeResponse(BaseModel):
    authenticated: bool
    user: AuthUserResponse | None = None
    sample_experience: bool = False
    account_status: str | None = None


class AdminCsrfResponse(BaseModel):
    csrf_token: str


class AdminDashboardResponse(BaseModel):
    range_days: int
    since: float
    users_total: int
    users_new: int
    users_active: int
    jobs_total: int
    jobs_by_status: dict[str, int] = Field(default_factory=dict)
    success_rate: float = 0.0
    average_duration_seconds: float = 0.0
    feedback_total: int = 0
    queue_depth: int = 0
    storage_bytes: dict[str, int] = Field(default_factory=dict)


class AdminUserItem(BaseModel):
    user_id: str
    unionid: str | None = None
    openid: str | None = None
    nickname: str | None = None
    avatar_url: str | None = None
    status: str = "active"
    daily_task_limit: int
    admin_note: str = ""
    service_account_connected: bool = False
    is_admin: bool = False
    created_at: float
    last_login_at: float
    jobs_total: int = 0
    jobs_today: int = 0
    jobs_succeeded: int = 0
    jobs_failed: int = 0


class AdminUserListResponse(BaseModel):
    users: list[AdminUserItem] = Field(default_factory=list)
    total: int = 0


class AdminUserUpdateRequest(BaseModel):
    status: str | None = None
    daily_task_limit: int | None = Field(default=None, ge=1, le=1000)
    admin_note: str | None = Field(default=None, max_length=2000)


class AdminJobItem(JobSummary):
    user_id: str | None = None
    user_nickname: str | None = None
    ocr_provider: str | None = None
    duration_seconds: float = 0.0
    upload_available: bool = False
    result_available: bool = False


class AdminJobListResponse(BaseModel):
    jobs: list[AdminJobItem] = Field(default_factory=list)
    total: int = 0


class AdminAuditItem(BaseModel):
    audit_id: int
    actor_user_id: str
    action: str
    target_type: str
    target_id: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    ip_address: str = ""
    user_agent: str = ""
    created_at: float


class AdminAuditListResponse(BaseModel):
    audit_logs: list[AdminAuditItem] = Field(default_factory=list)
    total: int = 0


class WechatQrResponse(BaseModel):
    login_id: str
    qr_url: str
    expires_at: float


class WechatQrStatusResponse(BaseModel):
    status: str
    expires_at: float | None = None
    user: AuthUserResponse | None = None


class FeedbackRequest(BaseModel):
    rating: str
    message: str = ""
    contact: str = ""


class FeedbackAttachment(BaseModel):
    attachment_id: int
    name: str
    content_type: str = ""
    size: int = 0


class FeedbackRecord(BaseModel):
    feedback_id: int
    job_id: str
    user_id: str | None = None
    rating: str
    message: str = ""
    contact: str = ""
    attachments: list[FeedbackAttachment] = Field(default_factory=list)
    created_at: float
    updated_at: float | None = None
    status: str = "pending"
    assigned_admin_user_id: str | None = None
    user_unread: bool = False
    admin_unread: bool = True
    messages: list["FeedbackMessageRecord"] = Field(default_factory=list)


class FeedbackMessageRecord(BaseModel):
    message_id: int
    feedback_id: int
    sender_user_id: str
    sender_role: str
    body: str
    visibility: str = "public"
    created_at: float


class FeedbackMessageRequest(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


class AdminFeedbackMessageRequest(FeedbackMessageRequest):
    visibility: str = "public"


class AdminFeedbackUpdateRequest(BaseModel):
    status: str | None = None
    assigned_admin_user_id: str | None = None


class FeedbackThreadListResponse(BaseModel):
    feedback: list[FeedbackRecord] = Field(default_factory=list)
    total: int = 0
    unread: int = 0


class FeedbackUnreadResponse(BaseModel):
    unread: int = 0


class NotificationDeliveryRecord(BaseModel):
    delivery_id: int
    feedback_id: int
    message_id: int | None = None
    recipient_user_id: str
    channel: str
    status: str
    payload: dict = Field(default_factory=dict)
    error: str = ""
    created_at: float
    updated_at: float


class NotificationDeliveryListResponse(BaseModel):
    deliveries: list[NotificationDeliveryRecord] = Field(default_factory=list)


class FeedbackResponse(BaseModel):
    feedback: FeedbackRecord


class FeedbackListItem(FeedbackRecord):
    job: JobSummary | None = None


class FeedbackListResponse(BaseModel):
    feedback: list[FeedbackListItem] = Field(default_factory=list)


class CleanupResponse(BaseModel):
    removed: dict[str, int] = Field(default_factory=dict)
