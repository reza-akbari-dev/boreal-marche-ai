from pathlib import Path

import pandas as pd


SILVER_PATH = Path("data/silver/retail_clean.parquet")


def test_clean_dataset_exists():
    assert SILVER_PATH.exists(), (
        f"Clean dataset not found: {SILVER_PATH}"
    )


def test_clean_dataset_quality():
    df = pd.read_parquet(SILVER_PATH)

    assert len(df) > 0

    assert df.shape[1] == 8

    assert df.isna().sum().sum() == 0

    assert (df["Quantity"] > 0).all()

    assert (df["Price"] > 0).all()

    assert df["Customer ID"].notna().all()