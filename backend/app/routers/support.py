from datetime import datetime, timezone
import random
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.intent_classifier import classify_query
from app.ai.rag_engine import retrieve_kb_articles, retrieve_user_documents
from app.database import get_db
from app.models import SupportTicket, User, Vehicle, VehicleDocument
from app.schemas import SupportTicketResponse, SupportTicketUpdate, SupportTriageRequest
from app.security import get_current_user
from app.services.analytics_service import track_event

router = APIRouter(prefix="/api/support", tags=["Customer Support Intelligence"])


def _to_ticket_response(t: SupportTicket, vmap: dict[str, Vehicle]) -> SupportTicketResponse:
    veh = vmap.get(t.vehicle_id) if t.vehicle_id else None
    vlabel = f"{veh.nickname} ({veh.registration_number})" if veh else "General Account"
    return SupportTicketResponse(
        id=t.id,
        ticket_code=t.ticket_code,
        vehicle_id=t.vehicle_id,
        vehicle_label=vlabel,
        conversation_id=t.conversation_id,
        subject=t.subject,
        description=t.description,
        category=t.category,
        intent=t.intent,
        priority=t.priority,
        sla_target_hours=t.sla_target_hours,
        status=t.status,
        ai_suggested_resolution=t.ai_suggested_resolution,
        ai_sources=t.ai_sources or [],
        assigned_queue=t.assigned_queue,
        is_simulated_queue=t.is_simulated_queue,
        escalated_at=t.escalated_at,
        resolved_at=t.resolved_at,
        resolution_notes=t.resolution_notes,
        created_at=t.created_at,
    )


@router.get("/tickets", response_model=list[SupportTicketResponse])
def list_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    vmap = {v.id: v for v in vehicles}
    tickets = (
        db.query(SupportTicket)
        .filter(SupportTicket.user_id == current_user.id)
        .order_by(SupportTicket.created_at.desc())
        .all()
    )
    return [_to_ticket_response(t, vmap) for t in tickets]


@router.post("/tickets", response_model=SupportTicketResponse, status_code=status.HTTP_201_CREATED)
def triage_and_create_ticket(
    payload: SupportTriageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    combined_text = f"{payload.subject}. {payload.description}"
    cls = classify_query(combined_text)

    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    vmap = {v.id: v for v in vehicles}
    docs = db.query(VehicleDocument).filter(VehicleDocument.user_id == current_user.id).all()

    kb_hits = retrieve_kb_articles(combined_text, top_k=2)
    doc_hits = retrieve_user_documents(
        combined_text, docs, vmap, active_vehicle_id=payload.vehicle_id, top_k=2
    )
    sources = [
        {
            "source_id": h["source_id"],
            "source_type": h["source_type"],
            "title": h["title"],
            "excerpt": h["excerpt"],
        }
        for h in (doc_hits + kb_hits)
    ]

    if kb_hits:
        suggested = (
            f"AI Suggested Resolution [{kb_hits[0]['source_id']}]: {kb_hits[0]['content']}\n\n"
            "Note: Simulated support intelligence provides guidance from curated automotive SOPs and "
            "cannot directly access insurer or government RTO systems."
        )
    else:
        suggested = (
            "AI Triage Note: Categorized your request and attached your vehicle context. "
            "Escalate to our Simulated Human Specialist Queue if you need assisted follow-up."
        )

    should_escalate = payload.auto_escalate or cls.needs_escalation
    now = datetime.now(timezone.utc)
    code = f"AA-SUP-{random.randint(10000, 99999)}"
    while db.query(SupportTicket).filter(SupportTicket.ticket_code == code).first():
        code = f"AA-SUP-{random.randint(10000, 99999)}"

    ticket = SupportTicket(
        user_id=current_user.id,
        vehicle_id=payload.vehicle_id if payload.vehicle_id in vmap else None,
        conversation_id=payload.conversation_id,
        ticket_code=code,
        subject=payload.subject.strip(),
        description=payload.description.strip(),
        category=cls.category,
        intent=cls.intent,
        priority=cls.priority,
        sla_target_hours=cls.sla_target_hours,
        status="escalated_simulated_queue" if should_escalate else "triaged",
        ai_suggested_resolution=suggested,
        ai_sources=sources,
        assigned_queue=cls.assigned_queue if should_escalate else "AI Tier-1 Triage Assistant",
        is_simulated_queue=True,
        escalated_at=now if should_escalate else None,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    if should_escalate:
        track_event(
            db,
            user_id=current_user.id,
            event_name="support_escalation",
            persona=current_user.persona,
            vehicle_id=ticket.vehicle_id,
            properties={"priority": ticket.priority, "category": ticket.category, "queue": ticket.assigned_queue},
        )

    return _to_ticket_response(ticket, vmap)


@router.post("/tickets/{ticket_id}/escalate", response_model=SupportTicketResponse)
def escalate_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = (
        db.query(SupportTicket)
        .filter(SupportTicket.id == ticket_id, SupportTicket.user_id == current_user.id)
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    cls = classify_query(f"{ticket.subject} {ticket.description}")
    ticket.status = "escalated_simulated_queue"
    ticket.assigned_queue = cls.assigned_queue
    ticket.escalated_at = datetime.now(timezone.utc)
    if ticket.priority == "P4":
        ticket.priority = "P3"
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    track_event(
        db,
        user_id=current_user.id,
        event_name="support_escalation",
        persona=current_user.persona,
        vehicle_id=ticket.vehicle_id,
        properties={"ticket_code": ticket.ticket_code, "priority": ticket.priority},
    )
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    return _to_ticket_response(ticket, {v.id: v for v in vehicles})


@router.patch("/tickets/{ticket_id}", response_model=SupportTicketResponse)
def update_ticket(
    ticket_id: str,
    payload: SupportTicketUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = (
        db.query(SupportTicket)
        .filter(SupportTicket.id == ticket_id, SupportTicket.user_id == current_user.id)
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    if payload.status:
        ticket.status = payload.status
        if payload.status == "resolved":
            ticket.resolved_at = datetime.now(timezone.utc)
    if payload.resolution_notes is not None:
        ticket.resolution_notes = payload.resolution_notes

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    if payload.status == "resolved":
        track_event(
            db,
            user_id=current_user.id,
            event_name="query_resolved",
            persona=current_user.persona,
            vehicle_id=ticket.vehicle_id,
            properties={"source": "support_ticket", "ticket_code": ticket.ticket_code},
        )

    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    return _to_ticket_response(ticket, {v.id: v for v in vehicles})
