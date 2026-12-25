import os
import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen3.5:2b")

def ask_llm(prompt: str, expect_json: bool = False) -> str:
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.2,
                    "num_predict" : 400 ,}
    }
    if expect_json:
        payload["format"] = "json"

    res = requests.post(OLLAMA_URL, json=payload, timeout=300)
    res.raise_for_status()
    return res.json().get("response", "").strip()