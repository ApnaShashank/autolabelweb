# autolabelweb

`autolabelweb` is a web project by Shashank Gupta. This README describes what is actually in the repository — see the file list below.

## What it does

This repository contains the source code for autolabelweb. The details below are taken from the files in this repo.

## Features

- The frontend app lives in `frontend/`
- Python entry points include: `agent_fixer.py`, `api_tester.py`, `auto_label.py`, `categories_config.py`, `dashboard.py`

## Tech stack

- Python

## How to run

```bash
pip install -r requirements.txt  # if present
python agent_fixer.py
```

## Project structure

- `.gitignore`
- `LABEL_AND_UPLOAD_ONLY.bat`
- `README.md`
- `START_PIPELINE.bat`
- `UPLOAD_TO_ROBOFLOW_ONLY.bat`
- `agent_fixer.py`
- `api_tester.py`
- `auto_label.py`
- `categories_config.py`
- `dashboard.py`
- `frontend/`
- `gemini_utils.py`
- `generate_dataset.py`
- `image_generator_hf.py`
- `notifications.json`
- `notifications_manager.py`
- `openai_validator.py`
- `organize_folders.py`
- `remove_duplicates.py`
- `requirements.txt`
- `roboflow_upload.py`
- `static/`
- `templates/`
- `train_coco.py`
- `train_model.py`

## Author

Shashank Gupta — GitHub: https://github.com/ApnaShashank · Portfolio: https://shashankqoder.vercel.app
