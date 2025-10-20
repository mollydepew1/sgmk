from PIL import Image, ImageDraw
import os

# Define image dimensions
IMG_WIDTH = 640
IMG_HEIGHT = 640

# Define output directories
TRAIN_IMG_DIR = 'dataset/images/train'
VAL_IMG_DIR = 'dataset/images/val'
TRAIN_LABEL_DIR = 'dataset/labels/train'
VAL_LABEL_DIR = 'dataset/labels/val'

# Helper function to convert bbox to YOLO format
def to_yolo(box, img_size):
    x_center = (box[0] + box[2]) / 2 / img_size[0]
    y_center = (box[1] + box[3]) / 2 / img_size[1]
    width = (box[2] - box[0]) / img_size[0]
    height = (box[3] - box[1]) / img_size[1]
    return x_center, y_center, width, height

def create_image_and_label(img_path, label_path, shapes):
    img = Image.new('RGB', (IMG_WIDTH, IMG_HEIGHT), color = 'white')
    draw = ImageDraw.Draw(img)
    
    with open(label_path, 'w') as f:
        for shape_type, box, class_id in shapes:
            if shape_type == 'square':
                draw.rectangle(box, outline='black', width=3)
            elif shape_type == 'circle':
                draw.ellipse(box, outline='black', width=3)
            
            yolo_coords = to_yolo(box, (IMG_WIDTH, IMG_HEIGHT))
            f.write(f"{class_id} {' '.join(map(str, yolo_coords))}\n")
            
    img.save(img_path)

# --- Create Training Images ---
# Image 1: A square
create_image_and_label(
    os.path.join(TRAIN_IMG_DIR, 'train_1.png'),
    os.path.join(TRAIN_LABEL_DIR, 'train_1.txt'),
    [("square", (100, 100, 250, 250), 0)]
)

# Image 2: A circle
create_image_and_label(
    os.path.join(TRAIN_IMG_DIR, 'train_2.png'),
    os.path.join(TRAIN_LABEL_DIR, 'train_2.txt'),
    [("circle", (300, 300, 500, 500), 1)]
)

# --- Create Validation Image ---
# Image 1: A square and a circle
create_image_and_label(
    os.path.join(VAL_IMG_DIR, 'val_1.png'),
    os.path.join(VAL_LABEL_DIR, 'val_1.txt'),
    [("square", (50, 50, 200, 200), 0), ("circle", (400, 400, 550, 550), 1)]
)

print("Fake dataset created successfully.")
