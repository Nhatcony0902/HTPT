"""CLI cho P2P chat peer."""
from __future__ import annotations
import argparse
import sys
import threading

from common.config import DEFAULT_BOOTSTRAP_HOST, DEFAULT_BOOTSTRAP_PORT, DEFAULT_BIND_HOST
from peer.node import PeerNode

HELP = """
Commands:
  /peers              - list peers
  /msg <id> <text>    - direct message
  /broadcast <text>   - send message to all online peers
  /sendfile <id> <fp> - send direct file to a peer
  /group create <name> <id> [id...]  - create group
  /groups             - list groups
  /group msg <gid> <text>  - group message
  /help               - this help
  /quit               - leave network
"""

def run_cli(node: PeerNode) -> None:
    print(HELP.strip())
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            line = "/quit"
        if not line:
            continue
        if line in ("/quit", "/exit"):
            node.stop()
            break
        if line == "/help":
            print(HELP.strip())
            continue
        if line == "/peers":
            print(node.list_peers_display())
            continue
        if line == "/groups":
            print(node.list_groups_display())
            continue
        if line.startswith("/msg "):
            parts = line.split(maxsplit=2)
            if len(parts) < 3:
                print("Usage: /msg <peer_id> <text>")
                continue
            node.send_direct(parts[1], parts[2])
            continue
        if line.startswith("/broadcast "):
            parts = line.split(maxsplit=1)
            if len(parts) < 2:
                print("Usage: /broadcast <text>")
                continue
            node.send_broadcast(parts[1])
            continue
        if line.startswith("/sendfile "):
            parts = line.split(maxsplit=2)
            if len(parts) < 3:
                print("Usage: /sendfile <peer_id> <filepath>")
                continue
            node.send_file(parts[1], parts[2])
            continue
        if line.startswith("/group create "):
            parts = line.split()
            if len(parts) < 4:
                print("Usage: /group create <name> <peer_id> [peer_id...]")
                continue
            name, members = parts[2], parts[3:]
            node.create_group(name, members)
            continue
        if line.startswith("/group msg "):
            parts = line.split(maxsplit=3)
            if len(parts) < 4:
                print("Usage: /group msg <group_id> <text>")
                continue
            node.send_group(parts[2], parts[3])
            continue
        print("Unknown command. Type /help")

def main():
    parser = argparse.ArgumentParser(description="P2P Chat Peer CLI")
    parser.add_argument("--id", required=True, help="Peer ID (unique)")
    parser.add_argument("--port", type=int, required=True, help="Listen port")
    parser.add_argument("--host", default=DEFAULT_BIND_HOST, help="Bind address")
    parser.add_argument("--advertise-host", default="127.0.0.1", help="Address sent to bootstrap/peers")
    parser.add_argument("--bootstrap", default=f"{DEFAULT_BOOTSTRAP_HOST}:{DEFAULT_BOOTSTRAP_PORT}", help="host:port")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    if ":" in args.bootstrap:
        bh, bp = args.bootstrap.rsplit(":", 1)
        bootstrap_port = int(bp)
    else:
        bh, bootstrap_port = args.bootstrap, DEFAULT_BOOTSTRAP_PORT

    node = PeerNode(
        peer_id=args.id,
        host=args.host,
        port=args.port,
        bootstrap_host=bh,
        bootstrap_port=bootstrap_port,
        advertise_host=args.advertise_host,
        verbose=args.verbose,
    )

    def printer(text: str):
        print(text, flush=True)

    node.set_chat_handler(printer)
    node.start()

    t = threading.Thread(target=run_cli, args=(node,), daemon=False)
    t.start()
    t.join()
    sys.exit(0)

if __name__ == "__main__":
    main()
