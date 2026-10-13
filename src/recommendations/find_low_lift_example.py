from pathlib import Path

import pandas as pd

from mlxtend.frequent_patterns import (
    fpgrowth,
    association_rules
)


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
        .assign(value=1)
        .pivot_table(
            index="Invoice",
            columns="StockCode",
            values="value",
            fill_value=0
        )
        .astype(bool)
    )

    return df, basket


def build_description_lookup(df):
    return (
        df[
            [
                "StockCode",
                "Description"
            ]
        ]
        .drop_duplicates(
            subset="StockCode"
        )
        .set_index(
            "StockCode"
        )["Description"]
        .to_dict()
    )


if __name__ == "__main__":
    df, basket = (
        load_basket_dataframe()
    )

    print(
        "Basket shape:",
        basket.shape
    )

    # Use a lower support so we can inspect
    # a wider range of possible rules.
    frequent_itemsets = fpgrowth(
        basket,
        min_support=0.01,
        use_colnames=True,
        max_len=3
    )

    rules = association_rules(
        frequent_itemsets,
        metric="confidence",
        min_threshold=0.40,
        num_itemsets=len(basket)
    )

    # High confidence rules
    high_confidence = rules[
        rules["confidence"] >= 0.50
    ].copy()

    # Among high-confidence rules,
    # find the ones with the LOWEST lift.
    high_confidence = (
        high_confidence
        .sort_values(
            by=[
                "lift",
                "confidence"
            ],
            ascending=[
                True,
                False
            ]
        )
    )

    description_lookup = (
        build_description_lookup(
            df
        )
    )

    def descriptions(itemset):
        return [
            description_lookup.get(
                item,
                str(item)
            )
            for item in itemset
        ]

    high_confidence[
        "antecedent_products"
    ] = high_confidence[
        "antecedents"
    ].apply(
        descriptions
    )

    high_confidence[
        "consequent_products"
    ] = high_confidence[
        "consequents"
    ].apply(
        descriptions
    )

    result = high_confidence[
        [
            "antecedent_products",
            "consequent_products",
            "support",
            "confidence",
            "lift"
        ]
    ]

    print("\n==============================")
    print("HIGH CONFIDENCE / LOW LIFT")
    print("==============================")

    print(
        result.head(15)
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

    output_path = (
        output_dir
        / "high_confidence_low_lift.csv"
    )

    result.to_csv(
        output_path,
        index=False
    )

    print(
        "\nSaved:",
        output_path
    )