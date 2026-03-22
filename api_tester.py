
import os
import requests
import google.generativeai as genai
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

def test_hf_keys():
    print("\n--- Testing Hugging Face (FLUX.1-schnell) ---")
    keys = os.getenv("HF_API_KEYS", "").split(",")
    for i, key in enumerate(keys):
        key = key.strip()
        if not key: continue
        headers = {"Authorization": f"Bearer {key}"}
        # Updated to the new router URL as suggested by the error message
        API_URL = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
        try:
            response = requests.post(API_URL, headers=headers, json={"inputs": "a simple test"}, timeout=15)
            if response.status_code == 200:
                print(f"Key {i}: VALID")
            elif response.status_code == 429:
                print(f"Key {i}: RATE LIMITED (429)")
            elif response.status_code == 401:
                print(f"Key {i}: INVALID (401)")
            elif response.status_code == 503:
                print(f"Key {i}: MODEL LOADING (503)")
            else:
                print(f"Key {i}: FAILED (Status: {response.status_code}, Body: {response.text[:200]})")
        except Exception as e:
            print(f"Key {i}: ERROR ({str(e)})")

def test_gemini_keys():
    print("\n--- Testing Gemini (Searching for Model) ---")
    keys = os.getenv("GOOGLE_API_KEYS", "").split(",")
    if not keys: return
    
    key = keys[0].strip()
    try:
        genai.configure(api_key=key)
        models = [m.name for m in genai.list_models()]
        print(f"Available models: {models[:10]}...") # Print first 10
        
        # Look for the best available flash model
        target_model = None
        for m in ['models/gemini-2.0-flash', 'models/gemini-1.5-flash', 'models/gemini-1.5-flash-latest']:
            if m in models:
                target_model = m
                break
        
        if target_model:
            print(f"Attempting test with {target_model}...")
            model = genai.GenerativeModel(target_model)
            response = model.generate_content("Hi", generation_config={"max_output_tokens": 5})
            print(f"Key 0: VALID (Tested with {target_model})")
        else:
            print(f"Target models not found. First available: {models[0]}")
    except Exception as e:
        print(f"Gemini Test Error: {str(e)}")

def test_openai_keys():
    print("\n--- Testing OpenAI Keys ---")
    keys = os.getenv("OPENAI_API_KEYS", "").split(",")
    for i, key in enumerate(keys):
        key = key.strip()
        if not key: continue
        try:
            client = OpenAI(api_key=key)
            # Very small test
            client.models.list()
            print(f"Key {i}: VALID")
        except Exception as e:
            if "insufficient_quota" in str(e):
                print(f"Key {i}: QUOTA EXCEEDED")
            elif "rate_limit" in str(e):
                print(f"Key {i}: RATE LIMITED")
            else:
                print(f"Key {i}: FAILED ({str(e)[:100]})")

if __name__ == "__main__":
    test_hf_keys()
    test_openai_keys()
