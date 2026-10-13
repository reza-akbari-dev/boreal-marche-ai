import time
from pathlib import Path

import pandas as pd

from mlxtend.frequent_patterns import (
    fpgrowth,
    association_rules
)


SILVER_PATH = Path(
    "data/silver/retail_clean.parquet"
)

OUTPUT_DIR = Path(
    "reports/recommendations"
)


SUPPORT_VALUES = [
    0.01,
    0.015,
    0.02,
    0.03
]

CONFIDENCE_VALUES = [
    0.20,
    0.30,
    0.40,
    0.50
]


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

    # ---------------------------------------------------------
    # 1. MINE ONCE AT LOWEST SUPPORT
    # ---------------------------------------------------------
    minimum_support = min(
        SUPPORT_VALUES
    )

    print(
        "\nMining frequent itemsets at support:",
        minimum_support
    )

    start_time = time.time()

    all_itemsets = fpgrowth(
        basket,
        min_support=minimum_support,
        use_colnames=True,
        max_len=3
    )

    mining_time = (
        time.time()
        - start_time
    )

    print(
        "Total frequent itemsets:",
        len(all_itemsets)
    )

    print(
        "Mining runtime:",
        f"{mining_time:.2f} seconds"
    )

    # ---------------------------------------------------------
    # 2. SUPPORT / CONFIDENCE SWEEP
    # ---------------------------------------------------------
    results = []

    for support in SUPPORT_VALUES:
        itemsets = (
            all_itemsets[
                all_itemsets[
                    "support"
                ] >= support
            ]
            .copy()
        )

        for confidence in CONFIDENCE_VALUES:
            if len(itemsets) == 0:
                rule_count = 0
                lift_over_1 = 0
                average_lift = 0
            else:
                rules = association_rules(
                    itemsets,
                    metric="confidence",
                    min_threshold=confidence,
                    num_itemsets=len(basket)
                )

                rule_count = len(
                    rules
                )

                if rule_count > 0:
                    lift_over_1 = (
                        rules["lift"] > 1
                    ).sum()

                    average_lift = (
                        rules["lift"].mean()
                    )
                else:
                    lift_over_1 = 0
                    average_lift = 0

            results.append(
                {
                    "min_support": support,
                    "min_confidence": confidence,
                    "itemset_count": len(
                        itemsets
                    ),
                    "rule_count": rule_count,
                    "rules_lift_above_1": (
                        lift_over_1
                    ),
                    "average_lift": (
                        average_lift
                    )
                }
            )

            print(
                f"Support={support:.3f} | "
                f"Confidence={confidence:.2f} | "
                f"Itemsets={len(itemsets)} | "
                f"Rules={rule_count} | "
                f"Lift>1={lift_over_1}"
            )

    # ---------------------------------------------------------
    # 3. SAVE RESULTS
    # ---------------------------------------------------------
    results_df = pd.DataFrame(
        results
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        OUTPUT_DIR
        / "support_confidence_sweep.csv"
    )

    results_df.to_csv(
        output_path,
        index=False
    )

    print("\n==============================")
    print("SWEEP RESULTS")
    print("==============================")

    print(
        results_df.to_string(
            index=False
        )
    )

    print(
        "\nSaved:",
        output_path
    )