from pathlib import Path
import pandas as pd


RAW_PATH = Path("data/raw/online_retail_II.xlsx")
SILVER_PATH = Path("data/silver/retail_clean.parquet")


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


if __name__ == "__main__":
    df = load_raw_data()

    print("Rows:", len(df))
    print("Columns:", len(df.columns))