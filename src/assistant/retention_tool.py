import httpx

from pydantic import BaseModel
from typing import Literal


API_BASE_URL = (
    "http://127.0.0.1:8000"
)


class RetentionScoreResponse(
    BaseModel
):
    status: Literal[
        "found",
        "not_found",
        "error"
    ]

    customer_id: str

    return_probability: (
        float | None
    ) = None

    at_risk_probability: (
        float | None
    ) = None

    threshold: (
        float | None
    ) = None

    recommend_retention_offer: (
        bool | None
    ) = None

    message: str


def retention_score_tool(
    customer_id: str
) -> RetentionScoreResponse:

    customer_id = str(
        customer_id
    ).strip()

    url = (
        f"{API_BASE_URL}"
        f"/retention/"
        f"{customer_id}"
    )

    try:
        response = httpx.get(
            url,
            timeout=10.0
        )

    except httpx.RequestError:

        return RetentionScoreResponse(
            status="error",
            customer_id=customer_id,
            message=(
                "The retention API "
                "is unavailable."
            )
        )

    if response.status_code == 404:

        return RetentionScoreResponse(
            status="not_found",
            customer_id=customer_id,
            message=(
                "Customer was not found."
            )
        )

    if response.status_code != 200:

        return RetentionScoreResponse(
            status="error",
            customer_id=customer_id,
            message=(
                "The retention API "
                "returned an error."
            )
        )

    data = response.json()

    return RetentionScoreResponse(
        status="found",

        customer_id=data[
            "customer_id"
        ],

        return_probability=data[
            "return_probability"
        ],

        at_risk_probability=data[
            "at_risk_probability"
        ],

        threshold=data[
            "threshold"
        ],

        recommend_retention_offer=data[
            "recommend_retention_offer"
        ],

        message=(
            "Retention score retrieved "
            "from the Boréal Marché API."
        )
    )


if __name__ == "__main__":

    for customer_id in [
        "12346",
        "999999999"
    ]:

        print(
            "\n=============================="
        )

        print(
            "CUSTOMER:",
            customer_id
        )

        result = (
            retention_score_tool(
                customer_id
            )
        )

        print(
            result.model_dump_json(
                indent=2
            )
        )