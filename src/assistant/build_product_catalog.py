from pathlib import Path

import pandas as pd


SILVER_PATH = Path(
    "data/silver/retail_clean.parquet"
)

OUTPUT_PATH = Path(
    "data/gold/product_catalog.parquet"
)

CSV_OUTPUT_PATH = Path(
    "data/gold/product_catalog.csv"
)


if __name__ == "__main__":
    print(
        "Loading cleaned retail data..."
    )

    df = pd.read_parquet(
        SILVER_PATH
    )

    print(
        "Rows loaded:",
        len(df)
    )

    # ---------------------------------------------------------
    # BUILD ONE ROW PER PRODUCT
    # ---------------------------------------------------------
    catalog = (
        df[
            [
                "StockCode",
                "Description",
                "Price"
            ]
        ]
        .copy()
    )

    catalog[
        "StockCode"
    ] = catalog[
        "StockCode"
    ].astype(str)

    # Most recent / representative description per StockCode.
    catalog = (
        catalog
        .sort_values(
            by="StockCode"
        )
        .groupby(
            "StockCode",
            as_index=False
        )
        .agg(
            Description=(
                "Description",
                "last"
            ),
            average_price=(
                "Price",
                "mean"
            ),
            min_price=(
                "Price",
                "min"
            ),
            max_price=(
                "Price",
                "max"
            )
        )
    )

    # Round prices for readability.
    for column in [
        "average_price",
        "min_price",
        "max_price"
    ]:
        catalog[column] = (
            catalog[column]
            .round(2)
        )

    # ---------------------------------------------------------
    # SAVE
    # ---------------------------------------------------------
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    catalog.to_parquet(
        OUTPUT_PATH,
        index=False
    )

    catalog.to_csv(
        CSV_OUTPUT_PATH,
        index=False
    )

    print("\n==============================")
    print("PRODUCT CATALOG")
    print("==============================")

    print(
        "Products:",
        len(catalog)
    )

    print(
        "\nSample:"
    )

    print(
        catalog.head(10)
        .to_string(
            index=False
        )
    )

    print("\nSaved:")
    print(OUTPUT_PATH)
    print(CSV_OUTPUT_PATH)