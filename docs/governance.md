# Boréal Marché Governance and Responsible AI

## 1. Purpose

This document summarizes the privacy, security, monitoring, and responsible AI practices used in the Boréal Marché Customer Intelligence Platform.

---

## 2. Privacy

The project follows data-minimization principles.

Only information needed for customer intelligence tasks should be processed.

Important practices include:

- avoid exposing customer identifiers unnecessarily;
- do not publish raw customer data;
- do not include sensitive personal information in logs;
- restrict access to production data;
- use aggregated data when possible;
- retain only information required for the project.

The project should be operated in a way that respects applicable Canadian and Quebec privacy requirements, including Law 25.

---

## 3. Security

Security practices include:

- secrets must not be committed to Git;
- API keys must be provided through environment variables or secure secret storage;
- containers should run with limited privileges;
- Docker images should use known and controlled base images;
- dependencies should be reviewed regularly;
- CI includes secret scanning;
- API inputs are validated with Pydantic;
- unexpected extra API fields are rejected.

Development passwords used in local Docker Compose are not intended for production deployment.

---

## 4. Logging

Prediction activity is stored in the application database for monitoring and audit purposes.

Logged prediction information includes operational model outputs such as:

- timestamp;
- customer identifier;
- return probability;
- at-risk probability;
- model threshold;
- retention-offer recommendation.

Logs should avoid unnecessary sensitive information.

---

## 5. Monitoring

The production monitoring system tracks both model behavior and operational API performance.

The monitoring process includes:

- total number of predictions;
- average return probability;
- average at-risk probability;
- retention-offer rate;
- prediction drift;
- feature drift;
- data-quality indicators;
- API request volume;
- average API latency;
- P95 API latency;
- API error rate;
- recommendation request volume;
- recommendation rule-fire rate;
- average number of recommendations returned.

Automated alerts are generated when monitored values exceed defined thresholds.

For example, the system can flag:

- significant prediction drift;
- feature drift;
- high API latency;
- excessive API error rate;
- degraded data quality.

Traffic simulation is available in:

`src/monitoring/traffic_simulator.py`

The simulator supports both normal traffic and deliberately shifted traffic so that drift detection and alert behavior can be tested.

Monitoring results are available through the API and Streamlit monitoring dashboard.

## 6. Model Retraining

Retraining is not performed automatically after every code change.

The retraining workflow can be manually triggered through:

`.github/workflows/retrain.yml`

This allows a retrained model to be reviewed before deployment.

---

## 7. Human Oversight

The retention model is a decision-support tool.

Its output should not automatically determine important customer outcomes without appropriate business review.

Users should consider:

- model confidence;
- data quality;
- model limitations;
- business context;
- possible bias.

---

## 8. AI-Assisted Development

AI tools were used during development to support activities such as:

- code generation;
- debugging;
- code review;
- documentation;
- test creation;
- deployment configuration.

AI-generated suggestions were reviewed and adapted before being included in the project.

Examples of corrections and validation performed by the developer include:

- testing generated API code locally;
- validating Docker and Docker Compose configuration;
- verifying model outputs;
- checking CI workflows;
- correcting configuration and indentation errors;
- testing database logging;
- validating provider behavior and assistant grounding.

AI-generated code was not accepted blindly.

---

## 9. Responsible AI Considerations

The project should avoid using predictions in ways that create unfair treatment of customers.

Potential risks include:

- historical-data bias;
- unequal representation of customer groups;
- model drift;
- incorrect predictions;
- over-reliance on automated decisions.

The system should be reviewed periodically and updated when data or business conditions change.

---

## 10. Limitations

The governance controls in this student project demonstrate responsible deployment practices but are not a replacement for a full production security, legal, or privacy review.

## 11. Automated-Decision Register

| Item                           | Description                                                                                                                                           |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Decision                       | Recommend whether a customer should receive a retention offer                                                                                         |
| Personal information used      | Customer purchasing history transformed into behavioural and transactional features                                                                   |
| Main factors                   | Recency, frequency, monetary value, order behaviour, product/category patterns, and recent purchasing activity                                        |
| Model output                   | Return probability, at-risk probability, and retention-offer recommendation                                                                           |
| Fully automated final decision | No                                                                                                                                                    |
| Human review                   | A business user must review the recommendation before an important customer action is taken                                                           |
| Customer rights                | A customer may request information about the data and main factors used and may request human review or correction of inaccurate personal information |

The model is therefore used as a decision-support system rather than as the final authority for customer treatment.

---

## 12. Human Approval and Automated-Decision Notice

Boréal Marché does not allow the retention model alone to make an important final customer decision.

A human reviewer must approve an action when the prediction could materially affect the customer.

If the system were used to make a decision based exclusively on automated processing of personal information, the customer would be informed of the automated nature of the decision and would be given an opportunity to present observations to a staff member able to review the decision.

This control follows the guidance of the Commission d'accès à l'information du Québec concerning decisions based exclusively on automated processing.

---

## 13. Data-Minimization Audit

Each model feature was reviewed for whether it is needed for the retention prediction task.

The model uses behavioural and transactional information such as:

- purchase frequency;
- monetary value;
- recency;
- number of products and orders;
- order timing;
- recent spending and order activity;
- product-category ratios.

Direct identifiers are not used as predictive model features.

Customer ID is retained only when operationally necessary to retrieve a customer record, log a prediction, or support auditing.

The project does not intentionally use sensitive attributes such as health information, religion, ethnicity, political beliefs, or biometric information.

Features that do not contribute to the stated customer-retention purpose should be removed rather than collected or retained unnecessarily.

---

## 14. Fairness Audit and Mitigation Policy

Fairness evaluation must compare model performance across:

- region;
- tenure band;
- spend quartile.

For each group, the project evaluates:

- recall;
- precision;
- selection rate.

A group is flagged when its recall is more than 5 percentage points below the overall recall.

If a fairness issue is detected, possible mitigations include:

1. Rebalancing or reweighting training data to reduce under-representation of affected groups.
2. Reviewing or removing features that act as problematic proxies for protected or demographic characteristics.
3. Adjusting the decision threshold or introducing group-neutral business rules after evaluating the trade-off with precision and overall model performance.

Any mitigation must be evaluated for its effect on model accuracy, operational usefulness, and consistency of customer treatment.

---

## 15. Quebec Law 25 / CAI Verification

The project reviewed current primary guidance published by the Commission d'accès à l'information du Québec.

The guidance states that organizations making decisions based exclusively on automated processing of personal information must provide transparency about the automated decision and allow the affected person to present observations to a staff member capable of reviewing the decision.

When requested, organizations must also provide information about the personal information used, the reasons and main factors or parameters that led to the decision, and the person's right to have inaccurate personal information corrected.

Boréal Marché therefore uses human review for consequential retention actions and documents the data, factors, and model outputs involved in the recommendation.

## 16. Fairness Audit Results

The fairness audit was executed on the protected test dataset containing 5,256 customer records.

Overall model performance at the business threshold of 0.51 was:

- Recall: 0.3932
- Precision: 0.8310
- Selection rate: 0.2061

A group is flagged when its recall is more than 5 percentage points below the overall recall.

### Tenure Bands

The following tenure groups were flagged:

- 0-90 days: recall 0.1737, recall gap 0.2195
- 181-365 days: recall 0.2459, recall gap 0.1473

The 91-180 day and 365+ day groups were not flagged.

### Spend Quartiles

The following spend groups were flagged:

- Q1: recall 0.0075, recall gap 0.3857
- Q2: recall 0.0339, recall gap 0.3593
- Q3: recall 0.2790, recall gap 0.1142

Q4 was not flagged and had a recall of 0.7287.

This indicates that the current model performs substantially better for higher-spending customers than for lower-spending customers.

### Region

Several regions were flagged because their recall was more than 5 percentage points below the overall recall.

However, many regional groups contain very small numbers of observations. For example, some countries have fewer than 10 test records. These results should therefore be interpreted cautiously and should not be treated as strong evidence of systematic regional unfairness without more data.

The United Kingdom, which contains the majority of test records, was not flagged.

### Mitigations

The following mitigations should be considered:

1. Rebalance or reweight training data to improve representation of lower-spend and under-represented customer groups.
2. Review features that may indirectly favour high-spending or long-tenure customers.
3. Evaluate alternative decision thresholds and compare their impact on recall, precision, and selection rates across groups.

Any mitigation should be evaluated against overall predictive performance and business usefulness before deployment.

The complete machine-readable fairness audit is stored in:

`docs/fairness_audit.json`
