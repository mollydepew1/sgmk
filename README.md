# YOLO Model Training and Deployment with SageMaker Pipelines

This project provides an end-to-end solution for training and deploying a YOLO (You Only Look Once) object detection model using AWS SageMaker Pipelines. The deployment includes auto-scaling based on queue depth.

## Project Structure

```
.
├── Dockerfile              # Custom container definition
├── README.md               # This file
├── requirements.txt        # Python dependencies
├── pipeline.py            # SageMaker Pipeline definition
└── src/
    ├── train.py           # Training script
    └── inference.py       # Inference script
```

## Prerequisites

1. AWS Account with appropriate permissions
2. AWS CLI configured with credentials
3. Python 3.9+
4. Docker (for custom container support)
5. SageMaker Execution Role with necessary permissions

## Setup

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure AWS Credentials**
   Ensure your AWS credentials are configured with sufficient permissions for SageMaker, S3, IAM, and CloudWatch.

3. **Prepare Dataset**
   - Organize your dataset in YOLO format
   - Upload to an S3 bucket
   - Create a `data.yaml` file with dataset configuration

## Usage

### 1. Run the Pipeline

```bash
python pipeline.py \
    --role-arn <your-sagemaker-execution-role-arn> \
    --bucket <your-s3-bucket> \
    --region <aws-region>
```

### 2. Deploy with Auto-scaling

After the pipeline completes, deploy the model with auto-scaling:

```python
from pipeline import deploy_endpoint_with_autoscaling

model_package_arn = "<model-package-arn-from-pipeline>"
deploy_endpoint_with_autoscaling(
    model_package_arn=model_package_arn,
    endpoint_name="yolo-endpoint",
    instance_type="ml.m5.large",
    initial_instance_count=1,
    region="us-west-2"
)
```

## Auto-scaling Configuration

The endpoint is configured with target tracking auto-scaling based on the `ApproximateBacklogSizePerInstance` metric. It will automatically scale:
- **Out**: When the backlog per instance exceeds 1000 messages
- **In**: When the backlog per instance is below 1000 messages
- **Cooldown**: 60s scale-out, 300s scale-in
- **Instance Range**: 1-5 instances

## Monitoring

Monitor your deployment using Amazon CloudWatch:
- `ApproximateBacklogSizePerInstance`
- `CPUUtilization`
- `MemoryUtilization`
- `GPUUtilization` (if using GPU instances)

## Cleanup

To avoid unnecessary charges, delete the endpoint and related resources when not in use:

```python
import boto3

sm_client = boto3.client('sagemaker', region_name='us-west-2')
sm_client.delete_endpoint(EndpointName='yolo-endpoint')
sm_client.delete_endpoint_config(EndpointConfigName='yolo-endpoint-config')
sm_client.delete_model(ModelName='yolo-endpoint-model')
```

## Security

- Ensure proper IAM roles and policies are in place
- Enable VPC for network isolation
- Use encryption at rest and in transit
- Monitor API access using CloudTrail

## License

This project is licensed under the MIT License - see the LICENSE file for details.
