"""
openai_validator.py
===================
Uses GPT-4 Vision as a second-opinion for images CLIP is uncertain about.

CLIP is fast but sometimes unsure (0.65–0.85 confidence range).
GPT-4 Vision is slower but highly accurate for final verification.

Usage flow:
  CLIP confidence >= 0.85  →  auto-accept (CLIP alone)
  CLIP confidence 0.65-0.85 →  ask GPT-4 Vision for final verdict
  CLIP confidence < 0.65   →  auto-reject (too uncertain even for GPT)
"""

import os
import base64
import logging
from pathlib import Path

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("openai package not installed. Run: pip install openai")

# ─── Load keys from .env ──────────────────────────────────────────────────────
OPENAI_KEYS = os.environ.get("OPENAI_API_KEYS", "").split(",")
KEYS = [k.strip() for k in OPENAI_KEYS if k.strip()]
current_key_idx = 0

def _get_openai_key() -> str:
    global current_key_idx
    if not KEYS:
        return ""
    return KEYS[current_key_idx]

def _rotate_key():
    global current_key_idx
    if not KEYS: return
    current_key_idx = (current_key_idx + 1) % len(KEYS)
    logging.info(f"Switched to OpenAI API Key index: {current_key_idx}")

import categories_config as cfg

def _get_description(cat: str) -> str:
    """Gets CLIP prompt as description from config."""
    prompts = cfg.get_clip_prompts()
    return prompts.get(cat, f"a photo of a {cat}")

def _encode_image(image_path: str) -> str:
    """Encode image to base64 for the OpenAI Vision API."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def verify_with_gpt4_vision(image_path: str, clip_label: str, categories: list) -> dict:
    """
    Ask GPT-4 Vision to verify a CLIP-predicted label.
    
    Returns:
        {
            "verified_label": str,   # final label (might differ from CLIP)
            "confidence": str,       # "high" / "medium" / "low"
            "accept": bool,          # whether to accept this image
            "reason": str            # GPT explanation
        }
    """
    if not OPENAI_AVAILABLE:
        return {"verified_label": clip_label, "confidence": "unknown",
                "accept": False, "reason": "OpenAI not installed"}

    api_key = _get_openai_key()
    if not api_key:
        return {"verified_label": clip_label, "confidence": "unknown",
                "accept": False, "reason": "No OpenAI API key found"}

    client = OpenAI(api_key=api_key)

    # Build category list for the prompt
    cat_list = "\n".join([f"- {c}: {_get_description(c)}" for c in categories])
    clip_desc = _get_description(clip_label)

    prompt = f"""You are an expert image classifier for a dataset labeling system.

Look at this image carefully and answer TWO questions:

1. Does the image clearly show a fashion item from this list?
{cat_list}

2. CLIP model predicted this image as: "{clip_label}" ({clip_desc})
   Is this prediction CORRECT?

Respond ONLY in this exact JSON format (no extra text):
{{
  "is_fashion_item": true/false,
  "clip_prediction_correct": true/false,
  "correct_label": "<one of the category names from the list, or 'none' if not a fashion item>",
  "confidence": "high/medium/low",
  "reason": "<one sentence explanation>"
}}"""

    try:
        b64 = _encode_image(image_path)
        ext = Path(image_path).suffix.lower().replace(".", "")
        mime = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"

        response = client.chat.completions.create(
            model="gpt-4o-mini",   # Fast + cheap vision model
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}", "detail": "low"}}
                ]
            }],
            max_tokens=200,
            temperature=0
        )

        raw = response.choices[0].message.content.strip()

        # Parse JSON response
        import json, re
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            result = json.loads(match.group())
            verified_label = result.get("correct_label", clip_label)
            if verified_label == "none" or not result.get("is_fashion_item", True):
                return {"verified_label": clip_label, "confidence": "low",
                        "accept": False, "reason": result.get("reason", "Not a fashion item")}

            accept = (result.get("confidence") in ("high", "medium") and
                      result.get("is_fashion_item", False))
            return {
                "verified_label": verified_label,
                "confidence":     result.get("confidence", "medium"),
                "accept":         accept,
                "reason":         result.get("reason", "")
            }
        else:
            logging.warning(f"Could not parse GPT response: {raw}")
            return {"verified_label": clip_label, "confidence": "medium",
                    "accept": True, "reason": "Parse error – defaulting to CLIP label"}

    except Exception as e:
        err_msg = str(e).lower()
        if "429" in err_msg or "rate_limit" in err_msg or "insufficient_quota" in err_msg:
            logging.warning("OpenAI Rate Limit hit. Rotating key...")
            _rotate_key()
            return verify_with_gpt4_vision(image_path, clip_label, categories) # Retry
        
        logging.error(f"GPT-4 Vision error for {image_path}: {e}")
        return {"verified_label": clip_label, "confidence": "unknown",
                "accept": False, "reason": str(e)}


if __name__ == "__main__":
    # Quick test
    import sys
    if len(sys.argv) < 3:
        print("Usage: python openai_validator.py <image_path> <clip_label>")
        sys.exit(1)

    logging.basicConfig(level=logging.INFO)
    result = verify_with_gpt4_vision(
        sys.argv[1],
        sys.argv[2],
        list(CATEGORY_DESCRIPTIONS.keys())
    )
    print("GPT-4 Vision result:", result)
