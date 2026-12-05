import uuid
from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    persona: Mapped[str] = mapped_column(String(40), default="regular_owner", nullable=False)
    ownership_goals: Mapped[list] = mapped_column(JSON, default=list)
    city: Mapped[str] = mapped_column(String(80), default="Bengaluru")
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    onboarding_step: Mapped[int] = mapped_column(Integer, default=1)
    onboarding_variant: Mapped[str] = mapped_column(String(40), default="vehicle_personalized")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    documents: Mapped[list["VehicleDocument"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    reminders: Mapped[list["Reminder"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    conversations: Mapped[list["Conversation"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    support_tickets: Mapped[list["SupportTicket"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    nickname: Mapped[str] = mapped_column(String(80), nullable=False)
    make: Mapped[str] = mapped_column(String(60), nullable=False)
    model: Mapped[str] = mapped_column(String(60), nullable=False)
    variant: Mapped[str] = mapped_column(String(80), default="")
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    fuel_type: Mapped[str] = mapped_column(String(30), default="Petrol")
    transmission: Mapped[str] = mapped_column(String(30), default="Automatic")
    registration_number: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    vin_masked: Mapped[str] = mapped_column(String(40), default="")
    odometer_km: Mapped[int] = mapped_column(Integer, default=0)
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    primary_driver: Mapped[str] = mapped_column(String(80), default="Self")
    usage_pattern: Mapped[str] = mapped_column(String(40), default="daily_commute")
    color_hex: Mapped[str] = mapped_column(String(16), default="#0284C7")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner: Mapped["User"] = relationship(back_populates="vehicles")
    documents: Mapped[list["VehicleDocument"]] = relationship(back_populates="vehicle", cascade="all, delete-orphan")
    maintenance_records: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="vehicle", cascade="all, delete-orphan")
    reminders: Mapped[list["Reminder"]] = relationship(back_populates="vehicle", cascade="all, delete-orphan")


class VehicleDocument(Base):
    __tablename__ = "vehicle_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vehicle_id: Mapped[str] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="CASCADE"), index=True)
    doc_type: Mapped[str] = mapped_column(String(40), nullable=False)  # insurance, puc, rc, service_invoice, warranty, driving_license
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(80), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    policy_or_cert_number: Mapped[str] = mapped_column(String(80), default="")
    provider_name: Mapped[str] = mapped_column(String(120), default="")
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    coverage_amount: Mapped[str] = mapped_column(String(60), default="")
    extracted_fields: Mapped[dict] = mapped_column(JSON, default=dict)
    raw_ocr_text: Mapped[str] = mapped_column(Text, default="")
    ocr_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    extraction_engine: Mapped[str] = mapped_column(String(80), default="ocr_structured_pipeline")
    user_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(30), default="valid")  # valid, expiring_soon, critical, expired, needs_review
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner: Mapped["User"] = relationship(back_populates="documents")
    vehicle: Mapped["Vehicle"] = relationship(back_populates="documents")


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vehicle_id: Mapped[str] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="CASCADE"), index=True)
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    service_type: Mapped[str] = mapped_column(String(100), nullable=False)
    workshop_name: Mapped[str] = mapped_column(String(120), default="")
    odometer_km: Mapped[int] = mapped_column(Integer, default=0)
    cost_inr: Mapped[float] = mapped_column(Float, default=0.0)
    notes: Mapped[str] = mapped_column(Text, default="")
    next_service_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    next_service_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    vehicle: Mapped["Vehicle"] = relationship(back_populates="maintenance_records")


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vehicle_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=True, index=True)
    document_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("vehicle_documents.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(40), default="custom")  # insurance_renewal, puc_renewal, maintenance, registration, custom
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    recurrence: Mapped[str] = mapped_column(String(30), default="once")  # once, quarterly, semi_annual, annual
    priority: Mapped[str] = mapped_column(String(20), default="medium")  # critical, high, medium, low
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)  # pending, completed, snoozed
    source: Mapped[str] = mapped_column(String(30), default="user_custom")  # ai_generated, document_ocr, user_custom, onboarding
    ai_rationale: Mapped[str] = mapped_column(Text, default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    owner: Mapped["User"] = relationship(back_populates="reminders")
    vehicle: Mapped["Vehicle | None"] = relationship(back_populates="reminders")


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vehicle_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(180), default="New Vehicle Consultation")
    mode: Mapped[str] = mapped_column(String(40), default="demo_fallback")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user, assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str] = mapped_column(String(60), default="")
    category: Mapped[str] = mapped_column(String(60), default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    groundedness_score: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    suggested_actions: Mapped[list] = mapped_column(JSON, default=list)
    guardrail_flags: Mapped[list] = mapped_column(JSON, default=list)
    provider_used: Mapped[str] = mapped_column(String(40), default="demo_fallback")
    feedback_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    feedback_helpful: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    resolved: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vehicle_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    ticket_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    subject: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="General Support")
    intent: Mapped[str] = mapped_column(String(60), default="general_inquiry")
    priority: Mapped[str] = mapped_column(String(10), default="P3")  # P1, P2, P3, P4
    sla_target_hours: Mapped[int] = mapped_column(Integer, default=24)
    status: Mapped[str] = mapped_column(String(40), default="triaged")  # triaged, escalated_simulated_queue, in_progress, resolved
    ai_suggested_resolution: Mapped[str] = mapped_column(Text, default="")
    ai_sources: Mapped[list] = mapped_column(JSON, default=list)
    assigned_queue: Mapped[str] = mapped_column(String(80), default="AI Tier-1 Triage")
    is_simulated_queue: Mapped[bool] = mapped_column(Boolean, default=True)
    escalated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    owner: Mapped["User"] = relationship(back_populates="support_tickets")


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"
    __table_args__ = (
        Index("ix_analytics_event_name_created", "event_name", "created_at"),
        Index("ix_analytics_user_created", "user_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    session_id: Mapped[str] = mapped_column(String(64), default="")
    event_name: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    persona: Mapped[str] = mapped_column(String(40), default="regular_owner")
    vehicle_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    properties: Mapped[dict] = mapped_column(JSON, default=dict)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    csat_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class EvalRun(Base):
    __tablename__ = "eval_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    run_name: Mapped[str] = mapped_column(String(120), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(40), default="v1.0-automotive-15")
    baseline_metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    rag_metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    case_results: Mapped[list] = mapped_column(JSON, default=list)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ExperimentAssignment(Base):
    __tablename__ = "experiment_assignments"
    __table_args__ = (
        Index("ix_exp_key_variant", "experiment_key", "variant"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    experiment_key: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    cohort_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    user_segment: Mapped[str] = mapped_column(String(50), default="all")
    variant: Mapped[str] = mapped_column(String(24), nullable=False)  # control, treatment
    primary_converted: Mapped[bool] = mapped_column(Boolean, default=False)
    primary_value: Mapped[float] = mapped_column(Float, default=0.0)
    secondary_metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
