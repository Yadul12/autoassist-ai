# AutoAssist AI — Product Roadmap & RICE Prioritization

## 1. RICE Prioritization Matrix

**Formula:** `RICE Score = (Reach × Impact × Confidence) / Effort`
- **Reach:** Estimated monthly active car owners impacted (per 1,000 MAU cohort)
- **Impact:** `3 = Massive`, `2 = High`, `1 = Medium`, `0.5 = Low`
- **Confidence:** `100% = High`, `80% = Medium`, `50% = Low`
- **Effort:** Person-weeks

| Rank | Initiative | Reach (Users/mo) | Impact | Confidence | Effort (PW) | RICE Score | Release Phase |
|---|---|---:|---:|---:|---:|---:|---|
| 1 | **Document OCR Vault + Auto Renewal Reminders** | 950 | 3.0 | 95% | 3.0 | **902.5** | Phase 1 (Shipped) |
| 2 | **Vehicle-Context RAG Copilot + Legal Guardrails** | 900 | 3.0 | 90% | 3.5 | **694.3** | Phase 1 (Shipped) |
| 3 | **Vehicle-Personalized Onboarding Wizard** | 1,000 | 2.0 | 85% | 2.5 | **680.0** | Phase 1 (Shipped) |
| 4 | **Multi-Vehicle Compliance Dashboard & AI Insights** | 650 | 2.5 | 90% | 2.5 | **585.0** | Phase 1 (Shipped) |
| 5 | **AI Support Triage & Priority Queue Escalation** | 480 | 2.5 | 85% | 2.5 | **408.0** | Phase 1 (Shipped) |
| 6 | **SQL+Pandas Analytics, AI Eval & A/B Experiment Suite** | 300 | 3.0 | 95% | 3.0 | **285.0** | Phase 1 (Shipped) |
| 7 | **WhatsApp / Push Multi-Channel Renewal Nudges** | 900 | 2.0 | 80% | 4.0 | **360.0** | Phase 2 (Next) |
| 8 | **Voice-First Hands-Free Breakdown Assistant (Gemini Live)** | 500 | 2.5 | 70% | 5.0 | **175.0** | Phase 2 (Next) |
| 9 | **Verified Insurer Renewal Quote Comparison Partner API** | 750 | 2.5 | 60% | 8.0 | **140.6** | Phase 3 (Scale) |
| 10 | **OBD-II Bluetooth Dongle Live Telemetry Sync** | 320 | 2.0 | 55% | 8.0 | **44.0** | Phase 3 (Scale) |

---

## 2. Quarterly Product Roadmap

### Quarter 1 — Foundation & AI Core (Completed in Current Build)
- JWT authentication, 3-persona tailored onboarding, multi-vehicle garage & compliance scoring.
- Secure PDF/Image OCR upload pipeline, editable verification, synthetic PDF demo generator.
- Hybrid RAG Conversational Copilot (Gemini / OpenAI / Grounded Demo Mode) with `[KB]` & `[DOC]` citations and anti-hallucination guardrails.
- Smart Automation reminders, Notification Center, Customer Support Intelligence & Simulated Queue.
- Product Analytics (SQL + Pandas), AI Evaluation Framework (Baseline vs RAG), and A/B Experimentation Engine.

### Quarter 2 — Proactive Multi-Channel Engagement & Trust Expansion
- WhatsApp & Email digest notifications for 30d/14d/7d escalating renewals.
- Hands-free voice breakdown mode (`gemini-3.8-flash-tts` / `gemini-3.5-transcribe`) for roadside emergencies.
- Automated Service Invoice line-item cost benchmarking (detecting overcharged consumables across workshops).
- Expanded 100-question multilingual evaluation benchmark (English + Hindi + regional transliteration).

### Quarter 3 — Ecosystem Integrations & Monetization
- Sanctioned partner APIs for transparent insurance quote comparison (preserving NCB & add-ons).
- Authorized DigiLocker OAuth document import (only via official user-consented APIs—never scraping).
- Family sharing with role-based permissions for Multi-Vehicle Households (owner vs secondary driver).
- Fleet/SMB tier for small commercial & corporate vehicle pools.
