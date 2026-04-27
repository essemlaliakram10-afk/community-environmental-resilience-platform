from __future__ import annotations

from datetime import date

from backend.database import get_connection, utc_now_iso
from backend.services import data_analyzer, resource_monitor


def resource_to_alert_type(resource: str) -> str:
    return resource.lower().replace(" ", "_")


def create_alert(
    *,
    alert_type: str,
    resource: str,
    message: str,
    severity: str,
    region: str,
    environmental_data_id: int | None,
) -> dict:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO alerts
                (
                    alert_type,
                    resource,
                    message,
                    severity,
                    status,
                    region,
                    environmental_data_id,
                    created_at
                )
            VALUES (?, ?, ?, ?, 'Active', ?, ?, ?)
            """,
            (
                alert_type,
                resource,
                message,
                severity,
                region,
                environmental_data_id,
                utc_now_iso(),
            ),
        )
        alert_id = int(cursor.lastrowid)
        row = connection.execute(
            "SELECT * FROM alerts WHERE id = ?",
            (alert_id,),
        ).fetchone()

    return dict(row)


def alert_exists(environmental_data_id: int, resource: str) -> bool:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id
            FROM alerts
            WHERE environmental_data_id = ?
              AND resource = ?
              AND status = 'Active'
            LIMIT 1
            """,
            (environmental_data_id, resource),
        ).fetchone()
    return row is not None


def generate_alerts_for_record(record_id: int) -> list[dict]:
    record = data_analyzer.get_environmental_record(record_id)
    if record is None:
        return []

    record_date = date.fromisoformat(record["record_date"])
    comparison = data_analyzer.compare_period(
        region=record["region"],
        month=record_date.month,
        year=record_date.year,
    )
    risks = resource_monitor.evaluate_resource_stress(comparison)

    created_alerts: list[dict] = []
    for risk in risks:
        if risk["severity"] not in {"Medium", "High"}:
            continue
        if alert_exists(record_id, risk["resource"]):
            continue

        message = (
            f"{risk['resource']} risk detected for "
            f"{comparison['month_name']} {comparison['year']}. {risk['reason']}"
        )
        created_alerts.append(
            create_alert(
                alert_type=resource_to_alert_type(risk["resource"]),
                resource=risk["resource"],
                message=message,
                severity=risk["severity"],
                region=record["region"],
                environmental_data_id=record_id,
            )
        )

    return created_alerts


def seed_alerts_for_recent_data() -> int:
    with get_connection() as connection:
        existing_count = connection.execute(
            "SELECT COUNT(*) AS count FROM alerts"
        ).fetchone()["count"]

        if existing_count > 0:
            return 0

        rows = connection.execute(
            """
            SELECT id
            FROM environmental_data
            WHERE region = 'Ifrane'
              AND record_date LIKE '2026-%'
            ORDER BY record_date
            """
        ).fetchall()

    total_created = 0
    for row in rows:
        total_created += len(generate_alerts_for_record(int(row["id"])))
    return total_created


def list_alerts(
    region: str = "Ifrane",
    status: str | None = None,
    limit: int = 100,
) -> list[dict]:
    query = "SELECT * FROM alerts WHERE region = ?"
    params: list[object] = [region]

    if status:
        query += " AND status = ?"
        params.append(status)

    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    return [dict(row) for row in rows]


def resolve_alert(alert_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM alerts WHERE id = ?",
            (alert_id,),
        ).fetchone()

        if row is None:
            return None

        connection.execute(
            """
            UPDATE alerts
            SET status = 'Resolved',
                resolved_at = ?
            WHERE id = ?
            """,
            (utc_now_iso(), alert_id),
        )

        resolved = connection.execute(
            "SELECT * FROM alerts WHERE id = ?",
            (alert_id,),
        ).fetchone()

    return dict(resolved)
