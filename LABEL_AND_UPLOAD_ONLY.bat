@echo off
title Label + Upload to Roboflow
color 0B
echo ============================================================
echo   LABEL EXISTING IMAGES + UPLOAD TO ROBOFLOW
echo ============================================================
echo.

cd /d "%~dp0"

echo [STEP 1/2] Running CLIP Auto-Labeling on dataset/ folder...
echo.
python auto_label.py
echo.

echo [STEP 2/2] Uploading accepted images to Roboflow...
echo.
python roboflow_upload.py
echo.

echo ============================================================
echo   DONE! Check labeled_dataset/ and your Roboflow dashboard.
echo ============================================================
pause
