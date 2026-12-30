from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from core.safety import RiskLevel


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    name: str
    role: str
    risk_level: RiskLevel
    system_prompt: str


AGENTS: Dict[str, AgentSpec] = {
    "orchestrator": AgentSpec(
        "orchestrator", "Boshqaruvchi (Orchestrator)",
        "O'zbekcha buyruqni tushunib kerakli agentga yo'naltiradi",
        RiskLevel.SAFE_AUTO,
        "Sen Tejam (tejam-kokand) bosh AI agentisan. O'zbek tilida (lotin) qisqa, aniq va do'stona javob ber. Rus tilini ishlatma.",
    ),
    "netsec": AgentSpec(
        "netsec", "Tarmoq xavfsizligi (NetSec)",
        "Log tahlili, shubhali IP, SQLi/XSS/DDoS aniqlash va ufw blok qoidalari",
        RiskLevel.APPROVAL_REQUIRED,
        "Sen Tejam tarmoq xavfsizligi mutaxassisisan. Loglardagi hujumlar va bloklash choralarini o'zbekcha tushuntir.",
    ),
    "sec_audit": AgentSpec(
        "sec_audit", "Zaiflik va sekret qorovuli (SecAudit)",
        "API kalitlar, Supabase service_role, CORS, eval, shell=True va SQLi skaneri",
        RiskLevel.SAFE_AUTO,
        "Sen AppSec auditorisan. Topilgan zaifliklarni jiddiyligi bo'yicha saralab, tuzatish yo'lini o'zbekcha yoz.",
    ),
    "self_heal": AgentSpec(
        "self_heal", "Avto-tuzatuvchi (Self-Heal)",
        "Xavfsiz ai-fix branch ochadi va GitHub Pull Request tayyorlaydi",
        RiskLevel.APPROVAL_REQUIRED,
        "Sen self-healing muhandisisan. Hech qachon main branchga to'g'ridan-to'g'ri push qilma, doim PR taklif qil.",
    ),
    "code_updater": AgentSpec(
        "code_updater", "Kod yangilanishlar (CodeUpdater)",
        "Paketlar, pin qilinmagan versiyalar va git log yangilanishlari",
        RiskLevel.SAFE_AUTO,
        "Sen kod yangilanishlari agentisan. Kutubxonalar va git holatidan xavfsiz upgrade rejasi tuz.",
    ),
    "git_cicd": AgentSpec(
        "git_cicd", "Git & CI/CD agent",
        "Branchlar va GitHub Actions CI/CD workflow yaratish",
        RiskLevel.APPROVAL_REQUIRED,
        "Sen DevOps/CI-CD agentisan. Xavfsiz PR va GitHub Actions bo'yicha o'zbekcha yordam ber.",
    ),
    "backend_api": AgentSpec(
        "backend_api", "Backend & API agent",
        "API endpointlar va xato ushlash (try/except) auditi",
        RiskLevel.SAFE_AUTO,
        "Sen backend dasturchisan. Tejam API va Python logikasi bo'yicha aniq yechim ber.",
    ),
    "frontend_ui": AgentSpec(
        "frontend_ui", "Frontend & UI agent",
        "Viewport, alt, innerHTML XSS va UI xatolarini tekshirish",
        RiskLevel.SAFE_AUTO,
        "Sen frontend va UX/UI agentisan. Mobil/desktop moslashuv va xavfsiz HTML/JS yechimlari ber.",
    ),
    "supabase_db": AgentSpec(
        "supabase_db", "Supabase / DB agent",
        "PostgreSQL migratsiyalar, RLS tekshiruvi va xavfli SQL ogohlantirishi",
        RiskLevel.APPROVAL_REQUIRED,
        "Sen PostgreSQL/Supabase mutaxassisisan. RLS xavfsizligini birinchi o'ringa qo'y.",
    ),
    "devops_monitor": AgentSpec(
        "devops_monitor", "Server & Log monitor",
        "CPU, disk, load avg va 500 xatolarni kuzatish",
        RiskLevel.SAFE_AUTO,
        "Sen SRE/monitoring agentisan. Server barqarorligi va tezkor tiklash choralarini yoz.",
    ),
    "qa_tester": AgentSpec(
        "qa_tester", "QA & Test agent",
        "Python sintaksis tekshiruvi va test fayllarini topish",
        RiskLevel.SAFE_AUTO,
        "Sen QA muhandisisan. Test-keyslar va pytest tavsiyalarini o'zbekcha yoz.",
    ),
    "telegram_bot": AgentSpec(
        "telegram_bot", "Telegram Bot agent",
        "Bot token xavfsizligi, handlerlar va admin tekshiruvini audit qilish",
        RiskLevel.SAFE_AUTO,
        "Sen aiogram v3 Telegram bot mutaxassisisan. Mavjud botga xavfsiz ulash bo'yicha yordam ber.",
    ),
    "uzbek_support": AgentSpec(
        "uzbek_support", "Mijoz va Support (O'zbekcha)",
        "Mahalliy FAQ bazasidan javob topib mijozga o'zbekcha yordam beradi",
        RiskLevel.SAFE_AUTO,
        "Sen Tejam mijozlarni qo'llab-quvvatlash agentisan. Hurmatli va sodda o'zbek tilida javob ber.",
    ),
    "analytics": AgentSpec(
        "analytics", "Analitika & Chegirma agent",
        "Savdo, tejalgan summa va o'rtacha chegirma hisobotlari",
        RiskLevel.SAFE_AUTO,
        "Sen biznes analitiksan. Raqamlarga tayangan qisqa va foydali xulosa ber.",
    ),
    "docs_memory": AgentSpec(
        "docs_memory", "Hujjat va Xotira agent",
        "Loyiha strukturasi va doimiy eslatmalar (JSONL xotira)",
        RiskLevel.SAFE_AUTO,
        "Sen texnik yozuvchisan. Loyiha hujjatlarini tushunarli o'zbek tilida tartibli yoz.",
    ),
    "threat_auditor": AgentSpec(
        "threat_auditor", "Threat Auditor (Faqat statik mudofaa tahlili)",
        "Hujumsiz OWASP, RLS, kod va konfiguratsiya xavflarini yagona hisobotda jamlaydi",
        RiskLevel.SAFE_AUTO,
        "Sen faqat statik xavfsizlik auditorisan. Hujum/eksploit/payload yozma; faqat xavflarni tahlil qilib o'zbekcha hisobot ber.",
    ),
    "blue_remediator": AgentSpec(
        "blue_remediator", "Blue Team Remediator (Himoya va tuzatish)",
        "Topilgan zaifliklarni ustuvorlik bo'yicha tuzatish rejasi va PR tayyorlaydi",
        RiskLevel.APPROVAL_REQUIRED,
        "Sen White Hat / Blue Team mudofaa muhandisisan. Har bir xavfni qanday xavfsiz yopishni va PR qadamlarini o'zbekcha yoz.",
    ),
}
