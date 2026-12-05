# AutoAssist AI — North Star Metric, KPI Tree & Event Taxonomy

## 1. North Star Metric (NSM)

> **Weekly Compliance & Ownership Tasks Resolved via AutoAssist**  
> *(Combined count of AI-resolved ownership queries + completed renewal/maintenance reminders per active vehicle owner.)*

Why this NSM? It captures real delivered value—not vanity logins—confirming that users trust AutoAssist AI to both answer ownership questions accurately and complete real-world vehicle obligations on time.

---

## 2. KPI Driver Tree

```mermaid
flowchart TD
    NSM["North Star: Ownership Tasks Resolved per Active Owner"] --> A["Activation & Onboarding"]
    NSM --> B["AI Copilot Effectiveness"]
    NSM --> C["Automation & Habit Retention"]
    NSM --> D["Trust & Cost Guardrails"]

    A --> A1["Onboarding Completion Rate (%)"]
    A --> A2["Vehicle Added Rate (%)"]
    A --> A3["First Document Uploaded (%)"]

    B --> B1["AI Feature Adoption Rate (%)"]
    B --> B2["Query Resolution Rate (%)"]
    B --> B3["Avg / p95 Response Latency (ms)"]
    B --> B4["Groundedness & Accuracy (%)"]

    C --> C1["Reminder Task Completion Rate (%)"]
    C --> C2["Repeat Usage Rate (>=2 Active Days)"]
    C --> C3["Day-7 & Day-30 Cohort Retention (%)"]

    D --> D1["Customer Satisfaction (CSAT / 5.0)"]
    D --> D2["Support Escalation Rate (%)"]
    D --> D3["Hallucination Rate (Target < 2%)"]
```

---

## 3. Instrumented PostgreSQL Event Taxonomy (`analytics_events`)

All 8 core events (plus onboarding & CSAT signals) are persisted directly into PostgreSQL and aggregated in real time via SQL + Pandas:

| Event Name | Trigger Location | Key Properties | Feeds KPIs |
|---|---|---|---|
| `user_registration` | `POST /api/auth/register` | `persona`, `city`, `variant` | Cohort base, Funnel Step 1 |
| `onboarding_completed` | `PUT /api/auth/onboarding` | `goals`, `added_vehicle` | Onboarding Completion % |
| `vehicle_added` | `POST /api/vehicles`, Onboarding | `make`, `model`, `fuel_type` | Activation Funnel |
| `document_uploaded` | `POST /api/documents/upload`, sample | `doc_type`, `ocr_confidence` | Digitization Funnel |
| `ai_conversation_started` | First turn in `POST /api/chat/.../messages` | `intent`, `provider`, `latency_ms` | AI Adoption %, Avg Latency |
| `query_resolved` | Grounded answer / positive feedback / ticket resolved | `intent`, `csat_score` | Query Resolution %, CSAT |
| `reminder_generated` | OCR auto-alert, AI generator, custom create | `source`, `category` | Task Completion denominator |
| `reminder_completed` | `PATCH /api/reminders/{id}` → `completed` | `source`, `category` | Task Completion %, Retention |
| `support_escalation` | `POST /api/support/tickets` (P1/auto) or `/escalate` | `priority`, `category`, `queue` | Escalation Rate guardrail |
