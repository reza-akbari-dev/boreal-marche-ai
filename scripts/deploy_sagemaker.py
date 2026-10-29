import boto3
import sagemaker
from sagemaker.sklearn.model import SKLearnModel


ROLE_ARN = (
    "arn:aws:iam::835780011002:"
    "role/BorealMarcheSageMakerRole"
)

REGION = "ca-central-1"

MODEL_DATA = (
    "s3://boreal-marche-sagemaker-835780011002/"
    "output/YOUR_TRAINING_JOB/output/model.tar.gz"
)

ENDPOINT_NAME = "boreal-marche-retention"


boto_session = boto3.Session(
    region_name=REGION
)

session = sagemaker.Session(
    boto_session=boto_session
)


model = SKLearnModel(
    model_data=MODEL_DATA,
    role=ROLE_ARN,
    entry_point="inference.py",
    source_dir="src/models",
    framework_version="1.4-2",
    py_version="py3",
    sagemaker_session=session,
)


predictor = model.deploy(
    initial_instance_count=1,
    instance_type="ml.m5.large",
    endpoint_name=ENDPOINT_NAME,
)


print(
    "Endpoint created:",
    predictor.endpoint_name
)