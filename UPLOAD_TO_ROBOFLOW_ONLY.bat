@echo off
title Upload to Roboflow
color 0E
echo ============================================================
echo   UPLOAD LABELED IMAGES TO ROBOFLOW (ACCEPTED ONLY)
echo ============================================================
echo.

cd /d "%~dp0"

python roboflow_upload.py
echo.

echo ============================================================
echo   Upload complete. Check roboflow_upload_log.csv for details.
echo ============================================================
pause
