from pathlib import Path
import pandas as pd


RAW_PATH = Path("data/raw/online_retail_II.xlsx")
SILVER_PATH = Path("data/silver/retail_clean.parquet")

SERVICE_CODES = {
    "POST",
    "C2",
    "BANK CHARGES",
    "ADJUST",
    "ADJUST2",
    "M",
    "D",
    "DOT",
}


def load_raw_data():
    df_2009_2010 = pd.read_excel(
        RAW_PATH,
        sheet_name="Year 2009-2010"
    )

    df_2010_2011 = pd.read_excel(
        RAW_PATH,
        sheet_name="Year 2010-2011"
    )

    df = pd.concat(
        [df_2009_2010, df_2010_2011],
        ignore_index=True
    )

    return df


# Rule 1
def remove_cancelled_invoices(df):
    before = len(df)

    cleaned = df[
        ~df["Invoice"].astype(str).str.startswith("C")
    ].copy()

    after = len(cleaned)

    print("Rule 1 - Cancelled invoices")
    print("Before:", before)
    print("After:", after)
    print("Removed:", before - after)

    return cleaned


# Rule 2
def remove_non_positive_quantity(df):
    before = len(df)

    cleaned = df[
        df["Quantity"] > 0
    ].copy()

    after = len(cleaned)

    print("\nRule 2 - Non-positive quantity")
    print("Before:", before)
    print("After:", after)
    print("Removed:", before - after)

    return cleaned


# Rule 3
def remove_non_positive_price(df):
    before = len(df)

    cleaned = df[
        df["Price"] > 0
    ].copy()

    after = len(cleaned)

    print("\nRule 3 - Non-positive price")
    print("Before:", before)
    print("After:", after)
    print("Removed:", before - after)

    return cleaned


# Rule 4
def remove_missing_customer_id(df):
    before = len(df)

    cleaned = df[
        df["Customer ID"].notna()
    ].copy()

    after = len(cleaned)

    print("\nRule 4 - Missing Customer ID")
    print("Before:", before)
    print("After:", after)
    print("Removed:", before - after)

    return cleaned


# Rule 5
def remove_service_skus(df):
    before = len(df)

    stock = df["StockCode"].astype(str).str.strip()

    cleaned = df[
        ~stock.isin(SERVICE_CODES)
    ].copy()

    after = len(cleaned)

    print("\nRule 5 - Service / non-product SKUs")
    print("Before:", before)
    print("After:", after)
    print("Removed:", before - after)

    return cleaned


# Rule 6
def canonicalize_descriptions(df):
    cleaned = df.copy()

    cleaned["Description"] = (
        cleaned["Description"]
        .astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.upper()
    )

    print("\nRule 6 - Description canonicalization")
    print("Descriptions normalized for spacing and case.")

    return cleaned

def normalize_column_types(df):
    cleaned = df.copy()

    cleaned["Invoice"] = cleaned["Invoice"].astype(str)
    cleaned["StockCode"] = cleaned["StockCode"].astype(str)
    cleaned["Description"] = cleaned["Description"].astype(str)

    return cleaned

if __name__ == "__main__":
    df = load_raw_data()

    print("Original rows:", len(df))

    df = remove_cancelled_invoices(df)
    df = remove_non_positive_quantity(df)
    df = remove_non_positive_price(df)
    df = remove_missing_customer_id(df)
    df = remove_service_skus(df)
    df = canonicalize_descriptions(df)
    df = normalize_column_types(df)

    print("\nCurrent rows:", len(df))

    SILVER_PATH.parent.mkdir(parents=True, exist_ok=True)

    df.to_parquet(
        SILVER_PATH,
        index=False
    )

    print(f"\nSilver dataset saved to: {SILVER_PATH}")
    print("Final rows:", len(df))

    