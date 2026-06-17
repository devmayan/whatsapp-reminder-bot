import asyncio
import logging

from apscheduler.schedulers.background import BackgroundScheduler
import pytz

from core import database
from core.config import TIMEZONE
from core.whatsapp import send_template

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _process_due_reminders() -> None:
    reminders = database.get_due_reminders()
    for reminder in reminders:
        reminder_id = reminder["id"]
        phone = reminder["phone"]
        message = reminder["message"]

        success, message_sid = asyncio.run(send_template(phone, message))
        if not success:
            logger.error(
                "Failed to send reminder %s to %s; will retry", reminder_id, phone
            )
            continue

        if message_sid:
            database.mark_queued(reminder_id, message_sid)
            logger.info(
                "Reminder %s queued for %s (MessageSid=%s)",
                reminder_id,
                phone,
                message_sid,
            )
        else:
            database.mark_sent(reminder_id)
            logger.info("Sent reminder %s to %s", reminder_id, phone)


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    tz = pytz.timezone(TIMEZONE)
    _scheduler = BackgroundScheduler(timezone=tz)
    _scheduler.add_job(
        _process_due_reminders,
        "interval",
        seconds=30,
        id="process_due_reminders",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Reminder scheduler started (poll every 30s)")
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Reminder scheduler stopped")
    _scheduler = None
