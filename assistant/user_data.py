"""
"Delete my data": erase one user's saved data from every per-user store,
including the rotating JSON backups, so a deletion request actually removes it.

Per-user stores are JSON documents keyed by the session user id (watchlist,
notes, entry zones, theses, demo portfolio, screener history) plus one chat
file per user under CONVERSATION_DIR.
"""
import json
import os

from . import storage, watchlist, watchlist_extras, research, simulation, conversation
from .screener import history as screener_history
from .config import (
    WATCHLIST_PATH, WATCHLIST_NOTES_PATH, WATCHLIST_ENTRY_ZONES_PATH,
    RESEARCH_THESIS_PATH, SIMULATION_PATH, SCREENER_HISTORY_PATH, CONVERSATION_DIR,
)

# (path, the lock its owning module uses for read-modify-write)
_STORES = [
    (WATCHLIST_PATH, watchlist._lock),
    (WATCHLIST_NOTES_PATH, watchlist_extras._lock),
    (WATCHLIST_ENTRY_ZONES_PATH, watchlist_extras._lock),
    (RESEARCH_THESIS_PATH, research._lock),
    (SIMULATION_PATH, simulation._lock),
    (SCREENER_HISTORY_PATH, screener_history._lock),
]


def _scrub_backups(path, uid):
    for backup in storage._backups_for(path):
        try:
            with open(backup, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and uid in data:
                data.pop(uid)
                with open(backup, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
        except (OSError, ValueError):
            continue


def delete_user_data(user_id):
    """Remove everything stored for `user_id`. Returns the stores that held data."""
    uid = str(user_id)
    removed = []
    for path, lock in _STORES:
        with lock:
            data = storage.load_json(path)
            if isinstance(data, dict) and uid in data:
                data.pop(uid)
                storage.save_json(path, data)
                removed.append(os.path.basename(path))
        _scrub_backups(path, uid)

    chat_file = os.path.join(CONVERSATION_DIR, f"{uid}.json")
    with conversation._ctx_lock:
        conversation._contexts.pop(uid, None)
    if os.path.exists(chat_file):
        os.remove(chat_file)
        removed.append("chat history")
    return removed
