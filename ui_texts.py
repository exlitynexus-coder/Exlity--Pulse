# ui_texts.py — Exlity Pulse v0.02.06
# Unified UI/UX Layer — All bot messages in one place

class UI:

    # -------------------------
    # GENERAL / COMMON
    # -------------------------
    NOT_REGISTERED = (
        "❌ You are not registered in Exlity Pulse.\n"
        "Please contact your supervisor."
    )

    INACTIVE = (
        "❌ Your Exlity Pulse account is inactive.\n"
        "Please contact your manager."
    )

    ASK_LOCATION = (
        "📍 Please share your location.\n"
        "Keep GPS turned ON for best accuracy."
    )

    MUST_LOGIN_OR_LOGOUT = (
        "ℹ️ Please use /login or /logout first."
    )

    # -------------------------
    # START COMMAND
    # -------------------------
    START_WELCOME = (
        "💙 Welcome *{name}*\n"
        "You are mapped to: *{site_name}*\n"
        "Shift: *{shift_start}* → *{shift_end}*\n\n"
        "I'm here to keep your day smooth and simple.\n"
        "Whenever you're ready, press /login to begin."
    )

    START_NOT_REGISTERED = (
        "👋 Welcome to Exlity Pulse.\n"
        "It looks like you are not registered yet.\n"
        "Please contact your supervisor for access."
    )
    START_DEEPLINK_WELCOME = (
        "👋 Welcome to Exlity Pulse!\n"
        "You arrived here through a special link.\n\n"
        "If you are a registered staff member, press /start.\n"
        "If not, please contact your supervisor.\n\n"
        "Exlity • You Matter 💙"
    )


    # -------------------------
    # LOGIN FLOW
    # -------------------------
    LOGIN_START = (
        "🟢 Ready to Login?\n\n"
        "Please share your location.\n"
        "(Keep GPS turned on)"
    )

    LOGIN_ALREADY = (
        "ℹ️ You are already logged in.\n\n"
        "If this seems incorrect, contact your supervisor."
    )

    LOGIN_OUTSIDE = (
        "🔴 You are OUTSIDE the site location.\n\n"
        "Nearest site: {site}\n"
        "Distance: {dist} m\n"
        "Allowed radius: {radius} m\n\n"
        "Please move closer and try again."
    )

    LOGIN_SUCCESS = (
        "🟢 *Login Successful!*\n\n"
        "📅 Date: {date}\n"
        "⏰ Time: {time}\n"
        "📍 Site: {site}\n\n"
        "Have a great shift! 💙\n"
        "Exlity • You Matter"
    )

    # -------------------------
    # LOGOUT FLOW
    # -------------------------
    LOGOUT_START = (
        "🔴 Ready to Logout?\n\n"
        "Please share your location."
    )

    LOGOUT_ALREADY = (
        "ℹ️ You are already logged out.\n"
        "Need help? Raise a /support request."
    )

    LOGOUT_OUTSIDE_ALLOWED = (
        "ℹ️ You are outside the site, but logout is allowed.\n"
        "Recording your logout…"
    )

    LOGOUT_SUCCESS = (
        "🔴 *Logout Successful!*\n\n"
        "📅 Date: {date}\n"
        "⏰ Time: {time}\n"
        "📍 Site: {site}\n\n"
        "Thank you for your work today 💙\n"
        "Exlity • You Matter"
    )

    # -------------------------
    # GEOFENCE
    # -------------------------
    GPS_WEAK = (
        "⚠️ GPS signal is weak.\n\n"
        "Please stand in an open area for a few seconds and try again."
    )

    GEOFENCE_FAR = (
        "🔴 You are far from your assigned site.\n\n"
        "Distance: {dist} meters\n"
        "Allowed: {radius} meters\n"
        "Move closer to the site entrance and retry."
    )

    # -------------------------
    # REMINDERS
    # -------------------------
    REMINDER_LOGIN = (
        "🔔 Reminder: Your shift started at {shift_start}.\n"
        "Please /login by sharing your location."
    )

    REMINDER_LOGIN_MANAGER = (
        "⚠️ {name} ({emp_id}) has not logged in; shift started at {shift_start}."
    )

    REMINDER_LOGOUT = (
        "🔔 Reminder: Your shift ended at {shift_end}.\n"
        "If you are done, please /logout."
    )

    REMINDER_LOGOUT_MANAGER = (
        "⚠️ {name} ({emp_id}) has not logged out; shift ended at {shift_end}."
    )

    # -------------------------
    # DAILY SUMMARY
    # -------------------------
    DAILY_SUMMARY = (
        "🧾 *Daily Summary*\n\n"
        "🏢 Site: {site}\n"
        "👤 Staff: {name}\n\n"
        "⏱ Shift: {shift_start} — {shift_end}\n"
        "➡️ Login: {login}\n"
        "⬅️ Logout: {logout}\n"
        "🟦 Worked: {hh}h {mm}m\n\n"
        "⏳ Late Login: {late_h}h {late_m}m\n"
        "🔻 Early Logout: {early_h}h {early_m}m\n"
        "🔼 Overtime: {ot_h}h {ot_m}m\n\n"
        "✨ Thank you for your work today 💙\n"
        "Exlity • You Matter"
    )

    # -------------------------
    # MENU
    # -------------------------
    MENU = (
        "📘 *Exlity Pulse Menu*\n\n"
        "🟢 Login\n"
        "🔴 Logout\n"
        "📍 My Site\n"
        "📘 How to Use\n"
        "💬 Support\n"
        "⭐ Feedback"
    )

    HOW_TO_USE = (
        "📘 *How to Use Exlity Pulse*\n\n"
        "1️⃣ Press /login at site\n"
        "2️⃣ Share your location\n"
        "3️⃣ Work your shift\n"
        "4️⃣ Press /logout at end\n"
        "5️⃣ Share location again\n\n"
        "If GPS is weak, stand in open area.\n"
        "Exlity • You Matter 💙"
    )

    SITE_DETAILS = (
        "📍 Your Assigned Site\n\n"
        "Site: {site_id} — {site_name}\n"
        "Radius: {radius} meters\n\n"
        "Login is allowed only inside this area."
    )

    # -------------------------
    # FEEDBACK
    # -------------------------
    FEEDBACK_GET = (
        "⭐ Share your feedback.\n"
        "Tell us how we can improve Exlity Pulse."
    )

    FEEDBACK_OK = (
        "🙏 Thank you! Your feedback helps us improve.\n"
        "Exlity • You Matter 💙"
    )

    # -------------------------
    # SUPPORT
    # -------------------------
    SUPPORT_GET = (
        "💬 Support\n\n"
        "Describe your issue clearly and we’ll assist you."
    )

    SUPPORT_OK = (
        "📩 Support request received.\n"
        "Our team or your supervisor will contact you soon."
    )

    # -------------------------
    # MANAGER TOOLS
    # -------------------------
    MANAGER_REASON_OK = (
        "📝 Reason saved for {emp_id}."
    )

    MANAGER_IGNORE_OK = (
        "🔕 Reminders stopped for {emp_id}."
    )

    # -------------------------
    # SYSTEM / ERROR
    # -------------------------
    SYS_ERROR = (
        "⚠️ System Error Detected\n"
        "We are working to resolve it."
    )

    SYS_AUTOHEAL = (
        "🔄 System Auto-Recovered\n"
        "All services are running normally."
    )
    SITE_NOT_ALLOWED = (
        "🚫 You are at *{site}* (Site: {site_id}).\n\n"
        "This site is not assigned to you.\n"
        "Allowed sites: {allowed}"
    )

    MYSITE_NONE = (
        "ℹ️ No assigned site found for your account.\n"
        "You can login at any configured site or contact your supervisor for assignment."
    )
