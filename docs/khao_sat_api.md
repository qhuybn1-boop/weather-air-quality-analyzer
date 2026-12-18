# Báo cáo khảo sát API bằng Postman

Ngày cập nhật: 16/10/2026.

## 1. Công việc và kết quả

- Thử request GET của Open-Meteo và OpenAQ; kiểm tra tham số, xác thực, mã HTTP và JSON.
- Open-Meteo trả **200 OK**, có 48 mốc giờ nhiệt độ/độ ẩm trong ngày 01–02/01/2025. Agent gọi lại request với `timezone=auto` và xác nhận hai chỉ số không có null.
- OpenAQ đã trả thông tin tham số và cảm biến PM2.5. Sensor 4681 có giá trị mới nhất **28,2 µg/m³**, nhưng thuộc ngày **09/11/2016**, không phải hiện tại.
- Đã thử lịch sử và tìm hiểu phân trang; chưa đủ response lưu lại để kiểm chứng toàn bộ. PAG-02/PAG-03 đã bỏ qua, không tính là đạt.

## 2. Vướng mắc và giải pháp

| Vướng mắc lần đầu | Giải pháp / trạng thái |
|---|---|
| Chưa biết lấy URL, tạo GET, xem hướng dẫn và làm bước tiếp theo | Dùng endpoint chính thức; làm theo thứ tự location → sensor → lịch sử/latest. Hướng dẫn nằm trong [huong_dan_test_api.md](huong_dan_test_api.md). |
| Chưa biết lưu khóa ở Vault và xác nhận cấu hình đúng | Dùng header X-API-Key tham chiếu secret trong Vault; kiểm tra bằng request trả 200. Không gửi khóa vào chat. |
| Chưa biết lưu response và cách agent kiểm tra tiến độ | Xuất JSON từ vùng response, lưu status và tham số đã che khóa; không coi lưu request là đã test xong. |
| Open-Meteo báo 400 | Đổi timezone=auto đã chạy được; thiếu body lỗi cũ nên chưa xác định nguyên nhân gốc. |
| Nhiều trường null, dữ liệu cũ hoặc thống kê bất thường | Kiểm tra first/last và bản ghi theo giờ; không thay null bằng 0, không coi latest là dữ liệu hôm nay. Giá trị âm/coverage bất thường còn cần xác minh. |
| Nhầm location_id và sensor_id ở AQ-05 | Lấy đúng ID từ response locations; không dùng sensor ID thay location ID. |
| Ít kết quả để thử phân trang; muốn đổi iso và bỏ PAG-02/03 | Có thể thử iso=US và limit nhỏ; bài bỏ qua ghi Skipped. Chưa xác nhận phân trang hoạt động đầy đủ. |
| Lo overview chưa cập nhật theo kết quả khảo sát | Overview đã cập nhật trong phiên chuẩn bị trước; lần này chỉ sửa báo cáo khảo sát. |

## 3. Kết luận

Đã bước đầu lấy được dữ liệu từ hai nguồn. Cần lưu đủ response, kiểm tra phân trang và đối chiếu thời gian trước khi tích hợp. Chưa chạy lại OpenAQ có xác thực hoặc sửa dữ liệu nguồn; giải pháp chưa thử không được coi là đã khắc phục.
