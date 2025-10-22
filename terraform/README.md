# MLflow Tracking Server on AWS

This Terraform configuration deploys a production-ready MLflow tracking server on AWS using:

- **ECS Fargate** for running the MLflow server (serverless containers)
- **RDS PostgreSQL** for the backend store (experiment metadata)
- **S3** for artifact storage (models, plots, files)
- **Application Load Balancer** for high availability
- **VPC** with public and private subnets for security

## Architecture

```
Internet → ALB (Public) → ECS Fargate (Private) → RDS PostgreSQL (Private)
                                ↓
                           S3 Artifacts
```

## Prerequisites

1. **AWS CLI** configured with credentials
2. **Terraform** >= 1.0
3. AWS account with appropriate permissions

## Deployment Steps

### 1. Configure Variables

Copy the example variables file and customize it:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` and set:
- `aws_region`: Your AWS region
- `s3_bucket_name`: A globally unique S3 bucket name
- `mlflow_db_password`: A strong password for the database

### 2. Initialize Terraform

```bash
terraform init
```

### 3. Review the Plan

```bash
terraform plan
```

### 4. Deploy

```bash
terraform apply
```

This will take ~10-15 minutes to create all resources.

### 5. Get the MLflow Tracking URI

After deployment completes, get the tracking server URL:

```bash
terraform output mlflow_tracking_uri
```

Example output: `http://mlflow-alb-123456789.us-east-1.elb.amazonaws.com`

## Update Your Project Configuration

Update `config.yaml` to use the deployed MLflow server:

```yaml
mlflow:
  tracking_uri: "http://mlflow-alb-123456789.us-east-1.elb.amazonaws.com"
  experiment_name: "YOLO_Object_Detection"
```

## Cost Estimate

Monthly costs (us-east-1, approximate):

- **ECS Fargate** (0.5 vCPU, 1GB RAM): ~$15/month
- **RDS db.t3.micro**: ~$15/month
- **Application Load Balancer**: ~$20/month
- **NAT Gateway**: ~$32/month
- **S3 Storage**: Variable (pay per GB)
- **Data Transfer**: Variable

**Total**: ~$82/month + storage and transfer

## Cost Optimization

For development/testing:

1. **Stop when not in use**: Scale ECS service to 0 desired tasks
   ```bash
   aws ecs update-service --cluster mlflow-cluster --service mlflow-service --desired-count 0
   ```

2. **Use smaller RDS instance**: Change to `db.t3.micro` (already default)

3. **Delete when not needed**: Run `terraform destroy`

## Security Considerations

### Current Setup (Development)
- ALB is publicly accessible on port 80
- No authentication on MLflow UI

### Production Recommendations

1. **Add HTTPS**: Configure ACM certificate and HTTPS listener
2. **Add Authentication**: 
   - Use AWS Cognito with ALB authentication
   - Or implement MLflow basic auth
3. **Restrict Access**: Update ALB security group to allow only your IP/VPN
4. **Enable Encryption**: 
   - RDS encryption at rest
   - S3 bucket encryption
5. **Use Secrets Manager**: Store DB password in AWS Secrets Manager

## Accessing MLflow

### From Local Machine

```python
import mlflow

mlflow.set_tracking_uri("http://mlflow-alb-123456789.us-east-1.elb.amazonaws.com")
mlflow.set_experiment("my-experiment")

with mlflow.start_run():
    mlflow.log_param("param1", 5)
    mlflow.log_metric("metric1", 0.85)
```

### From SageMaker Training Job

Update your training script to use the MLflow tracking URI:

```python
import mlflow
import os

# Get tracking URI from environment or config
tracking_uri = os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow-alb-123456789.us-east-1.elb.amazonaws.com")
mlflow.set_tracking_uri(tracking_uri)
```

## Monitoring

### CloudWatch Logs

View MLflow server logs:

```bash
aws logs tail /ecs/mlflow --follow
```

### ECS Service Status

```bash
aws ecs describe-services --cluster mlflow-cluster --services mlflow-service
```

### RDS Metrics

Check database performance in AWS Console → RDS → mlflow-db → Monitoring

## Troubleshooting

### MLflow UI not accessible

1. Check ECS service is running:
   ```bash
   aws ecs describe-services --cluster mlflow-cluster --services mlflow-service
   ```

2. Check ALB target health:
   ```bash
   aws elbv2 describe-target-health --target-group-arn <target-group-arn>
   ```

3. Check security groups allow traffic

### Database connection issues

1. Verify RDS is available:
   ```bash
   aws rds describe-db-instances --db-instance-identifier mlflow-db
   ```

2. Check security group rules allow ECS → RDS on port 5432

### S3 access issues

1. Verify ECS task role has S3 permissions
2. Check S3 bucket policy

## Cleanup

To destroy all resources:

```bash
terraform destroy
```

**Warning**: This will delete:
- All MLflow experiments and runs (metadata in RDS)
- All artifacts in S3 (unless versioning is enabled)
- The entire infrastructure

## Backup and Recovery

### Backup RDS

Automated backups are enabled by default. To create a manual snapshot:

```bash
aws rds create-db-snapshot --db-instance-identifier mlflow-db --db-snapshot-identifier mlflow-backup-$(date +%Y%m%d)
```

### Backup S3 Artifacts

Enable S3 versioning (already enabled in this config) and consider:
- S3 replication to another region
- S3 lifecycle policies for old versions

## Scaling

### Horizontal Scaling

Increase ECS service desired count:

```bash
aws ecs update-service --cluster mlflow-cluster --service mlflow-service --desired-count 2
```

### Vertical Scaling

Update task definition with more CPU/memory:

1. Edit `mlflow.tf` and change `cpu` and `memory` values
2. Run `terraform apply`

### Database Scaling

Upgrade RDS instance class:

1. Edit `terraform.tfvars` and change `mlflow_db_instance_class`
2. Run `terraform apply`

## Additional Resources

- [MLflow Documentation](https://mlflow.org/docs/latest/index.html)
- [AWS ECS Best Practices](https://docs.aws.amazon.com/AmazonECS/latest/bestpracticesguide/intro.html)
- [MLflow on AWS](https://aws.amazon.com/blogs/machine-learning/managing-your-machine-learning-lifecycle-with-mlflow-and-amazon-sagemaker/)
