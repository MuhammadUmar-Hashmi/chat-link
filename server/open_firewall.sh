#!/bin/bash
# ─────────────────────────────────────────────────────────────
# open_firewall.sh — run on the VM to open port 5000
#
# Oracle Cloud has TWO firewall layers:
#   1. Oracle Security List  — configured in the web dashboard (Step 3 below)
#   2. Ubuntu ufw / iptables — configured by this script
#
# Both must allow port 5000 or clients cannot connect.
# ─────────────────────────────────────────────────────────────

echo "Opening port 5000 in Ubuntu firewall..."

# Method 1: ufw (if active)
sudo ufw allow 5000/tcp 2>/dev/null || true

# Method 2: iptables (always works on Oracle Ubuntu VMs)
sudo iptables -I INPUT -p tcp --dport 5000 -j ACCEPT
sudo iptables -I INPUT -p tcp --dport 22   -j ACCEPT   # keep SSH open

# Make iptables rules survive reboot
sudo apt-get install -y -qq iptables-persistent
sudo netfilter-persistent save

echo ""
echo "Port 5000 is now open."
echo "Test from your laptop: nc -zv <VM_IP> 5000"
