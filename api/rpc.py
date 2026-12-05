import json
from testnet.node import NovexNode
from blockchain.network import NovexNetwork, serialize_block

def is_valid_nvx_address(address: str) -> bool:
    if not isinstance(address, str):
        return False
    if not address.startswith("NVX") or len(address) != 43:
        return False
    hex_part = address[3:]
    return all(c in "0123456789abcdef" for c in hex_part)

def handle_rpc_request(payload: dict) -> dict:
    req_id = payload.get("id", 1) if isinstance(payload, dict) else None

    if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0" or "method" not in payload:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32600, "message": "Invalid JSON-RPC 2.0 Request"}
        }

    method = payload["method"]
    params = payload.get("params", {})

    node = NovexNode()
    try:
        current_height = len(node.chain.chain)
        latest_index = current_height - 1

        if method == "nvx_blockNumber":
            result = latest_index

        elif method == "nvx_networkInfo":
            net = NovexNetwork(node)
            result = {
                "coin": "NOVEX COIN",
                "ticker": "NVX",
                "network": "NOVEX NETWORK",
                "height": current_height,
                "latest_block": latest_index,
                "valid": node.chain.is_valid(),
                "peers": len(net.list_peers()),
                "recommended_confirmations": 6
            }

        elif method == "nvx_validateAddress":
            address = params.get("address", "") if isinstance(params, dict) else (params[0] if params else "")
            result = {
                "address": address,
                "is_valid": is_valid_nvx_address(address)
            }

        elif method == "nvx_getBalance":
            address = params.get("address", "") if isinstance(params, dict) else (params[0] if params else "")
            if not is_valid_nvx_address(address):
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid NVX address"}}
            result = {
                "address": address,
                "balance": node.ledger.get_balance(address),
                "nonce": node.ledger.nonces.get(address, 0)
            }

        elif method == "nvx_getBlockByNumber":
            idx = int(params.get("block_index") if isinstance(params, dict) else params[0])
            if idx < 0 or idx >= current_height:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32001, "message": "Block not found"}}
            block_dict = serialize_block(node.chain.chain[idx])
            block_dict["confirmations"] = current_height - idx
            result = block_dict

        elif method == "nvx_getTransactionByHash":
            tx_id = params.get("tx_id", "") if isinstance(params, dict) else (params[0] if params else "")
            row = node.storage.get_transaction(tx_id)
            if row is None:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": "Transaction not found"}}
            tx = dict(row)
            tx["confirmations"] = current_height - int(tx["block_index"])
            result = tx

        elif method == "nvx_sendRawTransaction":
            tx = params.get("tx") if isinstance(params, dict) else (params[0] if params else None)
            if not isinstance(tx, dict):
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Missing transaction object"}}
            ok, msg = node.submit_transaction(tx)
            if not ok:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32003, "message": msg}}
            block = node.mine_pending()
            if not block:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32004, "message": "Mining failed"}}
            net = NovexNetwork(node)
            net.broadcast_block(block)
            result = {
                "tx_id": tx["signature"],
                "block_index": block.index,
                "block_hash": block.hash,
                "confirmations": 1
            }

        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"}
            }

        return {"jsonrpc": "2.0", "id": req_id, "result": result}
    finally:
        node.close()
