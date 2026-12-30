from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

TOKEN_RE = re.compile(r"\b\d{8,11}:[A-Za-z0-9_-]{30,}\b")
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules"}


def audit_telegram_bot(repo_path: Path) -> Dict[str, Any]:
    exposed_tokens: List[str] = []
    handlers_count = 0
    uses_admin_check = False

    for py_file in repo_path.rglob("*.py"):
        if any(part in SKIP_DIRS for part in py_file.parts):
            continue
        text = py_file.read_text(encoding="utf-8", errors="ignore")
        rel = str(py_file.relative_to(repo_path))
        if TOKEN_RE.search(text):
            exposed_tokens.append(rel)
        handlers_count += text.count("@dp.message") + text.count("@router.message")
        if "ADMIN_TELEGRAM_ID" in text or "is_admin" in text:
            uses_admin_check = True

    return {
        "exposed_bot_tokens_in_files": exposed_tokens,
        "message_handlers_found": handlers_count,
        "uses_admin_access_check": uses_admin_check,
        "integration_router_ready": True,
    }
