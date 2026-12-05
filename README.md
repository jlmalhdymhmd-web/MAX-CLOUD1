# NOVEX COIN (NVX)

**NOVEX COIN (NVX)** is an independent, lightweight, open-source Proof-of-Work blockchain built in Python with modern cryptography, SQLite state persistence, a built-in web block explorer, an encrypted CLI wallet, and a JSON-RPC 2.0 interface for exchange integrations.

---

## Core Specifications

| Parameter | Value |
| :--- | :--- |
| **Coin Name** | NOVEX COIN |
| **Ticker Symbol** | `NVX` |
| **Consensus** | Proof-of-Work (SHA-256, Longest Valid Chain) |
| **Max Supply** | `21,000,000 NVX` |
| **Initial Block Reward** | `50 NVX` + Transaction Fees |
| **Halving Interval** | Every `210,000` blocks |
| **Target Block Time** | `15 seconds` (Dynamic difficulty retarget every 10 blocks) |
| **Cryptography** | Ed25519 Signatures, AES-256-GCM + Scrypt Keystore, SHA-256 |
| **Genesis Hash** | `00005dcd667f21bf3844f2e68692aeb248b3adfe3a83547db8db20a512c8a068` |

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the Node & Web Block Explorer
python3 server/main.py --host 0.0.0.0 --port 5000

# 3. Create an encrypted wallet
python3 wallet/client.py create --wallet my_wallet.enc

# 4. Mine your first block
python3 wallet/client.py mine --wallet my_wallet.enc
```

Open `http://127.0.0.1:5000` in your browser to explore blocks, transactions, and wallet balances.

---

## Project Architecture

```text
NOVEX-COIN/
├── api/            # JSON-RPC 2.0 server for exchange & external integrations
├── blockchain/     # P2P networking, peer sync, and consensus rules
├── database/       # SQLite persistence layer with indexed transactions
├── documentation/  # Whitepaper, Node Operator Guide, and Exchange Integration Docs
├── explorer/       # Flask web block explorer and REST API endpoints
├── mining/         # Dynamic difficulty adjustment and halving reward schedule
├── server/         # Unified node startup entrypoint and admin key security
├── testnet/        # Core chain, ledger, block, and Ed25519 transaction engine
└── wallet/         # Encrypted CLI wallet client (local & remote node modes)
```

---

## Documentation

- **[Whitepaper](documentation/WHITEPAPER.md):** Economic model, consensus rules, and cryptographic design.
- **[Node Operator & Miner Guide](documentation/NODE_OPERATOR_GUIDE.md):** Step-by-step instructions to deploy a node, connect peers, and mine NVX.
- **[Exchange Integration Guide](documentation/EXCHANGE_INTEGRATION.md):** JSON-RPC 2.0 API reference (`nvx_getBalance`, `nvx_sendRawTransaction`, etc.).

---

## License

Released under the [MIT License](LICENSE).
