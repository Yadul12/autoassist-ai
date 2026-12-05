# AutoAssist AI — End-to-End Customer Journey Map

## 1. Visual Customer Lifecycle Flow

```mermaid
flowchart LR
    A["1. Discovery & Signup"] --> B["2. Vehicle-Personalized Onboarding"]
    B --> C["3. Document Vault & OCR Upload"]
    C --> D["4. Proactive Compliance & Smart Reminders"]
    D --> E["5. Everyday AI Copilot Consultations"]
    E --> F["6. Incident / Support Triage & Escalation"]
    F --> G["7. Long-Term Retention & Fleet Expansion"]
```

---

## 2. Detailed Journey Stages

| Stage | User Goal | Touchpoints | Friction Without AutoAssist | AutoAssist AI Intervention | Key Metric |
|---|---|---|---|---|---|
| **1. Awareness & Auth** | Quickly evaluate value with zero setup friction | Auth Portal, One-Click Demo Personas, Registration | Lengthy registration before seeing value | Instant persona demo switcher + clean email signup | Signup Conversion |
| **2. Personalized Onboarding** | Set up ownership profile & first car cleanly | 3-Step Onboarding Wizard | Generic tips irrelevant to EV vs Petrol or 1 vs 3 cars | Captures persona, city, goals & vehicle -> creates tailored starter reminder | Onboarding Completion Rate |
| **3. Document Digitization** | Centralize Insurance, PUC, RC & Invoices | Document Manager & OCR Studio | Manual typing of policy numbers and expiry dates | Upload PDF/Image (or test sample PDF) -> OCR extracts fields -> 1-click Verify & Auto-Reminder | First Document Upload Rate |
| **4. Proactive Automation** | Stay 100% compliant without mental load | Overview Command Center, Smart Reminders, Notification Center | Forgotten PUC/Insurance lapses & lost NCB | Compliance Health Gauge + AI-generated escalating reminders with rationale | Task Completion Rate |
| **5. Conversational Copilot** | Resolve everyday ownership questions accurately | AI Copilot Workspace & Inline Action Cards | Contradictory forums, ungrounded chatbots, zero car context | Hybrid RAG over user docs + KB with `[DOC]`/`[KB]` citations, legal guardrails & 1-click actions | Query Resolution Rate, CSAT |
| **6. Incident & Support** | Handle breakdowns, claims, or disputes rapidly | Support Intelligence Desk & Simulated Specialist Queue | Waiting on hold, re-explaining vehicle specs, unprioritized tickets | Auto-classifies intent & P1–P4 urgency, serves immediate SOP, escalates full vehicle bundle | Escalation Rate, Time-to-Resolution |
| **7. Repeat Ownership Loop** | Track maintenance spend & add second family vehicle | Multi-Vehicle Garage, Maintenance History, AI Insights | Fragmented service bills hurting resale value | Odometer-driven service insights, multi-car dashboard & recurring renewal loops | D7 & D30 Retention, Repeat Usage |
