from pathlib import Path

import json
import pandas as pd

from mlxtend.frequent_patterns import (
    fpgrowth,
    association_rules
)


SILVER_PATH = Path(
    "data/silver/retail_clean.parquet"
)

OUTPUT_DIR = Path(
    "data/gold/recommendations"
)

REPORT_DIR = Path(
    "reports/recommendations"
)

MIN_SUPPORT = 0.015
MIN_CONFIDENCE = 0.40
MIN_LIFT = 1.0


def load_data():
    return pd.read_parquet(
        SILVER_PATH
    )


def build_basket(df):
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

    return basket


def build_description_lookup(df):
    lookup = (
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

    return lookup


def itemset_to_list(itemset):
    return [
        str(item)
        for item in itemset
    ]


def itemset_to_descriptions(
    itemset,
    description_lookup
):
    return [
        description_lookup.get(
            item,
            str(item)
        )
        for item in itemset
    ]


if __name__ == "__main__":
    # ---------------------------------------------------------
    # 1. LOAD DATA
    # ---------------------------------------------------------
    df = load_data()

    basket = build_basket(
        df
    )

    print(
        "Basket shape:",
        basket.shape
    )

    # ---------------------------------------------------------
    # 2. FP-GROWTH
    # ---------------------------------------------------------
    frequent_itemsets = fpgrowth(
        basket,
        min_support=MIN_SUPPORT,
        use_colnames=True,
        max_len=3
    )

    print(
        "Frequent itemsets:",
        len(frequent_itemsets)
    )

    # ---------------------------------------------------------
    # 3. ASSOCIATION RULES
    # ---------------------------------------------------------
    rules = association_rules(
        frequent_itemsets,
        metric="confidence",
        min_threshold=MIN_CONFIDENCE,
        num_itemsets=len(basket)
    )

    # Keep useful positive associations
    rules = rules[
        rules["lift"] > MIN_LIFT
    ].copy()

    rules = rules.sort_values(
        by=[
            "lift",
            "confidence"
        ],
        ascending=False
    )

    print(
        "Final rules:",
        len(rules)
    )

    # ---------------------------------------------------------
    # 4. ADD READABLE PRODUCT DESCRIPTIONS
    # ---------------------------------------------------------
    description_lookup = (
        build_description_lookup(
            df
        )
    )

    rules[
        "antecedent_codes"
    ] = rules[
        "antecedents"
    ].apply(
        itemset_to_list
    )

    rules[
        "consequent_codes"
    ] = rules[
        "consequents"
    ].apply(
        itemset_to_list
    )

    rules[
        "antecedent_products"
    ] = rules[
        "antecedents"
    ].apply(
        lambda itemset:
        itemset_to_descriptions(
            itemset,
            description_lookup
        )
    )

    rules[
        "consequent_products"
    ] = rules[
        "consequents"
    ].apply(
        lambda itemset:
        itemset_to_descriptions(
            itemset,
            description_lookup
        )
    )

    # ---------------------------------------------------------
    # 5. SELECT OUTPUT COLUMNS
    # ---------------------------------------------------------
    final_rules = rules[
        [
            "antecedent_codes",
            "consequent_codes",
            "antecedent_products",
            "consequent_products",
            "support",
            "confidence",
            "lift"
        ]
    ].copy()

    # ---------------------------------------------------------
    # 6. SAVE CSV
    # ---------------------------------------------------------
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    csv_path = (
        OUTPUT_DIR
        / "association_rules.csv"
    )

    final_rules.to_csv(
        csv_path,
        index=False
    )

    # ---------------------------------------------------------
    # 7. SAVE JSON FOR FUTURE API
    # ---------------------------------------------------------
    json_rules = []

    for _, row in final_rules.iterrows():
        json_rules.append(
            {
                "antecedent_codes":
                    row["antecedent_codes"],

                "consequent_codes":
                    row["consequent_codes"],

                "antecedent_products":
                    row["antecedent_products"],

                "consequent_products":
                    row["consequent_products"],

                "support":
                    float(row["support"]),

                "confidence":
                    float(row["confidence"]),

                "lift":
                    float(row["lift"])
            }
        )

    json_path = (
        OUTPUT_DIR
        / "association_rules.json"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            json_rules,
            file,
            indent=4,
            ensure_ascii=False
        )

    # ---------------------------------------------------------
    # 8. PRINT TOP RULES
    # ---------------------------------------------------------
    print("\n==============================")
    print("TOP ASSOCIATION RULES")
    print("==============================")

    print(
        final_rules.head(15)
        .to_string(
            index=False
        )
    )

    print("\nSaved:")
    print(csv_path)
    print(json_path)