"""CampusPulse FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.db.database import Base, SessionLocal, engine
from app.db.seed import seed_database
from app.routers import admin_router, auth_router, department_router, student_router
from app.services.ai_service import preload_models


def initialize_database() -> None:
    """Create tables if missing, apply idempotent column upgrades, and seed defaults."""
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE complaints "
                "ADD COLUMN IF NOT EXISTS problem_category VARCHAR(100) NOT NULL DEFAULT 'General Support'"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE complaints "
                "ADD COLUMN IF NOT EXISTS priority VARCHAR(20) NOT NULL DEFAULT 'Normal'"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE complaints "
                "ADD COLUMN IF NOT EXISTS assigned_counsellor VARCHAR(120)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE complaints "
                "ADD COLUMN IF NOT EXISTS followup_requested BOOLEAN NOT NULL DEFAULT FALSE"
            )
        )
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    preload_models()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(student_router.router)
app.include_router(department_router.router)
app.include_router(admin_router.router)


@app.get("/", tags=["Health"])
def home():
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "message": "CampusPulse API is running successfully!",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
