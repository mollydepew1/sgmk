import os
import boto3
import sagemaker
import yaml
from sagemaker.pytorch import PyTorch
from sagemaker.workflow.pipeline import Pipeline
from sagemaker.workflow.steps import TrainingStep, ProcessingStep
from sagemaker.workflow.parameters import ParameterString
from sagemaker.workflow.model_step import ModelStep
from sagemaker.model import Model
from sagemaker.workflow.pipeline_context import PipelineSession
from sagemaker.workflow.functions import Join

def get_pipeline(
    role_arn=None,
    default_bucket=None,
    model_package_group_name="YOLOModelPackageGroup",
    pipeline_name="YOLOTrainingPipeline",
    region="us-west-2",
    training_hyperparameters=None,
    ecr_image_uri=None,
):
    """Gets a SageMaker ML Pipeline instance for YOLO training and deployment."""
    
    # Initialize SageMaker session
    boto_session = boto3.Session(region_name=region)
    sagemaker_session = sagemaker.Session(
        boto_session=boto_session, default_bucket=default_bucket
    )
    pipeline_session = PipelineSession()
    
    # Define parameters
    model_approval_status = ParameterString(
        name="ModelApprovalStatus", default_value="Approved"
    )
    
    # Define training step
    estimator = PyTorch(
        entry_script="train.py",
        source_dir="src",
        role=role_arn,
        framework_version="1.13.1",
        py_version="py39",
        instance_type="ml.p3.2xlarge",
        instance_count=1,
        volume_size=50,
        hyperparameters=training_hyperparameters,
        sagemaker_session=pipeline_session,
    )
    
    step_train = TrainingStep(
        name="TrainYOLOModel",
        estimator=estimator,
        inputs={
            "training": "s3://sagemaker-us-east-1-mollly-testing/data/data.yaml"  # Update with your data path
        },
    )
    
    # Create model for registration, using the custom serving container
    model = Model(
        image_uri=ecr_image_uri,
        model_data=step_train.properties.ModelArtifacts.S3ModelArtifacts,
        sagemaker_session=pipeline_session,
        role=role_arn,
    )
    
    # Create model step
    step_create_model = ModelStep(
        name="CreateYOLOModel",
        step_args=model.create(instance_type="ml.m5.large"),
    )
    
    # Deploy model with auto-scaling
    endpoint_name = "yolo-endpoint"
    model_package_group_name = "YOLOModelPackageGroup"
    
    # Create model package
    model_package_args = model.register(
        content_types=["application/x-image"],
        response_types=["application/json"],
        inference_instances=["ml.t2.medium", "ml.m5.large"],
        transform_instances=["ml.m5.large"],
        model_package_group_name=model_package_group_name,
        approval_status=model_approval_status,
    )
    
    step_register = ModelStep(
        name="RegisterYOLOModel",
        step_args=model_package_args,
    )
    
    # Create pipeline
    pipeline = Pipeline(
        name=pipeline_name,
        parameters=[model_approval_status],
        steps=[step_train, step_create_model, step_register],
        sagemaker_session=pipeline_session,
    )
    
    return pipeline

def deploy_endpoint_with_autoscaling(model_package_arn, endpoint_name, instance_type, initial_instance_count, region, role_arn):
    """Deploy model to an endpoint with auto-scaling"""
    sm_client = boto3.client('sagemaker', region_name=region)
    
    # Create model
    model_name = f"{endpoint_name}-model"
    container_list = [{'ModelPackageName': model_package_arn}]
    
    try:
        create_model_response = sm_client.create_model(
            ModelName=model_name,
            Containers=container_list,
            ExecutionRoleArn=role_arn
        )
        print(f"Created Model: {create_model_response['ModelArn']}")
    except Exception as e:
        if "ResourceInUse" in str(e):
            print(f"Model {model_name} already exists")
        else:
            raise e
    
    # Create endpoint config
    endpoint_config_name = f"{endpoint_name}-config"
    try:
        create_endpoint_config_response = sm_client.create_endpoint_config(
            EndpointConfigName=endpoint_config_name,
            ProductionVariants=[
                {
                    'VariantName': 'AllTraffic',
                    'ModelName': model_name,
                    'InitialInstanceCount': initial_instance_count,
                    'InstanceType': instance_type,
                    'InitialVariantWeight': 1
                }
            ]
        )
        print(f"Created Endpoint Config: {endpoint_config_name}")
    except Exception as e:
        if "ResourceInUse" in str(e):
            print(f"Endpoint config {endpoint_config_name} already exists")
        else:
            raise e
    
    # Create or update endpoint
    try:
        create_endpoint_response = sm_client.create_endpoint(
            EndpointName=endpoint_name,
            EndpointConfigName=endpoint_config_name
        )
        print(f"Created Endpoint: {endpoint_name}")
    except Exception as e:
        if "ResourceInUse" in str(e):
            print(f"Updating endpoint {endpoint_name} with new config")
            sm_client.update_endpoint(
                EndpointName=endpoint_name,
                EndpointConfigName=endpoint_config_name
            )
        else:
            raise e
    
    # Configure auto-scaling
    application_autoscaling = boto3.client('application-autoscaling', region_name=region)
    resource_id = f"endpoint/{endpoint_name}/variant/AllTraffic"
    
    # Register scalable target
    application_autoscaling.register_scalable_target(
        ServiceNamespace='sagemaker',
        ResourceId=resource_id,
        ScalableDimension='sagemaker:variant:DesiredInstanceCount',
        MinCapacity=1,
        MaxCapacity=5,
        RoleARN=role_arn
    )
    
    # Configure target tracking scaling policy
    application_autoscaling.put_scaling_policy(
        PolicyName=f"{endpoint_name}-scaling-policy",
        ServiceNamespace='sagemaker',
        ResourceId=resource_id,
        ScalableDimension='sagemaker:variant:DesiredInstanceCount',
        PolicyType='TargetTrackingScaling',
        TargetTrackingScalingPolicyConfiguration={
            'TargetValue': 1000.0,  # Target value for ApproximateBacklogSizePerInstance
            'PredefinedMetricSpecification': {
                'PredefinedMetricType': 'SageMakerVariantApproximateBacklogSizePerInstance',
            },
            'ScaleInCooldown': 300,  # 5 minutes
            'ScaleOutCooldown': 60,   # 1 minute
        }
    )
    
    print(f"Auto-scaling configured for endpoint: {endpoint_name}")

if __name__ == "__main__":
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    aws_config = config['aws']
    training_config = config['training']
    sagemaker_config = config['sagemaker']
    mlflow_config = config['mlflow']

    # Add MLflow config to hyperparameters
    training_hyperparameters = {**training_config, **mlflow_config}

    # Construct the ECR image URI from config
    account_id = aws_config['role_arn'].split(':')[4]
    ecr_image_uri = f"{account_id}.dkr.ecr.{aws_config['region']}.amazonaws.com/{sagemaker_config.get('ecr_repository', 'yolo-serving')}:{sagemaker_config.get('image_tag', 'latest')}"

    # Create and upsert the pipeline
    pipeline = get_pipeline(
        role_arn=aws_config['role_arn'],
        default_bucket=aws_config['bucket'],
        region=aws_config['region'],
        training_hyperparameters=training_hyperparameters,
        ecr_image_uri=ecr_image_uri
    )

    # Upsert the pipeline
    pipeline.upsert(role_arn=aws_config['role_arn'])

    # Execute the pipeline
    execution = pipeline.start()
    print(f"Started pipeline execution: {execution.arn}")

    print("Waiting for pipeline to complete...")
    execution.wait()
    print("Pipeline execution complete.")

    # Describe the pipeline execution to get the model package ARN
    execution_description = execution.describe()
    model_package_arn = None
    for step in execution_description['PipelineExecutionSteps']:
        if step['StepName'] == 'RegisterYOLOModel':
            model_package_arn = step['Metadata']['RegisterModel']['Arn']
            break

    if model_package_arn:
        print(f"Found model package ARN: {model_package_arn}")
        # Update the config file with the new model package ARN
        config['sagemaker']['model_package_arn'] = model_package_arn
        with open('config.yaml', 'w') as f:
            yaml.dump(config, f)
        print("Updated config.yaml with new model package ARN.")

        # Deploy the model
        print("Deploying model to endpoint...")
        deploy_endpoint_with_autoscaling(
            model_package_arn=model_package_arn,
            endpoint_name=config['sagemaker']['endpoint_name'],
            instance_type=config['sagemaker']['instance_type'],
            initial_instance_count=config['sagemaker']['initial_instance_count'],
            region=config['aws']['region'],
            role_arn=config['aws']['role_arn']
        )
        print(f"Deployment complete. Endpoint name: {config['sagemaker']['endpoint_name']}")
    else:
        print("Could not find model package ARN in pipeline execution steps.")


