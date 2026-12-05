import os
import json
import base64
import hashlib
from pathlib import Path
from getpass import getpass

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

WALLET_FILE = Path("wallet/novex_wallet.enc")
AAD = b"NOVEX-WALLET-V1"

def derive_key(password, salt):
    kdf = Scrypt(
        salt=salt,
        length=32,
        n=2**14,
        r=8,
        p=1
    )
    return kdf.derive(password.encode())

def create_wallet():
    if WALLET_FILE.exists():
        print("Wallet already exists. Do not overwrite it.")
        return

    password = getpass("Create wallet password: ")
    if len(password) < 12:
        print("Use a password of at least 12 characters.")
        return

    confirm = getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.")
        return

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

    data = {
        "version": 1,
        "salt": base64.b64encode(salt).decode(),
        "nonce": base64.b64encode(nonce).decode(),
        "encrypted_key": base64.b64encode(encrypted).decode()
    }

    WALLET_FILE.parent.mkdir(parents=True, exist_ok=True)
    WALLET_FILE.write_text(json.dumps(data), encoding="utf-8")
    os.chmod(WALLET_FILE, 0o600)

    print("NOVEX encrypted wallet created successfully.")

def open_wallet():
    if not WALLET_FILE.exists():
        print("No saved wallet. Create one first.")
        return

    password = getpass("Wallet password: ")

    try:
        data = json.loads(WALLET_FILE.read_text(encoding="utf-8"))
        salt = base64.b64decode(data["salt"])
        nonce = base64.b64decode(data["nonce"])
        encrypted = base64.b64decode(data["encrypted_key"])

        key = derive_key(password, salt)
        private_bytes = AESGCM(key).decrypt(nonce, encrypted, AAD)

        private_key = Ed25519PrivateKey.from_private_bytes(private_bytes)

        public_key = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )

        address = "NVX" + hashlib.sha256(public_key).hexdigest()[:40]

        print("\nNOVEX WALLET")
        print("Address:", address)
        print("Public Key:", public_key.hex())
        print("Wallet unlocked successfully.")

    except InvalidTag:
        print("Wrong password or damaged wallet file.")
    except Exception as error:
        print("Wallet error:", error)

if __name__ == "__main__":
    print("===== NOVEX SECURE WALLET =====")
    if WALLET_FILE.exists():
        open_wallet()
    else:
        create_wallet()
