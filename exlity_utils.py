# exlity_utils.py — Exlity Pulse v0.02.05 (Clean Logging)

import os
from datetime import datetime
from telegram.ext import MessageHandler, filters

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(LOG_DIR, "activity.log")

def audit_line(msg):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat()} | {msg}\n")

async def audit_message(update, context):
    user = update.effective_user
    txt = update.message.text or ""
    audit_line(f"MSG | {user.id} | {user.full_name} | {len(txt)} chars")

def create_audit_handlers():
    # log text, photos, voice, attachments (NOT commands, NOT location)
    h = MessageHandler(
        filters.TEXT | filters.PHOTO | filters.VOICE | filters.ATTACHMENT,
        audit_message
    )
    return h
