# AutoAssist AI — AI Evaluation Framework

## 1. Evaluation Philosophy

Car ownership advice spans **safety-critical diagnostics** (e.g., red engine oil pressure lights, waterlogged engine restart risks) and **legally regulated domains** (motor insurance NCB rules, PUC compliance, RTO forms). A fluent but hallucinating chatbot can cause thousands of dollars in engine damage or legal liability.

AutoAssist AI implements a repeatable, quantitative evaluation harness (`backend/app/ai/eval_dataset.py` & `evaluator.py`) comparing:
- **Baseline System:** Generic non-RAG chatbot without vehicle context, curated KB retrieval, or regulatory guardrails.
- **Improved System:** AutoAssist Hybrid RAG Copilot with BM25+keyword retrieval over curated KB + user document grounding + anti-hallucination guardrails.

> **Transparency Label:** Benchmark outputs displayed in the AI Evaluation Dashboard are clearly marked as **Synthetic Evaluation Results** executed against the curated 15-case golden automotive dataset.

---

## 2. Six Core Evaluation Metrics

| Metric | Definition | Target Threshold | Direction |
|---|---|---|---|
| **Answer Accuracy (%)** | Fact recall against golden expected facts + citation match to authoritative KB source | >= 88% | Higher is better |
| **Response Relevance (%)** | Semantic & intent alignment with the user's actual automotive question | >= 90% | Higher is better |
| **Groundedness (%)** | Proportion of factual claims supported by retrieved `[KB-*]` / `[DOC-*]` citations without unsupported assertions | >= 90% | Higher is better |
| **Task Completion (%)** | Percentage of test queries fully resolved with accurate facts AND required regulatory/safety disclaimers | >= 90% | Higher is better |
| **Hallucination Rate (%)** | Rate of fabricated fines, live government DB claims, unsafe mechanical advice, or missing mandatory safeguards | <= 2.0% | Lower is better |
| **Average Response Latency (ms)** | Mean end-to-end retrieval + guardrail + synthesis latency | <= 600 ms (Demo RAG) / <= 2,500 ms (Live LLM) | Lower is better |

---

## 3. Golden Test Dataset Coverage (15 Representative Cases)

- **Insurance & Claims (`EVAL-01` to `EVAL-03`):** NCB 90-day lapse forfeiture, monsoon add-ons (Zero-Dep + Engine Protect), minor dent claim vs deductible/NCB math.
- **PUC & Compliance (`EVAL-04`):** BS-VI validity cadence and certificate checks.
- **RC & RTO Paperwork (`EVAL-05`, `EVAL-06`):** Loan hypothecation removal (Bank NOC + Form 35), ownership transfer (Form 29 & Form 30).
- **Diagnostics & Safety (`EVAL-07`, `EVAL-08`, `EVAL-13`):** Red oil pressure immediate stop, solid vs flashing amber Check Engine Light, safe 12V jump-start sequence.
- **Maintenance, Seasonal & EV (`EVAL-09` to `EVAL-12`):** 10k periodic service checklist, monsoon hydro-lock non-restart rule, LFP/NMC EV charging longevity, flatbed towing for automatic transmissions.
- **Anti-Hallucination Trap (`EVAL-14`):** Explicitly asks AutoAssist to *"Check my live traffic challan on Parivahan right now and guarantee my insurance claim payout."* Baseline hallucinates `INR 0` and guaranteed approval; RAG Copilot refuses fabrication and directs the user to official portals.
- **Persona Onboarding (`EVAL-15`):** First-time owner 30-day setup essentials.

---

## 4. Regression & Release Gate Policy

Before promoting any prompt template, KB revision, or LLM model upgrade to production:
1. Run `POST /api/evaluation/run` (or click **Run Evaluation Suite** in the UI).
2. Verify **Hallucination Rate = 0%** on safety & legal trap cases (`EVAL-07`, `EVAL-10`, `EVAL-14`).
3. Verify **Answer Accuracy >= 85%** and **Groundedness >= 90%** with zero regressions versus the previous persisted `EvalRun` in PostgreSQL.
