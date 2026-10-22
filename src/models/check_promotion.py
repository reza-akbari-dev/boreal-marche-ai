import json
from pathlib import Path


METADATA_PATH = Path(
    "models/retention_model_metadata.json"
)

MIN_PR_AUC = 0.75


def main():
    with open(
        METADATA_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        metadata = json.load(file)

    pr_auc = float(
    metadata[
        "final_test_metrics"
    ][
        "pr_auc"
    ]
)

    print(
        f"New model PR-AUC: {pr_auc:.4f}"
    )

    print(
        f"Minimum required PR-AUC: {MIN_PR_AUC:.4f}"
    )

    if pr_auc < MIN_PR_AUC:
        print(
            "Promotion criteria failed."
        )
        raise SystemExit(1)

    print(
        "Promotion criteria passed."
    )


if __name__ == "__main__":
    main()