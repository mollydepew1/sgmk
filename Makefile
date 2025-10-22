# Makefile for SageMaker YOLOv5 Pipeline

# Default shell
SHELL := /bin/bash

# Python interpreter
PYTHON := python3

# Docker and ECR settings - PLEASE FILL THESE IN
AWS_ACCOUNT_ID ?= "738296499320"
AWS_REGION ?= "us-east-1"        # Your AWS Region
ECR_REPOSITORY ?= "yolo-serving" # Your ECR repository name
IMAGE_TAG ?= "latest"

.PHONY: all sync lint pipeline upload-data login build-and-push train-local serve-local test-inference mlflow-ui

all: sync lint

# Sync dependencies using uv, creating the venv if it doesn't exist
sync:
	@if [ ! -d ".uv" ]; then \
		echo "Creating uv virtual environment..."; \
		uv venv; \
	fi
	@echo "Syncing dependencies with uv..."
	uv pip3 sync pyproject.toml

# Lint Python files
lint:
	@echo "Linting Python files..."
	@# Ensure pylint is installed in the uv environment
	uv pip install pylint
	uv run -- pylint --rcfile=.pylintrc pipeline.py src/ utils/ train_local.py serve_local.py test_inference.py

# Run the SageMaker Pipeline, which now includes deployment
pipeline:
	@echo "Running the end-to-end SageMaker pipeline (including deployment)..."
	uv run -- $(PYTHON) pipeline.py

# Upload data to S3
upload-data:
	@echo "Uploading data to S3..."
	uv run -- $(PYTHON) utils/upload_data.py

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

# --- Local Development Commands ---

# Run training locally
train-local:
	@echo "Running local training..."
	uv run -- $(PYTHON) train_local.py

# Serve the model locally
serve-local:
	@echo "Starting local inference server..."
	uv run -- $(PYTHON) serve_local.py

# Test the local inference server
test-inference:
	@echo "Testing local inference server..."
	uv run -- $(PYTHON) test_inference.py

# Start the MLflow UI
mlflow-ui:
	@echo "Starting MLflow UI..."
	@echo "Navigate to http://127.0.0.1:5002 in your browser."
	uv run -- mlflow ui --host 0.0.0.0 --port 5002
