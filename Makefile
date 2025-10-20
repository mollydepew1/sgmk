# Makefile for SageMaker YOLOv5 Pipeline

# Default shell
SHELL := /bin/bash

# Python interpreter
PYTHON := python3

# Docker and ECR settings - PLEASE FILL THESE IN
AWS_ACCOUNT_ID ?= "123456789012"  # Your AWS Account ID
AWS_REGION ?= "us-east-1"        # Your AWS Region
ECR_REPOSITORY ?= "yolo-serving" # Your ECR repository name
IMAGE_TAG ?= "latest"

.PHONY: all install lint pipeline upload-data login build-and-push

all: install lint

# Install Python dependencies
install:
	@echo "Installing dependencies..."
	$(PYTHON) -m pip install -r requirements.txt

# Lint Python files
lint:
	@echo "Linting Python files..."
	@if ! command -v pylint &> /dev/null; then \
		echo "pylint not found, installing..."; \
		$(PYTHON) -m pip install pylint; \
	fi
	pylint --rcfile=.pylintrc pipeline.py src/

# Run the SageMaker Pipeline, which now includes deployment
pipeline:
	@echo "Running the end-to-end SageMaker pipeline (including deployment)..."
	$(PYTHON) pipeline.py

# Upload data to S3
upload-data:
	@echo "Uploading data to S3..."
	$(PYTHON) utils/upload_data.py

# --- Docker Commands ---

# Log in to AWS ECR
login:
	@echo "Logging in to AWS ECR..."
	aws ecr get-login-password --region $(AWS_REGION) | docker login --username AWS --password-stdin $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com

# Build the Docker image and push it to ECR
build-and-push:
	@echo "Building and pushing Docker image to ECR..."
	@# Build the image
	docker build -t $(ECR_REPOSITORY):$(IMAGE_TAG) -f serve/Dockerfile serve/
	@# Tag the image for ECR
	docker tag $(ECR_REPOSITORY):$(IMAGE_TAG) $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPOSITORY):$(IMAGE_TAG)
	@# Push the image to ECR
	docker push $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPOSITORY):$(IMAGE_TAG)
	@echo "Image pushed successfully."
