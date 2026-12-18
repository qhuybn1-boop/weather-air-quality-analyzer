# Kế hoạch coding và kiểm thử các tuần tiếp theo

Lập ngày 16/10/2026. Đây là kế hoạch, không phải danh sách việc đã hoàn thành. Một người thực hiện. Mốc dưới đây là đề xuất từ tuần kế tiếp; cần điều chỉnh theo ngày nộp thực tế, chưa coi 06/12 là hạn nộp đã xác nhận.

## 1. Thứ tự triển khai

| Tuần đề xuất | Task | Kết quả cần có |
|---|---|---|
| 19–25/10 | C00, C01, C02 | Mẫu API kiểm chứng, môi trường chạy, danh sách trạm |
| 26/10–01/11 | C03, C04 | Một luồng hai API → chuẩn hóa → hiển thị cho một trạm |
| 02–08/11 | C05 | SQLite, cập nhật thủ công, chống trùng, xem lại sau restart |
| 09–15/11 | C06, C07 | Thống kê, ba đường chart, giờ/ngày/tháng, đầy đủ trạng thái |
| 16–22/11 | C08 | Tích hợp, đối chiếu nguồn, lỗi, thiếu dữ liệu và phân trang |
| 23–29/11 | C09, C10 | Cài lại được, demo, README, báo cáo và slide |
| 30/11–06/12 | Dự phòng | Sửa lỗi và luyện bảo vệ; chỉ mở rộng nếu bản bắt buộc đạt |

Không chờ đến tuần kiểm thử mới chạy test. Mỗi task có test ngay trong tuần; C08 là kiểm tra xuyên suốt lại toàn hệ thống.

## 2. Các task và điều kiện nghiệm thu

Các đường dẫn test/evidence dưới đây là dự kiến, chưa tạo code trong phiên chuẩn bị. Trước mỗi task coding cần chốt danh sách file cho đúng phạm vi.

| ID / phụ thuộc | Công việc | Test và tiêu chí đạt | Evidence dự kiến |
|---|---|---|---|
| C00 / không | Xuất response mẫu, giải quyết Q-01–05 trong thiết kế; bổ sung khảo sát | Có location/sensor/hours/OM cùng khoảng; đối chiếu ≥3 giờ; ghi rõ bài skipped; không giấu khoảng thiếu | evidence/api/; evidence/C00/decisions.md |
| C01 / không | Git, virtualenv, cấu hình mẫu, backend local và health; chưa mở rộng chức năng | python -m pytest tests/test_health.py; health 200, thiếu khóa không lộ secret; chạy lại từ hướng dẫn | evidence/C01/test.txt |
| C02 / C01, metadata C00 | Adapter danh mục, phân trang, tìm kiếm và lọc IANA trên danh mục đã tải | python -m pytest tests/test_locations.py; nhiều trang không mất/trùng ID; trang rỗng kết thúc; tìm/lọc đúng; danh mục chưa đủ có nhãn | evidence/C02/test.txt |
| C03 / C00, C01 | Adapter OM/OAQ, timeout/retry, kiểm tra đơn vị/time/period, chuẩn hóa và ghép | python -m pytest tests/test_sources.py; fixture và mẫu thực khớp; null không thành 0; không ghép lệch giờ; retry có giới hạn | evidence/C03/test.txt và source_comparison.md |
| C04 / C02, C03 | Luồng giao diện tối thiểu chọn trạm/ngày → lấy và hiển thị ba chỉ số | python -m pytest tests/test_vertical_slice.py; tự mở local, chọn trạm và thấy ba series hoặc thiếu có giải thích; lỗi nguồn không treo giao diện | evidence/C04/test.txt và manual.md |
| C05 / C03, C04 | Mô hình SQLite, jobs, fetch_segments, latest riêng, chống trùng, nút cập nhật | python -m pytest tests/test_storage_jobs.py; chạy cùng dữ liệu hai lần không tăng số hàng; upsert đúng; restart đọc lại; job partial/failed không báo completed | evidence/C05/test.txt |
| C06 / C05, Q-02/03 đã giải quyết | Series/thống kê giờ/ngày/tháng, coverage và phân loại trạng thái | python -m pytest tests/test_statistics.py; đạt các bộ mẫu tại mục 3, không tính trung bình sai trọng số | evidence/C06/test.txt |
| C07 / C04, C06 | Hoàn thiện chart ba trục, tooltip, nguồn, loading/empty/error, responsive | python -m pytest tests/test_dashboard_contract.py để kiểm tra dữ liệu cấp cho UI; kiểm tra trình duyệt thủ công theo mục 3, ghi thực tế riêng | evidence/C07/test.txt và ui_checklist.md |
| C08 / C02–C07 | Kiểm thử toàn luồng, đối chiếu live, phân trang, dữ liệu xấu, lỗi và bảo mật | python -m pytest; chạy lại kịch bản live và manual; không còn lỗi chặn luồng bắt buộc; bài chưa chạy không đánh Pass | evidence/C08/test.txt và acceptance.md |
| C09 / C08 | README, cấu hình mẫu, quy trình khởi tạo, bộ demo dự phòng có nhãn dữ liệu mẫu | Cài và chạy trong môi trường sạch theo README; thực hiện kịch bản demo; không cần đọc khóa thật từ tài liệu | evidence/C09/reinstall.md |
| C10 / C08, C09 | Báo cáo, slide, kịch bản và luyện bảo vệ | Đối chiếu từng chức năng báo cáo với evidence; trình bày được nguồn, luồng, API key, lỗi, hạn chế | evidence/C10/review.md |

Lệnh pytest chỉ có thể chạy sau khi task tương ứng tạo test. Test contract UI không thay thế kiểm tra thao tác trên trình duyệt. Các bài sử dụng nguồn thật cần khóa riêng ở môi trường chạy và không được phụ thuộc vào một giá trị PM2.5 cố định.

## 3. Bộ kiểm thử tối thiểu

| ID | Tình huống | Kết quả mong đợi |
|---|---|---|
| T01 | Health, khởi động và cấu hình | Backend local chạy; lỗi cấu hình rõ, không có secret |
| T02 | Danh mục có ≥2 trang; lặp ID; trang rỗng; total không có | Không mất/trùng; kết thúc hữu hạn; ghi incomplete khi chưa tải hết |
| T03 | Tìm tên/quốc gia, lọc IANA, trang không có kết quả | Đúng trong phạm vi danh mục cục bộ; thông báo rỗng, không crash |
| T04 | Chuỗi ba giờ từ hai nguồn | UTC, period, đơn vị và tọa độ đúng theo response; giữ provenance |
| T05 | Dữ liệu hợp lệ 10, 20, null, 30 trong bốn giờ | Min 10, avg 20, max 30, count 3, expected 4, coverage 75% |
| T06 | Một ngày có 1 điểm=10; ngày khác có 3 điểm=30 | Trung bình tháng của bốn điểm =25, không phải 20 |
| T07 | Cả ba đủ / mỗi chỉ số có nhưng thiếu giờ / một chỉ số mất hết | Xanh / vàng / xám, nhãn chữ tương ứng |
| T08 | Chưa tải hoặc nguồn lỗi | Chưa kiểm tra/lỗi, không tô xám như đã chứng minh không có dữ liệu |
| T09 | DST 23/25 giờ; offset lẻ; ranh giới ngày; giờ chưa kết thúc | Số giờ kỳ vọng và bucket đúng quy tắc đã chốt ở Q-02; không tự giả định 24 |
| T10 | PM2.5 âm, humidity >100, nhiệt độ âm, null | Dữ liệu vô hiệu có dấu vết, loại thống kê theo rule; nhiệt độ âm hợp lệ; null không nối đường giả |
| T11 | Gọi cập nhật hai lần, sửa giá trị nguồn, nguồn partial, restart | Không trùng, cập nhật đúng, giữ dữ liệu cũ khi lỗi, job phản ánh đúng kết quả |
| T12 | 401/403/422, 429, 500, timeout, JSON sai | Phân loại và retry đúng; không treo; không lộ khóa. Dùng mock cho lỗi không phù hợp gây ra trực tiếp |
| T13 | Ba đường trên chart, ẩn/hiện, tooltip, ngày/tháng | Trục °C/%/µg/m³ rõ; giá trị khớp backend; khoảng trống không nội suy |
| T14 | Màn hình hẹp, tải chậm, empty, lỗi, latest cũ | Có trạng thái đọc được; không gọi latest cũ là dữ liệu hiện tại |
| T15 | Tắt mạng và mở dữ liệu đã lưu | Xem lại được SQLite; cập nhật báo lỗi nhưng không mất dữ liệu |
| T16 | Cài lại, demo fixture, kiểm tra artifact | Chạy theo README; dữ liệu mẫu có nhãn; không secret trong Git/log/response/evidence |

## 4. Quy trình ghi bằng chứng và đánh Done

1. Ghi task, phiên bản code/commit nếu có, thời điểm, môi trường, input và nguồn fixture/live.
2. Chạy lệnh test; lưu stdout/stderr đã che bí mật và exit code. Không chỉ ghi câu “test thành công”.
3. Với test thủ công: ghi thao tác, kết quả mong đợi, kết quả thực tế, Pass/Fail/Skipped; ảnh hoặc response kèm theo khi hữu ích.
4. Nếu Fail, sửa trong phạm vi rồi chạy lại; giữ kết quả lần lỗi và lần sửa bằng tên khác nhau. Không ghi đè để làm mất lịch sử quan trọng.
5. Task chỉ đề xuất Done khi output có thật, test bắt buộc đạt, evidence đọc được và không còn điểm chặn của task. Task đã viết code nhưng chưa test là Partial; thiếu quyền/đầu vào cần thiết là Blocked; bài bỏ qua là Skipped, không Pass.
6. Người dùng duyệt kết quả trước khi coi là nghiệm thu. Không đánh Done toàn giai đoạn chỉ vì hết tuần.

## 5. Ưu tiên và kiểm soát phạm vi

Nếu chậm: giữ luồng bắt buộc, giảm trang trí, chưa làm CSV/tài khoản/bản đồ/tương quan/so sánh nhiều trạm. Không bỏ xử lý lỗi, bảo vệ khóa, chống trùng hoặc ghi bằng chứng. Mẫu API lịch sử cũ có thể dùng demo xu hướng nếu ghi đúng ngày; không giả làm dữ liệu mới nhất.

Tài liệu đầu vào: [overview](project_overview.md), [đề cương](de_cuong_do_an.md), [khảo sát](khao_sat_api.md), [thiết kế](thiet_ke_he_thong.md).
