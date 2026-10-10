from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss
)

from spot_check import (
    load_temporal_features,
    create_temporal_validation_setup,
    prepare_model_data,
    build_preprocessor,
)


# ---------------------------------------------------------
# FINAL MODEL SETTINGS
# ---------------------------------------------------------
BEST_GRADIENT_PARAMS = {
    "n_estimators": 113,
    "learning_rate": 0.07362749272194012,
    "max_depth": 2,
    "min_samples_split": 20,
    "min_samples_leaf": 9,
    "random_state": 42
}

BUSINESS_THRESHOLD = 0.51


def build_tuned_gradient_pipeline(
    preprocessor
):
    model = GradientBoostingClassifier(
        **BEST_GRADIENT_PARAMS
    )

    pipeline = Pipeline(
        steps=[
            (
                "preprocessor",
                clone(preprocessor)
            ),
            (
                "model",
                model
            )
        ]
    )

    return pipeline


def safe_pr_auc(
    y_true,
    probabilities
):
    # PR-AUC cannot be meaningfully calculated
    # if the segment contains only one target class.
    if y_true.nunique() < 2:
        return np.nan

    return average_precision_score(
        y_true,
        probabilities
    )


def analyze_segment(
    df,
    segment_column
):
    results = []

    for segment_value, group in df.groupby(
        segment_column,
        observed=True
    ):
        y_true = group["target"]

        probabilities = group[
            "predicted_return_probability"
        ]

        actual_at_risk = (
            y_true == 0
        )

        predicted_at_risk = (
            group["predicted_at_risk"]
        )

        # Customer is contacted but actually returns
        false_positive = (
            predicted_at_risk
            & (~actual_at_risk)
        ).sum()

        # Customer is actually at risk but is not contacted
        false_negative = (
            (~predicted_at_risk)
            & actual_at_risk
        ).sum()

        actual_returning = (
            y_true == 1
        ).sum()

        actual_not_returning = (
            y_true == 0
        ).sum()

        false_positive_rate = (
            false_positive / actual_returning
            if actual_returning > 0
            else np.nan
        )

        false_negative_rate = (
            false_negative / actual_not_returning
            if actual_not_returning > 0
            else np.nan
        )

        prediction_error = (
            predicted_at_risk
            != actual_at_risk
        )

        results.append(
            {
                "segment": segment_value,
                "customers": len(group),
                "actual_return_rate": (
                    y_true.mean()
                ),
                "average_predicted_return_probability": (
                    probabilities.mean()
                ),
                "pr_auc": safe_pr_auc(
                    y_true,
                    probabilities
                ),
                "brier_score": brier_score_loss(
                    y_true,
                    probabilities
                ),
                "error_rate": (
                    prediction_error.mean()
                ),
                "false_positives": (
                    false_positive
                ),
                "false_positive_rate": (
                    false_positive_rate
                ),
                "false_negatives": (
                    false_negative
                ),
                "false_negative_rate": (
                    false_negative_rate
                )
            }
        )

    result_df = pd.DataFrame(
        results
    )

    return result_df.sort_values(
        by="error_rate",
        ascending=False
    )


if __name__ == "__main__":
    # ---------------------------------------------------------
    # 1. LOAD TEMPORAL DATA
    # ---------------------------------------------------------
    temporal_df = load_temporal_features()

    (
        temporal_train_df,
        temporal_test_df,
        temporal_folds,
        final_test_cutoff
    ) = create_temporal_validation_setup(
        temporal_df
    )

    X_train, y_train = prepare_model_data(
        temporal_train_df
    )

    X_test, y_test = prepare_model_data(
        temporal_test_df
    )

    preprocessor, _, _ = build_preprocessor(
        X_train
    )

    # ---------------------------------------------------------
    # 2. SAME TRAIN / CALIBRATION DESIGN AS FINAL MODEL
    #
    # Older snapshots -> model training
    # 2011-03         -> calibration
    # 2011-06         -> threshold selection already completed
    # 2011-09         -> final test / error analysis
    # ---------------------------------------------------------
    fit_index, calibration_index = (
        temporal_folds[-2]
    )

    X_fit = X_train.iloc[
        fit_index
    ]

    y_fit = y_train.iloc[
        fit_index
    ]

    X_calibration = X_train.iloc[
        calibration_index
    ]

    y_calibration = y_train.iloc[
        calibration_index
    ]

    print(
        "Training rows:",
        len(X_fit)
    )

    print(
        "Calibration rows:",
        len(X_calibration)
    )

    print(
        "Error-analysis rows:",
        len(X_test)
    )

    print(
        "Final test cutoff:",
        final_test_cutoff
    )

    # ---------------------------------------------------------
    # 3. TRAIN FINAL MODEL
    # ---------------------------------------------------------
    base_pipeline = (
        build_tuned_gradient_pipeline(
            preprocessor
        )
    )

    base_pipeline.fit(
        X_fit,
        y_fit
    )

    # ---------------------------------------------------------
    # 4. CALIBRATE FINAL MODEL
    # ---------------------------------------------------------
    calibrated_model = (
        CalibratedClassifierCV(
            estimator=FrozenEstimator(
                base_pipeline
            ),
            method="sigmoid"
        )
    )

    calibrated_model.fit(
        X_calibration,
        y_calibration
    )

    # ---------------------------------------------------------
    # 5. PREDICT FINAL TEST
    # ---------------------------------------------------------
    probabilities = (
        calibrated_model.predict_proba(
            X_test
        )[:, 1]
    )

    analysis_df = (
        temporal_test_df.copy()
        .reset_index(drop=True)
    )

    analysis_df[
        "predicted_return_probability"
    ] = probabilities

    analysis_df[
        "predicted_at_risk"
    ] = (
        probabilities
        <= BUSINESS_THRESHOLD
    )

    # ---------------------------------------------------------
    # 6. CREATE CUSTOMER SEGMENTS
    # ---------------------------------------------------------

    # Recency groups
    analysis_df["recency_segment"] = pd.cut(
        analysis_df["recency"],
        bins=[
            -np.inf,
            30,
            90,
            180,
            np.inf
        ],
        labels=[
            "0-30 days",
            "31-90 days",
            "91-180 days",
            "180+ days"
        ]
    )

    # Frequency groups
    analysis_df["frequency_segment"] = pd.cut(
        analysis_df["frequency"],
        bins=[
            -np.inf,
            1,
            3,
            10,
            np.inf
        ],
        labels=[
            "1 order",
            "2-3 orders",
            "4-10 orders",
            "11+ orders"
        ]
    )

    # Monetary groups based on quartiles
    analysis_df["monetary_segment"] = pd.qcut(
        analysis_df["monetary"],
        q=4,
        labels=[
            "Low value",
            "Lower-middle value",
            "Upper-middle value",
            "High value"
        ],
        duplicates="drop"
    )

    # New / repeat customer
    analysis_df["customer_type"] = np.where(
        analysis_df["has_repeat_order"] == 1,
        "Repeat customer",
        "Single-order customer"
    )

    # ---------------------------------------------------------
    # 7. RUN ERROR ANALYSIS
    # ---------------------------------------------------------
    recency_results = analyze_segment(
        analysis_df,
        "recency_segment"
    )

    frequency_results = analyze_segment(
        analysis_df,
        "frequency_segment"
    )

    monetary_results = analyze_segment(
        analysis_df,
        "monetary_segment"
    )

    customer_type_results = analyze_segment(
        analysis_df,
        "customer_type"
    )

    # ---------------------------------------------------------
    # 8. COUNTRY ANALYSIS
    #
    # Keep the largest countries separate.
    # Smaller countries become "Other".
    # ---------------------------------------------------------
    top_countries = (
        analysis_df["main_country"]
        .value_counts()
        .head(5)
        .index
    )

    analysis_df["country_segment"] = np.where(
        analysis_df["main_country"].isin(
            top_countries
        ),
        analysis_df["main_country"],
        "Other"
    )

    country_results = analyze_segment(
        analysis_df,
        "country_segment"
    )

    # ---------------------------------------------------------
    # 9. PRINT RESULTS
    # ---------------------------------------------------------
    pd.set_option(
        "display.max_columns",
        None
    )

    pd.set_option(
        "display.width",
        200
    )

    print("\n==============================")
    print("ERROR ANALYSIS - RECENCY")
    print("==============================")

    print(
        recency_results.to_string(
            index=False
        )
    )

    print("\n==============================")
    print("ERROR ANALYSIS - FREQUENCY")
    print("==============================")

    print(
        frequency_results.to_string(
            index=False
        )
    )

    print("\n==============================")
    print("ERROR ANALYSIS - MONETARY")
    print("==============================")

    print(
        monetary_results.to_string(
            index=False
        )
    )

    print("\n==============================")
    print("ERROR ANALYSIS - CUSTOMER TYPE")
    print("==============================")

    print(
        customer_type_results.to_string(
            index=False
        )
    )

    print("\n==============================")
    print("ERROR ANALYSIS - COUNTRY")
    print("==============================")

    print(
        country_results.to_string(
            index=False
        )
    )

    # ---------------------------------------------------------
    # 10. SAVE REPORT TABLES
    # ---------------------------------------------------------
    output_dir = Path(
        "reports/models/error_analysis"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    recency_results.to_csv(
        output_dir
        / "error_by_recency.csv",
        index=False
    )

    frequency_results.to_csv(
        output_dir
        / "error_by_frequency.csv",
        index=False
    )

    monetary_results.to_csv(
        output_dir
        / "error_by_monetary.csv",
        index=False
    )

    customer_type_results.to_csv(
        output_dir
        / "error_by_customer_type.csv",
        index=False
    )

    country_results.to_csv(
        output_dir
        / "error_by_country.csv",
        index=False
    )

    print(
        "\nError-analysis tables saved to:",
        output_dir
    )