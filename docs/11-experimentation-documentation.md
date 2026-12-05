# AutoAssist AI — A/B Experimentation Documentation

All three experiments are implemented in PostgreSQL (`experiment_assignments`) and analyzed dynamically via Python **Pandas** and **SciPy** (`backend/app/services/experiment_service.py`) using:
- **Primary Binary KPIs:** Two-proportion z-test (`α = 0.05`, two-tailed) + 95% Wald confidence interval.
- **Secondary Continuous KPIs:** Welch's unequal-variance two-sample t-test.
- **Integrity Guardrail:** Sample Ratio Mismatch (SRM) chi-square test against 50/50 split (`p >= 0.01` required to trust results).
- **Deterministic Bucketing:** SHA-256 hash of `user_id:experiment_key` mod 100 ensures sticky, consistent user assignments.

> **Transparency Label:** All experiment cohort records (`N = 600` per experiment, 1,800 total rows) are clearly labelled as **Synthetic Experimentation Cohorts**.

---

## Experiment 1: Traditional FAQ vs Conversational AI Copilot (`exp1_faq_vs_copilot`)

- **Hypothesis:** Replacing static searchable FAQ articles with a vehicle-context-aware RAG Conversational AI Copilot will lift self-serve query resolution by >= +12 percentage points while reducing average time-to-resolution and support escalations.
- **User Segment:** All active car owners initiating ownership, insurance, PUC, or maintenance help requests (stratified across First-Time, Regular, and Multi-Vehicle personas).
- **Groups:**
  - **Control (50%, n = 300):** Traditional Searchable FAQ Portal.
  - **Treatment (50%, n = 300):** AutoAssist RAG Conversational AI Copilot with vehicle context & citations.
- **Primary KPI:** Self-Serve Query Resolution Rate (%).
- **Secondary / Guardrail KPIs:** Avg Time-to-Resolution (sec), Support Escalation Rate (%), CSAT Score (1–5).
- **Observed Synthetic Outcome:** Control ~63.7% → Treatment ~83.0% (**+19.3pp lift**, `p < 0.0001`, SRM passed). Time-to-resolution dropped ~68% and escalations fell by > 15pp. **Verdict: Ship to 100%.**

---

## Experiment 2: Fixed Reminders vs Personalized AI Reminders (`exp2_fixed_vs_ai_reminders`)

- **Hypothesis:** Delivering OCR-extracted, vehicle-personalized AI reminders with adaptive lead times (30d/14d/7d + clear rationale) will lift on-time task completion by >= +15pp and boost 30-day retention compared to generic fixed-interval calendar reminders.
- **User Segment:** Vehicle owners with >= 1 uploaded vehicle document or active maintenance log.
- **Groups:**
  - **Control (50%, n = 300):** Fixed generic date reminders without vehicle context.
  - **Treatment (50%, n = 300):** Personalized AI Smart Reminders with OCR dates & rationale cards.
- **Primary KPI:** On-Time Task Completion Rate (%).
- **Secondary / Guardrail KPIs:** Alert Action CTR (%), 30-Day Retention (%), Dismiss / Ignore Rate (%).
- **Observed Synthetic Outcome:** Control ~57.0% → Treatment ~83.0% (**+26.0pp lift**, `p < 0.0001`, SRM passed), with highest lift among Multi-Vehicle Households juggling 2+ cars. **Verdict: Ship to 100%.**

---

## Experiment 3: Generic Onboarding vs Vehicle-Personalized Onboarding (`exp3_generic_vs_personalized_onboarding`)

- **Hypothesis:** Tailoring the first-run onboarding wizard to the owner's persona (First-Time / Regular / Multi-Vehicle), goals, and specific car specs will lift onboarding completion by >= +12pp, accelerate time-to-first-value, and improve 7-day retention.
- **User Segment:** Newly registered AutoAssist AI car owners during days 0–7 post-signup.
- **Groups:**
  - **Control (50%, n = 300):** Generic static 3-slide welcome tour.
  - **Treatment (50%, n = 300):** Interactive Vehicle-Personalized Onboarding generating tailored starter reminders.
- **Primary KPI:** Onboarding Completion Rate (%).
- **Secondary / Guardrail KPIs:** First Document Upload Rate (%), 7-Day Retention (%), Time to First Value (min).
- **Observed Synthetic Outcome:** Control ~65.7% → Treatment ~85.0% (**+19.3pp lift**, `p < 0.0001`, SRM passed), while cutting Time-to-First-Value in half (~9.8m → ~4.2m). **Verdict: Ship to 100%.**
