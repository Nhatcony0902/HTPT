"""Quản lý peer đã biết và kết nối đang mở."""
from __future__ import annotations
import threading
from typing import Dict, Optional

from peer.connection import PeerConnection

class PeerRegistry:
    def __init__(self):
        self._known: Dict[str, dict] = {}
        self._connections: Dict[str, PeerConnection] = {}
        self._lock = threading.Lock()

    def update_known(self, peers: list) -> None:
        with self._lock:
            for p in peers:
                pid = p["peer_id"]
                if pid not in self._known:
                    self._known[pid] = {"host": p["host"], "port": p["port"], "online": False}
                else:
                    self._known[pid]["host"] = p["host"]
                    self._known[pid]["port"] = p["port"]

    def set_online(self, peer_id: str, host: str, port: int) -> None:
        with self._lock:
            self._known[peer_id] = {"host": host, "port": port, "online": True}

    def set_offline(self, peer_id: str, conn: PeerConnection) -> None:
        with self._lock:
            if self._connections.get(peer_id) is conn:
                if peer_id in self._known:
                    self._known[peer_id]["online"] = False
                self._connections.pop(peer_id, None)

    def add_connection(self, peer_id: str, conn: PeerConnection) -> None:
        with self._lock:
            old = self._connections.get(peer_id)
            if old and old is not conn:
                try:
                    old.close()
                except Exception:
                    pass
            self._connections[peer_id] = conn
            if peer_id in self._known:
                self._known[peer_id]["online"] = True

    def get_connection(self, peer_id: str) -> Optional[PeerConnection]:
        with self._lock:
            return self._connections.get(peer_id)

    def get_address(self, peer_id: str) -> Optional[tuple]:
        with self._lock:
            info = self._known.get(peer_id)
            if info:
                return (info["host"], info["port"])
            return None

    def list_peers(self) -> list:
        with self._lock:
            return [
                {"peer_id": pid, **info}
                for pid, info in sorted(self._known.items())
            ]

    def all_peer_ids(self) -> list:
        with self._lock:
            return list(self._known.keys())
