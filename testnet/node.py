from copy import deepcopy

from testnet.chain import Blockchain
from testnet.ledger import Ledger
from testnet.transaction import verify_transaction
from database.storage import NovexStorage
from mining.rewards import create_coinbase_transaction, COINBASE_SENDER

class NovexNode:
    def __init__(self):
        self.chain = Blockchain()
        self.ledger = Ledger()
        self.pending_transactions = []
        self.storage = NovexStorage()

        rows = self.storage.get_blocks()
        if rows:
            if not self.chain.load_blocks(rows):
                raise ValueError("Stored blockchain in database is invalid!")
        else:
            self.storage.save_block(self.chain.chain[0])

        initial_balances = self.storage.get_initial_balances()
        success, msg = self.ledger.rebuild_from_chain(self.chain, initial_balances)
        if not success:
            raise ValueError(f"Failed to rebuild ledger: {msg}")

    def fund_test_wallet(self, address, amount):
        self.storage.save_initial_balance(address, amount)
        initial_balances = self.storage.get_initial_balances()
        self.ledger.rebuild_from_chain(self.chain, initial_balances)

    def submit_transaction(self, tx):
        if tx.get("data", {}).get("sender") == COINBASE_SENDER:
            return False, "Coinbase transactions cannot be submitted directly"

        if not verify_transaction(tx):
            return False, "Invalid signature"

        temporary_ledger = deepcopy(self.ledger)

        for pending_tx in self.pending_transactions:
            result, message = temporary_ledger.apply_transaction(pending_tx)
            if not result:
                return False, "Pending transaction error: " + message

        result, message = temporary_ledger.apply_transaction(tx)
        if not result:
            return False, message

        self.pending_transactions.append(tx)
        return True, "Transaction accepted"

    def mine_pending(self, miner_address=None):
        if not self.pending_transactions and not miner_address:
            return None

        next_index = self.chain.last_block.index + 1
        total_fees = sum(
            tx.get("data", {}).get("fee", 0)
            for tx in self.pending_transactions
        )
        block_txs = []

        if miner_address:
            cb_tx = create_coinbase_transaction(
                miner_address,
                next_index,
                total_fees=total_fees
            )
            block_txs.append(cb_tx)

        block_txs.extend(self.pending_transactions)

        temporary_ledger = deepcopy(self.ledger)

        for tx in block_txs:
            result, message = temporary_ledger.apply_transaction(
                tx,
                block_index=next_index,
                allow_coinbase=True,
                expected_fees=total_fees
            )
            if not result:
                return None

        block = self.chain.add_block(block_txs)

        if not self.chain.is_valid():
            self.chain.chain.pop()
            return None

        try:
            self.storage.save_block(block)
        except Exception:
            self.chain.chain.pop()
            raise

        self.ledger = temporary_ledger
        self.pending_transactions.clear()

        return block

    def status(self):
        return {
            "blocks": len(self.chain.chain),
            "pending": len(self.pending_transactions),
            "valid": self.chain.is_valid(),
            "saved_blocks": len(self.storage.get_blocks()),
            "difficulty": self.chain.get_current_difficulty()
        }

    def close(self):
        self.storage.close()
