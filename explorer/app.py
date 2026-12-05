import json
from flask import Flask, render_template, request, jsonify
from database.storage import NovexStorage
from testnet.transaction import verify_transaction
from testnet.node import NovexNode
from blockchain.network import NovexNetwork, deserialize_block
from api.rpc import handle_rpc_request

app = Flask(__name__)
from pathlib import Path

def check_admin_key(req):
    key_file = Path("server/admin.key")
    if not key_file.exists():
        return True
    expected = key_file.read_text(encoding="utf-8").strip()
    provided = req.headers.get("X-Admin-Key", "").strip()
    return secrets_compare(provided, expected)

def secrets_compare(a, b):
    import hmac
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


@app.route("/web-wallet")
def web_wallet(): return render_template("web_wallet.html")

@app.route("/")
def home():
    db = NovexStorage()
    stats = db.get_statistics()
    rows = db.get_blocks()
    db.close()

    blocks = []
    for row in reversed(rows):
        block = dict(row)
        block["transactions"] = json.loads(block["transactions"])
        blocks.append(block)

    return render_template(
        "index.html",
        stats=stats,
        blocks=blocks
    )

@app.route("/block/<int:block_id>")
def block_details(block_id):
    db = NovexStorage()
    rows = db.get_blocks()
    db.close()

    row = next(
        (b for b in rows if b["block_index"] == block_id),
        None
    )

    if row is None:
        return "Block not found", 404

    block = dict(row)
    block["transactions"] = json.loads(block["transactions"])

    return render_template("block.html", block=block)

@app.route("/transaction/<tx_id>")
def transaction_details(tx_id):
    db = NovexStorage()
    tx = db.get_transaction(tx_id)
    db.close()

    if tx is None:
        return "Transaction not found", 404

    tx = dict(tx)

    tx_data = {
        "sender": tx["sender"],
        "receiver": tx["receiver"],
        "amount": tx["amount"],
        "nonce": tx["nonce"],
        "public_key": tx["public_key"]
    }
    if tx.get("fee", 0) > 0:
        tx_data["fee"] = tx["fee"]
    transaction = {
        "data": tx_data,
        "signature": tx["signature"]
    }

    valid = verify_transaction(transaction)

    return render_template(
        "transaction.html",
        tx=tx,
        valid=valid
    )

@app.route("/wallet")
def wallet_search():
    address = request.args.get("address", "").strip()
    transactions = []
    incoming = 0
    outgoing = 0
    balance = 0
    initial_balance = 0
    nonce = 0
    found = False

    if address:
        node = NovexNode()
        balance = node.ledger.get_balance(address)
        nonce = node.ledger.nonces.get(address, 0)
        initial_balances = node.storage.get_initial_balances()
        initial_balance = initial_balances.get(address, 0)
        transactions = [
            dict(tx) for tx in node.storage.search_wallet(address)
        ]
        node.close()

        for tx in transactions:
            if tx["receiver"] == address:
                incoming += tx["amount"]
            if tx["sender"] == address:
                outgoing += tx["amount"]

        found = bool(transactions) or (address in initial_balances)

    return render_template(
        "wallet.html",
        address=address,
        transactions=transactions,
        incoming=incoming,
        outgoing=outgoing,
        balance=balance,
        initial_balance=initial_balance,
        nonce=nonce,
        found=found
    )

# --- NOVEX NODE JSON API & P2P CONSENSUS ---

@app.route("/api/status", methods=["GET"])
def api_status():
    node = NovexNode()
    net = NovexNetwork(node)
    status = node.status()
    status["peers_count"] = len(net.list_peers())
    node.close()
    return jsonify(status)

@app.route("/api/balance/<address>", methods=["GET"])
def api_balance(address):
    node = NovexNode()
    balance = node.ledger.get_balance(address)
    nonce = node.ledger.nonces.get(address, 0)
    node.close()
    return jsonify({
        "address": address,
        "balance": balance,
        "nonce": nonce
    })

@app.route("/api/chain", methods=["GET"])
def api_chain():
    node = NovexNode()
    net = NovexNetwork(node)
    chain_data = net.export_chain()
    node.close()
    return jsonify({
        "height": len(chain_data),
        "chain": chain_data
    })

@app.route("/api/peers", methods=["GET"])
def api_get_peers():
    node = NovexNode()
    net = NovexNetwork(node)
    peers = net.list_peers()
    node.close()
    return jsonify({"peers": peers})

@app.route("/api/peers", methods=["POST"])
def api_add_peer():
    if not check_admin_key(request):
        return jsonify({"success": False, "message": "Unauthorized: invalid or missing X-Admin-Key"}), 401
    payload = request.get_json(silent=True) or {}
    peer_url = payload.get("peer_url", "").strip()
    if not peer_url:
        return jsonify({"success": False, "message": "peer_url is required"}), 400

    node = NovexNode()
    net = NovexNetwork(node)
    try:
        clean_url = net.register_peer(peer_url)
        peers = net.list_peers()
        node.close()
        return jsonify({"success": True, "peer": clean_url, "peers": peers}), 201
    except Exception as e:
        node.close()
        return jsonify({"success": False, "message": str(e)}), 400

@app.route("/api/sync", methods=["POST"])
def api_sync():
    node = NovexNode()
    net = NovexNetwork(node)
    result = net.sync_with_peers()
    node.close()
    return jsonify(result)

@app.route("/api/blocks/receive", methods=["POST"])
def api_receive_block():
    payload = request.get_json(silent=True) or {}
    block_data = payload.get("block")
    if not block_data:
        return jsonify({"success": False, "message": "Missing block payload"}), 400

    node = NovexNode()
    net = NovexNetwork(node)
    try:
        incoming_block = deserialize_block(block_data)
    except Exception as e:
        node.close()
        return jsonify({"success": False, "message": f"Invalid block: {e}"}), 400

    last_block = node.chain.last_block
    if incoming_block.index == last_block.index + 1 and incoming_block.previous_hash == last_block.hash:
        candidate = net.export_chain() + [block_data]
        ok, msg = net.replace_chain_if_longer(candidate)
        node.close()
        return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

    if incoming_block.index > last_block.index + 1:
        sync_res = net.sync_with_peers()
        node.close()
        return jsonify({"success": sync_res["replaced"], "message": "Triggered full chain sync", "sync": sync_res})

    node.close()
    return jsonify({"success": False, "message": "Block ignored (already known or stale)"}), 200

@app.route("/api/transactions", methods=["POST"])
def api_submit_transaction():
    tx = request.get_json(silent=True)
    if not tx:
        return jsonify({"success": False, "message": "Invalid JSON payload"}), 400

    node = NovexNode()
    net = NovexNetwork(node)
    success, message = node.submit_transaction(tx)
    if success:
        block = node.mine_pending()
        if block:
            broadcast_res = net.broadcast_block(block)
            node.close()
            return jsonify({
                "success": True,
                "message": "Transaction accepted, mined, and broadcast",
                "block_index": block.index,
                "block_hash": block.hash,
                "broadcast": broadcast_res
            }), 201
        node.close()
        return jsonify({"success": False, "message": "Failed to mine block"}), 500
    node.close()
    return jsonify({"success": False, "message": message}), 400


@app.route("/rpc", methods=["POST"])
def json_rpc_endpoint():
    payload = request.get_json(silent=True)
    response = handle_rpc_request(payload)
    status_code = 400 if "error" in response else 200
    return jsonify(response), status_code

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
