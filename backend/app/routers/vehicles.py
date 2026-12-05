from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.rag_engine import compute_document_status
from app.database import get_db
from app.models import MaintenanceRecord, Reminder, User, Vehicle, VehicleDocument
from app.schemas import (
    MaintenanceCreate,
    MaintenanceResponse,
    VehicleCreate,
    VehicleInsightCard,
    VehicleSummaryResponse,
    VehicleUpdate,
)
from app.security import get_current_user
from app.services.analytics_service import track_event
from app.services.automation_service import compute_vehicle_health, generate_vehicle_insights

router = APIRouter(prefix="/api/vehicles", tags=["Vehicles"])


def _to_summary(
    v: Vehicle,
    docs: list[VehicleDocument],
    rems: list[Reminder],
    maint: list[MaintenanceRecord],
) -> VehicleSummaryResponse:
    health = compute_vehicle_health(v, docs, rems, maint)
    return VehicleSummaryResponse(
        id=v.id,
        nickname=v.nickname,
        make=v.make,
        model=v.model,
        variant=v.variant,
        year=v.year,
        fuel_type=v.fuel_type,
        transmission=v.transmission,
        registration_number=v.registration_number,
        vin_masked=v.vin_masked,
        odometer_km=v.odometer_km,
        purchase_date=v.purchase_date,
        primary_driver=v.primary_driver,
        usage_pattern=v.usage_pattern,
        color_hex=v.color_hex,
        created_at=v.created_at,
        **health,
    )


@router.get("", response_model=list[VehicleSummaryResponse])
def list_vehicles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = (
        db.query(Vehicle)
        .filter(Vehicle.user_id == current_user.id)
        .order_by(Vehicle.created_at.asc())
        .all()
    )
    docs = db.query(VehicleDocument).filter(VehicleDocument.user_id == current_user.id).all()
    rems = db.query(Reminder).filter(Reminder.user_id == current_user.id).all()
    maint = db.query(MaintenanceRecord).filter(MaintenanceRecord.user_id == current_user.id).all()
    return [_to_summary(v, docs, rems, maint) for v in vehicles]


@router.get("/insights/all", response_model=list[VehicleInsightCard])
def get_all_vehicle_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    docs = db.query(VehicleDocument).filter(VehicleDocument.user_id == current_user.id).all()
    maint = db.query(MaintenanceRecord).filter(MaintenanceRecord.user_id == current_user.id).all()
    rems = db.query(Reminder).filter(Reminder.user_id == current_user.id).all()
    cards = generate_vehicle_insights(current_user, vehicles, docs, maint, rems)
    return [VehicleInsightCard(**c) for c in cards]


@router.post("", response_model=VehicleSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = Vehicle(
        user_id=current_user.id,
        nickname=payload.nickname.strip(),
        make=payload.make.strip(),
        model=payload.model.strip(),
        variant=payload.variant.strip(),
        year=payload.year,
        fuel_type=payload.fuel_type,
        transmission=payload.transmission,
        registration_number=payload.registration_number.strip().upper(),
        vin_masked=payload.vin_masked.strip().upper(),
        odometer_km=payload.odometer_km,
        purchase_date=payload.purchase_date,
        primary_driver=payload.primary_driver.strip(),
        usage_pattern=payload.usage_pattern,
        color_hex=payload.color_hex,
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)

    track_event(
        db,
        user_id=current_user.id,
        event_name="vehicle_added",
        persona=current_user.persona,
        vehicle_id=vehicle.id,
        properties={"make": vehicle.make, "model": vehicle.model, "fuel_type": vehicle.fuel_type},
    )
    return _to_summary(vehicle, [], [], [])


@router.get("/{vehicle_id}")
def get_vehicle_detail(
    vehicle_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = (
        db.query(Vehicle)
        .filter(Vehicle.id == vehicle_id, Vehicle.user_id == current_user.id)
        .first()
    )
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    docs = db.query(VehicleDocument).filter(VehicleDocument.vehicle_id == vehicle.id).all()
    maint = (
        db.query(MaintenanceRecord)
        .filter(MaintenanceRecord.vehicle_id == vehicle.id)
        .order_by(MaintenanceRecord.service_date.desc())
        .all()
    )
    rems = (
        db.query(Reminder)
        .filter(Reminder.vehicle_id == vehicle.id)
        .order_by(Reminder.due_date.asc())
        .all()
    )
    summary = _to_summary(vehicle, docs, rems, maint)
    insights = generate_vehicle_insights(current_user, [vehicle], docs, maint, rems)

    doc_items = []
    for d in docs:
        st, days = compute_document_status(d.expiry_date)
        doc_items.append(
            {
                "id": d.id,
                "doc_type": d.doc_type,
                "title": d.title,
                "policy_or_cert_number": d.policy_or_cert_number,
                "provider_name": d.provider_name,
                "expiry_date": d.expiry_date.isoformat() if d.expiry_date else None,
                "days_until_expiry": days,
                "status": st,
                "user_verified": d.user_verified,
            }
        )

    return {
        "vehicle": summary.model_dump(),
        "documents": doc_items,
        "maintenance_records": [MaintenanceResponse.model_validate(m).model_dump() for m in maint],
        "reminders": [
            {
                "id": r.id,
                "title": r.title,
                "category": r.category,
                "due_date": r.due_date.isoformat(),
                "priority": r.priority,
                "status": r.status,
                "source": r.source,
            }
            for r in rems
        ],
        "insights": insights,
    }


@router.patch("/{vehicle_id}", response_model=VehicleSummaryResponse)
def update_vehicle(
    vehicle_id: str,
    payload: VehicleUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = (
        db.query(Vehicle)
        .filter(Vehicle.id == vehicle_id, Vehicle.user_id == current_user.id)
        .first()
    )
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(vehicle, field, val)
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)

    docs = db.query(VehicleDocument).filter(VehicleDocument.vehicle_id == vehicle.id).all()
    rems = db.query(Reminder).filter(Reminder.vehicle_id == vehicle.id).all()
    maint = db.query(MaintenanceRecord).filter(MaintenanceRecord.vehicle_id == vehicle.id).all()
    return _to_summary(vehicle, docs, rems, maint)


@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle(
    vehicle_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = (
        db.query(Vehicle)
        .filter(Vehicle.id == vehicle_id, Vehicle.user_id == current_user.id)
        .first()
    )
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    db.delete(vehicle)
    db.commit()


@router.post("/{vehicle_id}/maintenance", response_model=MaintenanceResponse, status_code=status.HTTP_201_CREATED)
def add_maintenance_record(
    vehicle_id: str,
    payload: MaintenanceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = (
        db.query(Vehicle)
        .filter(Vehicle.id == vehicle_id, Vehicle.user_id == current_user.id)
        .first()
    )
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    rec = MaintenanceRecord(
        user_id=current_user.id,
        vehicle_id=vehicle.id,
        **payload.model_dump(),
    )
    if payload.odometer_km > vehicle.odometer_km:
        vehicle.odometer_km = payload.odometer_km
        db.add(vehicle)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return MaintenanceResponse.model_validate(rec)
