# MLflow Tracking and Model Promotion Policy

## MLflow tracking

All Optuna tuning trials for the two selected Head A models were logged to MLflow.

The two tuned model families were:

- Gradient Boosting
- Logistic Regression

Each tuning trial recorded:

- hyperparameters
- mean temporal cross-validation PR-AUC
- fold-level PR-AUC values
- trial outcome, including pruned trials

The parent MLflow runs also recorded the best PR-AUC and the best hyperparameters found during each study.

## Model comparison

Gradient Boosting remained the strongest Head A model after tuning.

Default temporal PR-AUC:

- Gradient Boosting: approximately 0.7292
- Logistic Regression: approximately 0.7276

Tuned temporal PR-AUC was approximately:

- Gradient Boosting: 0.732
- Logistic Regression: 0.730

The tuned Gradient Boosting model was therefore selected for calibration and final evaluation.

## Promotion policy

A model may be promoted only if all of the following conditions are satisfied:

1. Data-quality and leakage checks pass.
2. The model uses the approved preprocessing pipeline.
3. Temporal validation is used rather than random validation as the main decision evidence.
4. PR-AUC is not worse than the currently approved model.
5. Brier score and calibration quality are reviewed.
6. The expected-profit result at the selected threshold is acceptable.
7. No protected final test data is used during training, tuning, calibration, or threshold selection.
8. Segment-level error analysis does not reveal an unacceptable failure mode.
9. Fairness and governance checks required by the project pass.
10. A human reviewer approves promotion.

A candidate that fails any mandatory gate is not promoted.

## Rollback principle

The serving application should resolve the approved model through the MLflow model registry or model alias.

If a newly promoted model causes a regression, the alias can be moved back to the previous approved model without rebuilding the application.
