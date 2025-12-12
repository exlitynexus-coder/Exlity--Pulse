# memory_engine.py
import os
import json
from datetime import datetime, timedelta
from typing import List, Dict

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
MEM_DIR = os.path.join(BASE_DIR, "data", "memory")
os.makedirs(MEM_DIR, exist_ok=True)

MEM_FILE = os.path.join(MEM_DIR, "reminders.json")

def _load_all():
    if not os.path.exists(MEM_FILE):
        return {}
    with open(MEM_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_all(data):
    with open(MEM_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def add_reminder(user_chat_id: str, text: str, when_iso: str):
    """
    Add a reminder entry.
    when_iso should be an ISO datetime string (UTC or local depending on your use).
    """
    all_data = _load_all()
    user_rem = all_data.get(str(user_chat_id), [])
    user_rem.append({"text": text, "when": when_iso, "created": datetime.now().isoformat(), "done": False})
    all_data[str(user_chat_id)] = user_rem
    _save_all(all_data)
    return True

def get_reminders(user_chat_id: str):
    all_data = _load_all()
    return all_data.get(str(user_chat_id), [])

def pop_due_reminders(now_iso: str):
    """
    For job-queue use: return list of (chat_id, reminder_text) for reminders due at or before now_iso.
    This also marks them done.
    """
    now = datetime.fromisoformat(now_iso)
    all_data = _load_all()
    result = []
    changed = False
    for chat_id, rems in all_data.items():
        for r in rems:
            if not r.get("done") and datetime.fromisoformat(r["when"]) <= now:
                result.append((chat_id, r["text"]))
                r["done"] = True
                changed = True
    if changed:
        _save_all(all_data)
    return result
