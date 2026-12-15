"""Print the cognee version and whether the LLM key is set. Never prints the key."""
import os
from importlib.metadata import version
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

print(f"cognee version: {version('cognee')}")
print(f"LLM_API_KEY set: {bool(os.getenv('LLM_API_KEY', '').strip())}")
