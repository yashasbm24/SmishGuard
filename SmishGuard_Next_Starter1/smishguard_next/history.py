"""Local message history. Sender identifiers are grouping keys, not authentication.

History never establishes subscription or sender authenticity. A relationship is
recorded only when the user explicitly supplies it. Database files contain private
message text and should stay on the user's machine.
"""
from __future__ import annotations

import json
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

RELATIONSHIPS = {"recognized", "subscribed", "unknown"}
MAX_TEXT = 20000


def normalize_sender(sender: str) -> str:
    """Normalize conservatively: preserve phone country prefix and sender codes."""
    if not isinstance(sender, str) or not sender.strip() or len(sender) > 200:
        raise ValueError("Sender must contain 1 to 200 characters")
    value = sender.strip()
    if re.fullmatch(r"\+?[\d ()\-.]+", value) and sum(c.isdigit() for c in value) >= 3:
        return ("+" if value.startswith("+") else "") + "".join(c for c in value if c.isdigit())
    # Domains are case-insensitive. Keep an email's local part intact; these keys
    # do not claim that two distinct mailboxes belong to the same person.
    if "@" in value:
        local, domain = value.rsplit("@", 1)
        return local + "@" + domain.lower()
    return value


def normalize_timestamp(value: str | datetime | None = None) -> str:
    if value is None:
        result = datetime.now(timezone.utc)
    elif isinstance(value, datetime):
        result = value
    elif isinstance(value, str):
        try:
            result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("Use an ISO 8601 timestamp with a timezone") from exc
    else:
        raise ValueError("Use an ISO 8601 timestamp with a timezone")
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone")
    return result.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _bounded_limit(value: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise ValueError(f"Limit must be between 1 and {maximum}")
    return value


def _optional_text(value, name, maximum=200):
    if value is not None and (not isinstance(value, str) or len(value) > maximum):
        raise ValueError(f"{name} must be text up to {maximum} characters")
    return value


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self.initialize()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 15000")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, self._connection() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,
                    sender_normalized TEXT NOT NULL,
                    text TEXT NOT NULL,
                    received_at TEXT NOT NULL,
                    claimed_brand TEXT,
                    category TEXT,
                    assessment TEXT,
                    analysis_json TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS messages_sender_time
                    ON messages(sender_normalized, received_at, id);
                CREATE TABLE IF NOT EXISTS relationships (
                    sender_normalized TEXT PRIMARY KEY,
                    relationship TEXT NOT NULL CHECK(relationship IN ('recognized','subscribed','unknown')),
                    updated_at TEXT NOT NULL
                );
            """)

    @staticmethod
    def _row(row):
        result = dict(row)
        raw = result.pop("analysis_json", None)
        result["analysis"] = json.loads(raw) if raw else None
        return result

    def add_message(self, sender, text, received_at=None, claimed_brand=None,
                    category=None, assessment=None, analysis=None) -> int:
        key = normalize_sender(sender)
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
            raise ValueError("Message must contain 1 to 20,000 characters")
        timestamp = normalize_timestamp(received_at)
        for name, value in [("Claimed brand", claimed_brand), ("Category", category), ("Assessment", assessment)]:
            _optional_text(value, name)
        payload = json.dumps(analysis, ensure_ascii=False, allow_nan=False) if analysis is not None else None
        if payload and len(payload) > 2_000_000:
            raise ValueError("Analysis exceeds local storage limit")
        with self._lock, self._connection() as connection:
            cursor = connection.execute(
                "INSERT INTO messages(sender,sender_normalized,text,received_at,claimed_brand,category,assessment,analysis_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (sender.strip(), key, text, timestamp, claimed_brand, category, assessment, payload, normalize_timestamp()))
            return cursor.lastrowid

    def history(self, sender, before=None, limit=30):
        key = normalize_sender(sender)
        _bounded_limit(limit, 1000)
        # Default to now: future-dated imported messages must never become prior
        # context for a message being analyzed now.
        cutoff = normalize_timestamp(before)
        with self._lock, self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM messages WHERE sender_normalized=? AND received_at<? ORDER BY received_at DESC,id DESC LIMIT ?",
                (key, cutoff, limit)).fetchall()
        return [self._row(row) for row in reversed(rows)]

    def list_messages(self, limit=100):
        _bounded_limit(limit, 1000)
        with self._lock, self._connection() as connection:
            rows = connection.execute("SELECT * FROM messages ORDER BY received_at DESC,id DESC LIMIT ?", (limit,)).fetchall()
        return [self._row(row) for row in rows]

    def set_relationship(self, sender, relationship):
        key = normalize_sender(sender)
        if relationship not in RELATIONSHIPS:
            raise ValueError("Relationship must be recognized, subscribed, or unknown")
        with self._lock, self._connection() as connection:
            connection.execute(
                "INSERT INTO relationships(sender_normalized,relationship,updated_at) VALUES(?,?,?) ON CONFLICT(sender_normalized) DO UPDATE SET relationship=excluded.relationship,updated_at=excluded.updated_at",
                (key, relationship, normalize_timestamp()))

    def get_relationship(self, sender):
        key = normalize_sender(sender)
        with self._lock, self._connection() as connection:
            row = connection.execute("SELECT relationship FROM relationships WHERE sender_normalized=?", (key,)).fetchone()
        return row["relationship"] if row else "unknown"

    def save_analysis(self, message_id, analysis):
        if not isinstance(analysis, dict):
            raise ValueError("Analysis must be a dictionary")
        payload = json.dumps(analysis, ensure_ascii=False, allow_nan=False)
        if len(payload) > 2_000_000:
            raise ValueError("Analysis exceeds local storage limit")
        assessment = analysis.get("assessment", {})
        category = assessment.get("category") if isinstance(assessment, dict) else None
        risk = assessment.get("risk") if isinstance(assessment, dict) else None
        with self._lock, self._connection() as connection:
            cursor = connection.execute(
                "UPDATE messages SET analysis_json=?,category=COALESCE(?,category),assessment=COALESCE(?,assessment) WHERE id=?",
                (payload, category, risk, message_id))
            if cursor.rowcount != 1:
                raise ValueError("Message was not found")

    def delete_all(self):
        with self._lock, self._connection() as connection:
            connection.execute("DELETE FROM messages")
            connection.execute("DELETE FROM relationships")

    def counts(self):
        with self._lock, self._connection() as connection:
            row = connection.execute("SELECT COUNT(*) messages,COUNT(DISTINCT sender_normalized) senders FROM messages").fetchone()
        return dict(row)
