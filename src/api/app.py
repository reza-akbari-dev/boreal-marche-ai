import json
import sys
from pathlib import Path
from typing import Any, List, Literal
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from contextlib import asynccontextmanager
from src.api.prediction_log import (
    get_prediction_summary,
    init_prediction_db,
    log_prediction
)

# ---------------------------------------------------------
# ASSISTANT IMPORT PATH
# ---------------------------------------------------------

ASSISTANT_PATH = Path(
    "src/assistant"
).resolve()

sys.path.insert(
    0,
    str(ASSISTANT_PATH)
)

from provider_base import AssistantCitation
from provider_factory import get_provider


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
# APPLICATION STATE
# ---------------------------------------------------------

retention_model: Any = None
MODEL_FEATURES: list[str] = []
RETENTION_THRESHOLD: float = 0.0

customer_features = pd.DataFrame()
recommendation_rules: list[
    dict[str, Any]
] = []


# ---------------------------------------------------------
# FASTAPI LIFESPAN
# ---------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    global retention_model
    global MODEL_FEATURES
    global RETENTION_THRESHOLD
    global customer_features
    global recommendation_rules

    # Load retention model
    retention_model = joblib.load(
        MODEL_PATH
    )

    # Load model metadata
    with open(
        MODEL_METADATA_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        model_metadata = json.load(
            file
        )

    MODEL_FEATURES = model_metadata[
        "features"
    ]

    RETENTION_THRESHOLD = float(
        model_metadata[
            "business_threshold"
        ]
    )

    # Load customer features
    customer_features = pd.read_parquet(
        FEATURES_PATH
    )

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

    # Load recommendation rules
    with open(
        RULES_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        recommendation_rules = json.load(
            file
        )
    init_prediction_db()
    yield


# ---------------------------------------------------------
# API
# ---------------------------------------------------------

app = FastAPI(
    title="Boréal Marché API",
    version="1.0",
    lifespan=lifespan
)

# ---------------------------------------------------------
# PYDANTIC REQUEST / RESPONSE MODELS
# ---------------------------------------------------------
class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class RetentionResponse(APIModel):
    customer_id: str
    return_probability: float
    at_risk_probability: float
    threshold: float
    recommend_retention_offer: bool


class PredictRequest(APIModel):
    customer_id: str


class PredictBatchRequest(APIModel):
    customer_ids: List[str]


class PredictBatchResponse(APIModel):
    predictions: List[
        RetentionResponse
    ]


class RecommendationRequest(APIModel):
    basket_codes: List[str]
    top_k: int = 5


class RecommendationItem(APIModel):
    product_code: str
    product_name: str
    confidence: float
    lift: float
    support: float
    score: float
    because_of: List[str]


class RecommendationResponse(APIModel):
    strategy: str
    basket_codes: List[str]
    recommendations: List[
        RecommendationItem
    ]


class ChatRequest(APIModel):
    question: str
    provider: Literal[
        "rule",
        "openai",
        "ollama"
    ] = "rule"


class ChatResponse(APIModel):
    provider: str
    language: str
    tool_used: str | None = None
    answer: str
    citations: List[
        AssistantCitation
    ]
    refused: bool

class MetricsResponse(APIModel):
    total_customers: int
    total_recommendation_rules: int
    retention_threshold: float
    service_version: str

class HealthResponse(APIModel):
    status: str


class ReadyChecks(APIModel):
    retention_model: bool
    customer_features: bool
    recommendation_rules: bool


class ReadyResponse(APIModel):
    status: str
    checks: ReadyChecks


class VersionResponse(APIModel):
    service: str
    version: str


class RootResponse(APIModel):
    status: str
    service: str


class MonitoringResponse(APIModel):
    total_predictions: int
    average_return_probability: float
    average_at_risk_probability: float
    retention_offer_rate: float
    status: str
# ---------------------------------------------------------
# RETENTION / PREDICTION HELPER
# ---------------------------------------------------------

def predict_retention_for_customer(
    customer_id: str
) -> RetentionResponse:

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
            detail="Customer not found."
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
    log_prediction(
    customer_id=customer_id,
    return_probability=return_probability,
    at_risk_probability=at_risk_probability,
    threshold=RETENTION_THRESHOLD,
    recommend_retention_offer=
        recommend_offer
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
# PREDICTION ENDPOINTS
# ---------------------------------------------------------

@app.get(
    "/retention/{customer_id}",
    response_model=RetentionResponse
)
def retention_score(
    customer_id: str
):
    return predict_retention_for_customer(
        customer_id
    )


@app.post(
    "/predict",
    response_model=RetentionResponse
)
def predict(
    request: PredictRequest
):
    return predict_retention_for_customer(
        request.customer_id
    )


@app.post(
    "/predict/batch",
    response_model=PredictBatchResponse
)
def predict_batch(
    request: PredictBatchRequest
):

    predictions = [
        predict_retention_for_customer(
            customer_id
        )
        for customer_id
        in request.customer_ids
    ]

    return PredictBatchResponse(
        predictions=predictions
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
# RECOMMENDATION ENDPOINTS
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


@app.post(
    "/recommend",
    response_model=RecommendationResponse
)
def recommend(
    request: RecommendationRequest
):
    return recommendations(
        request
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
# HEALTH / READINESS / VERSION
# ---------------------------------------------------------

@app.get(
    "/health",
    response_model=HealthResponse
)
def health():
    return HealthResponse(
        status="ok"
    )


@app.get(
    "/ready",
    response_model=ReadyResponse
)
def ready():

    checks = ReadyChecks(
        retention_model=retention_model is not None,
        customer_features=not customer_features.empty,
        recommendation_rules=len(
            recommendation_rules
        ) > 0
    )

    is_ready = all([
        checks.retention_model,
        checks.customer_features,
        checks.recommendation_rules
    ])

    if not is_ready:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not_ready",
                "checks": checks.model_dump()
            }
        )

    return ReadyResponse(
        status="ready",
        checks=checks
    )


@app.get(
    "/version",
    response_model=VersionResponse
)
def version():
    return VersionResponse(
        service="Boréal Marché API",
        version=app.version
    )


@app.get(
    "/metrics",
    response_model=MetricsResponse
)
def metrics():

    return MetricsResponse(
        total_customers=len(
            customer_features
        ),
        total_recommendation_rules=len(
            recommendation_rules
        ),
        retention_threshold=
            RETENTION_THRESHOLD,
        service_version=
            app.version
    )

@app.get(
    "/monitoring",
    response_model=MonitoringResponse
)
def monitoring():

    summary = get_prediction_summary()

    offer_rate = summary[
        "retention_offer_rate"
    ]

    if offer_rate < 0.60:
        status = "green"
    elif offer_rate < 0.80:
        status = "yellow"
    else:
        status = "red"

    return MonitoringResponse(
        **summary,
        status=status
    )

# ---------------------------------------------------------
# ROOT
# ---------------------------------------------------------

@app.get(
    "/",
    response_model=RootResponse
)
def root():
    return RootResponse(
        status="ok",
        service="Boréal Marché API"
    )

# ---------------------------------------------------------
# ROOT
# ---------------------------------------------------------

@app.get("/")
def root():
    return {
        "status": "ok",
        "service":
            "Boréal Marché API"
    }
