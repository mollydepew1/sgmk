terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# S3 bucket for SageMaker artifacts
resource "aws_s3_bucket" "sagemaker_mlops_bucket" {
  bucket = var.s3_bucket_name

  tags = {
    Name = "SageMaker MLOps Bucket"
  }
}

# IAM role for SageMaker execution
resource "aws_iam_role" "sagemaker_execution_role" {
  name = var.sagemaker_role_name

  assume_role_policy = jsonencode({
    Version   = "2012-10-17",
    Statement = [
      {
        Action    = "sts:AssumeRole",
        Effect    = "Allow",
        Principal = {
          Service = "sagemaker.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "SageMaker Execution Role"
  }
}

# Attach SageMaker full access policy to the role
resource "aws_iam_role_policy_attachment" "sagemaker_full_access" {
  role       = aws_iam_role.sagemaker_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSageMakerFullAccess"
}

# Policy to allow the role to access the S3 bucket
resource "aws_iam_policy" "sagemaker_s3_access" {
  name        = "SageMakerS3AccessPolicy"
  description = "Allows SageMaker to access the specific S3 bucket."

  policy = jsonencode({
    Version   = "2012-10-17",
    Statement = [
      {
        Action   = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ],
        Effect   = "Allow",
        Resource = [
          aws_s3_bucket.sagemaker_mlops_bucket.arn,
          "${aws_s3_bucket.sagemaker_mlops_bucket.arn}/*"
        ]
      }
    ]
  })
}

# Attach the S3 access policy to the role
resource "aws_iam_role_policy_attachment" "sagemaker_s3_access" {
  role       = aws_iam_role.sagemaker_execution_role.name
  policy_arn = aws_iam_policy.sagemaker_s3_access.arn
}
