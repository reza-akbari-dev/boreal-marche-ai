from pathlib import Path
import pandas as pd


SILVER_PATH = Path("data/silver/retail_clean.parquet")


def load_data():
    df = pd.read_parquet(SILVER_PATH)
    return df


def create_time_windows(df):
    last_date = df["InvoiceDate"].max()

    # We need 90 days after the cutoff for the target
    cutoff_date = last_date - pd.Timedelta(days=90)

    observation_df = df[
        df["InvoiceDate"] <= cutoff_date
    ].copy()

    label_df = df[
        (df["InvoiceDate"] > cutoff_date)
        & (df["InvoiceDate"] <= last_date)
    ].copy()

    print("\nCutoff date:", cutoff_date)
    print("Observation rows:", len(observation_df))
    print("Label rows:", len(label_df))

    print(
        "Observation period:",
        observation_df["InvoiceDate"].min(),
        "to",
        observation_df["InvoiceDate"].max()
    )

    print(
        "Label period:",
        label_df["InvoiceDate"].min(),
        "to",
        label_df["InvoiceDate"].max()
    )

    return observation_df, label_df, cutoff_date

# Create the first customer-level features from observation data
def build_customer_features(observation_df, cutoff_date):
    df = observation_df.copy()

    df["TotalPrice"] = (
        df["Quantity"] * df["Price"]
    )

    customer_features = (
        df
        .groupby("Customer ID")
        .agg(
            last_purchase=("InvoiceDate", "max"),
            frequency=("Invoice", "nunique"),
            monetary=("TotalPrice", "sum"),
            total_items=("Quantity", "sum"),
            unique_products=("StockCode", "nunique")
        )
        .reset_index()
    )

    customer_features["recency"] = (
        cutoff_date - customer_features["last_purchase"]
    ).dt.days

    customer_features["average_order_value"] = (
        customer_features["monetary"]
        / customer_features["frequency"]
    )

    customer_features["average_items_per_order"] = (
        customer_features["total_items"]
        / customer_features["frequency"]
    )

    return customer_features


def build_cadence_features(observation_df, cutoff_date):
    # One row per customer and invoice
    orders = (
        observation_df[
            ["Customer ID", "Invoice", "InvoiceDate"]
        ]
        .drop_duplicates()
        .sort_values(
            ["Customer ID", "InvoiceDate"]
        )
        .copy()
    )

    # First purchase date for each customer
    first_purchase = (
        orders
        .groupby("Customer ID")["InvoiceDate"]
        .min()
        .rename("first_purchase")
    )

    # Customer lifetime until cutoff
    tenure_days = (
        cutoff_date - first_purchase
    ).dt.days.rename("tenure_days")

    # Days between orders
    orders["days_between_orders"] = (
        orders
        .groupby("Customer ID")["InvoiceDate"]
        .diff()
        .dt.total_seconds()
        / 86400
    )

    cadence = (
        orders
        .groupby("Customer ID")
        .agg(
            avg_days_between_orders=(
                "days_between_orders",
                "mean"
            ),
            std_days_between_orders=(
                "days_between_orders",
                "std"
            )
        )
    )

    cadence = cadence.join(first_purchase)
    cadence = cadence.join(tenure_days)

    return cadence.reset_index()

def build_behavior_features(observation_df, cutoff_date):
    df = observation_df.copy()

    df["day_of_week"] = df["InvoiceDate"].dt.dayofweek
    df["hour"] = df["InvoiceDate"].dt.hour

    recent_30_start = cutoff_date - pd.Timedelta(days=30)
    recent_90_start = cutoff_date - pd.Timedelta(days=90)

    behavior_features = (
        df
        .groupby("Customer ID")
        .agg(
            country_count=("Country", "nunique"),
            main_country=("Country", lambda x: x.mode().iloc[0]),
            weekend_purchase_ratio=(
                "day_of_week",
                lambda x: (x >= 5).mean()
            ),
            morning_purchase_ratio=(
                "hour",
                lambda x: (x < 12).mean()
            )
        )
        .reset_index()
    )

    recent_30 = (
        df[df["InvoiceDate"] >= recent_30_start]
        .groupby("Customer ID")["Invoice"]
        .nunique()
        .rename("recent_30d_orders")
    )

    recent_90 = (
        df[df["InvoiceDate"] >= recent_90_start]
        .groupby("Customer ID")["Invoice"]
        .nunique()
        .rename("recent_90d_orders")
    )

    recent_30_spend = (
        df[df["InvoiceDate"] >= recent_30_start]
        .assign(
            TotalPrice=lambda x: x["Quantity"] * x["Price"]
        )
        .groupby("Customer ID")["TotalPrice"]
        .sum()
        .rename("recent_30d_spend")
    )

    recent_90_spend = (
        df[df["InvoiceDate"] >= recent_90_start]
        .assign(
            TotalPrice=lambda x: x["Quantity"] * x["Price"]
        )
        .groupby("Customer ID")["TotalPrice"]
        .sum()
        .rename("recent_90d_spend")
    )

    behavior_features = (
        behavior_features
        .merge(
            recent_30,
            on="Customer ID",
            how="left"
        )
        .merge(
            recent_90,
            on="Customer ID",
            how="left"
        )
        .merge(
            recent_30_spend,
            on="Customer ID",
            how="left"
        )
        .merge(
            recent_90_spend,
            on="Customer ID",
            how="left"
        )
    )
    behavior_features[
    [
        "recent_30d_orders",
        "recent_90d_orders",
        "recent_30d_spend",
        "recent_90d_spend"
    ]
] = behavior_features[
    [
        "recent_30d_orders",
        "recent_90d_orders",
        "recent_30d_spend",
        "recent_90d_spend"
    ]
].fillna(0)

    return behavior_features

def create_target(customer_features, label_df):
    active_customers = (
        label_df["Customer ID"]
        .drop_duplicates()
    )

    customer_features = customer_features.copy()

    customer_features["target"] = (
        customer_features["Customer ID"]
        .isin(active_customers)
        .astype(int)
    )

    return customer_features

def build_basket_features(observation_df):
    df = observation_df.copy()

    df["TotalPrice"] = (
        df["Quantity"] * df["Price"]
    )

    order_features = (
        df
        .groupby(
            ["Customer ID", "Invoice"]
        )
        .agg(
            order_items=("Quantity", "sum"),
            order_value=("TotalPrice", "sum"),
            unique_products_in_order=("StockCode", "nunique")
        )
        .reset_index()
    )

    basket_features = (
        order_features
        .groupby("Customer ID")
        .agg(
            avg_order_items=("order_items", "mean"),
            max_order_items=("order_items", "max"),
            min_order_items=("order_items", "min"),
            avg_order_value_basket=("order_value", "mean"),
            max_order_value=("order_value", "max"),
            avg_unique_products_per_order=(
                "unique_products_in_order",
                "mean"
            )
        )
        .reset_index()
    )

    return basket_features

if __name__ == "__main__":
    df = load_data()

    print("Total rows:", len(df))
    print("Customers:", df["Customer ID"].nunique())
    print("First date:", df["InvoiceDate"].min())
    print("Last date:", df["InvoiceDate"].max())

    observation_df, label_df, cutoff_date = create_time_windows(df)

    customer_features= build_customer_features(
        observation_df,
        cutoff_date
    )

   
    customer_features = create_target(
        customer_features,
        label_df
    )

    cadence_features = build_cadence_features(
        observation_df,
        cutoff_date
    )

    customer_features = customer_features.merge(
        cadence_features,
        on="Customer ID",
        how="left"
    )
    

    customer_features["has_repeat_order"] = (
        customer_features["frequency"] > 1
    ).astype(int)

    customer_features["has_multiple_intervals"] = (
        customer_features["frequency"] > 2
    ).astype(int)

    basket_features = build_basket_features(
        observation_df
    )
    behavior_features = build_behavior_features(
    observation_df,
    cutoff_date
    )

    customer_features = customer_features.merge(
        behavior_features,
        on="Customer ID",
        how="left"
    )

    customer_features = customer_features.merge(
        basket_features,
        on="Customer ID",
        how="left"
    )

    print("\nCustomer features:")
    print(customer_features.head())

    print("\nTotal columns:")
    print(len(customer_features.columns))

    print("\nTarget distribution:")
    print(customer_features["target"].value_counts())
    print("\nCustomer features with behavior:")
    print(customer_features.head())

    print("\nTotal columns:")
    print(len(customer_features.columns))

    print("\nAll columns:")
    print(customer_features.columns.tolist())

    print("\nMissing values:")
    print(customer_features.isna().sum())

    print("\nMissing values after recent activity fill:")
    print(customer_features.isna().sum())