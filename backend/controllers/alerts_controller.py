from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.auth import get_current_user
from backend.services.alert_manager import list_alerts, resolve_alert


router = APIRouter(tags=["Alerts"])


@router.get("/alerts")
def alerts(
    region: str = Query(default="Ifrane"),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: dict = Depends(get_current_user),
) -> list[dict]:
    return list_alerts(region=region, status=status_filter, limit=limit)


@router.patch("/alerts/{alert_id}/resolve")
def resolve(
    alert_id: int,
    current_user: dict = Depends(get_current_user),
) -> dict:
    resolved = resolve_alert(alert_id)
    if resolved is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found.",
        )
    return {
        "message": "Alert resolved successfully.",
        "alert": resolved,
    }
