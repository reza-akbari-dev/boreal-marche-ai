import pandas as pd

df = pd.read_parquet("data/silver/retail_clean.parquet")

print("Shape:", df.shape)
print("\nData types:")
print(df.dtypes)

print("\nMissing values:")
print(df.isna().sum())

print("\nDate range:")
print(df["InvoiceDate"].min())
print(df["InvoiceDate"].max())

print("\nFirst rows:")
print(df.head())