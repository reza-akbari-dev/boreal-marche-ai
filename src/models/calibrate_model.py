import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.calibration import (
    CalibratedClassifierCV,
    calibration_curve
)
from sklearn.metrics import brier_score_loss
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

    preprocessor, _, _ = build_preprocessor(
        X_train
    )

    # ---------------------------------------------------------
    # 2. CREATE TEMPORAL CALIBRATION SPLIT
    #
    # Older snapshots -> train model
    # 2011-03         -> calibrate probabilities
    # 2011-06         -> evaluate calibration
    # 2011-09         -> protected final test
    # ---------------------------------------------------------
    fit_index, calibration_index = (
        temporal_folds[-2]
    )

    _, evaluation_index = (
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

    X_evaluation = X_train.iloc[
        evaluation_index
    ]

    y_evaluation = y_train.iloc[
        evaluation_index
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
        "Evaluation rows:",
        len(X_evaluation)
    )

    print(
        "Protected final test remains untouched:",
        final_test_cutoff
    )

    # ---------------------------------------------------------
    # 3. FIT UNCALIBRATED MODEL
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

    uncalibrated_probabilities = (
        base_pipeline.predict_proba(
            X_evaluation
        )[:, 1]
    )

    uncalibrated_brier = (
        brier_score_loss(
            y_evaluation,
            uncalibrated_probabilities
        )
    )

    # ---------------------------------------------------------
    # 4. CALIBRATE WITH SIGMOID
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

    calibrated_probabilities = (
        calibrated_model.predict_proba(
            X_evaluation
        )[:, 1]
    )

    calibrated_brier = (
        brier_score_loss(
            y_evaluation,
            calibrated_probabilities
        )
    )

    # ---------------------------------------------------------
    # 5. PRINT CALIBRATION RESULTS
    # ---------------------------------------------------------
    print("\n==============================")
    print("CALIBRATION RESULTS")
    print("==============================")

    print(
        "Brier before calibration:",
        uncalibrated_brier
    )

    print(
        "Brier after calibration:",
        calibrated_brier
    )

    # ---------------------------------------------------------
    # 6. RELIABILITY CURVES
    # ---------------------------------------------------------
    before_true, before_pred = (
        calibration_curve(
            y_evaluation,
            uncalibrated_probabilities,
            n_bins=10,
            strategy="quantile"
        )
    )

    after_true, after_pred = (
        calibration_curve(
            y_evaluation,
            calibrated_probabilities,
            n_bins=10,
            strategy="quantile"
        )
    )

    plt.figure(
        figsize=(8, 6)
    )

    plt.plot(
        [0, 1],
        [0, 1],
        "--",
        label="Perfect calibration"
    )

    plt.plot(
        before_pred,
        before_true,
        marker="o",
        label="Before calibration"
    )

    plt.plot(
        after_pred,
        after_true,
        marker="o",
        label="After calibration"
    )

    plt.xlabel(
        "Mean predicted probability"
    )

    plt.ylabel(
        "Observed return rate"
    )

    plt.title(
        "Gradient Boosting Calibration"
    )

    plt.legend()
    plt.tight_layout()

    # ---------------------------------------------------------
    # 7. SAVE CALIBRATION PLOT
    # ---------------------------------------------------------
    output_dir = Path(
        "reports/models"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        output_dir
        / "gradient_boosting_calibration.png"
    )

    plt.savefig(
        output_path,
        dpi=150
    )

    print(
        "\nSaved calibration plot:",
        output_path
    )