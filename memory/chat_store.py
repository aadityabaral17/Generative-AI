"""
memory/chat_store.py
---------------------
Persistence for the web interface's conversation history (Step 1 —
session-based conversation history, kept across restarts).

The console app holds history in a list for the lifetime of the process.
The browser needs more than that: reloading the page or restarting the
server should not wipe the conversation. Sessions are written to a single
JSON file, keyed by a session id the browser generates and stores.

Shape on disk:
    {"<session_id>": [{"role": "user", "content": "..."}, ...]}

The system message is not stored — it is re-applied from the active role on
every request, so changing role affects the whole conversation rather than
leaving a stale instruction baked into the saved history.
"""

import json
import os
import tempfile
import threading

SESSIONS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "chat_sessions.json"
)

# A single local user won't realistically exceed this; the cap just stops an
# abandoned-session id from growing the file without bound.
MAX_SESSIONS = 50

_file_lock = threading.Lock()


def load_sessions() -> dict:
    """
    Loads saved sessions. Returns an empty dict if the file is missing or
    corrupt — a damaged history file should cost the user their transcript,
    not prevent the app from starting.
    """
    if not os.path.exists(SESSIONS_PATH):
        return {}
    try:
        with open(SESSIONS_PATH, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (json.JSONDecodeError, OSError):
        return {}

    if not isinstance(data, dict):
        return {}
    return {
        key: value for key, value in data.items()
        if isinstance(value, list)
    }


def save_sessions(sessions: dict) -> None:
    """
    Writes sessions to disk atomically, dropping the system message from
    each. The temp-file-then-replace dance keeps a crash mid-write from
    leaving a truncated file that would fail to parse on next start.
    """
    trimmed = {
        key: [m for m in messages if m.get("role") != "system"]
        for key, messages in list(sessions.items())[-MAX_SESSIONS:]
    }

    with _file_lock:
        os.makedirs(os.path.dirname(SESSIONS_PATH), exist_ok=True)
        directory = os.path.dirname(SESSIONS_PATH)
        handle = tempfile.NamedTemporaryFile(
            "w", dir=directory, delete=False, encoding="utf-8", suffix=".tmp"
        )
        try:
            with handle:
                json.dump(trimmed, handle, indent=2)
            os.replace(handle.name, SESSIONS_PATH)
        except Exception:
            if os.path.exists(handle.name):
                os.unlink(handle.name)
            raise


def get_messages(sessions: dict, session_id: str) -> list:
    """Returns the visible (non-system) messages for one session."""
    return [
        m for m in sessions.get(session_id, [])
        if m.get("role") != "system"
    ]


if __name__ == "__main__":
    print("=== Chat Store Demo ===\n")
    demo = {
        "demo-session": [
            {"role": "system", "content": "(should not be persisted)"},
            {"role": "user", "content": "What is a transformer?"},
            {"role": "assistant", "content": "A neural network architecture..."},
        ]
    }
    save_sessions(demo)
    loaded = load_sessions()
    print("Saved to:", os.path.normpath(SESSIONS_PATH))
    print("Reloaded:", json.dumps(loaded, indent=2))
    print("Visible messages:", len(get_messages(loaded, "demo-session")))
