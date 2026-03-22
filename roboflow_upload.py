"""
roboflow_upload.py
==================
Uploads CLIP-classified images from labeled_dataset/ to Roboflow.
- Skips already-uploaded files (idempotent – safe to re-run anytime).
- Auto-creates the project if it doesn't exist.
- Called automatically after auto_label.py classification.
"""

import os
import csv
import logging
import requests
from datetime import datetime
import notifications_manager as nm
from roboflow import Roboflow

# ─── Configuration ────────────────────────────────────────────────────────────
ROBOFLOW_API_KEY  = "NFGNCyJkjgrgPvQCrZr0"
WORKSPACE_URL     = "data-anotation-cjbmi"
PROJECT_NAME      = "fashion-dataset"          # already created on Roboflow
PROJECT_TYPE      = "single-label-classification"

# ─── Local paths ─────────────────────────────────────────────────────────────
LABELED_DIR  = "labeled_dataset"
UPLOAD_LOG   = os.path.join(LABELED_DIR, "roboflow_upload_log.csv")

import categories_config as cfg

# Load all 48 subcategory keys from central config
CATEGORIES = cfg.get_flat_categories() 

# ─── Logging ─────────────────────────────────────────────────────────────────
def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - [ROBOFLOW] - %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler("roboflow_upload.log")]
    )

# ─── Upload-log helpers ───────────────────────────────────────────────────────
def load_uploaded_files() -> set:
    uploaded = set()
    if os.path.exists(UPLOAD_LOG):
        with open(UPLOAD_LOG, newline='') as f:
            for row in csv.DictReader(f):
                if row.get("upload_status") == "success":
                    uploaded.add(row["filename"])
    return uploaded

def log_upload(filename: str, label: str, status: str):
    is_new = not os.path.exists(UPLOAD_LOG)
    with open(UPLOAD_LOG, "a", newline='') as f:
        w = csv.DictWriter(f, fieldnames=["filename", "label", "upload_status", "timestamp"])
        if is_new:
            w.writeheader()
        w.writerow({
            "filename":      filename,
            "label":         label,
            "upload_status": status,
            "timestamp":     datetime.now().isoformat()
        })

# ─── Core upload ─────────────────────────────────────────────────────────────
def upload_to_roboflow(only_accepted: bool = True) -> int:
    setup_logging()

    logging.info(f"Connecting to Roboflow (workspace: {WORKSPACE_URL})...")
    rf = Roboflow(api_key=ROBOFLOW_API_KEY)
    ws = rf.workspace(WORKSPACE_URL)

    try:
        project = ws.project(PROJECT_NAME)
        logging.info(f"Using project: {PROJECT_NAME}")
    except Exception:
        logging.info(f"Creating project: {PROJECT_NAME}...")
        project = ws.create_project(
            PROJECT_NAME, PROJECT_TYPE, "MIT", "CLIP-auto-labeled"
        )

    uploaded = load_uploaded_files()
    logging.info(f"Already uploaded: {len(uploaded)} images (will skip).")

    total_new  = 0
    total_skip = 0

    today = datetime.now().strftime('%Y%m%d')

    # ── Upload accepted images per category ──────────────────────────────────
    for cat in CATEGORIES:
        cat_dir = os.path.join(LABELED_DIR, cat)
        if not os.path.isdir(cat_dir):
            continue

        images = [f for f in os.listdir(cat_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        logging.info(f"[{cat}] {len(images)} accepted images.")

        for fname in images:
            if fname in uploaded:
                total_skip += 1
                continue

            img_path = os.path.join(cat_dir, fname)
            try:
                project.upload(
                    image_path=img_path,
                    num_retry_uploads=3,
                    batch_name=f"auto-{today}",
                    tag_names=[cat],
                    split="train"
                )
                log_upload(fname, cat, "success")
                logging.info(f"  ✅ {fname} → {cat}")
                total_new += 1
            except Exception as e:
                logging.error(f"  ❌ {fname}: {e}")
                log_upload(fname, cat, f"error: {e}")

    # ── Optionally upload review_queue (no label) ────────────────────────────
    if not only_accepted:
        review_dir = os.path.join(LABELED_DIR, "review_queue")
        if os.path.isdir(review_dir):
            for fname in os.listdir(review_dir):
                if not fname.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue
                if fname in uploaded:
                    total_skip += 1
                    continue
                img_path = os.path.join(review_dir, fname)
                try:
                    project.upload(
                        image_path=img_path,
                        num_retry_uploads=3,
                        batch_name=f"review-{today}",
                        tag_names=["needs_review"],
                        split="valid"
                    )
                    log_upload(fname, "review_queue", "success")
                    logging.info(f"  📤 (review) {fname}")
                    total_new += 1
                except Exception as e:
                    logging.error(f"  ❌ (review) {fname}: {e}")

    logging.info(f"Upload complete → New: {total_new} | Skipped: {total_skip}")
    return total_new


# ─── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Upload CLIP-labeled images to Roboflow")
    p.add_argument("--include-review", action="store_true",
                   help="Also upload review_queue images for manual labeling in Roboflow UI")
    args = p.parse_args()
    
    nm.add_notification("INFO", "Roboflow Sync Started", "Beginning upload of labeled images to Roboflow.")
    try:
        count = upload_to_roboflow(only_accepted=not args.include_review)
        nm.add_notification("SUCCESS", "Roboflow Sync Finished", f"Successfully synced {count} images to Roboflow.")
    except Exception as e:
        err_msg = f"Roboflow sync failed: {str(e)}"
        logging.error(err_msg)
        nm.add_notification("ERROR", "Automation Problem", err_msg)
