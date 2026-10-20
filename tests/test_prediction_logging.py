import sqlite3

from fastapi.testclient import TestClient

from src.api.app import app
from src.api.prediction_log import DB_PATH


def get_prediction_count():
    with sqlite3.connect(
        DB_PATH
    ) as connection:

        return connection.execute(
            """
            SELECT COUNT(*)
            FROM predictions
            """
        ).fetchone()[0]


def test_prediction_is_logged():
    with TestClient(app) as client:

        before = get_prediction_count()

        response = client.post(
            "/predict",
            json={
                "customer_id": "12346"
            }
        )

        after = get_prediction_count()

    assert response.status_code == 200
    assert after == before + 1