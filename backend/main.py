from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.controllers import (
    alerts_controller,
    auth_controller,
    comparison_controller,
    dashboard_controller,
    data_controller,
    resource_controller,
)
from backend.database import init_database
from backend.services.alert_manager import seed_alerts_for_recent_data


BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    seed_alerts_for_recent_data()
    yield


app = FastAPI(
    title="Community Environmental Resilience Platform",
    description="Academic demo platform for proactive Ifrane environmental resource monitoring.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_controller.router)
app.include_router(dashboard_controller.router)
app.include_router(data_controller.router)
app.include_router(comparison_controller.router)
app.include_router(resource_controller.router)
app.include_router(alerts_controller.router)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def frontend() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
