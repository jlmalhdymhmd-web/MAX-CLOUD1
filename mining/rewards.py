import hashlib
import json

MAX_SUPPLY = 21_000_000
INITIAL_REWARD = 50
HALVING_INTERVAL = 210_000
COINBASE_SENDER = "COINBASE"

def get_block_reward(block_index: int) -> int:
    if block_index <= 0:
        return 0
    halvings = block_index // HALVING_INTERVAL
    if halvings >= 64:
        return 0
    return INITIAL_REWARD >> halvings

def create_coinbase_transaction(miner_address: str, block_index: int, total_fees: int = 0) -> dict:
    if not isinstance(miner_address, str) or not miner_address.startswith("NVX"):
        raise ValueError("Invalid miner NVX address")
    if not isinstance(block_index, int) or block_index <= 0:
        raise ValueError("Invalid block index for coinbase")
    if not isinstance(total_fees, int) or total_fees < 0:
        raise ValueError("Invalid total fees")

    amount = get_block_reward(block_index) + total_fees
    if amount <= 0:
        raise ValueError("Block reward has reached zero")

    data = {
        "sender": COINBASE_SENDER,
        "receiver": miner_address,
        "amount": amount,
        "nonce": block_index,
        "public_key": "0" * 64,
    }
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    tx_hash = hashlib.sha256(b"NOVEX-COINBASE:" + raw).hexdigest()

    return {
        "data": data,
        "signature": tx_hash,
    }

def verify_coinbase_transaction(tx: dict, block_index: int, total_fees: int = 0) -> bool:
    try:
        data = tx["data"]
        if data.get("sender") != COINBASE_SENDER:
            return False
        miner_address = data.get("receiver", "")
        if not isinstance(miner_address, str) or not miner_address.startswith("NVX"):
            return False
        expected_amount = get_block_reward(block_index) + total_fees
        if data.get("amount") != expected_amount or expected_amount <= 0:
            return False
        if data.get("nonce") != block_index:
            return False
        expected_tx = create_coinbase_transaction(miner_address, block_index, total_fees=total_fees)
        return tx.get("signature") == expected_tx["signature"]
    except Exception:
        return False
