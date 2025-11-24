# ollama_client.py
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("OLLAMA_MODEL", "mistral:7b") 
# Optional timeout in seconds
REQUEST_TIMEOUT = 120

def ask_ollama(prompt: str) -> str:
    """
    Send a prompt to a local Ollama model and return its response.
    Returns the raw text (or an error string starting with "Error ...").
    """
    url = f"{OLLAMA_URL}/api/generate"
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        # Some Ollama setups return {'response': '...'} or {'content': '...'}
        if isinstance(data, dict):
            if "response" in data:
                return data["response"]
            if "content" in data:
                return data["content"]
            # join all text-like values
            for v in data.values():
                if isinstance(v, str):
                    return v
        return str(data)
    except Exception as e:
        return f"Error communicating with Ollama: {e}"
