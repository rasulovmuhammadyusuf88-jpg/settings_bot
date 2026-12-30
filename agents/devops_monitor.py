from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict


def check_system_health(log_path: Path | None = None) -> Dict[str, Any]:
    total, used, free = shutil.disk_usage(Path.cwd())
    disk_pct = round((used / total) * 100, 1) if total else 0.0
    error_500_count = 0
    if log_path and log_path.exists():
        text = log_path.read_text(encoding="utf-8", errors="ignore")
        error_500_count = sum(1 for line in text.splitlines() if " 500 " in line or "ERROR" in line)

    load_avg = None
    if hasattr(os, "getloadavg"):
        try:
            load_avg = [round(x, 2) for x in os.getloadavg()]
        except OSError:
            load_avg = None

    return {
        "cpu_count": os.cpu_count() or 1,
        "disk_used_percent": disk_pct,
        "disk_free_gb": round(free / (1024 ** 3), 2),
        "load_avg": load_avg,
        "log_errors_500": error_500_count,
        "status": "warning" if disk_pct > 85 or error_500_count > 10 else "healthy",
    }
