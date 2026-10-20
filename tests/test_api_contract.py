from fastapi.testclient import TestClient

from src.api.app import app


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok"
    }


def test_ready_endpoint():
    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "ready"

    assert body["checks"][
        "retention_model"
    ] is True

    assert body["checks"][
        "customer_features"
    ] is True

    assert body["checks"][
        "recommendation_rules"
    ] is True


def test_version_endpoint():
    with TestClient(app) as client:
        response = client.get("/version")

    assert response.status_code == 200

    body = response.json()

    assert body["version"] == "1.0"


def test_predict_contract():
    with TestClient(app) as client:
        response = client.post(
            "/predict",
            json={
                "customer_id": "12346"
            }
        )

    assert response.status_code == 200

    body = response.json()

    assert body["customer_id"] == "12346"
    assert "return_probability" in body
    assert "at_risk_probability" in body
    assert "threshold" in body
    assert "recommend_retention_offer" in body


def test_predict_rejects_extra_fields():
    with TestClient(app) as client:
        response = client.post(
            "/predict",
            json={
                "customer_id": "12346",
                "unexpected_field": "not allowed"
            }
        )

    assert response.status_code == 422