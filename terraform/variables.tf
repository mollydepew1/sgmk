variable "aws_region" {
  description = "The AWS region to create resources in."
  type        = string
  default     = "us-east-1"
}

variable "s3_bucket_name" {
  description = "The name of the S3 bucket for SageMaker artifacts."
  type        = string
  default     = "sagemaker-us-east-1-123456789012" # Replace with your desired bucket name
}

variable "sagemaker_role_name" {
  description = "The name of the IAM role for SageMaker execution."
  type        = string
  default     = "AmazonSageMaker-ExecutionRole"
}

# MLflow Variables
variable "mlflow_db_instance_class" {
  description = "The instance class for the MLflow RDS database."
  type        = string
  default     = "db.t3.micro"
}

variable "mlflow_db_username" {
  description = "The username for the MLflow database."
  type        = string
  default     = "mlflow"
  sensitive   = true
}

variable "mlflow_db_password" {
  description = "The password for the MLflow database."
  type        = string
  sensitive   = true
}
