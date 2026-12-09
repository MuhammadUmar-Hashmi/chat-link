"""
db.py — database layer for ChatLink.

Automatically uses PostgreSQL when DATABASE_URL env var is set (Railway),
falls back to SQLite for local development (Windows/Linux without DATABASE_URL).
"""

import os
import sys
import hashlib
from datetime import datetime

DATABASE_URL = os.environ.get("DATABASE_URL", "")

# ── backend detection ─────────────────────────────────────────────────────────
USE_POSTGRES = bool(DATABASE_URL)

if USE_POSTGRES:
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        print("[DB] psycopg2 not installed. Run: pip install psycopg2-binary")
        sys.exit(1)
else:
    import sqlite3
    if sys.platform == "win32":
        DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chatlink.db")
    else:
        DB_PATH = "/tmp/chatlink.db"


# ── connection ────────────────────────────────────────────────────────────────

def _connect():
    if USE_POSTGRES:
        conn = psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)
        return conn
    else:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn


def _ph():
    """Parameter placeholder — %s for Postgres, ? for SQLite."""
    return "%s" if USE_POSTGRES else "?"


def _ex(conn, sql: str, params=()):
    """Execute a statement, return cursor."""
    sql = sql.replace("?", _ph())
    cur = conn.cursor()
    cur.execute(sql, params)
    return cur


def _fetchall(conn, sql: str, params=()):
    sql = sql.replace("?", _ph())
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    return [dict(r) for r in rows]


def _fetchone(conn, sql: str, params=()):
    sql = sql.replace("?", _ph())
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    cur.close()
    return dict(row) if row else None


# ── schema ────────────────────────────────────────────────────────────────────

def init_db():
    conn = _connect()
    cur = conn.cursor()

    if USE_POSTGRES:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            SERIAL PRIMARY KEY,
                username      TEXT    UNIQUE NOT NULL,
                password_hash TEXT    NOT NULL,
                created_at    TIMESTAMP DEFAULT NOW()
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id         SERIAL PRIMARY KEY,
                sender     TEXT NOT NULL,
                receiver   TEXT NOT NULL,
                text       TEXT NOT NULL,
                sent_at    TIMESTAMP DEFAULT NOW(),
                delivered  INTEGER DEFAULT 0,
                read_at    TIMESTAMP DEFAULT NULL,
                deleted_by TEXT DEFAULT NULL
            )
        """)
        # Add columns that may be missing from older schema
        for col, definition in [
            ("read_at",    "TIMESTAMP DEFAULT NULL"),
            ("deleted_by", "TEXT DEFAULT NULL"),
        ]:
            try:
                cur.execute(f"ALTER TABLE messages ADD COLUMN {col} {definition}")
            except Exception:
                conn.rollback()
    else:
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
                read_at    TEXT DEFAULT NULL,
                deleted_by TEXT DEFAULT NULL
            );
        """)
        for col, definition in [
            ("read_at",    "TEXT DEFAULT NULL"),
            ("deleted_by", "TEXT DEFAULT NULL"),
        ]:
            try:
                cur.execute(f"ALTER TABLE messages ADD COLUMN {col} {definition}")
            except Exception:
                pass

    conn.commit()
    conn.close()
    backend = "PostgreSQL" if USE_POSTGRES else f"SQLite ({DB_PATH if not USE_POSTGRES else ''})"
    print(f"[DB] Database ready — {backend}")


# ── password helpers ──────────────────────────────────────────────────────────

def _hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk   = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260_000)
    return salt.hex() + ":" + dk.hex()


def _verify_password(password: str, stored: str) -> bool:
    salt_hex, dk_hex = stored.split(":", 1)
    salt = bytes.fromhex(salt_hex)
    dk   = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260_000)
    return dk.hex() == dk_hex


# ── users ─────────────────────────────────────────────────────────────────────

def register_user(username: str, password: str) -> tuple[bool, str]:
    if not username or not password:
        return False, "Username and password cannot be empty."
    if len(username) > 32:
        return False, "Username too long (max 32 characters)."
    conn = _connect()
    try:
        _ex(conn, "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username.lower(), _hash_password(password)))
        conn.commit()
        return True, "ok"
    except Exception as e:
        conn.rollback()
        if "unique" in str(e).lower() or "UNIQUE" in str(e):
            return False, "Username already taken."
        return False, str(e)
    finally:
        conn.close()


def check_login(username: str, password: str) -> tuple[bool, str]:
    conn = _connect()
    try:
        row = _fetchone(conn, "SELECT password_hash FROM users WHERE username = ?",
                        (username.lower(),))
        if row is None:
            return False, "Username not found."
        if not _verify_password(password, row["password_hash"]):
            return False, "Wrong password."
        return True, "ok"
    finally:
        conn.close()


def get_all_users() -> list[str]:
    """Return all registered usernames sorted alphabetically."""
    conn = _connect()
    try:
        rows = _fetchall(conn, "SELECT username FROM users ORDER BY username ASC")
        return [r["username"] for r in rows]
    finally:
        conn.close()


# ── messages ──────────────────────────────────────────────────────────────────

def save_message(sender: str, receiver: str, text: str) -> int:
    conn = _connect()
    try:
        if USE_POSTGRES:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO messages (sender, receiver, text, delivered) VALUES (%s,%s,%s,0) RETURNING id",
                (sender, receiver, text))
            msg_id = cur.fetchone()["id"]
        else:
            cur = _ex(conn, "INSERT INTO messages (sender, receiver, text, delivered) VALUES (?,?,?,0)",
                      (sender, receiver, text))
            msg_id = cur.lastrowid
        conn.commit()
        return msg_id
    finally:
        conn.close()


def save_delivered_message(sender: str, receiver: str, text: str) -> int:
    conn = _connect()
    try:
        if USE_POSTGRES:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO messages (sender, receiver, text, delivered) VALUES (%s,%s,%s,1) RETURNING id",
                (sender, receiver, text))
            msg_id = cur.fetchone()["id"]
        else:
            cur = _ex(conn, "INSERT INTO messages (sender, receiver, text, delivered) VALUES (?,?,?,1)",
                      (sender, receiver, text))
            msg_id = cur.lastrowid
        conn.commit()
        return msg_id
    finally:
        conn.close()


def get_offline_messages(username: str) -> list[dict]:
    conn = _connect()
    try:
        return _fetchall(conn,
            "SELECT id, sender, text, sent_at FROM messages "
            "WHERE receiver = ? AND delivered = 0 ORDER BY id ASC",
            (username.lower(),))
    finally:
        conn.close()


def mark_delivered(message_ids: list[int]):
    if not message_ids:
        return
    conn = _connect()
    try:
        for mid in message_ids:
            _ex(conn, "UPDATE messages SET delivered = 1 WHERE id = ?", (mid,))
        conn.commit()
    finally:
        conn.close()


def get_history(user_a: str, user_b: str, limit: int = 50) -> list[dict]:
    conn = _connect()
    try:
        rows = _fetchall(conn,
            """
            SELECT id, sender, receiver, text, sent_at, deleted_by
            FROM messages
            WHERE ((sender = ? AND receiver = ?) OR (sender = ? AND receiver = ?))
              AND delivered = 1
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_a, user_b, user_b, user_a, limit))
        return list(reversed(rows))
    finally:
        conn.close()


def mark_read(sender: str, receiver: str):
    conn = _connect()
    try:
        _ex(conn,
            "UPDATE messages SET read_at = ? WHERE sender = ? AND receiver = ? AND read_at IS NULL",
            (datetime.now().isoformat(), sender, receiver))
        conn.commit()
    finally:
        conn.close()


def delete_message(msg_id: int, requesting_user: str) -> tuple[bool, str]:
    """
    Soft-delete a message — sets deleted_by to the requesting user.
    Only the sender can delete their own message.
    Returns (True, "ok") or (False, reason).
    """
    conn = _connect()
    try:
        row = _fetchone(conn, "SELECT sender, deleted_by FROM messages WHERE id = ?", (msg_id,))
        if row is None:
            return False, "Message not found."
        if row["sender"] != requesting_user:
            return False, "You can only delete your own messages."
        if row["deleted_by"]:
            return False, "Message already deleted."
        _ex(conn, "UPDATE messages SET deleted_by = ? WHERE id = ?",
            (requesting_user, msg_id))
        conn.commit()
        return True, "ok"
    finally:
        conn.close()
