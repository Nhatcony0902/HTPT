# P2P Chat — Hướng dẫn cho AI & maintainer

Đọc file này **trước** khi thêm file hoặc đổi giao thức. Hướng dẫn chạy demo: [README.md](README.md).

## Mục tiêu

Hệ thống chat P2P cho đồ án: mỗi peer vừa client vừa server TCP; **bootstrap chỉ discovery** (REGISTER, HEARTBEAT, GET_PEERS), **không relay** tin chat.

## Stack

- Python 3.10+
- Chỉ thư viện chuẩn: `socket`, `threading`, `json`, `uuid`, `argparse`, `time`
- Chạy trên Windows (localhost) hoặc LAN (`--host 0.0.0.0`)

## Cấu trúc thư mục

| Đường dẫn | Trách nhiệm | Được sửa khi |
|-----------|-------------|--------------|
| `common/protocol.py` | Message types, framing JSON | Thêm/đổi giao thức (cập nhật bootstrap + peer) |
| `common/config.py` | Timeout, port mặc định | Điều chỉnh hằng số mạng |
| `bootstrap/server.py` | Tracker, registry, TTL | Discovery, heartbeat bootstrap |
| `peer/node.py` | Điều phối peer | Luồng join, discovery, dispatch |
| `peer/listener.py` | Accept TCP | Incoming connections |
| `peer/connection.py` | 1 socket, send/recv | Handshake, thread đọc |
| `peer/registry.py` | Danh sách peer online | Trạng thái kết nối |
| `peer/reliability.py` | ACK, retry, dedup | Tin cậy 3.6 |
| `peer/groups.py` | Nhóm, fan-out | Chat nhóm 3.3 |
| `cli/main.py` | Lệnh `/...` | UI tương tác (không mở socket) |

**Không làm:** `cli/` mở socket trực tiếp; bootstrap xử lý `DIRECT_MSG` / `GROUP_MSG`.

## Quy ước code

- File/hàm: `snake_case`
- Message type: hằng `UPPER_SNAKE` trong `common/protocol.py` (`MessageType` hoặc module-level constants)
- Framing: **4 byte big-endian length** + UTF-8 JSON — không đổi một phía
- Thread: 1 thread đọc / connection; `threading.Lock` khi `send`; không block vòng `accept`
- Log: prefix `[peer_id]` hoặc `[bootstrap]`; dùng `--verbose` nếu cần log chi tiết

## Giao thức (tóm tắt)

Envelope: `type`, `msg_id`, `from`, `to`, `payload`, `timestamp`.

Bootstrap: `REGISTER`, `UNREGISTER`, `HEARTBEAT`, `GET_PEERS`, `PEER_LIST`.

P2P: `HANDSHAKE`, `DIRECT_MSG`, `GROUP_MSG`, `GROUP_INVITE`, `GROUP_ACK`, `ACK`.

## Mở rộng

- Tính năng nâng cao (mã hóa, store-and-forward, file): `peer/advanced/` hoặc module riêng
- Không thêm dependency ngoài trừ khi README cập nhật rõ

## Checklist khi sửa

- [ ] Đổi `protocol.py` → test 3 peer + bootstrap
- [ ] Đổi registry/discovery → test join + `/quit` + peer mới vào sau
- [ ] Đổi reliability → test `/msg` khi peer tắt (báo lỗi sau retry)

## Luật cho AI

1. Đọc `agent.md` trước khi code.
2. Một nguồn sự thật protocol: `common/protocol.py`.
3. `cli/` chỉ gọi API `PeerNode`.
4. Sửa tối thiểu, đúng module.
5. Comment chỉ cho logic phân tán không hiển nhiên.
