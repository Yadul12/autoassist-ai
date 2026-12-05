import hashlib
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services.experiment_service import EXPERIMENT_METADATA, compute_experiments_dashboard

router = APIRouter(prefix="/api/experiments", tags=["A/B Experimentation"])


@router.get("/dashboard")
def get_experiments_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return compute_experiments_dashboard(db)


@router.get("/my-assignments")
def get_user_experiment_assignments(current_user: User = Depends(get_current_user)):
    """Deterministic hash bucketing preview showing which variant the signed-in user maps to."""
    assignments = []
    for exp_key, meta in EXPERIMENT_METADATA.items():
        digest = hashlib.sha256(f"{current_user.id}:{exp_key}".encode("utf-8")).hexdigest()
        bucket = int(digest[:8], 16) % 100
        variant = "treatment" if bucket >= 50 else "control"
        assignments.append(
            {
                "experiment_key": exp_key,
                "experiment_name": meta["name"],
                "bucket_0_99": bucket,
                "assigned_variant": variant,
                "variant_label": meta["treatment_name"] if variant == "treatment" else meta["control_name"],
            }
        )
    return {"user_id": current_user.id, "persona": current_user.persona, "assignments": assignments}
