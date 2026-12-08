# ChatLink

A client-server private messaging application built with Python sockets, TCP/IP, threading and SQLite.  
CN Lab Project — FAST-NUCES Peshawar, BS CS Section 5A, Fall 2026.

---

## How it works

```
[Client A]  ──TCP──┐
[Client B]  ──TCP──┤  [Server + SQLite DB]  (one always-on laptop)
[Client C]  ──TCP──┘
```

Clients never talk to each other directly. Every message goes:  
**sender → server → receiver**

---

## Running the server

> Do this once on the laptop that stays on.

```bash
cd server
python server.py
```

The server prints a line for every connection. Leave the terminal open.  
The database (`chatlink.db`) is created automatically on first run.

---

## Running the client (Python)

```bash
cd client
python client.py
```

Enter the server's LAN IP in the IP field, register an account, and log in.

---

## Building `ChatLink.exe` (for other laptops)

1. Open `client/config.py` and set `SERVER_IP` to the server laptop's LAN IP.
2. From the repo root, run:

```
build_exe.bat
```

3. The file `client/dist/ChatLink.exe` is created — copy it to any laptop and double-click.  
   No Python installation needed on those laptops.

### Finding the server's LAN IP

On the server laptop, open a terminal and run:

```
ipconfig
```

Look for **IPv4 Address** under the active adapter (Wi-Fi or Ethernet), e.g. `192.168.1.10`.

---

## Firewall (important)

On the server laptop, allow inbound TCP on **port 5000**:

```
Windows Defender Firewall → Advanced Settings →
  Inbound Rules → New Rule → Port → TCP → 5000 → Allow
```

---

## Protocol

Each message is one JSON object terminated by `\n` (newline = frame boundary over TCP).

| Type | Direction | Purpose |
|---|---|---|
| `register` | C → S | Create account |
| `login` | C → S | Authenticate |
| `login_ok` / `error` | S → C | Auth result |
| `users` | S → C | Online users list |
| `private` | C → S → C | Send a message |
| `offline` | S → C | Notify sender that receiver is offline |

---

## Wireshark

On the server laptop, open Wireshark and use the filter:

```
tcp.port == 5000
```

You will see the TCP three-way handshake and the JSON payloads inside TCP segments.

---

## Stack

| Tool | Role |
|---|---|
| Python 3 | Language |
| `socket` | TCP connections |
| `threading` | One thread per client on server; receiver thread on client |
| `json` | Application-layer protocol |
| `sqlite3` | User accounts and offline messages |
| `tkinter` | GUI |
| `hashlib` (PBKDF2) | Password hashing |
| PyInstaller | Package client into `.exe` |

---

## Project structure

```
ChatLink/
├── server/
│   ├── server.py        # run this on the server laptop
│   └── db.py            # all SQLite logic
├── client/
│   ├── client.py        # run this, or build into .exe
│   ├── config.py        # SERVER_IP and PORT
│   └── gui/
│       ├── login.py     # login / register screen
│       └── main_window.py  # chat UI
├── build_exe.bat        # builds ChatLink.exe
├── requirements.txt
└── README.md
```
