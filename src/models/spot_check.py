from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold
)
from sklearn.dummy import DummyClassifier
import time
from sklearn.metrics import (
    average_precision_score,
    roc_auc_score,
    brier_score_loss
)
from sklearn.linear_model import LogisticRegression
from sklearn.base import clone
from pathlib import Path
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import (
    RandomForestClassifier,
    ExtraTreesClassifier
)
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import AdaBoostClassifier
import matplotlib.pyplot as plt

GOLD_PATH = Path(
    "data/gold/customer_features.parquet"
)
GOLD_PATH = Path(
    "data/gold/customer_features.parquet"
)

TEMPORAL_GOLD_PATH = Path(
    "data/gold/customer_features_temporal.parquet"
)


def load_features():
    df = pd.read_parquet(GOLD_PATH)
    return df


def prepare_model_data(df):
    y = df["target"].copy()

    columns_to_remove = [
        "Customer ID",
        "target",
        "last_purchase",
        "first_purchase",
        "cutoff_date",
        "avg_order_items",
        "avg_order_value_basket"
    ]

    X = df.drop(
        columns=columns_to_remove,
        errors="ignore"
    ).copy()

    return X, y
def build_preprocessor(X):
    categorical_features = [
        "main_country",
        "main_category"
    ]

    numeric_features = [
        column
        for column in X.columns
        if column not in categorical_features
    ]

    numeric_pipeline = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(
                    strategy="median",
                    add_indicator=True
                )
            ),
            (
                "scaler",
                StandardScaler()
            )
        ]
    )

    categorical_pipeline = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(
                    strategy="most_frequent"
                )
            ),
            (
                "encoder",
                OneHotEncoder(
                    handle_unknown="ignore"
                )
            )
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                numeric_pipeline,
                numeric_features
            ),
            (
                "categorical",
                categorical_pipeline,
                categorical_features
            )
        ]
    )

    return (
        preprocessor,
        numeric_features,
        categorical_features
    )

def create_validation_setup(X, y):
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=42
    )

    return X_train, X_test, y_train, y_test, cv

def recall_at_top_decile(y_true, scores):
    y_true = np.asarray(y_true)
    scores = np.asarray(scores)

    top_n = max(
        1,
        int(len(y_true) * 0.10)
    )

    top_indices = np.argsort(scores)[::-1][:top_n]

    positives_in_top = y_true[top_indices].sum()
    total_positives = y_true.sum()

    if total_positives == 0:
        return 0.0

    return positives_in_top / total_positives

def get_cv_splits(cv, X, y):
    if hasattr(cv, "split"):
        return cv.split(X, y)

    return cv

def evaluate_dummy_baseline(
    preprocessor,
    X_train,
    y_train,
    cv
):
    pr_auc_scores = []
    roc_auc_scores = []
    brier_scores = []
    recall_top_decile_scores = []
    fit_times = []

    for train_index, validation_index in get_cv_splits(
    cv,
    X_train,
    y_train
):
        X_fold_train = X_train.iloc[train_index]
        X_fold_val = X_train.iloc[validation_index]

        y_fold_train = y_train.iloc[train_index]
        y_fold_val = y_train.iloc[validation_index]

        dummy_pipeline = Pipeline(
            steps=[
                (
                    "preprocessor",
                    preprocessor
                ),
                (
                    "model",
                    DummyClassifier(
                        strategy="prior"
                    )
                )
            ]
        )

        start_time = time.time()

        dummy_pipeline.fit(
            X_fold_train,
            y_fold_train
        )

        fit_time = time.time() - start_time

        probabilities = dummy_pipeline.predict_proba(
            X_fold_val
        )[:, 1]

        pr_auc = average_precision_score(
            y_fold_val,
            probabilities
        )

        roc_auc = roc_auc_score(
            y_fold_val,
            probabilities
        )

        brier = brier_score_loss(
            y_fold_val,
            probabilities
        )

        recall_top = recall_at_top_decile(
            y_fold_val,
            probabilities
        )

        pr_auc_scores.append(pr_auc)
        roc_auc_scores.append(roc_auc)
        brier_scores.append(brier)
        recall_top_decile_scores.append(recall_top)
        fit_times.append(fit_time)

    print("\nDummyClassifier baseline")

    print(
        "Mean PR-AUC:",
        np.mean(pr_auc_scores)
    )

    print(
        "Mean ROC-AUC:",
        np.mean(roc_auc_scores)
    )

    print(
        "Mean Brier score:",
        np.mean(brier_scores)
    )

    print(
        "Mean Recall@Top10%:",
        np.mean(recall_top_decile_scores)
    )

    print(
        "Mean fit time:",
        np.mean(fit_times)
    )

def evaluate_business_baseline(
    X_train,
    y_train,
    cv
):
    pr_auc_scores = []
    roc_auc_scores = []
    brier_scores = []
    recall_top_decile_scores = []
    fit_times = []

    for train_index, validation_index in get_cv_splits(
        cv,
        X_train,
        y_train
    ):
        X_fold_val = X_train.iloc[validation_index]
        y_fold_val = y_train.iloc[validation_index]

        start_time = time.time()

        # Simple business rule:
        # customer purchased within last 90 days
        probabilities = (
            X_fold_val["recency"] <= 90
        ).astype(float)

        fit_time = time.time() - start_time

        pr_auc = average_precision_score(
            y_fold_val,
            probabilities
        )

        roc_auc = roc_auc_score(
            y_fold_val,
            probabilities
        )

        brier = brier_score_loss(
            y_fold_val,
            probabilities
        )

        recall_top = recall_at_top_decile(
            y_fold_val,
            probabilities
        )

        pr_auc_scores.append(pr_auc)
        roc_auc_scores.append(roc_auc)
        brier_scores.append(brier)
        recall_top_decile_scores.append(recall_top)
        fit_times.append(fit_time)

    print("\nBusiness-rule baseline")
    print("Rule: recency <= 90 days")

    print(
        "Mean PR-AUC:",
        np.mean(pr_auc_scores)
    )

    print(
        "Mean ROC-AUC:",
        np.mean(roc_auc_scores)
    )

    print(
        "Mean Brier score:",
        np.mean(brier_scores)
    )

    print(
        "Mean Recall@Top10%:",
        np.mean(recall_top_decile_scores)
    )

    print(
        "Mean fit time:",
        np.mean(fit_times)
    )

    return {
        "model": "Business Rule",
        "pr_auc": np.mean(pr_auc_scores),
        "roc_auc": np.mean(roc_auc_scores),
        "brier_score": np.mean(brier_scores),
        "recall_top_10": np.mean(
            recall_top_decile_scores
        ),
        "fit_time": np.mean(fit_times),
        "fold_pr_auc": pr_auc_scores
    }


def load_temporal_features():
    df = pd.read_parquet(
        TEMPORAL_GOLD_PATH
    )

    return df

def evaluate_model(
    model_name,
    model,
    preprocessor,
    X_train,
    y_train,
    cv
):
    pr_auc_scores = []
    roc_auc_scores = []
    brier_scores = []
    recall_top_decile_scores = []
    fit_times = []

    for train_index, validation_index in get_cv_splits(
        cv,
        X_train,
        y_train
    ):
        X_fold_train = X_train.iloc[train_index]
        X_fold_val = X_train.iloc[validation_index]

        y_fold_train = y_train.iloc[train_index]
        y_fold_val = y_train.iloc[validation_index]

        pipeline = Pipeline(
            steps=[
                (
                    "preprocessor",
                    clone(preprocessor)
                ),
                (
                    "model",
                    clone(model)
                )
            ]
        )

        start_time = time.time()

        pipeline.fit(
            X_fold_train,
            y_fold_train
        )

        fit_time = time.time() - start_time

        probabilities = pipeline.predict_proba(
            X_fold_val
        )[:, 1]

        pr_auc = average_precision_score(
            y_fold_val,
            probabilities
        )

        roc_auc = roc_auc_score(
            y_fold_val,
            probabilities
        )

        brier = brier_score_loss(
            y_fold_val,
            probabilities
        )

        recall_top = recall_at_top_decile(
            y_fold_val,
            probabilities
        )

        pr_auc_scores.append(pr_auc)
        roc_auc_scores.append(roc_auc)
        brier_scores.append(brier)
        recall_top_decile_scores.append(recall_top)
        fit_times.append(fit_time)

    print(f"\n{model_name}")

    print(
        "Mean PR-AUC:",
        np.mean(pr_auc_scores)
    )

    print(
        "Mean ROC-AUC:",
        np.mean(roc_auc_scores)
    )

    print(
        "Mean Brier score:",
        np.mean(brier_scores)
    )

    print(
        "Mean Recall@Top10%:",
        np.mean(recall_top_decile_scores)
    )

    print(
        "Mean fit time:",
        np.mean(fit_times)
    )

    return {
        "model": model_name,
        "pr_auc": np.mean(pr_auc_scores),
        "roc_auc": np.mean(roc_auc_scores),
        "brier_score": np.mean(brier_scores),
        "recall_top_10": np.mean(
            recall_top_decile_scores
        ),
        "fit_time": np.mean(fit_times),
        "fold_pr_auc": pr_auc_scores
    }

def load_temporal_features():
    df = pd.read_parquet(
        TEMPORAL_GOLD_PATH
    )

    return df

def create_temporal_validation_setup(temporal_df):
    cutoff_dates = sorted(
        temporal_df["cutoff_date"].unique()
    )

    final_test_cutoff = cutoff_dates[-1]

    development_df = temporal_df[
        temporal_df["cutoff_date"] < final_test_cutoff
    ].copy()

    test_df = temporal_df[
        temporal_df["cutoff_date"] == final_test_cutoff
    ].copy()

    development_df.reset_index(
        drop=True,
        inplace=True
    )

    test_df.reset_index(
        drop=True,
        inplace=True
    )

    development_cutoffs = sorted(
        development_df["cutoff_date"].unique()
    )

    temporal_folds = []

    for validation_cutoff in development_cutoffs[1:]:

        train_index = development_df.index[
            development_df["cutoff_date"]
            < validation_cutoff
        ].to_numpy()

        validation_index = development_df.index[
            development_df["cutoff_date"]
            == validation_cutoff
        ].to_numpy()

        temporal_folds.append(
            (
                train_index,
                validation_index
            )
        )

    return (
        development_df,
        test_df,
        temporal_folds,
        final_test_cutoff
    )

if __name__ == "__main__":
    # ---------------------------------------------------------
    # 1. LOAD STANDARD GOLD DATASET
    # ---------------------------------------------------------
    df = load_features()

    print("Rows:", len(df))
    print("Total columns:", len(df.columns))

    X, y = prepare_model_data(df)

    preprocessor, numeric_features, categorical_features = (
        build_preprocessor(X)
    )

    # ---------------------------------------------------------
    # 2. RANDOM VALIDATION
    #    Supplementary comparison only
    # ---------------------------------------------------------
    X_train, X_test, y_train, y_test, cv = (
        create_validation_setup(X, y)
    )

    evaluate_dummy_baseline(
        preprocessor,
        X_train,
        y_train,
        cv
    )

    evaluate_business_baseline(
        X_train,
        y_train,
        cv
    )

    logistic_model = LogisticRegression(
        max_iter=1000,
        random_state=42
    )

    evaluate_model(
        "Logistic Regression",
        logistic_model,
        preprocessor,
        X_train,
        y_train,
        cv
    )

    # ---------------------------------------------------------
    # 3. LOAD TEMPORAL DATASET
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

    X_temporal_train, y_temporal_train = (
        prepare_model_data(
            temporal_train_df
        )
    )

    X_temporal_test, y_temporal_test = (
        prepare_model_data(
            temporal_test_df
        )
    )

    temporal_preprocessor, _, _ = (
        build_preprocessor(
            X_temporal_train
        )
    )

    print("\n==============================")
    print("TEMPORAL VALIDATION RESULTS")
    print("==============================")

    # ---------------------------------------------------------
    # 4. TEMPORAL BASELINES
    # ---------------------------------------------------------
    evaluate_dummy_baseline(
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    evaluate_business_baseline(
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 5. MODEL 1 - LOGISTIC REGRESSION
    # ---------------------------------------------------------
    temporal_logistic_model = LogisticRegression(
        max_iter=1000,
        random_state=42
    )

    logistic_result = evaluate_model(
        "Logistic Regression - Temporal",
        temporal_logistic_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 6. MODEL 2 - DECISION TREE
    # ---------------------------------------------------------
    decision_tree_model = DecisionTreeClassifier(
        random_state=42
    )

    decision_tree_result = evaluate_model(
        "Decision Tree - Temporal",
        decision_tree_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 7. MODEL 3 - RANDOM FOREST
    # ---------------------------------------------------------
    random_forest_model = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        n_jobs=-1
    )

    random_forest_result = evaluate_model(
        "Random Forest - Temporal",
        random_forest_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 8. MODEL 4 - EXTRA TREES
    # ---------------------------------------------------------
    extra_trees_model = ExtraTreesClassifier(
        n_estimators=200,
        random_state=42,
        n_jobs=-1
    )

    extra_trees_result = evaluate_model(
        "Extra Trees - Temporal",
        extra_trees_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 9. MODEL 5 - GRADIENT BOOSTING
    # ---------------------------------------------------------
    gradient_boosting_model = GradientBoostingClassifier(
        random_state=42
    )

    gradient_boosting_result = evaluate_model(
        "Gradient Boosting - Temporal",
        gradient_boosting_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 10. MODEL 6 - HIST GRADIENT BOOSTING
    # ---------------------------------------------------------
    hist_gradient_boosting_model = (
        HistGradientBoostingClassifier(
            random_state=42
        )
    )

    hist_gradient_boosting_result = evaluate_model(
        "Hist Gradient Boosting - Temporal",
        hist_gradient_boosting_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 11. MODEL 7 - KNN
    # ---------------------------------------------------------
    knn_model = KNeighborsClassifier(
        n_neighbors=15
    )

    knn_result = evaluate_model(
        "KNN - Temporal",
        knn_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    # ---------------------------------------------------------
    # 12. MODEL 8 - ADABOOST
    # ---------------------------------------------------------
    adaboost_model = AdaBoostClassifier(
        n_estimators=100,
        random_state=42
    )

    adaboost_result = evaluate_model(
        "AdaBoost - Temporal",
        adaboost_model,
        temporal_preprocessor,
        X_temporal_train,
        y_temporal_train,
        temporal_folds
    )

    model_results = [
    logistic_result,
    decision_tree_result,
    random_forest_result,
    extra_trees_result,
    gradient_boosting_result,
    hist_gradient_boosting_result,
    knn_result,
    adaboost_result
    ]

    comparison_df = pd.DataFrame(model_results)

    comparison_df = comparison_df[
        [
            "model",
            "pr_auc",
            "roc_auc",
            "brier_score",
            "recall_top_10",
            "fit_time"
        ]
    ]

    comparison_df = comparison_df.sort_values(
        by="pr_auc",
        ascending=False
    )

    print("\n==============================")
    print("MODEL COMPARISON")
    print("==============================")

    print(
        comparison_df.to_string(
            index=False
        )
    )

    # ---------------------------------------------------------
    # FOLD-LEVEL PR-AUC RESULTS
    # ---------------------------------------------------------
    fold_rows = []

    for result in model_results:
        model_name = result["model"].replace(
            " - Temporal",
            ""
        )

        for fold_number, score in enumerate(
            result["fold_pr_auc"],
            start=1
        ):
            fold_rows.append(
                {
                    "model": model_name,
                    "fold": fold_number,
                    "pr_auc": score
                }
            )


    # Create dataframe AFTER all models are collected
    fold_scores_df = pd.DataFrame(
        fold_rows
    )

    print("\n==============================")
    print("FOLD-LEVEL PR-AUC")
    print("==============================")

    print(
        fold_scores_df.to_string(
            index=False
        )
    )


    # ---------------------------------------------------------
    # PR-AUC BOXPLOT
    # ---------------------------------------------------------
    models = fold_scores_df["model"].unique()

    boxplot_data = [
        fold_scores_df[
            fold_scores_df["model"] == model
        ]["pr_auc"].values
        for model in models
    ]

    plt.figure(
        figsize=(12, 6)
    )

    plt.boxplot(
        boxplot_data,
        tick_labels=models
    )

    plt.title(
        "Temporal Validation PR-AUC by Model"
    )

    plt.ylabel(
        "PR-AUC"
    )

    plt.xlabel(
        "Model"
    )

    plt.xticks(
        rotation=45,
        ha="right"
    )

    plt.tight_layout()


    # ---------------------------------------------------------
    # SAVE REPORT FILES
    # ---------------------------------------------------------
    reports_path = Path(
        "reports/models"
    )

    reports_path.mkdir(
        parents=True,
        exist_ok=True
    )

    plt.savefig(
        reports_path / "temporal_pr_auc_boxplot.png",
        dpi=150
    )

    plt.close()

    comparison_df.to_csv(
        reports_path / "temporal_model_comparison.csv",
        index=False
    )

    fold_scores_df.to_csv(
        reports_path / "temporal_fold_scores.csv",
        index=False
    )

    print(
        "\nBoxplot saved to:"
    )

    print(
        reports_path
        / "temporal_pr_auc_boxplot.png"
    )


    # ---------------------------------------------------------
    # 13. TEMPORAL DATASET INFORMATION
    # ---------------------------------------------------------
    print("\n==============================")
    print("TEMPORAL MODEL DATA")
    print("==============================")

    print(
        "Development rows:",
        len(X_temporal_train)
    )

    print(
        "Protected test rows:",
        len(X_temporal_test)
    )

    print(
        "Temporal validation folds:",
        len(temporal_folds)
    )

    print(
        "Protected test cutoff:",
        final_test_cutoff
    )

    print(
        "Model features:",
        X_temporal_train.shape[1]
    )

    # ---------------------------------------------------------
    # 14. STANDARD DATASET INFORMATION
    # ---------------------------------------------------------
    print("\nTraining rows:")
    print(len(X_train))

    print("\nTest rows:")
    print(len(X_test))

    print("\nTraining target distribution:")
    print(y_train.value_counts())

    print("\nTest target distribution:")
    print(y_test.value_counts())

    print("\nCross-validation folds:")
    print(cv.get_n_splits())

    print("\nNumeric features:")
    print(len(numeric_features))
    print(numeric_features)

    print("\nCategorical features:")
    print(len(categorical_features))
    print(categorical_features)

    print("\nModel rows:")
    print(len(X))

    print("\nModel features:")
    print(len(X.columns))

    print("\nFeature names:")
    print(X.columns.tolist())

    print("\nTarget distribution:")
    print(y.value_counts())

    print("\nData types:")
    print(X.dtypes)

    print("\nMissing values:")
    print(X.isna().sum())