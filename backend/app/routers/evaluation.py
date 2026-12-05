from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.evaluator import run_comparative_evaluation
from app.database import get_db
from app.models import EvalRun, User
from app.security import get_current_user

router = APIRouter(prefix="/api/evaluation", tags=["AI Evaluation Framework"])


@router.get("/latest")
def get_latest_evaluation(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    latest = db.query(EvalRun).order_by(EvalRun.created_at.desc()).first()
    if not latest:
        res = run_comparative_evaluation()
        latest = EvalRun(
            run_name=res["run_name"],
            dataset_version=res["dataset_version"],
            baseline_metrics=res["baseline_metrics"],
            rag_metrics=res["rag_metrics"],
            case_results=res["case_results"],
            is_synthetic=True,
        )
        db.add(latest)
        db.commit()
        db.refresh(latest)

    history = (
        db.query(EvalRun)
        .order_by(EvalRun.created_at.desc())
        .limit(6)
        .all()
    )

    return {
        "id": latest.id,
        "run_name": latest.run_name,
        "dataset_version": latest.dataset_version,
        "is_synthetic": latest.is_synthetic,
        "label": "Synthetic Evaluation Benchmark — Baseline Chatbot vs AutoAssist RAG Copilot",
        "baseline_metrics": latest.baseline_metrics,
        "rag_metrics": latest.rag_metrics,
        "case_results": latest.case_results,
        "created_at": latest.created_at.isoformat(),
        "run_history": [
            {
                "id": h.id,
                "run_name": h.run_name,
                "dataset_version": h.dataset_version,
                "rag_accuracy": h.rag_metrics.get("answer_accuracy_pct", 0),
                "rag_groundedness": h.rag_metrics.get("groundedness_pct", 0),
                "rag_hallucination": h.rag_metrics.get("hallucination_rate_pct", 0),
                "created_at": h.created_at.isoformat(),
            }
            for h in history
        ],
    }


@router.post("/run")
def trigger_evaluation_run(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = run_comparative_evaluation(
        run_name=f"On-Demand Benchmark by {current_user.full_name}"
    )
    run = EvalRun(
        run_name=res["run_name"],
        dataset_version=res["dataset_version"],
        baseline_metrics=res["baseline_metrics"],
        rag_metrics=res["rag_metrics"],
        case_results=res["case_results"],
        is_synthetic=True,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    return {
        "id": run.id,
        "run_name": run.run_name,
        "dataset_version": run.dataset_version,
        "is_synthetic": True,
        "label": "Synthetic Evaluation Benchmark — Baseline Chatbot vs AutoAssist RAG Copilot",
        "baseline_metrics": run.baseline_metrics,
        "rag_metrics": run.rag_metrics,
        "case_results": run.case_results,
        "created_at": run.created_at.isoformat(),
    }
