from __future__ import annotations

from typing import Any, Dict, List

REMEDIATION_GUIDE = {
    "hardcoded_api_key": "Kalitni koddan olib tashlang, .env ga ko'chiring va eski kalitni provider panelida bekor qiling.",
    "supabase_service_key": "Supabase service_role kalitini faqat backend serverda saqlang, frontendga hech qachon qo'ymang.",
    "unsafe_shell_true": "subprocess chaqiruvlarida shell=False va ro'yxat (list) argumentlardan foydalaning.",
    "unsafe_eval_exec": "eval/exec o'rniga xavfsiz parser (masalan, json.loads yoki ast.literal_eval) ishlating.",
    "raw_sql_fstring": "SQL so'rovlarida f-string o'rniga parametrli so'rovlar (prepared statements) ishlating.",
    "cors_wildcard": "CORS allow_origins ni '*' o'rniga faqat Tejam domenlari ro'yxatiga cheklang.",
    "hardcoded_password": "Parol va sekretlarni koddan chiqarib environment variable orqali o'qing.",
    "env_file_present": ".gitignore fayliga .env qo'shilganini va Git tarixiga kirmaganini tekshiring.",
    "missing_rls": "Jadvalda ALTER TABLE ... ENABLE ROW LEVEL SECURITY yoqing va minimal ruxsatli policy yozing.",
    "innerHTML_xss_risk": "innerHTML o'rniga textContent ishlating yoki chiqishni sanitizatsiya qiling.",
    "missing_viewport_meta": "HTML <head> qismiga responsive viewport meta tegini qo'shing.",
    "exposed_telegram_token": "BotFather orqali tokenni yangilang (Revoke) va faqat .env dan o'qing.",
    "debug_mode_true": "Production muhitida DEBUG=False qilib qo'ying.",
}


def build_remediation_plan(audit_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Threat Auditor topgan xavflarni himoya choralari va PR rejasiga aylantiradi.
    """
    risks = audit_result.get("risks", [])
    actions: List[Dict[str, str]] = []
    seen = set()

    for risk in risks:
        issue = risk.get("issue", "")
        key = (issue, risk.get("location", ""))
        if key in seen:
            continue
        seen.add(key)
        actions.append(
            {
                "priority": risk.get("severity", "medium"),
                "location": risk.get("location", "unknown"),
                "issue": issue,
                "recommended_fix": REMEDIATION_GUIDE.get(
                    issue, "Xavfsizlik standartlari (OWASP) bo'yicha qo'lda ko'rib chiqing va test yozing."
                ),
            }
        )

    order = {"high": 0, "medium": 1, "low": 2}
    actions.sort(key=lambda x: order.get(x["priority"], 3))

    return {
        "total_actions": len(actions),
        "high_priority_count": sum(1 for a in actions if a["priority"] == "high"),
        "remediation_steps": actions[:40],
    }
