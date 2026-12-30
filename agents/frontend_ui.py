from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", "node_modules", "dist", "build", ".venv"}
IMG_NO_ALT = re.compile(r"<img(?![^>]*\balt=)[^>]*>", re.I)
INNER_HTML_RE = re.compile(r"\.innerHTML\s*=", re.I)
INLINE_ON_RE = re.compile(r"\bon(click|error|load)\s*=", re.I)


def inspect_frontend_ui(repo_path: Path) -> Dict[str, Any]:
    issues: List[Dict[str, Any]] = []
    checked = 0

    for path in repo_path.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in {".html", ".js", ".ts", ".jsx", ".tsx"}:
            continue
        checked += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = str(path.relative_to(repo_path))

        if path.suffix.lower() == ".html" and "viewport" not in text.lower():
            issues.append({"file": rel, "issue": "missing_viewport_meta", "severity": "medium"})
        if IMG_NO_ALT.search(text):
            issues.append({"file": rel, "issue": "img_missing_alt", "severity": "low"})
        if INNER_HTML_RE.search(text):
            issues.append({"file": rel, "issue": "innerHTML_xss_risk", "severity": "high"})
        if INLINE_ON_RE.search(text):
            issues.append({"file": rel, "issue": "inline_event_handler", "severity": "low"})

    return {"checked_files": checked, "total_issues": len(issues), "issues": issues[:30]}
