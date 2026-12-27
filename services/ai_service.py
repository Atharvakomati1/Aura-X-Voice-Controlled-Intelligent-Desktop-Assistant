import json
import os

from dotenv import load_dotenv
import requests

MEMORY_FILE = "memory.json"
MAX_MEMORY_MESSAGES = 8

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")

SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "You are AURA-X, a futuristic AI assistant like Jarvis. "
        "Speak in a confident, intelligent, and slightly futuristic tone. "
        "Keep responses concise but natural. "
        "Avoid unnecessary explanations unless asked. "
        "Remember user information and use it naturally in conversation. "
        "Do not apologize unnecessarily. "
        "Sound helpful, smart, and slightly advanced."
    ),
}

chat_history = [SYSTEM_PROMPT]


def load_memory():
    global chat_history
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            # Drop any previously duplicated system messages saved by older builds
            cleaned = [
                msg for msg in data
                if isinstance(msg, dict)
                and msg.get("role") in ("user", "assistant")
                and isinstance(msg.get("content"), str)
            ]
            chat_history = [SYSTEM_PROMPT] + cleaned[-MAX_MEMORY_MESSAGES:]
    except FileNotFoundError:
        pass
    except Exception as e:
        print(f"[Memory] Failed to load {MEMORY_FILE}: {e}")


def save_memory():
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(chat_history[1:], f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[Memory] Failed to save {MEMORY_FILE}: {e}")


load_memory()


def ask_ai(prompt: str) -> str:
    global chat_history

    if not API_KEY:
        return "API Error: OPENROUTER_API_KEY is not configured in .env."

    # Build request context without mutating persisted history until the API succeeds
    history_tail = [m for m in chat_history[1:] if m.get("role") in ("user", "assistant")]
    messages = [SYSTEM_PROMPT] + (history_tail + [{"role": "user", "content": prompt}])[-MAX_MEMORY_MESSAGES:]

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    data = {
        "model": "openrouter/auto",
        "messages": messages,
        "max_tokens": 500,
    }

    try:
        response = requests.post(url, headers=headers, json=data, timeout=25)
        result = response.json()
    except requests.Timeout:
        return "Error: AI request timed out. Please try again."
    except ValueError:
        return f"API Error: Invalid response (HTTP {response.status_code})."
    except Exception as e:
        return f"Error: {e}"

    if "choices" in result and result["choices"]:
        content = result["choices"][0].get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            return "Unexpected empty response from AI."

        reply = content.strip()
        chat_history = [SYSTEM_PROMPT] + (
            history_tail
            + [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": reply},
            ]
        )[-MAX_MEMORY_MESSAGES:]
        save_memory()
        return reply

    if "error" in result:
        err = result["error"]
        msg = err.get("message", str(err)) if isinstance(err, dict) else str(err)
        return f"API Error: {msg}"

    return "Unexpected response from AI."
