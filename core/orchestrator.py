from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import config
from agents.analytics import analyze_sales_json
from agents.blue_remediator import build_remediation_plan
from agents.threat_auditor import run_threat_audit
from agents.backend_api import inspect_backend_api
from agents.code_updater import check_dependencies
from agents.devops_monitor import check_system_health
from agents.docs_memory import save_note, summarize_repo_structure
from agents.frontend_ui import inspect_frontend_ui
from agents.git_cicd import inspect_git_cicd
from agents.netsec import analyze_log_file
from agents.qa_tester import run_qa_checks
from agents.registry import AGENTS
from agents.sec_audit import scan_repository
from agents.self_heal import build_pr_plan
from agents.supabase_db import audit_supabase_sql
from agents.telegram_bot import audit_telegram_bot
from agents.uzbek_support import search_faq
from core.executor import execute_approved_action
from core.llm import GeminiClient
from core.safety import ApprovalStore, PendingAction, log_audit


@dataclass
class AgentResponse:
    agent_id: str
    agent_name: str
    text: str
    tool_data: Dict[str, Any]
    pending_action: Optional[PendingAction] = None


class TejamOrchestrator:
    """Barcha 15 ta agentni real Python tool'lar bilan boshqaruvchi markaz."""

    def __init__(self) -> None:
        self.llm = GeminiClient()
        self.approvals = ApprovalStore()

    def route_agent_id(self, user_text: str) -> str:
        t = user_text.lower()
        routes = [
            (["owasp", "threat", "risk hisobot", "to'liq audit", "toliq audit", "red team"], "threat_auditor"),
            (["blue team", "himoya reja", "remediat", "yopish", "xavfsiz qil"], "blue_remediator"),
            (["ip", "ddos", "tarmoq", "log", "hujum", "firewall", "blok"], "netsec"),
            (["zaif", "xavfsiz", "sekret", "kalit", "api key", "audit", "skan"], "sec_audit"),
            (["yangila", "paket", "kutubxona", "versiya", "requirements", "package"], "code_updater"),
            (["pr ", "pull request", "tuzat", "patch", "bartaraf", "avto", "branch"], "self_heal"),
            (["supabase", "baza", "sql", "rls", "postgres", "jadval"], "supabase_db"),
            (["git", "deploy", "commit", "ci", "workflow", "rollback"], "git_cicd"),
            (["bot", "telegram", "aiogram"], "telegram_bot"),
            (["test", "qa", "pytest", "sintaksis"], "qa_tester"),
            (["frontend", "sayt", "ui", "dizayn", "html", "css", "mobil"], "frontend_ui"),
            (["backend", "api", "endpoint", "route"], "backend_api"),
            (["server", "ram", "cpu", "disk", "uptime", "monitor", "500"], "devops_monitor"),
            (["mijoz", "support", "faq", "savol"], "uzbek_support"),
            (["statistika", "savdo", "analitika", "chegirma", "foyda"], "analytics"),
            (["hujjat", "readme", "docs", "xotira", "eslatma"], "docs_memory"),
        ]
        for keywords, aid in routes:
            if any(k in t for k in keywords):
                return aid

        if self.llm.is_ready:
            valid = ", ".join(AGENTS.keys())
            pick = self.llm.ask(
                prompt=f"Foydalanuvchi buyrug'i: {user_text}\nFaqat bitta agent ID qaytar ({valid}):",
                system_instruction="Faqat agent_id so'zini qaytar.",
                temperature=0.0,
            )
            cleaned = re.sub(r"[^a-z_]", "", pick.lower())
            if cleaned in AGENTS:
                return cleaned
        return "orchestrator"

    def handle(self, user_text: str, repo_path: Optional[Path] = None) -> AgentResponse:
        target = repo_path or config.TEJAM_REPO_PATH
        agent_id = self.route_agent_id(user_text)
        spec = AGENTS[agent_id]
        log_audit(agent_id, "command_received", {"text": user_text})

        data: Dict[str, Any] = {}
        pending: Optional[PendingAction] = None

        if agent_id == "threat_auditor":
            data = run_threat_audit(target)
        elif agent_id == "blue_remediator":
            audit = run_threat_audit(target)
            plan = build_remediation_plan(audit)
            data = {"audit_summary": {"total_risks": audit["total_risks"], "high": audit["high_severity"]}, "remediation": plan}
            if plan.get("high_priority_count", 0) > 0 and config.REQUIRE_APPROVAL_FOR_RISKY:
                pr_plan = build_pr_plan(target, "blue-team-fixes", f"{plan['high_priority_count']} ta yuqori ustuvor himoya tuzatishi")
                pending = self.approvals.add(
                    agent_id="blue_remediator",
                    action_type="create_fix_branch",
                    title="Blue Team tuzatish branchini ochish",
                    description=f"{plan['high_priority_count']} ta yuqori ustuvor xavf uchun ai-fix branch ochiladi.",
                    payload={"repo_path": str(target), "topic": "blue-team-fixes"},
                    command_preview=pr_plan["commands"],
                )
        elif agent_id == "netsec":
            data = analyze_log_file(config.ACCESS_LOG_PATH)
            if data.get("ufw_rules") and config.REQUIRE_APPROVAL_FOR_RISKY:
                pending = self.approvals.add(
                    agent_id="netsec",
                    action_type="save_firewall_rules",
                    title="Shubhali IP bloklash qoidalarini saqlash",
                    description=f"{len(data.get('attack_ips', []))} ta hujumchi IP aniqlandi.",
                    payload={"rules": data["ufw_rules"]},
                    command_preview="\n".join(data["ufw_rules"]),
                )
        elif agent_id == "sec_audit":
            data = scan_repository(target)
            if data.get("high_severity", 0) > 0 and config.REQUIRE_APPROVAL_FOR_RISKY:
                plan = build_pr_plan(target, "security-audit-fixes", f"{data['high_severity']} ta jiddiy topilma")
                pending = self.approvals.add(
                    agent_id="self_heal",
                    action_type="create_fix_branch",
                    title="Xavfsizlik tuzatish branchini ochish",
                    description=f"{data['high_severity']} ta jiddiy xavfsizlik topilmasi bor.",
                    payload={"repo_path": str(target), "topic": "security-audit-fixes"},
                    command_preview=plan["commands"],
                )
        elif agent_id == "self_heal":
            plan = build_pr_plan(target, "auto-fix", user_text)
            data = plan
            if config.REQUIRE_APPROVAL_FOR_RISKY:
                pending = self.approvals.add(
                    agent_id="self_heal",
                    action_type="create_fix_branch",
                    title="GitHub PR uchun xavfsiz branch ochish",
                    description="main branchga tegmasdan ai-fix branch ochiladi.",
                    payload={"repo_path": str(target), "topic": "auto-fix"},
                    command_preview=plan["commands"],
                )
        elif agent_id == "code_updater":
            data = check_dependencies(target)
        elif agent_id == "git_cicd":
            data = inspect_git_cicd(target)
            if data.get("needs_ci_workflow") and config.REQUIRE_APPROVAL_FOR_RISKY:
                pending = self.approvals.add(
                    agent_id="git_cicd",
                    action_type="create_ci_workflow",
                    title="GitHub Actions CI faylini yaratish",
                    description=".github/workflows/tejam_ci.yml qo'shishga ruxsat bering.",
                    payload={"repo_path": str(target)},
                    command_preview="Create .github/workflows/tejam_ci.yml",
                )
        elif agent_id == "backend_api":
            data = inspect_backend_api(target)
        elif agent_id == "frontend_ui":
            data = inspect_frontend_ui(target)
        elif agent_id == "supabase_db":
            data = audit_supabase_sql(target)
            if data.get("suggested_rls_sql") and config.REQUIRE_APPROVAL_FOR_RISKY:
                pending = self.approvals.add(
                    agent_id="supabase_db",
                    action_type="supabase_rls_plan",
                    title="Supabase RLS migratsiya faylini tayyorlash",
                    description="RLS yoqilmagan jadvallar topildi.",
                    payload={"sql": data["suggested_rls_sql"]},
                    command_preview=data["suggested_rls_sql"],
                )
        elif agent_id == "devops_monitor":
            data = check_system_health(config.ACCESS_LOG_PATH)
        elif agent_id == "qa_tester":
            data = run_qa_checks(target)
        elif agent_id == "telegram_bot":
            data = audit_telegram_bot(target)
        elif agent_id == "uzbek_support":
            data = {"faq_matches": search_faq(user_text)}
        elif agent_id == "analytics":
            data = analyze_sales_json(config.BASE_DIR / "samples" / "sample_sales.json")
        elif agent_id == "docs_memory":
            if "eslab qol" in user_text.lower() or "saqla" in user_text.lower():
                data = save_note("user_note", user_text)
            else:
                data = summarize_repo_structure(target)
        else:
            data = {"agents_available": len(AGENTS)}

        if self.llm.is_ready:
            prompt = f"Buyruq: {user_text}\n\nTool natijasi (JSON):\n{json.dumps(data, ensure_ascii=False)[:4000]}"
            reply = self.llm.ask(prompt=prompt, system_instruction=spec.system_prompt)
        else:
            reply = (
                f"Agent: {spec.name}\n"
                f"Natija (lokal tool):\n{json.dumps(data, ensure_ascii=False, indent=2)[:2000]}"
            )

        log_audit(agent_id, "command_replied", {"has_pending": pending is not None})
        return AgentResponse(agent_id=agent_id, agent_name=spec.name, text=reply, tool_data=data, pending_action=pending)

    def resolve_approval(self, action_id: str, approve: bool) -> Dict[str, Any]:
        action = self.approvals.get(action_id)
        if not action or action.status != "pending":
            return {"ok": False, "message": "Bu so'rov topilmadi yoki allaqachon ko'rib chiqilgan."}
        if not approve:
            self.approvals.set_status(action_id, "rejected")
            log_audit(action.agent_id, "rejected", {"action_id": action_id, "title": action.title})
            return {"ok": True, "message": f"Rad etildi: {action.title}"}

        self.approvals.set_status(action_id, "approved")
        result = execute_approved_action(action)
        log_audit(action.agent_id, "approved", {"action_id": action_id, "result": result})
        return result
