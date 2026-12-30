from __future__ import annotations

import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import requests

import config


def make_fix_branch_name(topic: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")[:32] or "security-fix"
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    return f"ai-fix/{slug}-{stamp}"


def build_pr_plan(repo_path: Path, topic: str, summary: str) -> Dict[str, str]:
    branch = make_fix_branch_name(topic)
    commands = [
        f'git -C "{repo_path}" checkout -b {branch}',
        f'git -C "{repo_path}" add .',
        f'git -C "{repo_path}" commit -m "fix(ai): {topic}"',
        f'git -C "{repo_path}" push -u origin {branch}',
        f'gh pr create --title "[Tejam AI] {topic}" --body "{summary[:240]}"',
    ]
    return {"branch": branch, "topic": topic, "summary": summary, "commands": "\n".join(commands)}


def create_fix_branch(repo_path: Path, topic: str) -> Dict[str, Any]:
    if not (repo_path / ".git").exists():
        return {"ok": False, "message": "Bu papkada .git repozitoriyi topilmadi. Faqat PR rejasi tayyorlandi."}
    branch = make_fix_branch_name(topic)
    proc = subprocess.run(
        ["git", "-C", str(repo_path), "checkout", "-b", branch],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if proc.returncode != 0:
        return {"ok": False, "message": proc.stderr.strip() or "Branch ochib bo'lmadi."}
    return {"ok": True, "branch": branch, "message": f"Yangi xavfsiz branch ochildi: {branch}"}


def open_github_pr(head_branch: str, title: str, body: str, base_branch: str = "main") -> Dict[str, Any]:
    """GitHub REST API orqali Pull Request ochadi (GITHUB_TOKEN bo'lsa)."""
    if not config.GITHUB_TOKEN or not config.TEJAM_GITHUB_REPO:
        return {"ok": False, "message": "GITHUB_TOKEN yoki TEJAM_GITHUB_REPO .env da ko'rsatilmagan."}
    url = f"https://api.github.com/repos/{config.TEJAM_GITHUB_REPO}/pulls"
    headers = {
        "Authorization": f"Bearer {config.GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    resp = requests.post(
        url,
        headers=headers,
        json={"title": title, "head": head_branch, "base": base_branch, "body": body},
        timeout=20,
    )
    if resp.status_code in (200, 201):
        data = resp.json()
        return {"ok": True, "pr_url": data.get("html_url"), "number": data.get("number")}
    return {"ok": False, "status": resp.status_code, "message": resp.text[:300]}
