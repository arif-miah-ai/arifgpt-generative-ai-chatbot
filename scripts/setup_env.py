"""Initialize the local .env file without printing secret values."""
from pathlib import Path
import secrets
import getpass

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if path.exists():
    raise SystemExit(".env already exists. Edit it manually; no file was overwritten.")
key = getpass.getpass("Groq API key (hidden, or Enter for offline setup): ").strip()
if any(c in key for c in "\r\n"):
    raise SystemExit("Invalid key")
text = (root / ".env.example").read_text()
text = text.replace("GROQ_API_KEY=\n", f"GROQ_API_KEY={key}\n")
text = text.replace("ARIFGPT_API_KEY=\n", f"ARIFGPT_API_KEY={secrets.token_urlsafe(32)}\n")
path.write_text(text,encoding="utf-8")
print(".env created. Do not commit or share it.")
