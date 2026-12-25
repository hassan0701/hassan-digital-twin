import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
ABOUT_ME_PATH = BASE_DIR / "about_me.md"

# Provider priority:
# 1) Custom LLM_* variables (optional override)
# 2) Groq (current verified setup)
# 3) Gemini (fallback if GROQ_API_KEY is removed)
# 4) OpenAI (easy switch later)
if os.getenv("LLM_API_KEY"):
    PROVIDER = "custom"
    API_KEY = os.getenv("LLM_API_KEY").strip()
    BASE_URL = (os.getenv("LLM_BASE_URL") or "").strip() or None
    MODEL_NAME = (os.getenv("LLM_MODEL") or "").strip()
elif os.getenv("GROQ_API_KEY"):
    PROVIDER = "groq"
    API_KEY = os.getenv("GROQ_API_KEY").strip()
    BASE_URL = "https://api.groq.com/openai/v1"
    MODEL_NAME = (os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b").strip()
elif os.getenv("GEMINI_API_KEY"):
    PROVIDER = "gemini"
    API_KEY = os.getenv("GEMINI_API_KEY").strip()
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
    MODEL_NAME = (os.getenv("GEMINI_MODEL") or "gemini-helium").strip()
else:
    PROVIDER = "openai"
    API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip() or None
    BASE_URL = None
    MODEL_NAME = (os.getenv("OPENAI_MODEL") or "gpt-6-luna").strip()

NTFY_TOPIC = os.getenv("NTFY_TOPIC", "").strip()

MAX_ITERATIONS = 8
MAX_OUTPUT_TOKENS = 1024
REQUEST_TIMEOUT = 20.0
RETRY_ATTEMPTS = 2


def load_about_me() -> str:
    """Read the markdown bio file used as context in the system prompt."""
    if not ABOUT_ME_PATH.exists():
        raise FileNotFoundError(
            f"Bio file not found at {ABOUT_ME_PATH}. Please create about_me.md."
        )
    return ABOUT_ME_PATH.read_text(encoding="utf-8").strip()