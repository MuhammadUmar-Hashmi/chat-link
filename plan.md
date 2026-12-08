# ChatLink — Executable Build Plan

## What we are building

Two separate programs:

1. **`server.py`** — runs on one laptop, stays on, never needs a GUI. Acts as the message router and database keeper.
2. **`client.py`** — runs on every other laptop. Gets packaged into a single `ChatLink.exe` using PyInstaller so no one needs Python installed.

---

## Folder Structure

```
ChatLink/
├── server/
│   ├── server.py          # entry point — run this on the server laptop
│   ├── db.py              # all SQLite logic (users, messages)
│   └── chatlink.db        # auto-created on first run
├── client/
│   ├── client.py          # entry point — this becomes ChatLink.exe
│   ├── config.py          # SERVER_IP and PORT live here (edit before packaging)
│   └── gui/
│       ├── login.py       # Login / Register screen
│       ├── userlist.py    # Online users panel
│       └── chat.py        # Chat window
├── protocol.py            # shared message-building helpers (copied into both)
├── requirements.txt       # only pyinstaller (stdlib covers everything else)
└── plan.md                # this file
```

---

## Protocol (the exact JSON messages)

Every message is one JSON line ending with `\n`. That newline is the frame boundary — TCP does not give us one for free.

```
Client → Server
  {"type": "register", "username": "ali",  "password": "abc123"}
  {"type": "login",    "username": "ali",  "password": "abc123"}
  {"type": "private",  "to": "sara",       "text": "Hi"}

Server → Client
  {"type": "login_ok", "username": "ali"}
  {"type": "error",    "message": "Wrong password"}
  {"type": "users",    "online": ["sara", "bilal"]}
  {"type": "private",  "from": "ali",      "text": "Hi", "ts": "14:02"}
  {"type": "offline",  "username": "sara"}
  {"type": "delivered","to": "sara"}
```

---

## Database Schema (SQLite, server-side only)

```sql
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    UNIQUE NOT NULL,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    DEFAULT (datetime('now'))
);

CREATE TABLE messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    sender     TEXT NOT NULL,
    receiver   TEXT NOT NULL,
    text       TEXT NOT NULL,
    sent_at    TEXT DEFAULT (datetime('now')),
    delivered  INTEGER DEFAULT 0
);
```

Passwords are stored as `bcrypt` hashes (or `hashlib.pbkdf2_hmac` if we want zero extra dependencies).

---

## Build Phases

### Phase 1 — Server Core (no GUI, pure logic)
**Files:** `server/db.py`, `server/server.py`

Tasks:
- [ ] `db.py`: `init_db()`, `register_user()`, `check_login()`, `save_message()`, `get_offline_messages()`, `mark_delivered()`
- [ ] `server.py`: bind TCP socket on port 5000, `accept()` loop, spawn one thread per client
- [ ] Per-client thread: read lines, parse JSON, dispatch to handlers
- [ ] Handlers: `handle_register`, `handle_login`, `handle_private`, `handle_disconnect`
- [ ] In-memory dict `online_users = { username: conn }` protected by a `threading.Lock`
- [ ] On login: flush any stored offline messages to that client
- [ ] On disconnect: remove from `online_users`, broadcast updated `users` list to everyone

Completion test: connect with raw `telnet 127.0.0.1 5000`, type JSON manually, confirm responses.

---

### Phase 2 — Client GUI
**Files:** `client/gui/login.py`, `client/gui/userlist.py`, `client/gui/chat.py`, `client/client.py`

Tasks:
- [ ] `login.py`: two text fields (username, password), Register and Login buttons, error label
- [ ] `client.py`: on Login click → send `login` JSON → wait for `login_ok` or `error` → switch frame
- [ ] Background receiver thread: reads lines from socket, puts parsed JSON into `queue.Queue`
- [ ] `after(100, poll_queue)` loop in Tkinter: drains the queue and routes each message to the right handler
- [ ] `userlist.py`: `Listbox` of online users, clicking one opens a chat window for that user
- [ ] `chat.py`: scrollable message area (`Text` widget, disabled), input box, Send button
- [ ] On Send: build `private` JSON, send to server
- [ ] On incoming `private`: find or create the matching chat window, append the message
- [ ] On incoming `users`: refresh the online list
- [ ] On incoming `offline`: show a system note in the chat window ("Sara is offline. Message saved.")

Completion test: two terminals on the same machine, both running `client.py` pointed at `127.0.0.1`.

---

### Phase 3 — Multi-Laptop Test
Tasks:
- [ ] Find the server laptop's LAN IP: `ipconfig` → look for the IPv4 under the active adapter (e.g. `192.168.1.10`)
- [ ] Edit `client/config.py`: set `SERVER_IP = "192.168.1.10"` and `PORT = 5000`
- [ ] On the server laptop: open Windows Firewall → allow inbound TCP on port 5000 (or temporarily disable firewall)
- [ ] Run `server.py` on the server laptop
- [ ] Run `client.py` on two other laptops on the same Wi-Fi
- [ ] Register accounts, log in, exchange messages
- [ ] Open Wireshark on the server laptop, filter `tcp.port == 5000`, capture a conversation

---

### Phase 4 — Package into `.exe`
**Requirement:** PyInstaller installed on the build machine (`pip install pyinstaller`)

Tasks:
- [ ] From the `client/` folder, run:
  ```
  pyinstaller --onefile --windowed --name ChatLink client.py
  ```
- [ ] The output is `client/dist/ChatLink.exe` — one self-contained file, ~10 MB
- [ ] Test: copy `ChatLink.exe` to a machine that has no Python installed, double-click, confirm it works
- [ ] If the server IP changes between builds, edit `config.py` and re-run PyInstaller

> `--onefile` bundles everything into a single executable.  
> `--windowed` suppresses the black console window behind the GUI.

---

### Phase 5 — Offline Message Delivery
Tasks:
- [ ] Server: when target user is offline, call `db.save_message()` with `delivered=0`
- [ ] Server: return `{"type": "offline", "username": "sara"}` to the sender
- [ ] Server: on login, call `db.get_offline_messages(username)`, send each as a `private` message, then call `db.mark_delivered()`
- [ ] Client: offline messages arrive exactly like live messages — no extra handling needed

---

### Phase 6 — Polish and Demo Prep
Tasks:
- [ ] Add timestamps to every message (`datetime.now().strftime("%H:%M")`)
- [ ] Scroll chat window to bottom automatically on new message
- [ ] Show "(offline)" next to usernames in the list who are not connected (optional: different color)
- [ ] Handle the server going down: client catches `ConnectionResetError`, shows "Connection lost. Please restart." dialog
- [ ] Wireshark screenshot: annotate the SYN/SYN-ACK/ACK sequence and one `private` message payload
- [ ] Packet Tracer: draw server laptop → switch/router → client laptops with IP labels

---

## Config File (`client/config.py`)

```python
SERVER_IP = "192.168.1.10"   # <-- change this to the server laptop's LAN IP before packaging
PORT      = 5000
BUFFER    = 4096
```

This is the only file that needs editing before you build the `.exe`. Everything else is automatic.

---

## Running the System (final state)

**On the server laptop (once):**
```
python server/server.py
```
Leave the terminal open. The server prints a line for each connection.

**On every other laptop:**
Double-click `ChatLink.exe`. Enter the server IP on first launch (or it's baked in). Register or log in. Chat.

---

## Dependencies

```
# requirements.txt
pyinstaller   # only needed on the build machine, not on client laptops
```

Everything else — `socket`, `threading`, `json`, `sqlite3`, `tkinter`, `queue`, `hashlib` — is Python standard library. Client laptops need nothing installed; they just run the `.exe`.

---

## Phase Order Summary

| Phase | What it produces | Done when |
|---|---|---|
| 1 | Working server | Telnet test passes |
| 2 | Working client GUI | Two clients chat on localhost |
| 3 | Multi-laptop test | Real devices on same Wi-Fi chat |
| 4 | `ChatLink.exe` | Runs on a machine with no Python |
| 5 | Offline delivery | Messages arrive after receiver logs back in |
| 6 | Demo-ready build | Wireshark + Packet Tracer done, polished UI |
