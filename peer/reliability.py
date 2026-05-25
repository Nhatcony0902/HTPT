"""ACK, retry, deduplication."""
from __future__ import annotations
import threading
import time
from collections import deque
from typing import Callable, Deque, Dict, Optional

from common import protocol as proto
from common.config import ACK_TIMEOUT, MAX_RETRIES, SEEN_MSG_CACHE_SIZE

class ReliabilityManager:
    def __init__(self, local_id: str, on_delivery_failed: Callable[[str, str], None]):
        self.local_id = local_id
        self._on_failed = on_delivery_failed
        self._pending: Dict[str, dict] = {}
        self._seen: Deque[str] = deque(maxlen=SEEN_MSG_CACHE_SIZE)
        self._seen_set: set = set()
        self._lock = threading.Lock()

    def already_seen(self, msg_id: str) -> bool:
        return msg_id in self._seen_set

    def mark_seen(self, msg_id: str) -> None:
        if msg_id in self._seen_set:
            return
        self._seen.append(msg_id)
        self._seen_set.add(msg_id)
        while len(self._seen_set) > SEEN_MSG_CACHE_SIZE and self._seen:
            old = self._seen.popleft()
            self._seen_set.discard(old)

    def send_reliable(self, conn, msg: dict, target_id: str) -> None:
        msg_id = msg["msg_id"]

        def attempt(retry_count: int) -> None:
            try:
                conn.send(msg)
            except (ConnectionError, OSError):
                self._fail(msg_id, target_id, "connection error")
                return
            timer = threading.Timer(ACK_TIMEOUT, lambda: self._on_timeout(msg_id, target_id, msg, conn, retry_count))
            with self._lock:
                self._pending[msg_id] = {"timer": timer, "target": target_id, "msg": msg, "conn": conn, "retry": retry_count}
            timer.start()

        attempt(0)

    def handle_ack(self, msg: dict) -> None:
        msg_id = msg.get("payload", {}).get("ack_for") or msg.get("msg_id")
        with self._lock:
            entry = self._pending.pop(msg_id, None)
        if entry:
            entry["timer"].cancel()

    def _on_timeout(self, msg_id: str, target_id: str, msg: dict, conn, retry_count: int) -> None:
        with self._lock:
            entry = self._pending.get(msg_id)
            if not entry:
                return
            self._pending.pop(msg_id, None)
        if retry_count + 1 >= MAX_RETRIES:
            self._fail(msg_id, target_id, "no ACK after retries")
            return

        def retry():
            self.send_reliable(conn, msg, target_id)

        threading.Thread(target=lambda: self._retry_send(conn, msg, target_id, retry_count + 1), daemon=True).start()

    def _retry_send(self, conn, msg: dict, target_id: str, retry_count: int) -> None:
        msg_id = msg["msg_id"]
        try:
            conn.send(msg)
        except (ConnectionError, OSError):
            self._fail(msg_id, target_id, "connection error on retry")
            return
        timer = threading.Timer(ACK_TIMEOUT, lambda: self._on_timeout(msg_id, target_id, msg, conn, retry_count))
        with self._lock:
            self._pending[msg_id] = {"timer": timer, "target": target_id, "msg": msg, "conn": conn, "retry": retry_count}
        timer.start()

    def _fail(self, msg_id: str, target_id: str, reason: str) -> None:
        with self._lock:
            entry = self._pending.pop(msg_id, None)
            if entry:
                entry["timer"].cancel()
        self._on_failed(target_id, reason)

    def make_ack(self, original: dict) -> dict:
        return proto.make_message(
            proto.ACK,
            self.local_id,
            to=original.get("from"),
            msg_id=proto.new_msg_id(),
            payload={"ack_for": original.get("msg_id")},
        )
