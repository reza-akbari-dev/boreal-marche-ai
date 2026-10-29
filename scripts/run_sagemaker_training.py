import sagemaker
from sagemaker.sklearn.estimator import SKLearn


ROLE_ARN = (
    "arn:aws:iam::835780011002:"
    "role/BorealMarcheSageMakerRole"
)

BUCKET = (
    "boreal-marche-sagemaker-835780011002"
)

REGION = "ca-central-1"

TRAIN_S3 = (
    f"s3://{BUCKET}/train/"
)

OUTPUT_S3 = (
    f"s3://{BUCKET}/output/"
)


session = sagemaker.Session(
    boto_session=__import__("boto3").Session(
        region_name=REGION
    )
)


estimator = SKLearn(
    entry_point="sagemaker_train.py",
    source_dir="src/models",
    role=ROLE_ARN,
    instance_type="ml.m5.large",
    instance_count=1,
    framework_version="1.4-2",
    py_version="py3",
    output_path=OUTPUT_S3,
    sagemaker_session=session,
    hyperparameters={
        "n-estimators": 113,
        "learning-rate": 0.07362749272194012,
        "max-depth": 2,
        "min-samples-split": 20,
        "min-samples-leaf": 9,
    },
)

estimator.fit(
    {
        "train": TRAIN_S3
    }
)

print(
    "Training job:",
    estimator.latest_training_job.name
)

print(
    "Model artifact:",
    estimator.model_data
)