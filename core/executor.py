from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import config
from agents.git_cicd import generate_ci_workflow
from agents.self_heal import create_fix_branch
from core.safety import PendingAction, log_audit


def execute_approved_action(action: PendingAction) -> Dict[str, object]:
    """
    Faqat ruxsat etilgan (allowlisted) amallarni xavfsiz bajaradi.
    Tasodifiy shell buyruqlarini hech qachon ishga tushirmaydi.
    """
    atype = action.action_type
    payload = action.payload

    if atype == "save_firewall_rules":
        rules = payload.get("rules", [])
        out_path = config.LOGS_DIR / f"firewall_block_{action.action_id}.sh"
        content = "#!/usr/bin/env bash\n# Tejam NetSec tasdiqlangan bloklash qoidalari\n"
        content += "\n".join(rules) + "\n"
        out_path.write_text(content, encoding="utf-8")
        log_audit(action.agent_id, "executed_firewall_script", {"path": str(out_path)})
        return {"ok": True, "message": f"Bloklash skripti saqlandi: {out_path.name}", "file": str(out_path)}

    if atype == "create_fix_branch":
        repo_path = Path(payload.get("repo_path", str(config.TEJAM_REPO_PATH)))
        topic = payload.get("topic", "security-fix")
        res = create_fix_branch(repo_path, topic=topic)
        log_audit(action.agent_id, "executed_fix_branch", res)
        return res

    if atype == "create_ci_workflow":
        repo_path = Path(payload.get("repo_path", str(config.TEJAM_REPO_PATH)))
        wf_path = repo_path / ".github" / "workflows" / "tejam_ci.yml"
        wf_path.parent.mkdir(parents=True, exist_ok=True)
        wf_path.write_text(generate_ci_workflow(), encoding="utf-8")
        log_audit(action.agent_id, "executed_ci_workflow", {"path": str(wf_path)})
        return {"ok": True, "message": f"GitHub Actions CI fayli yaratildi: {wf_path}"}

    if atype == "supabase_rls_plan":
        out_path = config.LOGS_DIR / f"rls_migration_{action.action_id}.sql"
        sql_text = payload.get("sql", "")
        out_path.write_text(sql_text, encoding="utf-8")
        log_audit(action.agent_id, "executed_rls_sql", {"path": str(out_path)})
        return {"ok": True, "message": f"RLS migratsiya fayli tayyor: {out_path.name}"}

    log_audit(action.agent_id, "executed_preview_only", {"action_type": atype, "payload": json.dumps(payload)[:300]})
    return {
        "ok": True,
        "message": f"'{action.title}' tasdiqlandi. Buyruqlar jurnalga yozildi.",
    }
