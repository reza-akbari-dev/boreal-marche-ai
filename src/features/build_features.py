from pathlib import Path
import pandas as pd


SILVER_PATH = Path("data/silver/retail_clean.parquet")
GOLD_PATH = Path("data/gold/customer_features.parquet")
TEMPORAL_GOLD_PATH = Path("data/gold/customer_features_temporal.parquet")

## We use a layered data architecture. The Silver layer contains cleaned transaction-level data, 
# and the Gold layer contains the final customer-level features that are ready for machine learning. 
# I created the Silver layer during data cleaning, and the Gold layer during feature engineering. 
# Silver stores the cleaned transactions, and Gold stores the final customer-level features used for modeling.

def load_data():
    df = pd.read_parquet(SILVER_PATH)
    return df


def create_time_windows(df, cutoff_date=None):
    last_date = df["InvoiceDate"].max()

    if cutoff_date is None:
        cutoff_date = last_date - pd.Timedelta(days=90)

    label_end_date = cutoff_date + pd.Timedelta(days=90)

    # Do not go beyond the available dataset
    label_end_date = min(
        label_end_date,
        last_date
    )

    observation_df = df[
        df["InvoiceDate"] <= cutoff_date
    ].copy()

    label_df = df[
        (df["InvoiceDate"] > cutoff_date)
        & (df["InvoiceDate"] <= label_end_date)
    ].copy()

    print("\nCutoff date:", cutoff_date)
    print("Label end date:", label_end_date)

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

    return (
        observation_df,
        label_df,
        cutoff_date
    )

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

def build_behavior_features(observation_df, cutoff_date):# it uses data before cutoff to create Featurs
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

# It creates the target using customers who have made at least one purchase in the most recent 90 days.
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

## Add category-mix features.
def build_category_features(observation_df):
    df = observation_df.copy()

    # Simple product categories based on Description
    def get_category(description):
        description = str(description).upper()

        if (
            "CHRISTMAS" in description
            or "XMAS" in description
        ):
            return "CHRISTMAS"

        elif (
            "KITCHEN" in description
            or "MUG" in description
            or "CUP" in description
            or "PLATE" in description
            or "BOWL" in description
        ):
            return "KITCHEN"

        elif (
            "BAG" in description
            or "PURSE" in description
        ):
            return "BAG"

        elif (
            "CARD" in description
            or "PAPER" in description
            or "NOTEBOOK" in description
        ):
            return "PAPER_CARD"

        elif (
            "CANDLE" in description
            or "HEART" in description
            or "LANTERN" in description
            or "FRAME" in description
            or "DECORATION" in description
        ):
            return "HOME_DECOR"

        else:
            return "OTHER"

    df["category"] = df["Description"].apply(
        get_category
    )

    # Number of different categories bought by each customer
    category_count = (
        df.groupby("Customer ID")["category"]
        .nunique()
        .rename("unique_categories")
    )

    # Number of rows purchased in each category
    category_counts = (
        df.groupby(
            ["Customer ID", "category"]
        )
        .size()
        .unstack(fill_value=0)
    )

    # Convert category counts to ratios
    category_ratios = category_counts.div(
        category_counts.sum(axis=1),
        axis=0
    )

    category_ratios = category_ratios.add_prefix(
        "category_ratio_"
    )

    # Most common category
    main_category = (
        df.groupby("Customer ID")["category"]
        .agg(lambda x: x.mode().iloc[0])
        .rename("main_category")
    )

    # Ratio of purchases belonging to main category
    main_category_ratio = (
        category_ratios.max(axis=1)
        .rename("main_category_ratio")
    )

    category_features = pd.concat(
        [
            category_count,
            main_category,
            main_category_ratio,
            category_ratios
        ],
        axis=1
    ).reset_index()

    return category_features

def get_temporal_cutoffs():
    cutoff_dates = [
        pd.Timestamp("2010-06-01"),
        pd.Timestamp("2010-09-01"),
        pd.Timestamp("2010-12-01"),
        pd.Timestamp("2011-03-01"),
        pd.Timestamp("2011-06-01"),
        pd.Timestamp("2011-09-10 12:50:00"),
    ]

    return cutoff_dates

    return cutoff_dates

def build_customer_snapshot(
    df,
    cutoff_date
):
    observation_df, label_df, cutoff_date = (
        create_time_windows(
            df,
            cutoff_date
        )
    )

    customer_features = build_customer_features(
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

    behavior_features = build_behavior_features(
        observation_df,
        cutoff_date
    )

    customer_features = customer_features.merge(
        behavior_features,
        on="Customer ID",
        how="left"
    )

    basket_features = build_basket_features(
        observation_df
    )

    customer_features = customer_features.merge(
        basket_features,
        on="Customer ID",
        how="left"
    )

    category_features = build_category_features(
        observation_df
    )

    customer_features = customer_features.merge(
        category_features,
        on="Customer ID",
        how="left"
    )

    # Important for temporal validation
    customer_features["cutoff_date"] = (
        cutoff_date
    )

    return customer_features

def load_temporal_features():
    df = pd.read_parquet(
        TEMPORAL_GOLD_PATH
    )
    return df

def create_temporal_validation_setup(temporal_df):
    cutoff_dates = sorted(
        temporal_df["cutoff_date"].unique()
    )

    # Keep the newest snapshot as the final protected test set
    final_test_cutoff = cutoff_dates[-1]

    development_df = temporal_df[
        temporal_df["cutoff_date"] < final_test_cutoff
    ].copy()

    test_df = temporal_df[
        temporal_df["cutoff_date"] == final_test_cutoff
    ].copy()

    development_df.reset_index(
        drop=True,
        inplace=True
    )

    test_df.reset_index(
        drop=True,
        inplace=True
    )

    development_cutoffs = sorted(
        development_df["cutoff_date"].unique()
    )

    temporal_folds = []

    # Expanding-window validation:
    # train on all older snapshots
    # validate on the next snapshot
    for validation_cutoff in development_cutoffs[1:]:

        train_index = development_df.index[
            development_df["cutoff_date"]
            < validation_cutoff
        ].to_numpy()

        validation_index = development_df.index[
            development_df["cutoff_date"]
            == validation_cutoff
        ].to_numpy()

        temporal_folds.append(
            (
                train_index,
                validation_index
            )
        )

    return (
        development_df,
        test_df,
        temporal_folds,
        final_test_cutoff
    )

if __name__ == "__main__":
    df = load_data()

    print("Total rows:", len(df))
    print("Customers:", df["Customer ID"].nunique())
    print("First date:", df["InvoiceDate"].min())
    print("Last date:", df["InvoiceDate"].max())

    observation_df, label_df, cutoff_date = create_time_windows(df)

    customer_features = build_customer_features(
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

    category_features = build_category_features(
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

    customer_features = customer_features.merge(
    category_features,
    on="Customer ID",
    how="left"
    )

    print("\nMissing values after recent activity fill:")
    print(customer_features.isna().sum())

    GOLD_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    customer_features.to_parquet(
        GOLD_PATH,
        index=False
    )
    cutoff_dates = get_temporal_cutoffs()

    temporal_snapshots = []

    for cutoff_date in cutoff_dates:
        print(
            "\nBuilding snapshot:",
            cutoff_date
        )

        snapshot = build_customer_snapshot(
            df,
            cutoff_date
        )

        temporal_snapshots.append(
            snapshot
        )


    # IMPORTANT:
    # Everything below this line must be OUTSIDE the for loop

    temporal_features = pd.concat(
        temporal_snapshots,
        ignore_index=True
    )

    temporal_features.to_parquet(
        TEMPORAL_GOLD_PATH,
        index=False
    )

    print("\nTemporal feature table saved:")
    print(TEMPORAL_GOLD_PATH)

    print(
        "Rows:",
        len(temporal_features)
    )

    print(
        "Columns:",
        len(temporal_features.columns)
    )

    print("\nRows by cutoff:")
    print(
        temporal_features[
            "cutoff_date"
        ].value_counts().sort_index()
    )

    print("\nTarget by cutoff:")
    print(
        temporal_features.groupby(
            "cutoff_date"
        )["target"].value_counts()
    )

    print("\nGold feature table saved:")
    print(GOLD_PATH)
    print("Rows:", len(customer_features))
    print("Columns:", len(customer_features.columns))

    #temprory
    print("\nCategory features:")
    print(category_features.head())

    print("\nFinal number of columns:")
    print(len(customer_features.columns))

    print("\nFinal columns:")
    print(customer_features.columns.tolist())

    cutoff_dates = get_temporal_cutoffs()

    print("\nTemporal cutoff dates:")

    for date in cutoff_dates:
        print(date)

    temporal_df = load_temporal_features()

    print("\nTemporal dataset:")
    print("Rows:", len(temporal_df))
    print("Columns:", len(temporal_df.columns))

    print("\nAvailable cutoffs:")
    print(
        temporal_df["cutoff_date"]
        .value_counts()
        .sort_index()
    )

    (
    temporal_train_df,
    temporal_test_df,
    temporal_folds,
    final_test_cutoff
) = create_temporal_validation_setup(
    temporal_df
)

print("\nTemporal validation setup:")

for fold_number, (
    train_index,
    validation_index
) in enumerate(
    temporal_folds,
    start=1
):
    train_dates = (
        temporal_train_df
        .iloc[train_index]["cutoff_date"]
        .unique()
    )

    validation_date = (
        temporal_train_df
        .iloc[validation_index]["cutoff_date"]
        .iloc[0]
    )

    print(
        f"\nFold {fold_number}"
    )

    print(
        "Train cutoffs:",
        train_dates
    )

    print(
        "Validation cutoff:",
        validation_date
    )

    print(
        "Training rows:",
        len(train_index)
    )

    print(
        "Validation rows:",
        len(validation_index)
    )

    print(
        "\nProtected final test cutoff:",
        final_test_cutoff
    )

    print(
        "Protected test rows:",
        len(temporal_test_df)
    )

