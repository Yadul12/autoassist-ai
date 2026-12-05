# AutoAssist AI — Product Launch Strategy

## 1. Launch Objectives

Successfully bring **AutoAssist AI** from internal validation to public adoption among urban car owners while maintaining trust, zero regulatory misrepresentation, and high repeat engagement.

- **90-Day North Star Target:** 5,000 active car owners with >= 75% document vault activation and >= 82% AI query resolution rate.
- **Trust Guardrail:** 0 unflagged legal/regulatory hallucinations; 100% transparent labelling of non-government reference sources.

---

## 2. Phased Rollout Plan

### Phase 0: Internal Dogfooding & Evaluation Gate (Weeks 1–2)
- Validate all 15+ golden automotive eval scenarios across Gemini live inference and Demo Fallback mode.
- Penetration-test file uploads (MIME/magic-byte spoofing, tenant isolation, JWT expiration).
- Seed multi-vehicle, first-time, and regular owner demo workspaces for stakeholder walkthroughs.

### Phase 1: Closed Beta — Multi-Vehicle & New Car Buyer Cohorts (Weeks 3–6)
- Recruit 300 beta car owners via residential communities, EV owner clubs, and new-car delivery checklists.
- Run **Experiment 3 (Personalized Onboarding)** and **Experiment 1 (FAQ vs RAG Copilot)** at 50/50 split.
- Review every `Needs Help` thumbs-down message and escalated support ticket weekly to expand curated KB coverage.

### Phase 2: Public Launch & Growth Loops (Weeks 7–12)
- Promote winning treatment variants (Personalized Onboarding, RAG Copilot, Personalized AI Reminders) to 100% traffic.
- **Viral & Acquisition Loops:**
  1. *Insurance Renewal Season Calculator* (free IDV + NCB + Zero-Dep checklist leading into OCR policy upload).
  2. *Multi-Vehicle Family Invite* (share household compliance dashboard with spouse/parents).
  3. *Monsoon & Road-Trip Readiness Pack* (seasonal checklist triggering instant Copilot conversations).

---

## 3. Channel Mix & Positioning

- **Positioning:** *"Your car's AI chief-of-staff — never miss an insurance or PUC date, decode any policy in seconds, and keep every family vehicle road-ready."*
- **Channels:** Search intent landing pages (*"NCB lapse 90 days rule"*, *"Form 35 hypothecation checklist"*), automotive YouTube/Instagram creator partnerships, and co-branded QR glovebox stickers with independent multi-brand workshops.

---

## 4. Risk Mitigation & Compliance Governance

| Risk | Mitigation Built into AutoAssist AI |
|---|---|
| User mistakes AI guidance for official government/insurer ruling | Mandatory regulatory disclaimers, inline `[KB]`/`[DOC]` citations, and explicit "no live Vahan/Parivahan/insurer access" disclosures. |
| OCR misreads blurry photo expiry date | Confidence meter (`ocr_confidence`), `needs_review` status flag, inline editable form, and explicit `Verify & Save` user confirmation step. |
| LLM API outage or quota exhaustion | Seamless degradation to Grounded Demo RAG Engine with visible UI status pill—zero downtime for document tracking, reminders, and curated guidance. |
| Sensitive PII in uploaded RC/Insurance files | Isolated UUID storage, strict `user_id` ownership verification on every endpoint, masked VIN fields, and one-click document deletion. |
