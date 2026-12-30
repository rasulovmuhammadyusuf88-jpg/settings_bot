from __future__ import annotations

import json
from typing import Any, Dict, List

import config


def search_faq(query: str) -> List[Dict[str, str]]:
    if not config.FAQ_PATH.exists():
        return []
    items = json.loads(config.FAQ_PATH.read_text(encoding="utf-8"))
    words = {w for w in query.lower().split() if len(w) > 2}
    scored = []
    for item in items:
        hay = (item.get("q", "") + " " + item.get("a", "")).lower()
        score = sum(1 for w in words if w in hay)
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:3]]
