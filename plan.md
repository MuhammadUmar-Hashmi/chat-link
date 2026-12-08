# ChatLink — Build Plan (Updated)

---

## What exists and works right now

| Component | File | Status |
|---|---|---|
| TCP server | `server/server.py` | ✅ Done |
| Database | `server/db.py` | ✅ Done — needs `read_at` column added |
| Ngrok tunnel server | `server/server_ngrok.py` | ✅ Done |
| Client app | `client/client.py` | ✅ Done |
| Login / Register screens | `client/gui/login.py` | ✅ Done |
| Chat window | `client/gui/main_window.py` | ✅ Done |
| Toast notifications | `client/gui/toast.py` | ✅ Done |
| Distribution zip | `ChatLink_v1.zip` | ✅ Done |

---

## Remaining work — in order

---

### Phase A — Message History

**Goal:** When you open a chat with someone, the last 50 messages between you two appear immediately — not blank every time.

**What needs changing:**

`server/db.py`
- Add `get_history(user_a, user_b, limit=50)` — fetches last 50 messages between two users, both directions, ordered by time

`server/server.py`
- Add handler for new message type `get_history`
- When client requests history for a peer, query DB and send back a `history` message containing the list

`client/client.py`
- Dispatch new `history` message type → pass to `main_window`

`client/gui/main_window.py`
- When a chat panel is first opened, send `{"type":"get_history","with":"peername"}` to server
- Render the returned messages in the correct bubble style (sent vs received) with their original timestamps

**Protocol addition:**
```
Client → Server:  {"type": "get_history", "with": "sara"}
Server → Client:  {"type": "history", "with": "sara", "messages": [
                    {"from": "ali",  "text": "Hey",   "ts": "2026-12-08 14:02", "sent_by_me": true},
                    {"from": "sara", "text": "Hello", "ts": "2026-12-08 14:03", "sent_by_me": false}
                  ]}
```

---

### Phase B — Delivery Receipts (tick marks)

**Goal:** Every sent message shows ✓ (sent to server), ✓✓ grey (delivered to recipient's device), ✓✓ blue (recipient opened the chat and saw it) — exactly like WhatsApp.

**What needs changing:**

`server/db.py`
- Add `read_at TEXT DEFAULT NULL` column to `messages`
- Add `mark_read(sender, receiver)` — sets `read_at = now()` for all messages from sender to receiver
- Add `mark_read_single(message_id)` variant

`server/server.py`
- When a message is delivered live → send `{"type":"receipt","status":"delivered","msg_id":123}` back to sender
- Add handler for `{"type":"read_receipt","with":"ali"}` from client
  → marks messages as read in DB
  → sends `{"type":"receipt","status":"read","with":"sara"}` to the original sender if online

`client/gui/main_window.py`
- Each sent bubble stores its `msg_id`
- On `receipt` message: find the bubble, update its tick mark
  - Sent to server → ✓ (grey)
  - Delivered → ✓✓ (grey)
  - Read → ✓✓ (purple/blue)
- When user opens a chat → send `read_receipt` to server for all messages from that peer

**Protocol additions:**
```
Server → Client:  {"type": "receipt", "status": "delivered", "msg_id": 123}
Server → Client:  {"type": "receipt", "status": "read",      "with": "sara"}
Client → Server:  {"type": "read_receipt", "with": "ali"}
```

---

### Phase C — UI/UX Polish

**Goal:** The app feels smooth and professional, not like a demo.

**Changes:**

`client/gui/main_window.py`
- Typing indicator: when user types in input box → send `{"type":"typing","to":"sara"}` → show "sara is typing…" in chat header
- Date separators in chat: show "Today", "Yesterday", or the date between groups of messages
- Smooth scroll: auto-scroll only if user was already at the bottom (don't jump if they're reading history)
- Empty chat placeholder with avatar and name instead of generic text
- Sidebar polish: wider, better spacing, hover highlight on user rows

`client/gui/login.py`
- Loading spinner on the login button while connecting (disable button, show "Connecting…")
- Animate screen transition between login and register

`client/gui/toast.py`
- Already good — no changes needed

**New: `client/gui/connection_banner.py`**
- Thin red banner at top of chat window when connection is lost: "No connection — trying to reconnect…"
- Turns green briefly when reconnected: "Reconnected ✓"
- Auto-reconnect loop in `client.py`: tries every 5 seconds if disconnected

---

### Phase D — Connection Health & Error Handling

**Goal:** The app handles network problems gracefully instead of crashing or hanging.

**Changes in `client/client.py`:**
- `_check_internet()` on startup — tries to reach `8.8.8.8:53` with 2s timeout
  - If no internet: show "No internet connection" on login screen before even trying the server
- Auto-reconnect loop: if `_disconnected` event fires, wait 5s and try again (up to 5 attempts)
  - Show attempt count in the connection banner: "Reconnecting… (attempt 2/5)"
- Heartbeat: send `{"type":"ping"}` every 30s, server replies `{"type":"pong"}`
  - If no pong in 10s, treat as disconnected

**Changes in `server/server.py`:**
- Handle `ping` → reply `pong`
- Detect dead connections: if no data for 90s, close the socket and clean up

---

### Phase E — Cloud Hosting (Oracle Cloud Free Tier)

**Goal:** Server runs 24/7 on a permanent public IP. Anyone anywhere connects without ngrok, hotspot, or same-network requirements.

**Steps (done once):**

1. Create Oracle Cloud account at cloud.oracle.com (free, no credit card needed for Always Free tier)
2. Launch an Always Free VM:
   - Shape: VM.Standard.E2.1.Micro (1 GB RAM, 1 vCPU — free forever)
   - OS: Ubuntu 22.04
3. Note the public IP assigned (e.g. `152.70.xxx.xxx`) — this never changes
4. SSH into the VM, install Python:
   ```
   sudo apt update && sudo apt install python3 python3-pip -y
   ```
5. Copy server files to VM:
   ```
   scp server/server.py server/db.py ubuntu@<VM_IP>:~/chatlink/
   ```
6. Open port 5000 in Oracle Cloud Security List (firewall rule)
7. Run server permanently using `screen` or `systemd`:
   ```
   screen -S chatlink
   cd ~/chatlink
   python3 server.py
   # Ctrl+A then D to detach — server keeps running after you close SSH
   ```
8. Update `client/config.py`:
   ```python
   SERVER_IP = "152.70.xxx.xxx"   # Oracle Cloud public IP
   PORT      = 5000
   ```
9. Rebuild distribution zip — share it. Done forever.

**After hosting:** no ngrok, no same-network requirement. Any device, anywhere, any time.

---

## Full order of work

| Phase | What it delivers |
|---|---|
| A — History | Past messages load when you open a chat |
| B — Receipts | ✓ / ✓✓ / ✓✓ blue tick marks on every sent message |
| C — UI Polish | Typing indicator, date separators, smooth scroll, loading states |
| D — Connection health | Internet check, auto-reconnect, heartbeat, connection banner |
| E — Cloud hosting | Permanent public IP, 24/7, works from anywhere |

---

## Protocol — complete reference (current + planned)

```
Client → Server
  {"type": "register",     "username": "ali",  "password": "abc123"}
  {"type": "login",        "username": "ali",  "password": "abc123"}
  {"type": "private",      "to": "sara",       "text": "Hi"}
  {"type": "get_history",  "with": "sara"}
  {"type": "read_receipt", "with": "ali"}
  {"type": "typing",       "to": "sara"}
  {"type": "ping"}

Server → Client
  {"type": "register_ok",  "message": "Account created."}
  {"type": "login_ok",     "username": "ali"}
  {"type": "error",        "message": "Wrong password"}
  {"type": "users",        "online": ["sara", "bilal"]}
  {"type": "private",      "from": "ali", "text": "Hi", "ts": "14:02", "msg_id": 123}
  {"type": "offline",      "username": "sara", "message": "sara is offline."}
  {"type": "history",      "with": "sara", "messages": [...]}
  {"type": "receipt",      "status": "delivered"|"read", "msg_id": 123}
  {"type": "typing",       "from": "sara"}
  {"type": "pong"}
```

---

## Database Schema — final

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
    delivered  INTEGER DEFAULT 0,
    read_at    TEXT    DEFAULT NULL
);
```

---

## File structure — final

```
ChatLink/
├── server/
│   ├── server.py          # production server (run on cloud VM)
│   ├── server_ngrok.py    # local testing with internet tunnel
│   └── db.py              # all SQLite logic
├── client/
│   ├── client.py          # app entry point
│   ├── config.py          # SERVER_IP + PORT (edit before building)
│   └── gui/
│       ├── login.py           # Login + Register screens
│       ├── main_window.py     # chat UI, bubbles, sidebar
│       ├── toast.py           # toast notifications
│       └── connection_banner.py  # reconnect status bar (Phase D)
├── ChatLink_v1.zip        # shareable distribution
├── build_exe.bat          # builds ChatLink.exe
├── test_server.py         # automated server tests
├── context.md             # project context
└── plan.md                # this file
```
