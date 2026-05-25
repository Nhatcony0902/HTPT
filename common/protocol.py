"""Giao thức: framing length-prefix + JSON."""
from __future__ import annotations
import json
import socket
import struct
import time
import uuid
from typing import Any, Dict, Optional

REGISTER = "REGISTER"
UNREGISTER = "UNREGISTER"
HEARTBEAT = "HEARTBEAT"
GET_PEERS = "GET_PEERS"
PEER_LIST = "PEER_LIST"
HANDSHAKE = "HANDSHAKE"
DIRECT_MSG = "DIRECT_MSG"
GROUP_MSG = "GROUP_MSG"
GROUP_INVITE = "GROUP_INVITE"
GROUP_ACK = "GROUP_ACK"
ACK = "ACK"
ERROR = "ERROR"
BROADCAST_MSG = "BROADCAST_MSG"
FILE_TRANSFER = "FILE_TRANSFER"
STORE_OFFLINE = "STORE_OFFLINE"

def new_msg_id() -> str:
    return str(uuid.uuid4())

def make_message(msg_type, sender, *, to=None, msg_id=None, payload=None):
    return {
        "type": msg_type,
        "msg_id": msg_id or new_msg_id(),
        "from": sender,
        "to": to,
        "payload": payload or {},
        "timestamp": time.time(),
    }

def encode_message(msg):
    body = json.dumps(msg, ensure_ascii=False).encode("utf-8")
    return struct.pack(">I", len(body)) + body

def read_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Socket closed")
        buf.extend(chunk)
    return bytes(buf)

def recv_message(sock):
    length = struct.unpack(">I", read_exact(sock, 4))[0]
    if length > 10 * 1024 * 1024:
        raise ValueError("Message too large")
    return json.loads(read_exact(sock, length).decode("utf-8"))

def send_message(sock, msg):
    sock.sendall(encode_message(msg))

def rc4_crypt(data: bytes, key: bytes) -> bytes:
    S = list(range(256))
    j = 0
    out = bytearray()
    for i in range(256):
        j = (j + S[i] + key[i % len(key)]) % 256
        S[i], S[j] = S[j], S[i]
    i = j = 0
    for char in data:
        i = (i + 1) % 256
        j = (j + S[i]) % 256
        S[i], S[j] = S[j], S[i]
        out.append(char ^ S[(S[i] + S[j]) % 256])
    return bytes(out)

def encrypt_text(text: str, key: str = "nexus_secure_key") -> str:
    import base64
    encrypted_bytes = rc4_crypt(text.encode('utf-8'), key.encode('utf-8'))
    return base64.b64encode(encrypted_bytes).decode('utf-8')

def decrypt_text(encrypted_b64: str, key: str = "nexus_secure_key") -> str:
    import base64
    try:
        encrypted_bytes = base64.b64decode(encrypted_b64)
        return rc4_crypt(encrypted_bytes, key.encode('utf-8')).decode('utf-8')
    except Exception:
        return "[Decryption Error]"

