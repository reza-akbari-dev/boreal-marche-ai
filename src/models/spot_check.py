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

GOLD_PATH = Path(
    "data/gold/customer_features.parquet"
)


def load_features():
    df = pd.read_parquet(GOLD_PATH)
    return df


def prepare_model_data(df):
    # Target
    y = df["target"].copy()

    # Columns that should not be model inputs
    columns_to_remove = [
        "Customer ID",
        "target",
        "last_purchase",
        "first_purchase",

        # Duplicate information
        "avg_order_items",
        "avg_order_value_basket"
    ]

    X = df.drop(
        columns=columns_to_remove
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

    for train_index, val_index in cv.split(
        X_train,
        y_train
    ):
        X_fold_train = X_train.iloc[train_index]
        X_fold_val = X_train.iloc[val_index]

        y_fold_train = y_train.iloc[train_index]
        y_fold_val = y_train.iloc[val_index]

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

    for train_index, val_index in cv.split(
        X_train,
        y_train
    ):
        X_fold_val = X_train.iloc[val_index]
        y_fold_val = y_train.iloc[val_index]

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

    for train_index, val_index in cv.split(
        X_train,
        y_train
    ):
        X_fold_train = X_train.iloc[train_index]
        X_fold_val = X_train.iloc[val_index]

        y_fold_train = y_train.iloc[train_index]
        y_fold_val = y_train.iloc[val_index]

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

if __name__ == "__main__":
    df = load_features()

    print("Rows:", len(df))
    print("Total columns:", len(df.columns))

    X, y = prepare_model_data(df)

    preprocessor, numeric_features, categorical_features = (
    build_preprocessor(X)
    )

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