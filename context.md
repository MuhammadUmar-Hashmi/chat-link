# ChatLink — Project Context

## What this is

ChatLink is a CN lab project for FAST-NUCES Peshawar (BS CS, Section 5A, Fall 2026), submitted to lab instructor Mam Iqra Rehman. The goal is to build a working private messaging application that demonstrates the networking concepts covered in the course — TCP/IP, sockets, the OSI model, Wireshark analysis, and the client-server model — using real code on real machines.

---

## Current Status

All core features are working locally. The next phase is:
1. Message history (load past messages on login)
2. Delivery receipts (single tick sent, double tick seen)
3. UI/UX polish
4. Cloud hosting on Oracle Cloud free tier (permanent public IP, always online)

---

## Core Idea

A central server runs permanently. Every user runs a client on their own device. Clients never talk directly to each other — every message goes client → server → client. This mirrors how WhatsApp and Discord work and sidesteps NAT/firewall issues that block direct peer-to-peer connections.

---

## Technology Stack

| Tool | Role |
|---|---|
| Python 3 | Primary language |
| `socket` module | TCP connections between clients and server |
| `threading` | Server handles many clients simultaneously; client listens while user types |
| JSON over TCP | Custom application-layer protocol (messages delimited by `\n`) |
| SQLite | Stores user accounts and full message history (server-side only) |
| Tkinter | GUI for the client |
| `hashlib` PBKDF2 | Password hashing — salted, one-way, never stored plain |
| PyInstaller | Packages client into a single `.exe` |
| pyngrok | Optional: opens free internet tunnel for cross-network testing |

---

## Architecture

```
[Client A]  ──TCP──┐
[Client B]  ──TCP──┤  [Server + SQLite DB]
[Client C]  ──TCP──┘
     (any network)        (cloud VM — permanent public IP)
```

- **Server**: accepts connections, one thread per client, authenticates users, routes messages, keeps online-users list, stores message history
- **Client**: login/register screen → chat UI; background thread receives messages; queue dispatches safely to Tkinter
- **Database**: server-side only. Clients never access it directly.

---

## Application-Layer Protocol

Each message is one JSON object terminated by `\n`.

| Message type | Direction | Purpose |
|---|---|---|
| `register` | C → S | Create account |
| `login` | C → S | Authenticate |
| `login_ok` / `error` | S → C | Auth result |
| `users` | S → C | Current online-users list |
| `private` | C → S → C | Send a message to a specific user |
| `offline` | S → C | Notify sender that receiver is offline |
| `history` | S → C | Past messages for a conversation (on chat open) |
| `read_receipt` | C → S → C | Notify sender that a message was seen |

---

## Database Schema

**`users`** — `id`, `username` (UNIQUE), `password_hash` (PBKDF2), `created_at`

**`messages`** — `id`, `sender`, `receiver`, `text`, `sent_at`, `delivered` (0/1), `read_at` (NULL until seen)

---

## Features — Completed

- User registration and login with unique usernames
- PBKDF2 password hashing
- Live online-users list (updates on join/leave)
- One-to-one private messaging
- Offline message storage and delivery on reconnect
- WhatsApp-style chat bubbles (sent right purple, received left dark)
- Toast notifications with sound (slide-in, auto-dismiss, click to open chat)
- Separate Login and Register screens
- Password strength meter (live, 4 levels)
- Confirm password field with real-time match indicator
- Scrollable forms (buttons always reachable on small windows)
- Unread message badges in sidebar
- Distribution zip (15 KB, passes email/WhatsApp filters)

## Features — In Progress (next)

- **Message history** — load last 50 messages per conversation on chat open
- **Delivery receipts** — ✓ sent, ✓✓ delivered, ✓✓ (blue) seen
- **UI/UX polish** — better spacing, typing indicator, smoother layout
- **Connection health** — internet check on startup, reconnect logic, clear error states
- **Cloud hosting** — Oracle Cloud free tier VM, permanent public IP, SQLite on server

---

## Known Engineering Challenges

| Challenge | Solution |
|---|---|
| TCP stream merges messages | Newline delimiter on every JSON message |
| Tkinter not thread-safe | Receiver thread → queue → `after()` poll on main thread |
| Clients on different networks | Cloud hosting with permanent public IP |
| Duplicate usernames | `UNIQUE` constraint in DB + clear error message |
| Unexpected disconnect | Server catches socket errors, removes from online list, notifies others |
| History loading performance | Load only last 50 messages per conversation, paginate if needed |
| Read receipts with offline users | Store receipt in DB, deliver when recipient reconnects |

---

## Course Connections

| Course topic | Where it appears in ChatLink |
|---|---|
| OSI application layer | JSON protocol + Tkinter GUI |
| OSI transport layer | TCP on port 5000 |
| OSI network layer | Server IP address |
| TCP three-way handshake | Every client connect — visible in Wireshark |
| Client-server model | The entire architecture |
| Ports and sockets | Server listens on port 5000; each client opens a socket |
| DHCP / subnetting | All LAN devices get addresses from DHCP |
| NAT | Reason for central server instead of P2P |
| Wireshark analysis | Filter `tcp.port == 5000`, capture JSON payloads |

---

## Deliverables

1. Server source code + cloud deployment
2. Client source code + distribution zip
3. Wireshark capture files + annotated screenshots
4. Packet Tracer topology diagram
5. Project report
6. Live demo — multiple users from different devices/networks
