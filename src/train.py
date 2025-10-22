import os
import json
import mlflow
from ultralytics import YOLO

def train():
    """Trains the YOLO model in a SageMaker environment with MLflow tracking."""
    # SageMaker provides hyperparameters in a JSON file.
    hyperparameters_file = '/opt/ml/input/config/hyperparameters.json'
    with open(hyperparameters_file, 'r') as f:
        raw_params = json.load(f)
        hyperparameters = {k.replace('-', '_'): v.strip('"') for k, v in raw_params.items()}

    # Extract MLflow and training parameters
    mlflow_tracking_uri = hyperparameters.pop('mlflow_tracking_uri', None)
    mlflow_experiment_name = hyperparameters.pop('mlflow_experiment_name', None)
    
    model_type = hyperparameters.get('model_type', 'yolov8s.pt')
    epochs = int(hyperparameters.get('epochs', 50))
    batch_size = int(hyperparameters.get('batch_size', 16))
    img_size = int(hyperparameters.get('img_size', 640))

    # Set up MLflow tracking if configured
    if mlflow_tracking_uri and mlflow_experiment_name:
        mlflow.set_tracking_uri(mlflow_tracking_uri)
        mlflow.set_experiment(mlflow_experiment_name)
        with mlflow.start_run():
            mlflow.log_params(hyperparameters)
            _run_training(model_type, epochs, batch_size, img_size)
            mlflow.log_artifacts('/opt/ml/model', artifact_path='model')
    else:
        _run_training(model_type, epochs, batch_size, img_size)

def _run_training(model_type, epochs, batch_size, img_size):
    """Helper function to encapsulate the training logic."""
    # SageMaker environment variables
    data_path = '/opt/ml/input/data/training/data.yaml'
    output_data_dir = os.environ.get('SM_OUTPUT_DATA_DIR')
    model_dir = os.environ.get('SM_MODEL_DIR')

    # Load the YOLO model
    model = YOLO(model_type)

    # Train the model
    model.train(
        data=data_path,
        epochs=epochs,
        batch=batch_size,
        imgsz=img_size,
        project=output_data_dir,
        name='yolo_training_run'
    )

    # Move the best model to the directory SageMaker expects
    best_model_path = os.path.join(output_data_dir, 'yolo_training_run/weights/best.pt')
    destination_path = os.path.join(model_dir, 'model.pt')

    if os.path.exists(best_model_path):
        os.system(f'cp "{best_model_path}" "{destination_path}"')
        print(f'Model successfully saved to {destination_path}')
    else:
        print(f'Error: Could not find the trained model at {best_model_path}')
        exit(1)

if __name__ == '__main__':
    train()
