#!/usr/bin/env python3
# bot.py — Exlity Pulse v0.02.06 (Stable | Reminders | Manager Tools | Clean UI)

import os
from datetime import datetime, date, time
from dotenv import load_dotenv

from telegram.request import HTTPXRequest
from telegram.ext import ApplicationBuilder, ContextTypes
from telegram import BotCommand   # ✅ REQUIRED for Telegram command menu

# IMPORT the reminder engine job
from attendance_engine import register_pulse_engine, job_attendance_watch

# ---------------------------
# LOAD CONFIG
# ---------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "")

if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN missing in .env")

print("⚡ Exlity Pulse Bot Starting…")
print(f"📦 Loaded Environment: {ENV_PATH}")

# ---------------------------
# NETWORK SETTINGS
# ---------------------------
request = HTTPXRequest(
    connect_timeout=30.0,
    read_timeout=30.0,
    write_timeout=30.0,
    pool_timeout=30.0,
)

# ---------------------------
# TELEGRAM COMMAND MENU SETUP (IMPORTANT)
# ---------------------------
async def set_bot_commands(app):
    """
    Registers bot commands so Telegram shows the left-side command menu.
    MUST run during startup in PTB v20+.
    """
    await app.bot.set_my_commands([
        BotCommand("start", "Start Exlity Pulse"),
        BotCommand("menu", "Open menu"),
        BotCommand("login", "Login with location"),
        BotCommand("logout", "Logout with location"),
        BotCommand("mysite", "Show assigned site"),
        BotCommand("sites", "List all sites"),
        BotCommand("feedback", "Send feedback"),
        BotCommand("support", "Request support"),
        BotCommand("ignore", "Manager: stop reminders"),
        BotCommand("reason", "Manager: add reason"),
    ])

# ---------------------------
# ERROR HANDLER
# ---------------------------
async def error_handler(update, context: ContextTypes.DEFAULT_TYPE):
    err = context.error
    print(f"💥 Bot Error: {err}")

    if ADMIN_CHAT_ID:
        try:
            await context.bot.send_message(
                chat_id=int(ADMIN_CHAT_ID),
                text=f"⚠️ *Exlity Pulse Bot Error:*\n`{err}`",
                parse_mode="Markdown"
            )
        except Exception:
            print("⚠️ Failed to notify admin.")

# ---------------------------
# STARTUP SYSTEM HEALTH CHECK
# ---------------------------
async def startup_health_check_job(context: ContextTypes.DEFAULT_TYPE):
    admin_id = os.getenv("ADMIN_CHAT_ID", "")
    if not admin_id:
        return

    msg = (
        "🟢 *Exlity Pulse Started Successfully*\n"
        "Version: *v0.02.06*\n\n"
        "Status: *Healthy*\n"
        "Reminder Engine: *Active*\n"
        "Attendance Engine: *Active*\n"
        "Daily Summary Engine: *Ready*\n\n"
        "✨ Exlity Pulse is LIVE — *You Matter* 💙"
    )

    try:
        await context.bot.send_message(
            chat_id=int(admin_id),
            text=msg,
            parse_mode="Markdown"
        )
    except Exception as e:
        print("⚠️ Startup notification failed:", e)

# ---------------------------
# DAILY LOG ROTATION
# ---------------------------
async def rotate_logs(context: ContextTypes.DEFAULT_TYPE):
    log_dir = os.path.join(BASE_DIR, "logs")
    os.makedirs(log_dir, exist_ok=True)

    log_path = os.path.join(log_dir, "activity.log")
    if not os.path.exists(log_path):
        return

    today = date.today().strftime("%Y-%m-%d")
    archive_name = os.path.join(log_dir, f"activity-{today}.log")

    try:
        os.rename(log_path, archive_name)

        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} | New log file created after rotation.\n")

        print("🌀 Logs rotated successfully:", archive_name)

        admin_id = os.getenv("ADMIN_CHAT_ID", "")
        if admin_id:
            await context.bot.send_message(
                chat_id=int(admin_id),
                text=f"🌀 *Daily log rotation completed.*\nSaved as: `{archive_name}`",
                parse_mode="Markdown"
            )

    except Exception as e:
        print("❌ Log rotation failed:", e)

# ---------------------------
# BUILD APPLICATION
# ---------------------------
def build_app():
    app = ApplicationBuilder().token(BOT_TOKEN).request(request).build()

    # Register attendance, menu, feedback, manager tools
    register_pulse_engine(app)

    # REGISTER BOT COMMAND MENU (this fixes menu icon not showing)
    app.post_init = set_bot_commands   # ✅ CORRECTLY PLACED

    # Error handler
    app.add_error_handler(error_handler)

    # Reminder Engine (every 60 sec)
    app.job_queue.run_repeating(job_attendance_watch, interval=60, first=10)

    # Daily log rotation (midnight)
    app.job_queue.run_daily(rotate_logs, time=time(hour=0, minute=0))

    # PTB v20 startup callback
    app.job_queue.run_once(startup_health_check_job, when=1)

    print("🚀 Engines Active:")
    print("• Attendance Engine")
    print("• Feedback Engine")
    print("• Support Engine")
    print("• Menu UI Engine")
    print("• Manager Dashboard (/ignore, /reason)")
    print("• Multi-Site Engine Enabled")
    print("• Silent Reminder Engine Active")
    print("• Daily Summary Engine Ready")
    print("• Log Rotation & Health Monitor Enabled")

    return app

# ---------------------------
# RUN BOT FOREVER
# ---------------------------
if __name__ == "__main__":
    app = build_app()

    print("🤖 Exlity Pulse LIVE (Polling Mode)…")
    print("✨ You Matter — Exlity Pulse Operational & Stable")

    app.run_polling(close_loop=False)
