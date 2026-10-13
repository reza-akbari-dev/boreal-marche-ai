from pathlib import Path
from typing import Literal, Optional

import pandas as pd
from pydantic import BaseModel, Field


CATALOG_PATH = Path(
    "data/gold/product_catalog.parquet"
)


# ---------------------------------------------------------
# PYDANTIC MODEL
# ---------------------------------------------------------

class ProductLookupResponse(BaseModel):
    status: Literal[
        "found",
        "not_found"
    ]

    stock_code: str

    description: Optional[str] = None

    average_price: Optional[float] = Field(
        default=None,
        ge=0
    )

    min_price: Optional[float] = Field(
        default=None,
        ge=0
    )

    max_price: Optional[float] = Field(
        default=None,
        ge=0
    )

    message: str


# ---------------------------------------------------------
# LOAD CATALOG ONCE
# ---------------------------------------------------------

CATALOG = pd.read_parquet(
    CATALOG_PATH
)

CATALOG[
    "StockCode"
] = CATALOG[
    "StockCode"
].astype(str)

CATALOG_INDEX = (
    CATALOG
    .set_index(
        "StockCode"
    )
)


# ---------------------------------------------------------
# TOOL
# ---------------------------------------------------------

def product_lookup_tool(
    stock_code: str
) -> ProductLookupResponse:

    stock_code = str(
        stock_code
    ).strip()

    if stock_code not in CATALOG_INDEX.index:

        return ProductLookupResponse(
            status="not_found",
            stock_code=stock_code,
            message=(
                "No product was found "
                "for this StockCode."
            )
        )

    product = (
        CATALOG_INDEX.loc[
            stock_code
        ]
    )

    return ProductLookupResponse(
        status="found",
        stock_code=stock_code,

        description=str(
            product[
                "Description"
            ]
        ),

        average_price=float(
            product[
                "average_price"
            ]
        ),

        min_price=float(
            product[
                "min_price"
            ]
        ),

        max_price=float(
            product[
                "max_price"
            ]
        ),

        message=(
            "Product found in the "
            "Boréal Marché catalogue."
        )
    )


# ---------------------------------------------------------
# TEST
# ---------------------------------------------------------

if __name__ == "__main__":

    test_codes = [
        "22698",
        "85123A",
        "22423",
        "DOES_NOT_EXIST"
    ]

    for code in test_codes:

        print(
            "\n=============================="
        )

        print(
            "STOCK CODE:",
            code
        )

        response = (
            product_lookup_tool(
                code
            )
        )

        print(
            response.model_dump_json(
                indent=2
            )
        )