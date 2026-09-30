# Head A — Model Spot-Check Report

## Dataset

- Customer rows: 5,256
- Model features: 33
- Training rows: 4,204
- Test rows: 1,052
- Cross-validation: 5 folds
- Primary metric: PR-AUC

## Baselines

| Model                             | PR-AUC | ROC-AUC | Brier Score | Recall@Top10% | Fit Time |
| --------------------------------- | -----: | ------: | ----------: | ------------: | -------: |
| DummyClassifier                   | 0.4355 |  0.5000 |      0.2458 |        0.0934 |  0.028 s |
| Business Rule: recency <= 90 days | 0.5809 |  0.6864 |      0.2992 |        0.1573 | ~0.001 s |

## Models

| Model               | PR-AUC | ROC-AUC | Brier Score | Recall@Top10% | Fit Time |
| ------------------- | -----: | ------: | ----------: | ------------: | -------: |
| Logistic Regression | 0.7592 |  0.7925 |      0.1825 |        0.2086 |  0.085 s |

## Notes

- The same preprocessing and cross-validation folds are used for all models.
- The final test set is kept separate and is not used during model comparison.
- More model families will be added before selecting the top two models.
