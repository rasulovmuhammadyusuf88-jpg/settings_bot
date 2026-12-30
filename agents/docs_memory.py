from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import config


def save_note(topic: str, content: str) -> Dict[str, str]:
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "topic": topic,
        "content": content,
    }
    with config.MEMORY_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def list_recent_notes(limit: int = 10) -> List[Dict[str, str]]:
    if not config.MEMORY_LOG_PATH.exists():
        return []
    lines = [l for l in config.MEMORY_LOG_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [json.loads(l) for l in lines[-limit:]]


def summarize_repo_structure(repo_path: Path, max_items: int = 40) -> Dict[str, Any]:
    files = []
    for p in sorted(repo_path.rglob("*")):
        if any(part in {".git", "__pycache__", "node_modules", ".venv"} for part in p.parts):
            continue
        if p.is_file():
            files.append(str(p.relative_to(repo_path)))
        if len(files) >= max_items:
            break
    return {"repo_path": str(repo_path), "files_preview": files, "notes_count": len(list_recent_notes(100))}
