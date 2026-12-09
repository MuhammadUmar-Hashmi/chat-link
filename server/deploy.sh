#!/bin/bash
# ─────────────────────────────────────────────────────────────
# deploy.sh — push updated server files to the Oracle Cloud VM
#
# Run this from your WINDOWS machine (Git Bash or WSL) whenever
# you update server.py or db.py and want to redeploy.
#
# Usage:
#   ./deploy.sh <VM_PUBLIC_IP>
#
# Example:
#   ./deploy.sh 152.70.123.45
# ─────────────────────────────────────────────────────────────

VM_IP=$1
VM_USER="ubuntu"
KEY_FILE="$HOME/.ssh/chatlink_key"   # path to your private key

if [ -z "$VM_IP" ]; then
    echo "Usage: ./deploy.sh <VM_PUBLIC_IP>"
    exit 1
fi

echo ""
echo "Deploying to $VM_USER@$VM_IP ..."

# Copy updated files
scp -i "$KEY_FILE" server.py db.py "$VM_USER@$VM_IP:/home/ubuntu/chatlink/"

# Restart the service
ssh -i "$KEY_FILE" "$VM_USER@$VM_IP" "sudo systemctl restart chatlink && sudo systemctl status chatlink --no-pager"

echo ""
echo "Deploy done."
