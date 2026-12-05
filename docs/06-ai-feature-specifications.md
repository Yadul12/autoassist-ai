# AutoAssist AI — AI Feature Specifications

## 1. Modular AI Architecture Overview

The AI stack resides in `backend/app/ai/` and decouples retrieval, intent triage, generation, OCR extraction, guardrails, and evaluation:

| Module | File | Responsibility |
|---|---|---|
| **Curated Knowledge Base** | `app/ai/knowledge_base.py` | 16 structured, versioned automotive SOP articles (`KB-INS-*`, `KB-PUC-*`, `KB-RTO-*`, `KB-MNT-*`, `KB-EV-*`, `KB-EMG-*`, `KB-OWN-*`) with `regulatory_sensitive` tags. |
| **Hybrid RAG Engine** | `app/ai/rag_engine.py` | BM25 lexical retrieval + domain keyword boosting over KB articles AND tenant-isolated user documents (`VehicleDocument`), vehicle specs, and maintenance logs. |
| **Intent & Triage Classifier** | `app/ai/intent_classifier.py` | Maps queries to 9 automotive intents, domain categories, P1–P4 priorities, SLA hours, and escalation triggers. |
| **LLM Provider & Fallback** | `app/ai/llm_provider.py` | Provider priority: (1) Google Gemini (`google-genai` Interactions API, `gemini-4-hydrogen`), (2) OpenAI (`gpt-4o-mini`), (3) Clearly labelled Grounded Demo Fallback engine. |
| **Regulatory Guardrails** | `app/ai/guardrails.py` | Detects legal/insurance/RTO/live-DB queries, verifies source grounding, flags hallucination patterns, and injects mandatory verification notices. |
| **OCR & Field Extractor** | `app/ai/extractor.py` | Real `pypdf` PDF parsing + Gemini Vision OCR (when live key configured) / Pillow fallback + structured regex parser + watermarked synthetic PDF generator. |
| **Evaluation Harness** | `app/ai/eval_dataset.py`, `evaluator.py` | 15-case golden automotive benchmark comparing Baseline Chatbot vs RAG Copilot across 6 quantitative metrics. |

---

## 2. Retrieval-Augmented Generation (RAG) Specification

1. **Tenant Isolation Guarantee:** Every SQL lookup for `Vehicle`, `VehicleDocument`, `MaintenanceRecord`, and `Reminder` strictly filters by `user_id == current_user.id`. Cross-tenant retrieval is architecturally impossible.
2. **Context Packaging:**
   - Top-3 matching user documents (`[DOC-XXXXXXXX]`) prioritized by active `vehicle_id`, document type match, and expiry urgency.
   - Top-3 curated KB articles (`[KB-XXX-###]`) scored via BM25 + exact domain phrase boosting.
   - Last 8 turns of conversation history for multi-turn context retention.
3. **Structured Output Envelope:** Every assistant turn returns:
   - `content` (structured markdown with inline source tags)
   - `intent`, `category`, `confidence`, `groundedness_score`, `latency_ms`
   - `sources[]` (explicit card metadata)
   - `suggested_actions[]` (executable frontend actions: `create_reminder`, `navigate`, `escalate_support`)
   - `guardrail_flags[]` and `provider_used`

---

## 3. OCR & Document Extraction Specification

- **Accepted Formats:** `.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.txt` (<= 10 MB).
- **Security Controls:** Extension allowlist, MIME verification, binary magic-byte header validation (`%PDF`, PNG signature, JPEG `FFD8FF`, RIFF/WEBP), UUID storage filenames, and path-traversal checks on download.
- **Extracted Schema:**
  - `doc_type`: `insurance | puc | rc | service_invoice | warranty | driving_license`
  - `policy_or_cert_number`, `provider_name`, `issue_date`, `expiry_date`, `coverage_amount`
  - `extracted_fields`: `registration_number`, `ncb_discount`, `add_ons`, `co_emission_pct`, `hc_emission_ppm`, `odometer_reading`
  - `ocr_confidence` (0.0–0.98) + `user_verified` flag
- **Expiry Status Logic:**
  - `< 0 days` → `expired`
  - `0–7 days` → `critical`
  - `8–30 days` → `expiring_soon`
  - `> 30 days` → `valid`
  - `ocr_confidence < 0.55` & unverified → `needs_review`

---

## 4. Safety, Anti-Hallucination & Fallback Policy

- **No Fabricated Legal/Regulatory Facts:** When users ask about traffic challans, Vahan/Parivahan status, RTO penalties, or guaranteed claim payouts, AutoAssist explicitly refuses to fabricate live portal data and appends a **Verification Notice**.
- **Safety-First Triage:** Red warning lights (oil pressure, coolant overheat, brake hydraulic failure) and waterlogging stall queries enforce immediate pull-over/no-restart safety guidance and P1 escalation options.
- **Clear Fallback Labelling:** Whenever `GEMINI_API_KEY` and `OPENAI_API_KEY` are unset, both API payloads (`provider_used: "demo_fallback"`) and UI header badges prominently display **Demo AI Fallback Mode • Grounded RAG Active**.
