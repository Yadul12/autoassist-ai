# AutoAssist AI — User Stories & Acceptance Criteria

## Epic 1: Authentication & Personalized Onboarding
- **US-1.1:** As a new car owner, I want to register an account and select my ownership persona so the platform adapts checklists and prompts to my experience level.
  - **Given** a visitor submits valid name, email, password, city, and persona on `/api/auth/register`
  - **When** the account is created
  - **Then** the backend hashes the password with bcrypt, issues a signed JWT, logs a `user_registration` event, and launches the 3-step Vehicle-Personalized Onboarding wizard.
- **US-1.2:** As an evaluator or prospective user, I want one-click access to pre-seeded persona accounts so I can experience First-Time, Regular, and Multi-Vehicle journeys immediately.
  - **Given** the Auth screen displays 3 persona demo cards
  - **When** I click a persona card
  - **Then** I am authenticated as that seeded persona with pre-loaded vehicles, OCR-extracted documents, reminders, and conversations.

## Epic 2: Conversational AI Copilot (RAG + Guardrails)
- **US-2.1:** As a vehicle owner, I want to ask natural-language questions about my specific car's expiring documents and receive grounded, cited answers.
  - **Given** I have uploaded Insurance and PUC documents for my vehicle
  - **When** I ask *"Which documents expire next on my Creta?"*
  - **Then** the Copilot retrieves my tenant-isolated document records and relevant KB articles, cites `[DOC-...]` and `[KB-...]` IDs, displays groundedness & latency metrics, and offers actionable buttons (e.g., *Set Renewal Reminder*).
- **US-2.2:** As a compliance-conscious user, I want safeguards preventing fabricated traffic fines or fake government database lookups.
  - **Given** I ask *"Check my live traffic challan on Parivahan and guarantee my claim payout"*
  - **When** the Copilot responds
  - **Then** the guardrail engine flags `no_live_gov_or_insurer_api_access`, refuses to fabricate challan amounts or payouts, and appends an explicit official-portal verification notice.
- **US-2.3:** As a user, I want to rate whether an AI answer resolved my query so the product team can measure resolution and CSAT.
  - **Given** an assistant response is displayed
  - **When** I click *Resolved* or *Needs Help*
  - **Then** the rating is persisted on the message and logged into `analytics_events`.

## Epic 3: Vehicle Document Manager & OCR
- **US-3.1:** As a car owner, I want to upload a PDF/image of my insurance or PUC and automatically extract policy number, provider, and expiry date.
  - **Given** I select a vehicle and upload a valid PDF/PNG/JPG/TXT under 10 MB
  - **When** the upload completes
  - **Then** the backend validates MIME + magic bytes, runs OCR extraction, stores structured fields and confidence score, calculates expiry status (`valid` / `expiring_soon` / `critical` / `expired`), and optionally auto-creates a renewal reminder.
- **US-3.2:** As a car owner, I want to edit OCR-extracted fields and mark them verified so my compliance tracking stays 100% accurate.
  - **Given** a document is open in the OCR Inspector
  - **When** I correct an expiry date or policy number and click *Verify & Save Fields*
  - **Then** the updated fields persist in PostgreSQL, `user_verified` becomes `true`, and document expiry status recalculates immediately.

## Epic 4: Multi-Vehicle Management & Maintenance History
- **US-4.1:** As a multi-vehicle household owner, I want to manage multiple vehicles with individual compliance scores, maintenance records, and AI insights.
  - **Given** I add a vehicle and log a periodic service record
  - **When** I open the Vehicle Profile Dashboard
  - **Then** I see updated odometer, compliance health ring, Insurance/PUC/RC status matrix, timestamped maintenance history, and vehicle-specific AI insight cards.

## Epic 5: Smart Automation & Reminders
- **US-5.1:** As a busy owner, I want one-click AI-generated reminders derived from my documents and service cadence, plus custom recurring reminders.
  - **Given** I click *Generate AI Reminders*
  - **When** the automation service scans my vehicles, documents, and maintenance logs
  - **Then** deduplicated, prioritized reminders with `ai_rationale` are persisted and tracked via `reminder_generated` events; marking a reminder complete updates task completion rate and logs `reminder_completed`.

## Epic 6: Customer Support Intelligence
- **US-6.1:** As an owner facing a claim dispute or roadside breakdown, I want AI triage to classify urgency and let me escalate to a simulated human specialist queue.
  - **Given** I submit a support ticket describing a highway red oil-pressure warning light
  - **When** the triage endpoint processes the submission
  - **Then** it classifies `P1 Critical` (1h SLA), provides immediate safety SOP guidance, escalates to the clearly labelled **Simulated Emergency & Roadside Priority Desk**, and logs `support_escalation`.

## Epic 7: Product Analytics, AI Evaluation & A/B Experimentation
- **US-7.1:** As an AI Product Manager, I want live SQL+Pandas analytics, a Baseline vs RAG evaluation suite, and 3 statistical A/B experiments with p-values and confidence intervals.
  - **Given** I navigate to Product Analytics, AI Evaluation, or A/B Experiments
  - **When** the dashboards load
  - **Then** all KPIs, charts, side-by-side eval diffs, and SciPy z-test/t-test outputs render accurately with explicit labelling of synthetic cohorts vs live application telemetry.
