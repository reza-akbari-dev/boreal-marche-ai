import argparse
import json
import os
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import average_precision_score
from sklearn.pipeline import Pipeline

from spot_check import (
    create_temporal_validation_setup,
    prepare_model_data,
    build_preprocessor,
)


def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--train-data",
        type=str,
        default=None,
    )

    parser.add_argument(
        "--model-dir",
        type=str,
        default=os.environ.get(
            "SM_MODEL_DIR",
            "models/sagemaker"
        ),
    )

    parser.add_argument(
        "--n-estimators",
        type=int,
        default=113,
    )

    parser.add_argument(
        "--learning-rate",
        type=float,
        default=0.07362749272194012,
    )

    parser.add_argument(
        "--max-depth",
        type=int,
        default=2,
    )

    parser.add_argument(
        "--min-samples-split",
        type=int,
        default=20,
    )

    parser.add_argument(
        "--min-samples-leaf",
        type=int,
        default=9,
    )

    return parser.parse_args()


def resolve_training_file(args):
    if args.train_data:
        return Path(args.train_data)

    channel = os.environ.get(
        "SM_CHANNEL_TRAIN"
    )

    if channel:
        channel_path = Path(channel)

        parquet_files = list(
            channel_path.glob("*.parquet")
        )

        if not parquet_files:
            raise FileNotFoundError(
                "No parquet file found in "
                "SM_CHANNEL_TRAIN."
            )

        return parquet_files[0]

    return Path(
        "data/gold/"
        "customer_features_temporal.parquet"
    )


def main():
    args = parse_args()

    training_file = resolve_training_file(
        args
    )

    print(
        "Training data:",
        training_file
    )

    temporal_df = pd.read_parquet(
        training_file
    )

    (
        temporal_train_df,
        temporal_test_df,
        _,
        final_test_cutoff,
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

    model = GradientBoostingClassifier(
        n_estimators=args.n_estimators,
        learning_rate=args.learning_rate,
        max_depth=args.max_depth,
        min_samples_split=args.min_samples_split,
        min_samples_leaf=args.min_samples_leaf,
        random_state=42,
    )

    pipeline = Pipeline(
        steps=[
            (
                "preprocessor",
                preprocessor,
            ),
            (
                "model",
                model,
            ),
        ]
    )

    pipeline.fit(
        X_train,
        y_train
    )

    probabilities = (
        pipeline.predict_proba(
            X_test
        )[:, 1]
    )

    pr_auc = average_precision_score(
        y_test,
        probabilities
    )

    print(
        "Test PR-AUC:",
        pr_auc
    )

    model_dir = Path(
        args.model_dir
    )

    model_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    model_path = (
        model_dir
        / "model.joblib"
    )

    joblib.dump(
        pipeline,
        model_path
    )

    metadata = {
        "test_pr_auc":
            float(pr_auc),

        "final_test_cutoff":
            str(final_test_cutoff),

        "training_rows":
            len(X_train),

        "test_rows":
            len(X_test),

        "parameters": {
            "n_estimators":
                args.n_estimators,

            "learning_rate":
                args.learning_rate,

            "max_depth":
                args.max_depth,

            "min_samples_split":
                args.min_samples_split,

            "min_samples_leaf":
                args.min_samples_leaf,
        },
    }

    metadata_path = (
        model_dir
        / "training_metadata.json"
    )

    metadata_path.write_text(
        json.dumps(
            metadata,
            indent=2
        ),
        encoding="utf-8"
    )

    print(
        "Model saved to:",
        model_path
    )


if __name__ == "__main__":
    main()