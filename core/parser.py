import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import pytz

from core.config import TIMEZONE

_tz = pytz.timezone(TIMEZONE)

RELATIVE_PATTERN = re.compile(r"^(\d+)(m|h|d|w)$", re.IGNORECASE)
ABSOLUTE_PATTERN = re.compile(r"^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})$")


@dataclass
class ParsedRemind:
    due_at: datetime
    message: str


@dataclass
class ParseError:
    error: str


def _parse_relative(when: str) -> Optional[datetime]:
    match = RELATIVE_PATTERN.match(when)
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2).lower()
    deltas = {
        "m": timedelta(minutes=amount),
        "h": timedelta(hours=amount),
        "d": timedelta(days=amount),
        "w": timedelta(weeks=amount),
    }
    return datetime.now(_tz) + deltas[unit]


def _parse_absolute(when: str) -> Optional[datetime]:
    match = ABSOLUTE_PATTERN.match(when)
    if not match:
        return None

    date_part, time_part = match.group(1), match.group(2)
    naive = datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M")
    return _tz.localize(naive)


ABSOLUTE_WITH_MESSAGE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+(.+)$"
)


def parse_remind(args: str) -> ParsedRemind | ParseError:
    args = args.strip()
    if not args:
        return ParseError(
            "Usage: /remind <when> <text>\n"
            "Examples:\n"
            "  /remind 2h buy milk\n"
            "  /remind 2026-06-18 09:00 call dentist"
        )

    when: str
    message: str

    absolute_match = ABSOLUTE_WITH_MESSAGE.match(args)
    if absolute_match:
        when = f"{absolute_match.group(1)} {absolute_match.group(2)}"
        message = absolute_match.group(3).strip()
    else:
        parts = args.split(maxsplit=1)
        if len(parts) < 2:
            return ParseError(
                "Reminder text is required.\n"
                "Example: /remind 30m take a break"
            )
        when, message = parts[0], parts[1].strip()

    if not message:
        return ParseError("Reminder text cannot be empty.")

    due_at = _parse_relative(when)
    if due_at is None:
        due_at = _parse_absolute(when)

    if due_at is None:
        return ParseError(
            "Invalid time format.\n"
            "Use relative: 30m, 2h, 1d, 2w\n"
            "Or absolute: YYYY-MM-DD HH:MM"
        )

    if due_at <= datetime.now(_tz):
        return ParseError("Reminder time must be in the future.")

    return ParsedRemind(due_at=due_at, message=message)


def format_due_at(iso_str: str) -> str:
    dt = datetime.fromisoformat(iso_str)
    if dt.tzinfo is None:
        dt = _tz.localize(dt)
    return dt.astimezone(_tz).strftime("%Y-%m-%d %H:%M")


HELP_TEXT = """WhatsApp Reminder Bot

Commands:
/help — show this message
/remind <when> <text> — schedule a reminder
/list — show your pending reminders
/cancel <id> — cancel a reminder by id

Time formats:
  Relative: 30m, 2h, 1d, 2w
  Absolute: YYYY-MM-DD HH:MM (Europe/Istanbul)

Examples:
  /remind 2h buy milk
  /remind 2026-06-18 09:00 call dentist"""
