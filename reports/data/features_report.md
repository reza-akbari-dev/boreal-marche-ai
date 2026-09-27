# Feature Specification

This document describes the customer-level features used for Head A — Retention Prediction.

Target:

- `target = 1`: customer placed at least one order in the 90 days after the cutoff date.
- `target = 0`: customer did not place an order in the 90 days after the cutoff date.

## Customer and RFM Features

| Feature                 | Type       | Definition                                        | Rationale                                          | Missing Policy |
| ----------------------- | ---------- | ------------------------------------------------- | -------------------------------------------------- | -------------- |
| Customer ID             | Identifier | Unique customer identifier                        | Used to identify customers, not as a model feature | No missing     |
| frequency               | Numeric    | Number of unique invoices before cutoff           | Measures purchase frequency                        | No missing     |
| monetary                | Numeric    | Total amount spent before cutoff                  | Measures customer value                            | No missing     |
| total_items             | Numeric    | Total quantity purchased before cutoff            | Measures overall purchase volume                   | No missing     |
| unique_products         | Numeric    | Number of different products purchased            | Measures product diversity                         | No missing     |
| recency                 | Numeric    | Number of days since the customer's last purchase | Measures how recently the customer was active      | No missing     |
| average_order_value     | Numeric    | Monetary value divided by number of orders        | Measures average value per order                   | No missing     |
| average_items_per_order | Numeric    | Total items divided by number of orders           | Measures average basket size                       | No missing     |

## Purchase Cadence Features

| Feature                 | Type    | Definition                                        | Rationale                                        | Missing Policy                                    |
| ----------------------- | ------- | ------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------- |
| avg_days_between_orders | Numeric | Average number of days between customer orders    | Measures regularity of purchasing                | Missing when customer has only one order          |
| std_days_between_orders | Numeric | Standard deviation of days between orders         | Measures consistency of purchasing               | Missing when there are not enough order intervals |
| tenure_days             | Numeric | Number of days from first purchase to cutoff date | Measures customer relationship length            | No missing                                        |
| has_repeat_order        | Binary  | 1 if customer has more than one order             | Identifies repeat customers                      | No missing                                        |
| has_multiple_intervals  | Binary  | 1 if customer has more than two orders            | Indicates enough history for multiple order gaps | No missing                                        |

## Behavioral and Geography Features

| Feature                | Type        | Definition                                          | Rationale                         | Missing Policy               |
| ---------------------- | ----------- | --------------------------------------------------- | --------------------------------- | ---------------------------- |
| country_count          | Numeric     | Number of countries associated with customer orders | Measures geographic diversity     | No missing                   |
| main_country           | Categorical | Most common customer country                        | Main geography signal             | No missing                   |
| weekend_purchase_ratio | Numeric     | Share of purchases made on weekends                 | Captures purchase timing behavior | No missing                   |
| morning_purchase_ratio | Numeric     | Share of purchases made before 12:00                | Captures time-of-day behavior     | No missing                   |
| recent_30d_orders      | Numeric     | Number of orders in the last 30 days before cutoff  | Measures recent activity          | Filled with 0 when no orders |
| recent_90d_orders      | Numeric     | Number of orders in the last 90 days before cutoff  | Measures recent activity          | Filled with 0 when no orders |
| recent_30d_spend       | Numeric     | Total spend in the last 30 days before cutoff       | Measures recent monetary activity | Filled with 0 when no spend  |
| recent_90d_spend       | Numeric     | Total spend in the last 90 days before cutoff       | Measures recent monetary activity | Filled with 0 when no spend  |

## Basket Features

| Feature                       | Type    | Definition                                    | Rationale                     | Missing Policy |
| ----------------------------- | ------- | --------------------------------------------- | ----------------------------- | -------------- |
| avg_order_items               | Numeric | Average number of items per invoice           | Measures normal basket size   | No missing     |
| max_order_items               | Numeric | Maximum items in a single invoice             | Captures largest basket       | No missing     |
| min_order_items               | Numeric | Minimum items in a single invoice             | Captures smallest basket      | No missing     |
| avg_order_value_basket        | Numeric | Average invoice monetary value                | Measures typical basket value | No missing     |
| max_order_value               | Numeric | Maximum invoice monetary value                | Captures largest purchase     | No missing     |
| avg_unique_products_per_order | Numeric | Average number of unique products per invoice | Measures basket variety       | No missing     |

## Category Mix Features

The original dataset does not include an explicit product category column. Simple heuristic categories were created from keywords in product descriptions.

| Feature                   | Type        | Definition                                         | Rationale                                | Missing Policy |
| ------------------------- | ----------- | -------------------------------------------------- | ---------------------------------------- | -------------- |
| unique_categories         | Numeric     | Number of product categories purchased             | Measures category diversity              | No missing     |
| main_category             | Categorical | Customer's most common product category            | Captures product preference              | No missing     |
| main_category_ratio       | Numeric     | Share of purchases in the customer's main category | Measures strength of category preference | No missing     |
| category_ratio_BAG        | Numeric     | Share of purchases in BAG category                 | Category mix signal                      | No missing     |
| category_ratio_CHRISTMAS  | Numeric     | Share of purchases in CHRISTMAS category           | Category mix signal                      | No missing     |
| category_ratio_HOME_DECOR | Numeric     | Share of purchases in HOME_DECOR category          | Category mix signal                      | No missing     |
| category_ratio_KITCHEN    | Numeric     | Share of purchases in KITCHEN category             | Category mix signal                      | No missing     |
| category_ratio_OTHER      | Numeric     | Share of purchases in OTHER category               | Category mix signal                      | No missing     |
| category_ratio_PAPER_CARD | Numeric     | Share of purchases in PAPER_CARD category          | Category mix signal                      | No missing     |

## Columns Not Used Directly as Model Features

These columns are kept in the feature table for reference but should not be used as normal model inputs:

- `Customer ID`
- `last_purchase`
- `first_purchase`
- `target`
