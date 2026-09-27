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
