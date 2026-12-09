"""
config.py — the ONLY file you edit before building ChatLink.exe

─────────────────────────────────────────────────────────────
HOW IT WORKS
─────────────────────────────────────────────────────────────
When SERVER_IP = "127.0.0.1"  → dev mode: IP + Port fields shown on login screen
When SERVER_IP = anything else → fields hidden, values baked into the exe

SAME NETWORK (lab / hotspot)
─────────────────────────────
  Set SERVER_IP to the server laptop's LAN IP (e.g. 192.168.1.17)
  Leave PORT = 5000
  Rebuild the zip / exe and share it.

DIFFERENT NETWORK (over internet via ngrok)
────────────────────────────────────────────
  Leave SERVER_IP = "127.0.0.1" and PORT = 5000 in this file.
  When the client launches it will show the IP and Port fields.
  Friends type the ngrok host and port that server_ngrok.py prints.
  No rebuild needed — the fields are always visible in dev mode.
─────────────────────────────────────────────────────────────
"""

SERVER_IP = "tokaido.proxy.rlwy.net"  # Railway cloud server — works from anywhere
PORT      = 23584
BUFFER    = 4096
APP_TITLE = "ChatLink"
VERSION   = "1.0.0"
