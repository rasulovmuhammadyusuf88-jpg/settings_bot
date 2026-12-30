from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


def analyze_sales_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"error": f"Statistika fayli topilmadi: {path}"}
    rows: List[Dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    if not rows:
        return {"total_orders": 0}

    total_revenue = sum(float(r.get("final_price", 0)) for r in rows)
    total_saved = sum(float(r.get("original_price", 0)) - float(r.get("final_price", 0)) for r in rows)
    avg_discount = round(
        sum(float(r.get("discount_pct", 0)) for r in rows) / len(rows), 1
    )
    top_item = max(rows, key=lambda r: float(r.get("orders", 0)))
    return {
        "total_records": len(rows),
        "total_revenue": round(total_revenue, 2),
        "total_customer_savings": round(total_saved, 2),
        "avg_discount_percent": avg_discount,
        "top_item": top_item.get("item", "unknown"),
    }
