import hashlib
import json
import time


class Block:
    def __init__(self, index, transactions, previous_hash):
        self.index = index
        self.timestamp = int(time.time())
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = 0
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        data = {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }

        encoded = json.dumps(
            data,
            sort_keys=True,
            separators=(",", ":")
        ).encode()

        return hashlib.sha256(encoded).hexdigest()

    def mine(self, difficulty=3):
        target = "0" * difficulty

        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.calculate_hash()

        return self.hash

    def is_valid(self, difficulty=3):
        return (
            self.hash == self.calculate_hash()
            and self.hash.startswith("0" * difficulty)
        )

    @classmethod
    def from_database(cls, row):
        block = cls.__new__(cls)

        block.index = row[0]
        block.timestamp = int(row[1]) if float(row[1]).is_integer() else row[1]
        block.transactions = json.loads(row[2])
        block.previous_hash = row[3]
        block.nonce = row[4]
        block.hash = row[5]

        return block
