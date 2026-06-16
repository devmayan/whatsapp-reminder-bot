import logging

from core import database
from core.config import ALLOWED_PHONES, MAX_PENDING_REMINDERS
from core.parser import HELP_TEXT, ParseError, format_due_at, parse_remind
from core.whatsapp import send_text

logger = logging.getLogger(__name__)


def is_phone_allowed(phone: str) -> bool:
    if not ALLOWED_PHONES:
        return True
    return phone in ALLOWED_PHONES


async def handle_command(phone: str, text: str) -> None:
    text = text.strip()

    if not is_phone_allowed(phone):
        await send_text(
            phone,
            "Sorry, you are not authorized to use this bot.",
        )
        return

    if text in ("/help", "help"):
        await send_text(phone, HELP_TEXT)
        return

    if text == "/list":
        await _handle_list(phone)
        return

    if text.startswith("/cancel"):
        await _handle_cancel(phone, text)
        return

    if text.startswith("/remind"):
        await _handle_remind(phone, text)
        return

    await send_text(
        phone,
        "Unknown command. Send /help to see available commands.",
    )


async def _handle_list(phone: str) -> None:
    reminders = database.get_pending_by_phone(phone)
    if not reminders:
        await send_text(phone, "You have no pending reminders.")
        return

    lines = ["Your pending reminders:"]
    for row in reminders:
        due = format_due_at(row["due_at"])
        lines.append(f"#{row['id']} — {due}: {row['message']}")
    await send_text(phone, "\n".join(lines))


async def _handle_cancel(phone: str, text: str) -> None:
    parts = text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await send_text(phone, "Usage: /cancel <id>\nUse /list to see reminder ids.")
        return

    reminder_id = int(parts[1].strip())
    if database.cancel_reminder(phone, reminder_id):
        await send_text(phone, f"Reminder #{reminder_id} cancelled.")
    else:
        await send_text(phone, f"Reminder #{reminder_id} not found.")


async def _handle_remind(phone: str, text: str) -> None:
    args = text[len("/remind") :].strip()
    result = parse_remind(args)

    if isinstance(result, ParseError):
        await send_text(phone, result.error)
        return

    pending_count = database.count_pending_by_phone(phone)
    if pending_count >= MAX_PENDING_REMINDERS:
        await send_text(
            phone,
            f"You already have {MAX_PENDING_REMINDERS} pending reminders. "
            "Cancel some with /cancel before adding more.",
        )
        return

    reminder_id = database.create_reminder(phone, result.message, result.due_at)
    due_str = format_due_at(result.due_at.isoformat())
    await send_text(
        phone,
        f"Reminder #{reminder_id} set for {due_str}:\n{result.message}",
    )
    logger.info("Created reminder %s for %s at %s", reminder_id, phone, due_str)
