import os
import json
from fastapi import FastAPI, File, UploadFile, Response
from PIL import Image
import io
from ultralytics import YOLO

# Initialize the FastAPI app
app = FastAPI()

# Load the YOLO model from the SageMaker model directory
model_path = '/opt/ml/model/model.pt'
if os.path.exists(model_path):
    model = YOLO(model_path)
else:
    # This is a fallback for local testing if the model path doesn't exist
    # In a real SageMaker environment, the model will always be at the path above
    print(f"Warning: Model not found at {model_path}. A default model will be loaded.")
    model = YOLO('yolov8s.pt')

@app.get('/ping')
def ping():
    """SageMaker health check endpoint."""
    return Response(status_code=200)

@app.post('/invocations')
async def invocations(file: UploadFile = File(...)):
    """SageMaker invocation endpoint for inference."""
    try:
        # Read the image file from the request
        image_bytes = await file.read()
        image = Image.open(io.BytesIO(image_bytes))

        # Run inference
        results = model(image)

        # Process results and convert to a JSON-serializable format
        detections = []
        for result in results:
            boxes = result.boxes.cpu().numpy()
            for box in boxes:
                detections.append({
                    'class_id': int(box.cls[0]),
                    'confidence': float(box.conf[0]),
                    'box': [int(coord) for coord in box.xyxy[0]]
                })

        return {
            'statusCode': 200,
            'body': json.dumps(detections)
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
