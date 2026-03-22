import os
import sys
import shutil
import logging
from tqdm import tqdm

import categories_config as cfg

# Configuration
INPUT_DIR = "dataset"
OUTPUT_DIR = "yolo_dataset"
IMAGES_DIR = os.path.join(OUTPUT_DIR, "images")
LABELS_DIR = os.path.join(OUTPUT_DIR, "labels")

def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - [YOLO-AUTO] - %(message)s')

def setup_directories():
    os.makedirs(IMAGES_DIR, exist_ok=True)
    os.makedirs(LABELS_DIR, exist_ok=True)

def main():
    setup_logging()
    setup_directories()
    
    logging.info("Initializing YOLO-World model for zero-shot detection...")
    try:
        # Load YOLO-World model (downloads weights if first time)
        from ultralytics import YOLO
        model = YOLO("yolov8s-world.pt")
    except ImportError:
        logging.error("Ultralytics package not found. Run: pip install ultralytics")
        return
    except Exception as e:
        logging.error(f"Failed to load YOLO-World: {e}")
        return

    # Load custom categories from config
    categories = cfg.get_flat_categories()
    
    # Set YOLO-World to detect only the categories in our configuration
    logging.info(f"Setting {len(categories)} custom classes for detection...")
    model.set_classes(categories)
    
    # Check dataset directory
    if not os.path.exists(INPUT_DIR):
        logging.error(f"Input directory '{INPUT_DIR}' not found.")
        return

    # Collect images
    image_files = []
    for root, _, files in os.walk(INPUT_DIR):
        for f in files:
            if f.lower().endswith(('.jpg', '.jpeg', '.png')) and not f.startswith('.'):
                image_files.append(os.path.join(root, f))
                
    logging.info(f"Found {len(image_files)} images to process.")
    
    processed = 0
    detected_total = 0
    
    # Process each image
    for img_path in tqdm(image_files, desc="Running YOLO Object Detection"):
        filename = os.path.basename(img_path)
        img_name, _ = os.path.splitext(filename)
        out_img_path = os.path.join(IMAGES_DIR, filename)
        out_lbl_path = os.path.join(LABELS_DIR, f"{img_name}.txt")
        
        try:
            # Run inference (conf=0.1 allows low-confidence boxes which can be filtered later)
            results = model.predict(img_path, conf=0.1, verbose=False)
            
            # Save YOLO text format labels
            with open(out_lbl_path, "w") as f:
                for result in results:
                    boxes = result.boxes
                    for box in boxes:
                        cls_id = int(box.cls[0].item())
                        # Normalize YOLO format: class_id center_x center_y width height
                        xywh = box.xywhn[0].tolist() 
                        line = f"{cls_id} {xywh[0]:.6f} {xywh[1]:.6f} {xywh[2]:.6f} {xywh[3]:.6f}\n"
                        f.write(line)
                        detected_total += 1
                        
            # Copy image to output dataset folder
            shutil.copy2(img_path, out_img_path)
            processed += 1
            
        except Exception as e:
            logging.error(f"Error processing {filename}: {e}")

    # Generate classes.txt for CVAT/Roboflow
    classes_file = os.path.join(OUTPUT_DIR, "classes.txt")
    with open(classes_file, "w") as f:
        for c in categories:
            f.write(f"{c}\n")

    logging.info(f"Processing complete: {processed} images, {detected_total} total objects detected.")
    logging.info(f"Dataset ready at '{OUTPUT_DIR}'. You can now upload this to CVAT or Roboflow as a YOLO format dataset.")

if __name__ == "__main__":
    main()
