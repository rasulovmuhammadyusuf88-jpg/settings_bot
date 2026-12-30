from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "logs"}
SCAN_EXTS = {".py", ".js", ".ts", ".jsx", ".tsx", ".json", ".yml", ".yaml", ".sql", ".html", ".env"}

RULES = [
    ("hardcoded_api_key", "high", re.compile(r"(AIza[0-9A-Za-z\-_]{20,}|sk-[0-9A-Za-z]{20,}|ghp_[0-9A-Za-z]{20,})")),
    ("supabase_service_key", "high", re.compile(r"""(service_role["']?\s*[:=]\s*["'][^"']{15,})""", re.I)),
    ("unsafe_shell_true", "high", re.compile(r"subprocess\.(run|Popen|call)\([^)]*shell\s*=\s*True")),
    ("unsafe_eval_exec", "high", re.compile(r"\b(eval|exec)\s*\(")),
    ("cors_wildcard", "medium", re.compile(r"""allow_origins\s*=\s*\[\s*["']\*["']\s*\]|Access-Control-Allow-Origin['"]?\s*[:=]\s*['"]\*['"]""", re.I)),
    ("raw_sql_fstring", "high", re.compile(r"""(SELECT|INSERT|UPDATE|DELETE).*f["']|f["'].*(SELECT|INSERT|UPDATE|DELETE)""", re.I)),
    ("hardcoded_password", "medium", re.compile(r"""(password|passwd|secret_key)\s*=\s*["'][^"']{6,}["']""", re.I)),
    ("debug_mode_true", "low", re.compile(r"\bDEBUG\s*=\s*True\b")),
]


def scan_repository(repo_path: Path, max_files: int = 400) -> Dict[str, Any]:
    if not repo_path.exists():
        return {"error": f"Repozitoriy papkasi topilmadi: {repo_path}"}

    findings: List[Dict[str, Any]] = []
    scanned_files = 0

    gitignore = repo_path / ".gitignore"
    has_env_ignore = False
    if gitignore.exists():
        has_env_ignore = ".env" in gitignore.read_text(encoding="utf-8", errors="ignore")

    for path in repo_path.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() not in SCAN_EXTS and not path.name.startswith(".env"):
            continue
        if path.name == ".env.example":
            continue

        scanned_files += 1
        if scanned_files > max_files:
            break

        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        if path.name == ".env":
            findings.append(
                {
                    "rule": "env_file_present",
                    "severity": "high" if not has_env_ignore else "low",
                    "file": str(path.relative_to(repo_path)),
                    "line": 1,
                    "snippet": ".gitignore ichida .env yo'q!" if not has_env_ignore else ".env mavjud (.gitignore bilan himoyalangan).",
                }
            )

        for line_no, line in enumerate(content.splitlines(), start=1):
            lower = line.lower()
            if "your_" in lower or "example" in lower:
                continue
            for rule_name, severity, pattern in RULES:
                if pattern.search(line):
                    findings.append(
                        {
                            "rule": rule_name,
                            "severity": severity,
                            "file": str(path.relative_to(repo_path)),
                            "line": line_no,
                            "snippet": line.strip()[:140],
                        }
                    )

    high_count = sum(1 for f in findings if f["severity"] == "high")
    med_count = sum(1 for f in findings if f["severity"] == "medium")
    return {
        "repo_path": str(repo_path),
        "scanned_files": scanned_files,
        "gitignore_has_env": has_env_ignore,
        "total_findings": len(findings),
        "high_severity": high_count,
        "medium_severity": med_count,
        "findings": findings[:50],
    }
