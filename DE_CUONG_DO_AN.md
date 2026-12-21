# ĐỀ CƯƠNG ĐỒ ÁN

## Tên đề tài

Xây dựng website theo dõi thời tiết và chất lượng không khí theo trạm địa lý

## 1. Tên đề tài và thông tin đồ án

- Tên đề tài: Xây dựng website theo dõi thời tiết và chất lượng không khí theo trạm địa lý.
- Đơn vị thực hiện: Ứng dụng chạy trên máy cá nhân và trình duyệt web.
- Công nghệ chính: Python, FastAPI, SQLite, HTML, CSS, JavaScript và Chart.js.
- Nhóm dữ liệu: nhiệt độ 2 m, độ ẩm tương đối và PM2.5 theo giờ.
- Định dạng thời gian: chuẩn hóa về UTC để lưu trữ và hiển thị theo múi giờ IANA của trạm.

## 2. Lý do chọn đề tài

Thời tiết và chất lượng không khí ảnh hưởng trực tiếp đến sinh hoạt, sức khỏe và hoạt động ngoài trời. Dữ liệu của Open-Meteo và OpenAQ là nguồn mở, có dữ liệu thời gian thực, lịch sử, tọa độ và metadata trạm. Tuy nhiên, dữ liệu đến từ nhiều nguồn, có thể thiếu giờ, lệch thời điểm và có đơn vị khác nhau nên cần một hệ thống thu thập, chuẩn hóa, lưu trữ và trực quan hóa thống nhất.

Đề tài hướng đến việc xây dựng một ứng dụng web local giúp người dùng:

1. Xem danh sách trạm theo khu vực và múi giờ.
2. Tìm kiếm trạm theo tên, địa phương, quốc gia hoặc thành phố đại diện.
3. Lấy dữ liệu nhiệt độ, độ ẩm và PM2.5 trong khoảng thời gian đã chọn.
4. Lưu dữ liệu đã cập nhật để xem lại bằng SQLite.
5. Trực quan hóa xu hướng và đánh giá mức độ đầy đủ của dữ liệu.

## 3. Mục tiêu đồ án

### 3.1. Mục tiêu chung

Xây dựng hệ thống hoàn chỉnh chạy local, kết nối hai API ngoài, chuẩn hóa dữ liệu theo giờ UTC, lưu trữ trong cơ sở dữ liệu, cung cấp REST API nội bộ và hiển thị dashboard trực quan.

### 3.2. Mục tiêu cụ thể

- Lấy danh mục trạm có cảm biến PM2.5 từ OpenAQ.
- Lấy dữ liệu thời tiết theo giờ từ Open-Meteo tại tọa độ trạm.
- Chuẩn hóa timestamp, đơn vị và dữ liệu thiếu.
- Dùng SQLite lưu trạm, chỉ số, lần lấy dữ liệu và giá trị đo.
- Cung cấp dữ liệu theo giờ, ngày hoặc tháng.
- Tính min, trung bình, max và tỷ lệ dữ liệu hợp lệ.
- Phân loại dữ liệu đầy đủ, thiếu một phần hoặc không đủ để phân tích.
- Hỗ trợ dữ liệu demo khi không có API key hoặc mạng.
- Đếm số liệu tương quan giữa nhiệt độ, độ ẩm và PM2.5.

## 4. Phạm vi và đối tượng

### 4.1. Đối tượng sử dụng

- Người dân theo dõi điều kiện thời tiết và PM2.5 tại khu vực sống.
- Người đi du lịch tham khảo trạm gần khu vực dự định.
- Người học, giảng viên hoặc sinh viên cần minh họa quy trình thu thập và phân tích dữ liệu API.

### 4.2. Phạm vi dữ liệu

- PM2.5 lấy từ OpenAQ qua cảm biến PM2.5 của trạm.
- Nhiệt độ và độ ẩm lấy từ Open-Meteo theo vĩ độ và kinh độ trạm.
- Khi OpenAQ thiếu giờ PM2.5, hệ thống có thể bổ sung dữ liệu dự báo chất lượng không khí từ Open-Meteo theo khoảng đã được cấu hình trong chương trình.
- Mốc thời gian lưu trong SQLite là UTC; giao diện hiển thị theo múi giờ địa phương của trạm.
- Dữ liệu lịch sử của Open-Meteo có thể là dữ liệu mô hình/tái phân tích, không đại diện cho phép đo trực tiếp tại trạm OpenAQ.

### 4.3. Giới hạn

- Đồ án chạy local, không triển khai public.
- Không tự động cảnh báo sức khỏe.
- Không dự báo dài hạn bằng mô hình học máy.
- Không thực hiện login và tài khoản người dùng trong phạm vi bắt buộc.
- OpenAQ phụ thuộc API key, hạn mức và tính sẵn có của trạm/cảm biến.

## 5. Cơ sở lý thuyết

### 5.1. API và dữ liệu JSON

Open-Meteo và OpenAQ cung cấp dữ liệu bằng HTTP/JSON. Hệ thống sử dụng các endpoint lịch sử hoặc theo giờ, phân trang khi lấy danh mục trạm và kiểm tra mã trạng thái, cấu trúc response và dữ liệu rỗng.

### 5.2. Chuẩn hóa thời gian

Tất cả timestamp được chuyển hoặc ghép theo giờ UTC trước khi lưu trữ. Phạm vi ngày được tính theo múi giờ IANA của trạm nhằm tránh ghép sai theo giờ địa phương. Ngày địa phương có thể có 23 hoặc 25 giờ khi chuyển đổi giờ mùa hè.

### 5.3. SQLite

SQLite lưu metadata trạm, danh mục chỉ số, các lần gọi nguồn, giá trị đo và snapshot danh mục. Khóa riêng và khóa duy nhất được dùng để tránh trùng trạm, chỉ số và bản ghi tại cùng thời điểm.

### 5.4. Tổng hợp dữ liệu

- Dữ liệu giờ: giá trị hợp lệ của từng chỉ số tại từng mốc giờ.
- Dữ liệu ngày: trung bình các giá trị giờ hợp lệ trong ngày.
- Dữ liệu tháng: trung bình theo trọng số của các giờ hợp lệ trong tháng.
- Min, max và trung bình thống kê tính trên toàn bộ dữ liệu giờ hợp lệ trong khoảng đã chọn.
- Tỷ lệ dữ liệu = số giờ có giá trị hợp lệ / số giờ trong phạm vi × 100%.

### 5.5. Tương quan

Hệ thống tính tương quan Pearson giữa từng cặp nhiệt độ–PM2.5, độ ẩm–PM2.5 và nhiệt độ–độ ẩm. Kết quả có hệ số r, r², p-value, phương hướng, hệ số hồi quy và cảnh báo khi dữ liệu không đủ. Hệ số tương quan chỉ mô tả mối liên hệ trong mẫu dữ liệu và không chứng minh quan hệ nhân quả.

## 6. Công nghệ sử dụng

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Ngôn ngữ backend | Python 3.10+ | Gọi API, chuẩn hóa, thống kê và lưu trữ |
| Backend | FastAPI | Cung cấp REST API và phục vụ dashboard |
| Máy chủ local | Uvicorn | Khởi chạy ứng dụng tại localhost |
| Cơ sở dữ liệu | SQLite | Lưu trạm, số liệu, lần cập nhật và snapshot catalog |
| Giao diện | HTML, CSS, JavaScript thuần | Danh sách trạm, bộ lọc và dashboard |
| Biểu đồ | Chart.js | Hiển thị nhiều chuỗi dữ liệu theo thời gian |
| Phân tích thống kê | SciPy | Tính tương quan Pearson |
| HTTP client | HTTPX | Gọi Open-Meteo và OpenAQ |
| Cấu hình bí mật | python-dotenv | Đọc khóa OpenAQ từ file `.env` |
| Kiểm thử | pytest, FastAPI TestClient | Kiểm thử unit và integration |

## 7. Kiến trúc hệ thống

Luồng hoạt động:

```text
Trình duyệt
  → JavaScript gọi REST API của FastAPI
  → FastAPI điều phối danh mục, refresh, series và correlation
  → OpenAQ / Open-Meteo khi cập nhật dữ liệu
  → Chuẩn hóa timestamp, giá trị và nguồn dữ liệu
  → SQLite
  → FastAPI trả dữ liệu
  → Chart.js và bảng thống kê hiển thị trong trình duyệt
```

## 8. Thiết kế cơ sở dữ liệu

### 8.1. Các thực thể chính

- `station`: thông tin trạm, tọa độ, múi giờ, sensor PM2.5 và metadata catalog.
- `metric`: danh mục nhiệt độ, độ ẩm và PM2.5.
- `fetch_run`: kết quả từng lần lấy dữ liệu, nguồn, khoảng thời gian và trạng thái.
- `measurement`: giá trị chỉ số theo trạm và mốc thời gian.
- `schedule`: cấu hình tự làm mới theo trạm đang chọn trong tiến trình server.
- `catalog_snapshot`: snapshot quá trình xây dựng danh mục trạm đại diện.

### 8.2. Nguyên tắc lưu trữ

- Trùng trạm được hợp nhất theo OpenAQ location ID hoặc khóa fallback nội bộ.
- Đo lường trùng trạm, metric và timestamp được cập nhật thay vì nhân bản.
- Mỗi lần fetch ghi nguồn, dataset, ngày bắt đầu/kết thúc và trạng thái thành công/lỗi.
- Dữ liệu đã lưu vẫn có thể xem lại khi API nguồn tạm thời gặp sự cố.

## 9. Chức năng hệ thống

### 9.1. Danh mục trạm

- Nhập danh mục trạm OpenAQ theo quốc gia và trang.
- Tự động chọn sensor PM2.5 phù hợp cho trạm.
- Tìm trạm theo tên, địa phương, quốc gia hoặc thành phố đại diện.
- Lọc theo múi giờ IANA.
- Phân trang danh sách trạm.
- Xây dựng danh mục trạm đại diện cho các thành phố nội tộc và dự phòng từ Open-Meteo.
- Sao lưu SQLite trước khi thu gọn danh mục đại diện.

### 9.2. Cập nhật dữ liệu

- Chọn trạm và khoảng ngày.
- Gọi dữ liệu PM2.5 và thời tiết theo giờ.
- Kiểm tra hợp lệ, thiếu, trùng và dữ liệu ngoài miền giá trị.
- Lưu kết quả nguồn, dữ liệu fallback và thông tin fetch.
- Hiển thị trạng thái thành công, thành công một phần hoặc thất bại.
- Hỗ trợ refresh theo lịch trong tiến trình server.

### 9.3. Dashboard

- Hiển thị thông tin trạm, tọa độ, múi giờ, nguồn và trạng thái dữ liệu.
- Hiển thị giá trị mới nhất hợp lệ của ba chỉ số.
- Biểu đồ ba trục với màu riêng cho nhiệt độ, độ ẩm và PM2.5.
- Chuyển chế độ giờ, ngày và tháng.
- Không nối các mốc thiếu bằng giá trị 0 hoặc nội suy.
- Tooltip hiển thị thời gian và giá trị hợp lệ.

### 9.4. Thống kê và chất lượng dữ liệu

- Tính min, trung bình, max và tỷ lệ dữ liệu cho từng chỉ số.
- Phân loại xanh: đầy đủ; vàng: có thiếu sót; xám: không đủ để phân tích.
- Ghi rõ dữ liệu chưa kiểm tra hoặc kiểm tra thất bại thay vì kết luận thiếu dữ liệu.
- Tính tương quan Pearson và các cảnh báo dữ liệu thiếu/nằm ngoài miền hợp lệ.

### 9.5. Chế độ demo

Chế độ demo tạo dữ liệu mẫu cho Hà Nội, Tokyo và London, cho phép kiểm tra giao diện, chart, dữ liệu thiếu và PM2.5 fallback mà không phụ thuộc khóa OpenAQ.

## 10. API nội bộ

Hệ thống cung cấp các nhóm endpoint:

- `/api/health`: trạng thái ứng dụng và cấu hình khóa.
- `/api/catalog`: nhập danh mục trạm.
- `/api/stations`: tìm kiếm, lọc và phân trang trạm.
- `/api/refresh`: cập nhật dữ liệu trạm trong khoảng thời gian.
- `/api/series`: truy vấn chuỗi giờ/ngày/tháng.
- `/api/latest`: lấy giá trị hợp lệ mới nhất đã lưu.
- `/api/runs`: xem lịch sử lần lấy dữ liệu.
- `/api/correlation`: phân tích tương quan.
- `/api/schedule`: cấu hình refresh theo lịch.
- `/api/catalog/rebuild-featured`: xây dựng lại danh mục trạm đại diện.

## 11. Kiểm thử

### 11.1. Kiểm thử unit

Kiểm tra chuẩn hóa dữ liệu, chất lượng dữ liệu, thống kê, tìm kiếm/lọc, tên trạm, PM2.5 fallback, nguồn dữ liệu, deduplication và tương quan.

### 11.2. Kiểm thử integration

Sử dụng FastAPI TestClient, SQLite tạm thời và response API mô phỏng để kiểm tra:

- Import danh mục trạm.
- Refresh dữ liệu.
- Truy vấn chuỗi theo giờ/ngày/tháng.
- API latest, runs và stations.
- Full flow từ refresh đến series.
- Repository và schedule.

### 11.3. Kiểm thử thủ công

Kiểm tra trên trình duyệt:

- Khởi động demo/live.
- Tìm kiếm và lọc trạm.
- Chọn khoảng thời gian.
- Cập nhật dữ liệu.
- Xem chart và thống kê.
- Phản hồi khi thiếu khóa, API lỗi, timeout, dữ liệu rỗng và refresh trùng.
- Khởi động lại ứng dụng và xem dữ liệu SQLite đã lưu.

## 12. Tiến độ và phạm vi hoàn thành

Sản phẩm đã hoàn thiện ở mức đồ án gồm backend FastAPI, SQLite, giao diện dashboard, chế độ demo/live, cập nhật dữ liệu, chart, thống kê, quality state và phân tích tương quan. Các phần như đăng nhập, bản đồ, cảnh báo sức khỏe và mô hình dự báo không thuộc phạm vi bắt buộc.

## 13. Kết quả dự kiến

- Ứng dụng chạy ổn định trên localhost.
- Người dùng xem được trạm, nhiệt độ, độ ẩm và PM2.5.
- Dữ liệu được lưu bền vững trong SQLite.
- Dữ liệu thiếu được đánh dấu thay vì tự động thay bằng số 0.
- Có thống kê giờ/ngày/tháng và tương quan giữa các chỉ số.
- Có chế độ demo cho kiểm thử và trình bày bảo vệ.
- Có tài liệu cài đặt và các lệnh khởi động/test minh bạch.

## 14. Hướng phát triển

- Xuất dữ liệu CSV theo trạm và khoảng thời gian.
- So sánh đồng thời nhiều trạm.
- Tìm trạm theo tọa độ và bán kính.
- Thêm bản đồ tương tác.
- Cài đặt cảnh báo PM2.5 theo ngưỡng do người dùng chọn.
- Triển khai trên máy chủ hoặc container.
- Phát triển mô hình dự báo sau khi thu thập đủ dữ liệu lịch sử.
