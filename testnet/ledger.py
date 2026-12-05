from testnet.transaction import verify_transaction
from mining.rewards import COINBASE_SENDER, verify_coinbase_transaction

class Ledger:
    def __init__(self):
        self.balances = {}
        self.nonces = {}
        self.transactions = set()

    def set_balance(self, address, amount):
        if (
            not isinstance(amount, int)
            or isinstance(amount, bool)
            or amount < 0
        ):
            raise ValueError("Invalid balance")

        self.balances[address] = amount

    def get_balance(self, address):
        return self.balances.get(address, 0)

    def apply_transaction(self, tx, block_index=None, allow_coinbase=False, expected_fees=0):
        data = tx.get("data", {})
        sender = data.get("sender")
        receiver = data.get("receiver")
        amount = data.get("amount")
        nonce = data.get("nonce")
        fee = data.get("fee", 0)

        if sender == COINBASE_SENDER:
            if not allow_coinbase or block_index is None:
                return False, "Coinbase transaction not allowed outside block mining"
            if not verify_coinbase_transaction(tx, block_index, total_fees=expected_fees):
                return False, "Invalid coinbase reward transaction"
            tx_id = tx["signature"]
            if tx_id in self.transactions:
                return False, "Duplicate coinbase transaction"
            self.balances[receiver] = self.get_balance(receiver) + amount
            self.transactions.add(tx_id)
            return True, "Coinbase reward applied"

        if not verify_transaction(tx):
            return False, "Invalid signature"

        if sender == receiver:
            return False, "Sender and receiver must differ"

        tx_id = tx["signature"]
        if tx_id in self.transactions:
            return False, "Duplicate transaction"

        expected_nonce = self.nonces.get(sender, 0)
        if nonce != expected_nonce:
            return False, "Invalid or reused nonce"

        total_deduct = amount + fee
        if self.get_balance(sender) < total_deduct:
            return False, "Insufficient balance (amount + fee)"

        self.balances[sender] -= total_deduct
        self.balances[receiver] = self.get_balance(receiver) + amount

        self.nonces[sender] = expected_nonce + 1
        self.transactions.add(tx_id)

        return True, "Transaction accepted"

    def rebuild_from_chain(self, chain, initial_balances):
        rebuilt = Ledger()

        for address, amount in initial_balances.items():
            rebuilt.set_balance(address, amount)

        for block in chain.chain[1:]:
            coinbase_count = 0
            block_fees = sum(
                tx.get("data", {}).get("fee", 0)
                for tx in block.transactions
                if tx.get("data", {}).get("sender") != COINBASE_SENDER
            )
            for tx in block.transactions:
                is_cb = tx.get("data", {}).get("sender") == COINBASE_SENDER
                if is_cb:
                    coinbase_count += 1
                    if coinbase_count > 1:
                        return False, "Multiple coinbase transactions in a single block"

                result, message = rebuilt.apply_transaction(
                    tx,
                    block_index=block.index,
                    allow_coinbase=True,
                    expected_fees=block_fees
                )
                if not result:
                    return False, "Invalid blockchain transaction: " + message

        self.balances = rebuilt.balances
        self.nonces = rebuilt.nonces
        self.transactions = rebuilt.transactions

        return True, "Ledger restored successfully"
