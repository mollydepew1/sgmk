output "s3_bucket_arn" {
  description = "The ARN of the S3 bucket."
  value       = aws_s3_bucket.sagemaker_mlops_bucket.arn
}

output "sagemaker_role_arn" {
  description = "The ARN of the SageMaker execution role."
  value       = aws_iam_role.sagemaker_execution_role.arn
}

# MLflow Outputs
output "mlflow_tracking_uri" {
  description = "The URL of the MLflow tracking server."
  value       = "http://${aws_lb.mlflow_alb.dns_name}"
}

output "mlflow_artifacts_bucket" {
  description = "The S3 bucket for MLflow artifacts."
  value       = aws_s3_bucket.mlflow_artifacts.bucket
}

output "mlflow_db_endpoint" {
  description = "The endpoint of the MLflow RDS database."
  value       = aws_db_instance.mlflow_db.endpoint
  sensitive   = true
}
