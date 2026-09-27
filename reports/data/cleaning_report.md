# Data Cleaning Report

## Dataset

- Source: UCI Online Retail II
- Original rows: 1,067,371
- Columns: 8

## Cleaning Rules

### Rule 1 — Remove Cancelled Invoices

**Condition:**  
Invoices whose `Invoice` value starts with `C`.

**Reason:**  
These rows represent cancelled transactions rather than completed customer purchases.

**Result:**

- Before: 1,067,371 rows
- Removed: 19,494 rows
- After: 1,047,877 rows

### Rule 2 — Remove Non-Positive Quantity

**Condition:**  
Rows where `Quantity <= 0`.

**Reason:**  
These rows do not represent valid completed purchases and may represent inventory adjustments, losses, damages, or other non-sales activity.

**Result:**

- Before: 1,047,877 rows
- Removed: 3,457 rows
- After: 1,044,420 rows

### Rule 3 — Remove Non-Positive Price

**Condition:**  
Rows where `Price <= 0`.

**Reason:**  
Transactions with zero or negative prices do not represent normal completed sales and may correspond to adjustments, errors, or non-sale records.

**Result:**

- Before: 1,044,420 rows
- Removed: 2,750 rows
- After: 1,041,670 rows

### Rule 4 — Remove Missing Customer ID

**Condition:**  
Rows where `Customer ID` is missing.

**Reason:**  
These rows cannot be linked to a specific customer. Since Head A predicts customer retention and later customer-level features depend on customer identity, these records cannot be used for customer-level modelling.

**Result:**

- Before: 1,041,670 rows
- Removed: 236,121 rows
- After: 805,549 rows

### Missing Description Check

After applying Rules 1–4, there were no remaining rows with missing `Description`.

**Result:**

- Missing Description after Rule 4: 0 rows

Therefore, no additional removal rule was required for missing descriptions.

### Rule 5 — Remove Service / Non-Product SKUs

**Condition:**  
Rows whose `StockCode` exactly matches known service or non-product codes:

- `POST`
- `C2`
- `BANK CHARGES`
- `ADJUST`
- `M`
- `D`
- `DOT`

**Reason:**  
These codes represent postage, carriage, bank charges, manual adjustments, discounts, or other non-retail activity rather than normal sellable products. Exact StockCode matching is used to avoid removing legitimate products whose descriptions contain words such as "CARRIAGE".

**Result:**

- Before: 805,549 rows
- Removed: 2,885 rows
- After: 802,664 rows

### Outlier Treatment

Extreme values in `Quantity` and `Price` were inspected after the main
cleaning rules.

#### Quantity

- Maximum quantity: 80,995
- Transactions with Quantity > 5,000: 30
- Customers involved: 7
- Invoices involved: 12

The extreme quantity records correspond to valid product StockCodes and
appear to represent large wholesale purchases. Therefore, they were
retained.

#### Price

- Maximum unit price: 649.50
- Transactions with Price > 250: 42

The high-price records correspond to identifiable retail products, such
as picnic baskets and kitchen cabinets. No remaining service or
adjustment StockCodes were found among these extreme values.

#### Decision

No positive-value outliers were removed solely because of their
magnitude. Extreme values may be handled later during feature
engineering using transformations, robust statistics, or feature
capping where appropriate.

## Final Cleaning Summary

- Original rows: 1,067,371
- Final cleaned rows: 802,661
- Cancelled invoices removed
- Non-positive quantities removed
- Non-positive prices removed
- Missing Customer IDs removed
- Service/non-product SKUs removed
- Product descriptions canonicalized
- Extreme positive quantity and price values inspected and retained
- Final cleaned dataset saved as Parquet
