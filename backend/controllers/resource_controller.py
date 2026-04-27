from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.auth import get_current_user
from backend.schemas import ResourceCreate, ResourceUpdate
from backend.services.data_analyzer import compare_period
from backend.services.resource_service import (
    add_resource_entry,
    delete_resource_entry,
    get_resource_history,
    get_resources_payload,
    update_resource_entry,
)
from backend.services.resource_monitor import evaluate_resource_stress


router = APIRouter(tags=["Resources"])


@router.get("/resources")
def list_resources(
    name: str | None = Query(default=None),
    year: int | None = Query(default=None, ge=1900, le=2100),
    current_user: dict = Depends(get_current_user),
) -> dict:
    return get_resources_payload(name=name, year=year)


@router.post("/resources", status_code=status.HTTP_201_CREATED)
def create_resource(
    payload: ResourceCreate,
    current_user: dict = Depends(get_current_user),
) -> dict:
    payload_data = (
        payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
    )
    return add_resource_entry(payload_data)


@router.get("/resources/{name}")
def resource_history(
    name: str,
    current_user: dict = Depends(get_current_user),
) -> dict:
    history = get_resource_history(name)
    if not history["history"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found.",
        )
    return history


@router.put("/resources/{resource_id}")
def update_resource(
    resource_id: int,
    payload: ResourceUpdate,
    current_user: dict = Depends(get_current_user),
) -> dict:
    payload_data = (
        payload.model_dump(exclude_unset=True)
        if hasattr(payload, "model_dump")
        else payload.dict(exclude_unset=True)
    )
    updated = update_resource_entry(resource_id, payload_data)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource entry not found.",
        )
    return updated


@router.delete("/resources/{resource_id}")
def delete_resource(
    resource_id: int,
    current_user: dict = Depends(get_current_user),
) -> dict:
    deleted = delete_resource_entry(resource_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource entry not found.",
        )
    return {"message": "Resource entry deleted successfully.", "id": resource_id}


@router.get("/resource-risks")
def resource_risks(
    region: str = Query(default="Ifrane"),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2010, le=2100),
    current_user: dict = Depends(get_current_user),
) -> dict:
    comparison = compare_period(region=region, month=month, year=year)
    return {
        "comparison": comparison,
        "resources": evaluate_resource_stress(comparison),
    }
