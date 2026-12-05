import sys
from pathlib import Path as _Path
_ROOT = str(_Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
import argparse
from testnet.node import NovexNode
from blockchain.network import NovexNetwork
from explorer.app import app

def main():
    parser = argparse.ArgumentParser(description="NOVEX NETWORK Full Node & Block Explorer")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="Bind port (default: 5000)")
    args = parser.parse_args()

    node = NovexNode()
    net = NovexNetwork(node)
    status = node.status()
    peers = net.list_peers()
    if peers:
        sync_res = net.sync_with_peers()
        status = node.status()
        print("Initial Peer Sync:", sync_res["replaced"], "| Height:", status["blocks"])
    node.close()

    print("========================================")
    print("  NOVEX NETWORK NODE & BLOCK EXPLORER")
    print(f"  Listening on : http://{args.host}:{args.port}")
    print(f"  Chain Height : {status['blocks']} blocks (Valid: {status['valid']})")
    print(f"  Known Peers  : {len(peers)}")
    print("========================================")

    app.run(host=args.host, port=args.port, debug=False)

if __name__ == "__main__":
    main()
