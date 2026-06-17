import hashlib
import hmac
import logging

import httpx

from core.config import (
    APP_SECRET,
    GRAPH_API_VERSION,
    WHATSAPP_PHONE_ID,
    WHATSAPP_TEMPLATE_NAME,
    WHATSAPP_TOKEN,
)

logger = logging.getLogger(__name__)


def verify_signature(payload: bytes, signature: str | None) -> bool:
    if not APP_SECRET:
        logger.warning("APP_SECRET not set; skipping webhook signature verification")
        return True
    if not signature or not signature.startswith("sha256="):
        return False

    expected = hmac.new(
        APP_SECRET.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(signature.removeprefix("sha256="), expected)


def _messages_url() -> str:
    return (
        f"https://graph.facebook.com/{GRAPH_API_VERSION}"
        f"/{WHATSAPP_PHONE_ID}/messages"
    )


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }


async def send_text(to: str, body: str) -> bool:
    if not WHATSAPP_TOKEN or not WHATSAPP_PHONE_ID:
        logger.error("WhatsApp credentials not configured")
        return False

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"body": body, "preview_url": False},
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                _messages_url(),
                headers=_headers(),
                json=payload,
            )
        if not response.is_success:
            logger.error("send_text failed: %s %s", response.status_code, response.text)
            return False
        return True
    except httpx.HTTPError:
        logger.exception("send_text request failed")
        return False


async def send_template(to: str, reminder_text: str) -> bool:
    if not WHATSAPP_TOKEN or not WHATSAPP_PHONE_ID:
        logger.error("WhatsApp credentials not configured")
        return False

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "template",
        "template": {
            "name": WHATSAPP_TEMPLATE_NAME,
            "language": {"code": "en"},
            "components": [
                {
                    "type": "body",
                    "parameters": [{"type": "text", "text": reminder_text}],
                }
            ],
        },
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                _messages_url(),
                headers=_headers(),
                json=payload,
            )
        if not response.is_success:
            logger.error(
                "send_template failed: %s %s", response.status_code, response.text
            )
            return False
        return True
    except httpx.HTTPError:
        logger.exception("send_template request failed")
        return False
