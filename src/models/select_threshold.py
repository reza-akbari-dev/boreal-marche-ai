import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator

from spot_check import (
    load_temporal_features,
    create_temporal_validation_setup,
    prepare_model_data,
    build_preprocessor,
)


BEST_GRADIENT_PARAMS = {
    "n_estimators": 113,
    "learning_rate": 0.07362749272194012,
    "max_depth": 2,
    "min_samples_split": 20,
    "min_samples_leaf": 9,
    "random_state": 42
}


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


def calculate_profit(
    y_true,
    probabilities,
    threshold,
    contact_cost,
    retained_value,
    campaign_success_rate
):
    # Contact customers with LOW probability of returning
    selected = (
        probabilities <= threshold
    )

    contacted_customers = selected.sum()

    # These are the customers who actually did not return
    true_at_risk = (
        selected
        & (y_true.to_numpy() == 0)
    ).sum()

    campaign_cost = (
        contacted_customers
        * contact_cost
    )

    expected_saved_customers = (
        true_at_risk
        * campaign_success_rate
    )

    expected_revenue = (
        expected_saved_customers
        * retained_value
    )

    expected_profit = (
        expected_revenue
        - campaign_cost
    )

    return expected_profit


if __name__ == "__main__":
    # ---------------------------------------------------------
    # 1. LOAD DATA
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

    preprocessor, _, _ = build_preprocessor(
        X_train
    )

    # ---------------------------------------------------------
    # 2. TEMPORAL SPLIT
    #
    # Older snapshots -> train model
    # 2011-03         -> calibration
    # 2011-06         -> threshold selection
    # 2011-09         -> protected final test
    # ---------------------------------------------------------
    fit_index, calibration_index = (
        temporal_folds[-2]
    )

    _, threshold_index = (
        temporal_folds[-1]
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

    X_threshold = X_train.iloc[
        threshold_index
    ]

    y_threshold = y_train.iloc[
        threshold_index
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
        "Threshold-selection rows:",
        len(X_threshold)
    )

    print(
        "Protected final test remains untouched:",
        final_test_cutoff
    )

    # ---------------------------------------------------------
    # 3. TRAIN MODEL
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
    # 4. CALIBRATE MODEL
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

    probabilities = (
        calibrated_model.predict_proba(
            X_threshold
        )[:, 1]
    )

    # ---------------------------------------------------------
    # 5. BUSINESS ASSUMPTIONS
    # ---------------------------------------------------------
    contact_cost = 5.0

    retained_value = 50.0

    campaign_success_rate = 0.20

    print("\n==============================")
    print("BUSINESS ASSUMPTIONS")
    print("==============================")

    print(
        "Contact cost:",
        contact_cost
    )

    print(
        "Value of retained customer:",
        retained_value
    )

    print(
        "Campaign success rate:",
        campaign_success_rate
    )

    # ---------------------------------------------------------
    # 6. TEST MANY THRESHOLDS
    # ---------------------------------------------------------
    thresholds = np.arange(
        0.05,
        0.96,
        0.01
    )

    profits = []

    for threshold in thresholds:
        profit = calculate_profit(
            y_threshold,
            probabilities,
            threshold,
            contact_cost,
            retained_value,
            campaign_success_rate
        )

        profits.append(
            profit
        )

    profits = np.array(
        profits
    )

    best_index = np.argmax(
        profits
    )

    best_threshold = thresholds[
        best_index
    ]

    best_profit = profits[
        best_index
    ]

    # ---------------------------------------------------------
    # 7. RESULTS
    # ---------------------------------------------------------
    selected = (
        probabilities <= best_threshold
    )

    contacted_customers = selected.sum()

    true_at_risk = (
        selected
        & (y_threshold.to_numpy() == 0)
    ).sum()

    print("\n==============================")
    print("THRESHOLD RESULTS")
    print("==============================")

    print(
        "Best threshold:",
        best_threshold
    )

    print(
        "Best expected profit:",
        best_profit
    )

    print(
        "Customers contacted:",
        contacted_customers
    )

    print(
        "At-risk customers correctly targeted:",
        true_at_risk
    )

    # ---------------------------------------------------------
    # 8. PLOT PROFIT CURVE
    # ---------------------------------------------------------
    plt.figure(
        figsize=(8, 6)
    )

    plt.plot(
        thresholds,
        profits
    )

    plt.axvline(
        best_threshold,
        linestyle="--",
        label=(
            f"Best threshold = "
            f"{best_threshold:.2f}"
        )
    )

    plt.xlabel(
        "Maximum predicted return probability for contact"
    )

    plt.ylabel(
        "Expected profit"
    )

    plt.title(
        "Expected Profit by Decision Threshold"
    )

    plt.legend()
    plt.tight_layout()

    output_dir = Path(
        "reports/models"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        output_dir
        / "expected_profit_curve.png"
    )

    plt.savefig(
        output_path,
        dpi=150
    )

    print(
        "\nSaved profit curve:",
        output_path
    )