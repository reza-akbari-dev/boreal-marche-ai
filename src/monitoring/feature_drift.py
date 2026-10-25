import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp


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


def calculate_psi(
    reference: np.ndarray,
    current: np.ndarray,
    bins: int = 10
) -> float:
    reference = np.asarray(
        reference,
        dtype=float
    )

    current = np.asarray(
        current,
        dtype=float
    )

    quantiles = np.linspace(
        0,
        1,
        bins + 1
    )

    breakpoints = np.quantile(
        reference,
        quantiles
    )

    breakpoints = np.unique(
        breakpoints
    )

    if len(breakpoints) < 3:
        return 0.0

    reference_counts, _ = np.histogram(
        reference,
        bins=breakpoints
    )

    current_counts, _ = np.histogram(
        current,
        bins=breakpoints
    )

    reference_ratio = (
        reference_counts
        / max(
            reference_counts.sum(),
            1
        )
    )

    current_ratio = (
        current_counts
        / max(
            current_counts.sum(),
            1
        )
    )

    epsilon = 1e-6

    reference_ratio = np.clip(
        reference_ratio,
        epsilon,
        None
    )

    current_ratio = np.clip(
        current_ratio,
        epsilon,
        None
    )

    psi = np.sum(
        (
            current_ratio
            - reference_ratio
        )
        * np.log(
            current_ratio
            / reference_ratio
        )
    )

    return float(
        psi
    )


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


def calculate_feature_drift():
    current_rows = load_current_features()

    if len(current_rows) < MIN_CURRENT_ROWS:
        return {
            "status":
                "insufficient_data",
            "current_rows":
                len(current_rows),
            "minimum_required":
                MIN_CURRENT_ROWS,
            "features": []
        }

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

    current_df = pd.DataFrame(
        current_rows
    )

    results = []

    for feature in current_df.columns:
        if feature not in reference_df.columns:
            continue

        if not pd.api.types.is_numeric_dtype(
            reference_df[feature]
        ):
            continue

        reference = (
            pd.to_numeric(
                reference_df[feature],
                errors="coerce"
            )
            .dropna()
            .to_numpy()
        )

        current = (
            pd.to_numeric(
                current_df[feature],
                errors="coerce"
            )
            .dropna()
            .to_numpy()
        )

        if (
            len(reference) == 0
            or len(current) == 0
        ):
            continue

        psi = calculate_psi(
            reference,
            current
        )

        ks_result = ks_2samp(
            reference,
            current
        )

        ks_statistic = float(
            ks_result.statistic
        )

        ks_pvalue = float(
            ks_result.pvalue
        )

        if (
            psi >= 0.25
            or ks_statistic >= 0.20
        ):
            status = "red"

        elif (
            psi >= 0.10
            or ks_statistic >= 0.10
        ):
            status = "yellow"

        else:
            status = "green"

        results.append(
            {
                "feature": feature,
                "psi": psi,
                "ks_statistic":
                    ks_statistic,
                "ks_pvalue":
                    ks_pvalue,
                "status": status
            }
        )

    return {
        "status": "ok",
        "current_rows":
            len(current_rows),
        "minimum_required":
            MIN_CURRENT_ROWS,
        "features":
            results
    }

