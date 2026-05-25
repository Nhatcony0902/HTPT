"""Bootstrap tracker — discovery only."""
from __future__ import annotations
import argparse
import json
import socket
import threading
import time
from typing import Dict, Optional

from common import protocol as proto
from common.config import DEFAULT_BOOTSTRAP_PORT, PEER_TTL, TTL_SWEEP_INTERVAL

class PeerRegistry:
    def __init__(self, ttl: float = PEER_TTL):
        self._peers: Dict[str, dict] = {}
        self._lock = threading.Lock()
        self._ttl = ttl
        self._mailbox: Dict[str, list] = {}

    def store_offline_msg(self, target_id: str, msg: dict) -> None:
        with self._lock:
            if target_id not in self._mailbox:
                self._mailbox[target_id] = []
            self._mailbox[target_id].append(msg)

    def get_and_clear_mailbox(self, peer_id: str) -> list:
        with self._lock:
            return self._mailbox.pop(peer_id, [])

    def register(self, peer_id: str, host: str, port: int) -> None:
        with self._lock:
            self._peers[peer_id] = {"host": host, "port": port, "last_seen": time.time()}

    def unregister(self, peer_id: str) -> None:
        with self._lock:
            self._peers.pop(peer_id, None)

    def heartbeat(self, peer_id: str) -> bool:
        with self._lock:
            if peer_id not in self._peers:
                return False
            self._peers[peer_id]["last_seen"] = time.time()
            return True

    def list_alive(self) -> list:
        now = time.time()
        with self._lock:
            return [
                {"peer_id": pid, "host": info["host"], "port": info["port"]}
                for pid, info in self._peers.items()
                if now - info["last_seen"] <= self._ttl
            ]

    def sweep(self) -> None:
        now = time.time()
        with self._lock:
            dead = [p for p, i in self._peers.items() if now - i["last_seen"] > self._ttl]
            for p in dead:
                del self._peers[p]
                print(f"[bootstrap] peer offline (TTL): {p}")


class BootstrapServer:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.registry = PeerRegistry()
        self._running = False
        self._server_sock: Optional[socket.socket] = None

    def start(self) -> None:
        self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_sock.bind((self.host, self.port))
        self._server_sock.listen(64)
        self._running = True
        threading.Thread(target=self._ttl_loop, daemon=True).start()
        print(f"[bootstrap] listening on {self.host}:{self.port}")
        while self._running:
            try:
                client, _ = self._server_sock.accept()
            except OSError:
                break
            threading.Thread(target=self._handle_client, args=(client,), daemon=True).start()

    def stop(self) -> None:
        self._running = False
        if self._server_sock:
            try:
                self._server_sock.close()
            except OSError:
                pass

    def _ttl_loop(self) -> None:
        while self._running:
            time.sleep(TTL_SWEEP_INTERVAL)
            self.registry.sweep()

    def _handle_client(self, sock: socket.socket) -> None:
        peer_id = None
        try:
            while True:
                msg = proto.recv_message(sock)
                mtype = msg.get("type")
                payload = msg.get("payload") or {}
                if mtype == proto.REGISTER:
                    peer_id = msg.get("from")
                    host = payload.get("host", "127.0.0.1")
                    port = int(payload.get("port", 0))
                    self.registry.register(peer_id, host, port)
                    print(f"[bootstrap] registered {peer_id} at {host}:{port}")
                    reply = proto.make_message(
                        proto.PEER_LIST,
                        "bootstrap",
                        payload={
                            "peers": self.registry.list_alive(),
                            "offline_messages": self.registry.get_and_clear_mailbox(peer_id)
                        }
                    )
                    proto.send_message(sock, reply)
                elif mtype == proto.HEARTBEAT:
                    pid = msg.get("from")
                    if pid and self.registry.heartbeat(pid):
                        proto.send_message(sock, proto.make_message(proto.ACK, "bootstrap", msg_id=msg.get("msg_id"), to=pid))
                elif mtype == proto.GET_PEERS:
                    reply = proto.make_message(proto.PEER_LIST, "bootstrap", payload={"peers": self.registry.list_alive()})
                    proto.send_message(sock, reply)
                elif mtype == proto.STORE_OFFLINE:
                    target = payload.get("to")
                    orig_msg = payload.get("message")
                    if target and orig_msg:
                        self.registry.store_offline_msg(target, orig_msg)
                        print(f"[bootstrap] stored offline message for {target}")
                        proto.send_message(sock, proto.make_message(proto.ACK, "bootstrap", msg_id=msg.get("msg_id"), to=msg.get("from")))
                elif mtype == proto.UNREGISTER:
                    peer_id = msg.get("from")
                    if peer_id:
                        self.registry.unregister(peer_id)
                        print(f"[bootstrap] unregistered {peer_id}")
                    break
        except (ConnectionError, OSError, json.JSONDecodeError):
            pass
        finally:
            if peer_id:
                self.registry.unregister(peer_id)
            try:
                sock.close()
            except OSError:
                pass


def main():
    import json
    parser = argparse.ArgumentParser(description="P2P Bootstrap Server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=DEFAULT_BOOTSTRAP_PORT)
    args = parser.parse_args()
    BootstrapServer(args.host, args.port).start()


if __name__ == "__main__":
    main()
