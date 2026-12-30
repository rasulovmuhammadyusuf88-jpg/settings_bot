from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

ATTACK_PATTERNS = {
    "sql_injection": re.compile(r"(union\s+select|or\s+1=1|drop\s+table|information_schema)", re.I),
    "xss": re.compile(r"(<script|javascript:|onerror=|onload=)", re.I),
    "path_traversal": re.compile(r"(\.\./|%2e%2e|/etc/passwd|\.env)", re.I),
    "scanner_probe": re.compile(r"(wp-admin|wp-login|phpmyadmin|\.git/config)", re.I),
    "auth_bruteforce": re.compile(r"(POST\s+/.*(login|auth|token).*(401|403))", re.I),
}


def analyze_log_text(log_text: str, spike_threshold: int = 10) -> Dict[str, Any]:
    lines = [line.strip() for line in log_text.splitlines() if line.strip()]
    ip_counts: Counter[str] = Counter()
    attack_counts: Counter[str] = Counter()
    findings: List[Dict[str, str]] = []

    for line in lines:
        ip_match = IP_RE.search(line)
        ip = ip_match.group(0) if ip_match else "unknown"
        if ip != "unknown":
            ip_counts[ip] += 1

        for attack_name, pattern in ATTACK_PATTERNS.items():
            if pattern.search(line):
                attack_counts[attack_name] += 1
                findings.append({"type": attack_name, "ip": ip, "sample": line[:180]})

    suspicious_ips = [
        {"ip": ip, "requests": count}
        for ip, count in ip_counts.most_common(10)
        if count >= spike_threshold
    ]
    attack_ips = sorted({item["ip"] for item in findings if item["ip"] != "unknown"})
    ufw_rules = [f"sudo ufw deny from {ip} to any" for ip in attack_ips[:15]]
    fail2ban_hint = (
        "Nginx loglarida hujum ko'paysa, fail2ban 'nginx-botsearch' va rate-limit "
        "(limit_req_zone) qoidalarini yoqing."
    )

    return {
        "total_lines": len(lines),
        "attack_summary": dict(attack_counts),
        "suspicious_ips": suspicious_ips,
        "attack_ips": attack_ips,
        "ufw_rules": ufw_rules,
        "fail2ban_hint": fail2ban_hint,
        "findings": findings[:30],
    }


def analyze_log_file(path: Path, spike_threshold: int = 10) -> Dict[str, Any]:
    if not path.exists():
        return {"error": f"Log fayli topilmadi: {path}"}
    return analyze_log_text(path.read_text(encoding="utf-8", errors="ignore"), spike_threshold)
