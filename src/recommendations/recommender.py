import json
from pathlib import Path


RULES_PATH = Path(
    "data/gold/recommendations/association_rules.json"
)


def load_rules():
    with open(
        RULES_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        rules = json.load(
            file
        )

    return rules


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

        # Rule fires only when all antecedent
        # products are already in the basket.
        if not antecedents.issubset(
            basket_codes
        ):
            continue

        # Do not recommend products
        # already in the basket.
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

                    "product_name":
                        rule[
                            "consequent_products"
                        ][0],

                    "confidence":
                        rule["confidence"],

                    "lift":
                        rule["lift"],

                    "support":
                        rule["support"],

                    "score":
                        score,

                    "because_of":
                        rule[
                            "antecedent_products"
                        ]
                }

    recommendations = sorted(
        candidates.values(),
        key=lambda item: item["score"],
        reverse=True
    )

    return recommendations[
        :top_k
    ]


if __name__ == "__main__":
    rules = load_rules()

    # Example basket
    example_basket = [
        "22698"
    ]

    recommendations = (
        recommend_products(
            basket_codes=example_basket,
            rules=rules,
            top_k=5
        )
    )

    print(
        "Basket:",
        example_basket
    )

    print("\n==============================")
    print("RECOMMENDATIONS")
    print("==============================")

    if not recommendations:
        print(
            "No rule-based recommendations found."
        )

    for rank, item in enumerate(
        recommendations,
        start=1
    ):
        print(
            f"\n{rank}. "
            f"{item['product_name']}"
        )

        print(
            "Product code:",
            item["product_code"]
        )

        print(
            "Confidence:",
            f"{item['confidence']:.3f}"
        )

        print(
            "Lift:",
            f"{item['lift']:.2f}"
        )

        print(
            "Because you added:",
            ", ".join(
                item["because_of"]
            )
        )