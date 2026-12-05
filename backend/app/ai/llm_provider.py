"""Modular LLM & Grounded Conversational Copilot Engine.

Supports:
1. Google Gemini API via official `google-genai` Interactions API (gemini-4-hydrogen)
2. OpenAI API via official `openai` SDK
3. Clearly labelled Grounded Demo Mode fallback when API keys are absent
"""

from datetime import date, timedelta
import json
import time
from typing import Any

from app.ai.guardrails import evaluate_guardrails
from app.ai.intent_classifier import classify_query
from app.ai.rag_engine import (
    build_vehicle_context_summary,
    retrieve_kb_articles,
    retrieve_user_documents,
)
from app.config import get_settings
from app.models import MaintenanceRecord, Reminder, User, Vehicle, VehicleDocument


SYSTEM_PROMPT = """You are AutoAssist AI, an expert, trustworthy car ownership copilot.
Rules you MUST strictly obey:
1. Ground answers ONLY in the user's provided vehicle/document records and the retrieved AutoAssist Knowledge Base snippets.
2. Cite source IDs inline like [KB-INS-001] or [DOC-XXXXXXXX] for every factual claim.
3. NEVER fabricate legal penalties, exact challan fines, binding insurance quotes, policy numbers, or claim approvals.
4. Clearly state that AutoAssist AI does not directly connect to live government Vahan/Parivahan or insurer servers.
5. Keep formatting crisp, structured, and actionable with bullet points and clear next steps tailored to the owner's persona.
"""


def _build_suggested_actions(
    intent: str,
    user_docs: list[dict[str, Any]],
    vehicle_ctx: dict[str, Any],
    needs_escalation: bool,
) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    primary_v = vehicle_ctx["vehicles"][0] if vehicle_ctx.get("vehicles") else None
    vid = primary_v["id"] if primary_v else None
    vname = primary_v["nickname"] if primary_v else "Vehicle"

    if intent in ("insurance_renewal_coverage", "document_ocr_management", "reminder_automation"):
        ins_doc = next((d for d in user_docs if d.get("doc_type") == "insurance"), None)
        due = (date.today() + timedelta(days=14)).isoformat()
        if ins_doc and ins_doc.get("expiry_date") and ins_doc["expiry_date"] != "Not specified":
            due = ins_doc["expiry_date"]
        actions.append(
            {
                "type": "create_reminder",
                "label": f"Set Insurance Renewal Reminder ({vname})",
                "payload": {
                    "vehicle_id": vid,
                    "title": f"Renew Motor Insurance — {vname}",
                    "category": "insurance_renewal",
                    "due_date": due,
                    "priority": "high",
                    "description": "Created from AutoAssist Copilot consultation. Compare IDV, NCB, and Zero-Dep before expiry.",
                },
            }
        )

    if intent in ("puc_compliance_expiry", "document_ocr_management", "reminder_automation"):
        puc_doc = next((d for d in user_docs if d.get("doc_type") == "puc"), None)
        due = (date.today() + timedelta(days=7)).isoformat()
        if puc_doc and puc_doc.get("expiry_date") and puc_doc["expiry_date"] != "Not specified":
            due = puc_doc["expiry_date"]
        actions.append(
            {
                "type": "create_reminder",
                "label": f"Schedule PUC Emission Test ({vname})",
                "payload": {
                    "vehicle_id": vid,
                    "title": f"Complete PUC Emission Check — {vname}",
                    "category": "puc_renewal",
                    "due_date": due,
                    "priority": "high",
                    "description": "Visit an authorized emission center and upload the renewed PUC certificate to AutoAssist.",
                },
            }
        )

    if intent in ("maintenance_and_service", "warning_light_diagnostics"):
        actions.append(
            {
                "type": "create_reminder",
                "label": f"Schedule Workshop Inspection ({vname})",
                "payload": {
                    "vehicle_id": vid,
                    "title": f"Workshop Diagnostics & Service Check — {vname}",
                    "category": "maintenance",
                    "due_date": (date.today() + timedelta(days=5)).isoformat(),
                    "priority": "high" if intent == "warning_light_diagnostics" else "medium",
                    "description": "Book an authorized service checkup and log the service invoice in AutoAssist.",
                },
            }
        )

    if user_docs:
        actions.append(
            {
                "type": "navigate",
                "label": "Inspect Uploaded Vehicle Documents",
                "payload": {"route": "/documents"},
            }
        )

    if needs_escalation or intent in ("claim_filing_and_dispute", "urgent_breakdown_safety"):
        actions.append(
            {
                "type": "escalate_support",
                "label": "Escalate to Simulated Support Queue",
                "payload": {
                    "vehicle_id": vid,
                    "subject": f"Copilot Escalation: {intent.replace('_', ' ').title()}",
                },
            }
        )

    return actions[:3]


def _call_gemini_live(prompt: str, system_instruction: str) -> str | None:
    settings = get_settings()
    if not settings.gemini_api_key.strip():
        return None
    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key.strip())
        interaction = client.interactions.create(
            model=settings.gemini_model,
            system_instruction=system_instruction,
            input=prompt,
        )
        return interaction.output_text or None
    except Exception:
        return None


def _call_openai_live(prompt: str, system_instruction: str) -> str | None:
    settings = get_settings()
    if not settings.openai_api_key.strip():
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key.strip())
        resp = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=700,
        )
        return resp.choices[0].message.content
    except Exception:
        return None


def _synthesize_grounded_demo_response(
    user_query: str,
    user: User,
    classification_intent: str,
    kb_hits: list[dict[str, Any]],
    doc_hits: list[dict[str, Any]],
    vehicle_ctx: dict[str, Any],
    history: list[dict[str, str]],
) -> str:
    """High-precision deterministic RAG synthesizer for clearly labelled Demo AI Mode."""
    q_lower = user_query.lower()
    sections: list[str] = []

    persona_tone = {
        "first_time_owner": "Here is a clear, step-by-step breakdown tailored for a first-time car owner:",
        "regular_owner": "Here is your grounded summary and recommended next actions:",
        "multi_vehicle_household": "Here is your household fleet-aware guidance:",
    }.get(user.persona, "Here is your grounded vehicle ownership answer:")

    # 1. Explicit live-database guardrail handling
    if any(
        phrase in q_lower
        for phrase in ("live challan", "check my challan", "vahan", "parivahan", "government database", "guarantee")
    ):
        sections.append(
            "**Important Scope Safeguard:** AutoAssist AI does **not** connect to live government "
            "Vahan/Parivahan, traffic police e-Challan, or insurer underwriting databases, and cannot verify "
            "live fines or guarantee claim payouts. I can, however, review your uploaded documents and share "
            "verified ownership checklists."
        )

    # 2. Personalized Vehicle & Uploaded Document Grounding
    vehicles = vehicle_ctx.get("vehicles", [])
    personal_signals = (
        "my", "expire", "expiry", "expiring", "due", "status", "policy", "puc",
        "insurance", "service", "odometer", "car", "fleet", "upcoming", "renewal", "document",
    )
    if vehicles and (doc_hits or any(w in q_lower for w in personal_signals)):
        veh_lines = ["### Your Vehicle & Document Snapshot"]
        for v in vehicles[:3]:
            v_header = (
                f"- **{v['nickname']}** (`{v['registration_number']}` — "
                f"{v['year']} {v['make']} {v['model']}, {v['fuel_type']}, {v['odometer_km']:,} km)"
            )
            veh_lines.append(v_header)

            matching_docs = [d for d in doc_hits if d.get("vehicle_id") == v["id"]]
            if not matching_docs:
                # Include expiring or key docs for this vehicle
                for d in v.get("documents", []):
                    if d["doc_type"] in ("insurance", "puc") or d["status"] in ("expired", "critical", "expiring_soon"):
                        days = d.get("days_until_expiry")
                        day_txt = (
                            f"{abs(days)} days overdue"
                            if days is not None and days < 0
                            else f"in {days} days"
                            if days is not None
                            else "valid"
                        )
                        veh_lines.append(
                            f"  - **{d['doc_type'].upper()}**: {d['provider'] or 'Uploaded'} "
                            f"(`{d['number'] or 'Unnumbered'}`) — Expiry: **{d['expiry_date'] or 'N/A'}** "
                            f"(*{d['status'].replace('_', ' ').title()}*, {day_txt}) `[DOC-{d['id'][:8].upper()}]`"
                        )
            else:
                for d in matching_docs:
                    days = d.get("days_until_expiry")
                    day_txt = (
                        f"{abs(days)} days overdue"
                        if days is not None and days < 0
                        else f"in {days} days"
                        if days is not None
                        else "no expiry date"
                    )
                    veh_lines.append(
                        f"  - **{d['doc_type'].upper()}** (`{d['policy_or_cert_number'] or 'N/A'}` — {d['provider_name'] or 'Provider'}): "
                        f"Expires **{d['expiry_date']}** (*{d['status'].replace('_', ' ').title()}*, {day_txt})"
                        + (f" | Coverage/IDV: {d['coverage_amount']}" if d.get("coverage_amount") else "")
                        + f" `[{d['source_id']}]`"
                    )

            if v.get("last_service") and (
                classification_intent in ("maintenance_and_service", "warning_light_diagnostics")
                or "service" in q_lower
                or "due" in q_lower
                or "status" in q_lower
            ):
                ls = v["last_service"]
                next_km = f"{ls['next_service_km']:,} km" if ls.get("next_service_km") else "per OEM schedule"
                veh_lines.append(
                    f"  - **Last Service**: {ls['type']} on {ls['date']} at {ls['odometer_km']:,} km "
                    f"(Next due: **{next_km}** / {ls.get('next_service_date') or 'TBD'})"
                )
        sections.append("\n".join(veh_lines))

    # 3. Curated Automotive Knowledge Grounding
    if kb_hits:
        kb_lines = [f"### Grounded Automotive Guidance\n{persona_tone}"]
        for art in kb_hits[:2]:
            kb_lines.append(
                f"**{art['title']}** `[{art['source_id']}]`\n{art['content']}"
            )
        sections.append("\n\n".join(kb_lines))
    else:
        sections.append(
            f"### Ownership Assistant Guidance\n{persona_tone}\n"
            "I checked your garage records and curated automotive knowledge base. "
            "Could you share a bit more detail—such as which vehicle, document type (Insurance/PUC/RC), "
            "or warning symptom you're looking at—so I can cite the exact checklist for you?"
        )

    # 4. Actionable Next Steps
    next_steps = ["### Recommended Next Steps"]
    if classification_intent == "urgent_breakdown_safety":
        next_steps.append("1. **Prioritize passenger safety**: pull over safely, activate hazard lights, and place a warning triangle.")
        next_steps.append("2. **Request flatbed towing** (especially for Automatic/EV/AWD vehicles) via your insurer/OEM RSA helpline.")
        next_steps.append("3. Use the **Escalate to Simulated Support Queue** button below to open a P1 priority case.")
    elif classification_intent == "insurance_renewal_coverage":
        next_steps.append("1. Verify your **IDV**, **NCB %**, and **Zero-Depreciation / Engine Protect** add-ons at least 15 days before expiry.")
        next_steps.append("2. Use the action chip below to schedule a renewal reminder so your policy never lapses.")
        next_steps.append("3. Upload your renewed policy PDF to AutoAssist to automatically update OCR expiry tracking.")
    elif classification_intent == "puc_compliance_expiry":
        next_steps.append("1. Visit a government-authorized emission center with the engine warmed up (5–10 minutes).")
        next_steps.append("2. Upload the new PUC certificate in **Document Manager** to reset your compliance score.")
    elif classification_intent == "claim_filing_and_dispute":
        next_steps.append("1. Capture wide & close-up photos and notify your insurer before beginning any workshop repairs.")
        next_steps.append("2. Keep your RC, Insurance Policy, and Driving License ready for surveyor verification.")
        next_steps.append("3. Compare repair cost vs compulsory deductible + NCB impact before filing minor damage claims.")
    elif classification_intent == "maintenance_and_service":
        next_steps.append("1. Cross-check upcoming km/date milestones against your OEM service booklet.")
        next_steps.append("2. Log the itemized invoice in **Vehicles → Maintenance History** to retain warranty proof and resale value.")
    else:
        next_steps.append("1. Review any expiring documents highlighted above and confirm OCR-extracted expiry dates.")
        next_steps.append("2. Use the quick action buttons below to create a smart reminder or open your Document Vault.")

    if history:
        next_steps.append(f"*Context retained across {len(history) + 1} conversation turns.*")

    sections.append("\n".join(next_steps))
    return "\n\n".join(sections)


def run_copilot_turn(
    user: User,
    user_query: str,
    vehicles: list[Vehicle],
    documents: list[VehicleDocument],
    maintenance: list[MaintenanceRecord],
    reminders: list[Reminder],
    history: list[dict[str, str]],
    active_vehicle_id: str | None = None,
) -> dict[str, Any]:
    start = time.perf_counter()
    settings = get_settings()

    classification = classify_query(user_query)
    vehicles_by_id = {v.id: v for v in vehicles}
    vehicle_ctx = build_vehicle_context_summary(
        vehicles=vehicles,
        documents=documents,
        maintenance=maintenance,
        reminders=reminders,
        active_vehicle_id=active_vehicle_id,
    )

    kb_hits = retrieve_kb_articles(user_query, top_k=3)
    doc_hits = retrieve_user_documents(
        user_query,
        documents=documents,
        vehicles_by_id=vehicles_by_id,
        active_vehicle_id=active_vehicle_id,
        top_k=3,
    )

    sources = [
        {
            "source_id": h["source_id"],
            "source_type": h["source_type"],
            "title": h["title"],
            "reference_label": h["reference_label"],
            "relevance_score": h["relevance_score"],
            "excerpt": h["excerpt"],
        }
        for h in (doc_hits + kb_hits)
    ]

    # Attempt live LLM if API key is configured; otherwise cleanly execute Demo Fallback Mode
    provider_used = "demo_fallback"
    answer_text: str | None = None

    if settings.ai_provider_mode in ("gemini_live", "openai_live"):
        history_snippet = "\n".join(
            f"{m['role'].upper()}: {m['content'][:350]}" for m in history[-6:]
        )
        rag_prompt = (
            f"User Persona: {user.persona} | City: {user.city}\n"
            f"Vehicle Context JSON:\n{json.dumps(vehicle_ctx, indent=2)}\n\n"
            f"Retrieved Documents:\n{json.dumps(doc_hits, indent=2)}\n\n"
            f"Retrieved Knowledge Base:\n{json.dumps(kb_hits, indent=2)}\n\n"
            f"Conversation History:\n{history_snippet}\n\n"
            f"Current User Question:\n{user_query}"
        )
        if settings.ai_provider_mode == "gemini_live":
            answer_text = _call_gemini_live(rag_prompt, SYSTEM_PROMPT)
            if answer_text:
                provider_used = f"gemini_live:{settings.gemini_model}"
        elif settings.ai_provider_mode == "openai_live":
            answer_text = _call_openai_live(rag_prompt, SYSTEM_PROMPT)
            if answer_text:
                provider_used = f"openai_live:{settings.openai_model}"

    if not answer_text:
        provider_used = "demo_fallback"
        answer_text = _synthesize_grounded_demo_response(
            user_query=user_query,
            user=user,
            classification_intent=classification.intent,
            kb_hits=kb_hits,
            doc_hits=doc_hits,
            vehicle_ctx=vehicle_ctx,
            history=history,
        )

    guardrail = evaluate_guardrails(user_query, answer_text, sources)
    if guardrail.disclaimer and guardrail.disclaimer[:30] not in answer_text:
        answer_text = f"{answer_text}\n\n---\n> **{guardrail.disclaimer}**"

    actions = _build_suggested_actions(
        intent=classification.intent,
        user_docs=doc_hits,
        vehicle_ctx=vehicle_ctx,
        needs_escalation=classification.needs_escalation,
    )

    latency_ms = max(45, int((time.perf_counter() - start) * 1000))
    return {
        "content": answer_text,
        "intent": classification.intent,
        "category": classification.category,
        "priority": classification.priority,
        "sla_target_hours": classification.sla_target_hours,
        "assigned_queue": classification.assigned_queue,
        "needs_escalation": classification.needs_escalation,
        "confidence": classification.confidence,
        "groundedness_score": guardrail.groundedness_score,
        "latency_ms": latency_ms,
        "sources": sources,
        "suggested_actions": actions,
        "guardrail_flags": guardrail.flags,
        "provider_used": provider_used,
    }
