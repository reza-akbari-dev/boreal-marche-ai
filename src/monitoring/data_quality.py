import json
import sqlite3
from pathlib import Path

import pandas as pd


DB_PATH = Path(
    "data/logs/predictions.db"
)

FEATURES_PATH = Path(
    "data/gold/customer_features_temporal.parquet"
)

REFERENCE_CUTOFF = (
    "2011-03-01 00:00:00"
)

MIN_CURRENT_ROWS = 20


def load_current_features():
    if not DB_PATH.exists():
        return []

    rows = []

    with sqlite3.connect(
        DB_PATH
    ) as connection:

        records = connection.execute(
            """
            SELECT event_json
            FROM predictions
            WHERE event_json IS NOT NULL
            ORDER BY id DESC
            """
        ).fetchall()

    for record in records:
        try:
            event = json.loads(
                record[0]
            )
        except Exception:
            continue

        features = event.get(
            "features"
        )

        if features:
            rows.append(
                features
            )

    return rows


def calculate_data_quality():
    current_rows = load_current_features()

    if len(current_rows) < MIN_CURRENT_ROWS:
        return {
            "status": "insufficient_data",
            "current_rows": len(current_rows),
            "minimum_required": MIN_CURRENT_ROWS,
            "missing_rate": 0.0,
            "out_of_range_rate": 0.0
        }

    current_df = pd.DataFrame(
        current_rows
    )

    reference_df = pd.read_parquet(
        FEATURES_PATH
    )

    reference_df[
        "cutoff_date"
    ] = reference_df[
        "cutoff_date"
    ].astype(str)

    reference_df = reference_df[
        reference_df[
            "cutoff_date"
        ] == REFERENCE_CUTOFF
    ]

    missing_rate = float(
        current_df.isna().mean().mean()
    )

    total_numeric_values = 0
    out_of_range_values = 0

    for feature in current_df.columns:
        if feature not in reference_df.columns:
            continue

        if not pd.api.types.is_numeric_dtype(
            reference_df[feature]
        ):
            continue

        reference = pd.to_numeric(
            reference_df[feature],
            errors="coerce"
        ).dropna()

        current = pd.to_numeric(
            current_df[feature],
            errors="coerce"
        ).dropna()

        if (
            reference.empty
            or current.empty
        ):
            continue

        reference_min = reference.min()
        reference_max = reference.max()

        out_of_range_values += int(
            (
                (current < reference_min)
                | (current > reference_max)
            ).sum()
        )

        total_numeric_values += len(
            current
        )

    if total_numeric_values == 0:
        out_of_range_rate = 0.0
    else:
        out_of_range_rate = (
            out_of_range_values
            / total_numeric_values
        )

    if (
        missing_rate >= 0.05
        or out_of_range_rate >= 0.10
    ):
        status = "red"

    elif (
        missing_rate >= 0.01
        or out_of_range_rate >= 0.05
    ):
        status = "yellow"

    else:
        status = "green"

    return {
        "status": status,
        "current_rows":
            len(current_rows),
        "minimum_required":
            MIN_CURRENT_ROWS,
        "missing_rate":
            missing_rate,
        "out_of_range_rate":
            out_of_range_rate
    }