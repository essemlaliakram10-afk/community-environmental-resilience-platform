from __future__ import annotations

from datetime import date

import pandas as pd

from backend.database import get_connection, utc_now_iso


MONTH_NAMES = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}


def row_to_dict(row) -> dict:
    return dict(row) if row is not None else {}


def store_environmental_record(data: dict) -> int:
    record_date = data["record_date"]
    if isinstance(record_date, date):
        record_date = record_date.isoformat()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO environmental_data
                (region, record_date, rainfall_mm, snowfall_cm, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                data["region"],
                record_date,
                float(data["rainfall_mm"]),
                float(data["snowfall_cm"]),
                data.get("source", "manual"),
                utc_now_iso(),
            ),
        )
        return int(cursor.lastrowid)


def get_environmental_record(record_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM environmental_data WHERE id = ?",
            (record_id,),
        ).fetchone()
    return row_to_dict(row) if row else None


def list_environmental_data(
    region: str = "Ifrane",
    year: int | None = None,
    limit: int = 100,
) -> list[dict]:
    query = "SELECT * FROM environmental_data WHERE region = ?"
    params: list[object] = [region]

    if year is not None:
        query += " AND record_date LIKE ?"
        params.append(f"{year:04d}-%")

    query += " ORDER BY record_date DESC LIMIT ?"
    params.append(limit)

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    return [row_to_dict(row) for row in rows]


def get_latest_period(region: str = "Ifrane") -> tuple[int, int] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT record_date
            FROM environmental_data
            WHERE region = ?
            ORDER BY record_date DESC
            LIMIT 1
            """,
            (region,),
        ).fetchone()

    if row is None:
        return None

    latest_date = date.fromisoformat(row["record_date"])
    return latest_date.month, latest_date.year


def _load_dataframe(region: str) -> pd.DataFrame:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, region, record_date, rainfall_mm, snowfall_cm, source, created_at
            FROM environmental_data
            WHERE region = ?
            ORDER BY record_date
            """,
            (region,),
        ).fetchall()

    records = [row_to_dict(row) for row in rows]
    columns = [
        "id",
        "region",
        "record_date",
        "rainfall_mm",
        "snowfall_cm",
        "source",
        "created_at",
    ]

    if not records:
        return pd.DataFrame(columns=columns + ["year", "month"])

    dataframe = pd.DataFrame(records, columns=columns)
    dataframe["record_date"] = pd.to_datetime(dataframe["record_date"])
    dataframe["year"] = dataframe["record_date"].dt.year
    dataframe["month"] = dataframe["record_date"].dt.month
    return dataframe


def percentage_change(current_value: float, historical_average: float) -> float:
    if historical_average == 0:
        return 0.0
    return round(((current_value - historical_average) / historical_average) * 100, 1)


def describe_status(rainfall_percent: float, snowfall_percent: float) -> str:
    if rainfall_percent <= -50:
        return "Critical rainfall deficit"
    if rainfall_percent <= -30:
        return "Below normal rainfall"
    if snowfall_percent <= -40:
        return "Below normal snowfall"
    if rainfall_percent >= 25 or snowfall_percent >= 35:
        return "Above normal conditions"
    return "Normal conditions"


def describe_trend(percent: float) -> str:
    if percent <= -10:
        return "decreasing"
    if percent >= 10:
        return "increasing"
    return "stable"


def compare_period(
    region: str = "Ifrane",
    month: int | None = None,
    year: int | None = None,
) -> dict:
    latest_period = get_latest_period(region)
    if latest_period is None:
        return {
            "region": region,
            "month": None,
            "month_name": None,
            "year": None,
            "current_rainfall": 0.0,
            "historical_avg_rainfall": 0.0,
            "rainfall_difference": 0.0,
            "rainfall_change_percent": 0.0,
            "current_snowfall": 0.0,
            "historical_avg_snowfall": 0.0,
            "snowfall_difference": 0.0,
            "snowfall_change_percent": 0.0,
            "historical_years_used": 0,
            "status": "No data available",
        }

    if month is None:
        month = latest_period[0]
    if year is None:
        year = latest_period[1]

    dataframe = _load_dataframe(region)
    current_rows = dataframe[
        (dataframe["year"] == year) & (dataframe["month"] == month)
    ]
    historical_rows = dataframe[
        (dataframe["year"] < year) & (dataframe["month"] == month)
    ]

    current_rainfall = round(float(current_rows["rainfall_mm"].sum()), 2)
    current_snowfall = round(float(current_rows["snowfall_cm"].sum()), 2)

    if historical_rows.empty:
        historical_avg_rainfall = 0.0
        historical_avg_snowfall = 0.0
        historical_years_used = 0
    else:
        yearly_totals = historical_rows.groupby("year", as_index=False).agg(
            {"rainfall_mm": "sum", "snowfall_cm": "sum"}
        )
        historical_avg_rainfall = round(float(yearly_totals["rainfall_mm"].mean()), 2)
        historical_avg_snowfall = round(float(yearly_totals["snowfall_cm"].mean()), 2)
        historical_years_used = int(yearly_totals["year"].nunique())

    rainfall_difference = round(current_rainfall - historical_avg_rainfall, 2)
    snowfall_difference = round(current_snowfall - historical_avg_snowfall, 2)
    rainfall_percent = percentage_change(current_rainfall, historical_avg_rainfall)
    snowfall_percent = percentage_change(current_snowfall, historical_avg_snowfall)

    return {
        "region": region,
        "month": month,
        "month_name": MONTH_NAMES.get(month, str(month)),
        "year": year,
        "current_rainfall": current_rainfall,
        "historical_avg_rainfall": historical_avg_rainfall,
        "rainfall_difference": rainfall_difference,
        "rainfall_change_percent": rainfall_percent,
        "current_snowfall": current_snowfall,
        "historical_avg_snowfall": historical_avg_snowfall,
        "snowfall_difference": snowfall_difference,
        "snowfall_change_percent": snowfall_percent,
        "historical_years_used": historical_years_used,
        "status": describe_status(rainfall_percent, snowfall_percent),
    }


def get_dashboard_summary(region: str = "Ifrane") -> dict:
    latest_period = get_latest_period(region)
    comparison = compare_period(region)
    recent_data = list_environmental_data(region=region, limit=6)

    with get_connection() as connection:
        active_alert_count = connection.execute(
            """
            SELECT COUNT(*) AS count
            FROM alerts
            WHERE region = ? AND status = 'Active'
            """,
            (region,),
        ).fetchone()["count"]

        recent_alerts = connection.execute(
            """
            SELECT *
            FROM alerts
            WHERE region = ?
            ORDER BY created_at DESC
            LIMIT 5
            """,
            (region,),
        ).fetchall()

    insight = "Environmental conditions are close to historical averages."
    if comparison["rainfall_change_percent"] <= -30:
        insight = "Rainfall is significantly below the historical average."
    elif comparison["snowfall_change_percent"] <= -30:
        insight = "Snowfall is below the historical average."
    elif comparison["rainfall_change_percent"] >= 20:
        insight = "Rainfall is above the historical average."

    period_label = "No data"
    if latest_period is not None:
        period_label = f"{comparison['month_name']} {comparison['year']}"

    return {
        "region": region,
        "current_period": period_label,
        "current_rainfall": comparison["current_rainfall"],
        "historical_avg_rainfall": comparison["historical_avg_rainfall"],
        "rainfall_trend": describe_trend(comparison["rainfall_change_percent"]),
        "current_snowfall": comparison["current_snowfall"],
        "historical_avg_snowfall": comparison["historical_avg_snowfall"],
        "snowfall_trend": describe_trend(comparison["snowfall_change_percent"]),
        "active_alerts": int(active_alert_count),
        "summary_insights": [
            insight,
            f"Rainfall change: {comparison['rainfall_change_percent']}%",
            f"Snowfall change: {comparison['snowfall_change_percent']}%",
        ],
        "recent_data": recent_data,
        "recent_alerts": [row_to_dict(row) for row in recent_alerts],
    }
