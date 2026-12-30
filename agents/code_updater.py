from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List


def check_dependencies(repo_path: Path) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "python_packages": [],
        "unpinned_python_packages": [],
        "node_dependencies": {},
        "git_status": "",
        "recent_commits": [],
    }

    req_file = repo_path / "requirements.txt"
    if req_file.exists():
        pkgs: List[str] = []
        unpinned: List[str] = []
        for line in req_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            clean = line.strip()
            if not clean or clean.startswith("#"):
                continue
            pkgs.append(clean)
            if "==" not in clean:
                unpinned.append(clean)
        result["python_packages"] = pkgs
        result["unpinned_python_packages"] = unpinned

    pkg_file = repo_path / "package.json"
    if pkg_file.exists():
        try:
            data = json.loads(pkg_file.read_text(encoding="utf-8", errors="ignore"))
            result["node_dependencies"] = {
                "dependencies": data.get("dependencies", {}),
                "devDependencies": data.get("devDependencies", {}),
            }
        except json.JSONDecodeError:
            result["node_dependencies"] = {"error": "package.json formati noto'g'ri"}

    if (repo_path / ".git").exists():
        status_proc = subprocess.run(
            ["git", "-C", str(repo_path), "status", "--short", "--branch"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        result["git_status"] = (status_proc.stdout or status_proc.stderr).strip()
        log_proc = subprocess.run(
            ["git", "-C", str(repo_path), "log", "-n", "5", "--oneline"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        result["recent_commits"] = [l for l in log_proc.stdout.splitlines() if l.strip()]
    else:
        result["git_status"] = "Bu papkada .git topilmadi."

    return result
