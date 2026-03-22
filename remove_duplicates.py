"""
remove_duplicates.py

A utility script to scan the dataset and labeled_dataset directories,
compute perceptual hashes (dhash) of images, and isolate visually 
identical duplicate images into a dedicated __duplicates__ folder.
"""

import os
import shutil
import logging
from pathlib import Path
from PIL import Image

# Config
BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"
LABELED_DIR = BASE_DIR / "labeled_dataset"
DUPLICATES_DIR = DATASET_DIR / "__duplicates__"

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def dhash(image, hash_size=8):
    """
    Computes a simple difference hash (dhash) for an image.
    This helps find images that are exact visual duplicates even if 
    their dimensions or file byte sizes differ slightly.
    """
    # Resize to (hash_size + 1) x hash_size and convert to grayscale
    image = image.convert('L').resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = list(image.getdata())
    
    # Compare adjacent pixels
    diff = []
    for row in range(hash_size):
        for col in range(hash_size):
            pixel_left = image.getpixel((col, row))
            pixel_right = image.getpixel((col + 1, row))
            diff.append(pixel_left > pixel_right)
            
    # Convert binary array to integer hash
    decimal_value = 0
    hex_string = []
    for index, value in enumerate(diff):
        if value:
            decimal_value += 2**(index % 8)
        if (index % 8) == 7:
            hex_string.append(hex(decimal_value)[2:].rjust(2, '0'))
            decimal_value = 0
            
    return ''.join(hex_string)

def scan_and_remove_duplicates():
    if not DUPLICATES_DIR.exists():
        os.makedirs(DUPLICATES_DIR)
        
    seen_hashes = {}
    total_scanned = 0
    total_duplicates = 0
    
    # We scan Labeled dataset first because we prefer to keep labeled versions over raw ones
    directories_to_scan = [LABELED_DIR, DATASET_DIR]
    
    for current_dir in directories_to_scan:
        if not current_dir.exists():
            continue
            
        logging.info(f"Scanning directory: {current_dir.name}")
        for path, subdirs, files in os.walk(current_dir):
            # Skip the duplicates folder itself
            if "__duplicates__" in path:
                continue
                
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                    img_path = Path(path) / file
                    total_scanned += 1
                    
                    try:
                        with Image.open(img_path) as img:
                            img_hash = dhash(img)
                            
                        if img_hash in seen_hashes:
                            total_duplicates += 1
                            # Move to duplicates
                            dup_dest = DUPLICATES_DIR / f"{img_hash}_{file}"
                            shutil.move(str(img_path), str(dup_dest))
                            logging.info(f" moved duplicate -> {file}")
                        else:
                            seen_hashes[img_hash] = str(img_path)
                            
                    except Exception as e:
                        logging.warning(f"Could not hash {file}: {e}")
                        
    logging.info("="*50)
    logging.info(f"Scan complete!")
    logging.info(f"Total Scanned: {total_scanned}")
    logging.info(f"Duplicates Moved: {total_duplicates}")
    logging.info("="*50)

if __name__ == "__main__":
    scan_and_remove_duplicates()
