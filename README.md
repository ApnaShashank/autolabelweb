# 🤖 AutoLabel Platform: Scale AI Style Data Engine

Welcome to **AutoLabel Platform**—a powerful, full-stack AI data engine designed to automate image scraping, high-speed labeling, human-in-the-loop review, and model fine-tuning. This platform mimics the workflow of industry leaders like Scale AI to help you build custom AI models 10x faster.

---

## 🚀 Key Features

- **Multi-Source Scraping**: Automatically pull high-quality images from Unsplash, Pexels, Freepik, and Playbook.
- **Batch Auto-Labeling**: High-speed CLIP-based classification (processes 16 images at a time).
- **Active Learning Studio**: A professional interface to review "Confused" (low-confidence) images and correct labels.
- **Zero-Shot YOLO**: Preview object detection bounding boxes instantly without manual annotation.
- **AI Fine-Tuning**: Built-in pipeline to retrain YOLOv8 models using your labeled dataset.
- **Modern Dashboard**: Built with Next.js 14 for a premium, real-time observability experience.

---

## 📂 Project Structure

### Backend (Python/Flask)
- `dashboard.py`: The heart of the platform. Serves the API and handles cross-process communication.
- `auto_label.py`: Core logic for CLIP batch inference and image verification.
- `generate_dataset.py`: Multi-threaded image scraper and validator.
- `train_yolo.py`: Fine-tuning pipeline using `ultralytics`.
- `categories_config.py`: Central configuration for domains, categories, and CLIP prompts.
- `openai_validator.py` / `gemini_utils.py`: Vision fallback systems (GPT-4o, Llama 3.2 90B).

### Frontend (Next.js 14)
- `frontend/src/app/page.tsx`: Main dashboard with pipeline controls and training status.
- `frontend/src/app/studio/page.tsx`: Sequential review workspace for human-in-the-loop QA.
- `frontend/src/app/explorer/page.tsx`: Gallery view for browsing different dataset stages.

### Data Directories (Protected via .gitignore)
- `dataset/`: Raw incoming images from scrapers.
- `labeled_dataset/`: Verified images organized by domain and category.
- `yolo_dataset/`: Final dataset formatted with YOLO `.txt` labels for training.

---

## 🛠️ Local Installation

### 1. Requirements
- Python 3.9+
- Node.js 18+
- [LabelImg](https://github.com/HumanSignal/labelImg) (Optional: for manual bounding box edits)

### 2. Backend Setup
```bash
# Clone the repository
git clone <your-repo-url>
cd autolabelweb

# Install dependencies
pip install -r requirements.txt
# (Note: Requires torch, torchvision, clip, ultralytics, flask, openai, etc.)

# Configure Environment
# Create a .env file with your API keys:
# OPENAI_API_KEYS=sk-...
# GROQ_API_KEYS=...
```

### 3. Frontend Setup
```bash
cd frontend
npm install
```

---

## 🚦 How to Run

You need **two** terminals running simultaneously:

**Terminal 1: Flask API**
```bash
python dashboard.py
# Running at http://localhost:5000
```

**Terminal 2: Next.js Dashboard**
```bash
cd frontend
npm run dev
# Dashboard at http://localhost:3000
```

---

## 🔄 The Platform Workflow

1. **Scrape**: Use the "Run Full Pipeline" button on the dashboard to fetch raw data.
2. **Label**: AI will automatically categorize images using CLIP.
3. **Review**: Go to the **Studio** page. Use the "🤔 CONFUSED" filter to find images where AI was unsure.
4. **Deploy**: Once you have enough labels, click "Start Fine-Tuning" to train your own custom YOLO model.

---

## 🛡️ Security Note
All sensitive files (`.env`, `*.log`) and large datasets (`dataset/`, `labeled_dataset/`) are automatically ignored by Git to keep your secrets and local storage safe.

Made with ❤️ by the AutoLabel Team.
