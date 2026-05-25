"""Một kết nối TCP tới peer khác."""
from __future__ import annotations
import socket
import threading
from typing import Callable, Optional

from common import protocol as proto

MessageHandler = Callable[[dict, "PeerConnection"], None]

class PeerConnection:
    def __init__(self, sock: socket.socket, local_id: str, on_message: MessageHandler, on_close: Callable[["PeerConnection"], None]):
        self.sock = sock
        self.local_id = local_id
        self.remote_id: Optional[str] = None
        self._on_message = on_message
        self._on_close = on_close
        self._send_lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.is_incoming = False

    def start(self) -> None:
        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def send(self, msg: dict) -> None:
        with self._send_lock:
            proto.send_message(self.sock, msg)

    def close(self) -> None:
        self._running = False
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass
        self._on_close(self)

    def _read_loop(self) -> None:
        try:
            while self._running:
                msg = proto.recv_message(self.sock)
                if msg is None:
                    break
                self._on_message(msg, self)
        except Exception as e:
            import traceback
            import sys
            print(f"[error] Exception in read loop of {self.remote_id or 'unknown'}: {e}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
        finally:
            if self._running:
                self.close()
