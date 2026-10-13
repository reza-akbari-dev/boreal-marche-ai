import time
from pathlib import Path

import pandas as pd

from mlxtend.frequent_patterns import fpgrowth


SILVER_PATH = Path(
    "data/silver/retail_clean.parquet"
)


def load_basket_dataframe():
    df = pd.read_parquet(
        SILVER_PATH
    )

    basket = (
        df[
            [
                "Invoice",
                "StockCode"
            ]
        ]
        .drop_duplicates()
        .assign(
            value=1
        )
        .pivot_table(
            index="Invoice",
            columns="StockCode",
            values="value",
            fill_value=0
        )
        .astype(bool)
    )

    return basket


if __name__ == "__main__":
    print(
        "Loading basket dataframe..."
    )

    basket = load_basket_dataframe()

    print(
        "Basket shape:",
        basket.shape
    )

    print(
        "Starting FP-Growth..."
    )

    start_time = time.time()

    frequent_itemsets = fpgrowth(
        basket,
        min_support=0.02,
        use_colnames=True,
        max_len=3
    )

    elapsed_time = (
        time.time()
        - start_time
    )

    frequent_itemsets = (
        frequent_itemsets
        .sort_values(
            by="support",
            ascending=False
        )
    )

    print("\n==============================")
    print("FP-GROWTH RESULTS")
    print("==============================")

    print(
        "Frequent itemsets:",
        len(frequent_itemsets)
    )

    print(
        "Runtime:",
        f"{elapsed_time:.2f} seconds"
    )

    print("\nTop 20 itemsets:")

    print(
        frequent_itemsets
        .head(20)
        .to_string(
            index=False
        )
    )

    output_dir = Path(
        "reports/recommendations"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    frequent_itemsets.to_csv(
        output_dir
        / "fpgrowth_frequent_itemsets.csv",
        index=False
    )

    print(
        "\nSaved:",
        output_dir
        / "fpgrowth_frequent_itemsets.csv"
    )