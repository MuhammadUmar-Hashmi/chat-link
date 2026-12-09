"""
server.py — ChatLink server entry point.

Local:    python server.py
Railway:  automatically uses $PORT environment variable
"""

import socket
import threading
import json
import os
from datetime import datetime

import db

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 5000))  # Railway sets $PORT, local defaults to 5000

print(f"[STARTUP] ChatLink server starting on {HOST}:{PORT}")
print(f"[STARTUP] DB path: {__import__('db').DB_PATH if not db.USE_POSTGRES else 'PostgreSQL'}")

# username (lowercase) -> socket connection
online_users: dict[str, socket.socket] = {}
online_lock = threading.Lock()


# ── helpers ──────────────────────────────────────────────────────────────────

def send_json(conn: socket.socket, payload: dict):
    """Serialize payload to JSON, append newline, send."""
    try:
        conn.sendall((json.dumps(payload) + "\n").encode("utf-8"))
    except Exception:
        pass


def broadcast_user_list():
    """Push updated user list (all registered + online status) to every connected client."""
    with online_lock:
        online  = set(online_users.keys())
        targets = {u: c for u, c in online_users.items()}
    all_users = db.get_all_users()
    for viewer, conn in targets.items():
        users_data = [
            {"username": u, "online": u in online}
            for u in all_users if u != viewer
        ]
        send_json(conn, {"type": "all_users", "users": users_data})


def timestamp() -> str:
    return datetime.now().strftime("%H:%M")


# ── per-client handlers ───────────────────────────────────────────────────────

def handle_register(conn: socket.socket, data: dict):
    username = data.get("username", "").strip()
    password = data.get("password", "")
    ok, reason = db.register_user(username, password)
    if ok:
        send_json(conn, {"type": "register_ok", "message": "Account created. You can now log in."})
        print(f"[REG]  New account: {username}")
    else:
        send_json(conn, {"type": "error", "message": reason})


def handle_login(conn: socket.socket, data: dict) -> str | None:
    """Returns the username string on success, None on failure."""
    username = data.get("username", "").strip().lower()
    password = data.get("password", "")
    ok, reason = db.check_login(username, password)
    if not ok:
        send_json(conn, {"type": "error", "message": reason})
        return None

    with online_lock:
        if username in online_users:
            send_json(conn, {"type": "error", "message": "Already logged in from another window."})
            return None
        online_users[username] = conn

    print(f"[LOGIN] {username} connected.")
    send_json(conn, {"type": "login_ok", "username": username})

    # Deliver any offline messages
    offline = db.get_offline_messages(username)
    ids = []
    for m in offline:
        send_json(conn, {
            "type": "private",
            "from": m["sender"],
            "text": m["text"],
            "ts":   str(m["sent_at"])[:16],   # "YYYY-MM-DD HH:MM"
            "offline": True,
        })
        ids.append(m["id"])
    if ids:
        db.mark_delivered(ids)
        print(f"[OFFLINE] Delivered {len(ids)} stored message(s) to {username}.")

    # Send full user list (all registered + online status) to this client
    handle_get_users(conn, username)
    # Broadcast updated status to everyone else
    broadcast_user_list()
    return username


def handle_private(sender: str, data: dict):
    to   = data.get("to", "").lower()
    text = data.get("text", "").strip()
    if not text:
        return

    with online_lock:
        target_conn = online_users.get(to)

    if target_conn:
        # Save as delivered immediately
        msg_id = db.save_delivered_message(sender, to, text)
        send_json(target_conn, {
            "type":   "private",
            "from":   sender,
            "text":   text,
            "ts":     timestamp(),
            "msg_id": msg_id,
        })
        # Tell sender it was delivered
        with online_lock:
            sender_conn = online_users.get(sender)
        if sender_conn:
            send_json(sender_conn, {
                "type":   "receipt",
                "status": "delivered",
                "msg_id": msg_id,
            })
    else:
        msg_id = db.save_message(sender, to, text)
        with online_lock:
            sender_conn = online_users.get(sender)
        if sender_conn:
            send_json(sender_conn, {
                "type":     "offline",
                "username": to,
                "message":  f"{to} is offline. Message saved.",
                "msg_id":   msg_id,
            })


def handle_get_history(conn: socket.socket, username: str, data: dict):
    peer = data.get("with", "").lower()
    if not peer:
        return
    messages = db.get_history(username, peer, limit=50)
    payload = []
    for m in messages:
        deleted = bool(m.get("deleted_by"))
        payload.append({
            "from":       m["sender"],
            "text":       "🗑 This message was deleted" if deleted else m["text"],
            "ts":         str(m["sent_at"])[:16],
            "sent_by_me": m["sender"] == username,
            "msg_id":     m["id"],
            "deleted":    deleted,
        })
    send_json(conn, {"type": "history", "with": peer, "messages": payload})


def handle_typing(sender: str, data: dict):
    to = data.get("to", "").lower()
    with online_lock:
        target = online_users.get(to)
    if target:
        send_json(target, {"type": "typing", "from": sender})


def handle_get_users(conn: socket.socket, username: str):
    """Send the full user list (all registered) with online status."""
    all_users = db.get_all_users()
    with online_lock:
        online = set(online_users.keys())
    users_data = []
    for u in all_users:
        if u != username:
            users_data.append({"username": u, "online": u in online})
    send_json(conn, {"type": "all_users", "users": users_data})


def handle_disconnect(username: str | None):
    if username is None:
        return
    with online_lock:
        online_users.pop(username, None)
    print(f"[DISC]  {username} disconnected.")
    broadcast_user_list()


# ── per-client thread ─────────────────────────────────────────────────────────

def client_thread(conn: socket.socket, addr):
    print(f"[CONN]  New connection from {addr}")
    username = None
    buffer = ""

    try:
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            buffer += chunk.decode("utf-8")

            # Split on newline to recover individual JSON messages
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    send_json(conn, {"type": "error", "message": "Invalid message format."})
                    continue

                msg_type = data.get("type")

                if msg_type == "register":
                    handle_register(conn, data)
                elif msg_type == "login":
                    if username is None:
                        username = handle_login(conn, data)
                    else:
                        send_json(conn, {"type": "error", "message": "Already logged in."})
                elif msg_type == "private":
                    if username:
                        handle_private(username, data)
                    else:
                        send_json(conn, {"type": "error", "message": "Not logged in."})
                elif msg_type == "get_history":
                    if username:
                        handle_get_history(conn, username, data)
                    else:
                        send_json(conn, {"type": "error", "message": "Not logged in."})
                elif msg_type == "read_receipt":
                    if username:
                        peer = data.get("with", "").lower()
                        if peer:
                            db.mark_read(sender=peer, receiver=username)
                            with online_lock:
                                peer_conn = online_users.get(peer)
                            if peer_conn:
                                send_json(peer_conn, {
                                    "type":   "receipt",
                                    "status": "read",
                                    "with":   username,
                                })
                elif msg_type == "delete_message":
                    if username:
                        msg_id = data.get("msg_id")
                        if msg_id:
                            ok, reason = db.delete_message(msg_id, username)
                            if ok:
                                # Notify both sender and receiver to update their UI
                                peer = data.get("peer", "").lower()
                                for u in [username, peer]:
                                    with online_lock:
                                        uc = online_users.get(u)
                                    if uc:
                                        send_json(uc, {
                                            "type":   "message_deleted",
                                            "msg_id": msg_id,
                                        })
                            else:
                                send_json(conn, {"type": "error", "message": reason})
                elif msg_type == "get_all_users":
                    if username:
                        handle_get_users(conn, username)
                elif msg_type == "typing":
                    if username:
                        handle_typing(username, data)
                elif msg_type == "ping":
                    send_json(conn, {"type": "pong"})
                else:
                    send_json(conn, {"type": "error", "message": f"Unknown message type: {msg_type}"})

    except (ConnectionResetError, ConnectionAbortedError, OSError):
        pass
    finally:
        conn.close()
        handle_disconnect(username)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    db.init_db()

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((HOST, PORT))
    server_sock.listen(20)

    print(f"[SERVER] ChatLink server listening on {HOST}:{PORT}")
    print("[SERVER] Press Ctrl+C to stop.\n")

    try:
        while True:
            conn, addr = server_sock.accept()
            t = threading.Thread(target=client_thread, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down.")
    finally:
        server_sock.close()


if __name__ == "__main__":
    main()
