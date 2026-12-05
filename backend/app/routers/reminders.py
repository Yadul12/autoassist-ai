from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.rag_engine import compute_document_status
from app.database import get_db
from app.models import MaintenanceRecord, Reminder, User, Vehicle, VehicleDocument
from app.schemas import ReminderCreate, ReminderResponse, ReminderUpdate
from app.security import get_current_user
from app.services.analytics_service import track_event
from app.services.automation_service import generate_ai_smart_reminders

router = APIRouter(prefix="/api/reminders", tags=["Smart Automation & Reminders"])


def _to_reminder_response(r: Reminder, vmap: dict[str, Vehicle]) -> ReminderResponse:
    veh = vmap.get(r.vehicle_id) if r.vehicle_id else None
    vlabel = f"{veh.nickname} ({veh.registration_number})" if veh else "All Vehicles"
    days_rem = (r.due_date - date.today()).days
    return ReminderResponse(
        id=r.id,
        vehicle_id=r.vehicle_id,
        vehicle_label=vlabel,
        document_id=r.document_id,
        title=r.title,
        description=r.description,
        category=r.category,
        due_date=r.due_date,
        days_remaining=days_rem,
        recurrence=r.recurrence,
        priority=r.priority,
        status=r.status,
        source=r.source,
        ai_rationale=r.ai_rationale,
        completed_at=r.completed_at,
        created_at=r.created_at,
    )


@router.get("", response_model=list[ReminderResponse])
def list_reminders(
    status_filter: str | None = None,
    vehicle_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    vmap = {v.id: v for v in vehicles}
    q = db.query(Reminder).filter(Reminder.user_id == current_user.id)
    if status_filter and status_filter != "all":
        q = q.filter(Reminder.status == status_filter)
    if vehicle_id:
        q = q.filter(Reminder.vehicle_id == vehicle_id)
    rows = q.order_by(Reminder.due_date.asc()).all()
    return [_to_reminder_response(r, vmap) for r in rows]


@router.post("", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: ReminderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    vmap = {v.id: v for v in vehicles}
    if payload.vehicle_id and payload.vehicle_id not in vmap:
        raise HTTPException(status_code=404, detail="Selected vehicle not found.")

    rem = Reminder(
        user_id=current_user.id,
        vehicle_id=payload.vehicle_id,
        document_id=payload.document_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category,
        due_date=payload.due_date,
        recurrence=payload.recurrence,
        priority=payload.priority,
        status="pending",
        source="user_custom",
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)

    track_event(
        db,
        user_id=current_user.id,
        event_name="reminder_generated",
        persona=current_user.persona,
        vehicle_id=rem.vehicle_id,
        properties={"category": rem.category, "source": "user_custom"},
    )
    return _to_reminder_response(rem, vmap)


@router.post("/generate-ai")
def run_ai_reminder_generation(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    vmap = {v.id: v for v in vehicles}
    docs = db.query(VehicleDocument).filter(VehicleDocument.user_id == current_user.id).all()
    maint = db.query(MaintenanceRecord).filter(MaintenanceRecord.user_id == current_user.id).all()
    existing = db.query(Reminder).filter(Reminder.user_id == current_user.id).all()

    created = generate_ai_smart_reminders(db, current_user, vehicles, docs, maint, existing)
    for rem in created:
        track_event(
            db,
            user_id=current_user.id,
            event_name="reminder_generated",
            persona=current_user.persona,
            vehicle_id=rem.vehicle_id,
            properties={"source": "ai_generated", "category": rem.category},
        )
    return {
        "created_count": len(created),
        "reminders": [_to_reminder_response(r, vmap).model_dump() for r in created],
    }


@router.patch("/{reminder_id}", response_model=ReminderResponse)
def update_reminder(
    reminder_id: str,
    payload: ReminderUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = (
        db.query(Reminder)
        .filter(Reminder.id == reminder_id, Reminder.user_id == current_user.id)
        .first()
    )
    if not rem:
        raise HTTPException(status_code=404, detail="Reminder not found.")

    was_completed = rem.status == "completed"
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(rem, field, val)

    if rem.status == "completed" and not was_completed:
        rem.completed_at = datetime.now(timezone.utc)
    elif rem.status != "completed":
        rem.completed_at = None

    db.add(rem)
    db.commit()
    db.refresh(rem)

    if rem.status == "completed" and not was_completed:
        track_event(
            db,
            user_id=current_user.id,
            event_name="reminder_completed",
            persona=current_user.persona,
            vehicle_id=rem.vehicle_id,
            properties={"category": rem.category, "source": rem.source},
        )

    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    return _to_reminder_response(rem, {v.id: v for v in vehicles})


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(
    reminder_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = (
        db.query(Reminder)
        .filter(Reminder.id == reminder_id, Reminder.user_id == current_user.id)
        .first()
    )
    if not rem:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    db.delete(rem)
    db.commit()


@router.get("/notifications")
def get_notification_center(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Consolidated Notification Center feed for header popover & alerts."""
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    vmap = {v.id: v for v in vehicles}
    rems = (
        db.query(Reminder)
        .filter(Reminder.user_id == current_user.id, Reminder.status == "pending")
        .order_by(Reminder.due_date.asc())
        .all()
    )
    docs = db.query(VehicleDocument).filter(VehicleDocument.user_id == current_user.id).all()

    alerts = []
    today = date.today()
    for d in docs:
        st, days = compute_document_status(d.expiry_date)
        if st in ("expired", "critical", "expiring_soon"):
            veh = vmap.get(d.vehicle_id)
            alerts.append(
                {
                    "id": f"doc-{d.id}",
                    "type": "document_expiry",
                    "severity": "critical" if st in ("expired", "critical") else "warning",
                    "title": f"{d.doc_type.upper()} {st.replace('_', ' ')}: {veh.nickname if veh else 'Vehicle'}",
                    "subtitle": (
                        f"Expired {abs(days)} {'day' if abs(days) == 1 else 'days'} ago"
                        if days is not None and days < 0
                        else f"Expires in {days} {'day' if days == 1 else 'days'} ({d.expiry_date})"
                    ),
                    "route": "/documents",
                }
            )

    for r in rems:
        days_rem = (r.due_date - today).days
        if days_rem <= 21:
            alerts.append(
                {
                    "id": f"rem-{r.id}",
                    "type": "reminder",
                    "severity": "critical" if days_rem <= 3 or r.priority == "critical" else "warning" if days_rem <= 10 else "info",
                    "title": r.title,
                    "subtitle": (
                        f"Overdue by {abs(days_rem)} {'day' if abs(days_rem) == 1 else 'days'}"
                        if days_rem < 0
                        else "Due today"
                        if days_rem == 0
                        else f"Due in {days_rem} {'day' if days_rem == 1 else 'days'} ({r.due_date.isoformat()})"
                    ),
                    "route": "/reminders",
                }
            )

    order = {"critical": 0, "warning": 1, "info": 2}
    alerts.sort(key=lambda a: order.get(a["severity"], 3))
    return {"unread_count": len(alerts), "alerts": alerts[:12]}
