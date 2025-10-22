import os
import json
import torch
import yaml
from PIL import Image
import numpy as np
from io import BytesIO
import base64
from ultralytics import YOLO



def model_fn(model_dir):
    """Load the model from disk"""
    model_path = os.path.join(model_dir, 'model.pth')
    with open(model_path, 'r') as f:
        model_info = json.load(f)
    
    model = YOLO(model_info['model_data'])
    return model

def input_fn(request_body, content_type='application/x-image'):
    """Parse input data"""
    if content_type == 'application/x-image':
        image = Image.open(BytesIO(request_body)).convert('RGB')
        return image
    else:
        raise ValueError(f"Unsupported content type: {content_type}")

def predict_fn(input_data, model):
    """Run prediction"""
    results = model(input_data)
    return results[0].boxes.data.cpu().numpy()

def output_fn(prediction, accept='application/json'):
    """Format the output"""
    if accept == 'application/json':
        # Convert numpy array to list for JSON serialization
        return json.dumps(prediction.tolist())
    else:
        raise ValueError(f"Unsupported accept type: {accept}")
