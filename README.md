## SageMaker Training and Deployment

The Boréal Marché retention model was trained locally and prepared for deployment with Amazon SageMaker.

### Local Training

The training script is located at:

`src/models/sagemaker_train.py`

The model uses a `GradientBoostingClassifier` with the following tuned hyperparameters:

- `n_estimators = 113`
- `learning_rate = 0.07362749272194012`
- `max_depth = 2`
- `min_samples_split = 20`
- `min_samples_leaf = 9`

The local training run produced:

- Test PR-AUC: `0.7725758138770213`
- Training rows: `19,642`
- Test rows: `5,256`
- Final test cutoff: `2011-09-10 12:50:00`

The trained model is saved locally as:

`models/sagemaker/model.joblib`

Training metadata is saved as:

`models/sagemaker/training_metadata.json`

### SageMaker Training Data

The training dataset is stored in Amazon S3:

`customer_features_temporal.parquet`

S3 training prefix:

`s3://boreal-marche-sagemaker-835780011002/train/`

AWS Region:

`ca-central-1`

### SageMaker Training

The SageMaker training launcher is:

`scripts/run_sagemaker_training.py`

It uses:

- SageMaker Scikit-Learn container
- Framework version `1.4-2`
- Instance type `ml.m5.large`
- Region `ca-central-1`

The SageMaker training job is currently waiting for an AWS service quota increase for `ml.m5.large` training job usage.

### Inference and Deployment

A custom SageMaker inference script is available at:

`src/models/inference.py`

The deployment script is:

`scripts/deploy_sagemaker.py`

The planned SageMaker endpoint name is:

`boreal-marche-retention`

The FastAPI application supports both local and SageMaker inference through the `MODEL_BACKEND` environment variable.

Local inference:

`MODEL_BACKEND=local`

SageMaker inference:

`MODEL_BACKEND=sagemaker`

The `/predict` endpoint has been successfully tested locally with Customer ID `12346`.
