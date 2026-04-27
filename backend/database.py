from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

from backend.security import hash_password


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "resilience.db"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database() -> None:
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS environmental_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                region TEXT NOT NULL,
                record_date TEXT NOT NULL,
                rainfall_mm REAL NOT NULL CHECK (rainfall_mm >= 0),
                snowfall_cm REAL NOT NULL CHECK (snowfall_cm >= 0),
                source TEXT NOT NULL DEFAULT 'manual',
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_environmental_region_date
                ON environmental_data(region, record_date);

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                resource TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL CHECK (severity IN ('Low', 'Medium', 'High')),
                status TEXT NOT NULL CHECK (status IN ('Active', 'Resolved')),
                region TEXT NOT NULL,
                environmental_data_id INTEGER,
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                FOREIGN KEY (environmental_data_id)
                    REFERENCES environmental_data(id)
                    ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_alerts_region_status
                ON alerts(region, status);

            CREATE TABLE IF NOT EXISTS resource_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                value REAL NOT NULL CHECK (value >= 0),
                unit TEXT,
                year INTEGER NOT NULL CHECK (year >= 1900),
                month INTEGER CHECK (month IS NULL OR (month >= 1 AND month <= 12)),
                timestamp TEXT NOT NULL,
                updated_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_resource_entries_name_period
                ON resource_entries(name, year, month);
            """
        )

    seed_default_user()
    seed_mock_environmental_data()
    seed_resource_entries()


def seed_default_user() -> None:
    with get_connection() as connection:
        existing = connection.execute(
            "SELECT id FROM users WHERE email = ?",
            ("admin@ifrane.ma",),
        ).fetchone()

        if existing:
            return

        connection.execute(
            """
            INSERT INTO users (full_name, email, password_hash, role, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "Ifrane Administrator",
                "admin@ifrane.ma",
                hash_password("admin123"),
                "admin",
                utc_now_iso(),
            ),
        )


def seed_mock_environmental_data() -> None:
    with get_connection() as connection:
        existing_count = connection.execute(
            "SELECT COUNT(*) AS count FROM environmental_data"
        ).fetchone()["count"]

        if existing_count > 0:
            return

        monthly_baselines = {
            1: (78.0, 36.0),
            2: (72.0, 30.0),
            3: (65.0, 18.0),
            4: (55.0, 5.0),
            5: (42.0, 0.0),
            6: (18.0, 0.0),
            7: (7.0, 0.0),
            8: (9.0, 0.0),
            9: (25.0, 0.0),
            10: (47.0, 0.0),
            11: (66.0, 10.0),
            12: (82.0, 25.0),
        }

        random.seed(42)
        rows = []

        for year in range(2016, 2026):
            for month, (rain_base, snow_base) in monthly_baselines.items():
                year_factor = 1 + random.uniform(-0.18, 0.16)
                month_noise = random.uniform(-4.0, 4.0)
                rain = max(0.0, rain_base * year_factor + month_noise)

                snow_factor = 1 + random.uniform(-0.22, 0.2)
                snow_noise = random.uniform(-2.0, 2.0)
                snow = max(0.0, snow_base * snow_factor + snow_noise)

                rows.append(
                    (
                        "Ifrane",
                        date(year, month, 15).isoformat(),
                        round(rain, 1),
                        round(snow, 1),
                        "mock_api",
                        utc_now_iso(),
                    )
                )

        # Current year records are intentionally dry to make the proactive alerts visible.
        current_year_rows = [
            ("Ifrane", "2026-01-15", 34.0, 14.0, "mock_api", utc_now_iso()),
            ("Ifrane", "2026-02-15", 30.5, 9.5, "mock_api", utc_now_iso()),
            ("Ifrane", "2026-03-15", 22.0, 3.0, "mock_api", utc_now_iso()),
            ("Ifrane", "2026-04-15", 24.0, 0.0, "mock_api", utc_now_iso()),
        ]
        rows.extend(current_year_rows)

        connection.executemany(
            """
            INSERT INTO environmental_data
                (region, record_date, rainfall_mm, snowfall_cm, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def seed_resource_entries() -> None:
    with get_connection() as connection:
        existing_count = connection.execute(
            "SELECT COUNT(*) AS count FROM resource_entries"
        ).fetchone()["count"]

        if existing_count > 0:
            return

        rows = [
            ("Water Reserve", 120.0, "million m3", 2023, None, utc_now_iso(), None),
            ("Water Reserve", 112.0, "million m3", 2024, None, utc_now_iso(), None),
            ("Water Reserve", 95.0, "million m3", 2025, None, utc_now_iso(), None),
            ("Water Reserve", 81.0, "million m3", 2026, None, utc_now_iso(), None),
            ("Forest Wood", 42.0, "thousand tons", 2023, None, utc_now_iso(), None),
            ("Forest Wood", 39.5, "thousand tons", 2024, None, utc_now_iso(), None),
            ("Forest Wood", 36.0, "thousand tons", 2025, None, utc_now_iso(), None),
            ("Forest Wood", 34.0, "thousand tons", 2026, None, utc_now_iso(), None),
            ("Animal Feed", 64.0, "tons", 2023, None, utc_now_iso(), None),
            ("Animal Feed", 58.0, "tons", 2024, None, utc_now_iso(), None),
            ("Animal Feed", 49.0, "tons", 2025, None, utc_now_iso(), None),
            ("Animal Feed", 44.0, "tons", 2026, None, utc_now_iso(), None),
        ]

        connection.executemany(
            """
            INSERT INTO resource_entries
                (name, value, unit, year, month, timestamp, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
