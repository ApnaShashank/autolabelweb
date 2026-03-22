import os
import time
import logging
import base64
from PIL import Image
from dotenv import load_dotenv

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

load_dotenv()

# ─── Multi-Provider Configuration ─────────────────────────────────────────────
# OpenAI Context
OPENAI_API_KEYS = os.getenv("OPENAI_API_KEYS", "").split(",")
OPENAI_KEYS = [k.strip() for k in OPENAI_API_KEYS if k.strip()]
current_openai_idx = 0

# Grok Context
GROK_API_KEYS = os.getenv("GROK_API_KEYS", "").split(",")
GROK_KEYS = [k.strip() for k in GROK_API_KEYS if k.strip()]
current_grok_idx = 0

# Groq Context
GROQ_API_KEYS = os.getenv("GROQ_API_KEYS", "").split(",")
GROQ_KEYS = [k.strip() for k in GROQ_API_KEYS if k.strip()]
current_groq_idx = 0

# Models to try in order of preference
MODEL_CANDIDATES = [
    'openai-gpt-4o-mini',
    'grok-vision-beta',
    'groq-llama-3.2-90b-vision-preview'
]
current_candidate_idx = 0

def _rotate_provider():
    """Cycles between different AI models and their respective API keys."""
    global current_openai_idx, current_grok_idx, current_groq_idx, current_candidate_idx
    
    current_candidate_idx = (current_candidate_idx + 1) % len(MODEL_CANDIDATES)
    target = MODEL_CANDIDATES[current_candidate_idx]
    
    if "openai" in target:
        current_openai_idx = (current_openai_idx + 1) % len(OPENAI_KEYS) if OPENAI_KEYS else 0
    elif "grok" in target:
        current_grok_idx = (current_grok_idx + 1) % len(GROK_KEYS) if GROK_KEYS else 0
    elif "groq" in target:
        current_groq_idx = (current_groq_idx + 1) % len(GROQ_KEYS) if GROQ_KEYS else 0
    
    logging.info(f"Vision Fallback: Switched to {target}")

def _encode_image(image_path):
    """Encodes an image to base64 for OpenAI-compatible APIs."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode('utf-8')

def analyze_image_quality(image_path):
    """
    Uses Vision models to validate image quality.
    Falls back between OpenAI, Grok, and Groq as needed.
    """
    model_name = MODEL_CANDIDATES[current_candidate_idx]
    
    try:
        prompt = (
            "Analyze this e-commerce image. Respond with only 'YES' or 'NO' followed by a reason. "
            "Criteria for YES: 1. Single centered product. 2. Sharp focus. 3. No watermarks. 4. Clean background. "
            "Is this image suitable for a professional dataset?"
        )

        if "openai" in model_name and OPENAI_AVAILABLE:
            if not OPENAI_KEYS: raise Exception("No OpenAI keys")
            client = OpenAI(api_key=OPENAI_KEYS[current_openai_idx], max_retries=0)
            b64 = _encode_image(image_path)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                ]}],
                max_tokens=50,
                timeout=10
            )
            text = response.choices[0].message.content.strip()
            
        elif "grok" in model_name:
            if not GROK_KEYS: raise Exception("No Grok keys")
            client = OpenAI(api_key=GROK_KEYS[current_grok_idx], base_url="https://api.x.ai/v1", max_retries=0)
            b64 = _encode_image(image_path)
            response = client.chat.completions.create(
                model="grok-vision-beta",
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                ]}],
                max_tokens=50,
                timeout=10
            )
            text = response.choices[0].message.content.strip()

        elif "groq" in model_name:
            if not GROQ_KEYS: raise Exception("No Groq keys")
            client = OpenAI(api_key=GROQ_KEYS[current_groq_idx], base_url="https://api.groq.com/openai/v1", max_retries=0)
            b64 = _encode_image(image_path)
            response = client.chat.completions.create(
                model="llama-3.2-90b-vision-preview",
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                ]}],
                max_tokens=50,
                timeout=10
            )
            text = response.choices[0].message.content.strip()
            
        else:
            return True, f"Skipped: {model_name} not supported"

        if text.upper().startswith("YES"):
            return True, f"Passed {model_name} check"
        else:
            return False, f"{model_name} rejected: {text}"

    except Exception as e:
        logging.warning(f"Error with {model_name}: {e}. Rotating provider...")
        start_idx = current_candidate_idx
        _rotate_provider()
        
        # If we cycled back to start, all providers are likely exhausted
        if current_candidate_idx == start_idx:
            return True, "All vision providers exhausted/failed"
            
        return analyze_image_quality(image_path)
