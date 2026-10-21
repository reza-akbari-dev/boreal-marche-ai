import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import psycopg


DB_PATH = Path(
    "data/logs/predictions.db"
)

DATABASE_URL = os.getenv(
    "DATABASE_URL"
)


def init_prediction_db():
    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS predictions (
                    id SERIAL PRIMARY KEY,
                    timestamp_utc TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    return_probability DOUBLE PRECISION NOT NULL,
                    at_risk_probability DOUBLE PRECISION NOT NULL,
                    threshold DOUBLE PRECISION NOT NULL,
                    recommend_retention_offer BOOLEAN NOT NULL,
                    event_json JSONB
                )
                """
            )

            # Existing databases may not have this column yet.
            connection.execute(
                """
                ALTER TABLE predictions
                ADD COLUMN IF NOT EXISTS
                event_json JSONB
                """
            )

            connection.commit()

        return

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with sqlite3.connect(
        DB_PATH
    ) as connection:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                customer_id TEXT NOT NULL,
                return_probability REAL NOT NULL,
                at_risk_probability REAL NOT NULL,
                threshold REAL NOT NULL,
                recommend_retention_offer INTEGER NOT NULL,
                event_json TEXT
            )
            """
        )

        columns = connection.execute(
            """
            PRAGMA table_info(predictions)
            """
        ).fetchall()

        column_names = {
            column[1]
            for column in columns
        }

        if "event_json" not in column_names:
            connection.execute(
                """
                ALTER TABLE predictions
                ADD COLUMN event_json TEXT
                """
            )

        connection.commit()


def log_prediction(
    customer_id: str,
    return_probability: float,
    at_risk_probability: float,
    threshold: float,
    recommend_retention_offer: bool
):
    timestamp_utc = datetime.now(
        timezone.utc
    ).isoformat()

    event = {
        "event_type": "retention_prediction",
        "timestamp_utc": timestamp_utc,
        "customer_id": customer_id,
        "return_probability": return_probability,
        "at_risk_probability": at_risk_probability,
        "threshold": threshold,
        "recommend_retention_offer":
            recommend_retention_offer
    }

    event_json = json.dumps(
        event
    )

    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            connection.execute(
                """
                INSERT INTO predictions (
                    timestamp_utc,
                    customer_id,
                    return_probability,
                    at_risk_probability,
                    threshold,
                    recommend_retention_offer,
                    event_json
                )
                VALUES (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s::jsonb
                )
                """,
                (
                    timestamp_utc,
                    customer_id,
                    return_probability,
                    at_risk_probability,
                    threshold,
                    recommend_retention_offer,
                    event_json
                )
            )

            connection.commit()

        return

    with sqlite3.connect(
        DB_PATH
    ) as connection:

        connection.execute(
            """
            INSERT INTO predictions (
                timestamp_utc,
                customer_id,
                return_probability,
                at_risk_probability,
                threshold,
                recommend_retention_offer,
                event_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp_utc,
                customer_id,
                return_probability,
                at_risk_probability,
                threshold,
                int(
                    recommend_retention_offer
                ),
                event_json
            )
        )

        connection.commit()

def get_prediction_summary():
    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            row = connection.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(
                        AVG(return_probability),
                        0
                    ),
                    COALESCE(
                        AVG(at_risk_probability),
                        0
                    ),
                    COALESCE(
                        AVG(
                            CASE
                                WHEN recommend_retention_offer
                                THEN 1.0
                                ELSE 0.0
                            END
                        ),
                        0
                    )
                FROM predictions
                """
            ).fetchone()

    else:
        with sqlite3.connect(
            DB_PATH
        ) as connection:

            row = connection.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(
                        AVG(return_probability),
                        0
                    ),
                    COALESCE(
                        AVG(at_risk_probability),
                        0
                    ),
                    COALESCE(
                        AVG(recommend_retention_offer),
                        0
                    )
                FROM predictions
                """
            ).fetchone()

    return {
        "total_predictions": int(row[0]),
        "average_return_probability":
            float(row[1]),
        "average_at_risk_probability":
            float(row[2]),
        "retention_offer_rate":
            float(row[3])
    }