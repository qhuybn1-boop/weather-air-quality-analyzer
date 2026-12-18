# Báo cáo ngắn: Chuẩn bị đồ án

Ngày 16/10/2026. Phạm vi phiên: tài liệu và khảo sát đọc; chưa coding.

## Đã hoàn thiện

- Đồng bộ overview với phạm vi mới: chọn trạm OpenAQ, dùng tọa độ lấy thời tiết Open-Meteo; ba chỉ số nhiệt độ, độ ẩm, PM2.5; local, SQLite và cập nhật thủ công.
- Phân biệt chức năng bắt buộc/mở rộng, đối tượng, luồng sử dụng và tiêu chí nghiệm thu.
- Lập bảng endpoint, tham số, cấu trúc response cần kiểm tra, xác thực, hạn mức, nguồn tài liệu và sổ trạng thái bằng chứng API.
- Soạn thiết kế kiến trúc, use case, phác thảo giao diện, mô hình dữ liệu logic và API nội bộ; đề xuất chính sách lỗi/bảo mật, tổng hợp, dữ liệu thiếu và chống trùng.
- Lập task C00–C10 theo tuần, điều kiện phụ thuộc, lệnh test dự kiến, 16 tình huống kiểm thử và quy trình lưu evidence/duyệt Done.
- Kiểm tra hiện diện Python, Git và Postman. Phát hiện thư mục chưa là Git repository; chưa kiểm chứng phiên bản hoặc môi trường chạy sản phẩm.

## Chưa được phép coi là hoàn thành

- Không chạy lại API có xác thực trong phiên này; chưa có response/evidence xuất vào repo. Kết quả từ hội thoại được ghi rõ mức bằng chứng. PAG-02/PAG-03 vẫn Skipped theo yêu cầu trước, không được đánh Pass.
- Chưa chốt bằng kiểm chứng thực tế cách chọn nhiều sensor, căn period giờ, cờ chất lượng và kết hợp nguồn thời tiết sát hiện tại. Đã đưa thành Q-01–05 và task C00.
- Chưa cài dependency, tạo Git, .env, database/schema SQL, backend, frontend hoặc chạy test sản phẩm. Bước chuẩn bị môi trường mới có kế hoạch, chưa phải hệ thống chạy được.

## Trạng thái theo quy trình chín bước

| Bước | Trạng thái |
|---|---|
| 1. Đề tài/phạm vi | Đã có tài liệu cập nhật, chờ người dùng duyệt |
| 2. Khảo sát API | Có khảo sát và một phần kết quả lịch sử; thiếu evidence kiểm chứng đầy đủ |
| 3. Phân tích/thiết kế | Đã có bản thiết kế đề xuất; còn Q-01–05 trước phần coding phụ thuộc |
| 4. Môi trường | Đã kiểm tra công cụ hiện diện và lập kế hoạch; chưa cài/cấu hình |
| 5–6. Backend/frontend | Chưa thực hiện |
| 7. Kiểm thử | Đã thiết kế test; chưa chạy test sản phẩm |
| 8–9. Đóng gói/bảo vệ | Đã đưa vào kế hoạch, chưa thực hiện |

## Bước tiếp theo

Duyệt phạm vi và thiết kế; bắt đầu C00/C01 khi cho phép coding. Chỉ nghiệm thu tích hợp sau khi có response mẫu thực và kiểm thử. Lịch tuần là đề xuất, cần đối chiếu ngày nộp chính thức.

Tài liệu: [overview](project_overview.md), [khảo sát API](khao_sat_api.md), [thiết kế](thiet_ke_he_thong.md), [kế hoạch coding/test](ke_hoach_coding_test.md). Giữ nguyên [hướng dẫn Postman](huong_dan_test_api.md).


## Rà soát tuân thủ framework — 21/11/2026

Đối chiếu mã nguồn và bản chạy local tại `D:\1. Project 1` với [bảng công nghệ trong đề cương](de_cuong_do_an.md#5-công-nghệ-và-kiến-trúc-dự-kiến). Phần chuẩn bị ngày 16/10 ở trên là mốc lịch sử. **Kết luận hôm nay: 4/6 hạng mục đúng lựa chọn công nghệ. Hai hạng mục đã có chức năng tương ứng nhưng dùng công nghệ khác dự kiến.**

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Thu thập, chuẩn hóa, thống kê bằng Python | Đúng lựa chọn | `backend.py` dùng `httpx` gọi OpenAQ và Open-Meteo, kiểm tra giá trị, chuẩn hóa giờ UTC, ghép chuỗi và tính min, trung bình, max, tỷ lệ dữ liệu. Bộ kiểm thử xác nhận cách tính trên giờ hợp lệ và xử lý giờ thiếu. |
| Backend FastAPI | Đúng lựa chọn | `backend.py` phục vụ trang chủ và API local qua Uvicorn. Các API tìm/lọc trạm, cập nhật, truy vấn chuỗi và lịch sử lần tải chạy đạt qua HTTP trong chế độ demo. |
| Lưu trữ SQLite | Đúng lựa chọn | Có các bảng `station`, `metric`, `measurement`, `fetch_run` để lưu metadata, phép đo và lịch sử tải. Ràng buộc duy nhất theo trạm, chỉ số và giờ UTC chống trùng. Kiểm thử cập nhật lặp và ghi đè đạt. Hai tệp SQLite đều trả `ok` khi chạy `PRAGMA quick_check` ở chế độ chỉ đọc. |
| Giao diện HTML, CSS, JavaScript thuần | Đúng lựa chọn | `frontend.html` có danh sách phân trang, tìm kiếm, lọc theo múi giờ IANA, chọn khoảng ngày, dashboard và lịch sử tải. Lọc theo múi giờ chạy đạt ở API. Tiêu chí F03 còn thiếu phần hiển thị độ lệch UTC bên cạnh tên múi giờ. |
| Biểu đồ Chart.js | Lệch lựa chọn công nghệ | `drawChart()` tự dựng SVG bằng JavaScript. Mã có ba đường, ba thang đo, tooltip và ngắt đường khi thiếu giá trị. Hồ sơ ngày 23/10 ghi nhận kiểm tra biểu đồ trên trình duyệt. |
| Kiểm thử bằng pytest và trình duyệt thủ công | Đạt một phần | 16/16 bài `unittest` tích hợp `FastAPI TestClient` chạy đạt. `.venv` hiện thiếu pytest và dự án chưa có bộ test chạy bằng lệnh pytest. Bằng chứng kiểm tra trình duyệt có từ ngày 23/10. |

### Kết quả kiểm chứng sau khi chuyển thư mục

- Python 3.10.11 và Uvicorn 0.34.2 chạy được bằng `.venv\Scripts\python.exe`. Kiểm tra cú pháp Python và JavaScript đạt. `python -m pip check` báo các gói đang cài tương thích. `pip.exe` vẫn chứa đường dẫn thư mục cũ và trả mã lỗi 1. Có thể dùng `python -m pip` trong môi trường hiện tại.
- Lệnh `.venv\Scripts\python.exe -B backend.py --self-test` chạy đạt 16/16. Các bài kiểm tra bao gồm phân trang nguồn, ghép theo giờ UTC, giờ mùa hè 23/25 giờ, dữ liệu thiếu, trung bình tháng theo giờ hợp lệ, giữ dữ liệu khi nguồn lỗi, chống trùng và bật/tắt lịch cập nhật.
- Demo chạy qua HTTP localhost với SQLite tạm cho khoảng 01–02/01/2025. Cả ba trạm cập nhật thành công. Kết quả lần lượt bao phủ ba trạng thái đầy đủ, thiếu một số giờ và thiếu toàn bộ một chỉ số. Mỗi trạm trả 48 điểm theo giờ, 2 điểm theo ngày, 1 điểm theo tháng và cùng bộ thống kê khoảng thời gian ở cả ba chế độ.
- Chưa xác nhận lại thao tác trình duyệt vì công cụ điều khiển không xác định được URL hiện tại của Chrome. Chưa gọi lại OpenAQ và Open-Meteo trong đợt rà soát này. Kết quả nguồn thật và trình duyệt ngày 23/10 nằm trong [nhật ký kiểm thử](../evidence/functional_tests.txt) và [ảnh dashboard](../evidence/dashboard.png).

### Các việc còn thiếu để nghiệm thu theo đề cương

1. Nếu giữ đúng bảng công nghệ, chuyển biểu đồ sang Chart.js và đưa các ca kiểm thử hiện có vào bộ test chạy bằng pytest. Chạy lại kiểm thử biểu đồ ba trục, tooltip, khoảng trống và chuyển giờ/ngày/tháng trên trình duyệt.
2. Hoàn thiện F03 bằng phần hiển thị độ lệch UTC cùng tên múi giờ IANA.
3. Để tái lập môi trường sau khi chuyển máy hoặc thư mục, bổ sung cấu hình mẫu `.env.example`, tệp khai báo phụ thuộc và hướng dẫn cài/chạy. Dự án hiện có lệnh thiết lập trong `backend.py` và chưa có Git repository. Việc cài lại từ môi trường sạch, kiểm tra trình duyệt hiện tại và xác minh lại hai nguồn thật vẫn cần bằng chứng mới.

