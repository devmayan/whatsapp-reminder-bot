import os
import sqlite3
from datetime import datetime
from typing import Optional

import pytz

from core.config import TIMEZONE

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reminders.db")

_tz = pytz.timezone(TIMEZONE)


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT NOT NULL,
            message TEXT NOT NULL,
            due_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_reminders_phone_status ON reminders(phone, status)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(status, due_at)"
    )
    conn.commit()
    conn.close()


def _now_iso() -> str:
    return datetime.now(_tz).isoformat()


def create_reminder(phone: str, message: str, due_at: datetime) -> int:
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO reminders (phone, message, due_at, status, created_at)
        VALUES (?, ?, ?, 'pending', ?)
        """,
        (phone, message, due_at.isoformat(), _now_iso()),
    )
    reminder_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return reminder_id


def count_pending_by_phone(phone: str) -> int:
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM reminders WHERE phone = ? AND status = 'pending'",
        (phone,),
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_pending_by_phone(phone: str) -> list[sqlite3.Row]:
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, message, due_at
        FROM reminders
        WHERE phone = ? AND status = 'pending'
        ORDER BY due_at ASC
        """,
        (phone,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def cancel_reminder(phone: str, reminder_id: int) -> bool:
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE reminders
        SET status = 'cancelled'
        WHERE id = ? AND phone = ? AND status = 'pending'
        """,
        (reminder_id, phone),
    )
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def get_due_reminders() -> list[sqlite3.Row]:
    now = _now_iso()
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, phone, message, due_at
        FROM reminders
        WHERE status = 'pending' AND due_at <= ?
        ORDER BY due_at ASC
        """,
        (now,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def mark_sent(reminder_id: int) -> None:
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE reminders SET status = 'sent' WHERE id = ?",
        (reminder_id,),
    )
    conn.commit()
    conn.close()
