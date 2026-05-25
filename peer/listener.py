"""TCP listener — accept incoming peer connections."""
from __future__ import annotations
import socket
import threading
from typing import Callable

from peer.connection import PeerConnection, MessageHandler

class PeerListener:
    def __init__(self, host: str, port: int, local_id: str, on_message: MessageHandler, on_close: Callable[[PeerConnection], None]):
        self.host = host
        self.port = port
        self.local_id = local_id
        self._on_message = on_message
        self._on_close = on_close
        self._sock: socket.socket | None = None
        self._running = False

    def start(self) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(64)
        self._running = True
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def stop(self) -> None:
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass

    def _accept_loop(self) -> None:
        while self._running and self._sock:
            try:
                client, _ = self._sock.accept()
                conn = PeerConnection(client, self.local_id, self._on_message, self._on_close)
                conn.is_incoming = True
                conn.start()
            except OSError:
                break
