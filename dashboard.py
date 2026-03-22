"""
dashboard.py
============
Real-time web dashboard for the Multi-Domain Labeling Pipeline.
Run: python dashboard.py → open http://localhost:5000
"""

import os
import csv
import json
import subprocess
import sys
import threading
import time
import dotenv
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, jsonify, send_from_directory, request, redirect
import categories_config as cfg
import notifications_manager as nm

# Load .env
dotenv.load_dotenv()

# ─── Config ──────────────────────────────────────────────────────────────────
BASE_DIR       = Path(__file__).parent
DATASET_DIR    = BASE_DIR / "dataset"
LABELED_DIR    = BASE_DIR / "labeled_dataset"
LABELS_CSV     = LABELED_DIR / "labels.csv"
UPLOAD_LOG     = LABELED_DIR / "roboflow_upload_log.csv"
GEN_LOG        = BASE_DIR / "dataset_generation.log"
LABEL_LOG      = BASE_DIR / "auto_label.log"
RF_LOG         = BASE_DIR / "roboflow_upload.log"
YOLO_DIR       = BASE_DIR / "yolo_dataset"
YOLO_IMG_DIR   = YOLO_DIR / "images"
YOLO_LBL_DIR   = YOLO_DIR / "labels"
YOLO_CLS_FILE  = YOLO_DIR / "classes.txt"

# ─── Flask App ───────────────────────────────────────────────────────────────
app = Flask(__name__, template_folder="templates", static_folder="static")

# CORS — allow Next.js frontend on port 3000 to call these APIs
@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

# Pipeline process tracker
pipeline_process = {"proc": None, "status": "idle", "started": None}

# ─── Helper Functions ────────────────────────────────────────────────────────
def count_images(directory: Path) -> int:
    if not directory.exists():
        return 0
    return sum(1 for f in directory.rglob("*")
               if f.suffix.lower() in ('.jpg', '.jpeg', '.png') and f.is_file())

def get_domain_stats():
    """Stats grouped by domain, including subcategory breakdown."""
    stats = []
    for domain_key, domain_data in cfg.DOMAINS.items():
        subs = []
        domain_raw = 0
        domain_labeled = 0
        for sub_key in domain_data.get("subcategories", {}):
            raw_dir = DATASET_DIR / domain_key / sub_key
            labeled_dir = LABELED_DIR / domain_key / sub_key
            # Also check old flat structure (backward compat)
            raw_flat = DATASET_DIR / sub_key
            labeled_flat = LABELED_DIR / sub_key
            
            raw_count = count_images(raw_dir) + count_images(raw_flat)
            labeled_count = count_images(labeled_dir) + count_images(labeled_flat)
            domain_raw += raw_count
            domain_labeled += labeled_count
            
            subs.append({
                "key":     sub_key,
                "icon":    cfg.get_icon(subcategory=sub_key),
                "raw":     raw_count,
                "labeled": labeled_count,
            })
        stats.append({
            "key":          domain_key,
            "label":        domain_data["label"],
            "icon":         domain_data["icon"],
            "raw":          domain_raw,
            "labeled":      domain_labeled,
            "subcategories": subs,
        })
    return stats

def get_overview_stats():
    total_raw = 0
    total_labeled = 0
    
    for domain_key, domain_data in cfg.DOMAINS.items():
        for sub_key in domain_data.get("subcategories", {}):
            total_raw += count_images(DATASET_DIR / domain_key / sub_key)
            total_raw += count_images(DATASET_DIR / sub_key)  # backward compat
            total_labeled += count_images(LABELED_DIR / domain_key / sub_key)
            total_labeled += count_images(LABELED_DIR / sub_key)
    
    review_count = count_images(LABELED_DIR / "review_queue")
    rejected_count = count_images(LABELED_DIR / "rejected")
    uploaded = 0
    if UPLOAD_LOG.exists():
        with open(UPLOAD_LOG, newline='') as f:
            uploaded = sum(1 for r in csv.DictReader(f) if r.get("upload_status") == "success")
    return {
        "total_raw":       total_raw,
        "total_labeled":   total_labeled,
        "total_review":    review_count,
        "total_rejected":  rejected_count,
        "total_uploaded":  uploaded,
        "total_all":       total_labeled + review_count + rejected_count,
        "domains":         len(cfg.DOMAINS),
        "categories":      cfg.get_category_count(),
    }

def get_recent_activity(limit=30):
    """Optimized activity feed reading only the last chunk of labels.csv."""
    if not LABELS_CSV.exists(): return []
    try:
        # For CSV, we can't easily jump to rows, so we take the last few lines
        # but skip the header if it pops up in the chunk.
        with open(LABELS_CSV, 'rb') as f:
            f.seek(0, 2)
            filesize = f.tell()
            # 10KB is enough for ~100-200 CSV rows
            buffer_size = 1024 * 10
            if buffer_size > filesize: buffer_size = filesize
            f.seek(filesize - buffer_size)
            chunk = f.read(buffer_size).decode('utf-8', errors='replace')
            lines = chunk.splitlines()
            
            # The first line might be partial
            if len(lines) > 1: lines = lines[1:]
            
            rows = []
            import io
            reader = csv.DictReader(io.StringIO("\n".join(lines)))
            # If the header wasn't in our chunk, DictReader will use the first row as header.
            # So we check if the first row has 'filename' key. 
            # Actually, a simpler way is just read the file header once at start.
            
            # Better approach: Read header once, then read last lines
            with open(LABELS_CSV, 'r', encoding='utf-8', errors='replace') as hf:
                header = hf.readline().strip().split(',')
                
            reader = csv.DictReader(io.StringIO("\n".join(lines)), fieldnames=header)
            for row in reader:
                if row.get("filename") and row["filename"] != "filename":
                    rows.append(row)
            
            return rows[-limit:][::-1]
    except Exception as e:
        app.logger.error(f"Activity optimization error: {e}")
        return []

def get_confidence_distribution():
    if not LABELS_CSV.exists():
        return {"high": 0, "medium": 0, "low": 0}
    high = med = low = 0
    with open(LABELS_CSV, newline='', encoding='utf-8', errors='replace') as f:
        for row in csv.DictReader(f):
            try:
                c = float(row.get("confidence_score", 0))
                if c >= 0.85:   high += 1
                elif c >= 0.65: med += 1
                else:           low += 1
            except: pass
    return {"high": high, "medium": med, "low": low}

def get_api_status():
    """Reads .env and returns counts of configured keys."""
    # Reload .env to get latest keys
    import dotenv
    dotenv.load_dotenv()
    
    keys_config = [
        ("OpenAI", "OPENAI_API_KEYS"),
        ("Gemini", "GOOGLE_API_KEYS"),
        ("Grok (xAI)", "GROK_API_KEYS"),
        ("HuggingFace", "HF_API_KEYS"),
        ("Groq", "GROQ_API_KEYS"),
        ("Deepgram", "DEEPGRAM_API_KEYS"),
    ]
    
    status = []
    for label, env_var in keys_config:
        val = os.getenv(env_var, "")
        count = len([k for k in val.split(",") if k.strip()]) if val else 0
        status.append({
            "service": label,
            "count": count,
            "active": count > 0
        })
    # Special case for Roboflow (single key usually)
    rf_key = os.getenv("ROBOFLOW_API_KEY", "")
    status.append({
        "service": "Roboflow",
        "count": 1 if rf_key else 0,
        "active": bool(rf_key)
    })
    return status

def get_folder_info():
    """Returns counts for key project folders."""
    folders = [
        {"name": "Raw Pool (dataset)", "path": DATASET_DIR, "type": "input"},
        {"name": "Labeled Output", "path": LABELED_DIR, "type": "output"},
        {"name": "Review Queue", "path": LABELED_DIR / "review_queue", "type": "review"},
        {"name": "Rejected Images", "path": LABELED_DIR / "rejected", "type": "rejected"},
    ]
    
    results = []
    for f in folders:
        results.append({
            "name": f["name"],
            "count": count_images(f["path"]),
            "type": f["type"]
        })
    return results

def get_image_metadata(filename):
    """Finds metadata for a specific image filename in labels.csv or metadata.csv."""
    # Check labeled first
    if LABELS_CSV.exists():
        with open(LABELS_CSV, newline='', encoding='utf-8', errors='replace') as f:
            for row in csv.DictReader(f):
                if row.get("filename") == filename:
                    return {**row, "source_folder": "labeled"}
    
    # Check raw metadata
    METADATA_CSV = DATASET_DIR / "metadata.csv"
    if METADATA_CSV.exists():
        with open(METADATA_CSV, newline='', encoding='utf-8', errors='replace') as f:
            for row in csv.DictReader(f):
                if os.path.basename(row.get("local_path", "")) == filename:
                    return {**row, "source_folder": "raw", "predicted_label": row.get("category"), "confidence_score": "n/a", "status": "raw"}
                    
    return {"filename": filename, "status": "unknown"}

def get_log_tail(log_path: Path, lines=30):
    """Optimized log tail reading only the last chunk of the file."""
    if not log_path.exists(): return []
    try:
        # If file is small, just read it
        if log_path.stat().st_size < 1024 * 50: # 50KB
            with open(log_path, encoding='utf-8', errors='replace') as f:
                all_lines = f.readlines()
            return [l.strip() for l in all_lines[-lines:]][::-1]
        
        # For large files, seek to end
        with open(log_path, 'rb') as f:
            f.seek(0, 2)
            filesize = f.tell()
            # Read last 100KB to ensure we get plenty of lines
            buffer_size = min(filesize, 1024 * 100) 
            f.seek(filesize - buffer_size)
            chunk = f.read(buffer_size).decode('utf-8', errors='replace')
            all_lines = chunk.splitlines()
            
            # Truncate extremely long lines (e.g. JSON error dumps) for UI safety
            processed_lines = []
            for line in all_lines[-lines:]:
                if len(line) > 500:
                    processed_lines.append(line[:500] + "... [LINE TRUNCATED]")
                else:
                    processed_lines.append(line)
                    
            return processed_lines[::-1]
    except Exception as e:
        return [f"Error reading log: {str(e)}"]

# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    # UI is now served by Next.js on port 3000
    return redirect("http://localhost:3000", code=302)

@app.route("/api/stats")
def api_stats():
    try:
        return jsonify(get_overview_stats())
    except Exception as e:
        app.logger.error(f"Stats Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/domains")
def api_domains():
    try:
        return jsonify(get_domain_stats())
    except Exception as e:
        app.logger.error(f"Domains Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/activity")
def api_activity():
    try:
        limit = request.args.get("limit", 30, type=int)
        return jsonify(get_recent_activity(limit))
    except Exception as e:
        app.logger.error(f"Activity Error: {e}")
        return jsonify([]), 200 # Return empty list on error to keep UI alive

@app.route("/api/confidence")
def api_confidence():
    try:
        return jsonify(get_confidence_distribution())
    except Exception as e:
        app.logger.error(f"Confidence Error: {e}")
        return jsonify({"high": 0, "medium": 0, "low": 0})

@app.route("/api/system-status")
def api_system_status():
    try:
        proc = pipeline_process["proc"]
        status = "idle"
        if proc and proc.poll() is None:
            status = "running"
            
        return jsonify({
            "running_mode": status,
            "start_time": pipeline_process["started"],
            "api_keys": get_api_status(),
            "folders": get_folder_info(),
            "unread_notifications": len(nm.get_notifications(unread_only=True))
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ─── Notifications Endpoints ───────────────────────────────────────────────
@app.route("/api/notifications")
def api_get_notifications():
    unread_only = request.args.get("unread", "false").lower() == "true"
    return jsonify(nm.get_notifications(unread_only=unread_only))

@app.route("/api/notifications/read", methods=["POST"])
def api_mark_read():
    data = request.json or {}
    note_id = data.get("id")
    nm.mark_as_read(note_id)
    return jsonify({"status": "success"})

@app.route("/api/notifications/clear", methods=["POST"])
def api_clear_notifications():
    nm.clear_notifications()
    return jsonify({"status": "success"})

@app.route("/api/logs")
def api_logs():
    try:
        source = request.args.get("source", "generation")
        if source == "generation":
            return jsonify(get_log_tail(GEN_LOG, 40))
        elif source == "labeling":
            return jsonify(get_log_tail(LABEL_LOG, 40))
        elif source == "roboflow":
            return jsonify(get_log_tail(RF_LOG, 40))
        return jsonify([])
    except Exception as e:
        return jsonify([f"Error: {str(e)}"])

@app.route("/api/pipeline/status")
def api_pipeline_status():
    try:
        proc = pipeline_process["proc"]
        if proc and proc.poll() is None:
            return jsonify({"status": "running", "started": pipeline_process["started"]})
        return jsonify({"status": "idle", "started": None})
    except Exception as e:
        return jsonify({"status": "unknown"})

@app.route("/api/pipeline/start", methods=["POST"])
def api_pipeline_start():
    proc = pipeline_process["proc"]
    if proc and proc.poll() is None:
        return jsonify({"error": "Pipeline is already running"}), 400
    
    data = request.json or {}
    mode = data.get("mode", "full")
    domain = data.get("domain", None)
    
    if mode == "full":
        cmd = [sys.executable, "generate_dataset.py"]
        if domain:
            cmd += ["--domain", domain]
    elif mode == "label":
        cmd = [sys.executable, "auto_label.py"]
    elif mode == "upload":
        cmd = [sys.executable, "roboflow_upload.py"]
    elif mode == "yolo":
        cmd = [sys.executable, "yolo_auto_label.py"]
    else:
        return jsonify({"error": "Invalid mode"}), 400

    
    # Select log file for redirection
    log_path = GEN_LOG
    if mode == "label": log_path = LABEL_LOG
    elif mode == "upload": log_path = RF_LOG
    
    # Ensure log file exists so we can open it in append mode
    if not log_path.exists():
        log_path.touch()

    # Open log file for direct redirection (PREVENTS PIPE BUFFER HANGS)
    log_file = open(log_path, "a", encoding="utf-8", errors="replace")
    
    pipeline_process["proc"] = subprocess.Popen(
        cmd, cwd=str(BASE_DIR),
        stdout=log_file, stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
    )
    pipeline_process["status"] = "running"
    pipeline_process["started"] = datetime.now().isoformat()
    return jsonify({"status": "started", "mode": mode, "domain": domain})

@app.route("/api/pipeline/stop", methods=["POST"])
def api_pipeline_stop():
    proc = pipeline_process["proc"]
    if proc and proc.poll() is None:
        proc.terminate()
        pipeline_process["status"] = "idle"
        return jsonify({"status": "stopped"})
    return jsonify({"status": "not_running"})

# Serve images from labeled or raw dataset
@app.route("/images/<path:filepath>")
def serve_image(filepath):
    full_path = LABELED_DIR / filepath
    if full_path.exists() and full_path.is_file():
        return send_from_directory(str(full_path.parent), full_path.name)
    # fallback to raw
    full_path = DATASET_DIR / filepath
    if full_path.exists() and full_path.is_file():
        return send_from_directory(str(full_path.parent), full_path.name)
    return "", 404

@app.route("/api/thumbnails/<domain>/<subcategory>")
def api_thumbnails(domain, subcategory):
    """Return up to 12 sample images for a subcategory."""
    dirs_to_check = [
        LABELED_DIR / domain / subcategory,
        LABELED_DIR / subcategory,
        DATASET_DIR / domain / subcategory,
        DATASET_DIR / subcategory,
    ]
    for cat_dir in dirs_to_check:
        if cat_dir.exists():
            imgs = [f.name for f in cat_dir.iterdir()
                    if f.suffix.lower() in ('.jpg', '.jpeg', '.png')][:12]
            if imgs:
                return jsonify([{
                    "name": img,
                    "url": f"/images/{cat_dir.relative_to(BASE_DIR).as_posix().split('/', 1)[-1] if '/' in str(cat_dir.relative_to(BASE_DIR)) else ''}/{img}".replace("//", "/")
                } for img in imgs])
    return jsonify([])
    
# ─── YOLO Features ───────────────────────────────────────────────────────────
@app.route("/api/yolo/stats")
def api_yolo_stats():
    img_count = count_images(YOLO_IMG_DIR) if YOLO_IMG_DIR.exists() else 0
    lbl_count = len(list(YOLO_LBL_DIR.glob("*.txt"))) if YOLO_LBL_DIR.exists() else 0
    return jsonify({"images": img_count, "labels": lbl_count})

@app.route("/yolo/images/<filename>")
def serve_yolo_image(filename):
    return send_from_directory(str(YOLO_IMG_DIR), filename)

@app.route("/api/yolo/data")
def api_yolo_data():
    """Returns list of images with bounding boxes and category names."""
    if not YOLO_IMG_DIR.exists() or not YOLO_LBL_DIR.exists():
        return jsonify([])
        
    classes = []
    if YOLO_CLS_FILE.exists():
        with open(YOLO_CLS_FILE, "r") as f:
            classes = [line.strip() for line in f.readlines() if line.strip()]
            
    data = []
    imgs = list(YOLO_IMG_DIR.glob("*.jpg")) + list(YOLO_IMG_DIR.glob("*.png"))
    for img in imgs[:50]: # Limit to 50
        lbl_file = YOLO_LBL_DIR / (img.stem + ".txt")
        boxes = []
        if lbl_file.exists():
            with open(lbl_file, "r") as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) == 5:
                        cls_id = int(parts[0])
                        cls_name = classes[cls_id] if cls_id < len(classes) else str(cls_id)
                        boxes.append({
                            "class": cls_name,
                            "x": float(parts[1]),
                            "y": float(parts[2]),
                            "w": float(parts[3]),
                            "h": float(parts[4])
                        })
        data.append({"filename": img.name, "url": f"/yolo/images/{img.name}", "boxes": boxes})
    return jsonify(data)


# ─── Explorer & Studio Features ────────────────────────────────────────────────
@app.route("/explorer")
def route_explorer():
    return redirect("http://localhost:3000/explorer", code=302)

@app.route("/api/explorer/images")
def api_explorer_images():
    status = request.args.get("status", "raw")
    limit = int(request.args.get("limit", 150))
    min_conf = request.args.get("min_conf", 0, type=float)
    max_conf = request.args.get("max_conf", 1.0, type=float)
    imgs = []
    
    # Priority 1: If filtering by confidence, we must use labels.csv
    if status != "raw" and (min_conf > 0 or max_conf < 1.0) and LABELS_CSV.exists():
        try:
            with open(LABELS_CSV, newline='', encoding='utf-8', errors='replace') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Filter by status if specified
                    if status != "any" and row.get("status") != status and not (status == "labeled" and row.get("status") == "accepted"):
                        if not (status == "labeled" and row.get("status") in ["accepted", "accepted_gpt"]):
                             continue
                    
                    conf = float(row.get("confidence_score", 0))
                    if min_conf <= conf <= max_conf:
                        filename = row.get("filename")
                        # Construct URL based on status
                        url = f"/images/{row.get('domain', '')}/{row.get('predicted_label', '')}/{filename}".replace("//", "/")
                        if status == "review": url = f"/images/review_queue/{filename}"
                        elif status == "rejected": url = f"/images/rejected/{filename}"
                        
                        imgs.append({"name": filename, "url": url, "confidence": conf, "label": row.get("predicted_label")})
                    
                    if len(imgs) >= limit: break
            return jsonify(imgs)
        except Exception as e:
            app.logger.error(f"Metadata filtering error: {e}")

    # Fallback to directory scanning
    if status == "raw": search_dirs = [DATASET_DIR]
    elif status == "labeled": search_dirs = [LABELED_DIR]
    elif status == "rejected": search_dirs = [LABELED_DIR / "rejected"]
    elif status == "review": search_dirs = [LABELED_DIR / "review_queue"]
    else: search_dirs = []
        
    for d in search_dirs:
        if d.exists():
            for root, _, files in os.walk(d):
                root_str = str(root)
                if status == "labeled" and ("rejected" in root_str or "review_queue" in root_str or "__duplicates__" in root_str):
                    continue
                if status == "raw" and "__duplicates__" in root_str:
                    continue
                    
                for f in files:
                    if f.lower().endswith(('.jpg', '.png', '.jpeg')):
                        rel = os.path.relpath(os.path.join(root, f), BASE_DIR).replace('\\', '/')
                        clean_rel = rel.replace("dataset/", "").replace("labeled_dataset/", "")
                        imgs.append({"name": f, "url": f"/images/{clean_rel}"})
                        if len(imgs) >= limit: break
                if len(imgs) >= limit: break
    return jsonify(imgs)

@app.route("/studio")
def route_studio():
    return redirect("http://localhost:3000/studio", code=302)

yolo_model = None

@app.route("/api/studio/predict", methods=["POST"])
def api_studio_predict():
    """Takes an image URL, runs YOLO, returns bounding boxes."""
    global yolo_model
    data = request.json or {}
    url = data.get("url")
    if not url: return jsonify({"error": "No url provided"}), 400
    
    parts = url.strip("/").split("/")
    if parts[0] == "images":
        local_path = LABELED_DIR / "/".join(parts[1:])
        if not local_path.exists():
            local_path = DATASET_DIR / "/".join(parts[1:])
    else:
        return jsonify({"error": "Invalid url"}), 400
        
    if not local_path.exists(): return jsonify({"error": "Image not found"}), 404
    
    try:
        if yolo_model is None:
            from ultralytics import YOLO
            import categories_config as cfg
            
            # Active Learning Flywheel Integration
            custom_weights = "runs/detect/train/weights/best.pt"
            demo_weights = "runs/coco_demo/weights/best.pt"
            
            if os.path.exists(custom_weights):
                app.logger.info(f"Loading custom trained YOLO weights: {custom_weights}")
                yolo_model = YOLO(custom_weights)
            elif os.path.exists(demo_weights):
                app.logger.info(f"Loading demo COCO trained YOLO weights: {demo_weights}")
                yolo_model = YOLO(demo_weights)
            else:
                app.logger.info("Loading Zero-Shot YOLOv8-World model")
                yolo_model = YOLO("yolov8s-world.pt")
                yolo_model.set_classes(cfg.get_flat_categories())
            
        results = yolo_model.predict(str(local_path), conf=0.05, verbose=False)

        boxes_out = []
        if results:
            classes = yolo_model.names
            for box in results[0].boxes:
                cls_id = int(box.cls[0].item())
                cls_name = classes[cls_id]
                xywh = box.xywhn[0].tolist() 
                boxes_out.append({
                    "class_id": cls_id,
                    "class": cls_name,
                    "x": xywh[0], "y": xywh[1], "w": xywh[2], "h": xywh[3]
                })
        return jsonify({"boxes": boxes_out})
    except Exception as e:
        app.logger.error(f"Studio Predict Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/studio/submit", methods=["POST"])
def api_studio_submit():
    data = request.json or {}
    url = data.get("url")
    boxes = data.get("boxes", [])
    
    filename = os.path.basename(url)
    img_name, _ = os.path.splitext(filename)
    
    os.makedirs(YOLO_LBL_DIR, exist_ok=True)
    os.makedirs(YOLO_IMG_DIR, exist_ok=True)
    
    lbl_path = YOLO_LBL_DIR / f"{img_name}.txt"
    with open(lbl_path, "w") as f:
        for b in boxes:
            f.write(f"{b['class_id']} {b['x']} {b['y']} {b['w']} {b['h']}\n")
            
    # Optionally move the raw image to yolo images folder for clean training export
    parts = url.strip("/").split("/")
    if parts[0] == "images":
        src_path = DATASET_DIR / "/".join(parts[1:])
        if src_path.exists():
            import shutil
            shutil.copy2(src_path, YOLO_IMG_DIR / filename)

    return jsonify({"status": "success"})


@app.route("/api/studio/action", methods=["POST"])
def api_studio_action():
    data = request.json or {}
    url = data.get("url")
    action = data.get("action")
    
    if not url or not action: return jsonify({"error": "Invalid request"}), 400
    
    filename = os.path.basename(url)
    
    # Resolve source path
    parts = url.strip("/").split("/")
    if parts[0] == "images":
        src_path = LABELED_DIR / "/".join(parts[1:])
        if not src_path.exists():
            src_path = DATASET_DIR / "/".join(parts[1:])
    else:
        return jsonify({"error": "Invalid URL"}), 400
        
    if not src_path.exists(): return jsonify({"error": "Image not found"}), 404
    
    import shutil
    try:
        if action == "reject":
            dest_dir = LABELED_DIR / "rejected"
            os.makedirs(dest_dir, exist_ok=True)
            shutil.move(str(src_path), str(dest_dir / filename))
            return jsonify({"status": "rejected"})
        elif action == "relabel":
            dest_dir = DATASET_DIR / "relabel_queue"
            os.makedirs(dest_dir, exist_ok=True)
            shutil.move(str(src_path), str(dest_dir / filename))
            return jsonify({"status": "relabel"})
        else:
            return jsonify({"error": "Unknown action"}), 400
    except Exception as e:
        app.logger.error(f"Studio Action Error: {e}")
        return jsonify({"error": str(e)}), 500



# ─── Training API ─────────────────────────────────────────────────────────────
training_thread = None
training_status = {"status": "idle", "progress": 0, "message": "Ready to train"}

@app.route("/api/train/start", methods=["POST"])
def api_train_start():
    global training_thread, training_status
    if training_thread and training_thread.is_alive():
        return jsonify({"error": "Training already in progress"}), 400
        
    def run_training():
        global training_status
        training_status = {"status": "running", "progress": 10, "message": "Preparing dataset..."}
        try:
            import train_yolo
            train_yolo.train()
            training_status = {"status": "done", "progress": 100, "message": "Training complete!"}
        except Exception as e:
            training_status = {"status": "error", "progress": 0, "message": str(e)}

    training_thread = threading.Thread(target=run_training)
    training_thread.start()
    return jsonify({"status": "started"})

@app.route("/api/train/status")
def api_train_status():
    return jsonify(training_status)

@app.route("/api/launch-labelimg", methods=["POST"])
def api_launch_labelimg():
    """Spawns the local standard LabelImg application explicitly to the YOLO dataset dir."""
    try:
        import subprocess
        import categories_config as cfg
        
        os.makedirs(YOLO_IMG_DIR, exist_ok=True)
        classes_file = BASE_DIR / "yolo_dataset" / "classes.txt"
        with open(classes_file, "w") as f:
            for c in cfg.get_flat_categories():
                f.write(f"{c}\n")
                
        # Detached process launch on Windows
        subprocess.Popen(
            ["labelImg", str(YOLO_IMG_DIR), str(classes_file)], 
            shell=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        )
        return jsonify({"status": "success"})
    except Exception as e:
        app.logger.error(f"Failed to launch LabelImg: {e}")
        return jsonify({"error": str(e)}), 500

# ─── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    os.makedirs("templates", exist_ok=True)
    os.makedirs("static", exist_ok=True)
    print("\n" + "="*60)
    print(f"  🚀 Dashboard running at: http://localhost:5000")
    print(f"  📊 {cfg.get_category_count()} categories across {len(cfg.DOMAINS)} domains")
    print("="*60 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
