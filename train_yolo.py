import os
import yaml
import shutil
import logging
import sys
from pathlib import Path
from ultralytics import YOLO
import categories_config as cfg

# Configuration
BASE_DIR = Path(__file__).parent
DATASET_ROOT = BASE_DIR / "yolo_dataset"
IMAGES_DIR = DATASET_ROOT / "images"
LABELS_DIR = DATASET_ROOT / "labels"
DATA_YAML = DATASET_ROOT / "data.yaml"

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - [TRAIN] - %(message)s',
        handlers=[
            logging.FileHandler("training.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )

def prepare_data_yaml():
    """Generates the data.yaml file required by YOLOv8."""
    categories = cfg.get_flat_categories()
    data = {
        'path': str(DATASET_ROOT.absolute()),
        'train': 'images', # Using the same for both for small datasets
        'val': 'images',
        'names': {i: cat for i, cat in enumerate(categories)}
    }
    
    with open(DATA_YAML, 'w') as f:
        yaml.dump(data, f, default_flow_style=False)
    
    logging.info(f"Generated {DATA_YAML} with {len(categories)} classes.")

def train():
    setup_logging()
    logging.info("Starting YOLO Fine-Tuning...")
    
    if not IMAGES_DIR.exists() or not any(IMAGES_DIR.iterdir()):
        logging.error("No images found in yolo_dataset/images. Add labeled images first!")
        return
        
    prepare_data_yaml()
    
    # Load model (can use pretrained yolov8s or yolov8s-world)
    model = YOLO("yolov8s.pt")
    
    logging.info("Beginning training for 50 epochs...")
    try:
        results = model.train(
            data=str(DATA_YAML.absolute()),
            epochs=50,
            imgsz=640,
            batch=16,
            name="autolabel_finetune",
            exist_ok=True
        )
        logging.info("Training complete! Best weights saved in runs/detect/autolabel_finetune/weights/best.pt")
    except Exception as e:
        logging.error(f"Training failed: {e}")

if __name__ == "__main__":
    train()
