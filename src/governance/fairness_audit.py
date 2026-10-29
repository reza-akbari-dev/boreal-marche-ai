import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import precision_score, recall_score


DATA_PATH = Path(
    "data/gold/customer_features_temporal.parquet"
)

MODEL_PATH = Path(
    "models/retention_model.joblib"
)

METADATA_PATH = Path(
    "models/retention_model_metadata.json"
)


def calculate_metrics(
    frame: pd.DataFrame,
    overall_recall: float,
):
    if len(frame) == 0:
        return None

    y_true = frame["target"]
    y_pred = frame["prediction"]

    recall = recall_score(
        y_true,
        y_pred,
        zero_division=0,
    )

    precision = precision_score(
        y_true,
        y_pred,
        zero_division=0,
    )

    selection_rate = float(
        y_pred.mean()
    )

    recall_gap = (
        overall_recall - recall
    )

    return {
        "rows": len(frame),
        "recall": round(
            float(recall),
            4,
        ),
        "precision": round(
            float(precision),
            4,
        ),
        "selection_rate": round(
            selection_rate,
            4,
        ),
        "recall_gap": round(
            float(recall_gap),
            4,
        ),
        "flagged": bool(
            recall_gap > 0.05
        ),
    }


def audit_group(
    df: pd.DataFrame,
    column: str,
    overall_recall: float,
):
    results = []

    for group_name, group_df in df.groupby(
        column,
        dropna=False,
    ):
        metrics = calculate_metrics(
            group_df,
            overall_recall,
        )

        if metrics is None:
            continue

        results.append(
            {
                "group":
                    str(group_name),
                **metrics,
            }
        )

    return results


def main():
    metadata = json.loads(
        METADATA_PATH.read_text(
            encoding="utf-8"
        )
    )

    model = joblib.load(
        MODEL_PATH
    )

    df = pd.read_parquet(
        DATA_PATH
    )

    feature_order = metadata[
        "features"
    ]

    threshold = float(
        metadata.get(
            "business_threshold",
            0.51,
        )
    )

    df["cutoff_date"] = (
        pd.to_datetime(
            df["cutoff_date"]
        )
    )

    final_test_cutoff = (
        metadata.get(
            "final_test_cutoff"
        )
    )

    if final_test_cutoff:
        test_df = df[
            df["cutoff_date"]
            == pd.Timestamp(
                final_test_cutoff
            )
        ].copy()

    else:
        latest_cutoff = (
            df["cutoff_date"].max()
        )

        test_df = df[
            df["cutoff_date"]
            == latest_cutoff
        ].copy()

    probabilities = (
        model.predict_proba(
            test_df[
                feature_order
            ]
        )[:, 1]
    )

    test_df[
        "return_probability"
    ] = probabilities

    test_df[
        "prediction"
    ] = (
        probabilities >= threshold
    ).astype(int)

    overall_recall = recall_score(
        test_df["target"],
        test_df["prediction"],
        zero_division=0,
    )

    overall_precision = precision_score(
        test_df["target"],
        test_df["prediction"],
        zero_division=0,
    )

    overall_selection_rate = float(
        test_df[
            "prediction"
        ].mean()
    )

    # --------------------------------------------------
    # REGION
    # --------------------------------------------------

    test_df[
        "region"
    ] = (
        test_df[
            "main_country"
        ]
        .fillna(
            "Unknown"
        )
        .astype(str)
    )

    # --------------------------------------------------
    # TENURE BANDS
    # --------------------------------------------------

    test_df[
        "tenure_band"
    ] = pd.cut(
        test_df[
            "tenure_days"
        ],
        bins=[
            -1,
            90,
            180,
            365,
            float("inf"),
        ],
        labels=[
            "0-90 days",
            "91-180 days",
            "181-365 days",
            "365+ days",
        ],
    )

    # --------------------------------------------------
    # SPEND QUARTILES
    # --------------------------------------------------

    test_df[
        "spend_quartile"
    ] = pd.qcut(
        test_df[
            "monetary"
        ],
        q=4,
        labels=[
            "Q1",
            "Q2",
            "Q3",
            "Q4",
        ],
        duplicates="drop",
    )

    report = {
        "threshold":
            threshold,

        "test_rows":
            len(test_df),

        "overall": {
            "recall": round(
                float(
                    overall_recall
                ),
                4,
            ),
            "precision": round(
                float(
                    overall_precision
                ),
                4,
            ),
            "selection_rate": round(
                overall_selection_rate,
                4,
            ),
        },

        "region": audit_group(
            test_df,
            "region",
            overall_recall,
        ),

        "tenure_band": audit_group(
            test_df,
            "tenure_band",
            overall_recall,
        ),

        "spend_quartile": audit_group(
            test_df,
            "spend_quartile",
            overall_recall,
        ),
    }

    output_path = Path(
        "docs/fairness_audit.json"
    )

    output_path.write_text(
        json.dumps(
            report,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(
        json.dumps(
            report,
            indent=2,
        )
    )

    print(
        "\nSaved to:",
        output_path,
    )


if __name__ == "__main__":
    main()