"""
config.py — edit SERVER_IP before packaging the .exe.

How to find the server laptop's IP:
  1. On the server laptop open a terminal and run:  ipconfig
  2. Look for "IPv4 Address" under the active adapter (Wi-Fi or Ethernet).
  3. Paste that address below, e.g. "192.168.1.10"
"""

SERVER_IP = "127.0.0.1"   # <-- change this to the server laptop's LAN IP
PORT      = 5000
BUFFER    = 4096
APP_TITLE = "ChatLink"
VERSION   = "1.0.0"
