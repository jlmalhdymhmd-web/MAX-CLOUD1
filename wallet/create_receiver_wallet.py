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

WALLET_FILE = Path("wallet/receiver_wallet.enc")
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

def main():
    if WALLET_FILE.exists():
        print("Receiver wallet already exists. Not overwriting.")
        return

    password = getpass("Create receiver wallet password: ")

    if len(password) < 12:
        print("Password must be at least 12 characters.")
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

    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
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

    WALLET_FILE.write_text(json.dumps(data), encoding="utf-8")
    os.chmod(WALLET_FILE, 0o600)

    address = "NVX" + hashlib.sha256(public_key).hexdigest()[:40]

    print("\n===== NOVEX RECEIVER WALLET =====")
    print("Address:", address)
    print("Public Key:", public_key.hex())
    print("Encrypted wallet:", WALLET_FILE)
    print("Wallet created successfully.")

if __name__ == "__main__":
    main()
