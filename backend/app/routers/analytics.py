from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services.analytics_service import compute_analytics_dashboard

router = APIRouter(prefix="/api/analytics", tags=["Product Analytics"])


@router.get("/dashboard")
def get_analytics_dashboard(
    include_synthetic: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return compute_analytics_dashboard(db, include_synthetic=include_synthetic)
