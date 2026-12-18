# Thiết kế hệ thống trước coding

Ngày 16/10/2026. Thiết kế đề xuất cho bản bắt buộc; chưa có code, SQL hay dependency được cài. Những quyết định phụ thuộc response thực tế nằm ở mục 8, không được coi là đã kiểm chứng.

## 1. Use case và kiến trúc

Tác nhân chính: người xem website. Tác nhân ngoài: OpenAQ và Open-Meteo. Người xem tìm/lọc danh sách → chọn trạm và ngày → xem dữ liệu đã lưu hoặc cập nhật → xem chart/thống kê. Nếu thiếu dữ liệu, hiển thị khoảng trống; nếu nguồn lỗi, giữ dữ liệu cũ và báo lỗi.

```mermaid
flowchart LR
 U[Người dùng] --> L[Tìm kiếm và lọc trạm]
 L --> D[Chọn trạm và thời gian]
 D --> V[Xem chart và thống kê]
 D --> R[Yêu cầu cập nhật]
 R --> B[Backend FastAPI]
 B --> A[OpenAQ]
 B --> M[Open-Meteo]
 A --> N[Kiểm tra và chuẩn hóa]
 M --> N
 N --> S[(SQLite)]
 S --> V
```

Một backend phục vụ cả frontend và API trên cùng địa chỉ local. Một tác vụ cập nhật chạy tại một thời điểm để đơn giản hóa truy cập SQLite; không Redis, không scheduler bắt buộc. Khi lỗi một nguồn, lưu phần hợp lệ và đánh dấu kết quả partial.

## 2. Phác thảo giao diện và luồng thao tác

Trang danh sách:

```text
Tên website                       [Cập nhật danh mục]
[Tìm tên/trạm/quốc gia] [Múi giờ IANA] [Khoảng ngày]
Tên trạm | Địa phương | Quốc gia | Múi giờ | Trạng thái | Xem
...                 [Trang trước] [Trang sau]
Danh mục đã tải tới ... / chưa đầy đủ / lỗi nếu có
```

Trang chi tiết:

```text
Tên trạm — tọa độ — múi giờ — nhà cung cấp
[Từ ngày] [Đến ngày] [Cập nhật]   [Trạng thái tác vụ]
[Nhiệt độ + giờ] [Độ ẩm + giờ] [PM2.5 + giờ]
[Giờ / Ngày / Tháng] [Bật/tắt từng chỉ số]
Một chart: nhiệt độ / độ ẩm / PM2.5, ba thang đo có đơn vị
Bảng: chỉ số | min | trung bình | max | số điểm / số giờ kỳ vọng
Nguồn, thời điểm tải, cảnh báo thiếu/chưa tải/lỗi
```

Trên điện thoại bộ lọc xuống dòng, bảng cuộn ngang; màu luôn kèm nhãn chữ. Tooltip có thời gian, đơn vị và nguồn. Ba giá trị mới nhất không nhất thiết cùng thời điểm; không ghép thành một quan trắc đồng thời.

Tìm kiếm/lọc chạy trên danh mục đã tải; nếu chưa tải hết phải thông báo giới hạn này. Metadata có sensor PM2.5 chỉ cho biết khả năng cung cấp, không chứng minh đủ dữ liệu trong khoảng ngày được chọn.

## 3. Dữ liệu cần lưu — mô hình logic, chưa phải schema SQL

| Thực thể | Nội dung | Định danh/chống trùng dự kiến |
|---|---|---|
| locations | ID OpenAQ, tên, địa phương, quốc gia, tọa độ, múi giờ, provider/license, lúc tải | source_location_id |
| sensors | ID cảm biến, location, parameter/unit, first/last, lựa chọn đang dùng | source_sensor_id; nhiều sensor thuộc một location |
| weather_hourly | UTC, nhiệt độ, độ ẩm, đơn vị, dataset, tọa độ lưới trả về, thời điểm tải | location + UTC + dataset |
| pm25_hourly | sensor, period gốc bắt đầu/kết thúc, value gốc/chuẩn hóa, đơn vị, cờ chất lượng/coverage | sensor + period bắt đầu/kết thúc + nguồn |
| latest_values | Giá trị và thời điểm thực tế riêng từng chỉ số; nguồn/cảm biến | location + metric + nguồn + định danh chuỗi |
| update_jobs | Khoảng yêu cầu, tiến độ, trạng thái từng nguồn, số bản ghi, giờ bắt đầu/kết thúc | job_id |
| fetch_segments | Khoảng đã tải và trạng thái đã duyệt hết trang hay chưa | job + nguồn + khoảng |
| fetch_errors | Loại lỗi, HTTP status, thời gian, thông báo đã loại secret | error_id liên kết job |
| catalog_sync | Tiến độ tải danh mục, trang và thời điểm cập nhật | sync_id |

Không dùng mỗi location + timestamp để chống trùng PM2.5 vì một location có thể có nhiều sensor. Không xóa lịch sử tự động. Giữ nguồn gốc để phân biệt dữ liệu đo và dữ liệu mô hình; series hiển thị phải chọn một dataset cho mỗi giờ, không đếm hai lần khi nguồn thời tiết chồng lấn.

## 4. Quy tắc xử lý đề xuất

- Thời gian lưu UTC; ngày người dùng chọn hiểu theo múi giờ IANA của địa điểm. Khoảng nội bộ dùng đầu bao gồm, cuối không bao gồm; ngày kết thúc trên giao diện được tính tới đầu ngày kế tiếp.
- Chỉ tính các giờ đã kết thúc; số giờ kỳ vọng phải tính theo thời gian thực, có ngày DST 23/25 giờ. Không mặc định mọi ngày đều 24 giờ.
- Dùng OpenAQ /hours. Cần xác nhận period từ response; chỉ ghép trực tiếp khi đúng khoảng một giờ và căn cùng giờ UTC. Khoảng lệch giờ không tự làm tròn/nhân bản; chờ giải quyết Q-02.
- null giữ null. Giá trị không hữu hạn, PM2.5 âm hoặc độ ẩm ngoài 0–100 giữ dấu vết nhưng loại khỏi thống kê theo phương án đề xuất. Nhiệt độ âm vẫn hợp lệ. Cờ chất lượng nguồn xử lý sau Q-03.
- Ngày/tháng: trung bình các điểm giờ hợp lệ của từng chỉ số; trung bình tháng không lấy trung bình các trung bình ngày có số điểm khác nhau. Min/max của bảng thống kê tính trên điểm giờ hợp lệ của khoảng chọn. Mẫu số coverage là số giờ kỳ vọng, không phải số bản ghi API trả về.
- Xanh/vàng/xám áp dụng theo overview, chỉ khi fetch_segments xác nhận tải đủ. Lỗi nguồn, chưa tải và không có dữ liệu là ba trạng thái khác nhau.
- Nếu nhiều sensor PM2.5: đề xuất chọn sensor có khoảng hoạt động giao với khoảng yêu cầu, ưu tiên datetimeLast mới hơn, hòa thì ID nhỏ hơn. Không trộn âm thầm nhiều sensor; cần kiểm chứng Q-01 trước triển khai.
- Tải lịch sử theo các đoạn tối đa bảy ngày và phân trang từng đoạn; đây là kích thước đợt đề xuất, không phải giới hạn lịch sử của sản phẩm.
- Dữ liệu đã lưu được đọc lại khi mở trang. Nút cập nhật thực hiện truy vấn mới, upsert hợp lệ và không biến lỗi nguồn thành thao tác xóa dữ liệu cũ.

## 5. Chính sách lỗi và bảo mật đề xuất

Timeout request 30 giây; tối đa hai lần retry sau lần gọi đầu, chờ 2 và 5 giây cho lỗi mạng/5xx. Không retry vô hạn hoặc tự retry lỗi xác thực/tham số. Với 429 tuân theo thông tin chờ từ nguồn; nếu thời gian chờ quá dài, kết thúc tác vụ với thông báo thử lại sau.

SQLite dùng một luồng ghi và transaction ngắn; đề xuất busy timeout 5 giây, hết hạn báo lỗi ghi thay vì đánh dấu thành công. Không tự xóa database để khắc phục lỗi.

Nhấn cập nhật lặp khi có cùng yêu cầu đang chạy trả lại job hiện hữu; yêu cầu khác khi đang bận báo rõ. Sau restart, job đang chạy đổi thành interrupted; dữ liệu đã commit vẫn đọc được. Không ghi job hoàn thành nếu còn trang chưa tải.

Khóa chỉ ở backend. Không trả raw exception/header/request có secret cho frontend; lỗi nội bộ có mã dễ tra cứu. Log chỉ chứa thời gian, nguồn, job, loại lỗi, status, số bản ghi; không dump môi trường hoặc khóa vào evidence. Chỉ bind localhost trong bản demo.

## 6. API nội bộ dự kiến

Tên đường dẫn là thiết kế, chưa tồn tại để gọi thử.

| Method và route | Input chính | Kết quả |
|---|---|---|
| GET /api/health | Không | 200, trạng thái backend |
| POST /api/catalog/refresh | Không | 202 + job_id đồng bộ danh mục |
| GET /api/locations | q, timezone, page, page_size | items, page, total cục bộ, catalog_complete |
| GET /api/locations/{id} | location ID | Metadata, sensor, nguồn |
| POST /api/updates | location_id, start_date, end_date | 202 + job_id |
| GET /api/jobs/{id} | job ID | pending/running/completed/partial/failed/interrupted, tiến độ và lỗi an toàn |
| GET /api/locations/{id}/latest | location ID | Ba chỉ số, mỗi chỉ số có value/unit/observed_at/source |
| GET /api/locations/{id}/series | start_date, end_date, interval=hour/day/month | time, các series, units, timezone, coverage và trạng thái tải |
| GET /api/locations/{id}/statistics | start_date, end_date | min/avg/max/count/expected_count cho từng chỉ số |

Validation đề xuất: ngày hợp lệ, đầu không sau cuối; page ≥1, page_size 1–100; interval thuộc enum. Lỗi input 422; ID không có 404; tác vụ xung đột 409. Lỗi upstream ở job ghi status nguồn riêng, không đổi 401 của OpenAQ thành yêu cầu người dùng website đăng nhập. Response lỗi thống nhất code/message/details an toàn; null không thay 0.

## 7. Chuẩn bị môi trường — kế hoạch, không cài đặt trong phiên này

Đã phát hiện executable Python, Git và Postman trên máy; chưa xác nhận phiên bản tương thích hoặc đăng nhập CLI. Thư mục dự án hiện chưa là Git repository.

Khi được phép coding: chọn Python được FastAPI/dependency hỗ trợ, tạo virtualenv; cài và khóa phiên bản FastAPI, server ASGI, HTTP client, dotenv, pytest; chuẩn bị Chart.js; tạo Git, .gitignore và .env.example không có khóa; cấu hình cổng local; script khởi tạo SQLite và lệnh chạy/test. Không cần Node backend hoặc database server. Ghi phiên bản và hướng dẫn tái lập sau khi thực sự chạy thành công.

## 8. Điểm cần xác minh trước coding phần phụ thuộc

| ID | Câu hỏi / bằng chứng cần | Chặn phần nào |
|---|---|---|
| Q-01 | Location có nhiều sensor thì metadata/độ phủ thực tế ra sao? Chạy mẫu để xác nhận phương án lựa chọn | Adapter OpenAQ và lựa chọn sensor |
| Q-02 | /hours trả period căn giờ nào; địa điểm có offset lẻ/DST ghép thế nào? Cần ba dòng đối chiếu | Chuẩn hóa, join, aggregation |
| Q-03 | Cờ chất lượng, giá trị âm và coverage bất thường có ý nghĩa gì trên response mẫu? | Lọc hợp lệ và tính completeness |
| Q-04 | Khoảng gần hiện tại được archive đáp ứng tới đâu; chọn dataset nào khi chồng lấn Forecast? | Lịch sử sát hiện tại và provenance |
| Q-05 | Phân trang, location metadata và lỗi thực tế còn thiếu response xuất ra | Chứng nhận tích hợp, không chặn viết test fixture |

Các mục này không được âm thầm coi là đã chốt. Khung giao diện, môi trường và test độc lập có thể làm trước; việc cần xác minh được đưa vào C00 trong kế hoạch.
