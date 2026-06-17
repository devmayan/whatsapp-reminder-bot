from core import meta_client, twilio_client
from core.config import MESSAGING_PROVIDER

verify_signature = meta_client.verify_signature


async def send_text(to: str, body: str) -> bool:
    if MESSAGING_PROVIDER == "twilio":
        return await twilio_client.send_text(to, body)
    return await meta_client.send_text(to, body)


async def send_template(to: str, reminder_text: str) -> tuple[bool, str | None]:
    """Return (success, message_sid). message_sid is set when Twilio accepts a template send."""
    if MESSAGING_PROVIDER == "twilio":
        return await twilio_client.send_template(to, reminder_text)

    success = await meta_client.send_template(to, reminder_text)
    return success, None
