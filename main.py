import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from core import database
from core.scheduler import start_scheduler, stop_scheduler
from routes.twilio_webhook import router as twilio_router
from routes.webhook import router as webhook_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    start_scheduler()
    logger.info("WhatsApp Reminder Bot started")
    yield
    stop_scheduler()
    logger.info("WhatsApp Reminder Bot stopped")


app = FastAPI(title="WhatsApp Reminder Bot", lifespan=lifespan)
app.include_router(webhook_router)
app.include_router(twilio_router)


@app.get("/")
async def health():
    return {"status": "ok"}
