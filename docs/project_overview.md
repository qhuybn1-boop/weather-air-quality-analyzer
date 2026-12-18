# Tổng quan: Website theo dõi thời tiết và chất lượng không khí

Cập nhật: 16/10/2026. Phiên chuẩn bị tài liệu, chưa triển khai sản phẩm.

## 1. Đề tài và đối tượng

Website chạy local dành cho người dân theo dõi khu vực sống và người du lịch tham khảo địa điểm sắp đến. Một sinh viên thực hiện; ưu tiên bản hoàn chỉnh, giải thích được và có bằng chứng kiểm thử.

Dữ liệu gồm nhiệt độ, độ ẩm từ Open-Meteo và PM2.5 từ OpenAQ. Chọn địa điểm/trạm có trong OpenAQ rồi dùng tọa độ đó truy vấn Open-Meteo. Không giới hạn năm thành phố cố định và không cam kết mọi thành phố đều có PM2.5. Dữ liệu thời tiết mô hình/lưới không đồng nghĩa đo trực tiếp tại trạm OpenAQ.

## 2. Chức năng bắt buộc

- Danh sách địa điểm/trạm; tìm theo tên, địa phương hoặc quốc gia trong danh mục đã tải; lọc múi giờ IANA.
- Chọn một trạm và khoảng thời gian; mặc định bảy ngày, cho phép lịch sử khi nguồn hỗ trợ.
- Nút cập nhật thủ công, trạng thái đang tải/thành công/một phần/lỗi.
- Hiển thị giá trị mới nhất cùng thời điểm thực tế của từng chỉ số; không gọi dữ liệu cũ là thời gian thực.
- Lưu SQLite để xem lại, chống trùng và ghi nhận nguồn, thời điểm tải.
- Một biểu đồ ba đường màu, trục và đơn vị riêng: °C, %, µg/m³; tooltip và bật/tắt đường.
- Chuyển giờ/ngày/tháng; thống kê min, trung bình, max và độ đầy đủ của từng chỉ số.
- Phân biệt đủ dữ liệu, thiếu một số giờ, thiếu toàn bộ chỉ số, chưa kiểm tra và lỗi nguồn.
- Hiển thị nguồn dữ liệu, xử lý lỗi và bảo vệ khóa API.

Không biến null thành 0, không nội suy. Không tự xóa lịch sử sau 30 ngày. Không bắt buộc thu thập theo lịch.

## 3. Mở rộng, chỉ làm sau bản bắt buộc

CSV; so sánh nhiều địa điểm; tìm trạm gần tọa độ; tài khoản/yêu thích; tương quan. Không bắt buộc bản đồ, triển khai Internet, cảnh báo sức khỏe hoặc mô hình dự báo.

## 4. Công nghệ và luồng hệ thống

Phương án triển khai: Python/FastAPI cho backend và truy vấn nguồn; SQLite; HTML/CSS/JavaScript và Chart.js; pytest cho kiểm thử backend.

Trình duyệt → backend local → OpenAQ/Open-Meteo → kiểm tra và chuẩn hóa → SQLite → API nội bộ → biểu đồ.

Khóa OpenAQ chỉ ở backend qua biến môi trường/file .env, không đưa lên Git, giao diện, response, log hoặc evidence. Postman có thể dùng Vault khi thử API.

## 5. Cách đánh giá dữ liệu

Đánh giá theo khoảng thời gian đã chọn và các giờ đã kết thúc:

| Nhận dạng | Ý nghĩa |
|---|---|
| Xanh | Cả ba chỉ số có dữ liệu hợp lệ ở mọi giờ cần có |
| Vàng | Mỗi chỉ số có ít nhất một điểm hợp lệ nhưng còn thiếu giờ |
| Xám | Ít nhất một chỉ số không có điểm hợp lệ nào |
| Chưa kiểm tra / đang tải / lỗi | Chưa đủ căn cứ đánh giá; không suy ra là thiếu từ nguồn |

Chỉ tô màu sau khi xác nhận tải đủ các trang của khoảng cần kiểm tra. Không gọi lịch sử của toàn bộ trạm trên thế giới chỉ để tô màu danh sách.

## 6. Quy trình và tài liệu

Áp dụng chín bước: xác định phạm vi → khảo sát API → thiết kế → môi trường → backend → frontend → kiểm thử → đóng gói → báo cáo/bảo vệ. Kiểm thử xuyên suốt và sớm có một luồng lấy dữ liệu → hiển thị.

- [Đề cương và phạm vi](de_cuong_do_an.md).
- [Khảo sát API và trạng thái bằng chứng](khao_sat_api.md).
- [Hướng dẫn thử API bằng Postman](huong_dan_test_api.md).
- [Thiết kế hệ thống và các điểm cần xác minh](thiet_ke_he_thong.md).
- [Kế hoạch coding và test](ke_hoach_coding_test.md).
- [Báo cáo chuẩn bị](bao_cao_chuan_bi.md).

Tài liệu này thay nội dung overview cũ; các ràng buộc cũ về năm thành phố, Node.js, năm chỉ số và retention 30 ngày không còn áp dụng. Chưa tuyên bố khảo sát API đạt toàn bộ hoặc môi trường chạy sản phẩm đã hoàn tất.

