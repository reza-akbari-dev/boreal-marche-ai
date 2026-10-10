# Head A Model Artifact

## Final artifact

The final retention model is stored as:

- `models/retention_model.joblib`
- `models/retention_model_metadata.json`

The model artifact contains:

- preprocessing
- the tuned Gradient Boosting classifier
- sigmoid probability calibration

The selected business threshold is stored in the metadata sidecar rather than
inside the classifier itself.

## Why joblib?

The model is saved with `joblib` because it is commonly used for scikit-learn
objects and efficiently stores Python objects that contain NumPy arrays.

Python `pickle` could also serialize the model, but `joblib` is more convenient
for this scikit-learn pipeline.

## Security risk

Both `joblib` and `pickle` can execute arbitrary Python code while loading a
serialized object.

For this reason, the application must only load model artifacts from trusted
sources. An unknown `.joblib` or `.pkl` file should never be loaded.

## Version brittleness

Serialized scikit-learn models may not work correctly with a different
scikit-learn version.

The metadata therefore records the scikit-learn version used when the artifact
was created.

Production environments should use compatible dependency versions.

## Why preprocessing is inside the artifact

The preprocessing pipeline is stored together with the model so that training
and prediction use exactly the same transformations.

This reduces the risk of:

- different missing-value handling
- different feature scaling
- different categorical encoding
- different feature ordering

Keeping preprocessing and the classifier together also makes deployment easier
because the API can pass the original model features directly to one saved
artifact.

## Final model

Model family:

`GradientBoostingClassifier`

Probability calibration:

`sigmoid`

Business threshold:

`0.51`

Final protected-test results:

- PR-AUC: 0.7594
- ROC-AUC: 0.7800
- Brier score: 0.2010
- Recall at top 10%: 0.2123
- Expected profit: $6,975

The protected final test set was not used for training, calibration, or
threshold selection.
