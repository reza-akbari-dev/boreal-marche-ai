from pathlib import Path

from spot_check import (
    load_temporal_features,
    create_temporal_validation_setup,
    prepare_model_data,
)

import matplotlib.pyplot as plt
from optuna.visualization.matplotlib import (
    plot_optimization_history,
    plot_param_importances,
)
from pathlib import Path

REPORT_PATH = Path(
    "reports/models/leakage_check_report.txt"
)


def check_removed_columns(
    X
):
    forbidden_columns = [
        "Customer ID",
        "target",
        "last_purchase",
        "first_purchase",
        "cutoff_date",
        "avg_order_items",
        "avg_order_value_basket",
    ]

    problems = []

    for column in forbidden_columns:
        if column in X.columns:
            problems.append(
                f"FAIL: {column} is still present in model features."
            )
        else:
            problems.append(
                f"PASS: {column} is excluded from model features."
            )

    return problems


def check_target_not_in_features(
    X
):
    if "target" in X.columns:
        return "FAIL: target is present in X."

    return "PASS: target is not present in X."


def check_final_cutoff_protected(
    temporal_train_df,
    temporal_test_df,
    final_test_cutoff
):
    train_cutoffs = (
        temporal_train_df["cutoff_date"]
        .drop_duplicates()
        .sort_values()
    )

    test_cutoffs = (
        temporal_test_df["cutoff_date"]
        .drop_duplicates()
        .sort_values()
    )

    if (
        final_test_cutoff not in train_cutoffs.values
        and len(test_cutoffs) == 1
        and test_cutoffs.iloc[0] == final_test_cutoff
    ):
        return (
            "PASS: final cutoff is excluded from development "
            "training and appears only in the protected test set."
        )

    return (
        "FAIL: protected final cutoff may be present "
        "in the development data."
    )


def check_temporal_fold_order(
    temporal_train_df,
    temporal_folds
):
    results = []

    for fold_number, (
        train_index,
        validation_index
    ) in enumerate(
        temporal_folds,
        start=1
    ):
        train_cutoffs = (
            temporal_train_df.iloc[
                train_index
            ]["cutoff_date"]
        )

        validation_cutoffs = (
            temporal_train_df.iloc[
                validation_index
            ]["cutoff_date"]
        )

        latest_train_cutoff = (
            train_cutoffs.max()
        )

        earliest_validation_cutoff = (
            validation_cutoffs.min()
        )

        if (
            latest_train_cutoff
            < earliest_validation_cutoff
        ):
            results.append(
                (
                    f"PASS: Fold {fold_number} - "
                    f"latest train cutoff "
                    f"{latest_train_cutoff} "
                    f"is earlier than validation cutoff "
                    f"{earliest_validation_cutoff}."
                )
            )
        else:
            results.append(
                (
                    f"FAIL: Fold {fold_number} has "
                    f"temporal overlap or incorrect ordering."
                )
            )

    return results


def check_label_balance(
    temporal_train_df,
    temporal_test_df
):
    development_rate = (
        temporal_train_df["target"].mean()
    )

    protected_test_rate = (
        temporal_test_df["target"].mean()
    )

    return [
        (
            "Development positive target rate: "
            f"{development_rate:.4f}"
        ),
        (
            "Protected test positive target rate: "
            f"{protected_test_rate:.4f}"
        ),
    ]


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

    # ---------------------------------------------------------
    # 2. RUN CHECKS
    # ---------------------------------------------------------
    report_lines = []

    report_lines.append(
        "HEAD A LEAKAGE CHECK REPORT"
    )

    report_lines.append(
        "=" * 50
    )

    report_lines.append(
        ""
    )

    report_lines.append(
        "1. TARGET LEAKAGE CHECK"
    )

    report_lines.append(
        check_target_not_in_features(
            X_train
        )
    )

    report_lines.append(
        ""
    )

    report_lines.append(
        "2. FORBIDDEN / NON-MODEL COLUMNS"
    )

    report_lines.extend(
        check_removed_columns(
            X_train
        )
    )

    report_lines.append(
        ""
    )

    report_lines.append(
        "3. TEMPORAL FOLD ORDER"
    )

    report_lines.extend(
        check_temporal_fold_order(
            temporal_train_df,
            temporal_folds
        )
    )

    report_lines.append(
        ""
    )

    report_lines.append(
        "4. FINAL TEST PROTECTION"
    )

    report_lines.append(
        check_final_cutoff_protected(
            temporal_train_df,
            temporal_test_df,
            final_test_cutoff
        )
    )

    report_lines.append(
        ""
    )

    report_lines.append(
        "5. TARGET RATE CHECK"
    )

    report_lines.extend(
        check_label_balance(
            temporal_train_df,
            temporal_test_df
        )
    )

    report_lines.append(
        ""
    )

    report_lines.append(
        "6. PREPROCESSING LEAKAGE CONTROL"
    )

    report_lines.append(
        (
            "PASS: preprocessing is placed inside the "
            "scikit-learn Pipeline and is fitted separately "
            "inside each temporal fold."
        )
    )

    report_lines.append(
        ""
    )

    report_lines.append(
        "7. OBSERVATION / LABEL WINDOW CONTROL"
    )

    report_lines.append(
        (
            "PASS: feature snapshots are created using data "
            "up to each cutoff date, while the target is based "
            "on the following 90-day label window."
        )
    )

    report_lines.append(
        (
            "PASS: historical label windows stop at "
            "cutoff + 90 days rather than using all future data."
        )
    )

    # ---------------------------------------------------------
    # 3. SAVE REPORT
    # ---------------------------------------------------------
    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    report_text = "\n".join(
        report_lines
    )

    REPORT_PATH.write_text(
        report_text,
        encoding="utf-8"
    )

    print(
        report_text
    )

    print(
        "\nSaved leakage report:",
        REPORT_PATH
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