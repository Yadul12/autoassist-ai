"""Comprehensive End-to-End Automated Test Suite for AutoAssist AI (FastAPI + PostgreSQL)."""

import io
import uuid

from fastapi.testclient import TestClient
import pytest

from app.ai.extractor import generate_synthetic_vehicle_pdf
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_check_and_postgresql_dialect(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True
    assert body["database_dialect"] == "postgresql"
    assert "simulated" in body["simulated_integrations_notice"].lower()


def test_demo_persona_login_all_three_personas(client: TestClient):
    for persona in ("first_time_owner", "regular_owner", "multi_vehicle_household"):
        res = client.post("/api/auth/demo-login", json={"persona": persona})
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["access_token"]
        assert data["user"]["persona"] == persona


def test_full_user_lifecycle_auth_onboarding_vehicles_ocr_rag_reminders_support(client: TestClient):
    unique_email = f"pytest_{uuid.uuid4().hex[:8]}@test.autoassist.ai"

    # 1. Register new user
    reg_res = client.post(
        "/api/auth/register",
        json={
            "email": unique_email,
            "password": "TestPassword123!",
            "full_name": "Test Owner",
            "persona": "first_time_owner",
            "city": "Bengaluru",
            "ownership_goals": ["track_insurance_puc"],
        },
    )
    assert reg_res.status_code == 201, reg_res.text
    token = reg_res.json()["access_token"]
    headers = _auth_header(token)

    # 2. Personalized Onboarding (adds vehicle + starter reminder)
    onb_res = client.put(
        "/api/auth/onboarding",
        headers=headers,
        json={
            "persona": "first_time_owner",
            "city": "Bengaluru",
            "ownership_goals": ["track_insurance_puc", "learn_car_basics"],
            "onboarding_completed": True,
            "onboarding_step": 3,
            "vehicle": {
                "nickname": "Test Jazz VX",
                "make": "Honda",
                "model": "Jazz",
                "year": 2023,
                "fuel_type": "Petrol",
                "registration_number": "KA 01 TS 9988",
                "odometer_km": 14200,
            },
        },
    )
    assert onb_res.status_code == 200
    assert onb_res.json()["onboarding_completed"] is True

    # 3. Vehicles list & Maintenance log
    veh_res = client.get("/api/vehicles", headers=headers)
    assert veh_res.status_code == 200
    vehicles = veh_res.json()
    assert len(vehicles) == 1
    vid = vehicles[0]["id"]

    maint_res = client.post(
        f"/api/vehicles/{vid}/maintenance",
        headers=headers,
        json={
            "service_date": "2026-10-15",
            "service_type": "10,000 km Periodic Service",
            "workshop_name": "Honda Authorized Bengaluru",
            "odometer_km": 14500,
            "cost_inr": 6800,
            "next_service_km": 24500,
        },
    )
    assert maint_res.status_code == 201

    # 4. Secure Upload Validation (reject fake PDF magic bytes)
    bad_res = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_id": vid, "doc_type": "insurance"},
        files={"file": ("spoof.pdf", io.BytesIO(b"NOT_A_REAL_PDF"), "application/pdf")},
    )
    assert bad_res.status_code == 400

    # 5. Real PDF Upload & OCR Structured Extraction + Auto Reminder
    pdf_bytes, fname = generate_synthetic_vehicle_pdf(
        doc_type="insurance",
        vehicle_reg="KA 01 TS 9988",
        vehicle_name="2023 Honda Jazz",
        owner_name="Test Owner",
    )
    up_res = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_id": vid, "doc_type": "insurance", "auto_create_reminder": "true"},
        files={"file": (fname, io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert up_res.status_code == 201, up_res.text
    doc = up_res.json()
    assert doc["ocr_confidence"] >= 0.85
    assert doc["policy_or_cert_number"].startswith("AA-INS-")
    assert doc["expiry_date"] is not None

    # Edit & Verify OCR Fields
    patch_doc = client.patch(
        f"/api/documents/{doc['id']}",
        headers=headers,
        json={"provider_name": "Verified Insurer Co", "user_verified": True},
    )
    assert patch_doc.status_code == 200
    assert patch_doc.json()["user_verified"] is True

    # 6. Conversational AI Copilot — Grounded Answer + Regulatory Guardrail
    conv_res = client.post("/api/chat/conversations", headers=headers, json={"vehicle_id": vid})
    assert conv_res.status_code == 201
    cid = conv_res.json()["id"]

    msg_res = client.post(
        f"/api/chat/conversations/{cid}/messages",
        headers=headers,
        json={
            "vehicle_id": vid,
            "content": "When does my insurance expire and can you check my live challan on Parivahan?",
        },
    )
    assert msg_res.status_code == 200, msg_res.text
    ai_msg = msg_res.json()["assistant_message"]
    assert ai_msg["groundedness_score"] >= 0.75
    assert len(ai_msg["sources"]) >= 1
    assert "no_live_gov_or_insurer_api_access" in ai_msg["guardrail_flags"]
    assert "not" in ai_msg["content"].lower()

    # Submit CSAT feedback
    fb_res = client.post(
        f"/api/chat/messages/{ai_msg['id']}/feedback",
        headers=headers,
        json={"helpful": True, "rating": 5, "resolved": True},
    )
    assert fb_res.status_code == 200
    assert fb_res.json()["feedback_rating"] == 5

    # 7. Smart Reminders — Generate AI Reminders & Complete One
    gen_rem = client.post("/api/reminders/generate-ai", headers=headers)
    assert gen_rem.status_code == 200
    rems = client.get("/api/reminders", headers=headers).json()
    assert len(rems) >= 1
    comp_res = client.patch(
        f"/api/reminders/{rems[0]['id']}",
        headers=headers,
        json={"status": "completed"},
    )
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"

    # 8. Customer Support Intelligence — P1 Breakdown Auto-Escalation to Simulated Queue
    sup_res = client.post(
        "/api/support/tickets",
        headers=headers,
        json={
            "vehicle_id": vid,
            "subject": "Red oil pressure light on highway — stranded",
            "description": "Engine oil pressure red light turned on, stranded on highway needing flatbed tow.",
        },
    )
    assert sup_res.status_code == 201
    ticket = sup_res.json()
    assert ticket["priority"] == "P1"
    assert ticket["status"] == "escalated_simulated_queue"
    assert ticket["is_simulated_queue"] is True

    # 9. Cross-tenant isolation check (cannot access Priya's seeded vehicles)
    priya_token = client.post(
        "/api/auth/demo-login", json={"persona": "multi_vehicle_household"}
    ).json()["access_token"]
    priya_vid = client.get("/api/vehicles", headers=_auth_header(priya_token)).json()[0]["id"]
    forbidden = client.get(f"/api/vehicles/{priya_vid}", headers=headers)
    assert forbidden.status_code == 404


def test_analytics_evaluation_and_ab_experimentation_dashboards(client: TestClient):
    token = client.post(
        "/api/auth/demo-login", json={"persona": "multi_vehicle_household"}
    ).json()["access_token"]
    headers = _auth_header(token)

    # Product Analytics (SQL + Pandas)
    an_res = client.get("/api/analytics/dashboard?include_synthetic=true", headers=headers)
    assert an_res.status_code == 200
    an = an_res.json()
    kpis = an["kpis"]
    for key in (
        "onboarding_completion_pct",
        "ai_feature_adoption_pct",
        "query_resolution_rate_pct",
        "task_completion_rate_pct",
        "avg_response_time_ms",
        "repeat_usage_rate_pct",
        "retention_7d_pct",
        "retention_30d_pct",
        "csat_score",
    ):
        assert key in kpis
    assert len(an["event_counts"]) == 8

    # AI Evaluation (Baseline vs RAG across 15 cases)
    ev_res = client.post("/api/evaluation/run", headers=headers)
    assert ev_res.status_code == 200
    ev = ev_res.json()
    assert ev["is_synthetic"] is True
    assert len(ev["case_results"]) == 15
    assert ev["rag_metrics"]["answer_accuracy_pct"] > ev["baseline_metrics"]["answer_accuracy_pct"]
    assert ev["rag_metrics"]["groundedness_pct"] > ev["baseline_metrics"]["groundedness_pct"]
    assert ev["rag_metrics"]["hallucination_rate_pct"] < ev["baseline_metrics"]["hallucination_rate_pct"]

    # A/B Experimentation (3 Experiments with SciPy statistics)
    exp_res = client.get("/api/experiments/dashboard", headers=headers)
    assert exp_res.status_code == 200
    exps = exp_res.json()["experiments"]
    assert len(exps) == 3
    for e in exps:
        assert e["primary_kpi"]["statistically_significant"] is True
        assert e["primary_kpi"]["absolute_lift_pp"] > 10.0
        assert e["primary_kpi"]["srm_passed"] is True
