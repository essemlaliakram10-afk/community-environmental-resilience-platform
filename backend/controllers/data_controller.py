from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.auth import get_current_user
from backend.schemas import EnvironmentalDataCreate
from backend.services import alert_manager, data_analyzer


router = APIRouter(tags=["Environmental Data"])


@router.post("/data")
def create_environmental_data(
    payload: EnvironmentalDataCreate,
    current_user: dict = Depends(get_current_user),
) -> dict:
    payload_data = (
        payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
    )
    data_id = data_analyzer.store_environmental_record(payload_data)
    created_alerts = alert_manager.generate_alerts_for_record(data_id)
    return {
        "message": "Environmental data saved successfully.",
        "data_id": data_id,
        "alerts_generated": len(created_alerts),
        "alerts": created_alerts,
    }


@router.get("/data")
def get_environmental_data(
    region: str = Query(default="Ifrane"),
    year: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: dict = Depends(get_current_user),
) -> list[dict]:
    return data_analyzer.list_environmental_data(region=region, year=year, limit=limit)
