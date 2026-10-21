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

The monitoring process tracks:

- total number of predictions;
- average return probability;
- average at-risk probability;
- retention-offer rate.

The monitoring script is:

`src/monitoring/check_predictions.py`

Unexpected changes may indicate data drift, behavioral changes, or model-performance risk.

---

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
