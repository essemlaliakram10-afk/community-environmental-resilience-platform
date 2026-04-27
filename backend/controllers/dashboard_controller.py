from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.auth import get_current_user
from backend.services.data_analyzer import get_dashboard_summary
from backend.services.resource_service import get_resource_trend_summary


router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard")
def dashboard(
    region: str = Query(default="Ifrane"),
    current_user: dict = Depends(get_current_user),
) -> dict:
    summary = get_dashboard_summary(region=region)
    summary["resource_trends"] = get_resource_trend_summary()
    return summary
