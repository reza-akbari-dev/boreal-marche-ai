import argparse
import random
import time

import requests


API_URL = "http://127.0.0.1:8010"

NORMAL_CUSTOMERS = [
    "12346",
    "12349",
    "12355",
    "12358",
    "12359",
    "12360",
    "12361",
    "12366",
    "12368",
    "12369",
    "12370",
    "12371",
    "12373",
    "12374",
    "12377",
    "12378",
    "12380",
    "12388",
    "12389",
    "12391",
]

SHIFTED_CUSTOMERS = [
    "12346",
    "12346",
    "12346",
    "12346",
    "12346",
    "12346",
    "12346",
    "12346",
    "12346",
    "12346",
]


def send_prediction(
    customer_id: str
):
    response = requests.post(
        f"{API_URL}/predict",
        json={
            "customer_id": customer_id
        },
        timeout=30
    )

    print(
        customer_id,
        response.status_code
    )


def simulate_normal(
    requests_count: int
):
    print(
        f"Sending {requests_count} normal requests..."
    )

    for _ in range(
        requests_count
    ):
        customer_id = random.choice(
            NORMAL_CUSTOMERS
        )

        send_prediction(
            customer_id
        )

        time.sleep(
            0.1
        )


def simulate_shifted(
    requests_count: int
):
    print(
        f"Sending {requests_count} shifted requests..."
    )

    for _ in range(
        requests_count
    ):
        customer_id = random.choice(
            SHIFTED_CUSTOMERS
        )

        send_prediction(
            customer_id
        )

        time.sleep(
            0.1
        )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=[
            "normal",
            "shifted"
        ],
        required=True
    )

    parser.add_argument(
        "--requests",
        type=int,
        default=20
    )

    args = parser.parse_args()

    if args.mode == "normal":
        simulate_normal(
            args.requests
        )

    else:
        simulate_shifted(
            args.requests
        )


if __name__ == "__main__":
    main()