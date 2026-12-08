"""
config.py — the ONLY file you edit before building ChatLink.exe

─────────────────────────────────────────────────────────────
HOW IT WORKS
─────────────────────────────────────────────────────────────
SERVER_IP is baked into the .exe at build time.
Everyone who runs the .exe automatically connects to this IP.
They never type or see it.

STEPS:
  1. On the server laptop open a terminal and run:
         ipconfig
     Look for "IPv4 Address" under Wi-Fi or Ethernet, e.g. 192.168.1.10

  2. Paste that address as SERVER_IP below.

  3. Run build_exe.bat — this produces client/dist/ChatLink.exe

  4. Copy ChatLink.exe to every other laptop. Done.
     As long as everyone is on the same Wi-Fi / network,
     double-clicking the exe connects them straight to the server.

NOTE: If 127.0.0.1 is set here, the IP field is shown on the login
      screen (useful for local testing). Any other IP hides the field.
─────────────────────────────────────────────────────────────
"""

SERVER_IP = "127.0.0.1"   # <── change to server laptop's LAN IP before building .exe
PORT      = 5000
BUFFER    = 4096
APP_TITLE = "ChatLink"
VERSION   = "1.0.0"
