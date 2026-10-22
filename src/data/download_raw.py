from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile


URL = (
    "https://archive.ics.uci.edu/static/public/502/"
    "online+retail+ii.zip"
)

RAW_DIR = Path("data/raw")
ZIP_PATH = RAW_DIR / "online_retail_ii.zip"
XLSX_PATH = RAW_DIR / "online_retail_II.xlsx"


def main():
    RAW_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if XLSX_PATH.exists():
        print(
            "Raw dataset already exists:",
            XLSX_PATH
        )
        return

    print("Downloading Online Retail II...")

    urlretrieve(
        URL,
        ZIP_PATH
    )

    print("Extracting dataset...")

    with ZipFile(
        ZIP_PATH,
        "r"
    ) as zip_file:
        zip_file.extractall(
            RAW_DIR
        )

    if not XLSX_PATH.exists():
        raise FileNotFoundError(
            "Expected dataset file was not found "
            "after extraction."
        )

    ZIP_PATH.unlink(
        missing_ok=True
    )

    print(
        "Dataset ready:",
        XLSX_PATH
    )


if __name__ == "__main__":
    main()