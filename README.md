# Boréal Marché — Customer Intelligence Platform

Boréal Marché is an end-to-end AI customer intelligence platform developed as part of the Vanier College AI Development Project.

The project combines:

- customer retention prediction;
- product recommendations;
- a grounded customer assistant;
- FastAPI serving;
- Streamlit frontend;
- production monitoring;
- CI/CD;
- automated retraining;
- AWS ECS deployment;
- Amazon SageMaker training and deployment preparation.

---

## 1. Project Overview

The system contains three main AI capabilities.

### Customer Retention Prediction

A Gradient Boosting model estimates the probability that a customer will return.

The API provides:

- return probability;
- at-risk probability;
- business decision threshold;
- retention-offer recommendation.

### Product Recommendations

Association rules are used to recommend products based on items already present in a customer's basket.

The recommendation service reports:

- recommended products;
- confidence;
- lift;
- recommendation strategy.

### Customer Assistant

The assistant provides grounded answers using project policy documents.

Supported providers include:

- rule-based baseline;
- OpenAI;
- Ollama.

The assistant supports English and French interaction.

---

## 2. Dataset

The project uses the public UCI Online Retail II dataset.

The dataset was re-skinned as Boréal Marché for this educational capstone project.

Original raw dataset:

`1,067,371` rows

Main cleaning rules:

1. Remove cancelled invoices.
2. Remove non-positive quantities.
3. Remove non-positive prices.
4. Remove rows with missing Customer ID.

Customer-level temporal features are stored in:

`data/gold/customer_features_temporal.parquet`

---

## 3. Retention Model

The final retention model is a:

`GradientBoostingClassifier`

Selected hyperparameters:

- `n_estimators = 113`
- `learning_rate = 0.07362749272194012`
- `max_depth = 2`
- `min_samples_split = 20`
- `min_samples_leaf = 9`
- `random_state = 42`

Final evaluation metrics:

- PR-AUC: `0.7594`
- ROC-AUC: `0.7800`
- Brier score: `0.2010`
- Recall at top 10%: `0.2123`

Business threshold:

`0.51`

Final model:

`models/retention_model.joblib`

Metadata:

`models/retention_model_metadata.json`

---

## 4. API

The backend is implemented with FastAPI.

Run locally:

```bash
uvicorn src.api.app:app --reload --port 8010
```
