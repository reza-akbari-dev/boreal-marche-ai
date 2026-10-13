import json
from pathlib import Path

import pandas as pd


SILVER_PATH = Path(
    "data/silver/retail_clean.parquet"
)

RULES_PATH = Path(
    "data/gold/recommendations/association_rules.json"
)


def load_rules():
    with open(
        RULES_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


def recommend_products(
    basket_codes,
    rules,
    top_k=5
):
    basket_codes = set(
        str(code)
        for code in basket_codes
    )

    candidates = {}

    for rule in rules:
        antecedents = set(
            rule["antecedent_codes"]
        )

        consequents = set(
            rule["consequent_codes"]
        )

        if not antecedents.issubset(
            basket_codes
        ):
            continue

        new_products = (
            consequents
            - basket_codes
        )

        for product_code in new_products:
            score = (
                rule["confidence"]
                * rule["lift"]
            )

            if (
                product_code not in candidates
                or score
                > candidates[
                    product_code
                ]["score"]
            ):
                candidates[
                    product_code
                ] = {
                    "product_code":
                        product_code,
                    "score":
                        score
                }

    recommendations = sorted(
        candidates.values(),
        key=lambda item: item["score"],
        reverse=True
    )

    return [
        item["product_code"]
        for item in recommendations[:top_k]
    ]


def build_popularity_baseline(
    train_df,
    top_k=5
):
    popular_products = (
        train_df["StockCode"]
        .value_counts()
        .head(top_k)
        .index
        .astype(str)
        .tolist()
    )

    return popular_products


if __name__ == "__main__":
    df = pd.read_parquet(
        SILVER_PATH
    )

    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"]
    )

    # ---------------------------------------------------------
    # TEMPORAL HOLDOUT
    #
    # Train: before 2011-09-01
    # Test : 2011-09-01 and later
    # ---------------------------------------------------------
    cutoff_date = pd.Timestamp(
        "2011-09-01"
    )

    train_df = df[
        df["InvoiceDate"]
        < cutoff_date
    ].copy()

    test_df = df[
        df["InvoiceDate"]
        >= cutoff_date
    ].copy()

    print(
        "Train rows:",
        len(train_df)
    )

    print(
        "Test rows:",
        len(test_df)
    )

    rules = load_rules()

    popularity_top5 = (
        build_popularity_baseline(
            train_df,
            top_k=5
        )
    )

    print(
        "Popularity baseline:",
        popularity_top5
    )

    # ---------------------------------------------------------
    # BUILD TEST BASKETS
    # ---------------------------------------------------------
    test_baskets = (
        test_df.groupby(
            "Invoice"
        )["StockCode"]
        .apply(
            lambda x:
            list(
                dict.fromkeys(
                    x.astype(str)
                )
            )
        )
    )

    recommender_hits = 0
    popularity_hits = 0

    recommender_evaluated = 0
    popularity_evaluated = 0

    recommended_products = set()
    popularity_products = set()

    total_catalog = (
        df["StockCode"]
        .astype(str)
        .nunique()
    )

    # ---------------------------------------------------------
    # LEAVE-ONE-OUT EVALUATION
    # ---------------------------------------------------------
    for basket in test_baskets:
        if len(basket) < 2:
            continue

        input_basket = basket[:-1]
        held_out_product = basket[-1]

        # Rule-based recommender
        recommendations = (
            recommend_products(
                input_basket,
                rules,
                top_k=5
            )
        )

        if recommendations:
            recommender_evaluated += 1

            recommended_products.update(
                recommendations
            )

            if (
                held_out_product
                in recommendations
            ):
                recommender_hits += 1

        # Popularity baseline
        baseline_recommendations = [
            product
            for product
            in popularity_top5
            if product
            not in input_basket
        ][:5]

        if baseline_recommendations:
            popularity_evaluated += 1

            popularity_products.update(
                baseline_recommendations
            )

            if (
                held_out_product
                in baseline_recommendations
            ):
                popularity_hits += 1

    # ---------------------------------------------------------
    # METRICS
    # ---------------------------------------------------------
    recommender_hit_rate = (
        recommender_hits
        / recommender_evaluated
        if recommender_evaluated > 0
        else 0
    )

    popularity_hit_rate = (
        popularity_hits
        / popularity_evaluated
        if popularity_evaluated > 0
        else 0
    )

    recommender_coverage = (
        len(recommended_products)
        / total_catalog
    )

    popularity_coverage = (
        len(popularity_products)
        / total_catalog
    )

    print("\n==============================")
    print("RECOMMENDER EVALUATION")
    print("==============================")

    print(
        "Rule-based evaluated baskets:",
        recommender_evaluated
    )

    print(
        "Rule-based hits:",
        recommender_hits
    )

    print(
        "Rule-based Hit-rate@5:",
        f"{recommender_hit_rate:.4f}"
    )

    print(
        "Rule-based coverage:",
        f"{recommender_coverage:.4f}"
    )

    print()

    print(
        "Popularity evaluated baskets:",
        popularity_evaluated
    )

    print(
        "Popularity hits:",
        popularity_hits
    )

    print(
        "Popularity Hit-rate@5:",
        f"{popularity_hit_rate:.4f}"
    )

    print(
        "Popularity coverage:",
        f"{popularity_coverage:.4f}"
    )

    # ---------------------------------------------------------
    # SAVE RESULTS
    # ---------------------------------------------------------
    output_dir = Path(
        "reports/recommendations"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    results = pd.DataFrame(
        [
            {
                "method":
                    "Rule-based FP-Growth",

                "evaluated_baskets":
                    recommender_evaluated,

                "hits":
                    recommender_hits,

                "hit_rate_at_5":
                    recommender_hit_rate,

                "coverage":
                    recommender_coverage
            },
            {
                "method":
                    "Popularity baseline",

                "evaluated_baskets":
                    popularity_evaluated,

                "hits":
                    popularity_hits,

                "hit_rate_at_5":
                    popularity_hit_rate,

                "coverage":
                    popularity_coverage
            }
        ]
    )

    output_path = (
        output_dir
        / "recommender_evaluation.csv"
    )

    results.to_csv(
        output_path,
        index=False
    )

    print(
        "\nSaved:",
        output_path
    )