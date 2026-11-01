# Boréal Marché Data Card

## 1. Dataset Overview

The Boréal Marché project uses historical retail transaction data to build customer intelligence features for retention prediction and product recommendation.

The raw dataset originally contained:

`1,067,371` rows.

After cleaning, the silver dataset contained:

After the documented cleaning rules, the cleaned dataset contained:

`805,549` rows.

The underlying dataset is the public UCI Online Retail II dataset.

For this educational capstone, the dataset was re-skinned as **Boréal Marché** to create a realistic business scenario.

The data is not proprietary Boréal Marché customer data.

---

## 2. Cleaning Rules

The main cleaning steps included:

1. Remove cancelled invoices.
2. Remove rows with non-positive quantity.
3. Remove rows with non-positive price.
4. Remove rows with missing Customer ID.

Cleaning results:

- Original rows: 1,067,371
- After cancelled invoices: 1,047,877
- After non-positive quantity: 1,044,420
- After non-positive price: 1,041,670
- After missing Customer ID: 805,549

Additional processing produced the final cleaned and feature-engineered datasets used by the project.

---

## 3. Data Products

Important project data artifacts include:

`data/gold/customer_features_temporal.parquet`

This dataset contains customer-level features used for temporal training and evaluation.

Recommendation artifacts include:

`data/gold/recommendations/association_rules.json`

Policy and assistant-related documents are stored under:

`data/policies/`

---

## 4. Data Usage

The data is used for three main purposes:

- customer retention prediction;
- product recommendations;
- retrieval-based customer assistant responses.

The retention model uses customer-level historical behavior.

The recommendation system uses product association rules.

The assistant uses policy documents and product information for grounded responses.

---

## 5. Temporal Validation

Customer retention modeling uses temporal validation.

Earlier customer activity is used for model development and later activity is used for evaluation.

This reduces the risk of leakage that could occur if future customer behavior were included in training features.

---

## 6. Data Quality

Data quality checks include:

- missing-value validation;
- invalid quantity filtering;
- invalid price filtering;
- cancelled invoice filtering;
- Customer ID validation;
- duplicate and schema checks where appropriate.

Automated project tests include:

`tests/test_data_quality.py`

---

## 7. Privacy

Customer data should be handled according to applicable privacy and data-protection requirements.

Important principles include:

- collect and process only data required for the project;
- avoid exposing personal information in logs;
- avoid storing secrets in source code;
- avoid publishing raw customer-level data;
- restrict access to sensitive project data;
- use aggregated information when possible.

---

## 8. Limitations

The dataset represents historical purchasing behavior and may not perfectly represent future customer behavior.

Potential limitations include:

- changes in customer preferences;
- seasonal effects;
- incomplete customer histories;
- customers with very few transactions;
- business changes over time;
- possible geographic or demographic imbalance in the source data.

These limitations should be considered when interpreting model results.

---

## 9. Reproducibility

Data preparation and feature engineering are implemented in project source code.

Important project artifacts include:

`src/data/`

and:

`data/gold/`

The project keeps raw, processed, and gold-level data separated to improve reproducibility and reduce accidental modification of source data.

---

## 10. Responsible Use

The data should be used only for the intended analytical and customer-intelligence purposes.

Customer predictions should not be used to make unfair or discriminatory decisions.

Access to sensitive datasets should be limited to authorized users.
