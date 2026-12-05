"""Idempotent PostgreSQL Database Seeder for AutoAssist AI.

Seeds:
1. Three realistic demo accounts representing all 3 user personas:
   - Priya Sharma (Multi-Vehicle Household — 3 cars: Hyundai Creta, Honda City, Tata Nexon EV)
   - Aarav Mehta (First-Time Car Owner — Maruti Suzuki Baleno)
   - Rohan Kulkarni (Regular Vehicle Owner — Volkswagen Virtus GT)
2. Real watermarked synthetic PDF vehicle documents generated on disk & parsed via our real OCR pipeline
3. Maintenance logs, prioritized reminders, starter AI conversations, and sample support tickets
4. Labelled synthetic 45-day product analytics cohort events (~1,600 events across 180 synthetic users)
5. Initial Baseline vs RAG AI evaluation benchmark run
6. Labelled synthetic A/B experimentation cohorts for Experiments 1, 2, and 3 (1,800 rows total)
"""

from datetime import date, datetime, timedelta, timezone
import random
import uuid

from sqlalchemy.orm import Session

from app.ai.evaluator import run_comparative_evaluation
from app.ai.extractor import extract_document_payload, generate_synthetic_vehicle_pdf
from app.ai.rag_engine import compute_document_status
from app.config import get_settings
from app.models import (
    AnalyticsEvent,
    Conversation,
    EvalRun,
    ExperimentAssignment,
    MaintenanceRecord,
    Message,
    Reminder,
    SupportTicket,
    User,
    Vehicle,
    VehicleDocument,
)
from app.security import hash_password


def _stable_id(key: str) -> str:
    """Deterministic UUIDv5 so serverless instances share identical IDs for seeded demo entities."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"autoassist.ai:{key}"))


def _seed_pdf_doc(
    db: Session,
    user: User,
    vehicle: Vehicle,
    doc_type: str,
    issue_dt: date,
    expiry_dt: date,
    verified: bool = True,
) -> VehicleDocument:
    pdf_bytes, orig_name = generate_synthetic_vehicle_pdf(
        doc_type=doc_type,
        vehicle_reg=vehicle.registration_number,
        vehicle_name=f"{vehicle.year} {vehicle.make} {vehicle.model} {vehicle.variant}".strip(),
        owner_name=user.full_name,
        issue_dt=issue_dt,
        expiry_dt=expiry_dt,
    )
    doc_id = _stable_id(f"doc:{user.email}:{vehicle.registration_number}:{doc_type}")
    stored_name = f"{doc_id.replace('-', '')}.pdf"
    settings = get_settings()
    (settings.resolved_upload_dir / stored_name).write_bytes(pdf_bytes)

    extracted = extract_document_payload(
        content=pdf_bytes,
        filename=orig_name,
        mime_type="application/pdf",
        doc_type_hint=doc_type,
    )
    st, _ = compute_document_status(extracted["expiry_date"])

    doc = VehicleDocument(
        id=doc_id,
        user_id=user.id,
        vehicle_id=vehicle.id,
        doc_type=extracted["doc_type"],
        title=extracted["title"],
        original_filename=orig_name,
        stored_filename=stored_name,
        mime_type="application/pdf",
        file_size_bytes=len(pdf_bytes),
        policy_or_cert_number=extracted["policy_or_cert_number"],
        provider_name=extracted["provider_name"],
        issue_date=extracted["issue_date"],
        expiry_date=extracted["expiry_date"],
        coverage_amount=extracted["coverage_amount"],
        extracted_fields=extracted["extracted_fields"],
        raw_ocr_text=extracted["raw_ocr_text"],
        ocr_confidence=extracted["ocr_confidence"],
        extraction_engine=extracted["extraction_engine"],
        user_verified=verified,
        status=st,
        is_synthetic=True,
    )
    db.add(doc)
    db.flush()
    return doc


def _seed_analytics_cohort(db: Session) -> None:
    if db.query(AnalyticsEvent).filter(AnalyticsEvent.is_synthetic.is_(True)).first():
        return

    rng = random.Random(42)
    now = datetime.now(timezone.utc)
    personas = ["first_time_owner", "regular_owner", "multi_vehicle_household"]
    persona_weights = [0.34, 0.42, 0.24]
    events_batch: list[AnalyticsEvent] = []

    for i in range(180):
        uid = f"synth-user-{i:04d}"
        persona = rng.choices(personas, weights=persona_weights, k=1)[0]
        signup_days_ago = rng.randint(1, 44)
        t0 = now - timedelta(days=signup_days_ago, hours=rng.randint(1, 18))

        events_batch.append(
            AnalyticsEvent(
                user_id=uid,
                session_id=f"s-{i}-0",
                event_name="user_registration",
                persona=persona,
                is_synthetic=True,
                created_at=t0,
            )
        )

        # Onboarding completion (~82% personalized)
        onb_prob = 0.86 if persona != "first_time_owner" else 0.79
        if rng.random() < onb_prob:
            events_batch.append(
                AnalyticsEvent(
                    user_id=uid,
                    session_id=f"s-{i}-0",
                    event_name="onboarding_completed",
                    persona=persona,
                    is_synthetic=True,
                    created_at=t0 + timedelta(minutes=rng.randint(2, 9)),
                )
            )
            events_batch.append(
                AnalyticsEvent(
                    user_id=uid,
                    session_id=f"s-{i}-0",
                    event_name="vehicle_added",
                    persona=persona,
                    is_synthetic=True,
                    created_at=t0 + timedelta(minutes=rng.randint(3, 12)),
                )
            )

        # Document upload (~74%)
        if rng.random() < 0.74:
            events_batch.append(
                AnalyticsEvent(
                    user_id=uid,
                    session_id=f"s-{i}-1",
                    event_name="document_uploaded",
                    persona=persona,
                    is_synthetic=True,
                    created_at=t0 + timedelta(hours=rng.randint(1, 36)),
                )
            )
            events_batch.append(
                AnalyticsEvent(
                    user_id=uid,
                    session_id=f"s-{i}-1",
                    event_name="reminder_generated",
                    persona=persona,
                    is_synthetic=True,
                    created_at=t0 + timedelta(hours=rng.randint(1, 37)),
                )
            )
            if rng.random() < 0.78:
                events_batch.append(
                    AnalyticsEvent(
                        user_id=uid,
                        session_id=f"s-{i}-2",
                        event_name="reminder_completed",
                        persona=persona,
                        is_synthetic=True,
                        created_at=min(now - timedelta(hours=1), t0 + timedelta(days=rng.randint(2, 12))),
                    )
                )

        # AI Copilot engagement (~78% adoption)
        if rng.random() < 0.78:
            n_convs = rng.randint(1, 3)
            for c_idx in range(n_convs):
                day_offset = 0 if c_idx == 0 else rng.randint(2, max(2, min(signup_days_ago, 18)))
                tc = min(now - timedelta(minutes=30), t0 + timedelta(days=day_offset, hours=rng.randint(1, 8)))
                lat = int(rng.gauss(410, 85))
                lat = max(180, min(920, lat))
                events_batch.append(
                    AnalyticsEvent(
                        user_id=uid,
                        session_id=f"s-{i}-c{c_idx}",
                        event_name="ai_conversation_started",
                        persona=persona,
                        latency_ms=lat,
                        is_synthetic=True,
                        created_at=tc,
                    )
                )
                if rng.random() < 0.85:
                    csat = round(min(5.0, max(3.0, rng.gauss(4.55, 0.48))), 1)
                    events_batch.append(
                        AnalyticsEvent(
                            user_id=uid,
                            session_id=f"s-{i}-c{c_idx}",
                            event_name="query_resolved",
                            persona=persona,
                            latency_ms=lat,
                            csat_score=csat,
                            is_synthetic=True,
                            created_at=tc + timedelta(minutes=2),
                        )
                    )
                else:
                    events_batch.append(
                        AnalyticsEvent(
                            user_id=uid,
                            session_id=f"s-{i}-c{c_idx}",
                            event_name="support_escalation",
                            persona=persona,
                            csat_score=round(rng.uniform(3.4, 4.4), 1),
                            is_synthetic=True,
                            created_at=tc + timedelta(minutes=4),
                        )
                    )

        # Retention events at Day 7+ and Day 30+
        if signup_days_ago >= 7 and rng.random() < 0.62:
            t7 = min(now - timedelta(hours=2), t0 + timedelta(days=rng.randint(7, min(14, signup_days_ago))))
            events_batch.append(
                AnalyticsEvent(
                    user_id=uid,
                    session_id=f"s-{i}-d7",
                    event_name="ai_conversation_started",
                    persona=persona,
                    latency_ms=rng.randint(290, 520),
                    is_synthetic=True,
                    created_at=t7,
                )
            )
            events_batch.append(
                AnalyticsEvent(
                    user_id=uid,
                    session_id=f"s-{i}-d7",
                    event_name="query_resolved",
                    persona=persona,
                    csat_score=round(rng.uniform(4.2, 5.0), 1),
                    is_synthetic=True,
                    created_at=t7 + timedelta(minutes=2),
                )
            )

        if signup_days_ago >= 30 and rng.random() < 0.44:
            t30 = min(now - timedelta(hours=1), t0 + timedelta(days=rng.randint(29, signup_days_ago)))
            events_batch.append(
                AnalyticsEvent(
                    user_id=uid,
                    session_id=f"s-{i}-d30",
                    event_name="reminder_generated",
                    persona=persona,
                    is_synthetic=True,
                    created_at=t30 - timedelta(days=3),
                )
            )
            if rng.random() < 0.76:
                events_batch.append(
                    AnalyticsEvent(
                        user_id=uid,
                        session_id=f"s-{i}-d30",
                        event_name="reminder_completed",
                        persona=persona,
                        is_synthetic=True,
                        created_at=t30,
                    )
                )

    db.bulk_save_objects(events_batch)
    db.commit()


def _seed_experiments(db: Session) -> None:
    if db.query(ExperimentAssignment).first():
        return

    rng = random.Random(2026)
    segments = ["first_time_owner", "regular_owner", "multi_vehicle_household"]
    rows: list[ExperimentAssignment] = []

    # Experiment 1: Traditional FAQ vs Conversational AI (N=600)
    for idx in range(600):
        seg = segments[idx % 3]
        variant = "control" if idx % 2 == 0 else "treatment"
        base_conv = 0.56 if seg == "first_time_owner" else 0.63 if seg == "regular_owner" else 0.60
        trt_conv = 0.81 if seg == "first_time_owner" else 0.85 if seg == "regular_owner" else 0.87
        converted = rng.random() < (trt_conv if variant == "treatment" else base_conv)
        ttr = max(25.0, rng.gauss(78, 22) if variant == "treatment" else rng.gauss(245, 58))
        esc = 1.0 if rng.random() < (0.11 if variant == "treatment" else 0.29) else 0.0
        csat = min(5.0, max(1.0, rng.gauss(4.58, 0.45) if variant == "treatment" else rng.gauss(3.72, 0.65)))
        rows.append(
            ExperimentAssignment(
                experiment_key="exp1_faq_vs_copilot",
                cohort_user_id=f"exp1-u-{idx:04d}",
                user_segment=seg,
                variant=variant,
                primary_converted=converted,
                primary_value=1.0 if converted else 0.0,
                secondary_metrics={
                    "time_to_resolution_sec": round(ttr, 1),
                    "escalation_rate": esc,
                    "csat_score": round(csat, 2),
                },
                is_synthetic=True,
            )
        )

    # Experiment 2: Fixed Reminders vs Personalized AI Reminders (N=600)
    for idx in range(600):
        seg = segments[idx % 3]
        variant = "control" if idx % 2 == 0 else "treatment"
        base_conv = 0.52 if seg == "multi_vehicle_household" else 0.58
        trt_conv = 0.83 if seg == "multi_vehicle_household" else 0.79
        converted = rng.random() < (trt_conv if variant == "treatment" else base_conv)
        ctr = 1.0 if rng.random() < (0.64 if variant == "treatment" else 0.37) else 0.0
        ret30 = 1.0 if rng.random() < (0.48 if variant == "treatment" else 0.34) else 0.0
        dismiss = 1.0 if rng.random() < (0.16 if variant == "treatment" else 0.38) else 0.0
        rows.append(
            ExperimentAssignment(
                experiment_key="exp2_fixed_vs_ai_reminders",
                cohort_user_id=f"exp2-u-{idx:04d}",
                user_segment=seg,
                variant=variant,
                primary_converted=converted,
                primary_value=1.0 if converted else 0.0,
                secondary_metrics={
                    "notification_ctr": ctr,
                    "retained_30d": ret30,
                    "snooze_dismiss_rate": dismiss,
                },
                is_synthetic=True,
            )
        )

    # Experiment 3: Generic Onboarding vs Vehicle-Personalized Onboarding (N=600)
    for idx in range(600):
        seg = segments[idx % 3]
        variant = "control" if idx % 2 == 0 else "treatment"
        base_conv = 0.59 if seg == "first_time_owner" else 0.65
        trt_conv = 0.84 if seg == "first_time_owner" else 0.86
        converted = rng.random() < (trt_conv if variant == "treatment" else base_conv)
        doc_up = 1.0 if rng.random() < (0.76 if variant == "treatment" else 0.49) else 0.0
        ret7 = 1.0 if rng.random() < (0.65 if variant == "treatment" else 0.48) else 0.0
        ttfv = max(1.5, rng.gauss(4.2, 1.3) if variant == "treatment" else rng.gauss(9.8, 2.7))
        rows.append(
            ExperimentAssignment(
                experiment_key="exp3_generic_vs_personalized_onboarding",
                cohort_user_id=f"exp3-u-{idx:04d}",
                user_segment=seg,
                variant=variant,
                primary_converted=converted,
                primary_value=1.0 if converted else 0.0,
                secondary_metrics={
                    "first_doc_uploaded": doc_up,
                    "retained_7d": ret7,
                    "time_to_first_value_min": round(ttfv, 2),
                },
                is_synthetic=True,
            )
        )

    db.bulk_save_objects(rows)
    db.commit()


def seed_database(db: Session) -> None:
    """Idempotently populate demo accounts, vehicles, synthetic documents, analytics, eval, and experiments."""
    today = date.today()
    demo_pw = hash_password("AutoAssist@2026")

    # 1. Multi-Vehicle Household Persona (Primary showcase)
    priya = db.query(User).filter(User.email == "priya.sharma@demo.autoassist.ai").first()
    if not priya:
        priya = User(
            id=_stable_id("user:priya.sharma@demo.autoassist.ai"),
            email="priya.sharma@demo.autoassist.ai",
            full_name="Priya Sharma",
            password_hash=demo_pw,
            persona="multi_vehicle_household",
            city="Bengaluru",
            ownership_goals=["track_insurance_puc", "multi_car_calendar", "maintenance_budgeting", "claim_readiness"],
            onboarding_completed=True,
            onboarding_step=3,
            onboarding_variant="vehicle_personalized",
            is_synthetic=True,
        )
        db.add(priya)
        db.flush()

        creta = Vehicle(
            id=_stable_id("vehicle:KA 01 MJ 4821"),
            user_id=priya.id,
            nickname="Family Creta SX(O)",
            make="Hyundai",
            model="Creta",
            variant="1.5 Turbo SX(O) DCT",
            year=2022,
            fuel_type="Petrol",
            transmission="DCT Automatic",
            registration_number="KA 01 MJ 4821",
            vin_masked="MALPC813LNM***821",
            odometer_km=28650,
            purchase_date=date(2022, 6, 15),
            primary_driver="Priya Sharma",
            usage_pattern="mixed",
            color_hex="#0284C7",
        )
        nexon_ev = Vehicle(
            id=_stable_id("vehicle:KA 03 NE 7740"),
            user_id=priya.id,
            nickname="City Nexon.ev LR",
            make="Tata",
            model="Nexon.ev",
            variant="Empowered+ Long Range",
            year=2024,
            fuel_type="Electric",
            transmission="Single-Speed EV",
            registration_number="KA 03 NE 7740",
            vin_masked="MAT631102RP***740",
            odometer_km=11420,
            purchase_date=date(2024, 3, 20),
            primary_driver="Vikram Sharma",
            usage_pattern="daily_commute",
            color_hex="#10B981",
        )
        city = Vehicle(
            id=_stable_id("vehicle:KA 05 HC 2190"),
            user_id=priya.id,
            nickname="Parents Honda City",
            make="Honda",
            model="City",
            variant="ZX CVT i-VTEC",
            year=2021,
            fuel_type="Petrol",
            transmission="CVT Automatic",
            registration_number="KA 05 HC 2190",
            vin_masked="MAKGM665FMN***190",
            odometer_km=42100,
            purchase_date=date(2021, 9, 10),
            primary_driver="Ramesh Sharma",
            usage_pattern="family_errands",
            color_hex="#6366F1",
        )
        db.add_all([creta, nexon_ev, city])
        db.flush()

        # Synthetic PDFs run through REAL OCR extraction!
        creta_ins = _seed_pdf_doc(db, priya, creta, "insurance", today - timedelta(days=348), today + timedelta(days=17), verified=True)
        creta_puc = _seed_pdf_doc(db, priya, creta, "puc", today - timedelta(days=359), today + timedelta(days=6), verified=True)
        _seed_pdf_doc(db, priya, creta, "rc", date(2022, 6, 15), date(2037, 6, 14), verified=True)
        _seed_pdf_doc(db, priya, creta, "service_invoice", today - timedelta(days=92), today + timedelta(days=88), verified=True)

        _seed_pdf_doc(db, priya, nexon_ev, "insurance", today - timedelta(days=200), today + timedelta(days=165), verified=True)
        _seed_pdf_doc(db, priya, nexon_ev, "rc", date(2024, 3, 20), date(2039, 3, 19), verified=True)

        city_ins = _seed_pdf_doc(db, priya, city, "insurance", today - timedelta(days=372), today - timedelta(days=7), verified=False)
        city_puc = _seed_pdf_doc(db, priya, city, "puc", today - timedelta(days=340), today + timedelta(days=25), verified=True)

        # Maintenance Records
        db.add_all(
            [
                MaintenanceRecord(
                    user_id=priya.id,
                    vehicle_id=creta.id,
                    service_date=today - timedelta(days=92),
                    service_type="20,000 km Periodic Service",
                    workshop_name="Advaith Hyundai Authorized Center",
                    odometer_km=21200,
                    cost_inr=8950.0,
                    notes="Synthetic 5W-30 oil, oil/air/cabin filters, brake pad cleaning, wheel alignment & balancing.",
                    next_service_km=30000,
                    next_service_date=today + timedelta(days=38),
                ),
                MaintenanceRecord(
                    user_id=priya.id,
                    vehicle_id=nexon_ev.id,
                    service_date=today - timedelta(days=54),
                    service_type="10,000 km EV Inspection & Tire Rotation",
                    workshop_name="Key Motors Tata EV Service",
                    odometer_km=9850,
                    cost_inr=2450.0,
                    notes="HV battery SOH 99.1%, BMS firmware update, tire rotation, cabin filter replaced.",
                    next_service_km=20000,
                    next_service_date=today + timedelta(days=195),
                ),
                MaintenanceRecord(
                    user_id=priya.id,
                    vehicle_id=city.id,
                    service_date=today - timedelta(days=145),
                    service_type="40,000 km Major Service + CVT Fluid",
                    workshop_name="Dakshin Honda Service",
                    odometer_km=39400,
                    cost_inr=14600.0,
                    notes="CVT transmission fluid change, spark plugs, brake fluid flush, front wiper blades.",
                    next_service_km=50000,
                    next_service_date=today + timedelta(days=140),
                ),
            ]
        )

        # Reminders
        db.add_all(
            [
                Reminder(
                    user_id=priya.id,
                    vehicle_id=city.id,
                    document_id=city_ins.id,
                    title="URGENT: Reinstate Lapsed Motor Insurance — Parents Honda City",
                    description="Policy expired 7 days ago. Schedule digital vehicle inspection immediately to reinstate comprehensive coverage and preserve NCB within 90 days.",
                    category="insurance_renewal",
                    due_date=today + timedelta(days=1),
                    recurrence="annual",
                    priority="critical",
                    status="pending",
                    source="document_ocr",
                    ai_rationale="OCR detected policy expiry 7 days ago; immediate action prevents uninsured driving liability.",
                ),
                Reminder(
                    user_id=priya.id,
                    vehicle_id=creta.id,
                    document_id=creta_puc.id,
                    title="Renew PUC Certificate — Family Creta SX(O)",
                    description="BS-VI PUC expires in 6 days. Visit an authorized emission center (10 min) and upload the renewed slip.",
                    category="puc_renewal",
                    due_date=today + timedelta(days=4),
                    recurrence="annual",
                    priority="critical",
                    status="pending",
                    source="document_ocr",
                    ai_rationale="Critical 6-day PUC expiry threshold triggered from OCR-extracted certificate.",
                ),
                Reminder(
                    user_id=priya.id,
                    vehicle_id=creta.id,
                    document_id=creta_ins.id,
                    title="Compare & Renew Insurance Policy — Family Creta SX(O)",
                    description="Policy expires in 17 days. Confirm IDV, 35% NCB, Zero Depreciation, and Engine Protect add-ons before renewal.",
                    category="insurance_renewal",
                    due_date=today + timedelta(days=10),
                    recurrence="annual",
                    priority="high",
                    status="pending",
                    source="ai_generated",
                    ai_rationale="Vehicle is entering Year 4 — optimal window to lock Zero-Dep + Engine Protect add-ons.",
                ),
                Reminder(
                    user_id=priya.id,
                    vehicle_id=creta.id,
                    title="Book 30,000 km Periodic Service — Family Creta SX(O)",
                    description="Odometer at 28,650 km (~1,350 km remaining until 30k milestone).",
                    category="maintenance",
                    due_date=today + timedelta(days=28),
                    recurrence="semi_annual",
                    priority="medium",
                    status="pending",
                    source="ai_generated",
                    ai_rationale="Projected from recent odometer delta and last service interval.",
                ),
                Reminder(
                    user_id=priya.id,
                    vehicle_id=nexon_ev.id,
                    title="100% LFP Battery BMS Calibration Charge — City Nexon.ev",
                    description="Slow AC charge to 100% overnight to keep LFP State-of-Charge estimation accurate.",
                    category="maintenance",
                    due_date=today - timedelta(days=2),
                    recurrence="quarterly",
                    priority="low",
                    status="completed",
                    source="ai_generated",
                    ai_rationale="LFP EV best practice from AutoAssist EV Handbook [KB-EV-001].",
                    completed_at=datetime.now(timezone.utc) - timedelta(days=2),
                ),
            ]
        )

        # Starter AI Conversation
        conv = Conversation(
            id=_stable_id("conv:priya:initial"),
            user_id=priya.id,
            vehicle_id=creta.id,
            title="Household Compliance & Creta Renewal Check",
            mode="demo_fallback",
        )
        db.add(conv)
        db.flush()
        db.add_all(
            [
                Message(
                    conversation_id=conv.id,
                    role="user",
                    content="Which documents across my family cars need renewal first?",
                ),
                Message(
                    conversation_id=conv.id,
                    role="assistant",
                    content=(
                        "### Household Compliance Priority Summary\n"
                        "1. **Parents Honda City (`KA 05 HC 2190`) — Motor Insurance EXPIRED (7 days overdue)** "
                        "`[DOC-" + city_ins.id[:8].upper() + "]`: Needs immediate reinstatement with inspection to avoid losing your No Claim Bonus `[KB-INS-001]`.\n"
                        "2. **Family Creta SX(O) (`KA 01 MJ 4821`) — PUC Expiring in 6 days** "
                        "`[DOC-" + creta_puc.id[:8].upper() + "]`: Complete a quick 10-minute emission test at an authorized center `[KB-PUC-001]`.\n"
                        "3. **Family Creta SX(O) — Motor Insurance Expiring in 17 days** "
                        "`[DOC-" + creta_ins.id[:8].upper() + "]`: Good window to review IDV, NCB, and Zero-Depreciation + Engine Protect riders `[KB-INS-002]`.\n"
                        "4. **City Nexon.ev LR (`KA 03 NE 7740`)**: Fully compliant (Insurance valid 165 days; EV exempt from tailpipe PUC `[KB-EV-001]`).\n\n"
                        "---\n> **Regulatory & Policy Notice:** Always verify final policy status and terms directly with your insurer or official state transport portal."
                    ),
                    intent="document_ocr_management",
                    category="Documents & OCR",
                    confidence=0.94,
                    groundedness_score=0.96,
                    latency_ms=342,
                    sources=[
                        {"source_id": f"DOC-{city_ins.id[:8].upper()}", "source_type": "user_document", "title": f"Insurance — Parents Honda City", "reference_label": "Uploaded Document", "relevance_score": 0.96, "excerpt": "Expired 7 days ago"},
                        {"source_id": f"DOC-{creta_puc.id[:8].upper()}", "source_type": "user_document", "title": f"PUC — Family Creta SX(O)", "reference_label": "Uploaded Document", "relevance_score": 0.95, "excerpt": "Expires in 6 days"},
                        {"source_id": "KB-INS-001", "source_type": "knowledge_base", "title": "Motor Insurance Types & Renewal", "reference_label": "AutoAssist Curated Insurance Handbook", "relevance_score": 0.92, "excerpt": "Lapsed policy & NCB 90-day rule"},
                    ],
                    suggested_actions=[
                        {"type": "navigate", "label": "Inspect Uploaded Vehicle Documents", "payload": {"route": "/documents"}},
                    ],
                    guardrail_flags=["regulatory_verification_notice"],
                    provider_used="demo_fallback",
                    feedback_helpful=True,
                    feedback_rating=5,
                    resolved=True,
                ),
            ]
        )

        # Sample Support Ticket
        db.add(
            SupportTicket(
                user_id=priya.id,
                vehicle_id=city.id,
                ticket_code="AA-SUP-48210",
                subject="Need steps to reinstate lapsed Honda City insurance without losing NCB",
                description="Our parents' Honda City policy expired 7 days ago. Will we lose our 35% NCB and do we need a physical inspection?",
                category="Insurance & Claims",
                intent="insurance_renewal_coverage",
                priority="P2",
                sla_target_hours=8,
                status="escalated_simulated_queue",
                ai_suggested_resolution=(
                    "AI Suggested Resolution [KB-INS-001]: Because the policy lapsed only 7 days ago (well under the 90-day NCB forfeiture window), "
                    "you can generally preserve your accumulated NCB, though your insurer will typically require a quick digital/video inspection "
                    "before activating Own-Damage cover. Confirm exact reinstatement terms directly with your insurer."
                ),
                ai_sources=[{"source_id": "KB-INS-001", "source_type": "knowledge_base", "title": "Motor Insurance Types & Renewal", "excerpt": "NCB 90-day window & lapse inspection"}],
                assigned_queue="Simulated Policy & Renewal Desk",
                is_simulated_queue=True,
                escalated_at=datetime.now(timezone.utc) - timedelta(hours=3),
            )
        )

    # 2. First-Time Car Owner Persona
    aarav = db.query(User).filter(User.email == "aarav.mehta@demo.autoassist.ai").first()
    if not aarav:
        aarav = User(
            id=_stable_id("user:aarav.mehta@demo.autoassist.ai"),
            email="aarav.mehta@demo.autoassist.ai",
            full_name="Aarav Mehta",
            password_hash=demo_pw,
            persona="first_time_owner",
            city="Pune",
            ownership_goals=["learn_car_basics", "track_insurance_puc", "first_year_maintenance"],
            onboarding_completed=True,
            onboarding_step=3,
            onboarding_variant="vehicle_personalized",
            is_synthetic=True,
        )
        db.add(aarav)
        db.flush()

        baleno = Vehicle(
            id=_stable_id("vehicle:MH 12 TR 6512"),
            user_id=aarav.id,
            nickname="My First Baleno",
            make="Maruti Suzuki",
            model="Baleno",
            variant="Alpha AGS",
            year=2025,
            fuel_type="Petrol",
            transmission="AMT Automatic",
            registration_number="MH 12 TR 6512",
            vin_masked="MBHEWB22SSM***512",
            odometer_km=4280,
            purchase_date=today - timedelta(days=190),
            primary_driver="Aarav Mehta",
            usage_pattern="daily_commute",
            color_hex="#0EA5E9",
        )
        db.add(baleno)
        db.flush()

        _seed_pdf_doc(db, aarav, baleno, "insurance", today - timedelta(days=190), today + timedelta(days=175), verified=True)
        _seed_pdf_doc(db, aarav, baleno, "rc", today - timedelta(days=185), today + timedelta(days=5290), verified=True)

        db.add(
            MaintenanceRecord(
                user_id=aarav.id,
                vehicle_id=baleno.id,
                service_date=today - timedelta(days=155),
                service_type="1,000 km First Free Inspection",
                workshop_name="Sai Service NEXA Pune",
                odometer_km=1080,
                cost_inr=0.0,
                notes="First free OEM inspection completed; all fluids & fasteners verified.",
                next_service_km=5000,
                next_service_date=today + timedelta(days=20),
            )
        )
        db.add(
            Reminder(
                user_id=aarav.id,
                vehicle_id=baleno.id,
                title="Book 5,000 km Second Free Inspection — My First Baleno",
                description="Approaching 5,000 km milestone (currently 4,280 km). Completing OEM checkups keeps factory warranty active.",
                category="maintenance",
                due_date=today + timedelta(days=14),
                recurrence="once",
                priority="high",
                status="pending",
                source="onboarding",
                ai_rationale="First-time owner warranty protection reminder [KB-OWN-001].",
            )
        )

    # 3. Regular Vehicle Owner Persona
    rohan = db.query(User).filter(User.email == "rohan.kulkarni@demo.autoassist.ai").first()
    if not rohan:
        rohan = User(
            id=_stable_id("user:rohan.kulkarni@demo.autoassist.ai"),
            email="rohan.kulkarni@demo.autoassist.ai",
            full_name="Rohan Kulkarni",
            password_hash=demo_pw,
            persona="regular_owner",
            city="Mumbai",
            ownership_goals=["track_insurance_puc", "maintenance_budgeting", "claim_readiness"],
            onboarding_completed=True,
            onboarding_step=3,
            onboarding_variant="vehicle_personalized",
            is_synthetic=True,
        )
        db.add(rohan)
        db.flush()

        virtus = Vehicle(
            id=_stable_id("vehicle:MH 01 DE 9044"),
            user_id=rohan.id,
            nickname="Virtus GT Plus",
            make="Volkswagen",
            model="Virtus",
            variant="1.5 TSI GT Plus DSG",
            year=2023,
            fuel_type="Petrol",
            transmission="DSG Automatic",
            registration_number="MH 01 DE 9044",
            vin_masked="MEXK23609PT***044",
            odometer_km=24800,
            purchase_date=date(2023, 5, 10),
            primary_driver="Rohan Kulkarni",
            usage_pattern="weekend_highway",
            color_hex="#E11D48",
        )
        db.add(virtus)
        db.flush()

        _seed_pdf_doc(db, rohan, virtus, "insurance", today - timedelta(days=342), today + timedelta(days=23), verified=True)
        _seed_pdf_doc(db, rohan, virtus, "puc", today - timedelta(days=351), today + timedelta(days=14), verified=True)
        _seed_pdf_doc(db, rohan, virtus, "service_invoice", today - timedelta(days=110), today + timedelta(days=255), verified=True)

        db.add(
            MaintenanceRecord(
                user_id=rohan.id,
                vehicle_id=virtus.id,
                service_date=today - timedelta(days=110),
                service_type="15,000 km Annual Service",
                workshop_name="Volkswagen Mumbai West",
                odometer_km=15400,
                cost_inr=11400.0,
                notes="VW 508.00 synthetic oil, filters, DSG health scan, brake pad check.",
                next_service_km=30000,
                next_service_date=today + timedelta(days=70),
            )
        )
        db.add(
            Reminder(
                user_id=rohan.id,
                vehicle_id=virtus.id,
                title="Renew PUC Certificate — Virtus GT Plus",
                description="PUC expires in 14 days. Complete emission check before weekend highway drive.",
                category="puc_renewal",
                due_date=today + timedelta(days=9),
                recurrence="annual",
                priority="high",
                status="pending",
                source="document_ocr",
                ai_rationale="OCR expiry detection for MH 01 DE 9044.",
            )
        )

    db.commit()

    # 4. Seed Synthetic Analytics Cohort
    _seed_analytics_cohort(db)

    # 5. Seed Initial Comparative AI Evaluation Run
    if not db.query(EvalRun).first():
        eval_res = run_comparative_evaluation("Initial Synthetic Benchmark: Baseline vs AutoAssist RAG")
        db.add(
            EvalRun(
                run_name=eval_res["run_name"],
                dataset_version=eval_res["dataset_version"],
                baseline_metrics=eval_res["baseline_metrics"],
                rag_metrics=eval_res["rag_metrics"],
                case_results=eval_res["case_results"],
                is_synthetic=True,
            )
        )
        db.commit()

    # 6. Seed 3 A/B Experiments
    _seed_experiments(db)
