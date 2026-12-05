# AutoAssist AI — Product Requirements Document (PRD)

**Product Name:** AutoAssist AI — Conversational Car Ownership Copilot  
**Document Version:** 1.0 (Production Release)  
**Author:** Senior AI Product Manager  
**Status:** Implemented & Verified

---

## 1. Executive Summary & Product Vision

**Vision:** Simplify everyday car ownership into a single, proactive conversational interface so vehicle owners never miss a statutory renewal, decode confusing insurance/RTO paperwork in seconds, and receive grounded, personalized automotive guidance.

Car ownership today is fragmented across glovebox paper slips, insurer PDFs, SMS renewal spam, dealership service booklets, and generic web forums. AutoAssist AI unifies:
1. **Vehicle-Context Conversational AI Copilot** (RAG over uploaded documents + curated automotive SOPs).
2. **Automated Document Vault & OCR Extraction** (Insurance, PUC, RC, Service Invoices) with editable verification.
3. **Multi-Vehicle Fleet & Health Management** (compliance scoring, maintenance history, AI insight cards).
4. **Smart Automation & Reminders** (OCR-derived, AI-generated, and recurring custom schedules).
5. **Customer Support Intelligence** (AI intent/priority triage + simulated human specialist escalation).
6. **Closed-Loop AI Product Governance** (SQL + Pandas Product Analytics, Baseline vs RAG Evaluation Suite, and 3-Experiment A/B Statistical Engine).

---

## 2. Target Audience & Personalization

| Persona | Core Need | Personalized Product Behavior |
|---|---|---|
| **First-Time Car Owner** | Plain-English guidance, warranty protection, document basics | Jargon-free prompts, 30-day starter checklist, OEM free-service nudges |
| **Regular Vehicle Owner** | Fast renewals, transparent service history, claim ROI decisions | Rapid expiry tracking, deductibles vs NCB calculators, periodic service alerts |
| **Multi-Vehicle Household** | Single compliance view across 2–4 family cars & drivers | Fleet-wide compliance score, staggered renewals, primary driver tags |

---

## 3. Scope & Functional Requirements

### 3.1 Authentication & Vehicle-Personalized Onboarding
- Secure email/password registration and sign-in via bcrypt + JWT (`HS256`).
- Instant one-click demo access for all three personas.
- 3-step personalized onboarding wizard capturing persona, city, ownership goals, and optional initial vehicle setup that generates starter compliance reminders.

### 3.2 Conversational AI Copilot
- Persistent multi-thread conversation history scoped per user and optionally pinned to an active vehicle.
- Hybrid RAG retrieval combining the user's own extracted vehicle documents, maintenance history, and curated automotive Knowledge Base (`KB-*`).
- Inline source citations (`[DOC-...]`, `[KB-...]`), confidence/groundedness telemetry, latency metrics, executable action cards (`Create Reminder`, `Inspect Documents`, `Escalate Support`), and 1-click resolution/CSAT feedback.
- Modular LLM backend supporting **Google Gemini (`google-genai` / `gemini-4-hydrogen`)**, **OpenAI (`gpt-4o-mini`)**, and a clearly labelled **Grounded Demo Fallback Mode** when API keys are omitted.

### 3.3 Vehicle Document Manager & OCR
- Secure multipart upload (PDF, PNG, JPG, WEBP, TXT; max 10 MB; extension + MIME + magic-byte validation; UUID storage filenames).
- Structured OCR extraction for policy/certificate numbers, registration numbers, insurer/center name, issue/expiry dates, coverage/IDV, and emission readings.
- Inline editing and explicit `Verify & Save` workflow.
- One-click watermarked synthetic PDF generator for repeatable OCR demonstrations.

### 3.4 Vehicle Management & AI Insights
- Full CRUD for multiple vehicles with registration plate badges, masked VIN, powertrain specs, odometer tracking, compliance gauge (0–100), and maintenance history logging.
- Dynamic AI-generated vehicle insight cards surfacing expired/critical documents, upcoming km-based services, EV PUC exemptions, and 5-year Zero-Dep cutoffs.

### 3.5 Smart Automation & Notification Center
- Automated reminder generation from OCR expiry dates and AI garage scans.
- Custom one-time or recurring schedules (`once`, `quarterly`, `semi_annual`, `annual`) with Complete, Snooze (+3d), and Reopen workflows.
- Persistent header Notification Center surfacing critical expiries and due tasks.

### 3.6 Customer Support Intelligence
- Automated classification into domain categories, intent codes, P1–P4 priorities, and SLA response targets.
- Grounded AI suggested resolutions plus 1-click escalation to a **clearly labelled Simulated Human Support Queue**.

### 3.7 Product Analytics, AI Evaluation & A/B Experimentation
- PostgreSQL event ledger tracking all 8 core ownership events, analyzed via SQL + Python Pandas.
- Comparative AI Evaluation dashboard benchmarking Baseline Chatbot vs AutoAssist RAG Copilot across 15 golden automotive cases (clearly labelled synthetic evaluation results).
- Statistical A/B Experimentation hub evaluating 3 core product experiments via SciPy two-proportion z-tests, Welch's t-tests, 95% CIs, and SRM checks.

---

## 4. Non-Functional Requirements & Trust Safeguards

- **Security & Isolation:** Strict user-level tenant isolation on every vehicle, document, conversation, reminder, and ticket endpoint; path-traversal protection on file downloads; Pydantic v2 input validation.
- **Anti-Hallucination & Legal Guardrails:** AutoAssist AI never fabricates exact challan fines, binding quotes, or claim approvals, and explicitly discloses that it has **no live access to government Vahan/Parivahan or insurer APIs**.
- **Transparency:** Simulated support queues, synthetic demo documents, synthetic analytics cohorts, synthetic evaluations, and Demo AI Mode are explicitly badged across the UI and API responses.
- **Performance:** Sub-1000ms target latency in grounded demo/RAG mode; responsive desktop and mobile layouts with skeleton loaders and actionable error states.
