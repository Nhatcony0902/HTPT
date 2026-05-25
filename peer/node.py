"""Peer node — điều phối discovery, chat, nhóm."""
from __future__ import annotations
import json
import socket
import threading
import time
from typing import Callable, Optional

from common import protocol as proto
from common.config import (
    ACK_TIMEOUT,
    DEFAULT_BIND_HOST,
    HEARTBEAT_INTERVAL,
    PEER_POLL_INTERVAL,
)
from peer.connection import PeerConnection
from peer.groups import GroupManager
from peer.listener import PeerListener
from peer.registry import PeerRegistry
from peer.reliability import ReliabilityManager

class PeerNode:
    def __init__(
        self,
        peer_id: str,
        host: str,
        port: int,
        bootstrap_host: str,
        bootstrap_port: int,
        advertise_host: str,
        verbose: bool = False,
    ):
        self.peer_id = peer_id
        self.host = host
        self.port = port
        self.bootstrap_host = bootstrap_host
        self.bootstrap_port = bootstrap_port
        self.advertise_host = advertise_host
        self.verbose = verbose

        self.registry = PeerRegistry()
        self.groups = GroupManager(peer_id)
        self._bootstrap_sock: Optional[socket.socket] = None
        self._bootstrap_lock = threading.Lock()
        self._listener: Optional[PeerListener] = None
        self._running = False
        self._connect_lock = threading.Lock()
        self._on_chat: Optional[Callable[[str], None]] = None
        self.message_log: list = []

        self.reliability = ReliabilityManager(peer_id, self._on_delivery_failed)

    def _log_message(self, mtype: str, sender: str, receiver: str, text: str, extra: dict = None) -> None:
        self.message_log.append({
            "type": mtype,
            "from": sender,
            "to": receiver,
            "text": text,
            "timestamp": time.time(),
            "extra": extra or {}
        })

    def set_chat_handler(self, handler: Callable[[str], None]) -> None:
        self._on_chat = handler

    def _log(self, text: str) -> None:
        if self.verbose:
            print(f"[{self.peer_id}] {text}")

    def _out(self, text: str) -> None:
        if self._on_chat:
            self._on_chat(text)
        else:
            try:
                print(text)
            except UnicodeEncodeError:
                try:
                    import sys
                    enc = sys.stdout.encoding or "utf-8"
                    print(text.encode(enc, errors="replace").decode(enc))
                except Exception:
                    pass

    def start(self) -> None:
        self._running = True
        self._listener = PeerListener(
            self.host, self.port, self.peer_id, self._on_peer_message, self._on_peer_close
        )
        self._listener.start()
        self._register_bootstrap()
        threading.Thread(target=self._heartbeat_loop, daemon=True).start()
        threading.Thread(target=self._poll_peers_loop, daemon=True).start()
        self._out(f"[system] Peer {self.peer_id} online on port {self.port}")
        
        # Khởi chạy Web GUI Server
        try:
            from peer.web_server import start_web_server
            start_web_server(self)
        except Exception as e:
            self._out(f"[system] Không thể khởi chạy Web GUI Server: {e}")

    def stop(self) -> None:
        self._running = False
        try:
            if self._bootstrap_sock:
                msg = proto.make_message(proto.UNREGISTER, self.peer_id)
                with self._bootstrap_lock:
                    proto.send_message(self._bootstrap_sock, msg)
        except (ConnectionError, OSError):
            pass
        if self._listener:
            self._listener.stop()
        for pid in list(self.registry.all_peer_ids()):
            conn = self.registry.get_connection(pid)
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass
        if self._bootstrap_sock:
            try:
                self._bootstrap_sock.close()
            except OSError:
                pass
        self._out("[system] Disconnected.")

    def _register_bootstrap(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((self.bootstrap_host, self.bootstrap_port))
        self._bootstrap_sock = sock
        reg = proto.make_message(
            proto.REGISTER,
            self.peer_id,
            payload={"host": self.advertise_host, "port": self.port},
        )
        proto.send_message(sock, reg)
        reply = proto.recv_message(sock)
        if reply.get("type") == proto.PEER_LIST:
            peers = reply.get("payload", {}).get("peers", [])
            self.registry.update_known(peers)
            self._connect_all_peers()
            
            # Xử lý offline messages nhận được từ Bootstrap Server
            offline = reply.get("payload", {}).get("offline_messages", [])
            if offline:
                self._out(f"[system] Bạn có {len(offline)} tin nhắn offline:")
                for m in offline:
                    sender = m.get("from", "?")
                    text = self._get_text(m)
                    mtype = m.get("type")
                    if mtype == proto.DIRECT_MSG:
                         self._out(f"[offline direct] [{sender}] {text}")
                         self._log_message("direct", sender, self.peer_id, text + " (offline)")
                    elif mtype == proto.GROUP_MSG:
                         gname = m.get("payload", {}).get("group_name", "?")
                         gid = m.get("payload", {}).get("group_id", "")
                         self._out(f"[offline group:{gname}] {sender}: {text}")
                         self._log_message("group", sender, gid, text + " (offline)", {"group_name": gname})
                    elif mtype == proto.BROADCAST_MSG:
                         self._out(f"[offline broadcast] {sender}: {text}")
                         self._log_message("broadcast", sender, "all", text + " (offline)")

    def _heartbeat_loop(self) -> None:
        while self._running:
            time.sleep(HEARTBEAT_INTERVAL)
            try:
                if self._bootstrap_sock:
                    hb = proto.make_message(proto.HEARTBEAT, self.peer_id)
                    with self._bootstrap_lock:
                        proto.send_message(self._bootstrap_sock, hb)
                        proto.recv_message(self._bootstrap_sock)  # Discard the ACK
            except (ConnectionError, OSError):
                self._out("[system] Lost bootstrap connection.")

    def _poll_peers_loop(self) -> None:
        while self._running:
            time.sleep(PEER_POLL_INTERVAL)
            try:
                if not self._bootstrap_sock:
                    continue
                req = proto.make_message(proto.GET_PEERS, self.peer_id)
                with self._bootstrap_lock:
                    proto.send_message(self._bootstrap_sock, req)
                    reply = proto.recv_message(self._bootstrap_sock)
                if reply.get("type") == proto.PEER_LIST:
                    peers = reply.get("payload", {}).get("peers", [])
                    self.registry.update_known(peers)
                    self._connect_all_peers()
            except (ConnectionError, OSError):
                pass

    def _connect_all_peers(self) -> None:
        for info in self.registry.list_peers():
            pid = info["peer_id"]
            if pid == self.peer_id:
                continue
            if self.registry.get_connection(pid):
                continue
            with self._connect_lock:
                if self.registry.get_connection(pid):
                    continue
                self._connect_peer(pid, info["host"], info["port"])

    def _connect_peer(self, peer_id: str, host: str, port: int) -> None:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((host, port))
            sock.settimeout(None)
            conn = PeerConnection(sock, self.peer_id, self._on_peer_message, self._on_peer_close)
            conn.remote_id = peer_id
            self.registry.add_connection(peer_id, conn)
            hs = proto.make_message(proto.HANDSHAKE, self.peer_id, to=peer_id, payload={"host": self.advertise_host, "port": self.port})
            conn.send(hs)
            conn.start()
            self._log(f"connected to {peer_id}")
        except (ConnectionError, OSError, socket.timeout) as e:
            self._log(f"connect failed {peer_id}: {e}")

    def _on_peer_close(self, conn: PeerConnection) -> None:
        if conn.remote_id:
            self.registry.set_offline(conn.remote_id, conn)
            if not self.registry.get_connection(conn.remote_id):
                self._out(f"[system] {conn.remote_id} went offline")

    def _get_text(self, msg: dict) -> str:
        text = msg.get("payload", {}).get("text", "")
        if text.startswith("[E2EE] "):
            dec = proto.decrypt_text(text[7:])
            return dec + " 🔒"
        return text

    def _on_peer_message(self, msg: dict, conn: PeerConnection) -> None:
        mtype = msg.get("type")
        sender = msg.get("from", "?")
        msg_id = msg.get("msg_id", "")
        self._log(f"Received message: type={mtype}, from={sender}, msg_id={msg_id}")

        if mtype == proto.HANDSHAKE:
            conn.remote_id = sender
            payload = msg.get("payload") or {}
            host = payload.get("host", "127.0.0.1")
            port = int(payload.get("port", 0))
            is_reply = payload.get("is_reply", False)

            # Symmetric Connection Collision Resolution
            existing = self.registry.get_connection(sender)
            if existing and existing is not conn:
                if self.peer_id < sender:
                    if conn.is_incoming:
                        conn.close()
                        return
                else:
                    if not conn.is_incoming:
                        conn.close()
                        return

            self.registry.set_online(sender, host, port)
            self.registry.add_connection(sender, conn)
            if not is_reply:
                ack = proto.make_message(
                    proto.HANDSHAKE,
                    self.peer_id,
                    to=sender,
                    payload={"host": self.advertise_host, "port": self.port, "is_reply": True},
                )
                conn.send(ack)
            self._out(f"[system] {sender} is online")
            return

        if mtype == proto.ACK:
            self.reliability.handle_ack(msg)
            return

        if msg_id and self.reliability.already_seen(msg_id):
            if mtype in (proto.DIRECT_MSG, proto.GROUP_MSG, proto.BROADCAST_MSG, proto.FILE_TRANSFER):
                conn.send(self.reliability.make_ack(msg))
            return

        if mtype == proto.DIRECT_MSG:
            text = self._get_text(msg)
            self.reliability.mark_seen(msg_id)
            conn.send(self.reliability.make_ack(msg))
            self._out(f"[{sender}] {text}")
            self._log_message("direct", sender, self.peer_id, text)
            return

        if mtype == proto.GROUP_MSG:
            text = self._get_text(msg)
            gname = msg.get("payload", {}).get("group_name", "?")
            gid = msg.get("payload", {}).get("group_id", "")
            self.reliability.mark_seen(msg_id)
            conn.send(self.reliability.make_ack(msg))
            self._out(f"[group:{gname}] {sender}: {text}")
            self._log_message("group", sender, gid, text, {"group_name": gname})
            return

        if mtype == proto.BROADCAST_MSG:
            text = self._get_text(msg)
            self.reliability.mark_seen(msg_id)
            conn.send(self.reliability.make_ack(msg))
            self._out(f"[broadcast] {sender}: {text}")
            self._log_message("broadcast", sender, "all", text)
            return

        if mtype == proto.FILE_TRANSFER:
            import os
            import base64
            payload = msg.get("payload") or {}
            filename = payload.get("filename", "received_file")
            data = payload.get("data", "")
            self.reliability.mark_seen(msg_id)
            conn.send(self.reliability.make_ack(msg))
            try:
                os.makedirs("downloads", exist_ok=True)
                filepath = os.path.join("downloads", filename)
                with open(filepath, "wb") as f:
                    f.write(base64.b64decode(data))
                self._out(f"[system] Received file: {filename} from {sender} -> Saved in downloads/")
            except Exception as e:
                self._out(f"[error] Failed to save received file {filename}: {e}")
            return

        if mtype == proto.GROUP_INVITE:
            gid = msg.get("payload", {}).get("group_id")
            name = msg.get("payload", {}).get("name", gid)
            members = msg.get("payload", {}).get("members", [])
            if gid:
                self.groups.add_group(gid, name, members)
                ack = proto.make_message(proto.GROUP_ACK, self.peer_id, to=sender, payload={"group_id": gid})
                conn.send(ack)
                self._out(f"[system] Joined group {name} ({gid})")
            return

        if mtype == proto.GROUP_ACK:
            gid = msg.get("payload", {}).get("group_id")
            self._out(f"[system] {sender} joined group {gid}")
            return

    def _on_delivery_failed(self, target_id: str, reason: str) -> None:
        self._out(f"[error] Message to {target_id} failed: {reason}")

    def _get_or_connect(self, peer_id: str) -> Optional[PeerConnection]:
        conn = self.registry.get_connection(peer_id)
        if conn:
            return conn
        addr = self.registry.get_address(peer_id)
        if not addr:
            return None
        self._connect_peer(peer_id, addr[0], addr[1])
        return self.registry.get_connection(peer_id)

    def send_direct(self, target_id: str, text: str) -> bool:
        conn = self._get_or_connect(target_id)
        enc_text = proto.encrypt_text(text)
        payload_text = f"[E2EE] {enc_text}"
        if not conn:
            self._out(f"[system] Peer {target_id} offline. Đang gửi tin nhắn tạm thời lên Bootstrap Mailbox...")
            msg = proto.make_message(proto.DIRECT_MSG, self.peer_id, to=target_id, payload={"text": payload_text})
            self._send_to_bootstrap_mailbox(target_id, msg)
            self._log_message("direct", self.peer_id, target_id, text + " (gửi offline)")
            return False
        msg = proto.make_message(proto.DIRECT_MSG, self.peer_id, to=target_id, payload={"text": payload_text})
        self.reliability.send_reliable(conn, msg, target_id)
        self._log_message("direct", self.peer_id, target_id, text)
        return True

    def _send_to_bootstrap_mailbox(self, target_id: str, message: dict) -> None:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((self.bootstrap_host, self.bootstrap_port))
            store_msg = proto.make_message(
                proto.STORE_OFFLINE,
                self.peer_id,
                payload={"to": target_id, "message": message}
            )
            proto.send_message(sock, store_msg)
            proto.recv_message(sock)
            sock.close()
            self._out(f"[system] Đã lưu tin nhắn offline cho {target_id} thành công.")
        except Exception as e:
            self._out(f"[error] Không thể lưu tin nhắn offline lên Bootstrap Server: {e}")

    def send_broadcast(self, text: str) -> bool:
        sent = False
        enc_text = proto.encrypt_text(text)
        payload_text = f"[E2EE] {enc_text}"
        msg = proto.make_message(
            proto.BROADCAST_MSG,
            self.peer_id,
            payload={"text": payload_text},
        )
        for p in self.registry.list_peers():
            pid = p["peer_id"]
            if pid == self.peer_id:
                continue
            conn = self._get_or_connect(pid)
            if conn:
                m = dict(msg)
                m["to"] = pid
                m["msg_id"] = proto.new_msg_id()
                self.reliability.send_reliable(conn, m, pid)
                sent = True
        if not sent:
            self._out("[error] No online peers reachable for broadcast")
        else:
            self._out(f"[broadcast] Sent to all online peers")
            self._log_message("broadcast", self.peer_id, "all", text)
        return sent

    def send_file(self, target_id: str, filepath: str) -> bool:
        import os
        import base64
        if not os.path.exists(filepath):
            self._out(f"[error] File does not exist: {filepath}")
            return False
        try:
            filename = os.path.basename(filepath)
            with open(filepath, "rb") as f:
                data = base64.b64encode(f.read()).decode("utf-8")
        except Exception as e:
            self._out(f"[error] Failed to read file: {e}")
            return False
        conn = self._get_or_connect(target_id)
        if not conn:
            self._out(f"[error] Cannot reach peer {target_id}")
            return False
        msg = proto.make_message(
            proto.FILE_TRANSFER,
            self.peer_id,
            to=target_id,
            payload={"filename": filename, "data": data},
        )
        self._out(f"[system] Sending file {filename} to {target_id}...")
        self.reliability.send_reliable(conn, msg, target_id)
        self._log_message("file", self.peer_id, target_id, f"Sent file: {filename}", {"filename": filename})
        return True

    def send_file_data(self, target_id: str, filename: str, b64_data: str) -> bool:
        conn = self._get_or_connect(target_id)
        if not conn:
            self._out(f"[error] Cannot reach peer {target_id} to send file")
            return False
        msg = proto.make_message(
            proto.FILE_TRANSFER,
            self.peer_id,
            to=target_id,
            payload={"filename": filename, "data": b64_data},
        )
        self._out(f"[system] Sending file {filename} to {target_id}...")
        self.reliability.send_reliable(conn, msg, target_id)
        self._log_message("file", self.peer_id, target_id, f"Sent file: {filename}", {"filename": filename})
        return True

    def create_group(self, name: str, member_ids: list) -> Optional[str]:
        gid = self.groups.create_group(name, member_ids)
        members = list(self.groups.get_group(gid)["members"])
        invite = proto.make_message(
            proto.GROUP_INVITE,
            self.peer_id,
            payload={"group_id": gid, "name": name, "members": members},
        )
        for mid in member_ids:
            if mid == self.peer_id:
                continue
            conn = self._get_or_connect(mid)
            if conn:
                invite["to"] = mid
                conn.send(invite)
        self._out(f"[system] Created group {name} ({gid})")
        return gid

    def send_group(self, group_id: str, text: str) -> bool:
        g = self.groups.get_group(group_id)
        if not g:
            self._out(f"[error] Unknown group {group_id}")
            return False
        enc_text = proto.encrypt_text(text)
        payload_text = f"[E2EE] {enc_text}"
        msg = proto.make_message(
            proto.GROUP_MSG,
            self.peer_id,
            payload={"text": payload_text, "group_id": group_id, "group_name": g["name"]},
        )
        sent = False
        for mid in self.groups.members_except_self(group_id):
            conn = self._get_or_connect(mid)
            if conn:
                m = dict(msg)
                m["to"] = mid
                m["msg_id"] = proto.new_msg_id()
                self.reliability.send_reliable(conn, m, mid)
                sent = True
            else:
                self._out(f"[system] Thành viên {mid} offline. Đang gửi tin nhắn nhóm tạm thời lên Bootstrap Mailbox...")
                m = dict(msg)
                m["to"] = mid
                m["msg_id"] = proto.new_msg_id()
                self._send_to_bootstrap_mailbox(mid, m)
                sent = True
        self._log_message("group", self.peer_id, group_id, text, {"group_name": g["name"]})
        return sent

    def list_peers_display(self) -> str:
        lines = ["Peers:"]
        for p in self.registry.list_peers():
            if p["peer_id"] == self.peer_id:
                continue
            status = "online" if p.get("online") else "offline"
            lines.append(f"  {p['peer_id']}  {p['host']}:{p['port']}  [{status}]")
        return "\n".join(lines) if len(lines) > 1 else "Peers: (none)"

    def list_groups_display(self) -> str:
        groups = self.groups.list_groups()
        if not groups:
            return "Groups: (none)"
        lines = ["Groups:"]
        for g in groups:
            lines.append(f"  {g['group_id']}  {g['name']}  members={','.join(g['members'])}")
        return "\n".join(lines)
