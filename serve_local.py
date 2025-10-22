import os
import uvicorn
from fastapi import FastAPI, File, UploadFile, Response
from PIL import Image
import io
import json
from ultralytics import YOLO

# Initialize the FastAPI app
app = FastAPI()

# --- Model Loading ---
# For local serving, we load the model from the local 'output' directory.
LOCAL_MODEL_PATH = 'output/model/model.pt'

if os.path.exists(LOCAL_MODEL_PATH):
    print(f"Loading model from {LOCAL_MODEL_PATH}...")
    model = YOLO(LOCAL_MODEL_PATH)
    print("Model loaded successfully.")
else:
    print(f"Warning: Model not found at {LOCAL_MODEL_PATH}. A default 'yolov8s.pt' will be loaded.")
    print("Please run 'make train-local' to train a model first.")
    model = YOLO('yolov8s.pt')

# --- API Endpoints ---

@app.get('/ping')
def ping():
    """Health check endpoint."""
    return Response(status_code=200, content="Server is running.")

@app.post('/invocations')
async def invocations(file: UploadFile = File(...)):
    """Inference endpoint for object detection."""
    try:
        # Read image from the request
        image_bytes = await file.read()
        image = Image.open(io.BytesIO(image_bytes))

        # Run inference
        results = model(image)

        # Process results into a JSON-serializable format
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

if __name__ == '__main__':
    print("Starting local server on http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
