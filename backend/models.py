from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    id: int
    full_name: str
    email: str
    role: str


@dataclass(frozen=True)
class EnvironmentalData:
    id: int
    region: str
    record_date: str
    rainfall_mm: float
    snowfall_cm: float
    source: str


@dataclass(frozen=True)
class Alert:
    id: int
    alert_type: str
    resource: str
    message: str
    severity: str
    status: str
    region: str


@dataclass(frozen=True)
class ResourceEntry:
    id: int
    name: str
    value: float
    unit: str | None
    year: int
    month: int | None
    timestamp: str
