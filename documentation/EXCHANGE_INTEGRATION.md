# NOVEX COIN (NVX) — Exchange Integration Guide (JSON-RPC 2.0)

**Coin Name:** NOVEX COIN  
**Ticker:** NVX  
**Network:** NOVEX NETWORK  
**RPC Endpoint:** `POST /rpc` (`Content-Type: application/json`)  
**Recommended Confirmations:** `6` blocks  

---

## 1. Address Format & Validation

- **Prefix:** `NVX`
- **Length:** `43` characters (`NVX` + 40 lowercase hexadecimal characters)
- **Example:** `NVX5bbe6e417399759fbae778404fb6c7bdf1f5ec30`

### Validate Address (`nvx_validateAddress`)
**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "nvx_validateAddress",
  "params": {
    "address": "NVX5bbe6e417399759fbae778404fb6c7bdf1f5ec30"
  }
}
```
**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "address": "NVX5bbe6e417399759fbae778404fb6c7bdf1f5ec30",
    "is_valid": true
  }
}
```

---

## 2. Deposit & Block Monitoring

### Get Network Status (`nvx_networkInfo`)
Returns current chain height, validity, peer count, and recommended confirmation threshold.

### Get Block by Height (`nvx_getBlockByNumber`)
**Params:** `{"block_index": 1}`  
Returns block header, transactions list, and `confirmations` (`current_height - block_index`).

### Get Transaction Details (`nvx_getTransactionByHash`)
**Params:** `{"tx_id": "<64-byte-hex-signature>"}`  
Returns `sender`, `receiver`, `amount`, `block_index`, and `confirmations`. Credit user deposits once `confirmations >= 6`.

---

## 3. Balance & Withdrawals

### Get Account Balance & Nonce (`nvx_getBalance`)
**Params:** `{"address": "NVX..."}`  
Returns current integer `balance` and next required `nonce`.

### Broadcast Signed Withdrawal (`nvx_sendRawTransaction`)
Transactions are signed offline using **Ed25519** over canonical JSON (`amount`, `nonce`, `public_key`, `receiver`, `sender`) and submitted via:
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "nvx_sendRawTransaction",
  "params": {
    "tx": {
      "data": {
        "sender": "NVX...",
        "receiver": "NVX...",
        "amount": 100,
        "nonce": 0,
        "public_key": "<32-byte-hex>"
      },
      "signature": "<64-byte-hex>"
    }
  }
}
```
