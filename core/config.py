import os
from dotenv import load_dotenv

load_dotenv()

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "")
APP_SECRET = os.getenv("APP_SECRET", "")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "")
WHATSAPP_TEMPLATE_NAME = os.getenv("WHATSAPP_TEMPLATE_NAME", "reminder_notification")

ALLOWED_PHONES_RAW = os.getenv("ALLOWED_PHONES", "")
ALLOWED_PHONES = {
    p.strip() for p in ALLOWED_PHONES_RAW.split(",") if p.strip()
}

MAX_PENDING_REMINDERS = 50
TIMEZONE = "Europe/Istanbul"
GRAPH_API_VERSION = "v21.0"
