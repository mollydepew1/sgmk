# Use a lightweight Python base image
FROM python:3.9-slim

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the serving application code
COPY main.py .

# Expose the port that SageMaker will use
EXPOSE 8080

# Set the entry point to run the FastAPI server
# The container will run this command when it starts
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
