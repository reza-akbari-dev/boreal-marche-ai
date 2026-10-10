import json
from pathlib import Path

import joblib
import sklearn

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

BUSINESS_THRESHOLD = 0.51

CONTACT_COST = 5.0
RETAINED_VALUE = 50.0
CAMPAIGN_SUCCESS_RATE = 0.20


FINAL_METRICS = {
    "pr_auc": 0.7593597301691597,
    "roc_auc": 0.7800322993734927,
    "brier_score": 0.20096566744701877,
    "recall_top_10": 0.21231979030144169,
    "expected_profit": 6975.0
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
    # 2. SAME TRAIN / CALIBRATION DESIGN
    #
    # Older snapshots -> model training
    # 2011-03         -> probability calibration
    # 2011-06         -> threshold selection already completed
    # 2011-09         -> protected test already evaluated once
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
        "Protected test cutoff:",
        final_test_cutoff
    )

    # ---------------------------------------------------------
    # 3. TRAIN FINAL BASE MODEL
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
    final_model = (
        CalibratedClassifierCV(
            estimator=FrozenEstimator(
                base_pipeline
            ),
            method="sigmoid"
        )
    )

    final_model.fit(
        X_calibration,
        y_calibration
    )

    # ---------------------------------------------------------
    # 5. CREATE MODEL DIRECTORY
    # ---------------------------------------------------------
    model_dir = Path(
        "models"
    )

    model_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    model_path = (
        model_dir
        / "retention_model.joblib"
    )

    metadata_path = (
        model_dir
        / "retention_model_metadata.json"
    )

    # ---------------------------------------------------------
    # 6. SAVE MODEL
    # ---------------------------------------------------------
    joblib.dump(
        final_model,
        model_path
    )

    # ---------------------------------------------------------
    # 7. CREATE METADATA SIDECAR
    # ---------------------------------------------------------
    metadata = {
        "model_name": (
            "Boreal Marche Retention Model"
        ),

        "model_family": (
            "GradientBoostingClassifier"
        ),

        "calibration_method": (
            "sigmoid"
        ),

        "target_definition": (
            "1 = customer places at least one "
            "order during the next 90 days"
        ),

        "business_decision": (
            "Customers with predicted return "
            "probability <= threshold are "
            "considered at risk."
        ),

        "business_threshold": (
            BUSINESS_THRESHOLD
        ),

        "best_parameters": (
            BEST_GRADIENT_PARAMS
        ),

        "business_assumptions": {
            "contact_cost": (
                CONTACT_COST
            ),
            "retained_customer_value": (
                RETAINED_VALUE
            ),
            "campaign_success_rate": (
                CAMPAIGN_SUCCESS_RATE
            )
        },

        "final_test_metrics": (
            FINAL_METRICS
        ),

        "final_test_cutoff": (
            str(final_test_cutoff)
        ),

        "feature_count": (
            X_train.shape[1]
        ),

        "features": (
            list(X_train.columns)
        ),

        "training_rows": (
            len(X_fit)
        ),

        "calibration_rows": (
            len(X_calibration)
        ),

        "protected_test_rows": (
            len(temporal_test_df)
        ),

        "sklearn_version": (
            sklearn.__version__
        ),

        "artifact_format": (
            "joblib"
        ),

        "preprocessing_inside_artifact": (
            True
        ),

        "notes": (
            "The artifact contains preprocessing, "
            "the tuned Gradient Boosting model, "
            "and sigmoid probability calibration. "
            "The protected final test set was not "
            "used for model fitting, calibration, "
            "or threshold selection."
        )
    }

    # ---------------------------------------------------------
    # 8. SAVE METADATA
    # ---------------------------------------------------------
    with open(
        metadata_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            metadata,
            file,
            indent=4
        )

    # ---------------------------------------------------------
    # 9. VERIFY ARTIFACT CAN BE LOADED
    # ---------------------------------------------------------
    loaded_model = joblib.load(
        model_path
    )

    test_probabilities = (
        loaded_model.predict_proba(
            X_calibration.head(5)
        )[:, 1]
    )

    print("\n==============================")
    print("FINAL MODEL SAVED")
    print("==============================")

    print(
        "Model artifact:",
        model_path
    )

    print(
        "Metadata sidecar:",
        metadata_path
    )

    print(
        "Feature count:",
        X_train.shape[1]
    )

    print(
        "Verification probabilities:",
        test_probabilities
    )