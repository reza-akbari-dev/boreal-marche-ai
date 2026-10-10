import numpy as np

from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator
from sklearn.metrics import (
    average_precision_score,
    roc_auc_score,
    brier_score_loss,
    confusion_matrix
)

from spot_check import (
    load_temporal_features,
    create_temporal_validation_setup,
    prepare_model_data,
    build_preprocessor,
    recall_at_top_decile,
)


BEST_GRADIENT_PARAMS = {
    "n_estimators": 113,
    "learning_rate": 0.07362749272194012,
    "max_depth": 2,
    "min_samples_split": 20,
    "min_samples_leaf": 9,
    "random_state": 42
}

BUSINESS_THRESHOLD = 0.51

CONTACT_COST = 5.0
RETAINED_VALUE = 50.0
CAMPAIGN_SUCCESS_RATE = 0.20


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


def calculate_expected_profit(
    y_true,
    probabilities,
    threshold
):
    selected = (
        probabilities <= threshold
    )

    contacted_customers = selected.sum()

    true_at_risk = (
        selected
        & (y_true.to_numpy() == 0)
    ).sum()

    expected_saved_customers = (
        true_at_risk
        * CAMPAIGN_SUCCESS_RATE
    )

    expected_revenue = (
        expected_saved_customers
        * RETAINED_VALUE
    )

    campaign_cost = (
        contacted_customers
        * CONTACT_COST
    )

    expected_profit = (
        expected_revenue
        - campaign_cost
    )

    return (
        expected_profit,
        contacted_customers,
        true_at_risk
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
    # 2. TEMPORAL TRAIN / CALIBRATION SETUP
    #
    # Older snapshots -> train model
    # 2011-03         -> calibration
    # 2011-06         -> threshold selection was already done
    # 2011-09         -> FINAL protected test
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
        "Final test rows:",
        len(X_test)
    )

    print(
        "Final test cutoff:",
        final_test_cutoff
    )

    # ---------------------------------------------------------
    # 3. FIT TUNED GRADIENT BOOSTING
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

    # ---------------------------------------------------------
    # 5. FINAL TEST PREDICTIONS
    # ---------------------------------------------------------
    probabilities = (
        calibrated_model.predict_proba(
            X_test
        )[:, 1]
    )

    # ---------------------------------------------------------
    # 6. FINAL METRICS
    # ---------------------------------------------------------
    pr_auc = average_precision_score(
        y_test,
        probabilities
    )

    roc_auc = roc_auc_score(
        y_test,
        probabilities
    )

    brier = brier_score_loss(
        y_test,
        probabilities
    )

    recall_top_10 = recall_at_top_decile(
        y_test,
        probabilities
    )

    print("\n==============================")
    print("FINAL PROTECTED TEST RESULTS")
    print("==============================")

    print(
        "PR-AUC:",
        pr_auc
    )

    print(
        "ROC-AUC:",
        roc_auc
    )

    print(
        "Brier score:",
        brier
    )

    print(
        "Recall at top 10%:",
        recall_top_10
    )

    # ---------------------------------------------------------
    # 7. BUSINESS THRESHOLD RESULTS
    # ---------------------------------------------------------
    # Low probability of return = at-risk customer
    at_risk_prediction = (
        probabilities <= BUSINESS_THRESHOLD
    )

    # For confusion matrix:
    # 1 = predicted at-risk
    # 0 = predicted likely to return
    actual_at_risk = (
        y_test.to_numpy() == 0
    )

    tn, fp, fn, tp = confusion_matrix(
        actual_at_risk,
        at_risk_prediction
    ).ravel()

    print("\n==============================")
    print("BUSINESS THRESHOLD RESULTS")
    print("==============================")

    print(
        "Selected threshold:",
        BUSINESS_THRESHOLD
    )

    print(
        "True negatives:",
        tn
    )

    print(
        "False positives:",
        fp
    )

    print(
        "False negatives:",
        fn
    )

    print(
        "True positives:",
        tp
    )

    # ---------------------------------------------------------
    # 8. EXPECTED PROFIT
    # ---------------------------------------------------------
    (
        expected_profit,
        contacted_customers,
        true_at_risk
    ) = calculate_expected_profit(
        y_test,
        probabilities,
        BUSINESS_THRESHOLD
    )

    print("\n==============================")
    print("FINAL BUSINESS RESULTS")
    print("==============================")

    print(
        "Customers contacted:",
        contacted_customers
    )

    print(
        "At-risk customers correctly targeted:",
        true_at_risk
    )

    print(
        "Expected profit:",
        expected_profit
    )