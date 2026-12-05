# AutoAssist AI — Conversational & Automation Workflow Diagrams

## 1. End-to-End RAG Conversational Copilot Flow

```mermaid
sequenceDiagram
    participant U as Car Owner (React UI)
    participant API as FastAPI Chat Router
    participant CLS as Intent & Triage Classifier
    participant RAG as Hybrid RAG Engine
    participant DB as PostgreSQL (Tenant Isolated)
    participant LLM as Gemini / OpenAI / Demo RAG
    participant GRD as Regulatory Guardrails

    U->>API: POST /api/chat/conversations/{id}/messages
    API->>CLS: classify_query(user_text)
    CLS-->>API: intent, category, priority, escalation_flag
    API->>DB: Fetch user vehicles, docs, maintenance, reminders
    DB-->>API: Tenant-scoped records
    API->>RAG: retrieve_user_documents() + retrieve_kb_articles()
    RAG-->>API: Top-3 [DOC-*] + Top-3 [KB-*] sources
    API->>LLM: Synthesize response with vehicle context + sources + history
    LLM-->>API: Structured answer + provider_used
    API->>GRD: evaluate_guardrails(query, answer, sources)
    GRD-->>API: groundedness_score, flags, verification_disclaimer
    API->>DB: Persist Message + log analytics_events
    API-->>U: Answer + Source Cards + Executable Action Chips
```

---

## 2. Document Upload → OCR → Verification → Smart Reminder Workflow

```mermaid
flowchart TD
    A["User uploads PDF/PNG/JPG or generates Synthetic Sample PDF"] --> B["Security Validator: Size <=10MB, MIME, Magic Bytes"]
    B -->|Invalid| B1["Reject 400/413 with clear error"]
    B -->|Valid| C["Save sanitized UUID file to isolated storage"]
    C --> D{"File Type?"}
    D -->|PDF| D1["pypdf Text Extractor"]
    D -->|Image| D2["Gemini Vision OCR (Live) / Pillow Fallback"]
    D -->|Text| D3["UTF-8 Text Parser"]
    D1 --> E["Structured Field Parser (Policy No, Reg No, Dates, IDV, CO/HC)"]
    D2 --> E
    D3 --> E
    E --> F["Compute Expiry Status (Valid / Expiring / Critical / Expired) & Confidence"]
    F --> G["Persist VehicleDocument + track document_uploaded event"]
    G --> H{"Expiry Date Found?"}
    H -->|Yes| I["Auto-Create Lead-Time Renewal Reminder + track reminder_generated"]
    H -->|No| J["Prompt User to Edit & Verify in OCR Inspector"]
    I --> K["User Edits & Clicks Verify & Save"]
    K --> L["Document Indexed Immediately into RAG Copilot Context"]
```

---

## 3. Customer Support Intelligence & Simulated Human Escalation Flow

```mermaid
flowchart LR
    Q["User Submits Issue or Escalates from Chat"] --> T["AI Triage Engine"]
    T --> C1["Category Classification (Insurance, PUC, Breakdown, RTO, Maintenance)"]
    T --> C2["Priority & SLA Assignment (P1 1h -> P4 24h)"]
    T --> C3["RAG Suggested Resolution + Citations"]
    C2 --> D{"P1 Safety Critical or User Requests Human?"}
    D -->|Yes| E["Route to Simulated Human Specialist Queue + track support_escalation"]
    D -->|No| F["Present AI Suggested Resolution (Status: AI Triaged)"]
    F --> G{"Resolved by User?"}
    G -->|Yes| H["Mark Resolved + track query_resolved"]
    G -->|No| E
    E --> I["Simulated Queue Review -> Resolution Notes -> Mark Resolved"]
```
