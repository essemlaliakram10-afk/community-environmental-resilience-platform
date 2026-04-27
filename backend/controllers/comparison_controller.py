from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.auth import get_current_user
from backend.services.data_analyzer import compare_period


router = APIRouter(tags=["Comparison"])


@router.get("/compare")
def compare_data(
    region: str = Query(default="Ifrane"),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2010, le=2100),
    current_user: dict = Depends(get_current_user),
) -> dict:
    return compare_period(region=region, month=month, year=year)
