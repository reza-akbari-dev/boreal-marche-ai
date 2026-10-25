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

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS api_requests (
                    id SERIAL PRIMARY KEY,
                    timestamp_utc TEXT NOT NULL,
                    method TEXT NOT NULL,
                    path TEXT NOT NULL,
                    status_code INTEGER NOT NULL,
                    latency_ms DOUBLE PRECISION NOT NULL
                )
                """
            )

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS recommendation_events (
                    id SERIAL PRIMARY KEY,
                    timestamp_utc TEXT NOT NULL,
                    basket_size INTEGER NOT NULL,
                    rule_fired BOOLEAN NOT NULL,
                    recommendation_count INTEGER NOT NULL
                )
                """
            )

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS prediction_outcomes (
                    id SERIAL PRIMARY KEY,
                    prediction_id INTEGER NOT NULL,
                    observed_at_utc TEXT NOT NULL,
                    actual_returned BOOLEAN NOT NULL
                )
                """
            )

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

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS api_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                method TEXT NOT NULL,
                path TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                latency_ms REAL NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS recommendation_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                basket_size INTEGER NOT NULL,
                rule_fired INTEGER NOT NULL,
                recommendation_count INTEGER NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS prediction_outcomes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prediction_id INTEGER NOT NULL,
                observed_at_utc TEXT NOT NULL,
                actual_returned INTEGER NOT NULL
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
    recommend_retention_offer: bool,
    features: dict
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
            recommend_retention_offer,
        "features": features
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
        "total_predictions":
            int(row[0]),
        "average_return_probability":
            float(row[1]),
        "average_at_risk_probability":
            float(row[2]),
        "retention_offer_rate":
            float(row[3])
    }


def log_api_request(
    method: str,
    path: str,
    status_code: int,
    latency_ms: float
):
    timestamp_utc = datetime.now(
        timezone.utc
    ).isoformat()

    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            connection.execute(
                """
                INSERT INTO api_requests (
                    timestamp_utc,
                    method,
                    path,
                    status_code,
                    latency_ms
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    timestamp_utc,
                    method,
                    path,
                    status_code,
                    latency_ms
                )
            )

            connection.commit()

        return

    with sqlite3.connect(
        DB_PATH
    ) as connection:

        connection.execute(
            """
            INSERT INTO api_requests (
                timestamp_utc,
                method,
                path,
                status_code,
                latency_ms
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                timestamp_utc,
                method,
                path,
                status_code,
                latency_ms
            )
        )

        connection.commit()


def get_request_summary():
    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            rows = connection.execute(
                """
                SELECT
                    status_code,
                    latency_ms
                FROM api_requests
                """
            ).fetchall()

    else:
        with sqlite3.connect(
            DB_PATH
        ) as connection:

            rows = connection.execute(
                """
                SELECT
                    status_code,
                    latency_ms
                FROM api_requests
                """
            ).fetchall()

    if not rows:
        return {
            "total_requests": 0,
            "average_latency_ms": 0.0,
            "p95_latency_ms": 0.0,
            "error_rate": 0.0
        }

    latencies = sorted(
        float(row[1])
        for row in rows
    )

    total_requests = len(
        rows
    )

    error_count = sum(
        1
        for row in rows
        if int(row[0]) >= 400
    )

    p95_index = int(
        0.95 * (
            total_requests - 1
        )
    )

    return {
        "total_requests":
            total_requests,
        "average_latency_ms":
            sum(latencies)
            / total_requests,
        "p95_latency_ms":
            latencies[p95_index],
        "error_rate":
            error_count
            / total_requests
    }

def log_recommendation_event(
    basket_size: int,
    rule_fired: bool,
    recommendation_count: int
):
    timestamp_utc = datetime.now(
        timezone.utc
    ).isoformat()

    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            connection.execute(
                """
                INSERT INTO recommendation_events (
                    timestamp_utc,
                    basket_size,
                    rule_fired,
                    recommendation_count
                )
                VALUES (%s, %s, %s, %s)
                """,
                (
                    timestamp_utc,
                    basket_size,
                    rule_fired,
                    recommendation_count
                )
            )

            connection.commit()

        return

    with sqlite3.connect(
        DB_PATH
    ) as connection:

        connection.execute(
            """
            INSERT INTO recommendation_events (
                timestamp_utc,
                basket_size,
                rule_fired,
                recommendation_count
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                timestamp_utc,
                basket_size,
                int(rule_fired),
                recommendation_count
            )
        )

        connection.commit()


def get_recommendation_summary():
    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            row = connection.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(
                        AVG(
                            CASE
                                WHEN rule_fired
                                THEN 1.0
                                ELSE 0.0
                            END
                        ),
                        0
                    ),
                    COALESCE(
                        AVG(recommendation_count),
                        0
                    )
                FROM recommendation_events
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
                        AVG(rule_fired),
                        0
                    ),
                    COALESCE(
                        AVG(recommendation_count),
                        0
                    )
                FROM recommendation_events
                """
            ).fetchone()

    return {
        "total_recommendation_requests":
            int(row[0]),
        "recommendation_rule_fire_rate":
            float(row[1]),
        "average_recommendation_count":
            float(row[2])
    }

def get_delayed_accuracy_summary():
    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            rows = connection.execute(
                """
                SELECT
                    p.return_probability,
                    p.threshold,
                    o.actual_returned
                FROM predictions p
                JOIN prediction_outcomes o
                    ON p.id = o.prediction_id
                """
            ).fetchall()

    else:
        with sqlite3.connect(
            DB_PATH
        ) as connection:

            rows = connection.execute(
                """
                SELECT
                    p.return_probability,
                    p.threshold,
                    o.actual_returned
                FROM predictions p
                JOIN prediction_outcomes o
                    ON p.id = o.prediction_id
                """
            ).fetchall()

    if not rows:
        return {
            "observed_outcomes": 0,
            "delayed_accuracy": None
        }

    correct = 0

    for row in rows:
        return_probability = float(
            row[0]
        )

        threshold = float(
            row[1]
        )

        actual_returned = bool(
            row[2]
        )

        predicted_returned = (
            return_probability > threshold
        )

        if predicted_returned == actual_returned:
            correct += 1

    return {
        "observed_outcomes":
            len(rows),
        "delayed_accuracy":
            correct / len(rows)
    }