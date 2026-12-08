"""
server_ngrok.py — ChatLink server with ngrok tunnel.

Use this instead of server.py when you want friends on OTHER networks
(different Wi-Fi, mobile data, home) to connect.

Requirements
────────────
1. Free ngrok account: https://ngrok.com  (sign up takes 30 seconds)
2. Copy your authtoken from: https://dashboard.ngrok.com/get-started/your-authtoken
3. Paste it below where it says NGROK_AUTHTOKEN = "..."
4. Run:  python server_ngrok.py

What happens
────────────
• Server starts on port 5000 as normal
• ngrok opens a public TCP tunnel — gives you an address like:
      tcp://6.tcp.ngrok.io:12345
• Your friends put  6.tcp.ngrok.io  as the server IP
  and  12345  as the port in their ChatLink client
• Works from any network, any city, over mobile data

Free tier limits: 1 tunnel, up to 40 connections/min — plenty for a demo.

HOW TO GIVE THE ADDRESS TO FRIENDS
───────────────────────────────────
When you run this script it prints:

    ╔══════════════════════════════════════════╗
    ║  Share this with your friends:           ║
    ║  Host : 6.tcp.ngrok.io                   ║
    ║  Port : 12345                            ║
    ╚══════════════════════════════════════════╝

They type those values into the IP and Port fields in ChatLink.
(The login screen shows the IP field whenever the IP is not a LAN address.)
"""

import sys
import os

# ── ngrok authtoken ───────────────────────────────────────────────────────────
# Get yours free at: https://dashboard.ngrok.com/get-started/your-authtoken
NGROK_AUTHTOKEN = "YOUR_NGROK_AUTHTOKEN_HERE"
# ─────────────────────────────────────────────────────────────────────────────

PORT = 5000


def start_tunnel():
    if NGROK_AUTHTOKEN == "YOUR_NGROK_AUTHTOKEN_HERE":
        print("\n" + "═" * 54)
        print("  ERROR: You have not set your ngrok authtoken.")
        print()
        print("  Steps:")
        print("  1. Go to https://ngrok.com and create a free account")
        print("  2. Go to https://dashboard.ngrok.com/get-started/your-authtoken")
        print("  3. Copy the token")
        print("  4. Open server_ngrok.py and paste it where it says:")
        print('     NGROK_AUTHTOKEN = "YOUR_NGROK_AUTHTOKEN_HERE"')
        print("═" * 54 + "\n")
        sys.exit(1)

    try:
        from pyngrok import ngrok, conf
    except ImportError:
        print("\nERROR: pyngrok not installed.")
        print("Run:  pip install pyngrok")
        sys.exit(1)

    # Set the authtoken
    conf.get_default().auth_token = NGROK_AUTHTOKEN

    # Open a TCP tunnel on port 5000
    print("[NGROK] Opening tunnel...")
    tunnel = ngrok.connect(PORT, "tcp")
    public_url = tunnel.public_url          # e.g. "tcp://6.tcp.ngrok.io:12345"

    # Parse host and port from the URL
    # format:  tcp://HOST:PORT
    address    = public_url.replace("tcp://", "")
    host, port = address.rsplit(":", 1)

    print()
    print("╔" + "═" * 50 + "╗")
    print("║  ✅  Tunnel is OPEN — share this with friends:   ║")
    print("║                                                  ║")
    print(f"║  Host : {host:<41}║")
    print(f"║  Port : {port:<41}║")
    print("║                                                  ║")
    print("║  They enter these in the ChatLink login screen   ║")
    print("╚" + "═" * 50 + "╝")
    print()

    return host, int(port)


if __name__ == "__main__":
    # Start the ngrok tunnel first
    ng_host, ng_port = start_tunnel()

    # Now start the actual ChatLink server (same code as server.py)
    # We import and run it directly so there is no code duplication
    sys.path.insert(0, os.path.dirname(__file__))
    import db
    import socket
    import threading
    import json
    from datetime import datetime

    db.init_db()

    online_users: dict = {}
    online_lock = threading.Lock()

    def send_json(conn, payload):
        try:
            conn.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        except Exception:
            pass

    def broadcast_user_list():
        with online_lock:
            users   = list(online_users.keys())
            targets = list(online_users.values())
        msg = {"type": "users", "online": users}
        for conn in targets:
            send_json(conn, msg)

    def timestamp():
        return datetime.now().strftime("%H:%M")

    def handle_register(conn, data):
        ok, reason = db.register_user(
            data.get("username", "").strip(),
            data.get("password", ""))
        if ok:
            send_json(conn, {"type": "register_ok",
                             "message": "Account created. You can now log in."})
            print(f"[REG]   {data.get('username')}")
        else:
            send_json(conn, {"type": "error", "message": reason})

    def handle_login(conn, data):
        username = data.get("username", "").strip().lower()
        password = data.get("password", "")
        ok, reason = db.check_login(username, password)
        if not ok:
            send_json(conn, {"type": "error", "message": reason})
            return None
        with online_lock:
            if username in online_users:
                send_json(conn, {"type": "error",
                                 "message": "Already logged in from another window."})
                return None
            online_users[username] = conn
        print(f"[LOGIN] {username}")
        send_json(conn, {"type": "login_ok", "username": username})
        offline = db.get_offline_messages(username)
        ids = []
        for m in offline:
            send_json(conn, {"type": "private", "from": m["sender"],
                             "text": m["text"], "ts": m["sent_at"][:16],
                             "offline": True})
            ids.append(m["id"])
        if ids:
            db.mark_delivered(ids)
        broadcast_user_list()
        return username

    def handle_private(sender, data):
        to   = data.get("to", "").lower()
        text = data.get("text", "").strip()
        if not text:
            return
        with online_lock:
            target = online_users.get(to)
        if target:
            send_json(target, {"type": "private", "from": sender,
                               "text": text, "ts": timestamp()})
        else:
            db.save_message(sender, to, text)
            with online_lock:
                sc = online_users.get(sender)
            if sc:
                send_json(sc, {"type": "offline", "username": to,
                               "message": f"{to} is offline. Message saved."})

    def handle_disconnect(username):
        if not username:
            return
        with online_lock:
            online_users.pop(username, None)
        print(f"[DISC]  {username}")
        broadcast_user_list()

    def client_thread(conn, addr):
        print(f"[CONN]  {addr}")
        username = None
        buffer   = ""
        try:
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        send_json(conn, {"type": "error",
                                         "message": "Invalid format."})
                        continue
                    t = data.get("type")
                    if t == "register":
                        handle_register(conn, data)
                    elif t == "login":
                        if not username:
                            username = handle_login(conn, data)
                        else:
                            send_json(conn, {"type": "error",
                                             "message": "Already logged in."})
                    elif t == "private":
                        if username:
                            handle_private(username, data)
                    else:
                        send_json(conn, {"type": "error",
                                         "message": f"Unknown type: {t}"})
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            conn.close()
            handle_disconnect(username)

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", PORT))
    srv.listen(20)
    print(f"[SERVER] Listening on 0.0.0.0:{PORT}")
    print("[SERVER] Press Ctrl+C to stop.\n")

    try:
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=client_thread,
                             args=(conn, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("\n[SERVER] Stopped.")
    finally:
        srv.close()
        try:
            from pyngrok import ngrok
            ngrok.kill()
        except Exception:
            pass
