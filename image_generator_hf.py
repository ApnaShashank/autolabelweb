"""
image_generator_hf.py
=====================
Generates high-quality images using Hugging Face Inference API (FLUX.1-schnell).
Rotates between multiple API keys to handle rate limits.
Uses huggingface_hub.InferenceClient for more robust API calls.
"""

import os
import time
import logging
from pathlib import Path
from PIL import Image
import io
import dotenv
from huggingface_hub import InferenceClient

# Load environment variables
dotenv.load_dotenv()

# Configuration
HF_API_KEYS = os.getenv("HF_API_KEYS", "").split(",")
MODEL_ID = "black-forest-labs/FLUX.1-schnell"

class HFImageGenerator:
    def __init__(self):
        self.keys = [k.strip() for k in HF_API_KEYS if k.strip()]
        self.current_key_idx = 0
        if not self.keys:
            logging.error("No Hugging Face API keys found in .env")
        else:
            logging.info(f"Initialized HF Generator with {len(self.keys)} keys.")
        self._set_client()

    def _set_client(self, use_router=True):
        if self.keys:
            if use_router:
                # Primary: Use the router (stable for newer models)
                model_url = f"https://router.huggingface.co/hf-inference/models/{MODEL_ID}"
            else:
                # Fallback: Direct endpoint (sometimes works when router doesn't)
                model_url = MODEL_ID
                
            self.client = InferenceClient(model=model_url, token=self.keys[self.current_key_idx])
        else:
            self.client = None

    def _rotate_key(self):
        self.current_key_idx = (current_idx := (self.current_key_idx + 1) % len(self.keys))
        logging.info(f"Switched to HF API Key index: {current_idx}")
        self._set_client()

    def generate_image(self, prompt, save_path, retries=2):
        """
        Generates an image from a prompt and saves it to save_path.
        Rotates keys and tries different endpoints on failure.
        """
        if not self.client:
            logging.error("InferenceClient not initialized. Check HF keys.")
            return False

        # Enhanced prompt engineering for "Best Quality"
        full_prompt = (
            f"{prompt}, high-end e-commerce photography, professional studio lighting, "
            f"extremely detailed, 8k resolution, cinematic, photorealistic, sharp focus, "
            f"vibrant colors, clean composition, high-quality fabric texture"
        )

        for attempt in range(retries * len(self.keys)):
            try:
                # Use serverless Inference API
                image = self.client.text_to_image(full_prompt)
                image.save(save_path)
                logging.info(f"Successfully generated high-quality image: {save_path}")
                return True
            
            except Exception as e:
                err_msg = str(e)
                if "402" in err_msg or "Payment Required" in err_msg:
                    logging.warning(f"Quota hit for key {self.current_key_idx}. Switching to fallback...")
                    # If we were already on direct endpoint, rotate key
                    # Need to track state or just try direct then rotate
                    self._set_client(use_router=False)
                    # If direct also fails next loop, handled by next attempt
                elif "429" in err_msg or "Rate limit" in err_msg:
                    logging.warning(f"Rate limit for key {self.current_key_idx}. Rotating...")
                    self._rotate_key()
                elif "503" in err_msg or "loading" in err_msg:
                    logging.warning(f"Model loading. Waiting 10s...")
                    time.sleep(10)
                else:
                    logging.error(f"HF Error: {e}")
                    self._rotate_key()
            
            time.sleep(1)
            
        return False

# Global instance
generator = HFImageGenerator()

def generate_and_save(prompt, output_dir, filename_prefix="hf_gen"):
    """Convenience function for external scripts."""
    os.makedirs(output_dir, exist_ok=True)
    timestamp = int(time.time())
    save_path = os.path.join(output_dir, f"{filename_prefix}_{timestamp}.jpg")
    
    success = generator.generate_image(prompt, save_path)
    return save_path if success else None

if __name__ == "__main__":
    # Test generation
    logging.basicConfig(level=logging.INFO)
    test_prompt = "A high-quality 4k realistic photo of a luxury wristwatch on a wooden table"
    test_dir = "dataset/retail_ecommerce/watch"
    result = generate_and_save(test_prompt, test_dir)
    if result:
        print(f"Test Success: Image saved to {result}")
    else:
        print("Test Failed.")
