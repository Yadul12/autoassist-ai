# AutoAssist AI — Conversational Car Ownership Copilot

An AI-first full-stack automotive ownership platform built with **React + Vite + TypeScript + Tailwind CSS**, **Python FastAPI**, **PostgreSQL**, **Google Gemini / OpenAI APIs (with labelled Grounded Demo Fallback)**, **OCR Structured Extraction**, **Pandas + SciPy Analytics/Experimentation**, and **Recharts**.

---

## Transparency & Simulated Integrations Notice

- **No Live Government or Insurer Access:** AutoAssist AI does **not** claim or connect to live government Vahan/Parivahan, traffic e-Challan, or insurance underwriter APIs. All legal/regulatory answers include verification notices directing owners to official portals.
- **Demo AI Fallback Mode:** When `GEMINI_API_KEY` and `OPENAI_API_KEY` are not configured, AutoAssist AI operates in a clearly labelled **Demo AI Mode (Grounded Local RAG Engine)** that retrieves from your uploaded vehicle documents and curated Knowledge Base.
- **Simulated / Synthetic Components (Explicitly Labelled in UI & API):**
  - Human Support Escalation Queue (`Simulated Support Queue`)
  - Watermarked Synthetic Sample Vehicle PDFs (`SYNTHETIC DEMO DOCUMENT`)
  - 45-Day Product Analytics Seed Cohort (toggleable alongside live real-time app events)
  - AI Evaluation Benchmark Results (15-case golden dataset)
  - A/B Experimentation Statistical Cohorts (Experiments 1, 2, and 3)

---

## Key Capabilities

1. **Personalized Multi-Persona Experience & JWT Auth**
   - Pre-seeded one-click demos for **First-Time Car Owner**, **Regular Vehicle Owner**, and **Multi-Vehicle Household**, plus full email registration and a 3-step Vehicle-Personalized Onboarding Wizard.
2. **RAG Conversational AI Copilot**
   - Multi-thread persistent chat pinned to any vehicle or full household fleet, inline `[DOC-*]` and `[KB-*]` source cards, groundedness & latency telemetry, regulatory guardrails, clickable inline action buttons (create reminders, open vault, escalate support), and CSAT/resolution feedback.
3. **Vehicle Document Manager & OCR Studio**
   - Secure upload (`PDF`, `PNG`, `JPG`, `WEBP`, `TXT`, <= 10 MB, MIME + magic-byte validation), real `pypdf` + Vision/fallback OCR extraction, editable structured fields with `Verify & Save`, automatic expiry tracking (`Valid`, `Expiring Soon`, `Critical`, `Expired`), and one-click synthetic PDF generation.
4. **Multi-Vehicle Garage & AI Insights**
   - Manage multiple vehicles, live compliance health gauges (0–100), registration & masked VIN profiles, maintenance history logs, and dynamic AI-generated vehicle insight cards.
5. **Smart Automation & Notification Center**
   - One-click AI smart reminder generation from OCR documents & service logs, recurring custom schedules, task completion tracking, and a live header Notification Center.
6. **Customer Support Intelligence**
   - Automatic category classification, intent detection, P1–P4 priority & SLA assignment, grounded AI suggested resolutions, and escalation to a clearly labelled Simulated Human Support Queue.
7. **Product Analytics (PostgreSQL + Pandas + Recharts)**
   - Tracks all 8 core events (`user_registration`, `vehicle_added`, `document_uploaded`, `ai_conversation_started`, `query_resolved`, `reminder_generated`, `reminder_completed`, `support_escalation`) and computes onboarding completion, AI adoption, resolution rate, task completion, latency, repeat usage, 7d/30d retention, and CSAT.
8. **AI Evaluation Framework**
   - Benchmarks **Baseline Chatbot** vs **AutoAssist RAG Copilot** across Answer Accuracy, Response Relevance, Groundedness, Task Completion, Hallucination Rate, and Avg Latency—with on-demand live re-runs and a side-by-side 15-case diff inspector.
9. **A/B Experimentation Engine (Pandas + SciPy)**
   - Statistical analysis (two-proportion z-test, Welch's t-test, 95% CI, p-values, SRM health checks, persona segment lift) for **Experiment 1** (FAQ vs Conversational AI), **Experiment 2** (Fixed vs Personalized AI Reminders), and **Experiment 3** (Generic vs Vehicle-Personalized Onboarding).

---

## Project Structure

```text
autoassist-ai/
├── backend/
│   ├── app/
│   │   ├── ai/                  # knowledge_base, rag_engine, llm_provider, intent_classifier, guardrails, extractor, eval_dataset, evaluator
│   │   ├── routers/             # auth, vehicles, documents, chat, reminders, support, analytics, evaluation, experiments
│   │   ├── services/            # automation_service, analytics_service, experiment_service
│   │   ├── config.py, database.py, models.py, schemas.py, security.py, seed.py, main.py
│   ├── tests/                   # pytest end-to-end API & AI tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/ui.tsx
│   │   ├── pages/               # Auth, Onboarding, Overview, Copilot, Vehicles, Documents, Reminders, Support, Analytics, Evaluation, Experiments
│   │   ├── api.ts, types.ts, App.tsx
│   ├── Dockerfile & nginx.conf
│   └── package.json
├── docs/                        # 12 comprehensive Product Management deliverables (PRD, Personas, Journey, Stories, AI Specs, Diagrams, Roadmap/RICE, KPI Tree, Evals, Experiments, Launch)
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Local Development Setup

### Prerequisites
- Python 3.11+ (tested on Python 3.14)
- Node.js 20+ and npm
- PostgreSQL 15+ (local or via Docker)

### 1. Configure Environment
Copy `.env.example` to `backend/.env` and verify `DATABASE_URL` points to your PostgreSQL database:
```env
DATABASE_URL="postgresql+psycopg://autoassist:autoassist_dev_pass@127.0.0.1:5433/autoassist_ai"
# Optional — leave empty to use Grounded Demo Fallback Mode:
GEMINI_API_KEY=""
GEMINI_MODEL="gemini-4-hydrogen"
OPENAI_API_KEY=""
```

### 2. Run Backend (FastAPI + PostgreSQL)
```bash
cd backend
python -m venv .venv
# Windows:
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8015 --reload
# macOS/Linux:
# .venv/bin/pip install -r requirements.txt
# .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8015 --reload
```
On startup, FastAPI automatically creates all PostgreSQL tables and idempotently seeds the 3 demo personas, vehicles, watermarked synthetic PDFs, analytics cohort, AI evaluation benchmark, and A/B experiments.

### 3. Run Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open **http://127.0.0.1:5178** and click any of the 3 Demo Persona cards (or sign in with `priya.sharma@demo.autoassist.ai` / `AutoAssist@2026`).

---

## Running Automated Tests & Production Build

### Backend Test Suite (`pytest`)
```bash
cd backend
.\.venv\Scripts\pytest.exe -v
```

### Frontend Typecheck & Production Build
```bash
cd frontend
npm run build
```

---

## Deployment (Docker Compose)

```bash
cp .env.example .env
# Edit .env with a strong JWT_SECRET_KEY and optional GEMINI_API_KEY / OPENAI_API_KEY
docker compose up --build -d
```
- Frontend (Nginx + built React SPA): `http://localhost:5173`
- Backend API + Swagger Docs: `http://localhost:8000/docs`
- PostgreSQL 16: port `5432`

---

## Product Management Deliverables (`/docs`)

- [01-prd.md](./docs/01-prd.md) — Product Requirements Document
- [02-problem-statement.md](./docs/02-problem-statement.md) — Problem Statement
- [03-user-personas.md](./docs/03-user-personas.md) — User Personas
- [04-customer-journey.md](./docs/04-customer-journey.md) — Customer Journey Map
- [05-user-stories-and-acceptance-criteria.md](./docs/05-user-stories-and-acceptance-criteria.md) — User Stories & Acceptance Criteria
- [06-ai-feature-specifications.md](./docs/06-ai-feature-specifications.md) — AI Feature Specifications
- [07-conversational-workflow-diagrams.md](./docs/07-conversational-workflow-diagrams.md) — Conversational Workflow Diagrams
- [08-product-roadmap-and-rice.md](./docs/08-product-roadmap-and-rice.md) — Product Roadmap & RICE Prioritization
- [09-kpi-tree.md](./docs/09-kpi-tree.md) — KPI Tree & Telemetry Taxonomy
- [10-ai-evaluation-framework.md](./docs/10-ai-evaluation-framework.md) — AI Evaluation Framework
- [11-experimentation-documentation.md](./docs/11-experimentation-documentation.md) — A/B Experimentation Documentation
- [12-product-launch-strategy.md](./docs/12-product-launch-strategy.md) — Product Launch Strategy
