import httpx

from pydantic import BaseModel
from typing import List, Literal


API_BASE_URL = (
    "http://127.0.0.1:8000"
)


class RecommendationItem(
    BaseModel
):
    product_code: str
    product_name: str
    confidence: float
    lift: float
    support: float
    score: float
    because_of: List[str]


class RecommendationToolResponse(
    BaseModel
):
    status: Literal[
        "found",
        "empty_basket",
        "no_match",
        "error"
    ]

    strategy: str

    basket_codes: List[str]

    recommendations: List[
        RecommendationItem
    ]

    message: str


def recommendations_tool(
    basket_codes: List[str],
    top_k: int = 5
) -> RecommendationToolResponse:

    url = (
        f"{API_BASE_URL}"
        "/recommendations"
    )

    payload = {
        "basket_codes": [
            str(code)
            for code
            in basket_codes
        ],

        "top_k":
            top_k
    }

    try:
        response = httpx.post(
            url,
            json=payload,
            timeout=10.0
        )

    except httpx.RequestError:

        return (
            RecommendationToolResponse(
                status="error",
                strategy=
                    "api_unavailable",
                basket_codes=
                    payload[
                        "basket_codes"
                    ],
                recommendations=[],
                message=(
                    "The recommendation "
                    "API is unavailable."
                )
            )
        )

    if response.status_code != 200:

        return (
            RecommendationToolResponse(
                status="error",
                strategy=
                    "api_error",
                basket_codes=
                    payload[
                        "basket_codes"
                    ],
                recommendations=[],
                message=(
                    "The recommendation "
                    "API returned an error."
                )
            )
        )

    data = response.json()

    strategy = data[
        "strategy"
    ]

    if strategy == "empty_basket":

        status = "empty_basket"

        message = (
            "The basket is empty, so "
            "no rule-based recommendation "
            "can be produced."
        )

    elif (
        strategy
        == "no_matching_rule"
    ):

        status = "no_match"

        message = (
            "No association rule matched "
            "this basket."
        )

    else:

        status = "found"

        message = (
            "Recommendations were "
            "retrieved from the "
            "Boréal Marché API."
        )

    recommendations = [
        RecommendationItem(
            **item
        )
        for item
        in data[
            "recommendations"
        ]
    ]

    return (
        RecommendationToolResponse(
            status=status,
            strategy=strategy,
            basket_codes=data[
                "basket_codes"
            ],
            recommendations=
                recommendations,
            message=message
        )
    )


if __name__ == "__main__":

    test_baskets = [
        ["22698"],
        [],
        ["DOES_NOT_EXIST"]
    ]

    for basket in test_baskets:

        print(
            "\n=============================="
        )

        print(
            "BASKET:",
            basket
        )

        result = (
            recommendations_tool(
                basket_codes=basket,
                top_k=5
            )
        )

        print(
            result.model_dump_json(
                indent=2
            )
        )