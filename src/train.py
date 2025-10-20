import os
import json
from ultralytics import YOLO

def train():
    """Trains the YOLO model using hyperparameters and data provided by SageMaker."""
    # SageMaker provides hyperparameters in a JSON file.
    hyperparameters_file = '/opt/ml/input/config/hyperparameters.json'
    with open(hyperparameters_file, 'r') as f:
        # SageMaker passes hyperparameters as strings; they need to be cleaned and correctly typed.
        raw_params = json.load(f)
        hyperparameters = {k.replace('-', '_'): v.strip('"') for k, v in raw_params.items()}

    # Extract hyperparameters with defaults.
    model_type = hyperparameters.get('model_type', 'yolov8s.pt')
    epochs = int(hyperparameters.get('epochs', 50))
    batch_size = int(hyperparameters.get('batch_size', 16))
    img_size = int(hyperparameters.get('img_size', 640))

    # SageMaker provides paths as environment variables.
    data_path = '/opt/ml/input/data/training/data.yaml'  # Path for the 'training' channel.
    output_data_dir = os.environ.get('SM_OUTPUT_DATA_DIR')
    model_dir = os.environ.get('SM_MODEL_DIR')

    # Load the YOLO model.
    model = YOLO(model_type)

    # Train the model.
    # 'project' tells YOLO where to save all outputs (runs, weights, etc.).
    # 'name' specifies the subdirectory within the project folder.
    model.train(
        data=data_path,
        epochs=epochs,
        batch=batch_size,
        imgsz=img_size,
        project=output_data_dir,
        name='yolo_training_run'
    )

    # YOLO saves the best model in its output directory. We need to move it to the
    # directory SageMaker expects (/opt/ml/model).
    best_model_path = os.path.join(output_data_dir, 'yolo_training_run/weights/best.pt')
    destination_path = os.path.join(model_dir, 'model.pt')

    if os.path.exists(best_model_path):
        # Use a simple copy command to move the model artifact.
        os.system(f'cp "{best_model_path}" "{destination_path}"')
        print(f'Model successfully saved to {destination_path}')
    else:
        print(f'Error: Could not find the trained model at {best_model_path}')
        # Exit with an error code to fail the SageMaker training job.
        exit(1)

if __name__ == '__main__':
    train()
