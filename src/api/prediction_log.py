import sqlite3
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(
    "data/logs/predictions.db"
)


def init_prediction_db():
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
                recommend_retention_offer INTEGER NOT NULL
            )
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
                recommend_retention_offer
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp_utc,
                customer_id,
                return_probability,
                at_risk_probability,
                threshold,
                int(
                    recommend_retention_offer
                )
            )
        )

        connection.commit()