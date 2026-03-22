@echo off
title Fashion Dataset Pipeline
color 0A
echo ============================================================
echo   FASHION DATASET AUTOMATION PIPELINE
echo ============================================================
echo.

cd /d "%~dp0"

echo [STEP 1/3] Starting Dataset Generation...
echo (Downloads images from Pexels, Unsplash, Freepik, Bing, Google)
echo.
python generate_dataset.py
echo.

echo [STEP 2/3] Running CLIP Auto-Labeling...
echo (Classifies images using OpenAI CLIP - local, no API)
echo.
python auto_label.py
echo.

echo [STEP 3/3] Uploading Labeled Images to Roboflow...
echo (Optional: Syncs accepted images to Roboflow project)
echo.
python roboflow_upload.py
echo.

echo ============================================================
echo   ALL DONE! Check labeled_dataset/ and Roboflow dashboard.
echo ============================================================
pause
