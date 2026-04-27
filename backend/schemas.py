from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class EnvironmentalDataCreate(BaseModel):
    region: str = Field(default="Ifrane", min_length=2, max_length=80)
    record_date: date
    rainfall_mm: float = Field(ge=0)
    snowfall_cm: float = Field(ge=0)
    source: str = Field(default="manual", max_length=80)


class EnvironmentalDataResponse(BaseModel):
    id: int
    region: str
    record_date: str
    rainfall_mm: float
    snowfall_cm: float
    source: str
    created_at: str


class AlertResponse(BaseModel):
    id: int
    alert_type: str
    resource: str
    message: str
    severity: str
    status: str
    region: str
    environmental_data_id: int | None
    created_at: str
    resolved_at: str | None


class ResourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    value: float = Field(ge=0)
    unit: str | None = Field(default=None, max_length=40)
    year: int = Field(ge=1900, le=2100)
    month: int | None = Field(default=None, ge=1, le=12)


class ResourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    value: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=40)
    year: int | None = Field(default=None, ge=1900, le=2100)
    month: int | None = Field(default=None, ge=1, le=12)


class ResourceResponse(BaseModel):
    id: int
    name: str
    value: float
    unit: str | None
    year: int
    month: int | None
    timestamp: str
    updated_at: str | None
