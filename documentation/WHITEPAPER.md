# NOVEX COIN (NVX) — Technical Whitepaper v1.0

**Network:** NOVEX NETWORK  
**Testnet:** NOVEX TESTNET  
**Ticker:** NVX  
**Consensus:** Proof-of-Work (SHA-256) + Longest Valid Chain  
**Cryptography:** Ed25519, SHA-256, Scrypt, AES-256-GCM  

---

## 1. Executive Summary / الملخص التنفيذي

**NOVEX COIN (NVX)** is an independent, lightweight, and cryptographically verifiable Layer-1 blockchain network designed for high-integrity peer-to-peer value transfer, deterministic state reconstruction, and accessible node operation across resource-constrained and cloud environments alike.

**عملة NOVEX COIN (NVX)** هي شبكة بلوكتشين مستقلة من الطبقة الأولى (Layer-1)، مصممة لتوفير تحويلات مالية موقعة رقمياً بأعلى معايير التشفير الحديثة، مع بنية خفيفة تسمح بتشغيل العقد والمحافظ والمستكشف بكفاءة عالية.

---

## 2. Core Network Specifications

| Parameter | Value |
| :--- | :--- |
| **Coin Name** | NOVEX COIN |
| **Ticker Symbol** | NVX |
| **Main Network** | NOVEX NETWORK |
| **Test Network** | NOVEX TESTNET |
| **Block Explorer** | NOVEX BLOCK EXPLORER |
| **Maximum Supply** | 21,000,000 NVX |
| **Initial Block Reward** | 50 NVX |
| **Halving Interval** | Every 210,000 blocks |
| **Smallest Accounting Unit** | 1 NVX (Strict Integer Ledger) |
| **Genesis Timestamp** | `1796496246` |
| **Genesis Nonce** | `1229` |
| **Genesis Block Hash** | `00005dcd667f21bf3844f2e68692aeb248b3adfe3a83547db8db20a512c8a068` |

---

## 3. Cryptographic Architecture

NOVEX COIN eliminates legacy cryptographic overhead in favor of modern, battle-tested primitives:

1. **Digital Signatures (Ed25519):**
   - Every user transaction is signed using **Ed25519** elliptic-curve signatures.
   - Public keys are 32 bytes; signatures are 64 bytes, providing fast verification and strong resistance against side-channel attacks.

2. **Address Derivation:**
   - Wallet addresses are deterministically derived from the raw 32-byte Ed25519 public key using **SHA-256** and prefixed with `NVX`:
     $$\text{Address} = \text{"NVX"} + \text{SHA256}(\text{PublicKey}_{\text{raw}})[:40]$$

3. **Canonical Serialization:**
   - Before signing or hashing, transaction payloads are serialized using deterministic **JSON Canonical Serialization** (`sort_keys=True`, compact separators `(",", ":")`, UTF-8 encoding), preventing signature malleability.

4. **Encrypted Keystore Security:**
   - Local wallet files (`.enc`) derive a 256-bit encryption key from the user's passphrase via **Scrypt** ($N=2^{14}, r=8, p=1$) with a 16-byte random salt.
   - Private keys are encrypted using **AES-256-GCM** with a 12-byte random nonce and Associated Authenticated Data (`NOVEX-WALLET-V1`), stored with strict `0600` file permissions.

---

## 4. Transaction Model & State Ledger

### 4.1 Transaction Structure
Each standard transaction contains:
- `sender`: Sender `NVX` address.
- `receiver`: Recipient `NVX` address.
- `amount`: Positive integer amount of `NVX`.
- `nonce`: Sequential per-account integer counter starting at `0`.
- `public_key`: Hex-encoded 32-byte Ed25519 public key.
- `signature`: Hex-encoded 64-byte Ed25519 signature (also serves as the unique `tx_id`).

### 4.2 Replay & Double-Spend Protection
- **Strict Sequential Nonces:** Each account must increment its `nonce` by `1` per outgoing transaction, preventing replay attacks.
- **Integer-Only Accounting:** The `Ledger` enforces strict integer balances (`int`), eliminating floating-point rounding vulnerabilities.
- **Deterministic State Rebuild:** Upon node startup or chain synchronization, `Ledger.rebuild_from_chain()` replays all blocks from Genesis to tip, verifying every signature, nonce, balance, and coinbase reward.

---

## 5. Mining, Tokenomics & Consensus

### 5.1 Proof-of-Work (PoW)
- Blocks are linked cryptographically via `previous_hash` and validated using **SHA-256 Proof-of-Work**.
- Miners iterate the block `nonce` until the block header hash meets the target leading-zero difficulty.

### 5.2 Block Rewards & Halving Schedule
- Miners receive a **Coinbase Transaction** (`sender = "COINBASE"`) as the first transaction in a mined block.
- **Reward Formula:**
  $$\text{Reward}(h) = \left\lfloor \frac{50}{2^{\lfloor h / 210,000 \rfloor}} \right\rfloor \text{ NVX}$$
- Protocol rules enforce at most **one** Coinbase transaction per block with the exact deterministic reward for height $h$, capping total issuance at **21,000,000 NVX**.

### 5.3 Peer-to-Peer Consensus
- Nodes exchange chains and newly mined blocks over HTTP/JSON endpoints (`/api/chain`, `/api/blocks/receive`, `/api/sync`).
- **Chain Selection Rule:** Nodes adopt a peer's chain if and only if:
  1. It shares the exact `NOVEX NETWORK` Genesis Block (`00005dcd667f21bf3844f2e68692aeb248b3adfe3a83547db8db20a512c8a068`).
  2. It has strictly greater block height than the local chain.
  3. Every block passes PoW and hash-linkage checks, and every transaction passes full Ledger state verification.

---

## 6. Node Architecture & Block Explorer

- **Persistent Storage (`database/storage.py`):** SQLite database (`novex.db`) storing `blocks`, `transactions`, `initial_balances`, and `peers` with foreign-key integrity and transaction re-indexing (`reindex_transactions()`).
- **NOVEX Block Explorer (`explorer/app.py`):** Web interface and JSON REST API providing real-time inspection of blocks, transactions, cryptographic signature verification, wallet balances, and network status.

---

## 7. Development Roadmap

- **Phase 1 — Core Blockchain & Cryptography (Completed):** Genesis block, SHA-256 PoW, Ed25519 signatures, AES-256-GCM encrypted wallets.
- **Phase 2 — State Persistence, P2P Sync & Mining Economics (Completed):** SQLite persistence, deterministic ledger rebuild, multi-node longest-chain consensus, 21M supply & Coinbase rewards, Block Explorer & REST API.
- **Phase 3 — Public Testnet Deployment (Next):** Multi-region VPS seed nodes, automated difficulty retargeting, mempool fee prioritization, and public faucet.
- **Phase 4 — Security Audit & Exchange Readiness:** Third-party cryptographic/code audit, JSON-RPC compatibility layer for exchange integrations, and Mainnet launch.
