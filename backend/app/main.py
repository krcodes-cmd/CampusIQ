from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import (
    academics,
    admissions,
    auth,
    career,
    college_admin,
    interview,
    notifications,
    placement,
    predictions,
    public,
    resumes,
    super_admin,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Preload ML performance models if trained artifacts exist
    try:
        from app.services.performance_ml import _REGISTRY

        _REGISTRY.ensure_loaded()
    except Exception:
        pass
    yield


app = FastAPI(
    title="CampusIQ — AI-Powered Education & Career Intelligence Platform",
    description=(
        "Multi-tenant platform supporting Super Admin, College Admin, Faculty, Placement Officer, and Student roles "
        "across 6 core modules. Personalized Learning Path Generator is intentionally excluded from current scope."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(public.router)
app.include_router(auth.router)
app.include_router(super_admin.router)
app.include_router(college_admin.router)
app.include_router(admissions.router)
app.include_router(academics.router)
app.include_router(predictions.router)
app.include_router(resumes.router)
app.include_router(career.router)
app.include_router(interview.router)
app.include_router(placement.router)
app.include_router(notifications.router)
