# INT1405 — Hệ thống Phân tán | Bài tập Chương 6 (Lecture 06)

---

## (A) Thông tin hành chính

- **Trường / Khoa**: Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh (PTITHCM)
- **Môn học phần**: `INT1405` — Hệ thống Phân tán
- **Thông tin sinh viên**:
  - **Mã sinh viên**: `N23DCCN178`
  - **Họ và tên**: Nguyễn Trọng Nhân
  - **Email do trường cung cấp**: `n23dccn178@student.ptithcm.edu.vn` *(cung cấp theo quy định vì tài khoản GitHub tạo repository sử dụng email cá nhân)*
- **Đường dẫn Git Repository**: `https://github.com/nhannguyen2005/Lecture-06`

---

## (B) Thông tin bài tập

### 1. Mô tả bài tập (Chương 6 — Lecture 06)

- **Chủ đề**: `Quorum-Based Key-Value Store (Voting Rules)`
- **Lĩnh vực / Công nghệ**: `Python, Java, or Go`
- **Yêu cầu đề bài**:
  > Implement and validate Gifford's quorum inequalities ($N_R + N_W > N$ and $N_W > N/2$) across simulated read/write configs.
- **Sản phẩm yêu cầu**:
  > Quorum validator script, read-heavy vs. balanced test cases, console trace.
- **Tiêu chí đánh giá (Rubric)**:
  - **Gifford Quorum Inequality Validation (45%)**: Correct enforcement of $N_R + N_W > N$ and $N_W > N/2$ overlap rules.
  - **Read/Write Configuration Tests (35%)**: Demonstrates read-heavy, write-heavy, and crash-tolerance scenarios.
  - **Documentation & Trace Output (20%)**: Clear console output and concise explanation of quorum trade-offs.

---

### 2. Kiến trúc & Đánh đổi Quorum (Gifford Voting Trade-offs)

```mermaid
flowchart LR
    Client["Client"]
    Val["Gifford Validator\nNR + NW > N\nNW > N/2"]
    subgraph Cluster["N = 5 Replicas"]
        R1["R1"]
        R2["R2"]
        R3["R3 (Overlap)"]
        R4["R4"]
        R5["R5"]
    end
    Client --> Val
    Val -->|"WRITE Quorum (NW=3)"| R1
    Val -->|"WRITE Quorum (NW=3)"| R2
    Val -->|"WRITE Quorum (NW=3)"| R3
    Val -.->|"READ Quorum (NR=3)"| R3
    Val -.->|"READ Quorum (NR=3)"| R4
    Val -.->|"READ Quorum (NR=3)"| R5
```

| Cấu hình | $N$ | $N_R$ | $N_W$ | Giao nhau Đọc–Ghi | Chịu lỗi Đọc / Ghi | Đánh đổi (Trade-off) |
|---|---:|---:|---:|---|---|---|
| **Read-Heavy (ROWA)** | 5 | 1 | 5 | $1+5=6>5$ | 4 / 0 nút | Đọc cực nhanh (1 nút), nhưng 1 nút chết sẽ chặn thao tác ghi. |
| **Read-Optimized** | 5 | 2 | 4 | $2+4=6>5$ | 3 / 1 nút | Đọc nhẹ hơn ghi, chịu được 1 nút chết khi ghi. |
| **Balanced** | 5 | 3 | 3 | $3+3=6>5$ | 2 / 2 nút | Cân bằng tối ưu: chịu được tối đa 2 nút chết cho cả đọc và ghi. |
| **Write-Heavy ($N=6$)** | 6 | 3 | 4 | $3+4=7>6$ | 3 / 2 nút | $N_W$ luôn phải $> N/2$ (tối thiểu 4) để tránh xung đột ghi đồng thời. |
| **Invalid (`enforce=False`)** | 5 | 2 | 2 | $2+2=4 \le 5$ | Sai tính nhất quán | Minh họa đọc dữ liệu cũ (**stale read**) khi tập đọc & ghi rời nhau. |

---

### 3. Cấu trúc mã nguồn

| Tệp | Mô tả |
|---|---|
| `quorum_kv.py` | Bộ kiểm định bất đẳng thức Gifford (`validate_gifford_quorum`) và cụm lưu trữ `QuorumKVStore` hỗ trợ phiên bản, read-repair, mô phỏng crash & phục hồi nút. |
| `main.py` | Chạy 4 kịch bản: ma trận kiểm định Gifford, Read-Heavy vs Balanced, chịu lỗi crash (2 nút sống / 3 nút mất quorum / phục hồi nút cũ), và minh họa lỗi stale read khi vi phạm quy tắc. |
| `test_quorum.py` | Bộ kiểm thử tự động `unittest` (4 test cases). |
| `screenshots/run-demo.png` | Ảnh chụp màn hình kết quả chạy thực tế. |

---

### 4. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python `>= 3.10`** (đã kiểm thử trên **Python 3.13.9**), **không cần thư viện ngoài**.

#### Các bước thực thi
```bash
# 1. Clone repository
git clone https://github.com/nhannguyen2005/Lecture-06.git
cd Lecture-06

# 2. Chạy chương trình kiểm định & mô phỏng Quorum
python main.py

# 3. Chạy bộ kiểm thử tự động
python -m unittest discover -v
```

---

### 5. Ảnh chụp màn hình minh chứng chương trình đã chạy

![Lecture 06 Demo & Test Output](screenshots/run-demo.png)

