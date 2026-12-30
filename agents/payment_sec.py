"""Tejam AI — Karta to'lovlari xavfsizligi auditi (faqat himoya tekshiruvi)."""
from __future__ import annotations

import hashlib
import hmac
import pathlib
import re
from typing import Dict, List

RISKY_PATTERNS = [
    (r"(?i)(card_number|pan|cvv|cvc|pin_code)\s*[:=]", "Karta raqami/CVV/PIN saqlanishi mumkin"),
    (r"(?i)service_role", "Supabase service_role kaliti frontendda yoki ochiq faylda ishlatilmasligi kerak"),
    (r"(?i)(payme|click|uzum).*(secret|key)\s*=\s*['\"][^'\"]{6,}", "To'lov kaliti kod ichida ochiq yozilgan (.env ga ko'chiring)"),
    (r"(?i)verify\s*=\s*False", "SSL sertifikat tekshiruvi o'chirilgan"),
]


def verify_webhook_signature(raw_body: bytes, signature_header: str, secret: str) -> bool:
    """Webhook HMAC-SHA256 imzosini xavfsiz taqqoslash bilan tekshiradi."""
    if not raw_body or not signature_header or not secret:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip().lower())


def audit_project_payments(project_root: str = ".") -> Dict[str, object]:
    """Loyihadagi Python/JS/HTML fayllarni karta xavfsizligi bo'yicha statik skanerlaydi."""
    root = pathlib.Path(project_root)
    findings: List[str] = []
    scanned = 0
    exts = {".py", ".js", ".ts", ".html", ".json"}
    skip_dirs = {".git", ".venv", "venv", "node_modules", "__pycache__", "logs"}

    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in exts:
            continue
        if any(part in skip_dirs for part in p.parts):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        scanned += 1
        rel = str(p.relative_to(root))
        for pattern, message in RISKY_PATTERNS:
            if re.search(pattern, text):
                findings.append(f"[{rel}] {message}")

    checklist = [
        "Karta raqami (PAN), CVV va PIN bazada saqlanmaydi",
        "To'lovlar faqat litsenziyalangan shlyuz (Payme / Click / Uzum) orqali",
        "Webhook HMAC-SHA256 imzo va idempotency key tekshiriladi",
        "Summa faqat backendda (DB) qayta hisoblanadi",
        "Supabase RLS yoqilgan, service_role faqat serverda",
    ]
    return {
        "agent": "payment_sec",
        "scanned_files": scanned,
        "risk_count": len(findings),
        "findings": findings[:25],
        "checklist": checklist,
        "summary": (
            f"PayGuard: {scanned} ta fayl tekshirildi. "
            + ("Xavfli izlar topilmadi." if not findings else f"{len(findings)} ta ogohlantirish topildi.")
        ),
    }
