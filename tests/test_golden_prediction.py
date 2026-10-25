import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


PROJECT_ROOT = Path(
    __file__
).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT)
)

from src.api.app import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_golden_prediction(client):
    response = client.post(
        "/predict",
        json={
            "customer_id": "12346"
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["customer_id"] == "12346"

    assert result[
        "return_probability"
    ] == pytest.approx(
        0.09570853978074487,
        abs=1e-9
    )

    assert result[
        "at_risk_probability"
    ] == pytest.approx(
        0.9042914602192551,
        abs=1e-9
    )

    assert result[
        "threshold"
    ] == pytest.approx(
        0.51,
        abs=1e-12
    )

    assert result[
        "recommend_retention_offer"
    ] is True