"""Smart automation: compliance scoring, AI vehicle insights, and smart reminder generation."""

from datetime import date, timedelta
from typing import Any
from sqlalchemy.orm import Session

from app.ai.rag_engine import compute_document_status
from app.models import MaintenanceRecord, Reminder, User, Vehicle, VehicleDocument


def compute_vehicle_health(
    vehicle: Vehicle,
    documents: list[VehicleDocument],
    reminders: list[Reminder],
    maintenance: list[MaintenanceRecord],
) -> dict[str, Any]:
    v_docs = [d for d in documents if d.vehicle_id == vehicle.id]
    v_rems = [r for r in reminders if r.vehicle_id == vehicle.id and r.status == "pending"]
    v_maint = sorted(
        [m for m in maintenance if m.vehicle_id == vehicle.id],
        key=lambda m: m.service_date,
        reverse=True,
    )

    def _latest_status(dtype: str) -> str:
        matching = [d for d in v_docs if d.doc_type == dtype]
        if not matching:
            if dtype == "puc" and vehicle.fuel_type.lower() == "electric":
                return "exempt_ev"
            return "missing"
        matching.sort(key=lambda d: d.expiry_date or date.min, reverse=True)
        st, _ = compute_document_status(matching[0].expiry_date)
        return st

    ins_status = _latest_status("insurance")
    puc_status = _latest_status("puc")
    rc_status = _latest_status("rc")

    score = 100
    penalties = {
        "expired": 32,
        "critical": 20,
        "expiring_soon": 10,
        "missing": 24,
        "needs_review": 8,
        "valid": 0,
        "exempt_ev": 0,
    }
    score -= penalties.get(ins_status, 0)
    score -= int(penalties.get(puc_status, 0) * 0.8)
    score -= int(penalties.get(rc_status, 0) * 0.5)

    overdue_rems = [r for r in v_rems if r.due_date < date.today()]
    score -= min(18, len(overdue_rems) * 6)
    score = max(15, min(100, score))

    return {
        "compliance_score": score,
        "insurance_status": ins_status,
        "puc_status": puc_status,
        "rc_status": rc_status,
        "pending_reminders_count": len(v_rems),
        "documents_count": len(v_docs),
        "last_service_date": v_maint[0].service_date if v_maint else None,
    }


def generate_vehicle_insights(
    user: User,
    vehicles: list[Vehicle],
    documents: list[VehicleDocument],
    maintenance: list[MaintenanceRecord],
    reminders: list[Reminder],
) -> list[dict[str, Any]]:
    insights: list[dict[str, Any]] = []
    today = date.today()

    for v in vehicles:
        v_docs = [d for d in documents if d.vehicle_id == v.id]
        v_maint = sorted(
            [m for m in maintenance if m.vehicle_id == v.id],
            key=lambda m: m.service_date,
            reverse=True,
        )

        # 1. Document expiry & missing checks
        for dtype, label in (("insurance", "Motor Insurance"), ("puc", "PUC Certificate")):
            if dtype == "puc" and v.fuel_type.lower() == "electric":
                continue
            typed_docs = [d for d in v_docs if d.doc_type == dtype]
            if not typed_docs:
                insights.append(
                    {
                        "id": f"ins-missing-{v.id}-{dtype}",
                        "vehicle_id": v.id,
                        "vehicle_name": f"{v.nickname} ({v.registration_number})",
                        "severity": "warning",
                        "category": "Document Compliance",
                        "title": f"Missing {label} for {v.nickname}",
                        "summary": f"No {label.lower()} document is uploaded for {v.make} {v.model}. Upload to activate OCR expiry tracking and automatic reminders.",
                        "recommended_action": f"Upload {label}",
                        "action_type": "open_documents",
                        "action_payload": {"vehicle_id": v.id, "doc_type": dtype},
                    }
                )
            else:
                latest = sorted(typed_docs, key=lambda d: d.expiry_date or date.min, reverse=True)[0]
                st, days = compute_document_status(latest.expiry_date)
                if st in ("expired", "critical", "expiring_soon"):
                    sev = "critical" if st in ("expired", "critical") else "warning"
                    day_phrase = (
                        f"expired {abs(days)} days ago"
                        if days is not None and days < 0
                        else f"expires in {days} days ({latest.expiry_date})"
                    )
                    insights.append(
                        {
                            "id": f"ins-exp-{latest.id}",
                            "vehicle_id": v.id,
                            "vehicle_name": f"{v.nickname} ({v.registration_number})",
                            "severity": sev,
                            "category": "Renewal Alert",
                            "title": f"{label} {day_phrase}",
                            "summary": (
                                f"Policy/Cert `{latest.policy_or_cert_number or 'On File'}` via {latest.provider_name or 'your provider'} "
                                f"needs prompt renewal to avoid coverage lapse or traffic compliance penalties."
                            ),
                            "recommended_action": "Ask Copilot Renewal Checklist",
                            "action_type": "ask_copilot",
                            "action_payload": {
                                "vehicle_id": v.id,
                                "prompt": f"My {v.nickname} {label.lower()} {day_phrase}. What should I check before renewing?",
                            },
                        }
                    )

        # 2. Odometer / Service interval insight
        if v_maint:
            last = v_maint[0]
            if last.next_service_km and (last.next_service_km - v.odometer_km) <= 2000:
                km_left = max(0, last.next_service_km - v.odometer_km)
                insights.append(
                    {
                        "id": f"ins-srv-{v.id}",
                        "vehicle_id": v.id,
                        "vehicle_name": f"{v.nickname} ({v.registration_number})",
                        "severity": "info",
                        "category": "Preventive Maintenance",
                        "title": f"Periodic Service approaching ({km_left:,} km remaining)",
                        "summary": (
                            f"Current odometer is {v.odometer_km:,} km vs next scheduled service at {last.next_service_km:,} km "
                            f"(last serviced on {last.service_date.isoformat()} at {last.workshop_name or 'authorized center'})."
                        ),
                        "recommended_action": "Create Service Reminder",
                        "action_type": "create_reminder",
                        "action_payload": {
                            "vehicle_id": v.id,
                            "title": f"Book {last.next_service_km:,} km Periodic Service — {v.nickname}",
                            "category": "maintenance",
                            "due_date": (last.next_service_date or (today + timedelta(days=21))).isoformat(),
                            "priority": "medium",
                        },
                    }
                )

        # 3. Vehicle age / powertrain specific AI insight
        age_years = max(0, today.year - v.year)
        if v.fuel_type.lower() == "electric":
            insights.append(
                {
                    "id": f"ins-ev-{v.id}",
                    "vehicle_id": v.id,
                    "vehicle_name": f"{v.nickname} ({v.registration_number})",
                    "severity": "positive",
                    "category": "EV Battery Health",
                    "title": f"EV Optimal Charging & PUC Exemption Active",
                    "summary": (
                        f"{v.make} {v.model} ({v.fuel_type}) is exempt from tailpipe PUC testing. "
                        "Keep daily AC charging within optimal range and schedule brake-fluid + tire rotation every 10,000 km."
                    ),
                    "recommended_action": "Review EV Battery Tips",
                    "action_type": "ask_copilot",
                    "action_payload": {
                        "vehicle_id": v.id,
                        "prompt": f"What charging and maintenance habits keep my {v.year} {v.make} {v.model} EV battery healthy?",
                    },
                }
            )
        elif age_years in (4, 5):
            insights.append(
                {
                    "id": f"ins-zdep-{v.id}",
                    "vehicle_id": v.id,
                    "vehicle_name": f"{v.nickname} ({v.registration_number})",
                    "severity": "info",
                    "category": "Coverage Optimization",
                    "title": f"Vehicle nearing 5-Year Zero-Dep cutoff ({age_years} yrs old)",
                    "summary": (
                        f"Many insurers restrict Zero Depreciation add-ons after year 5–7. "
                        f"Review renewal quotes for {v.nickname} 20–30 days early to preserve bumper-to-bumper coverage."
                    ),
                    "recommended_action": "Compare Add-On Advice",
                    "action_type": "ask_copilot",
                    "action_payload": {
                        "vehicle_id": v.id,
                        "prompt": f"My {v.year} {v.make} {v.model} is {age_years} years old. Which insurance add-ons still give good ROI?",
                    },
                }
            )

    # Sort critical -> warning -> info -> positive
    order = {"critical": 0, "warning": 1, "info": 2, "positive": 3}
    insights.sort(key=lambda item: order.get(item["severity"], 4))
    return insights[:8]


def generate_ai_smart_reminders(
    db: Session,
    user: User,
    vehicles: list[Vehicle],
    documents: list[VehicleDocument],
    maintenance: list[MaintenanceRecord],
    existing_reminders: list[Reminder],
) -> list[Reminder]:
    """Generate prioritized, deduplicated AI reminders from vehicle docs, service logs, and persona."""
    today = date.today()
    existing_titles = {
        (r.vehicle_id, r.category, r.title.lower())
        for r in existing_reminders
        if r.status != "completed"
    }
    created: list[Reminder] = []

    for v in vehicles:
        v_docs = [d for d in documents if d.vehicle_id == v.id]
        v_maint = sorted(
            [m for m in maintenance if m.vehicle_id == v.id],
            key=lambda m: m.service_date,
            reverse=True,
        )

        # Document-derived renewal reminders
        for d in v_docs:
            if not d.expiry_date:
                continue
            st, days = compute_document_status(d.expiry_date)
            if days is not None and days <= 60:
                cat = (
                    "insurance_renewal"
                    if d.doc_type == "insurance"
                    else "puc_renewal"
                    if d.doc_type == "puc"
                    else "registration"
                )
                lead = 14 if d.doc_type == "insurance" else 5
                due = max(today + timedelta(days=1), d.expiry_date - timedelta(days=lead))
                title = f"Renew {d.doc_type.upper()} — {v.nickname} ({v.registration_number})"
                key = (v.id, cat, title.lower())
                if key not in existing_titles:
                    priority = "critical" if days <= 7 else "high" if days <= 30 else "medium"
                    rem = Reminder(
                        user_id=user.id,
                        vehicle_id=v.id,
                        document_id=d.id,
                        title=title,
                        description=(
                            f"Document '{d.title}' ({d.policy_or_cert_number or 'No. on file'}) "
                            f"expires on {d.expiry_date.isoformat()}. Renew early to avoid lapse or fines."
                        ),
                        category=cat,
                        due_date=due,
                        recurrence="annual",
                        priority=priority,
                        status="pending",
                        source="ai_generated",
                        ai_rationale=(
                            f"OCR extracted expiry date {d.expiry_date.isoformat()} ({days} days away). "
                            f"Scheduled {lead}-day lead alert tailored to {user.persona.replace('_', ' ')} profile."
                        ),
                    )
                    db.add(rem)
                    created.append(rem)
                    existing_titles.add(key)

        # Maintenance schedule reminder
        if v_maint:
            last = v_maint[0]
            next_dt = last.next_service_date or (last.service_date + timedelta(days=365))
            if (next_dt - today).days <= 90:
                title = f"Periodic Service & Alignment — {v.nickname}"
                key = (v.id, "maintenance", title.lower())
                if key not in existing_titles:
                    rem = Reminder(
                        user_id=user.id,
                        vehicle_id=v.id,
                        title=title,
                        description=(
                            f"Based on your last service ({last.service_type} at {last.odometer_km:,} km), "
                            f"book your upcoming checkup near {last.next_service_km or (v.odometer_km + 2000):,} km."
                        ),
                        category="maintenance",
                        due_date=max(today + timedelta(days=3), next_dt - timedelta(days=7)),
                        recurrence="semi_annual",
                        priority="medium",
                        status="pending",
                        source="ai_generated",
                        ai_rationale="Derived from maintenance log cadence and odometer projection.",
                    )
                    db.add(rem)
                    created.append(rem)
                    existing_titles.add(key)

        # Tire pressure & seasonal safety check
        title = f"Monthly Cold Tire PSI & Fluid Check — {v.nickname}"
        key = (v.id, "maintenance", title.lower())
        if key not in existing_titles and len(created) < 4:
            rem = Reminder(
                user_id=user.id,
                vehicle_id=v.id,
                title=title,
                description="Verify cold tire pressure (including spare), washer fluid, wiper blades, and coolant reservoir.",
                category="maintenance",
                due_date=today + timedelta(days=12),
                recurrence="quarterly",
                priority="low",
                status="pending",
                source="ai_generated",
                ai_rationale=f"Preventive ownership habit generated for {v.usage_pattern.replace('_', ' ')} driving profile.",
            )
            db.add(rem)
            created.append(rem)
            existing_titles.add(key)

    if created:
        db.commit()
        for r in created:
            db.refresh(r)
    return created
