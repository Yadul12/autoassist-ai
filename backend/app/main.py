from contextlib import asynccontextmanager
import threading
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import (
    analytics,
    auth,
    chat,
    documents,
    evaluation,
    experiments,
    reminders,
    support,
    vehicles,
)
from app.seed import seed_database

settings = get_settings()

_init_lock = threading.Lock()
_initialized = False


def ensure_initialized() -> None:
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_database(db)
        except IntegrityError:
            # Safe under concurrent serverless cold starts
            db.rollback()
        finally:
            db.close()
        _initialized = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_initialized()
    yield


app = FastAPI(
    title="AutoAssist AI — Conversational Car Ownership Copilot API",
    version="1.0.0",
    description=(
        "AI-first automotive ownership platform featuring RAG conversational copilot, "
        "document OCR extraction, vehicle compliance management, smart automation, "
        "support triage intelligence, SQL+Pandas product analytics, AI evaluation, and A/B experimentation."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _ensure_db_middleware(request: Request, call_next):
    ensure_initialized()
    return await call_next(request)


app.include_router(auth.router)
app.include_router(vehicles.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(reminders.router)
app.include_router(support.router)
app.include_router(analytics.router)
app.include_router(evaluation.router)
app.include_router(experiments.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    db_ok = False
    dialect = engine.dialect.name
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.app_name,
        "database_connected": db_ok,
        "database_dialect": dialect,
        "ai_provider_mode": settings.ai_provider_mode,
        "simulated_integrations_notice": (
            "Government Vahan/Parivahan, insurer APIs, and human support queues are simulated. "
            "No live government or insurer database access is claimed."
        ),
    }
