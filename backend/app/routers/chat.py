from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.llm_provider import run_copilot_turn
from app.config import get_settings
from app.database import get_db
from app.models import (
    Conversation,
    MaintenanceRecord,
    Message,
    Reminder,
    User,
    Vehicle,
    VehicleDocument,
)
from app.schemas import (
    ChatCreateRequest,
    ChatMessageRequest,
    ConversationDetailResponse,
    ConversationSummaryResponse,
    MessageFeedbackRequest,
    MessageResponse,
)
from app.security import get_current_user
from app.services.analytics_service import track_event

router = APIRouter(prefix="/api/chat", tags=["AI Conversational Copilot"])


@router.get("/status")
def get_ai_status(current_user: User = Depends(get_current_user)):
    settings = get_settings()
    mode = settings.ai_provider_mode
    label_map = {
        "gemini_live": f"Live Gemini API ({settings.gemini_model})",
        "openai_live": f"Live OpenAI API ({settings.openai_model})",
        "demo_fallback": "Demo AI Mode — Grounded Local RAG Engine (Configure GEMINI_API_KEY or OPENAI_API_KEY for live LLM)",
    }
    return {
        "mode": mode,
        "label": label_map[mode],
        "is_demo_fallback": mode == "demo_fallback",
        "rag_enabled": True,
        "guardrails_enabled": True,
    }


@router.get("/suggested-prompts")
def get_suggested_prompts(
    vehicle_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    target = next((v for v in vehicles if v.id == vehicle_id), vehicles[0] if vehicles else None)
    vname = f"{target.nickname} ({target.make} {target.model})" if target else "my car"

    base_prompts = [
        f"Check my {vname} insurance and PUC expiry status — what needs renewal first?",
        f"Which insurance add-ons (Zero Dep, Engine Protect, RTI) are worth keeping for {vname}?",
        "My amber Check Engine light came on—how do I tell if it's safe to drive?",
        "What documents and RTO forms do I need to remove bank hypothecation from my RC?",
    ]
    if current_user.persona == "first_time_owner":
        base_prompts.insert(0, "I'm a first-time car owner — walk me through my essential 30-day ownership checklist.")
    elif current_user.persona == "multi_vehicle_household":
        base_prompts.insert(0, "Summarize upcoming insurance, PUC, and service deadlines across all my family vehicles.")
    else:
        base_prompts.append("Should I file a cashless insurance claim for a minor bumper dent or pay out of pocket?")
    return {"prompts": base_prompts[:5]}


@router.get("/conversations", response_model=list[ConversationSummaryResponse])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    out = []
    import re
    for c in convs:
        msgs = c.messages
        if msgs:
            clean = re.sub(r"[#*`>_]+", "", msgs[-1].content)
            clean = re.sub(r"\s+", " ", clean).strip()
            preview = clean[:110]
        else:
            preview = "Empty thread"
        out.append(
            ConversationSummaryResponse(
                id=c.id,
                vehicle_id=c.vehicle_id,
                title=c.title,
                mode=c.mode,
                message_count=len(msgs),
                last_message_preview=preview,
                updated_at=c.updated_at,
            )
        )
    return out


@router.post("/conversations", response_model=ConversationDetailResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ChatCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    conv = Conversation(
        user_id=current_user.id,
        vehicle_id=payload.vehicle_id,
        title=payload.title.strip() or "New Vehicle Consultation",
        mode=settings.ai_provider_mode,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationDetailResponse(
        id=conv.id,
        vehicle_id=conv.vehicle_id,
        title=conv.title,
        mode=conv.mode,
        messages=[],
        updated_at=conv.updated_at,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        settings = get_settings()
        if settings.is_vercel and settings.effective_database_url.startswith("sqlite"):
            conv = Conversation(
                id=conversation_id,
                user_id=current_user.id,
                vehicle_id=payload.vehicle_id,
                title=payload.content.strip()[:72] or "New Vehicle Consultation",
                mode=settings.ai_provider_mode,
            )
            db.add(conv)
            db.flush()
        else:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    return ConversationDetailResponse(
        id=conv.id,
        vehicle_id=conv.vehicle_id,
        title=conv.title,
        mode=conv.mode,
        messages=[MessageResponse.model_validate(m) for m in conv.messages],
        updated_at=conv.updated_at,
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        settings = get_settings()
        if settings.is_vercel and settings.effective_database_url.startswith("sqlite"):
            conv = Conversation(
                id=conversation_id,
                user_id=current_user.id,
                vehicle_id=payload.vehicle_id,
                title=payload.content.strip()[:72] or "New Vehicle Consultation",
                mode=settings.ai_provider_mode,
            )
            db.add(conv)
            db.flush()
        else:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()


@router.post("/conversations/{conversation_id}/messages")
def send_chat_message(
    conversation_id: str,
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        settings = get_settings()
        if settings.is_vercel and settings.effective_database_url.startswith("sqlite"):
            conv = Conversation(
                id=conversation_id,
                user_id=current_user.id,
                vehicle_id=payload.vehicle_id,
                title=payload.content.strip()[:72] or "New Vehicle Consultation",
                mode=settings.ai_provider_mode,
            )
            db.add(conv)
            db.flush()
        else:
            raise HTTPException(status_code=404, detail="Conversation not found.")

    active_vehicle_id = payload.vehicle_id or conv.vehicle_id
    if payload.vehicle_id:
        conv.vehicle_id = payload.vehicle_id

    is_first_turn = len(conv.messages) == 0
    history = [{"role": m.role, "content": m.content} for m in conv.messages[-8:]]

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.content.strip(),
    )
    db.add(user_msg)

    if is_first_turn and conv.title in ("New Vehicle Consultation", ""):
        conv.title = payload.content.strip()[:72]

    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    documents = db.query(VehicleDocument).filter(VehicleDocument.user_id == current_user.id).all()
    maintenance = db.query(MaintenanceRecord).filter(MaintenanceRecord.user_id == current_user.id).all()
    reminders = db.query(Reminder).filter(Reminder.user_id == current_user.id).all()

    result = run_copilot_turn(
        user=current_user,
        user_query=payload.content.strip(),
        vehicles=vehicles,
        documents=documents,
        maintenance=maintenance,
        reminders=reminders,
        history=history,
        active_vehicle_id=active_vehicle_id,
    )

    ai_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=result["content"],
        intent=result["intent"],
        category=result["category"],
        confidence=result["confidence"],
        groundedness_score=result["groundedness_score"],
        latency_ms=result["latency_ms"],
        sources=result["sources"],
        suggested_actions=result["suggested_actions"],
        guardrail_flags=result["guardrail_flags"],
        provider_used=result["provider_used"],
    )
    conv.mode = result["provider_used"]
    conv.updated_at = datetime.now(timezone.utc)
    db.add(ai_msg)
    db.add(conv)
    db.commit()
    db.refresh(user_msg)
    db.refresh(ai_msg)

    if is_first_turn:
        track_event(
            db,
            user_id=current_user.id,
            event_name="ai_conversation_started",
            persona=current_user.persona,
            vehicle_id=active_vehicle_id,
            latency_ms=result["latency_ms"],
            properties={"intent": result["intent"], "provider": result["provider_used"]},
        )

    # Auto-record query_resolved when groundedness & confidence are strong and no escalation needed
    if not result["needs_escalation"] and result["groundedness_score"] >= 0.78:
        track_event(
            db,
            user_id=current_user.id,
            event_name="query_resolved",
            persona=current_user.persona,
            vehicle_id=active_vehicle_id,
            latency_ms=result["latency_ms"],
            properties={"intent": result["intent"], "auto_assessed": True},
        )

    return {
        "conversation_id": conv.id,
        "conversation_title": conv.title,
        "user_message": MessageResponse.model_validate(user_msg).model_dump(),
        "assistant_message": MessageResponse.model_validate(ai_msg).model_dump(),
    }


@router.post("/messages/{message_id}/feedback", response_model=MessageResponse)
def submit_message_feedback(
    message_id: str,
    payload: MessageFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msg = (
        db.query(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(Message.id == message_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found.")

    msg.feedback_helpful = payload.helpful
    msg.feedback_rating = payload.rating or (5 if payload.helpful else 2)
    msg.resolved = payload.resolved
    db.add(msg)
    db.commit()
    db.refresh(msg)

    track_event(
        db,
        user_id=current_user.id,
        event_name="query_resolved" if payload.resolved else "csat_submitted",
        persona=current_user.persona,
        csat_score=float(msg.feedback_rating),
        properties={"helpful": payload.helpful, "intent": msg.intent},
    )
    return MessageResponse.model_validate(msg)
