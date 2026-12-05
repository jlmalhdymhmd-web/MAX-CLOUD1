import sys
from pathlib import Path as _Path
_ROOT = str(_Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
import os
import sys
import json
import base64
import argparse
import urllib.request
import urllib.error
from pathlib import Path
from getpass import getpass

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

from testnet.transaction import create_transaction, wallet_address
from testnet.node import NovexNode

DEFAULT_WALLET = Path("wallet/novex_wallet.enc")
AAD = b"NOVEX-WALLET-V1"

def derive_key(password: str, salt: bytes) -> bytes:
    kdf = Scrypt(
        salt=salt,
        length=32,
        n=2**14,
        r=8,
        p=1
    )
    return kdf.derive(password.encode("utf-8"))

def unlock_wallet(wallet_path: Path, password: str = None):
    if not wallet_path.exists():
        raise FileNotFoundError(f"Wallet file not found: {wallet_path}")

    if password is None:
        password = getpass(f"Enter password for {wallet_path.name}: ")

    data = json.loads(wallet_path.read_text(encoding="utf-8"))
    salt = base64.b64decode(data["salt"])
    nonce = base64.b64decode(data["nonce"])
    encrypted = base64.b64decode(data["encrypted_key"])

    key = derive_key(password, salt)
    try:
        private_bytes = AESGCM(key).decrypt(nonce, encrypted, AAD)
    except InvalidTag:
        raise ValueError("Wrong password or damaged wallet file.")

    private_key = Ed25519PrivateKey.from_private_bytes(private_bytes)
    public_bytes = private_key.public_key().public_bytes_raw()
    address = wallet_address(public_bytes)
    return private_key, public_bytes.hex(), address

def create_new_wallet(wallet_path: Path, password: str = None):
    if wallet_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing wallet: {wallet_path}")

    if password is None:
        password = getpass("Create wallet password (min 12 chars): ")
        confirm = getpass("Confirm password: ")
        if password != confirm:
            raise ValueError("Passwords do not match.")

    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters.")

    private_key = Ed25519PrivateKey.generate()
    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption()
    )

    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = derive_key(password, salt)
    encrypted = AESGCM(key).encrypt(nonce, private_bytes, AAD)

    payload = {
        "version": 1,
        "salt": base64.b64encode(salt).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "encrypted_key": base64.b64encode(encrypted).decode("ascii")
    }

    wallet_path.parent.mkdir(parents=True, exist_ok=True)
    wallet_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.chmod(wallet_path, 0o600)

    public_bytes = private_key.public_key().public_bytes_raw()
    return wallet_address(public_bytes)

def remote_get_balance(node_url: str, address: str):
    url = f"{node_url.rstrip('/')}/api/balance/{address}"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return int(data["balance"]), int(data["nonce"])

def remote_submit_tx(node_url: str, tx: dict):
    url = f"{node_url.rstrip('/')}/api/transactions"
    body = json.dumps(tx).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        try:
            return json.loads(err_body)
        except Exception:
            return {"success": False, "message": err_body}

def get_account_state(address: str, node_url: str = None):
    if node_url:
        return remote_get_balance(node_url, address)
    node = NovexNode()
    balance = node.ledger.get_balance(address)
    nonce = node.ledger.nonces.get(address, 0)
    node.close()
    return balance, nonce

def cmd_info(args):
    wallet_path = Path(args.wallet)
    _, pub_hex, address = unlock_wallet(wallet_path)
    balance, nonce = get_account_state(address, args.node)

    print("\n=== NOVEX WALLET INFO ===")
    print("Node      :", args.node if args.node else "Local SQLite Node")
    print("File      :", wallet_path)
    print("Address   :", address)
    print("Public Key:", pub_hex)
    print("Balance   :", balance, "NVX")
    print("Nonce     :", nonce)

def cmd_balance(args):
    balance, nonce = get_account_state(args.address, args.node)
    print(f"Node   : {args.node if args.node else 'Local SQLite Node'}")
    print(f"Address: {args.address}")
    print(f"Balance: {balance} NVX | Nonce: {nonce}")

def cmd_send(args):
    wallet_path = Path(args.wallet)
    receiver = args.to.strip()
    amount = int(args.amount)
    fee = int(args.fee)

    if not receiver.startswith("NVX") or len(receiver) != 43:
        print("Error: Invalid NVX receiver address format.")
        return

    private_key, _, sender = unlock_wallet(wallet_path)
    current_balance, current_nonce = get_account_state(sender, args.node)

    print(f"\nNode     : {args.node if args.node else 'Local SQLite Node'}")
    print(f"Sender   : {sender}")
    print(f"Balance  : {current_balance} NVX")
    print(f"Receiver : {receiver}")
    print(f"Amount   : {amount} NVX | Fee: {fee} NVX")
    print(f"Nonce    : {current_nonce}")

    if current_balance < (amount + fee):
        del private_key
        print("Error: Insufficient balance.")
        return

    tx = create_transaction(private_key, receiver, amount, current_nonce, fee=fee)
    del private_key

    if args.node:
        res = remote_submit_tx(args.node, tx)
        if res.get("success"):
            new_balance, _ = get_account_state(sender, args.node)
            print("\nRemote Transaction Mined Successfully!")
            print("Tx ID      :", tx["signature"])
            print("Block Index:", res.get("block_index"))
            print("Block Hash :", res.get("block_hash"))
            print("New Balance:", new_balance, "NVX")
        else:
            print("Remote Transaction Rejected:", res.get("message"))
        return

    node = NovexNode()
    accepted, msg = node.submit_transaction(tx)
    if not accepted:
        node.close()
        print("Transaction Rejected:", msg)
        return

    block = node.mine_pending()
    new_balance = node.ledger.get_balance(sender)
    node.close()

    if block:
        print("\nTransaction Mined Successfully!")
        print("Tx ID      :", tx["signature"])
        print("Block Index:", block.index)
        print("Block Hash :", block.hash)
        print("New Balance:", new_balance, "NVX")
    else:
        print("Error: Transaction accepted but mining failed.")

def cmd_create(args):
    wallet_path = Path(args.wallet)
    address = create_new_wallet(wallet_path)
    print(f"\nNew encrypted wallet created at: {wallet_path}")
    print(f"Address: {address}")

def cmd_mine(args):
    miner = args.to.strip()
    if not miner.startswith("NVX") or len(miner) != 43:
        print("Error: Invalid NVX miner address format.")
        return

    node = NovexNode()
    block = node.mine_pending(miner_address=miner)
    new_balance = node.ledger.get_balance(miner)
    node.close()

    if block:
        print("\nBlock Mined Successfully!")
        print("Block Index  :", block.index)
        print("Block Hash   :", block.hash)
        print("Nonce        :", block.nonce)
        print("Miner Address:", miner)
        print("Miner Balance:", new_balance, "NVX")
    else:
        print("Error: Mining failed.")

def main():
    parser = argparse.ArgumentParser(description="NOVEX COIN (NVX) Wallet Client")
    parser.add_argument("--node", default=None, help="Optional remote node URL (e.g. http://127.0.0.1:5000)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_info = sub.add_parser("info", help="Unlock wallet and show address & balance")
    p_info.add_argument("--wallet", default=str(DEFAULT_WALLET), help="Path to .enc wallet file")
    p_info.set_defaults(func=cmd_info)

    p_bal = sub.add_parser("balance", help="Check balance of any NVX address")
    p_bal.add_argument("address", help="NVX address")
    p_bal.set_defaults(func=cmd_balance)

    p_send = sub.add_parser("send", help="Sign and send NVX transaction")
    p_send.add_argument("--wallet", default=str(DEFAULT_WALLET), help="Sender .enc wallet file")
    p_send.add_argument("--to", required=True, help="Receiver NVX address")
    p_send.add_argument("--amount", type=int, required=True, help="Amount in NVX (integer)")
    p_send.add_argument("--fee", type=int, default=0, help="Optional miner fee in NVX (default: 0)")
    p_send.set_defaults(func=cmd_send)

    p_create = sub.add_parser("create", help="Create a new encrypted wallet")
    p_create.add_argument("--wallet", required=True, help="Output path for new .enc file")
    p_create.set_defaults(func=cmd_create)

    p_mine = sub.add_parser("mine", help="Mine a new block and claim NVX block reward")
    p_mine.add_argument("--to", required=True, help="Miner NVX address to receive block reward")
    p_mine.set_defaults(func=cmd_mine)

    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as e:
        print("Error:", e)
        sys.exit(1)

if __name__ == "__main__":
    main()
