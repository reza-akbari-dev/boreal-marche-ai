import json
import os

import joblib
import pandas as pd


def model_fn(model_dir):
    model_path = os.path.join(
        model_dir,
        "model.joblib"
    )

    model = joblib.load(
        model_path
    )

    return model


def input_fn(
    request_body,
    content_type
):
    if content_type != "application/json":
        raise ValueError(
            f"Unsupported content type: {content_type}"
        )

    data = json.loads(
        request_body
    )

    return pd.DataFrame(
        data["instances"]
    )


def predict_fn(
    input_data,
    model
):
    probabilities = (
        model.predict_proba(
            input_data
        )[:, 1]
    )

    return probabilities.tolist()


def output_fn(
    prediction,
    accept
):
    if accept != "application/json":
        raise ValueError(
            f"Unsupported accept type: {accept}"
        )

    return json.dumps(
        {
            "probabilities":
                prediction
        }
    )