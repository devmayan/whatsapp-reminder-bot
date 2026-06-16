import json
import logging

from fastapi import APIRouter, BackgroundTasks, Request, Response

from core.commands import handle_command
from core.config import VERIFY_TOKEN
from core.whatsapp import verify_signature

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/webhook")
async def verify_webhook(request: Request) -> Response:
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN and challenge:
        logger.info("Webhook verified")
        return Response(content=challenge, media_type="text/plain")

    logger.warning("Webhook verification failed")
    return Response(status_code=403)


@router.post("/webhook")
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
) -> Response:
    body = await request.body()
    signature = request.headers.get("x-hub-signature-256")

    if not verify_signature(body, signature):
        logger.warning("Invalid webhook signature")
        return Response(status_code=403)

    payload = json.loads(body)
    background_tasks.add_task(_process_webhook_payload, payload)
    return Response(status_code=200)


async def _process_webhook_payload(payload: dict) -> None:
    try:
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for message in value.get("messages", []):
                    if message.get("type") != "text":
                        continue

                    phone = message.get("from")
                    text = message.get("text", {}).get("body", "")
                    if not phone or not text:
                        continue

                    await handle_command(phone, text)
    except Exception:
        logger.exception("Failed to process webhook payload")
