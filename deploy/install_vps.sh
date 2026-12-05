#!/usr/bin/env bash
set -e

echo "=== Installing NOVEX COIN (NVX) Seed Node ==="
sudo apt-get update -y
sudo apt-get install -y python3 python3-venv python3-pip git ufw

sudo useradd -r -m -d /opt/novex-node -s /bin/bash novex 2>/dev/null || true

if [ ! -d "/opt/novex-node/.git" ]; then
    sudo -u novex git clone https://github.com/jlmalhdymhmd-web/MAX-CLOUD1.gitjlmalhdymhmd-web/MAX-CLOUD1.git/MAX-CLOUD1.git
jlmalhdymhmd-web/MAX-CLOUD1.git /opt/novex-node
else
    cd /opt/novex-node && sudo -u novex git pull origin main
fi

cd /opt/novex-node
sudo -u novex python3 -m venv venv
sudo -u novex /opt/novex-node/venv/bin/pip install --upgrade pip
sudo -u novex /opt/novex-node/venv/bin/pip install -r requirements.txt gunicorn

# Initialize node once to generate server/admin.key (0600) and Genesis DB
sudo -u novex /opt/novex-node/venv/bin/python -c "from testnet.node import NovexNode; n = NovexNode(); n.close()"

sudo cp /opt/novex-node/deploy/novex.service /etc/systemd/system/novex.service
sudo systemctl daemon-reload
sudo systemctl enable novex
sudo systemctl restart novex

echo "=== NOVEX Seed Node is LIVE on port 5000! ==="
sudo systemctl status novex --no-pager
