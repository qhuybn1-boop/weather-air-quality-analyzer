# 20 ca kiểm thử thủ công cho Weather & Air

Dùng bộ ca này để kiểm tra ứng dụng local trên trình duyệt. Mỗi ca có điều kiện, thao tác, kết quả mong đợi và chỗ ghi kết quả thực tế. Khi tự chạy, ghi ngày test, trình duyệt và bằng chứng nếu có, rồi đổi trạng thái của ca tương ứng.

## Chuẩn bị

Chạy từ thư mục gốc dự án. Nếu cổng 8000 đang dùng, dừng phiên hiện tại trước khi đổi chế độ.

- **Demo:** `./.venv/Scripts/python.exe -m src.main --demo`. Có ba trạm mẫu là Hà Nội, Tokyo và London.
- **Nguồn thật:** `./.venv/Scripts/python.exe -m src.main`. Các ca gọi OpenAQ cần mạng và khóa trong `.env`.
- Mở `http://127.0.0.1:8000`. Khi cần đối chiếu JSON hoặc chạy yêu cầu có tham số, mở Swagger tại `http://127.0.0.1:8000/docs`. Lấy ID trạm từ trường `id` trong phản hồi `GET /api/stations`.
- Ngày trong các ca được chọn theo múi giờ của trạm. Hai mốc ở cùng một ngày nghĩa là kiểm tra trọn ngày đó.

## Khởi động và danh mục trạm

### TC-01 Khởi động và nhận diện chế độ demo

**Điều kiện:** Backend chạy chế độ demo.

1. Mở trang chủ và chờ danh sách tải xong.
2. Mở `/api/health` ở tab riêng.

**Mong đợi:** Trang hiển thị nhãn **Dữ liệu mẫu**, danh sách có đúng ba trạm và tự chọn trạm đầu tiên. API health trả HTTP 200, `status: ok` và `mode: demo`.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-02 Tìm theo tên trạm và xử lý kết quả rỗng

**Điều kiện:** Demo, bộ lọc múi giờ đặt ở **Tất cả múi giờ**.

1. Nhập `Tokyo` vào ô tìm kiếm rồi bấm **Tìm**.
2. Thay bằng `khong-co-tram-xyz` rồi nhấn Enter.
3. Xóa từ khóa và tìm lại.

**Mong đợi:** Lần lượt thấy một trạm Tokyo, thông báo không có kết quả và danh sách ba trạm. Tổng số trạm thay đổi theo kết quả.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-03 Lọc múi giờ kết hợp mã quốc gia

**Điều kiện:** Demo.

1. Tìm theo mã `JP`, rồi chọn múi giờ `Asia/Tokyo`.
2. Giữ từ khóa `JP` nhưng đổi sang `Europe/London`.
3. Xóa từ khóa, giữ `Europe/London`, rồi bấm **Tìm**.

**Mong đợi:** Lần lượt chỉ thấy Tokyo, không có trạm và chỉ thấy London. Mỗi trạm khớp cả từ khóa lẫn múi giờ. Đối chiếu riêng tiêu chí F03 của đề cương về hiển thị độ lệch UTC bên cạnh tên múi giờ.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-04 Nhập danh mục trạm thật từ OpenAQ

**Điều kiện:** Chế độ nguồn thật, mạng và khóa OpenAQ hoạt động.

1. Mở **Nhập danh mục OpenAQ**, đặt quốc gia `VN`, trang nguồn `1`, rồi bấm **Tải trang danh mục**.
2. Tìm theo `VN` và chọn một trạm được liệt kê.
3. Tải lại cùng trang nguồn rồi tìm lại theo `VN`.

**Mong đợi:** Ứng dụng báo số trạm đã nhập và bỏ qua. Trạm mở được bảng tổng quan và có múi giờ, tọa độ cùng thông tin sensor nếu nguồn cung cấp. Tải lại cùng trang với cùng danh mục nguồn không làm trùng trạm.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-05 Phân trang danh mục đã lưu

**Điều kiện:** Chế độ nguồn thật có hơn 20 trạm khớp bộ lọc. Có thể dùng danh mục Việt Nam đã nhập.

1. Xóa từ khóa, đặt **Tất cả múi giờ** và bấm **Tìm**.
2. Ghi lại tên trạm đầu ở trang 1. Bấm **Trang sau** rồi **Trang trước**.
3. Đi tới trang cuối.

**Mong đợi:** Trang 2 hiển thị nhóm trạm tiếp theo. Quay lại trang 1 thấy đúng danh sách ban đầu. **Trang trước** bị vô hiệu ở trang đầu và **Trang sau** bị vô hiệu ở trang cuối. Số trạm trong bộ lọc giữ nguyên.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-06 Đổi trạm và kiểm tra số đo mới nhất đã lưu

**Điều kiện:** Demo. Đã cập nhật Hà Nội và London cho một ngày lịch sử.

1. Chọn Hà Nội và ghi lại số đo PM2.5, nhiệt độ, độ ẩm và thời điểm trên các thẻ.
2. Chọn London rồi quay lại Hà Nội.
3. Mở **Thông tin trạm và lịch cập nhật** để đối chiếu thông tin của trạm đang chọn.

**Mong đợi:** Tên, tọa độ, múi giờ và các số đo đổi theo trạm. London hiện dấu gạch cho PM2.5. Khi quay lại Hà Nội, số đo và thời điểm khớp với lần đọc trước nếu chưa cập nhật dữ liệu. Các thẻ hiển thị thời điểm đo đã lưu của từng chỉ số.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

## Khoảng ngày, chất lượng dữ liệu và biểu đồ

### TC-07 Chọn nhanh khoảng ngày

**Điều kiện:** Demo, đã chọn trạm Hà Nội.

1. Lần lượt bấm **Hôm nay**, **7 ngày**, **30 ngày** trong **Lịch sử đo**.
2. Quan sát hai ô ngày, nút được chọn và khoảng ngày ghi dưới tiêu đề.

**Mong đợi:** Ngày kết thúc là hôm nay tại trạm. Số ngày theo thứ tự là 1, 7, 30 khi tính cả hai đầu. Khoảng hiển thị khớp hai ô ngày. Thao tác đọc lại dữ liệu đã lưu và không tạo lần tải nguồn mới.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-08 Từ chối khoảng ngày không hợp lệ

**Điều kiện:** Demo, đã chọn trạm Hà Nội.

1. Đặt **Từ ngày** sau **Đến ngày**, rồi bấm **Xem đã lưu**.
2. Đặt khoảng từ 01/01/2025 đến 02/01/2026, rồi bấm **Xem đã lưu**.
3. Mở Swagger và gọi `GET /api/series` với ID trạm hợp lệ, `start_date` bằng `end_date` và cả hai đều là ngày mai theo múi giờ của trạm.

**Mong đợi:** Giao diện báo khoảng đảo thứ tự và khoảng vượt 366 ngày. API từ chối ngày tương lai với HTTP 422. Ứng dụng vẫn dùng được sau khi nhập một khoảng hợp lệ.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-09 Cập nhật dữ liệu mẫu đầy đủ

**Điều kiện:** Demo, chọn Hà Nội.

1. Đặt cả hai mốc là 01/01/2025, rồi bấm **Cập nhật hai nguồn**.
2. Kiểm tra thông báo, bảng thống kê và **Lịch sử tải gần đây**.

**Mong đợi:** OpenAQ và Open-Meteo đều báo thành công trong chế độ demo. Khoảng được gắn nhãn **Đầy đủ**. Cả ba chỉ số có 24/24 giờ hợp lệ và tỷ lệ 100%. Lịch sử có bản ghi cho cả hai nguồn.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-10 Hiển thị khoảng trống khi thiếu một số giờ

**Điều kiện:** Demo, chọn Tokyo.

1. Đặt cả hai mốc là 01/01/2025 rồi cập nhật hai nguồn.
2. Chọn **Theo giờ**, mở bảng **Dữ liệu biểu đồ** và so sánh với đường vẽ.

**Mong đợi:** Trạng thái là **Thiếu một số giờ**. Có dòng với dấu gạch cho giá trị thiếu. Đường tương ứng ngắt ở giờ thiếu và số giờ hợp lệ nhỏ hơn 24.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-11 Hiển thị trường hợp thiếu toàn bộ PM2.5

**Điều kiện:** Demo, chọn London.

1. Đặt cả hai mốc là 01/01/2025 rồi cập nhật hai nguồn.
2. Đối chiếu thẻ PM2.5, bảng thống kê và biểu đồ.

**Mong đợi:** Trạng thái là **Thiếu toàn bộ chỉ số**. PM2.5 có 0/24 giờ hợp lệ, tỷ lệ 0% và min, trung bình, max là dấu gạch. Biểu đồ vẫn có nhiệt độ và độ ẩm, còn PM2.5 không có đường số đo.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-12 Phân biệt khoảng chưa tải với khoảng đã xác nhận thiếu

**Điều kiện:** Demo, chọn Hà Nội và một ngày quá khứ chưa từng cập nhật cho trạm. Có thể thử 08/02/2024, hoặc chọn ngày khác nếu đã tải ngày đó.

1. Đặt cả hai mốc vào ngày đã chọn.
2. Bấm **Xem đã lưu**.
3. Bấm **Cập nhật hai nguồn** cho cùng ngày.

**Mong đợi:** Trước khi cập nhật, trạng thái là **Chưa kiểm tra đủ** và không có đường số đo trong biểu đồ. Sau khi cập nhật thành công, trạng thái đổi thành **Đầy đủ** và xuất hiện dữ liệu. Thẻ số đo mới nhất vẫn có thể hiển thị số đo từ một ngày khác.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-13 Đối chiếu biểu đồ, chú giải và tooltip

**Điều kiện:** Demo, đã hoàn thành phần chuẩn bị dữ liệu Hà Nội như TC-09. Dùng trình duyệt desktop với chuột.

1. Mở ngày 01/01/2025 với chế độ **Theo giờ**.
2. Di chuột lên điểm nằm giữa biểu đồ và đối chiếu giờ cùng ba giá trị với bảng **Dữ liệu biểu đồ**.
3. Bỏ chọn **PM2.5**, rồi bật lại.

**Mong đợi:** Có ba đường và ba đơn vị °C, %, µg/m³. Tooltip hiển thị giờ địa phương, UTC và các giá trị khớp dòng tương ứng. Ẩn PM2.5 chỉ loại bỏ đường, trục và giá trị tooltip của chỉ số đó. Bật lại khôi phục chúng.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-14 Gom dữ liệu theo giờ, ngày và tháng

**Điều kiện:** Demo, chọn Hà Nội.

1. Cập nhật dữ liệu từ 31/01/2025 đến 01/02/2025.
2. Lần lượt chọn **Theo giờ**, **Theo ngày**, **Theo tháng** và đếm dòng tại **Dữ liệu biểu đồ**.
3. So sánh bảng **Thống kê khoảng đã chọn** sau mỗi lần đổi.

**Mong đợi:** Có 48 dòng theo giờ, hai dòng theo ngày và hai dòng theo tháng vì khoảng cắt qua ranh giới tháng. Mỗi giá trị tổng hợp là trung bình của các giờ hợp lệ trong kỳ. Bảng thống kê của toàn khoảng giữ nguyên khi đổi độ phân giải.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-15 Tính thống kê khi có giờ thiếu

**Điều kiện:** Demo, đã cập nhật Tokyo cho ngày 01/01/2025 như TC-10.

1. Chọn **Theo giờ** và chép cột nhiệt độ từ bảng **Dữ liệu biểu đồ**.
2. Bỏ qua các dòng có dấu gạch. Đếm số giá trị còn lại, xác định min và max, lấy tổng chia cho số giá trị hợp lệ.
3. Đối chiếu kết quả với dòng nhiệt độ trong bảng thống kê.

**Mong đợi:** Có 20/24 giờ hợp lệ, tương ứng 83,33%. Min, trung bình và max khớp phép tính sau khi làm tròn như giao diện. Bốn giờ thiếu không được tính thành 0.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

## Nguồn thật, lưu trữ và vận hành

### TC-16 Cập nhật số đo từ hai nguồn thật

**Điều kiện:** Chế độ nguồn thật có mạng và khóa hợp lệ. Chọn trạm và khoảng đã biết có PM2.5 trên OpenAQ. Nếu danh mục có sensor 4681, có thể dùng khoảng 01–02/10/2016 đã ghi trong nhật ký dự án.

1. Chọn trạm và khoảng ngày, rồi bấm **Cập nhật hai nguồn**.
2. Mở lịch sử tải và bảng dữ liệu.
3. Dùng Swagger gọi `GET /api/series` với đúng trạm, ngày và `interval=hour` để đối chiếu một dòng.

**Mong đợi:** Với bộ dữ liệu đã xác nhận có ở cả hai nguồn, từng nguồn báo thành công. PM2.5 đến từ OpenAQ, nhiệt độ và độ ẩm đến từ Open-Meteo. Giá trị và giờ trên giao diện khớp dòng JSON sau khi đổi sang giờ của trạm. Nếu nguồn không cấp điểm cho khoảng đã chọn, ghi lại phản hồi và xác minh điều kiện dữ liệu trước khi kết luận.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-17 Cập nhật lặp và đọc lại sau khi khởi động

**Điều kiện:** Demo, chọn Hà Nội và khoảng 01–02/01/2025.

1. Cập nhật lần đầu và ghi lại thống kê, số dòng theo giờ và một vài giá trị mẫu.
2. Cập nhật lần hai cùng khoảng rồi đối chiếu lại.
3. Khởi động lại demo, chọn lại Hà Nội và cùng khoảng ngày, sau đó bấm **Xem đã lưu**.

**Mong đợi:** Cả ba lần đọc có 48 dòng giờ, giá trị mẫu và thống kê giống nhau. Từng mốc giờ xuất hiện một lần. Lịch sử có thể có thêm lần tải sau lần cập nhật thứ hai. Dữ liệu vẫn đọc được sau khi khởi động lại.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-18 Báo lỗi nguồn và giữ dữ liệu đã lưu

**Điều kiện:** Chế độ nguồn thật, có một khoảng đã lưu dữ liệu. Dùng môi trường có thể ngắt Internet mà vẫn truy cập localhost.

1. Mở khoảng đã lưu bằng **Xem đã lưu** và ghi lại số giờ hợp lệ.
2. Tạm ngắt kết nối Internet của máy, vẫn giữ backend chạy. Bấm **Cập nhật hai nguồn**, chờ phản hồi, sau đó bấm **Xem đã lưu**.
3. Kết nối lại Internet sau khi ghi kết quả.

**Mong đợi:** Lần tải báo lỗi nguồn, lịch sử ghi nhận lỗi và giao diện thoát trạng thái đang xử lý. Dữ liệu đã lưu vẫn đọc được, với số giờ hợp lệ giữ nguyên. Thông báo không hiển thị API key.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-19 Bật, chạy và tắt cập nhật tự động

**Điều kiện:** Demo, chọn Hà Nội. Bước chờ thực thi cần khoảng một giờ.

1. Mở **Thông tin trạm và lịch cập nhật**, bấm **Bật tự động mỗi giờ** và ghi thời điểm **Lần tới**.
2. Giữ backend chạy qua mốc đã ghi. Kiểm tra lại trạng thái lịch và lịch sử tải.
3. Bấm **Tắt tự động**, tải lại trang rồi mở lại phần lịch.

**Mong đợi:** Lịch hiển thị đúng trạm và lần tới. Sau mốc lịch, mục **Lần trước** có thời gian, kết quả và có lần tải mới trong lịch sử. Sau khi tắt, giao diện báo tự động đang tắt kể cả sau khi tải lại trang.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —

### TC-20 Thao tác trên màn hình hẹp

**Điều kiện:** Demo trên điện thoại hoặc chế độ thiết bị trong DevTools, rộng khoảng 390 px.

1. Mở trang, dùng mục **Trạm đo** để tìm và chọn Tokyo.
2. Mở **Lịch sử**, đổi khoảng ngày và độ phân giải.
3. Cuộn ngang bên trong biểu đồ và bảng nếu cần.

**Mong đợi:** Thẻ PM2.5 và thẻ thời tiết xếp dọc. Các nút, danh sách, ô ngày và bộ lọc dùng được. Nội dung chính không tràn ngang toàn trang. Biểu đồ và bảng dài cuộn được trong vùng của chúng.

**Trạng thái:** Chưa test  
**Kết quả thực tế và bằng chứng:** —
