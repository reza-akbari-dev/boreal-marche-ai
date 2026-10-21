import os
import sqlite3

import pandas as pd
import psycopg


DATABASE_URL = os.getenv(
    "DATABASE_URL"
)

SQLITE_PATH = (
    "data/logs/predictions.db"
)


def load_predictions():
    query = """
        SELECT
            timestamp_utc,
            customer_id,
            return_probability,
            at_risk_probability,
            threshold,
            recommend_retention_offer
        FROM predictions
    """

    if DATABASE_URL:
        with psycopg.connect(
            DATABASE_URL
        ) as connection:

            return pd.read_sql(
                query,
                connection
            )

    with sqlite3.connect(
        SQLITE_PATH
    ) as connection:

        return pd.read_sql(
            query,
            connection
        )


def main():
    df = load_predictions()

    if df.empty:
        print(
            "No prediction data available."
        )
        return

    print(
        "Prediction monitoring summary"
    )

    print(
        f"Total predictions: {len(df)}"
    )

    print(
        "Average return probability:",
        round(
            df[
                "return_probability"
            ].mean(),
            4
        )
    )

    print(
        "Average at-risk probability:",
        round(
            df[
                "at_risk_probability"
            ].mean(),
            4
        )
    )

    offer_rate = (
        df[
            "recommend_retention_offer"
        ]
        .astype(bool)
        .mean()
    )

    print(
        "Retention offer rate:",
        round(
            offer_rate,
            4
        )
    )


if __name__ == "__main__":
    main()