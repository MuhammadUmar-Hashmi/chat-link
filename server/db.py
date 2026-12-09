"""
db.py — all SQLite operations for ChatLink server.
The database file is created automatically on first run.
"""

import sqlite3
import hashlib
import os
from datetime import datetime

import sys

# On Railway/Linux the working directory may be read-only.
# Use /tmp for the database on Linux, local directory on Windows.
if sys.platform == "win32":
    DB_PATH = os.path.join(os.path.dirname(__file__), "chatlink.db")
else:
    DB_PATH = "/tmp/chatlink.db"


def _connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist yet. Safe to call on existing DB."""
    conn = _connect()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    UNIQUE NOT NULL,
            password_hash TEXT    NOT NULL,
            created_at    TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS messages (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            sender     TEXT NOT NULL,
            receiver   TEXT NOT NULL,
            text       TEXT NOT NULL,
            sent_at    TEXT DEFAULT (datetime('now')),
            delivered  INTEGER DEFAULT 0,
            read_at    TEXT DEFAULT NULL
        );
    """)
    # Add read_at to existing databases that predate this column
    try:
        cur.execute("ALTER TABLE messages ADD COLUMN read_at TEXT DEFAULT NULL")
        conn.commit()
    except Exception:
        pass  # column already exists
    conn.commit()
    conn.close()
    print("[DB] Database ready.")


def _hash_password(password: str) -> str:
    """PBKDF2-HMAC-SHA256 with a random salt, stored as salt:hash (hex)."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260_000)
    return salt.hex() + ":" + dk.hex()


def _verify_password(password: str, stored: str) -> bool:
    salt_hex, dk_hex = stored.split(":", 1)
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260_000)
    return dk.hex() == dk_hex


def register_user(username: str, password: str) -> tuple[bool, str]:
    """
    Returns (True, "ok") on success.
    Returns (False, reason) if the username is taken or input is bad.
    """
    if not username or not password:
        return False, "Username and password cannot be empty."
    if len(username) > 32:
        return False, "Username too long (max 32 characters)."
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username.lower(), _hash_password(password)),
        )
        conn.commit()
        return True, "ok"
    except sqlite3.IntegrityError:
        return False, "Username already taken."
    finally:
        conn.close()


def check_login(username: str, password: str) -> tuple[bool, str]:
    """
    Returns (True, "ok") on success.
    Returns (False, reason) on failure.
    """
    conn = _connect()
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username.lower(),),
        ).fetchone()
        if row is None:
            return False, "Username not found."
        if not _verify_password(password, row["password_hash"]):
            return False, "Wrong password."
        return True, "ok"
    finally:
        conn.close()


def save_message(sender: str, receiver: str, text: str) -> int:
    """Save a message that could not be delivered (offline receiver). Returns message id."""
    conn = _connect()
    cur = conn.execute(
        "INSERT INTO messages (sender, receiver, text, delivered) VALUES (?, ?, ?, 0)",
        (sender, receiver, text),
    )
    conn.commit()
    msg_id = cur.lastrowid
    conn.close()
    return msg_id


def save_delivered_message(sender: str, receiver: str, text: str) -> int:
    """Save a message that was delivered live. Returns the new message id."""
    conn = _connect()
    cur = conn.execute(
        "INSERT INTO messages (sender, receiver, text, delivered) VALUES (?, ?, ?, 1)",
        (sender, receiver, text),
    )
    conn.commit()
    msg_id = cur.lastrowid
    conn.close()
    return msg_id


def get_offline_messages(username: str) -> list[dict]:
    """Return all undelivered messages for username, oldest first."""
    conn = _connect()
    rows = conn.execute(
        "SELECT id, sender, text, sent_at FROM messages "
        "WHERE receiver = ? AND delivered = 0 ORDER BY id ASC",
        (username.lower(),),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_delivered(message_ids: list[int]):
    """Mark a list of message IDs as delivered."""
    if not message_ids:
        return
    conn = _connect()
    conn.executemany(
        "UPDATE messages SET delivered = 1 WHERE id = ?",
        [(mid,) for mid in message_ids],
    )
    conn.commit()
    conn.close()


def get_history(user_a: str, user_b: str, limit: int = 50) -> list[dict]:
    """Return the last `limit` messages between two users, oldest first."""
    conn = _connect()
    rows = conn.execute(
        """
        SELECT id, sender, receiver, text, sent_at
        FROM messages
        WHERE ((sender = ? AND receiver = ?) OR (sender = ? AND receiver = ?))
          AND delivered = 1
        ORDER BY id DESC
        LIMIT ?
        """,
        (user_a, user_b, user_b, user_a, limit),
    ).fetchall()
    conn.close()
    return list(reversed([dict(r) for r in rows]))


def mark_read(sender: str, receiver: str):
    """Mark all messages from sender to receiver as read (set read_at)."""
    conn = _connect()
    conn.execute(
        """
        UPDATE messages SET read_at = datetime('now')
        WHERE sender = ? AND receiver = ? AND read_at IS NULL
        """,
        (sender, receiver),
    )
    conn.commit()
    conn.close()
