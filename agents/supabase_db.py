from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

CREATE_TABLE_RE = re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"]+)", re.I)
DESTRUCTIVE_RE = re.compile(r"\b(DROP\s+TABLE|TRUNCATE\s+TABLE|DELETE\s+FROM\s+\w+\s*;)", re.I)
SKIP_DIRS = {".git", "node_modules", ".venv", "venv"}


def audit_supabase_sql(repo_path: Path) -> Dict[str, Any]:
    tables_without_rls: List[str] = []
    destructive_hits: List[Dict[str, Any]] = []
    sql_files = 0

    for sql_file in repo_path.rglob("*.sql"):
        if any(part in SKIP_DIRS for part in sql_file.parts):
            continue
        sql_files += 1
        text = sql_file.read_text(encoding="utf-8", errors="ignore")
        rel = str(sql_file.relative_to(repo_path))

        for match in CREATE_TABLE_RE.finditer(text):
            table = match.group(1).strip('"')
            if f"enable row level security" not in text.lower() or table.lower() not in text.lower():
                pass
            rls_pat = re.compile(
                rf"ALTER\s+TABLE\s+(?:public\.)?{re.escape(table)}\s+ENABLE\s+ROW\s+LEVEL\s+SECURITY",
                re.I,
            )
            if not rls_pat.search(text):
                tables_without_rls.append(f"{rel}:{table}")

        for line_no, line in enumerate(text.splitlines(), start=1):
            if DESTRUCTIVE_RE.search(line):
                destructive_hits.append({"file": rel, "line": line_no, "sql": line.strip()[:140]})

    rls_sql = "\n".join(
        f"ALTER TABLE {item.split(':', 1)[1]} ENABLE ROW LEVEL SECURITY;"
        for item in tables_without_rls
    )
    return {
        "sql_files_scanned": sql_files,
        "tables_without_rls": tables_without_rls,
        "destructive_statements": destructive_hits,
        "suggested_rls_sql": rls_sql,
    }
