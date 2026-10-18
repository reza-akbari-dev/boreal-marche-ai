from pathlib import Path
from typing import List

import json
import joblib
import pandas as pd

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import json
import sys
import joblib
import pandas as pd

from pathlib import Path
from typing import List, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

ASSISTANT_PATH = Path(
    "src/assistant"
).resolve()

sys.path.insert(
    0,
    str(ASSISTANT_PATH)
)

from provider_factory import get_provider
from provider_base import AssistantCitation
# ---------------------------------------------------------
# PATHS
# ---------------------------------------------------------

MODEL_PATH = Path(
    "models/retention_model.joblib"
)

MODEL_METADATA_PATH = Path(
    "models/retention_model_metadata.json"
)

FEATURES_PATH = Path(
    "data/gold/customer_features_temporal.parquet"
)

RULES_PATH = Path(
    "data/gold/recommendations/association_rules.json"
)


# ---------------------------------------------------------
# API
# ---------------------------------------------------------

app = FastAPI(
    title="Boréal Marché API",
    version="1.0"
)


# ---------------------------------------------------------
# LOAD RETENTION MODEL
# ---------------------------------------------------------

retention_model = joblib.load(
    MODEL_PATH
)

with open(
    MODEL_METADATA_PATH,
    "r",
    encoding="utf-8"
) as file:
    model_metadata = json.load(file)


MODEL_FEATURES = model_metadata[
    "features"
]

RETENTION_THRESHOLD = float(
    model_metadata[
        "business_threshold"
    ]
)


customer_features = pd.read_parquet(
    FEATURES_PATH
)


# Keep only the most recent feature snapshot
# available for each customer.
customer_features = (
    customer_features
    .sort_values(
        "cutoff_date"
    )
    .groupby(
        "Customer ID",
        as_index=False
    )
    .tail(1)
)


# ---------------------------------------------------------
# LOAD RECOMMENDATION RULES
# ---------------------------------------------------------

with open(
    RULES_PATH,
    "r",
    encoding="utf-8"
) as file:
    recommendation_rules = json.load(
        file
    )


# ---------------------------------------------------------
# PYDANTIC REQUEST / RESPONSE MODELS
# ---------------------------------------------------------

class RetentionResponse(BaseModel):
    customer_id: str
    return_probability: float
    at_risk_probability: float
    threshold: float
    recommend_retention_offer: bool


class RecommendationRequest(BaseModel):
    basket_codes: List[str]
    top_k: int = 5


class RecommendationItem(BaseModel):
    product_code: str
    product_name: str
    confidence: float
    lift: float
    support: float
    score: float
    because_of: List[str]


class RecommendationResponse(BaseModel):
    strategy: str
    basket_codes: List[str]
    recommendations: List[
        RecommendationItem
    ]

class ChatRequest(BaseModel):
    question: str
    provider: Literal[
        "rule",
        "openai",
        "ollama"
    ] = "rule"


class ChatResponse(BaseModel):
    provider: str
    language: str
    tool_used: str | None = None
    answer: str
    citations: List[
        AssistantCitation
    ]
    refused: bool

# ---------------------------------------------------------
# RETENTION ENDPOINT
# ---------------------------------------------------------

@app.get(
    "/retention/{customer_id}",
    response_model=RetentionResponse
)
def retention_score(
    customer_id: str
):

    customer_id = str(
        customer_id
    ).strip()

    matches = customer_features[
        customer_features[
            "Customer ID"
        ]
        .astype(str)
        .str.replace(
            ".0",
            "",
            regex=False
        )
        == customer_id
    ]

    if matches.empty:
        raise HTTPException(
            status_code=404,
            detail=(
                "Customer not found."
            )
        )

    row = matches.iloc[
        [-1]
    ]

    model_input = row[
        MODEL_FEATURES
    ]

    return_probability = float(
        retention_model
        .predict_proba(
            model_input
        )[0, 1]
    )

    at_risk_probability = (
        1.0
        - return_probability
    )

    recommend_offer = (
        return_probability
        <= RETENTION_THRESHOLD
    )

    return RetentionResponse(
        customer_id=
            customer_id,

        return_probability=
            return_probability,

        at_risk_probability=
            at_risk_probability,

        threshold=
            RETENTION_THRESHOLD,

        recommend_retention_offer=
            recommend_offer
    )


# ---------------------------------------------------------
# RECOMMENDATION LOGIC
# ---------------------------------------------------------

def recommend_products(
    basket_codes,
    top_k=5
):

    basket_codes = set(
        str(code)
        for code in basket_codes
    )

    candidates = {}

    for rule in recommendation_rules:

        antecedents = set(
            rule[
                "antecedent_codes"
            ]
        )

        consequents = set(
            rule[
                "consequent_codes"
            ]
        )

        if not antecedents.issubset(
            basket_codes
        ):
            continue

        new_products = (
            consequents
            - basket_codes
        )

        for product_code in new_products:

            score = (
                rule["confidence"]
                * rule["lift"]
            )

            if (
                product_code
                not in candidates
                or score
                > candidates[
                    product_code
                ]["score"]
            ):

                candidates[
                    product_code
                ] = {
                    "product_code":
                        product_code,

                    "product_name":
                        rule[
                            "consequent_products"
                        ][0],

                    "confidence":
                        float(
                            rule[
                                "confidence"
                            ]
                        ),

                    "lift":
                        float(
                            rule[
                                "lift"
                            ]
                        ),

                    "support":
                        float(
                            rule[
                                "support"
                            ]
                        ),

                    "score":
                        float(
                            score
                        ),

                    "because_of":
                        rule[
                            "antecedent_products"
                        ]
                }

    return sorted(
        candidates.values(),
        key=lambda item:
            item["score"],
        reverse=True
    )[:top_k]


# ---------------------------------------------------------
# RECOMMENDATION ENDPOINT
# ---------------------------------------------------------

@app.post(
    "/recommendations",
    response_model=
        RecommendationResponse
)
def recommendations(
    request:
        RecommendationRequest
):

    if not request.basket_codes:

        return RecommendationResponse(
            strategy=
                "empty_basket",

            basket_codes=[],

            recommendations=[]
        )

    results = recommend_products(
        basket_codes=
            request.basket_codes,

        top_k=
            request.top_k
    )

    if not results:

        return RecommendationResponse(
            strategy=
                "no_matching_rule",

            basket_codes=
                request.basket_codes,

            recommendations=[]
        )

    return RecommendationResponse(
        strategy=
            "association_rules",

        basket_codes=
            request.basket_codes,

        recommendations=
            results
    )

# ---------------------------------------------------------
# CHAT ENDPOINT
# ---------------------------------------------------------

@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat(
    request: ChatRequest
):

    try:
        provider = get_provider(
            request.provider
        )

        result = provider.answer(
            request.question
        )

        return ChatResponse(
            provider=result.provider,
            language=result.language,
            tool_used=result.tool_used,
            answer=result.answer,
            citations=result.citations,
            refused=result.refused
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    
# ---------------------------------------------------------
# HEALTH CHECK
# ---------------------------------------------------------

@app.get("/")
def root():
    return {
        "status": "ok",
        "service":
            "Boréal Marché API"
    }