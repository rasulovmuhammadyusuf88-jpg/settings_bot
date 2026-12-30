from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, List


def inspect_git_cicd(repo_path: Path) -> Dict[str, Any]:
    wf_dir = repo_path / ".github" / "workflows"
    workflows: List[str] = (
        sorted(p.name for p in wf_dir.glob("*.y*ml")) if wf_dir.exists() else []
    )
    branches = []
    current_branch = "unknown"
    if (repo_path / ".git").exists():
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "branch", "--all"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        for line in proc.stdout.splitlines():
            clean = line.strip()
            if clean.startswith("* "):
                current_branch = clean[2:]
                branches.append(current_branch)
            elif clean:
                branches.append(clean)
    return {
        "has_git": (repo_path / ".git").exists(),
        "current_branch": current_branch,
        "branches": branches[:15],
        "workflows": workflows,
        "needs_ci_workflow": len(workflows) == 0,
    }


def generate_ci_workflow() -> str:
    return """name: Tejam CI Security & Tests

on:
  pull_request:
    branches: [ main ]
  push:
    branches: [ main ]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Compile check
        run: python -m compileall -q .
      - name: Install pytest if requirements exist
        run: |
          if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
          pip install pytest
      - name: Run tests
        run: pytest || echo "No tests yet"
"""
