import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

if not os.environ.get("API_KEY"):
    for fallback in (
        Path(__file__).resolve().parent.parent / ".env",
        Path.home() / ".config" / "codeagen" / ".env",
    ):
        if fallback.is_file():
            load_dotenv(fallback)
            break

if not os.environ.get("API_KEY"):
    sys.exit("Missing API_KEY. Copy .env.example to .env and add your OpenAI API key.")

BASE_URL = os.environ.get("BASE_URL", "https://api.openai.com/v1")
API_KEY = os.environ["API_KEY"]
MODEL = os.environ.get("MODEL", "gpt-6-luna")
