from __future__ import annotations

from backend.database import get_connection, utc_now_iso


def row_to_dict(row) -> dict:
    return dict(row) if row is not None else {}


def clean_resource_name(name: str) -> str:
    return " ".join(name.strip().split())


def clean_unit(unit: str | None) -> str | None:
    if unit is None:
        return None
    cleaned = unit.strip()
    return cleaned or None


def period_label(entry: dict) -> str:
    year = entry["year"]
    month = entry.get("month")
    if month is None:
        return str(year)
    return f"{year}-{int(month):02d}"


def calculate_change(current_value: float, previous_value: float | None) -> dict:
    if previous_value is None:
        return {
            "change_amount": None,
            "change_percent": None,
            "direction": "new",
        }

    change_amount = round(current_value - previous_value, 2)
    if previous_value == 0:
        change_percent = 0.0 if current_value == 0 else 100.0
    else:
        change_percent = round((change_amount / previous_value) * 100, 1)

    if change_amount > 0:
        direction = "increase"
    elif change_amount < 0:
        direction = "decrease"
    else:
        direction = "stable"

    return {
        "change_amount": change_amount,
        "change_percent": change_percent,
        "direction": direction,
    }


def add_resource_entry(payload: dict) -> dict:
    name = clean_resource_name(payload["name"])
    unit = clean_unit(payload.get("unit"))

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO resource_entries
                (name, value, unit, year, month, timestamp, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, NULL)
            """,
            (
                name,
                float(payload["value"]),
                unit,
                int(payload["year"]),
                payload.get("month"),
                utc_now_iso(),
            ),
        )
        resource_id = int(cursor.lastrowid)
        row = connection.execute(
            "SELECT * FROM resource_entries WHERE id = ?",
            (resource_id,),
        ).fetchone()

    return row_to_dict(row)


def list_resource_entries(name: str | None = None, year: int | None = None) -> list[dict]:
    query = "SELECT * FROM resource_entries WHERE 1 = 1"
    params: list[object] = []

    if name:
        query += " AND lower(name) = lower(?)"
        params.append(clean_resource_name(name))

    if year is not None:
        query += " AND year = ?"
        params.append(year)

    query += " ORDER BY lower(name), year, COALESCE(month, 0), timestamp, id"

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    return [row_to_dict(row) for row in rows]


def list_resource_names() -> list[str]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT name
            FROM resource_entries
            GROUP BY lower(name)
            ORDER BY lower(name)
            """
        ).fetchall()

    return [row["name"] for row in rows]


def get_resource_entry(resource_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM resource_entries WHERE id = ?",
            (resource_id,),
        ).fetchone()
    return row_to_dict(row) if row else None


def update_resource_entry(resource_id: int, payload: dict) -> dict | None:
    existing = get_resource_entry(resource_id)
    if existing is None:
        return None

    allowed_fields = {"name", "value", "unit", "year", "month"}
    updates = {key: value for key, value in payload.items() if key in allowed_fields}

    if not updates:
        return existing

    if "name" in updates and updates["name"] is not None:
        updates["name"] = clean_resource_name(str(updates["name"]))
    if "unit" in updates:
        updates["unit"] = clean_unit(updates["unit"])
    if "value" in updates and updates["value"] is not None:
        updates["value"] = float(updates["value"])
    if "year" in updates and updates["year"] is not None:
        updates["year"] = int(updates["year"])
    if "month" in updates and updates["month"] is not None:
        updates["month"] = int(updates["month"])

    assignments = [f"{field} = ?" for field in updates]
    values = list(updates.values())
    assignments.append("updated_at = ?")
    values.append(utc_now_iso())
    values.append(resource_id)

    with get_connection() as connection:
        connection.execute(
            f"""
            UPDATE resource_entries
            SET {", ".join(assignments)}
            WHERE id = ?
            """,
            values,
        )
        row = connection.execute(
            "SELECT * FROM resource_entries WHERE id = ?",
            (resource_id,),
        ).fetchone()

    return row_to_dict(row)


def delete_resource_entry(resource_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM resource_entries WHERE id = ?",
            (resource_id,),
        )
    return cursor.rowcount > 0


def build_history(entries: list[dict]) -> list[dict]:
    history: list[dict] = []
    previous_value: float | None = None

    for entry in entries:
        value = float(entry["value"])
        change = calculate_change(value, previous_value)
        enriched = {
            **entry,
            "period": period_label(entry),
            "previous_value": previous_value,
            **change,
        }
        history.append(enriched)
        previous_value = value

    return history


def get_resource_history(name: str) -> dict:
    entries = list_resource_entries(name=name)
    history = build_history(entries)

    summary = {
        "name": clean_resource_name(name),
        "unit": None,
        "latest_value": None,
        "latest_period": None,
        "previous_value": None,
        "change_amount": None,
        "change_percent": None,
        "direction": "new",
    }

    if history:
        latest = history[-1]
        summary = {
            "name": latest["name"],
            "unit": latest["unit"],
            "latest_value": latest["value"],
            "latest_period": latest["period"],
            "previous_value": latest["previous_value"],
            "change_amount": latest["change_amount"],
            "change_percent": latest["change_percent"],
            "direction": latest["direction"],
        }

    trend_data = [
        {
            "period": entry["period"],
            "value": entry["value"],
            "change_percent": entry["change_percent"],
            "direction": entry["direction"],
        }
        for entry in history
    ]

    return {
        "name": summary["name"],
        "summary": summary,
        "history": history,
        "trend_data": trend_data,
    }


def get_resource_trend_summary() -> list[dict]:
    summaries = []
    for name in list_resource_names():
        summaries.append(get_resource_history(name)["summary"])
    return summaries


def get_resources_payload(name: str | None = None, year: int | None = None) -> dict:
    entries = list_resource_entries(name=name, year=year)
    return {
        "entries": entries,
        "resource_names": list_resource_names(),
        "trend_summary": get_resource_trend_summary(),
    }
