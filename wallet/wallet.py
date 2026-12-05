import os
import hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

class NovexWallet:

    def __init__(self):
        self.private_key = Ed25519PrivateKey.generate()
        self.public_key = self.private_key.public_key()

    def get_public_key(self):
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        ).hex()

    def get_address(self):
        public_key = self.get_public_key()
        return "NVX" + hashlib.sha256(
            bytes.fromhex(public_key)
        ).hexdigest()[:40]

    def sign(self, message):
        return self.private_key.sign(
            message.encode()
        ).hex()

    def verify(self, message, signature):
        try:
            self.public_key.verify(
                bytes.fromhex(signature),
                message.encode()
            )
            return True
        except Exception:
            return False


if __name__ == "__main__":
    wallet = NovexWallet()

    message = "NOVEX TEST TRANSACTION"

    signature = wallet.sign(message)

    print("NOVEX WALLET")
    print("Address:", wallet.get_address())
    print("Public Key:", wallet.get_public_key())
    print("Signature Valid:", wallet.verify(message, signature))
