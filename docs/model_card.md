# Boréal Marché Retention Model Card

## 1. Model Overview

**Model name:** Boréal Marché Customer Retention Model  
**Model type:** Gradient Boosting Classifier  
**Purpose:** Estimate the probability that a customer will return and identify customers who may need a retention offer.

The model is part of the Boréal Marché Customer Intelligence Platform.

---

## 2. Intended Use

The model is intended to support customer-retention decisions.

It can be used to:

- estimate customer return probability;
- estimate customer at-risk probability;
- identify customers who may benefit from a retention offer;
- support marketing and customer-service decisions.

The prediction should be considered decision support and should not be treated as an automatic final business decision.

---

## 3. Input Features

The model uses customer-level behavioral features created from historical transaction data.

The exact feature list is stored in:

`models/retention_model_metadata.json`

The API uses the same feature order when generating predictions.

---

## 4. Training and Validation

The model was developed using temporal validation so that earlier customer activity was used for training and later customer activity was used for evaluation.

Several classification algorithms were compared before selecting the final model.

The final model is a tuned Gradient Boosting Classifier.

Selected hyperparameters:

- `n_estimators`: 113
- `learning_rate`: 0.07362749272194012
- `max_depth`: 2
- `min_samples_split`: 20
- `min_samples_leaf`: 9
- `random_state`: 42

---

## 5. Final Test Performance

Final test metrics:

- PR-AUC: 0.7594
- ROC-AUC: 0.7800
- Brier score: 0.2010
- Recall at top 10%: 0.2123

The selected business decision threshold is:

`0.51`

---

## 6. Model Output

The API returns:

- return probability;
- at-risk probability;
- decision threshold;
- whether a retention offer is recommended.

Example:

A return probability of `0.10` corresponds approximately to an at-risk probability of `0.90`.

If the customer meets the business threshold, the system can recommend a retention offer.

---

## 7. Limitations

The model has several limitations:

- predictions depend on the quality of historical transaction data;
- customer behavior can change over time;
- the model may become less accurate if purchasing patterns change significantly;
- customers with limited transaction history may be harder to predict accurately;
- model predictions should not be used as the sole basis for important decisions.

---

## 8. Monitoring

Production predictions are logged to the application database.

The monitoring process tracks:

- number of predictions;
- average return probability;
- average at-risk probability;
- retention-offer rate.

The monitoring script is:

`src/monitoring/check_predictions.py`

Changes in these values may indicate changes in customer behavior or possible model drift.

---

## 9. Retraining

The final model can be regenerated using:

`src/models/save_final_model.py`

A GitHub Actions workflow is also available:

`.github/workflows/retrain.yml`

Retraining is manually triggered so that a new model is reviewed before it replaces the production model.

---

## 10. Privacy and Responsible Use

Customer information should be handled according to applicable privacy and data-protection requirements.

Only data required for the prediction task should be used.

Sensitive customer information should not be exposed through logs, API responses, or source-code repositories.

Model predictions should be used to support human decision-making rather than unfairly discriminate against individual customers.

---

## 11. Model Artifact

Final model:

`models/retention_model.joblib`

Model metadata:

`models/retention_model_metadata.json`

---

## 12. Version

Current project model version:

`1.0`
