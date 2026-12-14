"""Local pseudonymous usage logging; never store prompts or direct identifiers."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import ROOT

LOG_PATH = ROOT / "logs" / "usage.sqlite3"


def log_usage(
    visitor_id: str,
    event: str,
    namespace: str = "",
    intent: str = "",
    outcome: str = "",
    log_path: Path = LOG_PATH,
) -> None:
    """Append consented operational metadata without text or similarity scores."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(log_path, timeout=10)
    try:
        with connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS usage_events (
                    id INTEGER PRIMARY KEY,
                    happened_at_utc TEXT NOT NULL,
                    visitor_id TEXT NOT NULL,
                    event TEXT NOT NULL,
                    namespace TEXT NOT NULL,
                    intent TEXT NOT NULL,
                    outcome TEXT NOT NULL
                )"""
            )
            connection.execute(
                """INSERT INTO usage_events
                (happened_at_utc,visitor_id,event,namespace,intent,outcome)
                VALUES(?,?,?,?,?,?)""",
                (
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    visitor_id,
                    event,
                    namespace,
                    intent,
                    outcome,
                ),
            )
    finally:
        connection.close()
