from __future__ import annotations

import py_compile
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules"}


def run_qa_checks(repo_path: Path) -> Dict[str, Any]:
    syntax_errors: List[Dict[str, str]] = []
    test_files: List[str] = []
    checked = 0

    for py_file in repo_path.rglob("*.py"):
        if any(part in SKIP_DIRS for part in py_file.parts):
            continue
        checked += 1
        rel = str(py_file.relative_to(repo_path))
        if py_file.name.startswith("test_") or py_file.name.endswith("_test.py"):
            test_files.append(rel)
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            syntax_errors.append({"file": rel, "error": str(exc.msg)})

    return {
        "checked_python_files": checked,
        "test_files_found": test_files,
        "syntax_errors": syntax_errors,
        "passed": len(syntax_errors) == 0,
    }
