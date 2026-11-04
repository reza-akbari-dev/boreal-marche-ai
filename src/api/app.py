import json
import sys
from pathlib import Path
from typing import Any, List, Literal
import joblib
import pandas as pd
import os
import boto3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from contextlib import asynccontextmanager
from src.api.prediction_log import (
    get_prediction_summary,
    get_request_summary,
    get_recommendation_summary,
    get_delayed_accuracy_summary,
    init_prediction_db,
    log_api_request,
    log_prediction,
    log_recommendation_event
)
import time

from fastapi import Request
from src.monitoring.feature_drift import (
    calculate_feature_drift
)
from src.monitoring.data_quality import (
    calculate_data_quality
)
from fastapi.responses import StreamingResponse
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

MODEL_BACKEND = os.getenv(
    "MODEL_BACKEND",
    "local"
)

SAGEMAKER_ENDPOINT_NAME = os.getenv(
    "SAGEMAKER_ENDPOINT_NAME",
    "boreal-marche-retention"
)

AWS_REGION = os.getenv(
    "AWS_REGION",
    "ca-central-1"
)

sagemaker_runtime = boto3.client(
    "sagemaker-runtime",
    region_name=AWS_REGION
)
# ---------------------------------------------------------
# APPLICATION STATE
# ---------------------------------------------------------

retention_model: Any = None
MODEL_FEATURES: list[str] = []
RETENTION_THRESHOLD: float = 0.0
PREDICTION_REFERENCE_MEAN: float = 0.0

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
    global PREDICTION_REFERENCE_MEAN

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

    PREDICTION_REFERENCE_MEAN = float(
        model_metadata
        .get(
            "prediction_reference",
            {}
        )
        .get(
            "mean",
            0.0
        )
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

@app.middleware("http")
async def log_requests(
    request: Request,
    call_next
):
    start_time = time.perf_counter()

    try:
        response = await call_next(
            request
        )

        status_code = response.status_code

        return response

    except Exception:
        status_code = 500
        raise

    finally:
        latency_ms = (
            time.perf_counter()
            - start_time
        ) * 1000

        log_api_request(
            method=request.method,
            path=request.url.path,
            status_code=status_code,
            latency_ms=latency_ms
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

class WhatIfRequest(APIModel):
    customer_id: str
    recency: float


class WhatIfResponse(APIModel):
    customer_id: str
    original_recency: float
    what_if_recency: float
    return_probability: float
    at_risk_probability: float
    threshold: float
    recommend_retention_offer: bool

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

class ChatStreamEvent(APIModel):
    event: Literal[
        "chunk",
        "done",
        "error"
    ]
    text: str = ""
    provider: str | None = None
    language: str | None = None
    tool_used: str | None = None
    citations: List[
        AssistantCitation
    ] = []
    refused: bool = False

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

class FeatureDriftItem(APIModel):
    feature: str
    psi: float
    ks_statistic: float
    ks_pvalue: float
    status: str

class MonitoringResponse(APIModel):
    total_predictions: int
    average_return_probability: float
    average_at_risk_probability: float
    retention_offer_rate: float

    total_requests: int
    average_latency_ms: float
    p95_latency_ms: float
    error_rate: float

    prediction_reference_mean: float
    prediction_current_mean: float
    prediction_drift: float
    prediction_drift_status: str

    feature_drift_status: str
    feature_drift_current_rows: int
    feature_drift_minimum_required: int
    feature_drift_features: list[FeatureDriftItem]

    total_recommendation_requests: int
    recommendation_rule_fire_rate: float
    average_recommendation_count: float

    data_quality_status: str
    data_quality_current_rows: int
    data_quality_minimum_required: int
    data_quality_missing_rate: float
    data_quality_out_of_range_rate: float

    observed_outcomes: int
    delayed_accuracy: float | None

    alerts: list[str]
    alert_count: int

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

    return_probability = (
        predict_return_probability(
            model_input
        )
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
            recommend_offer,
        features=model_input.iloc[0].to_dict()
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

def predict_return_probability(
    model_input: pd.DataFrame
) -> float:

    if MODEL_BACKEND == "local":
        return float(
            retention_model.predict_proba(
                model_input
            )[0, 1]
        )

    payload = {
        "instances":
            model_input.to_dict(
                orient="records"
            )
    }

    response = sagemaker_runtime.invoke_endpoint(
        EndpointName=SAGEMAKER_ENDPOINT_NAME,
        ContentType="application/json",
        Accept="application/json",
        Body=json.dumps(payload),
    )

    result = json.loads(
        response["Body"]
        .read()
        .decode("utf-8")
    )

    return float(
        result["probabilities"][0]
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

@app.post(
    "/predict/what-if",
    response_model=WhatIfResponse
)
def predict_what_if(
    request: WhatIfRequest
):
    customer_id = str(
        request.customer_id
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
    ].copy()

    original_recency = float(
        row.iloc[0]["recency"]
    )

    row.loc[
        row.index,
        "recency"
    ] = request.recency

    model_input = row[
        MODEL_FEATURES
    ]

    return_probability = (
        predict_return_probability(
            model_input
        )
    )

    at_risk_probability = (
        1.0 - return_probability
    )

    recommend_offer = (
        return_probability
        <= RETENTION_THRESHOLD
    )

    return WhatIfResponse(
        customer_id=customer_id,
        original_recency=
            original_recency,
        what_if_recency=
            request.recency,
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
    log_recommendation_event(
        basket_size=len(
            request.basket_codes
        ),
        rule_fired=bool(
            results
        ),
        recommendation_count=len(
            results
        )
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

@app.post(
    "/chat/stream"
)
def chat_stream(
    request: ChatRequest
):
    def generate():
        try:
            provider = get_provider(
                request.provider
            )

            result = provider.answer(
                request.question
            )

            words = result.answer.split()

            for word in words:
                event = ChatStreamEvent(
                    event="chunk",
                    text=word + " "
                )

                yield (
                    event.model_dump_json()
                    + "\n"
                )

            done_event = ChatStreamEvent(
                event="done",
                provider=result.provider,
                language=result.language,
                tool_used=result.tool_used,
                citations=result.citations,
                refused=result.refused
            )

            yield (
                done_event.model_dump_json()
                + "\n"
            )

        except Exception as error:
            error_event = ChatStreamEvent(
                event="error",
                text=str(error)
            )

            yield (
                error_event.model_dump_json()
                + "\n"
            )

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson"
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
        version=os.getenv(
            "GIT_SHA",
            app.version
        )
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

    prediction_summary = (
        get_prediction_summary()
    )

    request_summary = (
        get_request_summary()
    )

    recommendation_summary = (
        get_recommendation_summary()
    )

    delayed_accuracy_summary = (
        get_delayed_accuracy_summary()
    )

    feature_drift = (
        calculate_feature_drift()
    )

    data_quality = (
        calculate_data_quality()
    )

    current_mean = prediction_summary[
        "average_return_probability"
    ]

    prediction_drift = abs(
        current_mean
        - PREDICTION_REFERENCE_MEAN
    )

    if prediction_drift < 0.05:
        prediction_drift_status = "green"

    elif prediction_drift < 0.10:
        prediction_drift_status = "yellow"

    else:
        prediction_drift_status = "red"

    offer_rate = prediction_summary[
        "retention_offer_rate"
    ]


    # -----------------------------------------------------
    # AUTOMATED ALERTS
    # -----------------------------------------------------

    alerts = []

    if prediction_drift_status == "red":
        alerts.append(
            "Prediction drift exceeded the red threshold."
        )

    elif prediction_drift_status == "yellow":
        alerts.append(
            "Prediction drift exceeded the yellow threshold."
        )

    if data_quality["status"] == "red":
        alerts.append(
            "Data quality exceeded the red threshold."
        )

    elif data_quality["status"] == "yellow":
        alerts.append(
            "Data quality exceeded the yellow threshold."
        )

    if feature_drift["status"] == "ok":

        red_features = [
            item["feature"]
            for item in feature_drift["features"]
            if item["status"] == "red"
        ]

        yellow_features = [
            item["feature"]
            for item in feature_drift["features"]
            if item["status"] == "yellow"
        ]

        if red_features:
            alerts.append(
                "Feature drift RED: "
                + ", ".join(
                    red_features
                )
            )

        elif yellow_features:
            alerts.append(
                "Feature drift YELLOW: "
                + ", ".join(
                    yellow_features
                )
            )

    if request_summary[
        "error_rate"
    ] >= 0.05:
        alerts.append(
            "API error rate is at or above 5%."
        )

    if request_summary[
        "p95_latency_ms"
    ] >= 1000:
        alerts.append(
            "API P95 latency is at or above 1000 ms."
        )

    # -----------------------------------------------------
    # OVERALL SYSTEM STATUS
    # -----------------------------------------------------

    red_condition = (
        prediction_drift_status == "red"
        or data_quality["status"] == "red"
        or any(
            item["status"] == "red"
            for item in feature_drift.get("features", [])
        )
        or request_summary["error_rate"] >= 0.05
        or request_summary["p95_latency_ms"] >= 1000
    )

    yellow_condition = (
        prediction_drift_status == "yellow"
        or data_quality["status"] in {
            "yellow",
            "insufficient_data"
        }
        or feature_drift["status"] == "insufficient_data"
        or any(
            item["status"] == "yellow"
            for item in feature_drift.get("features", [])
        )
    )

    if red_condition:
        status = "red"

    elif yellow_condition:
        status = "yellow"

    else:
        status = "green"
    # -----------------------------------------------------
    # RESPONSE
    # -----------------------------------------------------

    return MonitoringResponse(
        **prediction_summary,
        **request_summary,
        **recommendation_summary,
        **delayed_accuracy_summary,

        prediction_reference_mean=
            PREDICTION_REFERENCE_MEAN,

        prediction_current_mean=
            current_mean,

        prediction_drift=
            prediction_drift,

        prediction_drift_status=
            prediction_drift_status,

        feature_drift_status=
            feature_drift["status"],

        feature_drift_current_rows=
            feature_drift[
                "current_rows"
            ],

        feature_drift_minimum_required=
            feature_drift[
                "minimum_required"
            ],

        feature_drift_features=
            feature_drift[
                "features"
            ],

        data_quality_status=
            data_quality["status"],

        data_quality_current_rows=
            data_quality[
                "current_rows"
            ],

        data_quality_minimum_required=
            data_quality[
                "minimum_required"
            ],

        data_quality_missing_rate=
            data_quality[
                "missing_rate"
            ],

        data_quality_out_of_range_rate=
            data_quality[
                "out_of_range_rate"
            ],

        alerts=alerts,

        alert_count=len(
            alerts
        ),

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


