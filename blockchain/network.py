import json
import urllib.request
import urllib.error
from urllib.parse import urlparse

from testnet.block import Block
from testnet.chain import Blockchain
from testnet.ledger import Ledger


def normalize_peer_url(url: str) -> str:
    url = url.strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid peer URL: {url}")
    return f"{parsed.scheme}://{parsed.netloc}"


def serialize_block(block: Block) -> dict:
    return {
        "index": block.index,
        "timestamp": block.timestamp,
        "transactions": block.transactions,
        "previous_hash": block.previous_hash,
        "nonce": block.nonce,
        "hash": block.hash,
    }


def deserialize_block(data: dict) -> Block:
    row = (
        int(data["index"]),
        int(data["timestamp"]),
        json.dumps(data["transactions"]),
        str(data["previous_hash"]),
        int(data["nonce"]),
        str(data["hash"]),
    )
    return Block.from_database(row)


class NovexNetwork:
    def __init__(self, node, timeout: float = 3.0):
        self.node = node
        self.timeout = timeout

    def register_peer(self, peer_url: str) -> str:
        clean_url = normalize_peer_url(peer_url)
        self.node.storage.add_peer(clean_url)
        return clean_url

    def list_peers(self) -> list:
        return self.node.storage.get_peers()

    def remove_peer(self, peer_url: str):
        clean_url = normalize_peer_url(peer_url)
        self.node.storage.remove_peer(clean_url)

    def _http_get_json(self, url: str) -> dict:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _http_post_json(self, url: str, payload: dict) -> dict:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def export_chain(self) -> list:
        return [serialize_block(b) for b in self.node.chain.chain]

    def validate_remote_chain(self, raw_blocks: list):
        if not isinstance(raw_blocks, list) or len(raw_blocks) == 0:
            return False, "Empty chain", None, None

        try:
            blocks = [deserialize_block(b) for b in raw_blocks]
        except Exception as e:
            return False, f"Malformed block data: {e}", None, None

        # التأكد من تطابق Genesis Block مع شبكتنا
        local_genesis = self.node.chain.chain[0]
        if (
            blocks[0].index != 0
            or blocks[0].hash != local_genesis.hash
            or blocks[0].previous_hash != local_genesis.previous_hash
        ):
            return False, "Genesis block mismatch (different network)", None, None

        temp_chain = Blockchain(difficulty=self.node.chain.difficulty)
        temp_chain.chain = blocks

        if not temp_chain.is_valid():
            return False, "Invalid proof-of-work or hash linkage", None, None

        temp_ledger = Ledger()
        initial_balances = self.node.storage.get_initial_balances()
        ok, msg = temp_ledger.rebuild_from_chain(temp_chain, initial_balances)
        if not ok:
            return False, f"Invalid transaction state: {msg}", None, None

        return True, "Valid chain", temp_chain, temp_ledger

    def replace_chain_if_longer(self, raw_blocks: list):
        if len(raw_blocks) <= len(self.node.chain.chain):
            return False, "Local chain is already up to date or longer"

        valid, msg, new_chain, new_ledger = self.validate_remote_chain(raw_blocks)
        if not valid:
            return False, msg

        # استبدال السلسلة وحفظ البلوكات الجديدة في SQLite
        self.node.chain = new_chain
        self.node.ledger = new_ledger
        self.node.pending_transactions.clear()

        for block in new_chain.chain:
            self.node.storage.save_block(block)

        return True, f"Chain synchronized to height {len(new_chain.chain)}"

    def sync_with_peers(self) -> dict:
        peers = self.list_peers()
        results = {}
        replaced = False

        for peer in peers:
            try:
                data = self._http_get_json(f"{peer}/api/chain")
                remote_blocks = data.get("chain", [])
                ok, msg = self.replace_chain_if_longer(remote_blocks)
                if ok:
                    replaced = True
                results[peer] = {"synced": ok, "message": msg}
            except Exception as e:
                results[peer] = {"synced": False, "message": str(e)}

        return {
            "replaced": replaced,
            "current_height": len(self.node.chain.chain),
            "peers": results,
        }

    def broadcast_block(self, block: Block) -> dict:
        payload = {"block": serialize_block(block)}
        results = {}
        for peer in self.list_peers():
            try:
                res = self._http_post_json(f"{peer}/api/blocks/receive", payload)
                results[peer] = res
            except Exception as e:
                results[peer] = {"success": False, "message": str(e)}
        return results

    def broadcast_transaction(self, tx: dict) -> dict:
        results = {}
        for peer in self.list_peers():
            try:
                res = self._http_post_json(f"{peer}/api/transactions/receive", tx)
                results[peer] = res
            except Exception as e:
                results[peer] = {"success": False, "message": str(e)}
        return results
