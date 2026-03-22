import os
import csv
import logging
import cv2
import numpy as np
from PIL import Image
from icrawler.builtin import BingImageCrawler
from icrawler import ImageDownloader
import threading
import sys
import gemini_utils
import requests
import queue
import random
import imagehash
from PIL import Image
import notifications_manager as nm
from bs4 import BeautifulSoup
from icrawler.builtin import BingImageCrawler, GoogleImageCrawler
import categories_config as cfg
import image_generator_hf as hf

# Configuration (loaded from central config)
TARGET_COUNT = 550
MIN_RESOLUTION = (300, 300)
OUTPUT_DIR = 'dataset'
METADATA_FILE = os.path.join(OUTPUT_DIR, 'metadata.csv')
MAX_WORKERS = 4

# Perceptual Hash Storage to avoid duplicates
# Format: {category: set([hashes])}
HASH_DB = {} 

# API Keys (Loaded from .env where possible)
PEXELS_API_KEY = "1r80eIwV51XKtOjiZ5S70xp9wC9Zy382WyFxSsbfUjlQyJCetPv0AcZy"
FREEPIK_API_KEY = "FPSX3496c8fcd6277cf94c6f4de8848edb76"

# Load multiple Unsplash keys from .env (Format: Access:Secret, Access:Secret)
UNSPLASH_RAW = os.getenv("UNSPLASH_KEYS", "").split(",")
UNSPLASH_KEYS_LIST = []
for k in UNSPLASH_RAW:
    if ":" in k:
        access, secret = k.strip().split(":", 1)
        UNSPLASH_KEYS_LIST.append({"access": access, "secret": secret})
# Lock for CSV writing
csv_lock = threading.Lock()

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("dataset_generation.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )

def is_black_and_white(image_path):
    """Checks if an image is black and white (low saturation)."""
    try:
        # Re-open for CV2
        img = cv2.imread(image_path)
        if img is None:
            return False 
            
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        saturation = hsv[:, :, 1]
        mean_saturation = np.mean(saturation)
        
        return mean_saturation < 20 
    except Exception as e:
        logging.warning(f"Error checking B&W for {image_path}: {e}")
        return False

def validate_and_log_image(file_path, url, category, source="unknown"):
    """Validates image and logs to CSV if valid. Deletes if invalid."""
    if not os.path.exists(file_path):
        return False

    valid = True
    reason = ""
    resolution = "Unknown"
    
    # 1. Basic Validation (Resolution)
    try:
        with Image.open(file_path) as img:
            if img.width < MIN_RESOLUTION[0] or img.height < MIN_RESOLUTION[1]:
                valid = False
                reason = f"Low resolution: {img.width}x{img.height}"
            resolution = f"{img.width}x{img.height}"
    except Exception as e:
        valid = False
        reason = f"Corrupt image: {e}"

    # 2. Advanced Validation (B&W Check)
    if valid and is_black_and_white(file_path):
        valid = False
        reason = "Black and white"

    # 3. Smart Filtering with Gemini (Only for Bing or if strict)
    # We trust Pexels/Unsplash quality mostly, but checking Bing is crucial.
    if valid and source == "bing":
        # Gemini check
        is_good, gemini_reason = gemini_utils.analyze_image_quality(file_path)
        if not is_good:
            valid = False
            reason = gemini_reason
        else:
            if "skipped" not in gemini_reason:
                logging.info(f"Gemini approved: {file_path}")

    # 4. Deduplication via Perceptual Hash
    if valid:
        try:
            with Image.open(file_path) as img:
                # Calculate hash
                img_hash = str(imagehash.dhash(img))
                
                # Check global hash set for this category
                with csv_lock: # Reuse lock for thread safety on hash DB
                    if category not in HASH_DB:
                        HASH_DB[category] = set()
                    
                    if img_hash in HASH_DB[category]:
                        valid = False
                        reason = "Duplicate image (perceptual hash)"
                    else:
                        HASH_DB[category].add(img_hash)
        except Exception as e:
            logging.warning(f"Hashing failed for {file_path}: {e}")
            # Don't fail validation just for hashing error, but log it.

    if valid:
        # Log to CSV
        with csv_lock:
            with open(METADATA_FILE, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([url, category, file_path, resolution, source])
        return True
    else:
        try:
            os.remove(file_path)
            logging.info(f"Removed {file_path}: {reason}")
        except OSError:
            pass
        return False

class CustomDownloader(ImageDownloader):
    def get_filename(self, task, default_ext):
        filename = super().get_filename(task, default_ext)
        task['log_filename'] = filename
        return filename

    def download(self, task, default_ext, timeout=5, max_retry=3, **kwargs):
        super().download(task, default_ext, timeout, max_retry, **kwargs)
        
        # File should exist at task['log_filename'] relative to root_dir
        if 'log_filename' in task:
             file_path = os.path.join(self.storage.root_dir, task['log_filename'])
             category = os.path.basename(self.storage.root_dir)
             validate_and_log_image(file_path, task['file_url'], category, source="bing")


def download_from_pexels(domain, category, target_count=50):
    """Downloads images from Pexels API."""
    logging.info(f"Fetching from Pexels for category: {category}")
    headers = {'Authorization': PEXELS_API_KEY}
    url = f"https://api.pexels.com/v1/search?query={category} fashion&per_page={target_count}&orientation=square&size=medium"
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        category_dir = os.path.join(OUTPUT_DIR, domain, category)
        if not os.path.exists(category_dir):
            os.makedirs(category_dir)
            
        count = 0
        for photo in data.get('photos', []):
            img_url = photo['src']['large2x'] # High quality
            photo_id = photo['id']
            file_name = f"pexels_{photo_id}.jpg"
            file_path = os.path.join(category_dir, file_name)
            
            if os.path.exists(file_path):
                continue
                
            try:
                img_data = requests.get(img_url, timeout=10).content
                with open(file_path, 'wb') as f:
                    f.write(img_data)
                
                if validate_and_log_image(file_path, img_url, category, source="pexels"):
                    count += 1
            except Exception as e:
                logging.error(f"Failed to download Pexels image {img_url}: {e}")
                
        logging.info(f"Pexels: Downloaded {count} images for {category}")
        return count
    except Exception as e:
        logging.error(f"Pexels API error for {category}: {e}")
        return 0

def download_from_unsplash(domain, category, target_count=50):
    """Downloads images from Unsplash API using multiple keys."""
    logging.info(f"Fetching from Unsplash for category: {category}")
    
    category_dir = os.path.join(OUTPUT_DIR, domain, category)
    if not os.path.exists(category_dir):
        os.makedirs(category_dir)
        
    count = 0
    page = 1
    
    # Simple key rotation
    current_key_idx = 0
    
    while count < target_count:
        if current_key_idx >= len(UNSPLASH_KEYS_LIST):
            logging.warning("All Unsplash keys exhausted or rate limited.")
            break
            
        access_key = UNSPLASH_KEYS_LIST[current_key_idx]["access"]
        
        # Use dynamic search queries from config instead of hardcoded 'fashion'
        queries = cfg.get_search_queries(category)
        query = random.choice(queries) if queries else category
        
        url = f"https://api.unsplash.com/search/photos?query={query}&per_page=30&page={page}&orientation=squarish"
        headers = {'Authorization': f'Client-ID {access_key}'}
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 403 or response.status_code == 429:
                logging.warning(f"Unsplash key {current_key_idx} rate limited. Switching...")
                current_key_idx += 1
                continue
                
            response.raise_for_status()
            data = response.json()
            results = data.get('results', [])
            
            if not results:
                break # No more results
                
            for photo in results:
                if count >= target_count:
                    break
                    
                # Request higher resolution (1920px) for better quality
                base_url = photo['urls']['regular']
                img_url = f"{base_url}&w=1920&q=80" 
                photo_id = photo['id']
                file_name = f"unsplash_{photo_id}.jpg"
                file_path = os.path.join(category_dir, file_name)
                
                if os.path.exists(file_path):
                    continue
                    
                try:
                    img_data = requests.get(img_url, timeout=10).content
                    with open(file_path, 'wb') as f:
                        f.write(img_data)
                    
                    if validate_and_log_image(file_path, img_url, category, source="unsplash"):
                        count += 1
                        
                    # Trigger download event (good citizen)
                    download_location = photo.get('links', {}).get('download_location')
                    if download_location:
                        try:
                            requests.get(download_location, headers=headers, timeout=5)
                        except:
                            pass
                            
                except Exception as e:
                    logging.error(f"Failed to download Unsplash image {img_url}: {e}")
            
            page += 1
            
        except Exception as e:
            logging.error(f"Unsplash API error with key {current_key_idx}: {e}")
            current_key_idx += 1 # Try next key just in case
            
    logging.info(f"Unsplash: Downloaded {count} images for {category}")
    return count

def download_from_freepik(domain, category, target_count=50):
    """Downloads images from Freepik API (Search)."""
    logging.info(f"Fetching from Freepik for category: {category}")
    
    category_dir = os.path.join(OUTPUT_DIR, domain, category)
    if not os.path.exists(category_dir):
        os.makedirs(category_dir)
        
    count = 0
    page = 1
    
    while count < target_count:
        # Use dynamic search queries from config
        queries = cfg.get_search_queries(category)
        query = random.choice(queries) if queries else category
        
        url = f"https://api.freepik.com/v1/resources?locale=en-US&page={page}&limit=50&order=latest&term={query} white background&filters[content_type][photo]=1"
        headers = {
            "x-freepik-api-key": FREEPIK_API_KEY
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                logging.error(f"Freepik API error: {response.status_code}")
                break
                
            data = response.json()
            resources = data.get('data', [])
            
            if not resources:
                break
                
            for res in resources:
                if count >= target_count:
                    break
                    
                img_url = res.get('image', {}).get('source', {}).get('url')
                if not img_url:
                    continue
                    
                photo_id = res.get('id')
                file_name = f"freepik_{photo_id}.jpg"
                file_path = os.path.join(category_dir, file_name)
                
                if os.path.exists(file_path):
                    continue
                
                try:
                    img_data = requests.get(img_url, timeout=10).content
                    with open(file_path, 'wb') as f:
                        f.write(img_data)
                    
                    if validate_and_log_image(file_path, img_url, category, source="freepik"):
                        count += 1
                except Exception as e:
                    logging.error(f"Failed to download Freepik image {img_url}: {e}")
            
            page += 1
            if page > 5: # Limit depth to avoid infinite loops if results are bad
                break
                
        except Exception as e:
            logging.error(f"Freepik API exception: {e}")
            break
            
    logging.info(f"Freepik: Downloaded {count} images for {category}")
    return count

def download_from_pickpik(domain, category, target_count=50):
    """Scrapes images from PickPik (Royalty Free) using BeautifulSoup."""
    logging.info(f"Scraping PickPik for category: {category}")
    
    category_dir = os.path.join(OUTPUT_DIR, domain, category)
    if not os.path.exists(category_dir):
        os.makedirs(category_dir)
        
    count = 0
    page = 1
    
    while count < target_count:
        # Search URL for PickPik
        search_url = f"https://www.pickpik.com/search?q={category}&page={page}"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        
        try:
            response = requests.get(search_url, headers=headers, timeout=10)
            if response.status_code != 200:
                break
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find image containers. PickPik uses distinct gallery items.
            # Looking for <div class="item ..."> <img src="..."> OR just finding all images in gallery
            # PickPik structure varies, but generally images are in a grid.
            image_tags = soup.find_all('img', attrs={'data-src': True})
            if not image_tags:
                image_tags = [img for img in soup.find_all('img') if 'photo' in img.get('src', '')]

            if not image_tags:
                break

            for img in image_tags:
                if count >= target_count:
                    break
                    
                img_url = img.get('data-src') or img.get('src')
                if not img_url or 'logo' in img_url or 'icon' in img_url:
                    continue
                
                # Ensure URL is absolute
                if not img_url.startswith('http'):
                    img_url = "https://www.pickpik.com" + img_url

                try:
                    # Generate a unique ID from URL
                    photo_id = str(abs(hash(img_url)))[:10]
                    file_name = f"pickpik_{photo_id}.jpg"
                    file_path = os.path.join(category_dir, file_name)
                    
                    if os.path.exists(file_path):
                        continue

                    img_data = requests.get(img_url, timeout=10).content
                    with open(file_path, 'wb') as f:
                        f.write(img_data)
                    
                    if validate_and_log_image(file_path, img_url, category, source="pickpik_bs4"):
                        count += 1
                except Exception as e:
                    logging.error(f"PickPik scraper error: {e}")
            
            page += 1
            if page > 5: break
            
        except Exception as e:
            logging.error(f"PickPik scraping failed: {e}")
            break
            
    logging.info(f"PickPik: Scraped {count} images for {category}")
    return count

def download_from_hf(domain, subcategory, target_count):
    """Generates images using Hugging Face."""
    logging.info(f"HF: Generating {target_count} images for {subcategory}...")
    count = 0
    category_dir = os.path.join(OUTPUT_DIR, domain, subcategory)
    
    # Get prompt from config
    prompt = cfg.get_clip_prompts().get(subcategory, subcategory.replace('_', ' '))
    
    for i in range(target_count):
        save_path = hf.generate_and_save(prompt, category_dir)
        if save_path:
            count += 1
            # Append to metadata
            with open(METADATA_FILE, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['n/a', domain, subcategory, save_path, '1024x1024', 'hf_generation'])
        else:
            logging.warning(f"HF Generation failed for {subcategory} at index {i}")
            # If it fails, maybe keys are exhausted, stop for this category
            break
            
    logging.info(f"HF: Generated {count} images for {subcategory}")
    return count

def create_directory_structure(domains=None):
    """Creates the dataset directory structure for all or specific domains."""
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    
    selected = domains or cfg.get_all_domains()
    for domain_key in selected:
        domain_data = cfg.DOMAINS.get(domain_key, {})
        for sub_key in domain_data.get("subcategories", {}):
            sub_dir = os.path.join(OUTPUT_DIR, domain_key, sub_key)
            if not os.path.exists(sub_dir):
                os.makedirs(sub_dir)
    
    if not os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['image_url', 'domain', 'category', 'local_path', 'resolution', 'source'])

def main(target_domains=None):
    setup_logging()
    create_directory_structure(target_domains)
    
    selected_domains = target_domains or cfg.get_all_domains()
    
    for domain_key in selected_domains:
        domain_data = cfg.DOMAINS[domain_key]
        logging.info(f"\n{'='*60}")
        logging.info(f"{domain_data['icon']}  DOMAIN: {domain_data['label']}")
        logging.info(f"{'='*60}")
        
        for sub_key, sub_data in domain_data.get("subcategories", {}).items():
            # Use first search query as the primary keyword
            queries = sub_data.get("search_queries", [sub_key.replace('_', ' ')])
            primary_query = queries[0]
            category_dir_rel = os.path.join(domain_key, sub_key)
            
            logging.info(f"\nProcessing: {sub_data['icon']} {sub_key} (query: {primary_query})")
            
            # --- 1. Hugging Face Generation (Primary for high quality) ---
            # Generate 20 images by default from HF for each category
            hf_count = download_from_hf(domain_key, sub_key, target_count=20)
            
            # --- 2. Premium APIs ---
            remaining = TARGET_COUNT - hf_count
            c1 = 0
            if remaining > 0:
                c1 = download_from_pexels(domain_key, sub_key, target_count=min(100, remaining))
            
            c2 = 0
            current_total = hf_count + c1
            if current_total < TARGET_COUNT and len(queries) > 1:
                c2 = download_from_freepik(domain_key, sub_key, target_count=min(100, TARGET_COUNT-current_total))
            
            c3 = 0
            current_total = hf_count + c1 + c2
            if current_total < TARGET_COUNT:
                c3 = download_from_unsplash(domain_key, sub_key, target_count=min(100, TARGET_COUNT-current_total))
            
            c4 = 0
            current_total = c1 + c2 + c3
            if current_total < TARGET_COUNT:
                c4 = download_from_pickpik(domain_key, sub_key, target_count=50)
            
            # Fill rest with Bing + Google
            current_total = c1 + c2 + c3 + c4
            logging.info(f"Got {current_total} images from Premium/Scraped sources for {sub_key}")
            
            remaining = TARGET_COUNT - current_total
            if remaining > 0:
                logging.info(f"Fetching remaining {remaining} images from Search Engines...")
                category_dir = os.path.join(OUTPUT_DIR, domain_key, sub_key)
                if not os.path.exists(category_dir):
                    os.makedirs(category_dir)
                
                bing_target = remaining // 2
                if bing_target > 0:
                    # Use domain-specific search queries for better results
                    search_query = random.choice(queries) if queries else primary_query
                    crawler = BingImageCrawler(
                        downloader_cls=CustomDownloader,
                        downloader_threads=MAX_WORKERS,
                        storage={'root_dir': category_dir},
                        log_level=logging.INFO
                    )
                    crawler.crawl(keyword=search_query, max_num=bing_target, overwrite=False)
                
                google_target = remaining - bing_target
                if google_target > 0:
                    search_query = random.choice(queries) if queries else primary_query
                    logging.info(f"Fetching {google_target} images from Google...")
                    filters = dict(type='photo')
                    crawler_google = GoogleImageCrawler(
                        downloader_cls=CustomDownloader,
                        downloader_threads=MAX_WORKERS,
                        storage={'root_dir': category_dir},
                        log_level=logging.INFO
                    )
                    crawler_google.crawl(keyword=search_query, max_num=google_target, filters=filters, overwrite=False)
    
    logging.info("Dataset generation complete!")
    
    # Trigger Automatic Labeling
    logging.info("Starting Automatic CLIP Labeling...")
    try:
        import subprocess
        subprocess.run([sys.executable, "auto_label.py"], check=True)
    except Exception as e:
        logging.error(f"Failed to run auto-labeling: {e}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate multi-domain dataset")
    parser.add_argument("--domain", nargs="*", default=None,
                        help="Specific domains to generate (e.g., medical_imaging agriculture_ai). Default: all")
    parser.add_argument("--limit", type=int, default=None,
                        help="Override TARGET_COUNT per subcategory")
    args = parser.parse_args()
    
    if args.limit:
        TARGET_COUNT = args.limit
    
    nm.add_notification("INFO", "Sourcing Started", "The dataset generation pipeline (Web + AI) is now active.")
    try:
        main(target_domains=args.domain)
        nm.add_notification("SUCCESS", "Sourcing Finished", "Image sourcing and generation task completed successfully.")
    except Exception as e:
        err_msg = f"Generation pipeline crash: {str(e)}"
        logging.error(err_msg)
        nm.add_notification("ERROR", "Automation Problem", err_msg)
