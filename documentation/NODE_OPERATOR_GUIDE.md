# NOVEX COIN (NVX) — Node Operator & Miner Guide

Welcome to **NOVEX NETWORK**. This guide explains how anyone around the world can run a full NOVEX node, sync with the blockchain, create an encrypted wallet, and mine **NVX** blocks.

---

## 1. System Requirements

- **Operating System:** Linux (Ubuntu/Debian), macOS, or Android (via Termux)
- **Python:** Python 3.10 or higher
- **Storage & RAM:** Minimal footprint (SQLite state persistence, runs smoothly on 512MB+ RAM)

---

## 2. Installation

Clone the repository and install the required cryptographic and web dependencies:

```bash
git clone https://github.com/jlmalhdymhmd-web/MAX-CLOUD1.gitjlmalhdymhmd-web/MAX-CLOUD1.git/MAX-CLOUD1.git

cd MAX-CLOUD1
pip install -r requirements.txt
```

---

## 3. Running a Full Node & Block Explorer

Start the unified NOVEX node and web block explorer:

```bash
python3 server/main.py --host 0.0.0.0 --port 5000
```

- **Local Explorer URL:** `http://127.0.0.1:5000`
- **Node Status API:** `GET http://127.0.0`
- **Admin Key:** On first startup, the node automatically generates `server/admin.key` (chmod `0600`) to authorize administrative peer management (`POST /api/peers`).

### Connecting to Peer Nodes
To register a peer node and sync the longest valid chain:

```bash
curl -X POST http://127.0.0 \
  -H "Content-Type: application/json" \
  -H "X-Admin-Key: $(cat server/admin.key)" \
  -d '{"peer_url": "http://PEER_IP:5000"}'

curl -X POST http://127.0.0
```

---

## 4. Creating an Encrypted Wallet

NOVEX uses **Ed25519** digital signatures and **AES-256-GCM + Scrypt** encryption to protect private keys at rest.

Create a new password-protected wallet:

```bash
python3 wallet/client.py create --wallet my_wallet.enc
```

Check your wallet address and balance:

```bash
python3 wallet/client.py info --wallet my_wallet.enc
python3 wallet/client.py balance --wallet my_wallet.enc
```

---

## 5. Mining NVX Blocks

You can mine pending transactions (or empty blocks) directly to your wallet address to earn block rewards (`50 NVX` initial reward, halving every `210,000` blocks) plus transaction fees:

```bash
# Mine locally
python3 wallet/client.py mine --wallet my_wallet.enc

# Or mine against a remote/local running node
python3 wallet/client.py mine --wallet my_wallet.enc --node http://127.0.0.1:5000
```

---

## 6. Sending Transactions with Fees

Send NVX to another address with an optional miner priority fee:

```bash
python3 wallet/client.py send \
  --wallet my_wallet.enc \
  --to NVX_RECIPIENT_ADDRESS \
  --amount 10 \
  --fee 1 \
  --node http://127.0.0.1:5000
```

---

## 7. Security Best Practices for Public Nodes

1. **Never share or commit** `*.enc` wallet files, `database/novex.db`, or `server/admin.key`.
2. **Back up** your `.enc` wallet file in an offline location and remember your decryption password.
3. For public internet exposure on a VPS, place the node behind **Nginx/Cloudflare with HTTPS** and a production WSGI server (such as Gunicorn).
