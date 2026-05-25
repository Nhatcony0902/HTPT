# 🚀 P2P Nexus Chat System — Đồ Án Mạng Máy Tính

Hệ thống Chat ngang hàng (Peer-to-Peer - P2P) thế hệ mới được xây dựng hoàn toàn bằng **Python (Standard Library)**. Hệ thống sở hữu kiến trúc mạng P2P lai (Hybrid P2P), tích hợp cơ chế bảo mật mã hóa đầu cuối (E2EE), tính năng tin nhắn ngoại tuyến (Offline Mailbox) và sở hữu đồng thời cả giao diện dòng lệnh (**CLI**) truyền thống cùng giao diện đồ họa Web (**Web GUI**) hiện đại theo phong cách *Glassmorphism*.

Dự án được tối ưu hóa cấu trúc để dễ dàng triển khai, chạy trực tiếp trên môi trường máy cục bộ hoặc mạng LAN mà **không cần cài đặt bất kỳ thư viện bên thứ ba nào**.

---

## 🌟 Các Tính Năng Nổi Bật

### 1. 📂 Trải Nghiệm Người Dùng (Dual Interface)
- **Web GUI Glassmorphism (Premium)**: Giao diện web mượt mà, hỗ trợ tự động mở trình duyệt (`webbrowser`), hiển thị danh sách peer trực quan, tạo nhóm bằng hộp thoại, tải file/gửi file chỉ bằng thao tác kéo thả (**Drag & Drop**).
- **CLI Cổ Điển**: Giao diện dòng lệnh trực quan với hệ thống lệnh dạng `/command` tương tự Discord/IRC (ví dụ: `/msg`, `/group`, `/sendfile`, `/broadcast`, ...).

### 2. 🛡️ Bảo Mật & Mã Hóa Đầu Cuối (E2EE - End-to-End Encryption)
- Toàn bộ nội dung tin nhắn 1-1, tin nhắn nhóm và tin nhắn quảng bá được mã hóa tự động bằng thuật toán **RC4** đối xứng với khóa bảo mật riêng biệt trước khi truyền đi qua socket và tự động giải mã tại phía peer nhận.
- Đảm bảo tính riêng tư tuyệt đối; tin nhắn đi qua đường truyền Internet luôn ở dạng mã hóa Base64 an toàn. Tin nhắn bảo mật sẽ hiển thị ký hiệu ổ khóa 🔒 trên giao diện.

### 3. ✉️ Cơ Chế Tin Nhắn Ngoại Tuyến (Offline Mailbox)
- Điểm đột phá của đồ án: Khi bạn gửi tin nhắn trực tiếp hoặc tin nhắn nhóm tới một Peer đang offline, hệ thống không báo lỗi mà tự động chuyển tiếp tin nhắn đã mã hóa đó lên lưu trữ tạm thời tại **Bootstrap Mailbox** (nằm trên Tracker Server).
- Ngay khi Peer đích online trở lại và đăng ký với hệ thống, tin nhắn offline sẽ lập tức được tự động tải về, giải mã và hiển thị lên màn hình.

### 4. 📁 Truyền Tải File Trực Tiếp (P2P File Transfer)
- Hỗ trợ gửi tập tin dung lượng lớn trực tiếp giữa các Peer với nhau mà không qua server trung gian.
- Dữ liệu file được mã hóa Base64 truyền tải an toàn, tự động lưu vào thư mục `downloads/` của Peer nhận.

### 5. 👥 Trò Chuyện Nhóm (Group Chat) & Quảng Bá (Broadcast)
- **Chat Nhóm**: Tạo phòng chat nhóm với danh sách thành viên tùy ý. Tin nhắn được phân phát bằng cơ chế *fan-out* trực tiếp đến các thành viên đang online và gửi qua mailbox nếu có thành viên offline.
- **Broadcast**: Quảng bá tin nhắn tới toàn bộ các nút mạng đang kết nối cùng thời điểm.

---

## 📐 Kiến Trúc Hệ Thống (System Architecture)

Hệ thống hoạt động theo mô hình **Hybrid P2P** (P2P Lai) kết hợp một **Bootstrap Server** (Tracker đóng vai trò định danh và discovery) và mạng lưới các **Peer Node** tự kết nối trực tiếp song song (Full Mesh).

```mermaid
sequenceDiagram
    autonumber
    actor Alice as Peer Alice
    participant BS as Bootstrap (Tracker)
    actor Bob as Peer Bob

    Note over Alice, Bob: 1. Đăng ký & Khám phá mạng (Discovery)
    Alice->>BS: REGISTER (Alice ID, Port, Host)
    BS-->>Alice: Trả về danh sách Peer đang Online & Offline Messages
    Bob->>BS: REGISTER (Bob ID, Port, Host)
    BS-->>Bob: Trả về danh sách Peer đang Online

    Note over Alice, Bob: 2. Thiết lập kết nối trực tiếp P2P
    Alice->>Bob: TCP Connect (Cổng 9002) + HANDSHAKE
    Bob-->>Alice: HANDSHAKE Reply (Đồng bộ hóa Socket)

    Note over Alice, Bob: 3. Trao đổi thông tin trực tiếp (E2EE 🔒)
    Alice->>Bob: DIRECT_MSG (Nội dung mã hóa RC4)
    Bob-->>Alice: ACK (Xác nhận đã nhận tin)
```

### Chi Tiết Hoạt Động của Các Thành Phần:
1. **Bootstrap Server (Tracker)**: 
   - Lắng nghe yêu cầu kết nối từ các Peer.
   - Duy trì danh sách Peer online bằng cơ chế **Heartbeat (TTL)**. Nếu quá thời hạn không nhận được tín hiệu giữ kết nối, server tự quét dọn và gỡ bỏ peer chết.
   - Lưu trữ Mailbox tin nhắn offline.
2. **Peer Node**:
   - Khi khởi động, đăng ký thông tin IP/Port lên Bootstrap Server.
   - Lấy danh sách Peer online hiện tại, chủ động tạo kết nối TCP trực tiếp song song (Full Mesh) với tất cả các Peer khác.
   - Duy trì song song 2 giao diện: Giao diện CLI tại Terminal và Web Server cục bộ đóng vai trò làm API và phục vụ giao diện Web GUI.

---

## 📁 Cấu Trúc Thư Mục Dự Án

```text
P2P/
├── bootstrap/               # Mã nguồn Bootstrap Server (Tracker Discovery)
│   ├── __init__.py
│   └── server.py            # Quản lý đăng ký Peer, Heartbeat TTL và Offline Mailbox
├── cli/                     # Mã nguồn chạy CLI Client
│   ├── __init__.py
│   └── main.py              # Đọc/ghi dòng lệnh CLI từ người dùng
├── common/                  # Các giao thức và cấu hình dùng chung
│   ├── __init__.py
│   ├── config.py            # Cài đặt cổng mặc định, thời gian Heartbeat, ACK timeout
│   └── protocol.py          # Xử lý Framing Length-prefix, cấu trúc JSON và mã hóa RC4
├── peer/                    # Trọng tâm xử lý Logic của Peer Node
│   ├── __init__.py
│   ├── connection.py        # Quản lý luồng gửi/nhận socket TCP của từng kết nối
│   ├── groups.py            # Quản lý logic tạo nhóm, thành viên nhóm chat
│   ├── listener.py          # Lắng nghe các kết nối TCP đến từ Peer khác
│   ├── node.py              # Bộ điều phối trung tâm của Peer (Chat, File, Broadcast, Reliability)
│   ├── registry.py          # Quản lý danh bạ lưu trữ IP/Port và socket của các Peer
│   ├── reliability.py       # Quản lý gửi tin cậy: hàng đợi ACK, kiểm tra trùng lặp và Retry
│   └── web_server.py        # Web Server phục vụ giao diện Web GUI và bộ API điều khiển
├── requirements.txt         # Không yêu cầu thư viện ngoài (Empty / Stdlib only)
└── README.md                # Tài liệu hướng dẫn sử dụng đồ án
```

---

## ⚙️ Hướng Dẫn Cài Đặt & Chạy Demo Nhanh

### 📋 Yêu Cầu Hệ Thống
- Máy tính đã cài đặt **Python 3.10** hoặc phiên bản cao hơn.
- Dự án sử dụng hoàn toàn các thư viện chuẩn tích hợp sẵn trong Python (**Python Standard Library**), do đó **KHÔNG CẦN** và **KHÔNG PHẢI** cài đặt thêm bất kỳ thư viện bên thứ ba nào (`pip install` là hoàn toàn không cần thiết).

---

### 📥 Các Bước Chuẩn Bị Sau Khi Clone Code
Khi vừa clone dự án từ GitHub về máy, bạn hãy thực hiện theo trình tự sau để chuẩn bị chạy:

1. **Mở Terminal** (mở Command Prompt / PowerShell trên Windows hoặc Terminal trên macOS/Linux).
2. **Di chuyển vào thư mục gốc của dự án** vừa tải về (ví dụ):
   ```bash
   cd P2P
   ```
3. **Kiểm tra phiên bản Python** trên máy để đảm bảo đáp ứng yêu cầu (tối thiểu Python 3.10+):
   ```bash
   python --version
   ```

Khi đã ở trong thư mục dự án `P2P` trên Terminal, bạn có thể tiến hành chạy demo ngay theo hướng dẫn dưới đây.

---

### 🚀 Hướng Dẫn Chạy Demo Trên Localhost (4 Terminal)

Để trải nghiệm đầy đủ các tính năng của đồ án (đăng ký mạng, chat 1-1, chat nhóm, tin nhắn offline, gửi file), hãy mở **4 cửa sổ Command Prompt / PowerShell / Terminal** tại thư mục gốc của dự án (`c:\Users\Admin\Desktop\P2P`):

#### Bước 1: Khởi động Bootstrap Server (Tracker)
Tại **Terminal 1**, chạy lệnh sau để bật máy chủ định danh (lắng nghe ở cổng mặc định `9000`):
```bash
python -m bootstrap.server
```

#### Bước 2: Khởi động các Peer Node
Lần lượt chạy các Peer ở các cổng khác nhau trên các Terminal còn lại. Hệ thống sẽ **tự động mở trình duyệt Web** với giao diện Web GUI tương ứng với từng Peer!

- **Terminal 2 (Alice - Cổng 9001, Web GUI: cổng 10001)**:
  ```bash
  python -m cli.main --id alice --port 9001
  ```
- **Terminal 3 (Bob - Cổng 9002, Web GUI: cổng 10002)**:
  ```bash
  python -m cli.main --id bob --port 9002
  ```
- **Terminal 4 (Carol - Cổng 9003, Web GUI: cổng 10003)**:
  ```bash
  python -m cli.main --id carol --port 9003
  ```

*Ngay khi khởi chạy thành công, trình duyệt Web mặc định trên máy bạn sẽ tự động bật lên 3 tab giao diện chat vô cùng đẹp mắt của Alice, Bob và Carol!*

---

### 💻 Hướng Dẫn Triển Khai Trong Mạng Cục Bộ LAN (Nhiều Máy Khác Nhau)

Để kết nối máy tính của bạn với máy tính của bạn bè cùng lớp qua mạng LAN/Wi-Fi phòng học:

1. **Xác định IP mạng LAN** của máy chạy Bootstrap Server (ví dụ: `192.168.1.15`).
2. **Chạy Bootstrap Server** trên máy chủ đó:
   ```bash
   python -m bootstrap.server --host 0.0.0.0 --port 9000
   ```
3. **Chạy Peer Node** trên các máy khách, trỏ tham số `--bootstrap` về IP máy chủ và `--advertise-host` là IP của chính máy khách đó:
   - *Máy Alice (IP LAN: `192.168.1.50`)*:
     ```bash
     python -m cli.main --id alice --port 9001 --advertise-host 192.168.1.50 --bootstrap 192.168.1.15:9000
     ```
   - *Máy Bob (IP LAN: `192.168.1.60`)*:
     ```bash
     python -m cli.main --id bob --port 9002 --advertise-host 192.168.1.60 --bootstrap 192.168.1.15:9000
     ```

---

## 📖 Hướng Dẫn Sử Dụng

### Giao Diện Web GUI (Khuyên Dùng)
Trình duyệt web tự động mở tại địa chỉ `http://127.0.0.1:<cổng_peer + 1000>` (Ví dụ: Alice chạy cổng 9001 thì Web GUI là `http://127.0.0.1:10001`).

1. **Danh sách bên trái**: Hiển thị danh sách các Peer đang online thực tế trong mạng và các Group đã tham gia.
   - Mục **"Broadcast Toàn Mạng"** ở đầu danh sách cho phép bạn gửi tin nhắn nhanh tới mọi người.
2. **Trò chuyện**: Click vào bất kỳ Peer nào (ví dụ: Bob) để bắt đầu nhắn tin. Tin nhắn gửi đi sẽ hiển thị trạng thái mã hóa bảo mật E2EE.
3. **Tạo Nhóm Chat**: Click nút **"+ Tạo Nhóm Mới"** ở góc dưới bên trái, đặt tên nhóm, tích chọn các thành viên muốn thêm (ví dụ: chọn Bob và Carol) và nhấn **"Tạo"**. Nhóm sẽ ngay lập tức tự động đồng bộ sang giao diện của Bob và Carol.
4. **Truyền nhận File**:
   - Nhấn nút **"Gửi File 📎"** ở thanh tiêu đề chat để chọn file trên máy tính của bạn và gửi đi.
   - Hoặc đơn giản hơn: **Kéo trực tiếp một file** từ máy tính của bạn và **thả vào khung chat**! File sẽ được tự động mã hóa và truyền đi.
   - Ở phía người nhận, file gửi đến sẽ xuất hiện trong khung chat kèm nút **"Download 📥"**. Click vào nút này để tải xuống, file sẽ lưu trực tiếp vào thư mục `downloads/` trong thư mục code.

---

### Giao Diện CLI (Dòng Lệnh)
Nếu muốn sử dụng trực tiếp trên Terminal, bạn có thể gõ các lệnh sau tại dấu nhắc lệnh `> `:

| Lệnh CLI | Chức Năng | Ví dụ Thực Tế |
| :--- | :--- | :--- |
| `/help` | Hiển thị hướng dẫn các lệnh có sẵn | `/help` |
| `/peers` | Hiển thị danh sách các Peer đang hoạt động (Online/Offline) kèm IP:Port | `/peers` |
| `/msg <peer_id> <nội dung>` | Gửi tin nhắn trực tiếp 1-1 bảo mật E2EE tới một Peer | `/msg bob Chào bạn, mình là Alice` |
| `/broadcast <nội dung>` | Phát tin nhắn quảng bá tới toàn bộ Peer đang online | `/broadcast Chào mọi người nhé!` |
| `/sendfile <peer_id> <đường_dẫn_file>` | Truyền file trực tiếp P2P tới Peer đích | `/sendfile bob C:\tailieu\report.pdf` |
| `/group create <tên_nhóm> <id1> <id2>...` | Tạo nhóm chat mới với các Peer được liệt kê | `/group create teamcode bob carol` |
| `/groups` | Hiển thị danh sách tất cả các nhóm bạn đang tham gia | `/groups` |
| `/group msg <group_id> <nội dung>` | Gửi tin nhắn tới toàn bộ thành viên trong nhóm | `/group msg <id_nhóm> Hello team` |
| `/quit` hoặc `/exit` | Rời khỏi mạng lưới P2P một cách an toàn (Unregister) | `/quit` |

---

## 🛠️ Các Chi Tiết Thiết Kế Kỹ Thuật Đáng Chú Ý (Điểm Cộng Đồ Án)

Để đạt điểm số tối đa khi thầy giáo vấn đáp, dưới đây là các giải pháp công nghệ cốt lõi bạn nên trình bày:

> [!TIP]
> ### 1. Giải Pháp Chống "Dính Gói/Cắt Gói" (Length-Prefix Framing)
> Trong lập trình socket TCP, do bản chất truyền luồng byte của TCP, hiện tượng dính gói (nhiều tin nhắn gộp làm một) hoặc cắt gói (một tin nhắn bị phân mảnh làm nhiều lần nhận) rất hay xảy ra. 
> Đồ án này giải quyết triệt để bằng cách đóng gói tin nhắn theo định dạng:
> - **4 byte đầu (Header)**: Chứa độ dài byte của nội dung tin nhắn (`struct.pack(">I", len(body))`).
> - **Các byte tiếp theo (Payload)**: Chứa dữ liệu JSON đã mã hóa UTF-8.
> Khi nhận tin, socket sẽ đọc đúng 4 byte trước để xác định độ dài chính xác, sau đó thực hiện vòng lặp đọc chính xác số lượng byte đó (`read_exact(n)`), loại bỏ hoàn toàn lỗi vỡ gói dữ liệu!

> [!NOTE]
> ### 2. Thuật Toán Mã Hóa Đầu Cuối (E2EE) Với RC4
> Nội dung tin nhắn không truyền đi dưới dạng bản rõ (Plaintext) để tránh bị nghe lén (Sniffing) trên mạng. Dự án tự cài đặt thuật toán mã hóa đối xứng **RC4** nổi tiếng kết hợp mã hóa Base64 (`rc4_crypt`).
> - Bản tin được mã hóa ngay trước khi đẩy vào socket gửi đi và chỉ được giải mã sau khi đã nhận đủ gói tin ở phía bên kia.
> - Khóa chia sẻ mặc định: `"nexus_secure_key"`.

> [!IMPORTANT]
> ### 3. Đảm Bảo Truyền Tin Cậy (Reliability & ACK Protocol)
> Mặc dù TCP đã là giao thức tin cậy, nhưng ở tầng ứng dụng mạng P2P, ta vẫn cần xác nhận nút đích đã xử lý tin nhắn hay chưa (ví dụ: đề phòng ứng dụng phía đối diện bị treo hoặc tắt đột ngột).
> - Mỗi tin nhắn gửi đi được cấp một `msg_id` duy nhất (UUID v4).
> - Khi Peer nhận xử lý xong tin nhắn, nó sẽ gửi ngược lại một gói tin `ACK` kèm `msg_id` đó.
> - Phía gửi duy trì hàng đợi tin nhắn chờ xác nhận. Nếu quá `ACK_TIMEOUT` (mặc định 2 giây) mà không nhận được ACK, hệ thống tự động thực hiện gửi lại (Retry).
> - Cơ chế lọc trùng tin nhắn (`already_seen`) giúp bên nhận loại bỏ các tin nhắn trùng lặp nếu gói ACK bị thất lạc trên đường truyền.

> [!WARNING]
> ### 4. Giải Quyết Va Chạm Kết Nối Đối Xứng (Symmetric Collision Resolution)
> Trong mạng ngang hàng, trường hợp hai Peer (ví dụ: Alice và Bob) khởi động gần như cùng lúc và đồng thời chủ động tạo kết nối TCP chéo sang nhau là rất phổ biến. Điều này dẫn đến việc xuất hiện 2 socket TCP kết nối giữa 2 Peer, gây lãng phí tài nguyên và xung đột trạng thái dữ liệu.
> - Dự án thiết lập cơ chế giải quyết va chạm dựa trên **Thứ tự Lexicographical** của ID.
> - Khi nhận bản tin `HANDSHAKE`, Peer sẽ so sánh ID của mình và đối phương. Peer có ID nhỏ hơn (về thứ tự chữ cái) sẽ đóng kết nối trùng lặp được thiết lập sau và chỉ duy trì một kênh kết nối TCP duy nhất giữa hai bên.

---

Chúc bạn hoàn thành đồ án xuất sắc và đạt điểm số tối đa! Mọi thắc mắc trong quá trình chạy thử nghiệm vui lòng liên hệ với nhóm phát triển dự án.
