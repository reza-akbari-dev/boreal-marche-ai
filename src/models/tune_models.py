import mlflow
import optuna
import numpy as np

from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.metrics import average_precision_score
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

from spot_check import (
    load_temporal_features,
    create_temporal_validation_setup,
    prepare_model_data,
    build_preprocessor,
)
from pathlib import Path
import json

from pathlib import Path
import matplotlib.pyplot as plt

from optuna.visualization.matplotlib import (
    plot_optimization_history,
    plot_param_importances,
)

def objective_gradient_boosting(
    trial,
    X_train,
    y_train,
    temporal_folds,
    preprocessor
):
    params = {
        "n_estimators": trial.suggest_int(
            "n_estimators",
            50,
            300
        ),
        "learning_rate": trial.suggest_float(
            "learning_rate",
            0.01,
            0.2,
            log=True
        ),
        "max_depth": trial.suggest_int(
            "max_depth",
            1,
            5
        ),
        "min_samples_split": trial.suggest_int(
            "min_samples_split",
            2,
            20
        ),
        "min_samples_leaf": trial.suggest_int(
            "min_samples_leaf",
            1,
            20
        ),
        "random_state": 42
    }

    fold_scores = []

    with mlflow.start_run(
        nested=True
    ):
        mlflow.log_params(
            params
        )

        for fold_number, (
            train_index,
            validation_index
        ) in enumerate(
            temporal_folds,
            start=1
        ):
            X_fold_train = X_train.iloc[
                train_index
            ]

            X_fold_val = X_train.iloc[
                validation_index
            ]

            y_fold_train = y_train.iloc[
                train_index
            ]

            y_fold_val = y_train.iloc[
                validation_index
            ]

            model = GradientBoostingClassifier(
                **params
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

            pipeline.fit(
                X_fold_train,
                y_fold_train
            )

            probabilities = pipeline.predict_proba(
                X_fold_val
            )[:, 1]

            score = average_precision_score(
                y_fold_val,
                probabilities
            )

            fold_scores.append(
                score
            )

            current_mean = np.mean(
                fold_scores
            )

            trial.report(
                current_mean,
                step=fold_number
            )

            if trial.should_prune():
                raise optuna.TrialPruned()

        mean_score = np.mean(
            fold_scores
        )

        mlflow.log_metric(
            "mean_pr_auc",
            mean_score
        )

        for fold_number, score in enumerate(
            fold_scores,
            start=1
        ):
            mlflow.log_metric(
                f"fold_{fold_number}_pr_auc",
                score
            )

    return mean_score


def objective_logistic_regression(
    trial,
    X_train,
    y_train,
    temporal_folds,
    preprocessor
):
    params = {
        "C": trial.suggest_float(
            "C",
            0.001,
            100.0,
            log=True
        ),
        "solver": "liblinear",
        "max_iter": 2000,
        "random_state": 42
    }

    fold_scores = []

    with mlflow.start_run(
        nested=True
    ):
        mlflow.log_params(
            params
        )

        for fold_number, (
            train_index,
            validation_index
        ) in enumerate(
            temporal_folds,
            start=1
        ):
            X_fold_train = X_train.iloc[
                train_index
            ]

            X_fold_val = X_train.iloc[
                validation_index
            ]

            y_fold_train = y_train.iloc[
                train_index
            ]

            y_fold_val = y_train.iloc[
                validation_index
            ]

            model = LogisticRegression(
                **params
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

            pipeline.fit(
                X_fold_train,
                y_fold_train
            )

            probabilities = pipeline.predict_proba(
                X_fold_val
            )[:, 1]

            score = average_precision_score(
                y_fold_val,
                probabilities
            )

            fold_scores.append(
                score
            )

            current_mean = np.mean(
                fold_scores
            )

            trial.report(
                current_mean,
                step=fold_number
            )

            if trial.should_prune():
                raise optuna.TrialPruned()

        mean_score = np.mean(
            fold_scores
        )

        mlflow.log_metric(
            "mean_pr_auc",
            mean_score
        )

        for fold_number, score in enumerate(
            fold_scores,
            start=1
        ):
            mlflow.log_metric(
                f"fold_{fold_number}_pr_auc",
                score
            )

    return mean_score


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

    print("Tuning data ready")
    print(
        "Development rows:",
        len(X_train)
    )
    print(
        "Temporal folds:",
        len(temporal_folds)
    )
    print(
        "Protected test cutoff:",
        final_test_cutoff
    )

    # ---------------------------------------------------------
    # 2. MLFLOW EXPERIMENT
    # ---------------------------------------------------------
    mlflow.set_experiment(
        "Head_A_Optuna_Tuning"
    )

    # ---------------------------------------------------------
    # 3. GRADIENT BOOSTING TUNING
    # ---------------------------------------------------------
    print("\n==============================")
    print("GRADIENT BOOSTING TUNING")
    print("==============================")

    with mlflow.start_run(
        run_name="Gradient_Boosting_Optuna"
    ):
        gradient_study = optuna.create_study(
            direction="maximize",
            pruner=optuna.pruners.MedianPruner(
                n_startup_trials=5
            )
        )

        gradient_study.optimize(
            lambda trial: objective_gradient_boosting(
                trial,
                X_train,
                y_train,
                temporal_folds,
                preprocessor
            ),
            n_trials=20
        )

        print(
            "\nBest Gradient Boosting trial:"
        )

        print(
            "Best PR-AUC:",
            gradient_study.best_value
        )

        print(
            "Best parameters:",
            gradient_study.best_params
        )

        mlflow.log_metric(
            "best_pr_auc",
            gradient_study.best_value
        )

        for key, value in (
            gradient_study.best_params.items()
        ):
            mlflow.log_param(
                f"best_{key}",
                value
            )

    # ---------------------------------------------------------
    # 4. LOGISTIC REGRESSION TUNING
    # ---------------------------------------------------------
    print("\n==============================")
    print("LOGISTIC REGRESSION TUNING")
    print("==============================")

    with mlflow.start_run(
        run_name="Logistic_Regression_Optuna"
    ):
        logistic_study = optuna.create_study(
            direction="maximize",
            pruner=optuna.pruners.MedianPruner(
                n_startup_trials=5
            )
        )

        logistic_study.optimize(
            lambda trial: objective_logistic_regression(
                trial,
                X_train,
                y_train,
                temporal_folds,
                preprocessor
            ),
            n_trials=20
        )

        print(
            "\nBest Logistic Regression trial:"
        )

        print(
            "Best PR-AUC:",
            logistic_study.best_value
        )

        print(
            "Best parameters:",
            logistic_study.best_params
        )

        mlflow.log_metric(
            "best_pr_auc",
            logistic_study.best_value
        )

        for key, value in (
            logistic_study.best_params.items()
        ):
            mlflow.log_param(
                f"best_{key}",
                value
            )

    # ---------------------------------------------------------
# 5. TUNING SUMMARY
# ---------------------------------------------------------
print("\n==============================")
print("TUNING SUMMARY")
print("==============================")

print(
    "Gradient Boosting default PR-AUC:",
    0.7292359240645343
)

print(
    "Gradient Boosting tuned PR-AUC:",
    gradient_study.best_value
)

print(
    "Logistic Regression default PR-AUC:",
    0.7275948758669735
)

print(
    "Logistic Regression tuned PR-AUC:",
    logistic_study.best_value
)

# ---------------------------------------------------------
# 6. SAVE OPTUNA PLOTS
# ---------------------------------------------------------
output_dir = Path(
    "reports/models/optuna"
)

output_dir.mkdir(
    parents=True,
    exist_ok=True
)

# Gradient Boosting - optimization history
plot_optimization_history(
    gradient_study
)

plt.tight_layout()

plt.savefig(
    output_dir
    / "gradient_boosting_optimization_history.png",
    dpi=150
)

plt.close()


# Gradient Boosting - parameter importance
plot_param_importances(
    gradient_study
)

plt.tight_layout()

plt.savefig(
    output_dir
    / "gradient_boosting_param_importance.png",
    dpi=150
)

plt.close()


# Logistic Regression - optimization history
plot_optimization_history(
    logistic_study
)

plt.tight_layout()

plt.savefig(
    output_dir
    / "logistic_regression_optimization_history.png",
    dpi=150
)

plt.close()


# Logistic Regression - parameter importance
plot_param_importances(
    logistic_study
)

plt.tight_layout()

plt.savefig(
    output_dir
    / "logistic_regression_param_importance.png",
    dpi=150
)

plt.close()


print(
    "\nOptuna plots saved to:",
    output_dir
)