import os
import sys
import shutil
import csv
import logging
import torch
import cv2
import numpy as np
import imagehash
from PIL import Image, ImageStat
from transformers import CLIPProcessor, CLIPModel
from datetime import datetime
import notifications_manager as nm

# ─── Load .env keys ───────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Manual fallback: read .env file directly
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_path):
        for _line in open(env_path):
            if '=' in _line and not _line.startswith('#'):
                _k, _v = _line.strip().split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip())

# ─── GPT-4 Vision second-opinion (for uncertain CLIP predictions) ─────────────
try:
    import openai_validator
    GPT_AVAILABLE = True
except Exception:
    GPT_AVAILABLE = False

import categories_config as cfg

# Configuration
INPUT_DIR = "dataset"
OUTPUT_DIR = "labeled_dataset"
REVIEW_DIR = os.path.join(OUTPUT_DIR, "review_queue")
REJECTED_DIR = os.path.join(OUTPUT_DIR, "rejected")
METADATA_FILE = os.path.join(OUTPUT_DIR, "labels.csv")

# Load all subcategories and their CLIP prompts from central config
CATEGORIES = cfg.get_flat_categories()  # All 48 subcategory keys
CLIP_PROMPTS = cfg.get_clip_prompts()   # {subcat: 'a chest x-ray...'}
DEFAULT_MIN_RESOLUTION = (512, 512)
CONFIDENCE_ACCEPT = 0.85
CONFIDENCE_REVIEW = 0.65

# Perceptual Hash for deduplication within this run
SEEN_HASHES = set()

def setup_logging():
    logging.basicConfig(
        level=logging.INFO, 
        format='%(asctime)s - [AUTO-LABEL] - %(message)s',
        handlers=[
            logging.FileHandler("auto_label.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )

def is_grayscale(img_pil):
    try:
        if img_pil.mode == "L": return True
        stat = ImageStat.Stat(img_pil.convert("HSV"))
        return stat.mean[1] < 20 # Mean saturation
    except:
        return False

def main():
    setup_logging()
    nm.add_notification("INFO", "Labeling Started", "The Auto-Label pipeline has been initiated.")
    
    # 1. Setup Directories
    for d in [OUTPUT_DIR, REVIEW_DIR, REJECTED_DIR]:
        if not os.path.exists(d):
            os.makedirs(d)
    
    # Create domain/subcategory output dirs
    for domain_key, domain_data in cfg.DOMAINS.items():
        for sub_key in domain_data.get('subcategories', {}):
            # Ensure we use Domain/Subcategory structure
            cat_path = os.path.join(OUTPUT_DIR, domain_key, sub_key)
            if not os.path.exists(cat_path):
                os.makedirs(cat_path)

    # 2. Load Model
    try:
        logging.info("Loading CLIP model (openai/clip-vit-large-patch14)...")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        if torch.cuda.is_available(): torch.backends.cudnn.benchmark = True
        model = CLIPModel.from_pretrained("openai/clip-vit-large-patch14").to(device)
        processor = CLIPProcessor.from_pretrained("openai/clip-vit-large-patch14")
        
        # Pre-compute text features
        # Use domain-specific CLIP prompts for better accuracy
        text_descriptions = [CLIP_PROMPTS.get(cat, f"a photo of a {cat}") for cat in CATEGORIES]
        text_inputs = processor(text=text_descriptions, return_tensors="pt", padding=True).to(device)
    except Exception as e:
        err_msg = f"Failed to load CLIP model: {str(e)}"
        logging.error(err_msg)
        nm.add_notification("ERROR", "Library/Model Error", err_msg)
        return
    
    # 3. Process Images in Batches
    logging.info(f"Scanning {INPUT_DIR}...")
    
    # Initialize CSV if needed
    if not os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['filename', 'predicted_label', 'confidence_score', 'timestamp', 'status', 'domain'])

    image_files = []
    for root, dirs, files in os.walk(INPUT_DIR):
        for file in files:
            if file.lower().endswith(('.jpg', '.jpeg', '.png')) and not file.startswith('.'):
                 image_files.append(os.path.join(root, file))
                
    logging.info(f"Found {len(image_files)} images to process.")
    
    BATCH_SIZE = 16
    processed_count = 0
    
    # Process in batches
    for i in range(0, len(image_files), BATCH_SIZE):
        batch_paths = image_files[i : i + BATCH_SIZE]
        valid_batch = []
        
        # Pre-check batch (Resolution & Grayscale)
        for img_path in batch_paths:
            filename = os.path.basename(img_path)
            try:
                with Image.open(img_path) as img:
                    if is_grayscale(img):
                        # Ensure REJECTED_DIR exists before copying
                        os.makedirs(REJECTED_DIR, exist_ok=True)
                        shutil.copy2(img_path, os.path.join(REJECTED_DIR, filename))
                        logging.info(f"Rejected {filename}: Grayscale")
                        continue
                    
                    w, h = img.size
                    rel_path = os.path.relpath(img_path, INPUT_DIR)
                    # Extract domain from the path, assuming INPUT_DIR/domain/subcategory/file.jpg
                    # If rel_path is just 'file.jpg', domain will be 'unknown'
                    parts = rel_path.split(os.sep)
                    domain = parts[0] if len(parts) > 1 else "unknown"
                    min_res = cfg.get_min_resolution(domain)
                    
                    if w < min_res[0] or h < min_res[1]:
                        os.makedirs(REJECTED_DIR, exist_ok=True)
                        shutil.copy2(img_path, os.path.join(REJECTED_DIR, filename))
                        logging.info(f"Rejected {filename}: Low Res ({w}x{h}) vs Min {min_res}")
                        continue
                        
                    # Deduplication
                    img_hash = str(imagehash.dhash(img))
                    if img_hash in SEEN_HASHES:
                        logging.info(f"Rejected {filename}: Duplicate")
                        continue
                    SEEN_HASHES.add(img_hash)
                    
                    valid_batch.append(img_path)
            except Exception as e:
                logging.error(f"Pre-check error for {filename}: {e}")
                continue

        if not valid_batch: continue

        # BATCH INFERENCE
        try:
            images = [Image.open(p).convert("RGB") for p in valid_batch]
            inputs = processor(images=images, return_tensors="pt", padding=True).to(device)
            
            with torch.no_grad():
                with torch.autocast(device_type="cuda" if torch.cuda.is_available() else "cpu", enabled=torch.cuda.is_available()):
                    outputs = model(**inputs, **text_inputs)
                    probs = outputs.logits_per_image.softmax(dim=1)
                
            # Process results for each image in batch
            for idx, img_path in enumerate(valid_batch):
                filename = os.path.basename(img_path)
                conf_score, pred_idx = probs[idx].max(dim=0)
                confidence = conf_score.item()
                label = CATEGORIES[pred_idx.item()]
                domain_key = cfg.get_domain_for_subcategory(label)
                
                status = ""
                destination = ""

                if confidence >= CONFIDENCE_ACCEPT:
                    destination = os.path.join(OUTPUT_DIR, domain_key, label, filename)
                    status = "accepted"
                elif confidence >= CONFIDENCE_REVIEW:
                    if GPT_AVAILABLE:
                        logging.info(f"  [GPT] Uncertain ({confidence:.2f}) – asking GPT-4 Vision: {filename}")
                        gpt_result = openai_validator.verify_with_gpt4_vision(img_path, label, CATEGORIES)
                        if gpt_result["accept"]:
                            label = gpt_result["verified_label"]
                            domain_key = cfg.get_domain_for_subcategory(label)
                            destination = os.path.join(OUTPUT_DIR, domain_key, label, filename)
                            status = "accepted_gpt"
                            logging.info(f"  [GPT] ✅ Verified as '{label}' ({gpt_result['confidence']})")
                        else:
                            destination = os.path.join(REVIEW_DIR, filename)
                            status = "review"
                            logging.info(f"  [GPT] ⚠️  Sent to review: {gpt_result['reason']}")
                    else:
                        destination = os.path.join(REVIEW_DIR, filename)
                        status = "review"
                else:
                    destination = os.path.join(REJECTED_DIR, filename)
                    status = "rejected"

                if destination:
                    # Optimized folder creation logic check
                    os.makedirs(os.path.dirname(destination), exist_ok=True)
                    shutil.copy2(img_path, destination)
                    with open(METADATA_FILE, 'a', newline='') as f:
                        csv.writer(f).writerow([filename, label, f"{confidence:.4f}", datetime.now().isoformat(), status, domain_key])
                    processed_count += 1
                    logging.info(f"Processed {filename}: {label} ({confidence:.2f}) -> {status.upper()}")

        except Exception as e:
            logging.error(f"Batch processing error: {e}")

    logging.info(f"Auto-labeling complete. Processed {processed_count} images.")

    # ── Auto-upload to Roboflow ──────────────────────────────────────────────
    try:
        logging.info("Uploading accepted images to Roboflow...")
        import roboflow_upload
        uploaded = roboflow_upload.upload_to_roboflow(only_accepted=True)
        logging.info(f"Roboflow sync complete. {uploaded} new images uploaded.")
    except Exception as e:
        logging.error(f"Roboflow upload failed (skipping): {e}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Auto-label images using CLIP")
    parser.add_argument("--input", default=INPUT_DIR, help="Input directory")
    parser.add_argument("--output", default=OUTPUT_DIR, help="Output directory")
    args = parser.parse_args()
    
    INPUT_DIR = args.input
    OUTPUT_DIR = args.output
    REVIEW_DIR = os.path.join(OUTPUT_DIR, "review_queue")
    REJECTED_DIR = os.path.join(OUTPUT_DIR, "rejected")
    METADATA_FILE = os.path.join(OUTPUT_DIR, "labels.csv")
    
    main()
