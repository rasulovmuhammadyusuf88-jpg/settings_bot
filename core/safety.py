from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import config


class RiskLevel(str, Enum):
    SAFE_AUTO = "safe_auto"
    APPROVAL_REQUIRED = "requires_approval"


@dataclass
class PendingAction:
    action_id: str
    agent_id: str
    action_type: str
    title: str
    description: str
    payload: Dict[str, Any]
    command_preview: str
    status: str
    created_at: str


def log_audit(agent_id: str, event: str, details: Dict[str, Any]) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id,
        "event": event,
        "details": details,
    }
    with config.AUDIT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


class ApprovalStore:
    """SQLite asosidagi doimiy tasdiqlash navbati (bot qayta ishga tushsa ham saqlanadi)."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or config.DB_PATH
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS approvals (
                    action_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    command_preview TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def add(
        self,
        agent_id: str,
        action_type: str,
        title: str,
        description: str,
        payload: Dict[str, Any],
        command_preview: str,
    ) -> PendingAction:
        action = PendingAction(
            action_id=uuid.uuid4().hex[:8],
            agent_id=agent_id,
            action_type=action_type,
            title=title,
            description=description,
            payload=payload,
            command_preview=command_preview,
            status="pending",
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO approvals (
                    action_id, agent_id, action_type, title, description,
                    payload_json, command_preview, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    action.action_id,
                    action.agent_id,
                    action.action_type,
                    action.title,
                    action.description,
                    json.dumps(action.payload, ensure_ascii=False),
                    action.command_preview,
                    action.status,
                    action.created_at,
                ),
            )
            conn.commit()
        log_audit(agent_id, "approval_requested", asdict(action))
        return action

    def get(self, action_id: str) -> Optional[PendingAction]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM approvals WHERE action_id = ?", (action_id,)
            ).fetchone()
        return self._row_to_action(row) if row else None

    def list_pending(self) -> List[PendingAction]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM approvals WHERE status = 'pending' ORDER BY created_at DESC"
            ).fetchall()
        return [self._row_to_action(r) for r in rows]

    def set_status(self, action_id: str, status: str) -> Optional[PendingAction]:
        with self._connect() as conn:
            conn.execute(
                "UPDATE approvals SET status = ? WHERE action_id = ?", (status, action_id)
            )
            conn.commit()
        return self.get(action_id)

    @staticmethod
    def _row_to_action(row: sqlite3.Row) -> PendingAction:
        return PendingAction(
            action_id=row["action_id"],
            agent_id=row["agent_id"],
            action_type=row["action_type"],
            title=row["title"],
            description=row["description"],
            payload=json.loads(row["payload_json"]),
            command_preview=row["command_preview"],
            status=row["status"],
            created_at=row["created_at"],
        )
