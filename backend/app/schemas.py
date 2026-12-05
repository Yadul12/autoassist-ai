from datetime import date, datetime
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field


PersonaType = Literal["first_time_owner", "regular_owner", "multi_vehicle_household"]
DocType = Literal["insurance", "puc", "rc", "service_invoice", "warranty", "driving_license"]
ReminderCategory = Literal["insurance_renewal", "puc_renewal", "maintenance", "registration", "custom"]
ReminderPriority = Literal["critical", "high", "medium", "low"]
ReminderRecurrence = Literal["once", "quarterly", "semi_annual", "annual"]


# --- Auth & Onboarding ---
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    persona: PersonaType = "regular_owner"
    city: str = Field(default="Bengaluru", max_length=80)
    ownership_goals: list[str] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class DemoLoginRequest(BaseModel):
    persona: PersonaType = "multi_vehicle_household"


class OnboardingUpdateRequest(BaseModel):
    persona: PersonaType
    city: str = Field(default="Bengaluru", max_length=80)
    ownership_goals: list[str] = Field(default_factory=list)
    onboarding_completed: bool = True
    onboarding_step: int = 3
    vehicle: dict[str, Any] | None = None


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    persona: str
    ownership_goals: list[str]
    city: str
    onboarding_completed: bool
    onboarding_step: int
    onboarding_variant: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Vehicles & Maintenance ---
class VehicleCreate(BaseModel):
    nickname: str = Field(min_length=1, max_length=80)
    make: str = Field(min_length=1, max_length=60)
    model: str = Field(min_length=1, max_length=60)
    variant: str = Field(default="", max_length=80)
    year: int = Field(ge=1990, le=2030)
    fuel_type: str = Field(default="Petrol", max_length=30)
    transmission: str = Field(default="Automatic", max_length=30)
    registration_number: str = Field(min_length=4, max_length=32)
    vin_masked: str = Field(default="", max_length=40)
    odometer_km: int = Field(default=0, ge=0, le=1000000)
    purchase_date: date | None = None
    primary_driver: str = Field(default="Self", max_length=80)
    usage_pattern: str = Field(default="daily_commute", max_length=40)
    color_hex: str = Field(default="#0284C7", max_length=16)


class VehicleUpdate(BaseModel):
    nickname: str | None = Field(default=None, min_length=1, max_length=80)
    variant: str | None = Field(default=None, max_length=80)
    odometer_km: int | None = Field(default=None, ge=0, le=1000000)
    primary_driver: str | None = Field(default=None, max_length=80)
    usage_pattern: str | None = Field(default=None, max_length=40)
    color_hex: str | None = Field(default=None, max_length=16)


class MaintenanceCreate(BaseModel):
    service_date: date
    service_type: str = Field(min_length=2, max_length=100)
    workshop_name: str = Field(default="", max_length=120)
    odometer_km: int = Field(default=0, ge=0)
    cost_inr: float = Field(default=0.0, ge=0)
    notes: str = Field(default="", max_length=1000)
    next_service_km: int | None = Field(default=None, ge=0)
    next_service_date: date | None = None


class MaintenanceResponse(BaseModel):
    id: str
    vehicle_id: str
    service_date: date
    service_type: str
    workshop_name: str
    odometer_km: int
    cost_inr: float
    notes: str
    next_service_km: int | None
    next_service_date: date | None
    created_at: datetime

    model_config = {"from_attributes": True}


class VehicleInsightCard(BaseModel):
    id: str
    vehicle_id: str
    vehicle_name: str
    severity: Literal["critical", "warning", "info", "positive"]
    category: str
    title: str
    summary: str
    recommended_action: str
    action_type: Literal["create_reminder", "open_documents", "ask_copilot", "view_maintenance"]
    action_payload: dict[str, Any] = Field(default_factory=dict)


class VehicleSummaryResponse(BaseModel):
    id: str
    nickname: str
    make: str
    model: str
    variant: str
    year: int
    fuel_type: str
    transmission: str
    registration_number: str
    vin_masked: str
    odometer_km: int
    purchase_date: date | None
    primary_driver: str
    usage_pattern: str
    color_hex: str
    compliance_score: int = 100
    insurance_status: str = "missing"
    puc_status: str = "missing"
    rc_status: str = "missing"
    pending_reminders_count: int = 0
    documents_count: int = 0
    last_service_date: date | None = None
    created_at: datetime


# --- Documents & OCR ---
class DocumentUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=140)
    doc_type: DocType | None = None
    policy_or_cert_number: str | None = Field(default=None, max_length=80)
    provider_name: str | None = Field(default=None, max_length=120)
    issue_date: date | None = None
    expiry_date: date | None = None
    coverage_amount: str | None = Field(default=None, max_length=60)
    extracted_fields: dict[str, Any] | None = None
    user_verified: bool | None = True


class DocumentResponse(BaseModel):
    id: str
    vehicle_id: str
    vehicle_label: str = ""
    doc_type: str
    title: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    policy_or_cert_number: str
    provider_name: str
    issue_date: date | None
    expiry_date: date | None
    days_until_expiry: int | None = None
    coverage_amount: str
    extracted_fields: dict[str, Any]
    raw_ocr_text: str
    ocr_confidence: float
    extraction_engine: str
    user_verified: bool
    status: str
    is_synthetic: bool
    created_at: datetime


class SampleDocGenerateRequest(BaseModel):
    vehicle_id: str
    doc_type: Literal["insurance", "puc", "rc", "service_invoice"] = "insurance"


# --- Reminders ---
class ReminderCreate(BaseModel):
    vehicle_id: str | None = None
    document_id: str | None = None
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=1000)
    category: ReminderCategory = "custom"
    due_date: date
    recurrence: ReminderRecurrence = "once"
    priority: ReminderPriority = "medium"


class ReminderUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    due_date: date | None = None
    recurrence: ReminderRecurrence | None = None
    priority: ReminderPriority | None = None
    status: Literal["pending", "completed", "snoozed"] | None = None


class ReminderResponse(BaseModel):
    id: str
    vehicle_id: str | None
    vehicle_label: str = ""
    document_id: str | None
    title: str
    description: str
    category: str
    due_date: date
    days_remaining: int
    recurrence: str
    priority: str
    status: str
    source: str
    ai_rationale: str
    completed_at: datetime | None
    created_at: datetime


# --- Conversational AI ---
class ChatCreateRequest(BaseModel):
    vehicle_id: str | None = None
    title: str = Field(default="New Vehicle Consultation", max_length=180)


class ChatMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=3000)
    vehicle_id: str | None = None


class MessageFeedbackRequest(BaseModel):
    helpful: bool
    rating: int | None = Field(default=None, ge=1, le=5)
    resolved: bool = True


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    intent: str
    category: str
    confidence: float
    groundedness_score: float
    latency_ms: int
    sources: list[dict[str, Any]]
    suggested_actions: list[dict[str, Any]]
    guardrail_flags: list[str]
    provider_used: str
    feedback_rating: int | None
    feedback_helpful: bool | None
    resolved: bool | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationSummaryResponse(BaseModel):
    id: str
    vehicle_id: str | None
    title: str
    mode: str
    message_count: int
    last_message_preview: str
    updated_at: datetime


class ConversationDetailResponse(BaseModel):
    id: str
    vehicle_id: str | None
    title: str
    mode: str
    messages: list[MessageResponse]
    updated_at: datetime


# --- Customer Support Intelligence ---
class SupportTriageRequest(BaseModel):
    subject: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=8, max_length=3000)
    vehicle_id: str | None = None
    conversation_id: str | None = None
    auto_escalate: bool = False


class SupportTicketUpdate(BaseModel):
    status: Literal["triaged", "escalated_simulated_queue", "in_progress", "resolved"] | None = None
    resolution_notes: str | None = Field(default=None, max_length=2000)


class SupportTicketResponse(BaseModel):
    id: str
    ticket_code: str
    vehicle_id: str | None
    vehicle_label: str = ""
    conversation_id: str | None
    subject: str
    description: str
    category: str
    intent: str
    priority: str
    sla_target_hours: int
    status: str
    ai_suggested_resolution: str
    ai_sources: list[dict[str, Any]]
    assigned_queue: str
    is_simulated_queue: bool
    escalated_at: datetime | None
    resolved_at: datetime | None
    resolution_notes: str
    created_at: datetime
