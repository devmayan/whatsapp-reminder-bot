# WhatsApp Reminder Bot

A multi-user WhatsApp reminder bot built with the Meta Cloud API. Users send simple commands to schedule reminders; the bot stores them per phone number and delivers them at the scheduled time.

## Commands

| Command | Example |
|---------|---------|
| `/help` | Show available commands |
| `/remind <when> <text>` | `/remind 2h buy milk` |
| `/remind <datetime> <text>` | `/remind 2026-06-18 09:00 call dentist` |
| `/list` | Show your pending reminders |
| `/cancel <id>` | `/cancel 3` |

**Relative times:** `30m`, `2h`, `1d`, `2w`  
**Absolute times:** `YYYY-MM-DD HH:MM` in `Europe/Istanbul` timezone

## Quick start (local)

### 1. Install dependencies

```bash
cd ~/Projects/whatsapp-reminder-bot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your Meta credentials:

| Variable | Description |
|----------|-------------|
| `WHATSAPP_TOKEN` | Permanent System User access token |
| `WHATSAPP_PHONE_ID` | Phone number ID from Meta dashboard |
| `APP_SECRET` | App secret (for webhook signature validation) |
| `VERIFY_TOKEN` | Any secret string you choose for webhook verification |
| `ALLOWED_PHONES` | Optional comma-separated allowlist (E.164, no `+`). Leave empty to allow anyone. |
| `WHATSAPP_TEMPLATE_NAME` | Approved template name (default: `reminder_notification`) |

### 3. Meta Developer Portal setup

Complete these steps at [developers.facebook.com](https://developers.facebook.com):

1. **Create a Business app** and add the **WhatsApp** product.
2. **Get credentials** listed above from WhatsApp > API Setup.
3. **Create a message template** (required for reminders after the 24h service window):
   - Name: `reminder_notification`
   - Category: Utility
   - Body: `Reminder: {{1}}`
   - Wait for Meta approval before testing delayed reminders.
4. **Add test phone numbers** in the dashboard (required in development/sandbox mode).
5. **Subscribe your app to the WABA** (critical — webhooks fail silently without this):

   ```bash
   curl -X POST "https://graph.facebook.com/v21.0/{WABA_ID}/subscribed_apps" \
     -H "Authorization: Bearer {WHATSAPP_TOKEN}"
   ```

### 4. Run the bot

**Terminal 1** — start the server:

```bash
uvicorn main:app --reload --port 8000
```

**Terminal 2** — expose via ngrok:

```bash
ngrok http 8000
```

### 5. Register the webhook

In Meta dashboard > WhatsApp > Configuration:

1. Callback URL: `https://<your-ngrok-id>.ngrok.io/webhook`
2. Verify token: same value as `VERIFY_TOKEN` in `.env`
3. Subscribe to the `messages` field
4. Click **Verify and Save**

Re-register the webhook whenever ngrok restarts (free tier URLs change).

### 6. Test

Message your WhatsApp Business number from an allowed test phone:

```
/remind 1m test reminder
```

## Multi-user behavior

- Each user is identified by their WhatsApp number (`message.from`).
- `/list` and `/cancel` only affect that user's reminders.
- Max 50 pending reminders per user.
- Optional `ALLOWED_PHONES` env var restricts who can use the bot.

## Project structure

```
whatsapp-reminder-bot/
├── main.py              # FastAPI app + scheduler lifecycle
├── core/
│   ├── config.py        # Environment configuration
│   ├── database.py      # SQLite CRUD (per-phone isolation)
│   ├── parser.py        # /remind time parsing
│   ├── commands.py      # Command dispatch logic
│   ├── whatsapp.py      # Meta API client
│   └── scheduler.py     # Poll and send due reminders
└── routes/
    └── webhook.py       # GET verify + POST incoming messages
```

## Notes

- The bot only runs while your machine is on and both terminals are active.
- Reminders that become due while the server is off stay `pending` and fire on restart.
- Free-form replies work within 24h of a user's last message; delayed reminders use the approved template.
- Cloud deployment (Render, Railway) can be added later for 24/7 uptime.
