import logging

from fastapi import APIRouter, BackgroundTasks, Request, Response

from core import database
from core.commands import handle_command
from core.twilio_client import (
    empty_twiml,
    from_whatsapp_address,
    verify_twilio_signature,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/twilio")


@router.post("/incoming")
async def twilio_incoming(
    request: Request,
    background_tasks: BackgroundTasks,
) -> Response:
    form = await request.form()
    form_data = dict(form)

    if not verify_twilio_signature(request, form_data):
        logger.warning("Invalid Twilio webhook signature on /twilio/incoming")
        return Response(status_code=403)

    body = form_data.get("Body", "").strip()
    from_addr = form_data.get("From", "")
    if not body or not from_addr:
        return Response(content=empty_twiml(), media_type="text/xml")

    phone = from_whatsapp_address(from_addr)
    background_tasks.add_task(handle_command, phone, body)
    return Response(content=empty_twiml(), media_type="text/xml")


@router.post("/status")
async def twilio_status(request: Request) -> Response:
    form = await request.form()
    form_data = dict(form)

    if not verify_twilio_signature(request, form_data):
        logger.warning("Invalid Twilio webhook signature on /twilio/status")
        return Response(status_code=403)

    message_sid = form_data.get("MessageSid", "")
    status = form_data.get("MessageStatus", "")
    error_code = form_data.get("ErrorCode", "")

    if not message_sid:
        return Response(status_code=204)

    if status == "delivered":
        if database.mark_sent_by_sid(message_sid):
            logger.info("Reminder delivered (MessageSid=%s)", message_sid)
        else:
            logger.debug("No queued reminder for MessageSid=%s", message_sid)
    elif status in ("failed", "undelivered"):
        if database.reset_queued_by_sid(message_sid):
            logger.warning(
                "Reminder delivery %s for MessageSid=%s (ErrorCode=%s); will retry",
                status,
                message_sid,
                error_code or "none",
            )
        else:
            logger.debug(
                "No queued reminder to reset for MessageSid=%s (%s)",
                message_sid,
                status,
            )
    else:
        logger.debug("MessageSid=%s status=%s", message_sid, status)

    return Response(status_code=204)
