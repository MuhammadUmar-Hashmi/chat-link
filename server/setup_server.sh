#!/bin/bash
# ─────────────────────────────────────────────────────────────
# setup_server.sh — run this ONCE on a fresh Ubuntu 22.04 VM
#
# What it does:
#   1. Updates the system
#   2. Installs Python 3
#   3. Copies the ChatLink server files into ~/chatlink/
#   4. Creates a systemd service so the server starts on boot
#      and restarts automatically if it crashes
#
# Usage:
#   chmod +x setup_server.sh
#   ./setup_server.sh
# ─────────────────────────────────────────────────────────────

set -e   # stop on any error

echo ""
echo "═══════════════════════════════════════════"
echo "  ChatLink Server — Setup Script"
echo "═══════════════════════════════════════════"
echo ""

# ── 1. Update system ──────────────────────────────────────────
echo "[1/4] Updating system packages..."
sudo apt-get update -qq
sudo apt-get upgrade -y -qq
echo "      Done."

# ── 2. Install Python 3 ───────────────────────────────────────
echo "[2/4] Installing Python 3..."
sudo apt-get install -y -qq python3 python3-pip
echo "      Python version: $(python3 --version)"

# ── 3. Create app directory ───────────────────────────────────
echo "[3/4] Setting up /home/ubuntu/chatlink/..."
mkdir -p /home/ubuntu/chatlink
cp server.py  /home/ubuntu/chatlink/
cp db.py      /home/ubuntu/chatlink/
echo "      Files copied."

# ── 4. Create systemd service ─────────────────────────────────
echo "[4/4] Creating systemd service..."

sudo tee /etc/systemd/system/chatlink.service > /dev/null <<EOF
[Unit]
Description=ChatLink Messaging Server
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/chatlink
ExecStart=/usr/bin/python3 /home/ubuntu/chatlink/server.py
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable chatlink
sudo systemctl start chatlink

echo ""
echo "═══════════════════════════════════════════"
echo "  Setup complete!"
echo ""
echo "  Server status:"
sudo systemctl status chatlink --no-pager -l
echo ""
echo "  Useful commands:"
echo "    sudo systemctl status chatlink   — check if running"
echo "    sudo systemctl restart chatlink  — restart server"
echo "    sudo journalctl -u chatlink -f   — live logs"
echo "═══════════════════════════════════════════"
echo ""
