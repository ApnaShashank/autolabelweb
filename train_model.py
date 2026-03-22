import os
import cv2
import numpy as np
import pandas as pd
import joblib
import json
import logging
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from skimage.feature import hog

# Configuration
DATASET_DIR = "dataset"
MODELS_DIR = "models"
METADATA_FILE = os.path.join(DATASET_DIR, "metadata.csv")
IMG_SIZE = (128, 128) # Resize for feature extraction

def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def extract_features(image_path):
    """Extracts HOG and Color Histogram features."""
    try:
        img = cv2.imread(image_path)
        if img is None: return None
        
        img = cv2.resize(img, IMG_SIZE)
        
        # 1. Color Histogram (HSV)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 8, 8], [0, 180, 0, 256, 0, 256])
        hist_flat = cv2.normalize(hist, hist).flatten()
        
        # 2. HOG Features (Grayscale)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hog_features = hog(gray, orientations=9, pixels_per_cell=(16, 16),
                           cells_per_block=(2, 2), block_norm='L2-Hys', visualize=False)
        
        # Combine
        return np.hstack([hist_flat, hog_features])
        
    except Exception as e:
        logging.error(f"Error extracting features from {image_path}: {e}")
        return None

def train_and_evaluate():
    if not os.path.exists(MODELS_DIR):
        os.makedirs(MODELS_DIR)
        
    logging.info("Loading dataset...")
    # Load metadata
    if not os.path.exists(METADATA_FILE):
        logging.error("Metadata file not found.")
        return
        
    df = pd.read_csv(METADATA_FILE)
    if df.empty:
        logging.error("Dataset is empty.")
        return

    # Extract features
    X = []
    y = []
    
    logging.info(f"Extracting features from {len(df)} images...")
    for index, row in df.iterrows():
        feat = extract_features(row['local_path'])
        if feat is not None:
            X.append(feat)
            y.append(row['category'])
            
    X = np.array(X)
    y = np.array(y)
    
    if len(X) < 10:
        logging.warning("Not enough data to train.")
        return

    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train
    logging.info("Training Initial Model (RandomForest)...")
    clf = RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=42)
    clf.fit(X_train, y_train)
    
    # Evaluate
    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    logging.info(f"Model Accuracy: {accuracy:.4f}")
    
    # Save
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    version = f"v_{timestamp}"
    model_path = os.path.join(MODELS_DIR, f"model_{version}.pkl")
    meta_path = os.path.join(MODELS_DIR, f"meta_{version}.json")
    
    joblib.dump(clf, model_path)
    
    metadata = {
        "version": version,
        "accuracy": accuracy,
        "samples": len(X),
        "timestamp": timestamp,
        "classes": list(clf.classes_)
    }
    
    with open(meta_path, 'w') as f:
        json.dump(metadata, f, indent=2)
        
    logging.info(f"Model saved to {model_path}")
    return metadata

if __name__ == "__main__":
    setup_logging()
    train_and_evaluate()
