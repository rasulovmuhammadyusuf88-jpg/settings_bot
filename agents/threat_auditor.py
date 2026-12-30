from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from agents.frontend_ui import inspect_frontend_ui
from agents.sec_audit import scan_repository
from agents.supabase_db import audit_supabase_sql
from agents.telegram_bot import audit_telegram_bot


def run_threat_audit(repo_path: Path) -> Dict[str, Any]:
    """
    Faqat statik va himoya (defensive) auditi.
    Tarmoqqa so'rov yubormaydi, hujum/eksploit/payload yaratmaydi.
    """
    code_audit = scan_repository(repo_path)
    db_audit = audit_supabase_sql(repo_path)
    ui_audit = inspect_frontend_ui(repo_path)
    bot_audit = audit_telegram_bot(repo_path)

    risks: List[Dict[str, str]] = []

    for f in code_audit.get("findings", []):
        risks.append(
            {
                "category": "OWASP-Code-Config",
                "severity": f.get("severity", "medium"),
                "location": f"{f.get('file')}:{f.get('line')}",
                "issue": f.get("rule", "unknown"),
                "note": "Statik kod tekshiruvida topildi.",
            }
        )

    for tbl in db_audit.get("tables_without_rls", []):
        risks.append(
            {
                "category": "OWASP-Broken-Access-Control",
                "severity": "high",
                "location": tbl,
                "issue": "missing_rls",
                "note": "Supabase/PostgreSQL jadvalida Row Level Security (RLS) yoqilmagan.",
            }
        )

    for ui in ui_audit.get("issues", []):
        if ui.get("severity") in {"high", "medium"}:
            risks.append(
                {
                    "category": "OWASP-Frontend-Safety",
                    "severity": ui.get("severity", "medium"),
                    "location": ui.get("file", "unknown"),
                    "issue": ui.get("issue", "ui_issue"),
                    "note": "Frontend xavfsizligi yoki mobil moslashuv bo'yicha tekshirish kerak.",
                }
            )

    if bot_audit.get("exposed_bot_tokens_in_files"):
        for f in bot_audit["exposed_bot_tokens_in_files"]:
            risks.append(
                {
                    "category": "OWASP-Secrets",
                    "severity": "high",
                    "location": f,
                    "issue": "exposed_telegram_token",
                    "note": "Telegram bot tokenini koddan olib .env ga ko'chiring va tokenni yangilang.",
                }
            )

    high = sum(1 for r in risks if r["severity"] == "high")
    medium = sum(1 for r in risks if r["severity"] == "medium")
    return {
        "mode": "defensive_static_only",
        "repo_path": str(repo_path),
        "total_risks": len(risks),
        "high_severity": high,
        "medium_severity": medium,
        "risks": risks[:50],
    }
