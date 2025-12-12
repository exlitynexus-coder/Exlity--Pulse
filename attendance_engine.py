MENU_BUTTONS = [
    "🔵 Login",
    "🔴 Logout",
    "📍 My Site",
    "📘 How to use Exlity Pulse",
    "📜 Guidelines",
    "📧 Email Support",
    "🆘 Support",
    "💬 Feedback"
]


# attendance_engine.py — Exlity Pulse v0.02.07
# Multisite + Manager Tools + Personalized Start + Silent Reminders
# Messages centralized via ui_texts.UI

import os
import csv
import math
from datetime import datetime, date, time, timedelta
from telegram import (
    Update,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove
)
from telegram.ext import (
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters
)
from dotenv import load_dotenv

from ui_texts import UI

# ---------------------------
# ENV
# ---------------------------
load_dotenv()
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "")

# ---------------------------
# PATHS
# ---------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data", "attendance")
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

EMP_CSV = os.path.join(DATA_DIR, "employees.csv")
SITE_CSV = os.path.join(DATA_DIR, "sites.csv")
LOG_CSV = os.path.join(DATA_DIR, "attendance_logs.csv")
FEEDBACK_CSV = os.path.join(DATA_DIR, "feedback.csv")
SUPPORT_CSV = os.path.join(DATA_DIR, "support.csv")
REMINDER_STATE_CSV = os.path.join(DATA_DIR, "reminder_state.csv")
ACTIVITY_LOG = os.path.join(LOG_DIR, "activity.log")

# ---------------------------
# STARTUP: ENSURE FILES & HEADERS
# ---------------------------
def ensure_files():
    os.makedirs(DATA_DIR, exist_ok=True)

    # employees.csv header now supports assigned_sites (comma-separated)
    if not os.path.exists(EMP_CSV):
        with open(EMP_CSV, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "employee_id","name","telegram_user_id","role",
                "manager_chat_id","shift_start","shift_end",
                "active","assigned_sites"
            ])

    if not os.path.exists(SITE_CSV):
        with open(SITE_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["site_id","site_name","latitude","longitude","radius_meters"])
            # Optionally: preload some sites
            writer.writerow(["SITE001","Exlity HO","12.91857","77.57441","100"])
            writer.writerow(["SITE002","MSL Home","12.89222","77.57710","100"])
            writer.writerow(["SITE003","Praveen Home","12.9301338","77.5499653","100"])
            writer.writerow(["SITE004","Salma Home","12.954084","77.528021","100"])

    # attendance_logs header aligned to stored fields
    if not os.path.exists(LOG_CSV):
        with open(LOG_CSV, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "date","employee_id","name",
                "site_id","site_name",
                "login_time","logout_time",
                "source","distance_m","inside_geofence"
            ])

    if not os.path.exists(FEEDBACK_CSV):
        with open(FEEDBACK_CSV, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "created_at","employee_id","name","feedback"
            ])

    if not os.path.exists(SUPPORT_CSV):
        with open(SUPPORT_CSV, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "created_at","employee_id","name","support"
            ])

    if not os.path.exists(REMINDER_STATE_CSV):
        with open(REMINDER_STATE_CSV, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "date","employee_id","rem_5","rem_15","stopped"
            ])

# ---------------------------
# HELPERS
# ---------------------------
def log_activity(msg: str):
    with open(ACTIVITY_LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat()} | {msg}\n")

def load_csv(path):
    if not os.path.exists(path):
        return []
    # be resilient to stray bytes
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))

def atomic_append_csv(path, fieldnames, row):
    exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not exists:
            writer.writeheader()
        writer.writerow(row)

def write_csv(path, rows, fieldnames=None):
    # overwrite CSV safely
    if not fieldnames and rows:
        fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames or [])
        writer.writeheader()
        writer.writerows(rows)

def log_support(emp, site, action, request_text=""):
    now = datetime.now().isoformat()

    row = {
        "created_at": now,
        "employee_id": emp.get("employee_id", ""),
        "name": emp.get("name", ""),

        # site info (optional)
        "site_id": site.get("site_id", "") if site else "",
        "site_name": site.get("site_name", "") if site else "",

        "action": action,
        "time": now,
        "support_request": request_text
    }

    atomic_append_csv(
        SUPPORT_CSV,
        [
            "created_at",
            "employee_id",
            "name",
            "site_id",
            "site_name",
            "action",
            "time",
            "support_request"
        ],
        row
    )


# ---------------------------
# LOADERS
# ---------------------------
def find_employee(tg_id):
    for emp in load_csv(EMP_CSV):
        try:
            if str(emp.get("telegram_user_id","")).strip() == str(tg_id).strip():
                return emp
        except KeyError:
            continue
    return None

def load_sites():
    if not os.path.exists(SITE_CSV):
        return []
    with open(SITE_CSV, newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))

# ---------------------------
# GEOFENCE
# ---------------------------
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2.0)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2.0)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def nearest_site(lat, lng):
    sites = load_sites()
    if not sites:
        return None, None
    best = None
    best_dist = float("inf")
    for s in sites:
        try:
            s_lat = float(s.get("latitude", 0) or 0)
            s_lng = float(s.get("longitude", 0) or 0)
            d = haversine(lat, lng, s_lat, s_lng)
            if d < best_dist:
                best = s
                best_dist = d
        except Exception:
            continue
    if best is None:
        return None, None
    return best, best_dist

# ---------------------------
# START COMMAND (Personalized)
# ---------------------------
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Capture deep-link onboarding (e.g., ?start=welcome)
    args = context.args
    if args and args[0] == "welcome":
        await update.message.reply_text(
            UI.START_DEEPLINK_WELCOME.format(
                bot_link=f"https://t.me/{context.bot.username}"
            ),
            parse_mode="Markdown"
        )

    emp = find_employee(update.effective_user.id)

    # Not Registered
    if not emp:
        await update.message.reply_text(
            UI.START_NOT_REGISTERED.format(
                bot_link=f"https://t.me/{context.bot.username}"
            ),
            parse_mode="Markdown"
        )
        return

    # Inactive Account
    if emp.get("active", "").strip().lower() not in ["yes", "active"]:
        await update.message.reply_text(UI.INACTIVE, parse_mode="Markdown")
        return

    # ---------------------------
    # MULTI-SITE ASSIGNMENT
    # ---------------------------
    assigned_list = [
        s.strip() for s in (emp.get("assigned_sites", "") or "").split(",") if s.strip()
    ]

    if not assigned_list:
        site_name = "Not assigned"
    else:
        all_sites = load_sites()
        matched_names = []

        for sid in assigned_list:
            found = next((s for s in all_sites if (s.get("site_id") or "").strip() == sid), None)
            if found:
                matched_names.append(found.get("site_name", sid))
            else:
                matched_names.append(sid)  # fallback if site not found

        site_name = ", ".join(matched_names) if matched_names else "Unknown Sites"

    # ---------------------------
    # BUILD PERSONALIZED WELCOME
    # ---------------------------
    name = emp.get("name", "Colleague")
    shift_start = emp.get("shift_start", "Not set")
    shift_end = emp.get("shift_end", "Not set")

    text = UI.START_WELCOME.format(
        name=name,
        site_name=site_name,
        shift_start=shift_start,
        shift_end=shift_end
    )

    await update.message.reply_text(text, parse_mode="Markdown")

# ---------------------------
# MENU
# ---------------------------

# 1️⃣ cmd_menu MUST COME FIRST
async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = ReplyKeyboardMarkup(
        [
            ["🔵 Login", "🔴 Logout"],
            ["📍 My Site"],
            ["📘 How to use Exlity Pulse"],
            ["📜 Guidelines"],
            ["📧 Email Support"],
            ["🆘 Support", "💬 Feedback"]
        ],
        resize_keyboard=True
    )

    await update.message.reply_text(
        "📘 *Exlity Pulse Menu*\n\n"
        "Use the buttons below to navigate.\n"
        "I'm here with you — every step of the day 💙",
        reply_markup=kb,
        parse_mode="Markdown"
    )


# 2️⃣ menu_handler MUST COME AFTER cmd_menu
async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = (update.message.text or "").strip()

    if txt == "🔵 Login":
        await cmd_login(update, context)
        return

    if txt == "🔴 Logout":
        await cmd_logout(update, context)
        return

    if txt == "📍 My Site":
        await cmd_mysite(update, context)
        return

    if txt == "📘 How to use Exlity Pulse":
        await update.message.reply_text(
            "👣 *How to Use Exlity Pulse*\n\n"
            "1️⃣ Press 🔵 Login when you arrive onsite\n"
            "2️⃣ Share location when asked\n"
            "3️⃣ Press 🔴 Logout when shift ends\n"
            "4️⃣ Use 🆘 Support when needed\n\n"
            "✨ Simple, safe, accurate — You Matter 💙",
            parse_mode="Markdown"
        )
        return

    if txt == "📜 Guidelines":
        await update.message.reply_text(
            "📜 *Guidelines*\n\n"
            "• Share your location only when asked\n"
            "• Do not spam /login\n"
            "• Be honest with photos & support requests\n"
            "• Contact your supervisor for shift issues",
            parse_mode="Markdown"
        )
        return

    if txt == "📧 Email Support":
        email = ADMIN_EMAIL or "support@exlity.ai"
        await update.message.reply_text(
            f"📧 *Email:* {email}\n\nPlease describe your issue clearly.",
            parse_mode="Markdown"
        )
        return

    if txt == "🆘 Support":
        await update.message.reply_text(
            "✍️ *Type your support request now*\nExample: _Need mop / water / tools_",
            parse_mode="Markdown"
        )
        return

    if txt == "💬 Feedback":
        await update.message.reply_text(
            "💡 *Share your feedback*\nExample: _Please add Kannada voice notes_",
            parse_mode="Markdown"
        )
        return



# ---------------------------
# LOGIN / LOGOUT
# ---------------------------
async def cmd_login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = find_employee(update.effective_user.id)

    if not emp:
        await update.message.reply_text(UI.NOT_REGISTERED, parse_mode="Markdown")
        return

    if emp.get("active", "").strip().lower() not in ["yes", "active"]:
        await update.message.reply_text(UI.INACTIVE, parse_mode="Markdown")
        return

    context.user_data["mode"] = "login"

    kb = ReplyKeyboardMarkup(
        [[KeyboardButton("Share location", request_location=True)]],
        resize_keyboard=True
    )

    await update.message.reply_text(
        UI.LOGIN_START,
        reply_markup=kb,
        parse_mode="Markdown"
    )

async def cmd_logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = find_employee(update.effective_user.id)

    if not emp:
        await update.message.reply_text(UI.NOT_REGISTERED, parse_mode="Markdown")
        return

    if emp.get("active", "").strip().lower() not in ["yes", "active"]:
        await update.message.reply_text(UI.INACTIVE, parse_mode="Markdown")
        return

    context.user_data["mode"] = "logout"

    kb = ReplyKeyboardMarkup(
        [[KeyboardButton("Share location", request_location=True)]],
        resize_keyboard=True
    )

    await update.message.reply_text(
        UI.LOGOUT_START,
        reply_markup=kb,
        parse_mode="Markdown"
    )

# ---------------------------
# LOCATION HANDLER
# ---------------------------
async def location_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # ALWAYS DEFINE DEFAULTS FIRST
    site_name = "Unknown Site"
    user_name = ""

    if "mode" not in context.user_data:
        await update.message.reply_text(UI.MUST_LOGIN_OR_LOGOUT, parse_mode="Markdown")
        return

    emp = find_employee(update.effective_user.id)
    if not emp:
        await update.message.reply_text(UI.NOT_REGISTERED, parse_mode="Markdown")
        return

    user_name = emp.get("name", "Colleague")

    if emp.get("active", "").strip().lower() not in ["yes", "active"]:
        await update.message.reply_text(UI.INACTIVE, parse_mode="Markdown")
        return

    mode = context.user_data["mode"]
    lat = update.message.location.latitude
    lng = update.message.location.longitude

    site, dist = nearest_site(lat, lng)
    if not site:
        await update.message.reply_text("⚠️ No sites configured. Contact admin.", parse_mode="Markdown")
        return

    # set site_name from nearest site
    site_name = site.get("site_name", "Unknown Site") or "Unknown Site"

    try:
        radius = float(site.get("radius_meters") or 200)
    except Exception:
        radius = 200.0

    inside = (dist is not None) and (dist <= radius)

    now = datetime.now().strftime("%H:%M:%S")
    today = date.today().isoformat()
    logs = load_csv(LOG_CSV)

    # build assigned_sites list for this employee
    assigned_list = [
        s.strip() for s in (emp.get("assigned_sites", "") or "").split(",") if s.strip()
    ]

    # ---------------------------
    # LOGIN HANDLING
    # ---------------------------
    if mode == "login":

        site_id = site.get("site_id", "").strip()

        # if employee has assigned_list, require site to be one of them
        if assigned_list and site_id not in assigned_list:
            # UI.SITE_NOT_ALLOWED should exist in ui_texts.py
            # fallback message if UI doesn't have string: use formatted message below
            try:
                await update.message.reply_text(
                    UI.SITE_NOT_ALLOWED.format(site=site.get("site_name",""), site_id=site_id, allowed=", ".join(assigned_list)),
                    parse_mode="Markdown",
                    reply_markup=ReplyKeyboardRemove()
                )
            except Exception:
                await update.message.reply_text(
                    f"🚫 You are at *{site.get('site_name','')}* (Site: {site_id}).\n"
                    f"This site is not assigned to you.\n\n"
                    f"Allowed sites: {', '.join(assigned_list) if assigned_list else 'None'}",
                    parse_mode="Markdown",
                    reply_markup=ReplyKeyboardRemove()
                )
            return

        # Now check geofence distance
        if not inside:
            await update.message.reply_text(
                UI.LOGIN_OUTSIDE.format(site=site.get("site_name",""), dist=int(dist) if dist is not None else "?", radius=int(radius)),
                parse_mode="Markdown",
                reply_markup=ReplyKeyboardRemove()
            )
            return

        # Record login
        logs.append({
            "date": today,
            "employee_id": emp.get("employee_id",""),
            "name": emp.get("name",""),
            "site_id": site.get("site_id",""),
            "site_name": site.get("site_name",""),
            "login_time": now,
            "logout_time": "",
            "source": "telegram",
            "distance_m": str(int(dist)) if dist is not None else "",
            "inside_geofence": "1" if inside else "0"
        })

        # Save CSV (safe)
        write_csv(LOG_CSV, logs, fieldnames=[
            "date","employee_id","name","site_id","site_name",
            "login_time","logout_time","source","distance_m","inside_geofence"
        ])

        await update.message.reply_text(
            UI.LOGIN_SUCCESS.format(date=today, time=now, site=site_name),
            parse_mode="Markdown",
            reply_markup=ReplyKeyboardRemove()
        )

        context.user_data.pop("mode", None)
        return

    # ---------------------------
    # LOGOUT HANDLING
    # ---------------------------
    if mode == "logout":

        if not inside:
            await update.message.reply_text(
                UI.LOGOUT_OUTSIDE_ALLOWED,
                parse_mode="Markdown"
            )

        updated = False

        for row in reversed(logs):
            if (
                row.get("employee_id") == emp.get("employee_id")
                and row.get("date") == today
                and (row.get("logout_time") == "" or row.get("logout_time") is None)
            ):
                # update logout
                row["logout_time"] = now
                # update site info (overwrite with nearest site where they logged out)
                row["site_id"] = site.get("site_id","")
                row["site_name"] = site.get("site_name","")
                row["distance_m"] = str(int(dist)) if dist is not None else ""
                row["inside_geofence"] = "1" if inside else "0"
                updated = True

                # Calculate working hours
                lt = row.get("login_time", "")
                hours = 0.0
                actual_login = None
                actual_logout = None
                try:
                    fmt = "%H:%M:%S"
                    if lt:
                        actual_login = datetime.strptime(lt, fmt)
                    actual_logout = datetime.strptime(now, fmt)
                    if actual_login:
                        hours = (actual_logout - actual_login).total_seconds() / 3600
                    else:
                        hours = 0.0
                except Exception:
                    hours = 0.0

                hh = int(hours)
                mm = int(round((hours - hh) * 60)) if hours > 0 else 0

                # late / early / overtime calculations (best-effort; use employee shift if available)
                late_hh = late_mm = early_hh = early_mm = ot_hh = ot_mm = 0
                try:
                    ss = emp.get("shift_start","").strip()
                    se = emp.get("shift_end","").strip()
                    if ss and se:
                        ss_dt = datetime.combine(actual_login.date() if actual_login else date.today(),
                                                  datetime.strptime(ss, "%I:%M %p").time())
                        se_dt = datetime.combine(actual_logout.date() if actual_logout else date.today(),
                                                  datetime.strptime(se, "%I:%M %p").time())

                        if actual_login and actual_login > ss_dt:
                            late_delta = actual_login - ss_dt
                            late_sec = int(late_delta.total_seconds())
                            late_hh = late_sec // 3600
                            late_mm = (late_sec % 3600) // 60

                        if actual_logout and actual_logout < se_dt:
                            early_delta = se_dt - actual_logout
                            early_sec = int(early_delta.total_seconds())
                            early_hh = early_sec // 3600
                            early_mm = (early_sec % 3600) // 60

                        if actual_logout and actual_logout > se_dt:
                            ot_delta = actual_logout - se_dt
                            ot_sec = int(ot_delta.total_seconds())
                            ot_hh = ot_sec // 3600
                            ot_mm = (ot_sec % 3600) // 60
                except Exception:
                    pass

                # Daily Summary (style A)
                login_display = actual_login.strftime('%H:%M:%S') if actual_login else (lt or "N/A")
                logout_display = actual_logout.strftime('%H:%M:%S') if actual_logout else now

                summary = UI.DAILY_SUMMARY.format(
                    site=site_name,
                    name=user_name,
                    shift_start=emp.get('shift_start','09:00'),
                    shift_end=emp.get('shift_end','18:00'),
                    login=login_display,
                    logout=logout_display,
                    hh=hh,
                    mm=mm,
                    late_h=late_hh,
                    late_m=late_mm,
                    early_h=early_hh,
                    early_m=early_mm,
                    ot_h=ot_hh,
                    ot_m=ot_mm
                )

                await update.message.reply_text(summary, parse_mode="Markdown")
                break

        # Save logout
        if updated:
            write_csv(LOG_CSV, logs, fieldnames=[
                "date","employee_id","name","site_id","site_name",
                "login_time","logout_time","source","distance_m","inside_geofence"
            ])
        else:
            await update.message.reply_text("ℹ️ No active login found for today.", parse_mode="Markdown")

        context.user_data.pop("mode", None)
        return

# ---------------------------
# SITE COMMANDS
# ---------------------------
async def cmd_sites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sites = load_sites()
    if not sites:
        await update.message.reply_text("⚠️ No sites configured yet.", parse_mode="Markdown")
        return
    lines = ["📍 *Configured Sites*"]
    for s in sites:
        lines.append(f"{s.get('site_id')} — {s.get('site_name')} • radius {s.get('radius_meters')}m")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def cmd_mysite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = find_employee(update.effective_user.id)
    if not emp:
        await update.message.reply_text(UI.NOT_REGISTERED, parse_mode="Markdown")
        return

    assigned_list = [
        s.strip() for s in (emp.get("assigned_sites", "") or "").split(",") if s.strip()
    ]

    if not assigned_list:
        # UI.MYSITE_NONE should exist in ui_texts.py (see helper note below)
        try:
            await update.message.reply_text(UI.MYSITE_NONE, parse_mode="Markdown")
        except Exception:
            await update.message.reply_text("ℹ️ No assigned site. You can login at any configured site.", parse_mode="Markdown")
        return

    sites = load_sites()
    lines = ["📍 *Your Assigned Sites:*"]

    for sid in assigned_list:
        found = next((s for s in sites if s.get("site_id") == sid), None)
        if found:
            lines.append(f"• {sid} — {found.get('site_name')} (Radius {found.get('radius_meters')}m)")
        else:
            lines.append(f"• {sid} — ⚠️ Not found in site config")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

# ---------------------------
# FEEDBACK
# ---------------------------
async def cmd_feedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = find_employee(update.effective_user.id)
    if not emp:
        await update.message.reply_text(UI.NOT_REGISTERED, parse_mode="Markdown")
        return

    msg = " ".join(context.args)
    if not msg:
        await update.message.reply_text("Type: /feedback <your message>", parse_mode="Markdown")
        return

    row = {
        "created_at": datetime.now().isoformat(),
        "employee_id": emp.get("employee_id",""),
        "name": emp.get("name",""),
        "feedback": msg
    }
    atomic_append_csv(FEEDBACK_CSV, ["created_at","employee_id","name","feedback"], row)
    await update.message.reply_text(UI.FEEDBACK_OK, parse_mode="Markdown")

# ---------------------------
# SUPPORT
# ---------------------------
async def cmd_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = find_employee(update.effective_user.id)
    if not emp:
        await update.message.reply_text(UI.NOT_REGISTERED, parse_mode="Markdown")
        return

    msg = " ".join(context.args)
    if not msg:
        await update.message.reply_text("Type: /support <your request>", parse_mode="Markdown")
        return

    # unified support logger
    log_support(emp, None, "support", msg)

    await update.message.reply_text(UI.SUPPORT_OK, parse_mode="Markdown")


# ---------------------------
# MANAGER TOOLS
# ---------------------------
async def cmd_ignore(update: Update, context: ContextTypes.DEFAULT_TYPE):
    manager = find_employee(update.effective_user.id)
    if not manager:
        return

    if not context.args:
        await update.message.reply_text("Usage: /ignore EMPID", parse_mode="Markdown")
        return

    emp_id = context.args[0].strip()
    today = date.today().isoformat()

    rows = load_csv(REMINDER_STATE_CSV)
    if not rows:
        await update.message.reply_text("⚠️ No reminder state data.", parse_mode="Markdown")
        return

    updated = False
    for r in rows:
        if r.get("date") == today and r.get("employee_id") == emp_id:
            r["stopped"] = "1"
            updated = True

    if updated:
        write_csv(REMINDER_STATE_CSV, rows, fieldnames=["date","employee_id","rem_5","rem_15","stopped"])
        await update.message.reply_text(UI.MANAGER_IGNORE_OK.format(emp_id=emp_id), parse_mode="Markdown")
    else:
        await update.message.reply_text(f"ℹ️ No active reminder state found for {emp_id} today.", parse_mode="Markdown")

async def cmd_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    manager = find_employee(update.effective_user.id)
    if not manager:
        return

    if len(context.args) < 2:
        await update.message.reply_text("Usage: /reason EMPID message", parse_mode="Markdown")
        return

    emp_id = context.args[0]
    reason = " ".join(context.args[1:])
    now = datetime.now().isoformat()

    atomic_append_csv(SUPPORT_CSV, ["created_at","employee_id","name","support"], {
        "created_at": now,
        "employee_id": emp_id,
        "name": manager.get("name",""),
        "support": f"Manager Reason: {reason}"
    })

    await update.message.reply_text(UI.MANAGER_REASON_OK.format(emp_id=emp_id), parse_mode="Markdown")

# ---------------------------
# REMINDER / WATCHER JOB
# ---------------------------
async def job_attendance_watch(context: ContextTypes.DEFAULT_TYPE):
    """
    Should be scheduled by bot.run_polling job queue, e.g. run_repeating every 60s.
    Logic:
      - If staff not logged in within +5 min of shift start -> user reminder (once)
      - If still not logged in at +15 -> send manager reminder once and silence further manager reminders for that staff today
      - If staff didn't logout within 60 min after shift_end -> remind staff once and manager once (similar rules)
    """
    try:
        ensure_files()
        employees = load_csv(EMP_CSV)
        if not employees:
            return

        # load or initialize reminder state for today
        today = date.today().isoformat()
        states = load_csv(REMINDER_STATE_CSV)
        # ensure a state row exists per active employee
        emp_map = {e["employee_id"]: e for e in employees if e.get("active","").strip().lower() in ["yes","active"]}

        # build dictionary for quick lookup
        state_map = {}
        for s in states:
            if s.get("date") == today:
                state_map[s["employee_id"]] = s

        # ensure entries exist for active employees
        changed = False
        for emp_id in emp_map.keys():
            if emp_id not in state_map:
                new = {"date": today, "employee_id": emp_id, "rem_5": "0", "rem_15": "0", "stopped": "0"}
                states.append(new)
                state_map[emp_id] = new
                changed = True

        if changed:
            write_csv(REMINDER_STATE_CSV, states, fieldnames=["date","employee_id","rem_5","rem_15","stopped"])

        # load today's logs
        logs = load_csv(LOG_CSV)

        now_dt = datetime.now()

        for emp_id, emp in emp_map.items():
            # skip if manager overridden (stopped)
            st = state_map.get(emp_id)
            if not st:
                continue
            if st.get("stopped") == "1":
                continue

            # parse shift_start and shift_end
            ss = emp.get("shift_start","").strip()
            se = emp.get("shift_end","").strip()
            try:
                # expecting format like "10:30 AM"
                shift_start_dt = datetime.combine(now_dt.date(), datetime.strptime(ss, "%I:%M %p").time())
                shift_end_dt = datetime.combine(now_dt.date(), datetime.strptime(se, "%I:%M %p").time())
            except Exception:
                # skip if shift times invalid
                continue

            # check login status for today
            logged_in = any(r for r in logs if r.get("employee_id")==emp_id and r.get("date")==today and r.get("login_time"))
            logged_out = any(r for r in logs if r.get("employee_id")==emp_id and r.get("date")==today and r.get("logout_time"))

            # ----- LOGIN reminders -----
            # 5 minutes after shift start -> user reminder (once)
            minutes_late = (now_dt - shift_start_dt).total_seconds() / 60.0
            if minutes_late >= 5 and minutes_late < 15 and st.get("rem_5") == "0" and not logged_in:
                # send user reminder
                try:
                    await context.bot.send_message(
                        chat_id=int(emp["telegram_user_id"]),
                        text=UI.REMINDER_LOGIN.format(shift_start=ss),
                        parse_mode="Markdown"
                    )
                    st["rem_5"] = "1"
                    write_csv(REMINDER_STATE_CSV, states, fieldnames=["date","employee_id","rem_5","rem_15","stopped"])
                except Exception as e:
                    log_activity(f"REMIND_USER_ERROR {emp_id} {e}")

            # 15 minutes after shift start -> manager reminder once and enable silent mode
            if minutes_late >= 15 and st.get("rem_15") == "0" and not logged_in:
                manager_chat = emp.get("manager_chat_id", "").strip()
                if manager_chat:
                    try:
                        await context.bot.send_message(
                            chat_id=int(manager_chat),
                            text=UI.REMINDER_LOGIN_MANAGER.format(name=emp.get("name",""), emp_id=emp_id, shift_start=ss),
                            parse_mode="Markdown"
                        )
                    except Exception as e:
                        log_activity(f"REMIND_MANAGER_ERROR {emp_id} {e}")
                # set rem_15 and stopped (silent mode)
                st["rem_15"] = "1"
                st["stopped"] = "1"
                write_csv(REMINDER_STATE_CSV, states, fieldnames=["date","employee_id","rem_5","rem_15","stopped"])

            # ----- LOGOUT reminders -----
            # If logged in but not logged out and now > shift_end + 60 minutes -> remind user once, manager once and silent
            if logged_in and not logged_out:
                minutes_after_end = (now_dt - shift_end_dt).total_seconds() / 60.0
                if minutes_after_end >= 60 and st.get("rem_15") == "0":
                    # reminder to user
                    try:
                        await context.bot.send_message(
                            chat_id=int(emp["telegram_user_id"]),
                            text=UI.REMINDER_LOGOUT.format(shift_end=se),
                            parse_mode="Markdown"
                        )
                    except Exception as e:
                        log_activity(f"REMIND_LOGOUT_USER_ERR {emp_id} {e}")

                    # notify manager once and silence
                    manager_chat = emp.get("manager_chat_id", "").strip()
                    if manager_chat:
                        try:
                            await context.bot.send_message(
                                chat_id=int(manager_chat),
                                text=UI.REMINDER_LOGOUT_MANAGER.format(name=emp.get("name",""), emp_id=emp_id, shift_end=se),
                                parse_mode="Markdown"
                            )
                        except Exception as e:
                            log_activity(f"REMIND_LOGOUT_MANAGER_ERR {emp_id} {e}")

                    st["rem_15"] = "1"
                    st["stopped"] = "1"
                    write_csv(REMINDER_STATE_CSV, states, fieldnames=["date","employee_id","rem_5","rem_15","stopped"])

    except Exception as e:
        log_activity(f"job_attendance_watch_error: {e}")

# ---------------------------
# REGISTER ENGINE
# ---------------------------
def register_pulse_engine(app):
    ensure_files()

    # Commands
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("menu", cmd_menu))

    # MENU BUTTON HANDLER
    app.add_handler(
        MessageHandler(
            filters.TEXT & filters.Regex("^(" + "|".join(MENU_BUTTONS) + ")$"),
            menu_handler
        )
    )

    app.add_handler(CommandHandler("sites", cmd_sites))
    app.add_handler(CommandHandler("mysite", cmd_mysite))

    app.add_handler(CommandHandler("login", cmd_login))
    app.add_handler(CommandHandler("logout", cmd_logout))

    app.add_handler(CommandHandler("feedback", cmd_feedback))
    app.add_handler(CommandHandler("support", cmd_support))

    # Manager tools
    app.add_handler(CommandHandler("ignore", cmd_ignore))
    app.add_handler(CommandHandler("reason", cmd_reason))

    # Location handler
    app.add_handler(MessageHandler(filters.LOCATION, location_received))

    log_activity("Attendance Engine Loaded v0.02.06")
    print("✓ Attendance Engine Loaded (v0.02.06)")
