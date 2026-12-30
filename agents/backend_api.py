from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

ROUTE_RE = re.compile(r"@\w+\.(get|post|put|delete|patch|route)\(([^)]+)\)", re.I)
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules"}


def inspect_backend_api(repo_path: Path) -> Dict[str, Any]:
    routes: List[Dict[str, Any]] = []
    files_without_try_except: List[str] = []

    for py_file in repo_path.rglob("*.py"):
        if any(part in SKIP_DIRS for part in py_file.parts):
            continue
        text = py_file.read_text(encoding="utf-8", errors="ignore")
        rel = str(py_file.relative_to(repo_path))
        file_has_route = False
        for line_no, line in enumerate(text.splitlines(), start=1):
            m = ROUTE_RE.search(line)
            if m:
                file_has_route = True
                routes.append({"file": rel, "line": line_no, "method": m.group(1).upper(), "arg": m.group(2).strip()[:80]})
        if file_has_route and "try:" not in text:
            files_without_try_except.append(rel)

    return {
        "total_routes_found": len(routes),
        "routes": routes[:30],
        "route_files_without_try_except": files_without_try_except,
    }
