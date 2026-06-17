import asyncio
import json
import logging
from collections.abc import Mapping

from fastapi import Request
from twilio.request_validator import RequestValidator
from twilio.rest import Client

from core.config import (
    PUBLIC_BASE_URL,
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_CONTENT_SID,
    TWILIO_WHATSAPP_FROM,
)

logger = logging.getLogger(__name__)

_EMPTY_TWIML = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'


def empty_twiml() -> str:
    return _EMPTY_TWIML


def to_whatsapp_address(phone: str) -> str:
    if phone.startswith("whatsapp:"):
        return phone
    return f"whatsapp:+{phone.lstrip('+')}"


def from_whatsapp_address(address: str) -> str:
    return address.removeprefix("whatsapp:").lstrip("+")


def _client() -> Client:
    return Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def _validation_url(path: str, query: str) -> str:
    url = f"{PUBLIC_BASE_URL}{path}"
    if query:
        url += f"?{query}"
    return url


def verify_twilio_signature(request: Request, form: Mapping[str, str]) -> bool:
    if not TWILIO_AUTH_TOKEN:
        logger.warning("TWILIO_AUTH_TOKEN not set; skipping signature verification")
        return True

    signature = request.headers.get("X-Twilio-Signature", "")
    url = _validation_url(request.url.path, request.url.query)
    validator = RequestValidator(TWILIO_AUTH_TOKEN)
    return validator.validate(url, dict(form), signature)


def _send_text_sync(to: str, body: str) -> bool:
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN or not TWILIO_WHATSAPP_FROM:
        logger.error("Twilio credentials not configured")
        return False

    try:
        message = _client().messages.create(
            from_=TWILIO_WHATSAPP_FROM,
            to=to_whatsapp_address(to),
            body=body,
        )
        logger.debug("Twilio send_text accepted: %s", message.sid)
        return True
    except Exception:
        logger.exception("Twilio send_text failed")
        return False


def _send_template_sync(to: str, reminder_text: str) -> tuple[bool, str | None]:
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN or not TWILIO_WHATSAPP_FROM:
        logger.error("Twilio credentials not configured")
        return False, None
    if not TWILIO_CONTENT_SID:
        logger.error("TWILIO_CONTENT_SID not configured")
        return False, None
    if not PUBLIC_BASE_URL:
        logger.error("PUBLIC_BASE_URL not configured (required for status callbacks)")
        return False, None

    try:
        message = _client().messages.create(
            from_=TWILIO_WHATSAPP_FROM,
            to=to_whatsapp_address(to),
            content_sid=TWILIO_CONTENT_SID,
            content_variables=json.dumps({"1": reminder_text}),
            status_callback=f"{PUBLIC_BASE_URL}/twilio/status",
        )
        logger.info("Twilio send_template accepted: %s", message.sid)
        return True, message.sid
    except Exception:
        logger.exception("Twilio send_template failed")
        return False, None


async def send_text(to: str, body: str) -> bool:
    return await asyncio.to_thread(_send_text_sync, to, body)


async def send_template(to: str, reminder_text: str) -> tuple[bool, str | None]:
    return await asyncio.to_thread(_send_template_sync, to, reminder_text)
