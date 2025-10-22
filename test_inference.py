import requests
import os
import random

def test_local_inference():
    """Sends a sample image to the local inference server and prints the result."""
    # Find a random image from the dataset to use for testing
    dataset_dir = 'dataset/test/images'
    if not os.path.isdir(dataset_dir):
        print(f"Error: Dataset directory not found at '{dataset_dir}'.")
        print("Please ensure you have a 'dataset/test/images' directory with images.")
        return

    try:
        sample_image = random.choice(os.listdir(dataset_dir))
        image_path = os.path.join(dataset_dir, sample_image)
        print(f"Testing with image: {image_path}")
    except IndexError:
        print(f"Error: No images found in '{dataset_dir}'.")
        return

    # The URL for the local server's invocation endpoint
    url = 'http://127.0.0.1:8000/invocations'

    # Send the image as a file in a POST request
    try:
        with open(image_path, 'rb') as f:
            files = {'file': (os.path.basename(image_path), f, 'image/jpeg')}
            response = requests.post(url, files=files)

        if response.status_code == 200:
            print("Inference successful!")
            print("Detections:", response.json())
        else:
            print(f"Inference failed with status code: {response.status_code}")
            print("Response:", response.text)

    except requests.exceptions.ConnectionError:
        print("Error: Connection refused.")
        print("Is the local server running? Try 'make serve-local' in another terminal.")

if __name__ == '__main__':
    test_local_inference()
