# BÁO CÁO BƯỚC 3 — PHÂN TÍCH YÊU CẦU VÀ THIẾT KẾ HỆ THỐNG

**Đề tài:** Website theo dõi thời tiết và chất lượng không khí theo địa điểm.  
**Ngày:** 18/10/2026. **Trạng thái:** Bản thiết kế v0.1 — chờ góp ý.  
**Phạm vi:** Tài liệu thiết kế, không triển khai code hoặc schema SQL.

## 1. Mục tiêu và phạm vi thiết kế

Website chạy local phục vụ người dân xem khu vực đang sống và người du lịch tham khảo địa điểm sắp đến. Một người thực hiện, ưu tiên luồng đơn giản, dễ demo và giải thích.

Người dùng chọn một trạm trong danh sách OpenAQ. Hệ thống lấy PM2.5 của trạm và dùng tọa độ trạm để lấy nhiệt độ, độ ẩm từ Open-Meteo. Dữ liệu được lưu SQLite, hiển thị giá trị mới nhất và lịch sử trên dashboard.

| Bắt buộc | Chưa đưa vào bản này |
|---|---|
| Danh sách, tìm kiếm, lọc múi giờ, chọn thời gian | Bản đồ, tự tìm trạm gần tọa độ |
| Cập nhật thủ công, lưu và xem lại dữ liệu | Scheduler thu thập tự động |
| Một chart nhiệt độ/độ ẩm/PM2.5, giờ/ngày/tháng | So sánh nhiều trạm, tương quan |
| Thống kê, độ đầy đủ, thông báo lỗi và nguồn | Tài khoản, CSV, cảnh báo sức khỏe |
| Chạy local, bảo vệ API key | Triển khai Internet bắt buộc |

Không cam kết mọi thành phố đều có trạm hoặc dữ liệu đầy đủ. Thời tiết Open-Meteo là dữ liệu mô hình/lưới theo tọa độ, không phải phép đo tại thiết bị OpenAQ. “Mới nhất” là mới nhất nguồn có, không mặc định là hôm nay.

## 2. Use case và mô tả chức năng

### 2.1. Tác nhân

- **Người dùng:** tìm trạm, chọn khoảng ngày, cập nhật và xem kết quả; không cần đăng nhập.
- **OpenAQ:** nguồn danh mục trạm, cảm biến và PM2.5.
- **Open-Meteo:** nguồn nhiệt độ và độ ẩm.

Sơ đồ dưới biểu diễn tác nhân và các use case bên trong ranh giới website; các đường nối là quan hệ tham gia, không phải thứ tự thao tác.

```mermaid
flowchart LR
    U[Người dùng]
    AQ[OpenAQ]
    OM[Open-Meteo]
    subgraph WEB[Website theo dõi thời tiết và chất lượng không khí]
        UC1([UC01 Đồng bộ danh mục trạm])
        UC2([UC02 Tìm kiếm và lọc trạm])
        UC3([UC03 Xem chi tiết và chọn thời gian])
        UC4([UC04 Cập nhật dữ liệu])
        UC5([UC05 Xem biểu đồ và thống kê])
        UC6([UC06 Xem lại dữ liệu đã lưu])
    end
    U --- UC1
    U --- UC2
    U --- UC3
    U --- UC4
    U --- UC5
    U --- UC6
    AQ --- UC1
    AQ --- UC4
    OM --- UC4
```

### 2.2. Đặc tả use case

| ID | Điều kiện đầu vào | Luồng chính | Kết quả / ngoại lệ |
|---|---|---|---|
| UC01 | Backend chạy, cấu hình OpenAQ hợp lệ | Bấm cập nhật danh mục → tải từng trang → lưu metadata | Danh sách được cập nhật; lỗi giữa chừng giữ phần đã tải và báo danh mục chưa đầy đủ |
| UC02 | Có danh mục cục bộ | Nhập tên trạm/địa phương/quốc gia → lọc múi giờ → chuyển trang | Kết quả phù hợp; không có thì hiển thị danh sách rỗng, không báo lỗi hệ thống |
| UC03 | Chọn location tồn tại | Mở chi tiết → xem thông tin → chọn ngày đầu/cuối, mặc định bảy ngày gồm hôm nay | Chart/thống kê dùng cùng khoảng; ngày sai bị chặn và giải thích |
| UC04 | Location có tọa độ; khoảng ngày hợp lệ | Bấm cập nhật → tạo job → gọi hai nguồn → kiểm tra → lưu → tải lại kết quả | Hoàn thành, một phần hoặc thất bại; lỗi không xóa dữ liệu cũ |
| UC05 | Đã chọn location và thời gian | Xem chart → chuyển giờ/ngày/tháng → bật/tắt chỉ số → xem thống kê | Ba thang đo rõ, thiếu để trống; kỳ chưa tải có nhãn riêng |
| UC06 | SQLite đã có dữ liệu | Mở lại website/trạm → đọc dữ liệu đã lưu | Không tự gọi API ngoài; mất mạng vẫn xem dữ liệu cũ khi backend local chạy |

UC04 là luồng trung tâm. Người dùng không cần cập nhật lại chỉ để đổi chế độ chart. Việc chọn ngày mới không tự tải lịch sử; nếu chưa có dữ liệu, giao diện mời bấm cập nhật.

### 2.3. Liên kết với yêu cầu đã chốt

| Chức năng trong đề cương | Use case / phần thiết kế |
|---|---|
| F01–F03: danh mục, tìm kiếm, múi giờ | UC01–02, màn hình danh sách |
| F04–F07: thời gian, thu thập, cập nhật, lưu trữ | UC03–04, UC06, job và SQLite |
| F08–F11: latest, chart, tổng hợp, thống kê | UC03, UC05, dashboard và API đọc |
| F12–F13: trạng thái thiếu, lỗi | Mục 4.4 và 6 |
| F14: chạy local | Kiến trúc mục 3; cài đặt và kiểm chứng ở bước 4 trở đi |

## 3. Sơ đồ hệ thống và luồng xử lý

### 3.1. Kiến trúc đề xuất

```mermaid
flowchart TB
    U[Trình duyệt người dùng]
    subgraph LOCAL[Máy local]
        FE[HTML CSS JavaScript và Chart.js]
        API[FastAPI - API nội bộ]
        JOB[Điều phối tác vụ cập nhật]
        AD[Adapter OpenAQ và Open-Meteo]
        N[Kiểm tra và chuẩn hóa dữ liệu]
        R[Đọc dữ liệu và tính thống kê]
        DB[(SQLite)]
        ENV[Cấu hình bí mật ở backend]
    end
    AQ[OpenAQ API]
    OM[Open-Meteo API]
    U --> FE
    FE <-->|HTTP JSON cùng origin| API
    API --> JOB
    JOB --> AD
    ENV --> AD
    AD <-->|HTTPS| AQ
    AD <-->|HTTPS| OM
    AD --> N
    N --> DB
    JOB --> DB
    API --> R
    DB --> R
    R --> API
```

FastAPI phục vụ giao diện và API tại cùng địa chỉ localhost. Frontend không gọi OpenAQ trực tiếp, không nhận API key. Bản local dùng một tiến trình backend và một tác vụ ghi/cập nhật tại một thời điểm; chưa cần Redis hay hệ thống hàng đợi riêng.

### 3.2. Luồng cập nhật dữ liệu

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant UI as Dashboard
    participant API as FastAPI
    participant J as Tác vụ cập nhật
    participant S as Hai nguồn API
    participant DB as SQLite
    U->>UI: Chọn trạm, ngày và bấm Cập nhật
    UI->>API: POST /api/updates
    API->>API: Kiểm tra input và tác vụ đang chạy
    API->>DB: Tạo job pending
    API-->>UI: 202 và job_id
    API->>J: Khởi chạy tác vụ
    loop Từng nguồn, đoạn ngày và trang dữ liệu
        J->>S: Gọi API theo tọa độ hoặc sensor
        S-->>J: JSON hoặc lỗi
        J->>J: Kiểm tra đơn vị, thời gian, giá trị
        J->>DB: Upsert dữ liệu và trạng thái đoạn tải
    end
    J->>DB: completed / partial / failed
    UI->>API: GET /api/jobs/{job_id}
    API-->>UI: Trạng thái và lỗi an toàn
    UI->>API: GET series, statistics, latest
    API->>DB: Đọc dữ liệu đã lưu
    DB-->>API: Các bản ghi và provenance
    API-->>UI: JSON để hiển thị
    UI-->>U: Chart, thống kê, thông báo kết quả
```

UI hỏi trạng thái job mỗi hai giây trong khi đang chạy rồi dừng khi kết thúc; đây không phải lịch thu thập dữ liệu tự động. Một nguồn lỗi không ngăn nguồn còn lại được lưu. Response rỗng nhưng hợp lệ được ghi nhận là đã tải và không có dữ liệu, khác với request thất bại.

## 4. Phác thảo giao diện

### 4.1. Định hướng trình bày

Hai màn hình, giao diện nền tối theo mẫu chart người dùng đã gửi. Nền xanh đen, các khối màu xám xanh; chữ sáng. Nhiệt độ xanh cyan, độ ẩm tím, PM2.5 cam. Màu đường biểu đồ không mang ý nghĩa đánh giá sức khỏe.

Các nội dung trong ngoặc vuông dưới đây là placeholder, không phải dữ liệu API thật.

### 4.2. Màn hình A — Danh sách địa điểm

```text
┌────────────────────────────────────────────────────────────────────────┐
│ WEATHER & AIR                         [Cập nhật danh mục]              │
│ Theo dõi thời tiết và chất lượng không khí theo địa điểm                │
├────────────────────────────────────────────────────────────────────────┤
│ Tìm trạm / địa phương / quốc gia [.................................]   │
│ Múi giờ [Tất cả                 v]                                      │
│ Từ ngày [dd/mm/yyyy]  Đến ngày [dd/mm/yyyy]  [Áp dụng]                   │
│ Danh mục: [đã tải / chưa đầy đủ] — cập nhật lúc [thời gian]              │
├───────────────────┬──────────┬───────────────────┬─────────────┬───────┤
│ Trạm / địa phương │ Quốc gia │ Múi giờ           │ Dữ liệu     │       │
├───────────────────┼──────────┼───────────────────┼─────────────┼───────┤
│ [Trạm A]          │ [VN]     │ [IANA, UTC+...]   │ Đầy đủ      │ [Xem] │
│ [Trạm B]          │ [JP]     │ [IANA, UTC+...]   │ Có thiếu    │ [Xem] │
│ [Trạm C]          │ [AU]     │ [IANA, UTC+...]   │ Chưa kiểm tra│ [Xem]│
├───────────────────┴──────────┴───────────────────┴─────────────┴───────┤
│ Kết quả trong danh mục đã tải      [Trước]  Trang [1]  [Sau]             │
│ Nhãn dữ liệu áp dụng cho khoảng ngày đã chọn; không phải chỉ số AQI.   │
└────────────────────────────────────────────────────────────────────────┘
```

Tìm kiếm không phân biệt chữ hoa/thường, tìm chuỗi con trên tên trạm, địa phương nếu có và mã/tên quốc gia. Không có địa phương thì hiện “Chưa có thông tin”, không tự đoán thành phố. Lọc IANA chính xác; nhãn offset gắn với ngày đang chọn, không dùng offset cố định cho vùng DST.

Phân trang mặc định 20 trạm. Đổi bộ lọc quay về trang 1. Danh sách chỉ dùng trạng thái đã kiểm tra trong SQLite cho khoảng yêu cầu; không tự gọi lịch sử tất cả trạm để tô màu.

### 4.3. Màn hình B — Dashboard chi tiết

```text
┌────────────────────────────────────────────────────────────────────────┐
│ [← Danh sách]  [Tên trạm] — [Địa phương / Quốc gia]                     │
│ Tọa độ [...] | Múi giờ [...] | Sensor PM2.5 [...] | Nguồn [...]         │
├────────────────────────────────────────────────────────────────────────┤
│ Từ [dd/mm/yyyy]  Đến [dd/mm/yyyy] [Xem dữ liệu đã lưu] [Cập nhật]       │
│ Trạng thái: [Đang tải / Hoàn thành / Một phần / Thất bại]               │
│ [Thông báo nguồn lỗi hoặc dữ liệu chưa được kiểm tra]                  │
├───────────────────────┬───────────────────────┬────────────────────────┤
│ NHIỆT ĐỘ MỚI NHẤT     │ ĐỘ ẨM MỚI NHẤT        │ PM2.5 MỚI NHẤT         │
│ [giá trị] °C          │ [giá trị] %           │ [giá trị] µg/m³        │
│ [thời điểm, nguồn]    │ [thời điểm, nguồn]    │ [thời điểm, nguồn]     │
├───────────────────────┴───────────────────────┴────────────────────────┤
│ LỊCH SỬ TRONG KHOẢNG ĐÃ CHỌN                 [Giờ] [Ngày] [Tháng]     │
│ [✓ Nhiệt độ — cyan] [✓ Độ ẩm — tím] [✓ PM2.5 — cam]                   │
│ °C                 MỘT BIỂU ĐỒ BA ĐƯỜNG                      %  µg/m³ │
│ │       Đường có khoảng trống khi thiếu điểm; tooltip có đơn vị       │
│ └────────────────────── Thời gian địa phương ──────────────────────── │
├───────────┬──────────┬────────────┬──────────┬──────────────────────────┤
│ Chỉ số    │ Min      │ Trung bình │ Max      │ Giờ hợp lệ / kỳ vọng (%) │
│ Nhiệt độ  │ [...]    │ [...]      │ [...]    │ [...]                    │
│ Độ ẩm     │ [...]    │ [...]      │ [...]    │ [...]                    │
│ PM2.5     │ [...]    │ [...]      │ [...]    │ [...]                    │
├───────────┴──────────┴────────────┴──────────┴──────────────────────────┤
│ Độ đầy đủ: [nhãn và diễn giải] | Tải lúc [...] | Nguồn / giấy phép      │
└────────────────────────────────────────────────────────────────────────┘
```

Ba thẻ latest độc lập với khoảng lịch sử đang xem, có tiêu đề phân biệt rõ. Nút cập nhật tải lịch sử đã chọn và cập nhật latest; thời điểm mỗi thẻ hiển thị riêng. Chart dùng trục nhiệt độ bên trái, độ ẩm bên phải, PM2.5 ở trục phải thứ hai. Tooltip hiển thị giờ địa phương kèm offset để phân biệt giờ trùng khi DST.

Trên điện thoại: bộ lọc và ba thẻ xếp dọc; bảng và chart được cuộn ngang trong vùng riêng, không làm tràn toàn trang. Mỗi màu có nhãn chữ; nút bật/tắt chỉ số hỗ trợ xem đường riêng khi chart dày.

### 4.4. Trạng thái giao diện

| Trạng thái | Cách hiển thị và hành động |
|---|---|
| Chưa tải | “Chưa kiểm tra khoảng này” và nút cập nhật |
| Đang tải | Hiện tiến độ theo nguồn/đợt; khóa nút gửi trùng, vẫn đọc được dữ liệu cũ |
| Đủ dữ liệu | Nhãn xanh; cả ba chỉ số có giá trị hợp lệ ở mọi giờ kỳ vọng |
| Thiếu một số giờ | Nhãn vàng; từng chỉ số vẫn có ít nhất một điểm hợp lệ |
| Thiếu toàn bộ một chỉ số | Nhãn xám, nêu chỉ số thiếu; cho xem phần còn lại |
| Nguồn lỗi / tải dở | Nhãn lỗi/một phần riêng; không dùng xám để kết luận nguồn không có dữ liệu |
| Không có kết quả tìm kiếm | Giữ bộ lọc, gợi ý đổi tên hoặc múi giờ |
| Không có giờ hoàn tất trong khoảng | “Chưa có giờ hoàn tất để đánh giá”; coverage null, không chia cho 0 |

Màu đánh giá chỉ dùng khi khoảng đã được tải đủ trang cho các nguồn cần thiết. Luôn ghi thời điểm kiểm tra; lần cập nhật thất bại không che mất trạng thái cũ nhưng phải có cảnh báo rõ đang xem dữ liệu cũ.

## 5. Thiết kế dữ liệu SQLite

### 5.1. Dữ liệu trực tiếp và dữ liệu lưu

API ngoài chỉ được gọi khi người dùng cập nhật danh mục hoặc dữ liệu. Metadata, chuỗi giờ, latest, trạng thái tải và lỗi an toàn được lưu SQLite. Chart và thống kê đọc từ SQLite, tính khi truy vấn; chưa lưu bảng tổng hợp ngày/tháng để tránh lệch kết quả khi dữ liệu nguồn được sửa.

### 5.2. Sơ đồ quan hệ thực thể

```mermaid
erDiagram
    LOCATIONS ||--o{ SENSORS : contains
    LOCATIONS ||--o{ WEATHER_HOURLY : has
    SENSORS ||--o{ PM25_HOURLY : measures
    LOCATIONS ||--o{ LATEST_VALUES : has
    LOCATIONS o|--o{ UPDATE_JOBS : targets
    UPDATE_JOBS ||--o{ FETCH_SEGMENTS : tracks
    UPDATE_JOBS ||--o{ FETCH_ERRORS : records
    UPDATE_JOBS ||--o| CATALOG_SYNC : catalog_progress
```

Job cập nhật danh mục không có location; job dữ liệu có một location. Quan hệ sensor lựa chọn và provenance được mô tả trong bảng dưới, không suy ra mọi latest đều có sensor OpenAQ.

### 5.3. Từ điển dữ liệu logic

Ký hiệu: PK là khóa chính, FK là khóa liên kết, UNIQUE là bộ giá trị không được trùng. Đây là thiết kế, chưa phải lệnh tạo bảng. Thời gian dùng chuỗi ISO 8601 UTC, số đo dùng REAL, ID nguồn dùng INTEGER, cờ dùng INTEGER 0/1; trường JSON được lưu TEXT nếu cần.

| Bảng | Trường chính và kiểu dự kiến | Khóa / ràng buộc |
|---|---|---|
| locations | id INTEGER; name TEXT; locality TEXT nullable; country_code/name TEXT; latitude/longitude REAL; timezone TEXT nullable; provider/license TEXT nullable; fetched_at TEXT | PK id là location ID OpenAQ; tọa độ hợp lệ; thiếu timezone thì không cho chọn ngày địa phương trước khi bổ sung quy tắc |
| sensors | id INTEGER; location_id INTEGER; parameter TEXT; unit TEXT; first_at/last_at TEXT nullable; fetched_at TEXT | PK id; FK location_id; chọn PM2.5 theo metadata, không theo tên hiển thị đơn thuần |
| weather_hourly | id INTEGER; location_id INTEGER; observed_at_utc TEXT; temperature_c/humidity_pct REAL nullable; dataset TEXT; source_grid_lat/lon REAL; quality_status TEXT; fetched_at TEXT | PK id; FK location_id; UNIQUE(location_id, observed_at_utc, dataset) |
| pm25_hourly | id INTEGER; sensor_id INTEGER; period_start/end_utc TEXT; raw_value REAL nullable; raw_unit TEXT; value_ug_m3 REAL nullable; flags_json TEXT nullable; quality_status TEXT; fetched_at TEXT | PK id; FK sensor_id; UNIQUE(sensor_id, period_start_utc, period_end_utc); period_end > period_start |
| latest_values | id INTEGER; location_id INTEGER; metric TEXT; source TEXT; series_key TEXT; sensor_id INTEGER nullable; value REAL nullable; unit TEXT; observed_at_utc TEXT; fetched_at TEXT | PK id; FK location_id và sensor_id nếu có; UNIQUE(location_id, metric, source, series_key); series_key bắt buộc để tránh khóa trùng có NULL |
| update_jobs | id TEXT; kind TEXT; location_id/sensor_id INTEGER nullable; request_start/end_utc TEXT nullable; status TEXT; source_status_json TEXT; started_at/finished_at TEXT nullable; inserted/updated/error_count INTEGER | PK id; FK location/sensor; kind=catalog hoặc data; data job ghi sensor được chọn để truy vết |
| fetch_segments | id INTEGER; job_id TEXT; source TEXT; dataset_or_sensor TEXT; start/end_utc TEXT; page_cursor INTEGER; status TEXT; fully_fetched INTEGER; row_count INTEGER | PK id; FK job_id; UNIQUE(job_id, source, dataset_or_sensor, start_utc, end_utc); chỉ fully_fetched khi hết trang |
| fetch_errors | id INTEGER; job_id TEXT; source TEXT; error_code TEXT; http_status INTEGER nullable; safe_message TEXT; occurred_at TEXT | PK id; FK job_id; không lưu key/header hoặc raw exception chứa secret |
| catalog_sync | job_id TEXT; last_page INTEGER; fetched_count INTEGER; complete INTEGER; updated_at TEXT | PK/FK job_id; ghi tiến độ danh mục, không giả định trang đầu là toàn bộ danh sách |

Chỉ mục dự kiến: sensors(location_id); weather(location_id, observed_at_utc); pm25(sensor_id, period_start_utc); jobs(location_id, started_at); segments(job_id). Tên cột triển khai có thể chuẩn hóa ở bước coding nhưng không thay ý nghĩa dữ liệu.

### 5.4. Chống trùng và cập nhật

- Cùng khóa nghiệp vụ thì cập nhật bản ghi hiện có, không thêm bản sao; giá trị được nguồn sửa có thể cập nhật sau khi kiểm tra hợp lệ.
- Không dùng location + giờ làm khóa PM2.5 vì một location có nhiều sensor. Không trộn nhiều sensor thành một đường mà không ghi rõ lựa chọn.
- Không xóa dữ liệu hợp lệ cũ vì request mới lỗi hoặc parse thất bại. Giá trị nguồn mới là null cần lưu dấu vết và quy tắc thay thế rõ, không âm thầm lấy giá trị cũ làm mới.
- Không tự xóa lịch sử sau 30 ngày. Không lưu secret vào database. Dữ liệu commit theo đoạn trong transaction ngắn; lỗi một đoạn không làm mất đoạn đã hoàn tất.

## 6. Quy tắc xử lý và quyết định thiết kế

| ID | Phương án đề xuất |
|---|---|
| D01 — Chọn sensor | Chỉ xét PM2.5 có đơn vị hỗ trợ và thời gian hoạt động giao khoảng yêu cầu; ưu tiên last_at mới hơn, hòa thì ID nhỏ hơn. Nếu metadata không đủ thì báo chưa xác định, không chọn ngẫu nhiên. Không tự đổi sensor giữa các giờ |
| D02 — Khoảng thời gian | Ngày nhập hiểu theo timezone location; từ đầu ngày bắt đầu đến đầu ngày sau ngày kết thúc, đầu bao gồm/cuối không bao gồm. Mặc định hôm nay và sáu ngày trước; chỉ đánh giá các giờ đã kết thúc |
| D03 — Ghép giờ | Lưu UTC và period gốc. Chỉ ghép trực tiếp các giờ có cùng mốc UTC khi PM2.5 thực sự là khoảng một giờ căn giờ. Không tự làm tròn period lệch hoặc nội suy; trường hợp chưa hỗ trợ trả cảnh báo rõ |
| D04 — Đơn vị/giá trị | Đích °C, %, µg/m³. Đơn vị lạ chưa có phép đổi đã xác minh thì không đưa vào chart như thể đúng đơn vị. PM2.5 âm, độ ẩm ngoài 0–100, số không hữu hạn bị đánh dấu không hợp lệ; nhiệt độ âm vẫn hợp lệ |
| D05 — Thiếu dữ liệu | null không phải 0; không nối đường qua điểm thiếu; phân biệt chưa tải, đã tải không có, dữ liệu không hợp lệ và lỗi nguồn |
| D06 — Tổng hợp | Trung bình ngày/tháng từ các điểm giờ hợp lệ của từng chỉ số; không lấy trung bình không trọng số của trung bình ngày. Bảng min/avg/max luôn dựa trên dữ liệu giờ trong khoảng chọn |
| D07 — Độ đầy đủ | valid_count / expected_count ×100; số giờ theo khoảng UTC thực, tính DST và offset. expected_count=0 thì coverage=null; tải chưa đủ trang thì coverage nếu có chỉ là tạm tính, không kết luận màu |
| D08 — Tần suất/cache | Chỉ cập nhật bằng nút; đọc lại SQLite khi xem/chuyển chart. Lịch sử chia đoạn bảy ngày và phân trang; không tải tất cả trạm hoặc toàn bộ lịch sử khi mở trang |
| D09 — Lỗi và retry | Timeout 30 giây; tối đa hai lần retry cho mạng/5xx, chờ 2 rồi 5 giây. Không retry lỗi xác thực/input. 429 chờ theo nguồn nếu trong ngân sách 60 giây, nếu vượt thì kết thúc phần tải đó và hướng dẫn thử lại sau |
| D10 — Tác vụ/DB | Một job đang hoạt động; yêu cầu giống hệt trả job hiện có, yêu cầu khác trả 409. SQLite busy timeout đề xuất 5 giây; lỗi ghi phải báo lỗi. Sau restart job chưa kết thúc thành interrupted |
| D11 — Bảo mật | Bind localhost, cùng origin; key chỉ ở backend/.env. Log và response dùng lỗi đã loại secret; không trả raw upstream body có thông tin nhạy cảm |

**Ví dụ kiểm tra thiết kế:** bốn giờ có giá trị 10, 20, null, 30 → min=10, avg=20, max=30, valid_count=3, expected_count=4, coverage=75%. Đây là số liệu minh họa, không phải kết quả khảo sát API.

**Các điểm vẫn cần mẫu API thực trước coding phần phụ thuộc:** period giờ và offset lẻ/DST; ý nghĩa cờ chất lượng; lựa chọn giữa nhiều sensor; nguồn Open-Meteo cho các ngày sát hiện tại và ưu tiên dataset khi chồng lấn. Giữ provenance, không đếm hai dataset thành hai điểm của cùng giờ. Các quyết định D01–D11 là đề xuất để người dùng duyệt, không biến kết quả khảo sát chưa đủ thành dữ kiện đã xác minh.

## 7. Mô tả API nội bộ

### 7.1. Quy ước chung

Base URL dự kiến: http://127.0.0.1:8000. Tất cả đường dẫn dưới đây là thiết kế, chưa tồn tại để gọi thử. JSON dùng snake_case; UTC có hậu tố Z; value không có là null. GET chỉ đọc SQLite, không kích hoạt tải nguồn ngoài.

Ngày đầu/cuối phải được gửi cùng nhau, đúng YYYY-MM-DD, start_date ≤ end_date, không chọn ngày tương lai theo timezone location. page ≥1; page_size mặc định 20, tối đa 100. Lịch sử dài được chia đợt, không tự giới hạn toàn bộ lịch sử chỉ còn bảy ngày. Không chấp nhận URL nguồn tùy ý từ frontend.

### 7.2. Danh sách endpoint

| Method / đường dẫn | Input | Output chính / HTTP |
|---|---|---|
| GET /api/health | Không | 200: status; không lộ cấu hình bí mật |
| POST /api/catalog/refresh | Không | 202: job_id, status, status_url |
| GET /api/locations | q, timezone, start_date, end_date, page, page_size | 200: items, total, page, page_size, catalog_complete; mỗi item có coverage_state theo khoảng hoặc unknown |
| GET /api/locations/{id} | location ID | 200: metadata, sensors, timezone, nguồn; 404 nếu không có |
| POST /api/updates | Body location_id, start_date, end_date | 202: job_id, status, status_url; data job tải lịch sử và làm mới latest |
| GET /api/jobs/{id} | job ID | 200: kind, status, source_status, segments_done, segments_total nếu biết, counts, errors an toàn |
| GET /api/locations/{id}/latest | location ID | 200: metrics; mỗi metric có value, unit, observed_at_utc, source, fetched_at; không phụ thuộc khoảng lịch sử |
| GET /api/locations/{id}/series | start_date, end_date, interval=hour/day/month | 200: location_id, sensor_id, timezone, range, interval, units, points, fetch_state, coverage_state, warnings |
| GET /api/locations/{id}/statistics | start_date, end_date | 200: mỗi metric có min, avg, max, valid_count, expected_count, coverage_percent; kèm fetch_state |

Danh mục múi giờ cho bộ lọc lấy từ metadata cục bộ; đề xuất GET /api/locations trả thêm available_timezones là các IANA khác nhau trong toàn bộ danh mục đã tải, không chỉ trang hiện tại. Thông tin này không khẳng định danh mục toàn cầu đã tải xong.

### 7.3. Cấu trúc response và trạng thái

| Response | Cấu trúc thống nhất |
|---|---|
| Tạo job | job_id: chuỗi; status: pending/running; status_url: đường dẫn nội bộ |
| Một điểm chart | period_start_utc, period_end_utc, temperature_c, humidity_pct, pm25_ug_m3; ngày/tháng thêm valid_count và expected_count theo chỉ số |
| Series | points sắp thời gian tăng dần; dùng null cho chỉ số thiếu; units cố định; warnings giải thích nguồn/period chưa hỗ trợ |
| Latest | metrics.temperature / humidity / pm25; mỗi mục có thời điểm riêng; chưa có thì value và observed_at là null |
| Lỗi | error.code, error.message, error.details an toàn, error.request_id để đối chiếu log |

status của job gồm pending, running, completed, partial, failed, interrupted. completed có nghĩa request/ghi dữ liệu hoàn thành, **không có nghĩa đủ mọi giờ**. coverage_state riêng gồm complete, incomplete, missing_metric, unknown, no_completed_hours. fetch_state riêng gồm not_requested, in_progress, completed, partial, failed; không gộp hai loại trạng thái.

| HTTP nội bộ | Trường hợp |
|---|---|
| 200 | Đọc thành công, kể cả danh sách rỗng hoặc series thiếu có metadata giải thích |
| 202 | Tác vụ đã được tiếp nhận, chưa hoàn tất |
| 404 | Không tồn tại location/job trong hệ thống |
| 409 | Có tác vụ khác đang chạy hoặc metadata chưa đủ để xử lý yêu cầu |
| 422 | Sai ngày, enum, page, tọa độ/input không hợp lệ |
| 500/503 | Lỗi nội bộ/lưu trữ hoặc dịch vụ tạm không sẵn sàng, thông báo đã làm sạch |

Lỗi OpenAQ 401/403/429 trong job lưu ở source_status/errors, không trả thành yêu cầu người dùng website đăng nhập. HTTP 200 khi đọc job failed chỉ có nghĩa đọc trạng thái thành công; UI phải đọc trường status. Backend phải chuẩn hóa cả lỗi validation về cùng cấu trúc lỗi dự kiến.

## 8. Kết quả của bước 3 và nội dung chờ góp ý

| Yêu cầu đầu ra | Vị trí trong báo cáo |
|---|---|
| Use case và mô tả chức năng | Mục 2: sơ đồ tác nhân/use case, sáu luồng và liên kết F01–F14 |
| Sơ đồ hệ thống | Mục 3: kiến trúc và sequence cập nhật |
| Phác thảo giao diện | Mục 4: danh sách, dashboard, responsive và trạng thái |
| Thiết kế dữ liệu | Mục 5–6: ERD, bảng/khóa/quan hệ, lưu trữ và quy tắc xử lý |
| API nội bộ | Mục 7: endpoint, input/output, validation và mã lỗi |

Đã chuẩn bị đủ năm nhóm đầu ra ở mức bản thiết kế đề xuất. Chưa có website chạy, schema SQL hay kết quả kiểm thử sản phẩm. Các sơ đồ dùng Mermaid và wireframe văn bản để nằm gọn trong một file; chưa render thành ảnh trong phiên này.

Ưu tiên góp ý: bố cục hai màn hình; màu và ba trục chart; cách hiển thị dữ liệu thiếu; quy tắc chọn sensor; tên trường và response API. Sau khi duyệt thiết kế, bước tiếp theo là chuẩn bị môi trường và thực hiện task coding/test, đồng thời xác minh các điểm API còn thiếu trước phần triển khai phụ thuộc.

Tài liệu đầu vào: [overview](project_overview.md), [đề cương](de_cuong_do_an.md), [khảo sát API](khao_sat_api.md), [thiết kế sơ bộ](thiet_ke_he_thong.md). Báo cáo này bổ sung bản thiết kế tập trung để góp ý, không tự thay đổi trạng thái duyệt các tài liệu khác.
