from pathlib import Path

import numpy as np
import pandas as pd

from scipy.sparse import csr_matrix, save_npz


SILVER_PATH = Path(
    "data/silver/retail_clean.parquet"
)

OUTPUT_DIR = Path(
    "data/gold/recommendations"
)

REPORT_PATH = Path(
    "reports/recommendations/basket_memory_report.txt"
)


def load_clean_data():
    df = pd.read_parquet(
        SILVER_PATH
    )

    print(
        "Clean transaction rows:",
        len(df)
    )

    return df


def build_sparse_basket_matrix(
    df
):
    # ---------------------------------------------------------
    # One basket = one invoice
    # One product = one StockCode
    #
    # We only need presence / absence:
    # 1 = product exists in basket
    # ---------------------------------------------------------

    basket_data = (
        df[
            [
                "Invoice",
                "StockCode",
                "Description"
            ]
        ]
        .drop_duplicates(
            subset=[
                "Invoice",
                "StockCode"
            ]
        )
        .copy()
    )

    # ---------------------------------------------------------
    # Convert invoice/product IDs into integer indexes
    # ---------------------------------------------------------
    invoice_codes, invoice_values = pd.factorize(
        basket_data["Invoice"],
        sort=True
    )

    product_codes, product_values = pd.factorize(
        basket_data["StockCode"],
        sort=True
    )

    # Every observed product-in-invoice pair has value 1
    values = np.ones(
        len(basket_data),
        dtype=np.uint8
    )

    basket_matrix = csr_matrix(
        (
            values,
            (
                invoice_codes,
                product_codes
            )
        ),
        shape=(
            len(invoice_values),
            len(product_values)
        ),
        dtype=np.uint8
    )

    return (
        basket_matrix,
        invoice_values,
        product_values,
        basket_data
    )


def calculate_memory_usage(
    basket_matrix
):
    rows, columns = (
        basket_matrix.shape
    )

    # ---------------------------------------------------------
    # Dense representation
    #
    # uint8 = 1 byte per cell
    # ---------------------------------------------------------
    dense_bytes = (
        rows
        * columns
        * np.dtype(
            np.uint8
        ).itemsize
    )

    # ---------------------------------------------------------
    # Sparse CSR representation
    #
    # CSR stores:
    # data
    # indices
    # indptr
    # ---------------------------------------------------------
    sparse_bytes = (
        basket_matrix.data.nbytes
        + basket_matrix.indices.nbytes
        + basket_matrix.indptr.nbytes
    )

    dense_mb = (
        dense_bytes
        / 1024**2
    )

    sparse_mb = (
        sparse_bytes
        / 1024**2
    )

    saving_percent = (
        1
        - sparse_bytes / dense_bytes
    ) * 100

    return (
        dense_mb,
        sparse_mb,
        saving_percent
    )


def build_product_mapping(
    df,
    product_values
):
    # ---------------------------------------------------------
    # Map StockCode -> representative Description
    # ---------------------------------------------------------
    product_description = (
        df[
            [
                "StockCode",
                "Description"
            ]
        ]
        .drop_duplicates(
            subset="StockCode"
        )
        .set_index(
            "StockCode"
        )["Description"]
    )

    product_mapping = pd.DataFrame(
        {
            "product_index": range(
                len(product_values)
            ),
            "StockCode": (
                product_values
            )
        }
    )

    product_mapping[
        "Description"
    ] = (
        product_mapping[
            "StockCode"
        ]
        .map(
            product_description
        )
    )

    return product_mapping


if __name__ == "__main__":
    # ---------------------------------------------------------
    # 1. LOAD CLEAN DATA
    # ---------------------------------------------------------
    df = load_clean_data()

    # ---------------------------------------------------------
    # 2. BUILD SPARSE BASKET MATRIX
    # ---------------------------------------------------------
    (
        basket_matrix,
        invoice_values,
        product_values,
        basket_data
    ) = build_sparse_basket_matrix(
        df
    )

    print("\n==============================")
    print("BASKET MATRIX")
    print("==============================")

    print(
        "Invoices:",
        basket_matrix.shape[0]
    )

    print(
        "Products:",
        basket_matrix.shape[1]
    )

    print(
        "Non-zero cells:",
        basket_matrix.nnz
    )

    density = (
        basket_matrix.nnz
        / (
            basket_matrix.shape[0]
            * basket_matrix.shape[1]
        )
    )

    print(
        "Matrix density:",
        f"{density:.6%}"
    )

    # ---------------------------------------------------------
    # 3. MEMORY COMPARISON
    # ---------------------------------------------------------
    (
        dense_mb,
        sparse_mb,
        saving_percent
    ) = calculate_memory_usage(
        basket_matrix
    )

    print("\n==============================")
    print("MEMORY COMPARISON")
    print("==============================")

    print(
        "Estimated dense size:",
        f"{dense_mb:.2f} MB"
    )

    print(
        "Actual sparse size:",
        f"{sparse_mb:.2f} MB"
    )

    print(
        "Memory saving:",
        f"{saving_percent:.2f}%"
    )

    # ---------------------------------------------------------
    # 4. CREATE OUTPUT DIRECTORY
    # ---------------------------------------------------------
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ---------------------------------------------------------
    # 5. SAVE SPARSE MATRIX
    # ---------------------------------------------------------
    basket_path = (
        OUTPUT_DIR
        / "basket_matrix.npz"
    )

    save_npz(
        basket_path,
        basket_matrix
    )

    # ---------------------------------------------------------
    # 6. SAVE INVOICE MAPPING
    # ---------------------------------------------------------
    invoice_mapping = pd.DataFrame(
        {
            "invoice_index": range(
                len(invoice_values)
            ),
            "Invoice": invoice_values
        }
    )

    invoice_mapping.to_parquet(
        OUTPUT_DIR
        / "invoice_mapping.parquet",
        index=False
    )

    # ---------------------------------------------------------
    # 7. SAVE PRODUCT MAPPING
    # ---------------------------------------------------------
    product_mapping = (
        build_product_mapping(
            df,
            product_values
        )
    )

    product_mapping.to_parquet(
        OUTPUT_DIR
        / "product_mapping.parquet",
        index=False
    )

    # ---------------------------------------------------------
    # 8. SAVE MEMORY REPORT
    # ---------------------------------------------------------
    report = f"""
HEAD B - BASKET MATRIX MEMORY REPORT
=====================================

Source rows:
{len(df):,}

Invoices:
{basket_matrix.shape[0]:,}

Products:
{basket_matrix.shape[1]:,}

Non-zero cells:
{basket_matrix.nnz:,}

Matrix density:
{density:.6%}

Estimated dense matrix size:
{dense_mb:.2f} MB

Actual sparse CSR size:
{sparse_mb:.2f} MB

Memory saving from sparse representation:
{saving_percent:.2f}%

Design decision:
A sparse CSR matrix is used because retail basket
data contains mostly zeros. Materializing the same
matrix as a dense array would waste memory.
"""

    REPORT_PATH.write_text(
        report.strip(),
        encoding="utf-8"
    )

    print("\n==============================")
    print("FILES SAVED")
    print("==============================")

    print(
        "Sparse basket:",
        basket_path
    )

    print(
        "Invoice mapping:",
        OUTPUT_DIR
        / "invoice_mapping.parquet"
    )

    print(
        "Product mapping:",
        OUTPUT_DIR
        / "product_mapping.parquet"
    )

    print(
        "Memory report:",
        REPORT_PATH
    )