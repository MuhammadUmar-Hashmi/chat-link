# ChatLink — Project Context

## What this is

ChatLink is a CN lab project for FAST-NUCES Peshawar (BS CS, Section 5A, Fall 2026), submitted to lab instructor Mam Iqra Rehman. The goal is to build a working private messaging application that demonstrates the networking concepts covered in the course — TCP/IP, sockets, the OSI model, Wireshark analysis, and the client-server model — using real code on real machines.

---

## Core Idea

A central server runs on one laptop. Every user runs a client on their own laptop. Clients never talk directly to each other; every message goes client → server → client. This mirrors how WhatsApp and Discord work, and it sidesteps NAT/firewall issues that would block direct peer-to-peer connections.

---

## Technology Stack

| Tool | Role |
|---|---|
| Python 3 | Primary language |
| `socket` module | TCP connections between clients and server |
| `threading` | Server handles many clients simultaneously; client listens while user types |
| JSON over TCP | Custom application-layer protocol (messages delimited by `\n`) |
| SQLite | Stores user accounts and message history (server-side only) |
| Tkinter | GUI for the client (login screen, user list, chat window) |

---

## Architecture

```
[Client A]  ──TCP──┐
[Client B]  ──TCP──┤  [Server + SQLite DB]
[Client C]  ──TCP──┘
```

- **Server**: accepts connections, spawns one thread per client, authenticates users, routes private messages, maintains the online-users list.
- **Client**: shows login/register screen → online users list → chat window; runs a background thread to receive messages.
- **Database**: lives only on the server. Clients never touch it directly.

---

## Application-Layer Protocol

Each message is one JSON object terminated by a newline (`\n`). The newline boundary is necessary because TCP is a byte stream with no built-in message framing.

| Message type | Direction | Purpose |
|---|---|---|
| `register` | Client → Server | Create account (username + password) |
| `login` | Client → Server | Authenticate |
| `login_ok` / `error` | Server → Client | Auth result |
| `users` | Server → Client | Current online-users list |
| `private` | Client → Server → Client | Send a message to a specific user |
| `offline` | Server → Client | Notify sender that recipient is not online |

**Example message:**
```json
{"type": "private", "from": "ali", "to": "sara", "text": "Hi"}
```

---

## Database Schema

**`users`** — `id`, `username` (UNIQUE), `password_hash` (salted, one-way), `created_at`

**`messages`** — `id`, `sender`, `receiver`, `text`, `sent_at`, `delivered` (flag for offline delivery)

Passwords are stored as salted hashes; plain-text passwords are never saved.

---

## Features

**Must have (core scope):**
- User registration and login with unique usernames
- Live online-users list (updates on join/leave)
- One-to-one private messaging
- Clear error messages (wrong password, duplicate username, user offline)
- Tkinter GUI

**Nice to have (time permitting):**
- Offline message storage and delivery on next login
- Per-conversation chat history
- Timestamps on messages
- Group chat room for all online users
- TLS encryption via Python's `ssl` module

**Out of scope:** voice/video, file sharing, public internet deployment.

---

## Known Engineering Challenges

| Challenge | Planned solution |
|---|---|
| TCP stream merges messages | Delimit every JSON message with `\n`; split on receive |
| Tkinter is not thread-safe | Listener thread puts messages in a `queue.Queue`; Tkinter polls it with `after()` |
| Clients on other laptops can't reach server | Same subnet, use server's real LAN IP, open port in firewall |
| Duplicate usernames | `UNIQUE` constraint in DB; server returns a clear `error` message |
| Client disconnects unexpectedly | Server catches socket errors, removes user from online list, notifies others |

---

## Course Connections

The project is explicitly designed to demonstrate these course topics in a live system:

- OSI layers (application = JSON protocol, transport = TCP, network = IP addressing)
- TCP three-way handshake (visible in Wireshark on `tcp.port == 5000`)
- Ports and sockets
- Client-server model
- DHCP / subnetting (all devices on same LAN)
- NAT (reason for centralized server design)
- Wireshark traffic analysis of their own application

---

## Deliverables

1. Server source code
2. Client source code
3. Database module
4. Wireshark capture files + annotated screenshots
5. Packet Tracer topology diagram
6. Project report
7. Live demo with multiple users on separate laptops

---

## 7-Week Timeline

| Week | Work |
|---|---|
| 1 | Finalize design and protocol; set up GitHub repo |
| 2 | Server: sockets, threading, online-users list |
| 3 | Database module: registration, login, password hashing |
| 4 | Tkinter client: login screen, user list, chat window |
| 5 | Private messaging, offline delivery, error handling |
| 6 | Multi-laptop testing, Wireshark capture, Packet Tracer diagram |
| 7 | Polish, report, demo prep |
