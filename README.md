# Weather & Air

Ứng dụng chạy local để xem nhiệt độ, độ ẩm và PM2.5 theo trạm. FastAPI lấy dữ liệu từ Open-Meteo và OpenAQ, chuẩn hóa theo giờ UTC rồi lưu vào SQLite. Dashboard hiển thị dữ liệu theo giờ, ngày hoặc tháng.

## Cấu trúc

```text
src/
├── main.py                  # Điểm khởi chạy FastAPI
├── main.js                  # Logic dashboard trên trình duyệt
├── api.py                   # HTTP routes và phục vụ giao diện
├── components/
│   ├── dashboard.html
│   └── dashboard.css
└── services/
    └── weather.py           # Nguồn dữ liệu, SQLite và thống kê
tests/                       # Kiểm thử xử lý dữ liệu và tích hợp API
docs/                        # Đề cương, thiết kế và tài liệu
evidence/                    # Kết quả kiểm thử trước đây
.env.example
.gitignore
requirements.txt
requirements-dev.txt
README.md
```

## Cài đặt trên Windows

Mở PowerShell tại thư mục gốc. Dùng Python 3.10 trở lên.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Chạy demo

```powershell
.\.venv\Scripts\python.exe -m src.main --demo
```

Mở `http://127.0.0.1:8000`, chọn trạm Hà Nội và bấm **Cập nhật hai nguồn**. Demo tạo dữ liệu mẫu trong `.runtime/demo.db`. Có thể chọn Tokyo để xem trường hợp thiếu giờ và London để xem trường hợp thiếu PM2.5.

## Chạy với nguồn thật

Nếu chưa có `.env`, sao chép `.env.example` thành `.env` rồi điền `OPENAQ_API_KEY`. Khởi chạy backend và dùng mục **Nhập danh mục OpenAQ** để tải danh sách trạm.

```powershell
.\.venv\Scripts\python.exe -m src.main
```

Dữ liệu nguồn thật được lưu riêng trong `.runtime/weather.db`. Tài liệu API có tại `http://127.0.0.1:8000/docs`.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

Có thể chạy cùng bộ kiểm thử bằng `.\.venv\Scripts\python.exe -m src.main --self-test`.

- `tests/unit/` kiểm tra chuẩn hóa, thống kê và phân loại độ đầy đủ.
- `tests/integration/` dùng FastAPI TestClient, SQLite trong bộ nhớ và phản hồi API giả lập từ `tests/fixtures/`.
- [Bộ ca kiểm thử thủ công](docs/kiem_thu_thu_cong.md) dùng để kiểm tra trực tiếp trên trình duyệt.

Xem [đề cương](docs/de_cuong_do_an.md) và [thiết kế hệ thống](docs/thiet_ke_he_thong.md).
