from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Reminder, User, Vehicle
from app.schemas import (
    AuthResponse,
    DemoLoginRequest,
    LoginRequest,
    OnboardingUpdateRequest,
    RegisterRequest,
    UserResponse,
)
from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.services.analytics_service import track_event

router = APIRouter(prefix="/api/auth", tags=["Authentication & Onboarding"])

DEMO_EMAIL_BY_PERSONA = {
    "multi_vehicle_household": "priya.sharma@demo.autoassist.ai",
    "first_time_owner": "aarav.mehta@demo.autoassist.ai",
    "regular_owner": "rohan.kulkarni@demo.autoassist.ai",
}


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        persona=payload.persona,
        city=payload.city.strip(),
        ownership_goals=payload.ownership_goals,
        onboarding_completed=False,
        onboarding_step=1,
        onboarding_variant="vehicle_personalized",
        is_synthetic=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    track_event(
        db,
        user_id=user.id,
        event_name="user_registration",
        persona=user.persona,
        properties={"city": user.city, "variant": user.onboarding_variant},
    )

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/demo-login", response_model=AuthResponse)
def demo_login(payload: DemoLoginRequest, db: Session = Depends(get_db)):
    email = DEMO_EMAIL_BY_PERSONA.get(payload.persona)
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo persona account not seeded yet.")
    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.put("/onboarding", response_model=UserResponse)
def update_onboarding(
    payload: OnboardingUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.persona = payload.persona
    current_user.city = payload.city
    current_user.ownership_goals = payload.ownership_goals
    current_user.onboarding_completed = payload.onboarding_completed
    current_user.onboarding_step = payload.onboarding_step
    db.add(current_user)

    created_vehicle: Vehicle | None = None
    if payload.vehicle and payload.vehicle.get("make") and payload.vehicle.get("model"):
        vdata = payload.vehicle
        created_vehicle = Vehicle(
            user_id=current_user.id,
            nickname=str(vdata.get("nickname") or f"{vdata['make']} {vdata['model']}")[:80],
            make=str(vdata["make"])[:60],
            model=str(vdata["model"])[:60],
            variant=str(vdata.get("variant") or "")[:80],
            year=int(vdata.get("year") or date.today().year),
            fuel_type=str(vdata.get("fuel_type") or "Petrol")[:30],
            transmission=str(vdata.get("transmission") or "Automatic")[:30],
            registration_number=str(vdata.get("registration_number") or "KA 01 AA 0001").upper()[:32],
            odometer_km=int(vdata.get("odometer_km") or 5000),
            primary_driver=str(vdata.get("primary_driver") or current_user.full_name)[:80],
            usage_pattern=str(vdata.get("usage_pattern") or "daily_commute")[:40],
        )
        db.add(created_vehicle)
        db.flush()

        # Starter personalized reminder based on persona + vehicle
        starter = Reminder(
            user_id=current_user.id,
            vehicle_id=created_vehicle.id,
            title=f"Upload Insurance & PUC for {created_vehicle.nickname}",
            description=(
                "Complete your vehicle compliance vault by uploading Insurance & PUC PDFs so AutoAssist OCR "
                "can track expiry dates automatically."
            ),
            category="insurance_renewal",
            due_date=date.today() + timedelta(days=3),
            priority="high",
            source="onboarding",
            ai_rationale=f"Personalized onboarding action for {payload.persona.replace('_', ' ')} profile.",
        )
        db.add(starter)

    db.commit()
    db.refresh(current_user)

    if created_vehicle:
        track_event(
            db,
            user_id=current_user.id,
            event_name="vehicle_added",
            persona=current_user.persona,
            vehicle_id=created_vehicle.id,
            properties={"source": "onboarding", "make": created_vehicle.make},
        )
        track_event(
            db,
            user_id=current_user.id,
            event_name="reminder_generated",
            persona=current_user.persona,
            vehicle_id=created_vehicle.id,
            properties={"source": "onboarding"},
        )

    if payload.onboarding_completed:
        track_event(
            db,
            user_id=current_user.id,
            event_name="onboarding_completed",
            persona=current_user.persona,
            properties={"goals": payload.ownership_goals, "added_vehicle": bool(created_vehicle)},
        )

    return UserResponse.model_validate(current_user)
