from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

DB_PATH = LOGS_DIR / "tejam_agents.db"
AUDIT_LOG_PATH = LOGS_DIR / "audit.jsonl"
MEMORY_LOG_PATH = DATA_DIR / "project_notes.jsonl"
FAQ_PATH = DATA_DIR / "tejam_faq.json"
ACCESS_LOG_PATH = Path(
    os.getenv("ACCESS_LOG_PATH", str(BASE_DIR / "samples" / "sample_access.log"))
).expanduser().resolve()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0") or 0)

TEJAM_REPO_PATH = Path(os.getenv("TEJAM_REPO_PATH", ".")).expanduser().resolve()
TEJAM_GITHUB_REPO = os.getenv("TEJAM_GITHUB_REPO", "rasulovmuhammadyusuf88-jpg/tejam-kokand").strip()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

REQUIRE_APPROVAL_FOR_RISKY = os.getenv("REQUIRE_APPROVAL_FOR_RISKY", "true").lower() == "true"
