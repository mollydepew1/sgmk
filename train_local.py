import os
import yaml
import mlflow
from ultralytics import YOLO

def train_local():
    """Runs the YOLO training process locally with MLflow tracking."""
    # Load configuration
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    training_config = config['training']
    mlflow_config = config['mlflow']

    # Set up MLflow
    mlflow.set_tracking_uri(mlflow_config['tracking_uri'])
    mlflow.set_experiment(mlflow_config['experiment_name'])

    with mlflow.start_run() as run:
        print(f"Starting MLflow run: {run.info.run_name}")
        mlflow.log_params(training_config)

        # Define local paths
        output_dir = 'output'
        model_dir = os.path.join(output_dir, 'model')
        os.makedirs(model_dir, exist_ok=True)

        # Use the existing data.yaml from the datasets directory
        local_data_yaml_path = 'datasets/data.yaml'

        # Load the YOLO model
        model = YOLO(training_config['model_type'])

        # Train the model
        print("Starting local training...")
        model.train(
            data=local_data_yaml_path,
            epochs=training_config['epochs'],
            batch=training_config['batch_size'],
            imgsz=training_config['img_size'],
            project=output_dir,
            name='training_run'
        )

        # Log the training results and artifacts
        mlflow.log_artifacts(os.path.join(output_dir, 'training_run'), artifact_path='yolo_output')

        # Save the best model to the local model directory
        best_model_path = os.path.join(output_dir, 'training_run/weights/best.pt')
        destination_path = os.path.join(model_dir, 'model.pt')

        if os.path.exists(best_model_path):
            os.rename(best_model_path, destination_path)
            print(f'Local training complete. Model saved to {destination_path}')
            mlflow.log_artifact(destination_path, 'model')
        else:
            print(f'Error: Could not find the trained model at {best_model_path}')
            mlflow.log_param("training_status", "failed")

if __name__ == '__main__':
    train_local()
