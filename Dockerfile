# Use the SageMaker PyTorch image as base
FROM 763104351884.dkr.ecr.us-west-2.amazonaws.com/pytorch-training:1.13.1-gpu-py39

# Install required packages
RUN pip install --upgrade pip && \
    pip install opencv-python numpy matplotlib Pillow boto3 pyyaml ultralytics

# Set environment variables
ENV PYTHONUNBUFFERED=TRUE
ENV PYTHONDONTWRITEBYTECODE=TRUE
ENV PATH="/opt/ml/code:${PATH}"

# Copy training and inference code
COPY src/ /opt/ml/code/
WORKDIR /opt/ml/code

# Set the entrypoint
ENTRYPOINT ["python", "train.py"]
