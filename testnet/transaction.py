import json
import hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey
)
from cryptography.exceptions import InvalidSignature

def wallet_address(public_key):
    return "NVX" + hashlib.sha256(public_key).hexdigest()[:40]

def transaction_data(sender, receiver, amount, nonce, public_key, fee=0):
    payload = {
        "sender": sender,
        "receiver": receiver,
        "amount": amount,
        "nonce": nonce,
        "public_key": public_key.hex()
    }
    if fee > 0:
        payload["fee"] = fee
    return payload

def canonical_data(data):
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":")
    ).encode()

def create_transaction(private_key, receiver, amount, nonce, fee=0):
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise ValueError("Amount must be a positive integer")

    if not isinstance(nonce, int) or isinstance(nonce, bool) or nonce < 0:
        raise ValueError("Invalid nonce")

    if not isinstance(fee, int) or isinstance(fee, bool) or fee < 0:
        raise ValueError("Fee must be a non-negative integer")

    public_key = private_key.public_key().public_bytes_raw()
    sender = wallet_address(public_key)

    data = transaction_data(
        sender, receiver, amount, nonce, public_key, fee=fee
    )

    signature = private_key.sign(canonical_data(data))

    return {
        "data": data,
        "signature": signature.hex()
    }

def verify_transaction(transaction):
    try:
        data = transaction["data"]
        signature = bytes.fromhex(transaction["signature"])
        public_key = bytes.fromhex(data["public_key"])

        if wallet_address(public_key) != data["sender"]:
            return False

        if not isinstance(data["amount"], int) or isinstance(data["amount"], bool) or data["amount"] <= 0:
            return False

        if not isinstance(data["nonce"], int) or isinstance(data["nonce"], bool) or data["nonce"] < 0:
            return False

        fee = data.get("fee", 0)
        if not isinstance(fee, int) or isinstance(fee, bool) or fee < 0:
            return False

        key = Ed25519PublicKey.from_public_bytes(public_key)
        key.verify(signature, canonical_data(data))

        return True

    except (KeyError, ValueError, TypeError, InvalidSignature):
        return False
