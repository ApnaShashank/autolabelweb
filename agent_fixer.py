import os
import sys
import logging
import requests
from openai import OpenAI
from dotenv import load_dotenv
import subprocess

load_dotenv()

# Configuration
OPENAI_KEYS = [k.strip() for k in os.getenv("OPENAI_API_KEYS", "").split(",") if k.strip()]
current_key_idx = 0

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - [AGENT-FIXER] - %(message)s"
    )

def ask_ai_for_fix(error_message):
    global current_key_idx
    if not OPENAI_KEYS:
        return "No OpenAI key found to generate fix."
    
    api_key = OPENAI_KEYS[current_key_idx]
    client = OpenAI(api_key=api_key)
    
    prompt = f"""You are an expert devops and python engineer. 
An error occurred in my automation pipeline:
"{error_message}"

Files in project: {os.listdir('.')}

Analyze the error and provide a single shell command (Windows PowerShell) to fix it if possible. 
If it's an API quota issue, suggest which key to check.
Respond strictly in JSON format:
{{
  "analysis": "...",
  "solution_command": "...",
  "requires_manual_intervention": true/false
}}
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200
        )
        import json, re
        raw = response.choices[0].message.content.strip()
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            return json.loads(match.group())
        return None
    except Exception as e:
        err_msg = str(e).lower()
        if "429" in err_msg or "rate_limit" in err_msg or "insufficient_quota" in err_msg:
            if current_key_idx + 1 < len(OPENAI_KEYS):
                logging.warning("Agent Fixer hit rate limit. Rotating key...")
                current_key_idx += 1
                return ask_ai_for_fix(error_message)
        return {"error": str(e)}

def auto_fix(error_message):
    setup_logging()
    logging.info(f"Analyzing error: {error_message[:100]}...")
    
    result = ask_ai_for_fix(error_message)
    if not result:
        logging.error("AI could not determine a fix.")
        return
    
    if "analysis" in result:
        logging.info(f"AI Analysis: {result['analysis']}")
        
    cmd = result.get("solution_command")
    if cmd and cmd != "None" and not result.get("requires_manual_intervention"):
        logging.info(f"Attempting Auto-Fix: {cmd}")
        try:
            # Dangerous, but requested by user for 'autofix'
            process = subprocess.run(["powershell", "-Command", cmd], capture_output=True, text=True)
            if process.returncode == 0:
                logging.info("✅ Auto-Fix applied successfully.")
            else:
                logging.error(f"❌ Auto-Fix failed: {process.stderr}")
        except Exception as e:
            logging.error(f"Execution Error: {e}")
    else:
        logging.warning("Manual intervention required or no command proposed.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        auto_fix(" ".join(sys.argv[1:]))
    else:
        # Check logs for latest error
        last_error = ""
        log_files = ["auto_label.log", "generate_dataset.log", "roboflow_upload.log"]
        for log in log_files:
            if os.path.exists(log):
                with open(log, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                    for line in reversed(lines):
                        if "ERROR" in line or "Exception" in line or "fail" in line.lower():
                            last_error = line
                            break
                if last_error: break
        
        if last_error:
            auto_fix(last_error)
        else:
            print("No recent errors found in logs.")
