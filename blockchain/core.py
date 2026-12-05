import hashlib
import json
import time

class Blockchain:
    def __init__(self, difficulty=3):
        self.chain = []
        self.pending_transactions = []
        self.difficulty = difficulty
        self.create_genesis_block()

    def create_genesis_block(self):
        block = {
            "index": 0,
            "timestamp": time.time(),
            "transactions": [],
            "proof": 0,
            "previous_hash": "0"
        }
        block["hash"] = self.calculate_hash(block)
        self.chain.append(block)

    def calculate_hash(self, block):
        data = {k: v for k, v in block.items() if k != "hash"}
        encoded = json.dumps(
            data, sort_keys=True
        ).encode()
        return hashlib.sha256(encoded).hexdigest()

    def add_transaction(self, sender, receiver, amount):
        if not sender or not receiver:
            raise ValueError("Invalid address")

        if not isinstance(amount, int) or amount <= 0:
            raise ValueError("Amount must be a positive integer")

        self.pending_transactions.append({
            "sender": sender,
            "receiver": receiver,
            "amount": amount
        })

    def mine_block(self):
        previous = self.chain[-1]

        block = {
            "index": len(self.chain),
            "timestamp": time.time(),
            "transactions": self.pending_transactions.copy(),
            "proof": 0,
            "previous_hash": previous["hash"]
        }

        target = "0" * self.difficulty

        while True:
            block["hash"] = self.calculate_hash(block)

            if block["hash"].startswith(target):
                break

            block["proof"] += 1

        self.chain.append(block)
        self.pending_transactions.clear()

        return block

    def is_valid(self):
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            if current["hash"] != self.calculate_hash(current):
                return False

            if current["previous_hash"] != previous["hash"]:
                return False

            if not current["hash"].startswith(
                "0" * self.difficulty
            ):
                return False

        return True

    def get_balance(self, address):
        balance = 0

        for block in self.chain:
            for tx in block["transactions"]:
                if tx["sender"] == address:
                    balance -= tx["amount"]
                if tx["receiver"] == address:
                    balance += tx["amount"]

        return balance
