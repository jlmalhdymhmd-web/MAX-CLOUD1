import sqlite3
import json
import time
from pathlib import Path

DB_PATH = Path(__file__).with_name("novex.db")


class NovexStorage:
    def __init__(self):
        self.connection = sqlite3.connect(DB_PATH)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        self.connection.execute("""
        CREATE TABLE IF NOT EXISTS blocks (
            block_index INTEGER PRIMARY KEY,
            timestamp REAL NOT NULL,
            transactions TEXT NOT NULL,
            previous_hash TEXT NOT NULL,
            nonce INTEGER NOT NULL,
            block_hash TEXT NOT NULL
        )
        """)

        self.connection.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            tx_id TEXT PRIMARY KEY,
            block_index INTEGER NOT NULL,
            sender TEXT NOT NULL,
            receiver TEXT NOT NULL,
            amount INTEGER NOT NULL,
            nonce INTEGER NOT NULL,
            public_key TEXT NOT NULL,
            signature TEXT NOT NULL,
            fee INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(block_index) REFERENCES blocks(block_index)
        )
        """)

        cols = [r[1] for r in self.connection.execute("PRAGMA table_info(transactions)").fetchall()]
        if "fee" not in cols:
            self.connection.execute("ALTER TABLE transactions ADD COLUMN fee INTEGER NOT NULL DEFAULT 0")

        self.connection.execute("""
        CREATE TABLE IF NOT EXISTS initial_balances (
            address TEXT PRIMARY KEY,
            balance INTEGER NOT NULL
        )
        """)

        self.connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_tx_sender
        ON transactions(sender)
        """)

        self.connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_tx_receiver
        ON transactions(receiver)
        """)

        self.connection.execute("""
        CREATE TABLE IF NOT EXISTS peers (
            peer_url TEXT PRIMARY KEY,
            added_at REAL NOT NULL
        )
        """)

        self.connection.commit()

    def save_initial_balance(self, address, amount):
        self.connection.execute("""
        INSERT OR REPLACE INTO initial_balances (address, balance)
        VALUES (?, ?)
        """, (address, amount))
        self.connection.commit()

    def get_initial_balances(self):
        rows = self.connection.execute("""
        SELECT address, balance FROM initial_balances
        """).fetchall()
        return {row["address"]: int(row["balance"]) for row in rows}

    def save_block(self, block):
        self.connection.execute("""
        INSERT OR REPLACE INTO blocks
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            block.index,
            block.timestamp,
            json.dumps(block.transactions),
            block.previous_hash,
            block.nonce,
            block.hash
        ))

        self.connection.execute(
            "DELETE FROM transactions WHERE block_index = ?",
            (block.index,)
        )

        for tx in block.transactions:
            data = tx["data"]
            self.connection.execute("""
            INSERT OR IGNORE INTO transactions
            (tx_id, block_index, sender, receiver, amount, nonce, public_key, signature, fee)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                tx["signature"],
                block.index,
                data["sender"],
                data["receiver"],
                data["amount"],
                data["nonce"],
                data["public_key"],
                tx["signature"],
                int(data.get("fee", 0))
            ))

        self.connection.commit()

    def get_blocks(self):
        return self.connection.execute("""
        SELECT block_index, timestamp, transactions,
               previous_hash, nonce, block_hash
        FROM blocks ORDER BY block_index
        """).fetchall()

    def get_transaction(self, tx_id):
        return self.connection.execute("""
        SELECT * FROM transactions WHERE tx_id = ?
        """, (tx_id,)).fetchone()

    def search_wallet(self, address):
        return self.connection.execute("""
        SELECT * FROM transactions
        WHERE sender = ? OR receiver = ?
        ORDER BY block_index DESC
        """, (address, address)).fetchall()

    def get_statistics(self):
        return {
            "blocks": self.connection.execute(
                "SELECT COUNT(*) FROM blocks"
            ).fetchone()[0],
            "transactions": self.connection.execute(
                "SELECT COUNT(*) FROM transactions"
            ).fetchone()[0],
            "wallets": self.connection.execute("""
                SELECT COUNT(*) FROM (
                    SELECT sender AS address FROM transactions
                    UNION
                    SELECT receiver AS address FROM transactions
                )
            """).fetchone()[0]
        }

    def add_peer(self, peer_url):
        self.connection.execute("""
        INSERT OR IGNORE INTO peers (peer_url, added_at)
        VALUES (?, ?)
        """, (peer_url.rstrip("/"), time.time()))
        self.connection.commit()

    def get_peers(self):
        rows = self.connection.execute("""
        SELECT peer_url FROM peers ORDER BY added_at
        """).fetchall()
        return [row["peer_url"] for row in rows]

    def remove_peer(self, peer_url):
        self.connection.execute(
            "DELETE FROM peers WHERE peer_url = ?",
            (peer_url.rstrip("/"),)
        )
        self.connection.commit()

    def close(self):
        self.connection.close()

    def reindex_transactions(self):
        from testnet.transaction import verify_transaction
        count = 0
        with self.connection:
            self.connection.execute("DELETE FROM transactions")
            rows = self.get_blocks()
            for row in rows:
                block_index = row["block_index"]
                transactions = json.loads(row["transactions"])
                for tx in transactions:
                    if not verify_transaction(tx):
                        continue
                    data = tx["data"]
                    self.connection.execute("""
                    INSERT OR IGNORE INTO transactions
                    (tx_id, block_index, sender, receiver, amount, nonce, public_key, signature, fee)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        tx["signature"],
                        block_index,
                        data["sender"],
                        data["receiver"],
                        data["amount"],
                        data["nonce"],
                        data["public_key"],
                        tx["signature"],
                        int(data.get("fee", 0))
                    ))
                    count += 1
        return count
