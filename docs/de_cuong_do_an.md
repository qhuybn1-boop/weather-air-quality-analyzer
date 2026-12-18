# Đề cương đồ án: Website theo dõi thời tiết và chất lượng không khí theo địa điểm

Ngày tổng hợp: 10/10/2026.

Tài liệu này tổng hợp phạm vi mới đã thống nhất trong cuộc trao đổi, làm căn cứ lập kế hoạch triển khai lại. Ngày 16/10/2026, [project_overview.md](project_overview.md) đã được đồng bộ với phạm vi này; các yêu cầu cũ như 5 thành phố cố định, giữ dữ liệu 30 ngày và backend Node.js không áp dụng cho phiên bản mới. Xem thêm [báo cáo chuẩn bị](bao_cao_chuan_bi.md) và [kế hoạch coding/test](ke_hoach_coding_test.md).

## 1. Đề tài, đối tượng và mục tiêu

Xây dựng website chạy local trên máy cá nhân, sử dụng Open-Meteo và OpenAQ để lấy dữ liệu thời tiết, PM2.5 theo địa điểm, lưu trong SQLite và hiển thị trên dashboard.

Đối tượng sử dụng:

- Người dân muốn xem chất lượng không khí tại khu vực đang sống.
- Người đi du lịch muốn tham khảo điều kiện thời tiết và chất lượng không khí tại nơi sắp đến, dựa trên dữ liệu mới nhất và lịch sử.

Mục tiêu chính:

- Tìm địa điểm có dữ liệu và biết dữ liệu đủ hay thiếu trước khi phân tích.
- Quan sát biến động nhiệt độ, độ ẩm và PM2.5 trên cùng một biểu đồ.
- Xem xu hướng theo giờ, ngày và tháng, cùng các thống kê cơ bản.
- Lưu dữ liệu đã tải để xem lại, chủ động cập nhật khi demo.

Thời gian thực hiện dự kiến: 8 tuần. Người thực hiện: một người. Sản phẩm cần chạy hoàn chỉnh trên máy cá nhân, không bắt buộc triển khai public.

## 2. Phạm vi và nguồn dữ liệu

### 2.1. Địa điểm

- Danh sách địa điểm dựa trên các vị trí/trạm do OpenAQ cung cấp, không giới hạn trong 5 thành phố hoặc riêng Việt Nam.
- Mỗi mục là một trạm/vị trí OpenAQ, hiển thị tên, quốc gia, tọa độ, múi giờ và thành phố nếu nguồn có cung cấp. Không tự điền tên thành phố khi nguồn thiếu thông tin.
- Trạm có dữ liệu PM2.5 là cơ sở để xem đủ ba chỉ số. Nhiệt độ và độ ẩm được truy vấn từ Open-Meteo theo tọa độ của trạm.
- Người dùng chọn trực tiếp một mục trong danh sách. Nếu phát triển luồng tìm theo một vị trí đầu vào, hệ thống ưu tiên trạm gần nhất có dữ liệu phù hợp, hiển thị rõ trạm đã chọn; luồng tìm trạm gần nhất từ tọa độ riêng được xếp vào mở rộng.
- Danh sách hiển thị dạng bảng/danh sách có phân trang, không dùng bản đồ trong bản bắt buộc.

### 2.2. Chỉ số

| Chỉ số | Nguồn sử dụng | Đơn vị hiển thị |
|---|---|---|
| Nhiệt độ ở độ cao 2 m | Open-Meteo | °C |
| Độ ẩm tương đối ở độ cao 2 m | Open-Meteo | % |
| PM2.5 | OpenAQ | µg/m³ |

Đây là lựa chọn nguồn cho đồ án: PM2.5 dùng OpenAQ. Nhiệt độ và độ ẩm là dữ liệu thời tiết; PM2.5 là dữ liệu chất lượng không khí.

Dữ liệu lịch sử Open-Meteo có thể là dữ liệu tái phân tích theo mô hình/lưới, không phải phép đo tại thiết bị của trạm OpenAQ. Dashboard phải ghi rõ nguồn, dù cùng truy vấn theo tọa độ trạm.

### 2.3. Thời gian

- Hiển thị dữ liệu mới nhất có sẵn và dữ liệu quá khứ lấy từ API.
- Mặc định chọn 7 ngày gần nhất; người dùng có thể chọn khoảng thời gian khác.
- Phạm vi lịch sử phụ thuộc từng API, trạm và chỉ số. Không mặc định mọi trạm có cùng ngày bắt đầu hoặc có dữ liệu đến thời điểm hiện tại.
- Có thể truy vấn lịch sử trong phạm vi nguồn cung cấp; chỉ tải dữ liệu cho địa điểm và khoảng thời gian yêu cầu, chia thành nhiều đợt nếu cần. Không tải toàn bộ lịch sử mọi trạm ngay khi mở website.
- SQLite giữ dữ liệu đã tải để xem lại; chưa áp dụng chính sách tự xóa sau 30 ngày.
- Lưu và ghép thời gian bằng UTC; hiển thị theo múi giờ địa điểm. Nhãn múi giờ có dạng `Asia/Ho_Chi_Minh (UTC+7)`. Với vùng có giờ mùa hè, độ lệch UTC cần phản ánh thời điểm đang xem.
- “Mới nhất” không có nghĩa là cả hai nguồn cập nhật đồng thời. Phải hiển thị thời điểm dữ liệu của từng chỉ số.

## 3. Chức năng bắt buộc

| ID | Nhóm | Chức năng | Kết quả người dùng nhìn thấy |
|---|---|---|---|
| F01 | Thu thập | Lấy danh mục vị trí/trạm từ OpenAQ, xử lý phân trang | Danh sách địa điểm có metadata do nguồn cung cấp |
| F02 | Tìm kiếm | Tìm theo tên trạm, thành phố nếu có, hoặc quốc gia | Danh sách kết quả phù hợp, có thông báo khi không tìm thấy |
| F03 | Lọc | Lọc theo múi giờ IANA, hiển thị kèm độ lệch UTC | Danh sách được thu hẹp theo vùng múi giờ đã chọn |
| F04 | Lọc thời gian | Chọn ngày bắt đầu/kết thúc, mặc định 7 ngày gần nhất | Khoảng thời gian được dùng nhất quán cho chart, thống kê và trạng thái dữ liệu |
| F05 | Thu thập | Lấy PM2.5 theo giờ từ OpenAQ và nhiệt độ/độ ẩm theo giờ từ Open-Meteo tại tọa độ trạm | Dữ liệu đúng địa điểm và khoảng thời gian yêu cầu |
| F06 | Cập nhật | Nút “Cập nhật dữ liệu” kích hoạt lấy dữ liệu từ hai nguồn | Trạng thái đang tải, kết quả thành công/một phần/thất bại, thời điểm cập nhật |
| F07 | Lưu trữ | Lưu metadata, dữ liệu và thông tin lần tải trong SQLite; tránh bản ghi trùng | Có thể mở lại dữ liệu đã tải sau khi khởi động lại website |
| F08 | Hiển thị | Thông tin trạm và giá trị mới nhất có sẵn của ba chỉ số | Tên, tọa độ, múi giờ, nguồn, đơn vị và thời điểm dữ liệu |
| F09 | Hiển thị | Một chart tổng hợp có ba đường màu, thang đo riêng, chú giải và tooltip | Nhiệt độ, độ ẩm, PM2.5 theo mẫu chart Open-Meteo đã cung cấp |
| F10 | Tổng hợp | Chuyển chế độ giờ/ngày/tháng | Theo giờ dùng dữ liệu chuẩn hóa theo giờ; ngày/tháng dùng trung bình các giờ hợp lệ |
| F11 | Thống kê | Min, trung bình, max và tỷ lệ dữ liệu có sẵn cho từng chỉ số | Bảng thống kê cho trạm và khoảng thời gian đang chọn |
| F12 | Chất lượng dữ liệu | Nhãn xanh/vàng/xám kèm mô tả phần thiếu | Người dùng biết dữ liệu có phù hợp để phân tích không |
| F13 | Xử lý lỗi | Hiển thị lỗi API, kết quả rỗng, thiếu dữ liệu và giới hạn truy vấn | Thông báo rõ; dữ liệu đã lưu vẫn có thể xem lại khi truy vấn mới lỗi |
| F14 | Chạy local | Có hướng dẫn cấu hình, khởi động, kiểm tra và demo | Người dùng mở website trên localhost và thực hiện được luồng chính |

### 3.1. Luồng sử dụng chính

1. Mở website trên localhost.
2. Tìm địa điểm và/hoặc lọc múi giờ.
3. Chọn khoảng thời gian.
4. Xem danh sách trạm cùng trạng thái dữ liệu đã được kiểm tra cho khoảng đó.
5. Chọn một trạm và nhấn “Cập nhật dữ liệu” nếu cần tải mới hoặc tải phần còn thiếu.
6. Xem thông tin trạm, chart và thống kê; chuyển giữa giờ/ngày/tháng.
7. Mở lại dữ liệu đã lưu mà không cần tải lại toàn bộ.

### 3.2. Trạng thái dữ liệu

Trạng thái được đánh giá theo khoảng thời gian người dùng chọn, dựa trên dữ liệu đã truy vấn và kiểm tra, không chỉ dựa trên việc trạm khai báo có cảm biến.

| Nhận dạng | Điều kiện | Cách hiển thị |
|---|---|---|
| Xanh — Đầy đủ | Cả ba chỉ số có giá trị hợp lệ tại mọi giờ được yêu cầu | Xem chart và thống kê đầy đủ |
| Vàng — Có thiếu sót | Cả ba chỉ số đều có ít nhất một giá trị hợp lệ, nhưng thiếu ở một số giờ | Vẫn xem chart; giờ thiếu để trống, kèm tỷ lệ dữ liệu |
| Xám — Không đủ để phân tích | Ít nhất một chỉ số không có giá trị hợp lệ trong khoảng yêu cầu | Nêu chỉ số không có dữ liệu; có thể xem phần dữ liệu còn lại |

Nếu chưa tải/kiểm tra hoặc API lỗi, hiển thị nhãn “Chưa kiểm tra”/“Kiểm tra thất bại”, không kết luận là thiếu dữ liệu. Không gọi đồng loạt hai API cho toàn bộ danh sách chỉ để tô màu: kiểm tra theo các mục đang xem hoặc thao tác người dùng, lưu kết quả và hiển thị trạng thái chờ rõ ràng.

### 3.3. Quy tắc chart và thống kê

- Trục ngang là thời gian; ba chỉ số có màu và thang đo riêng, kèm đơn vị.
- Tooltip hiển thị thời điểm và giá trị hợp lệ của từng chỉ số. Không hiện số 0 để thay thế giá trị thiếu.
- Không nội suy hoặc nối đường qua giờ thiếu; các điểm còn lại vẫn được hiển thị.
- Tỷ lệ dữ liệu của từng chỉ số = số giờ có giá trị hợp lệ / số giờ được yêu cầu × 100%.
- Số giờ được yêu cầu phải tính từ khoảng UTC tương ứng, kể cả ngày địa phương có 23 hoặc 25 giờ do đổi giờ mùa hè.
- Trung bình ngày/tháng được tính từ các giá trị theo giờ hợp lệ, kèm tỷ lệ dữ liệu của kỳ. Không lấy trung bình không trọng số của các trung bình ngày để tính trung bình tháng.
- Bảng min/trung bình/max tính trên dữ liệu theo giờ trong khoảng đã chọn, không đổi kết quả theo chế độ hiển thị chart.
- Kỳ không có dữ liệu hiển thị “Không có dữ liệu”; không tạo giá trị giả.
- Trước khi lập trình phải xác định rõ khoảng thời gian của giá trị PM2.5 theo giờ từ OpenAQ và quy tắc ghép với giờ Open-Meteo.

## 4. Chức năng mở rộng

Chỉ làm sau khi luồng bắt buộc chạy hoàn chỉnh và được kiểm thử.

| Ưu tiên | Chức năng | Mục đích |
|---|---|---|
| 1 | Xuất CSV theo trạm và khoảng thời gian | Hỗ trợ phân tích ngoài website và đối chiếu khi báo cáo |
| 2 | So sánh nhiều trạm/địa điểm | Đối chiếu xu hướng giữa các khu vực |
| 3 | Nhập tọa độ hoặc chọn thành phố rồi tự tìm trạm phù hợp gần nhất | Giảm thao tác tìm trạm; cần chốt bán kính và tiêu chí đủ dữ liệu |
| 4 | Đăng nhập và lưu địa điểm yêu thích theo tài khoản | Cá nhân hóa sử dụng; bổ sung nếu còn thời gian |
| 5 | Phân tích tương quan giữa thời tiết và PM2.5 | Mở rộng chiều sâu phân tích, cần giải thích phương pháp và dữ liệu thiếu |

Bản đồ, tự cập nhật theo lịch, dự báo tương lai, cảnh báo sức khỏe, triển khai public và mô hình học máy không nằm trong chức năng bắt buộc của kế hoạch 8 tuần.

## 5. Công nghệ và kiến trúc dự kiến

| Thành phần | Lựa chọn | Vai trò |
|---|---|---|
| Thu thập, chuẩn hóa, thống kê | Python | Gọi API, kiểm tra dữ liệu, tính toán |
| Backend | FastAPI | Cung cấp API local, điều phối cập nhật, đọc/ghi SQLite |
| Lưu trữ | SQLite và SQL | Lưu dữ liệu đã tải, metadata và lần cập nhật |
| Giao diện | HTML, CSS, JavaScript thuần | Danh sách, tìm kiếm, lọc và dashboard |
| Biểu đồ | Chart.js | Chart ba đường, nhiều trục và tooltip |
| Kiểm thử | pytest và kiểm tra thủ công trình duyệt | Kiểm tra xử lý dữ liệu, backend và luồng demo |

Luồng tổng quát: trình duyệt → FastAPI → OpenAQ/Open-Meteo khi cập nhật → chuẩn hóa → SQLite → chart và thống kê trong trình duyệt.

Khóa OpenAQ chỉ cấu hình ở backend, dự kiến qua `.env`; không đưa vào mã frontend, Git, log hoặc dữ liệu xuất. Frontend gọi backend local thay vì gọi OpenAQ bằng khóa trực tiếp.

## 6. Quy trình thực hiện 9 bước và kế hoạch 8 tuần

Dự án thực hiện theo thứ tự 9 bước dưới đây. Bước 2 phải có kết quả gọi thử API trước khi chốt thiết kế chi tiết ở bước 3. Công nghệ ở mục 5 là lựa chọn dự kiến, được xác nhận và cấu hình ở bước 4. Báo cáo và kiểm thử được cập nhật xuyên suốt; bước 7 và bước 9 là giai đoạn hoàn thiện các kết quả đó.

### Bước 1. Xác định đề tài và phạm vi

- Chốt đối tượng sử dụng, nhu cầu, ba chỉ số và phạm vi địa điểm.
- Liệt kê chức năng chính; phân biệt bắt buộc và mở rộng phù hợp một người làm trong 8 tuần.
- Lập kế hoạch thực hiện và tiêu chí hoàn thành.

Kết quả: đề cương, danh sách chức năng và kế hoạch trong tài liệu này. Đầu ra bước 1 đã được soạn; chưa coi việc soạn tài liệu là bằng chứng website hoặc API đã hoạt động.

### Bước 2. Khảo sát, lựa chọn và thử nghiệm API

- Khảo sát Open-Meteo và OpenAQ xem có đáp ứng dữ liệu mới nhất, lịch sử, tọa độ, múi giờ và ba chỉ số không.
- Xác minh xác thực, API key, chi phí, hạn mức, điều kiện sử dụng và yêu cầu ghi nguồn.
- Đọc endpoint, tham số, phân trang, JSON, timestamp, đơn vị và mã lỗi.
- Dùng curl hoặc Postman gọi thử danh mục trạm, PM2.5 theo giờ và thời tiết tại cùng tọa độ trong một khoảng thời gian nhỏ.
- Lưu request có thể chạy lại, response mẫu đã loại bí mật và nhận xét về dữ liệu đầy đủ/thiếu.
- Kiểm tra phạm vi lịch sử và độ trễ; ghi rõ yêu cầu nào cần điều chỉnh nếu API không đáp ứng.

Kết quả: báo cáo khảo sát API, danh sách endpoint được chọn, cách xác thực và mẫu dữ liệu trả về thực tế.

### Bước 3. Phân tích yêu cầu và thiết kế hệ thống

- Mô tả chức năng, luồng thao tác và vẽ use case cho người dùng.
- Phác thảo trang danh sách địa điểm và trang/khu vực dashboard chi tiết.
- Thiết kế frontend, backend, SQLite và luồng gọi API bên ngoài → kiểm tra/chuẩn hóa → lưu/cập nhật → trả frontend.
- Chốt dữ liệu lấy trực tiếp, dữ liệu lưu, cập nhật bằng nút, cách chống trùng và cách lưu nguồn/thời điểm.
- Thiết kế bảng, khóa, quan hệ; chốt lựa chọn cảm biến, ghép giờ UTC, tổng hợp và trạng thái thiếu dữ liệu từ kết quả bước 2.
- Mô tả API nội bộ, trạng thái đang tải/lỗi/rỗng và giới hạn truy vấn.

Kết quả: use case, sơ đồ hệ thống, phác thảo giao diện, thiết kế dữ liệu và mô tả chức năng/API nội bộ.

### Bước 4. Chuẩn bị công nghệ và môi trường

- Xác nhận bộ công nghệ Python/FastAPI, SQLite, HTML/CSS/JavaScript và Chart.js.
- Cài môi trường, tạo cấu trúc dự án và cấu hình database theo thiết kế.
- Khởi tạo hoặc sử dụng repository Git phù hợp; thêm `.gitignore` và `.env.example` không chứa khóa thật.
- Chia task nhỏ, người phụ trách là người thực hiện đồ án, mốc hoàn thành và cách kiểm tra.
- Chuẩn bị hướng dẫn khởi động tối thiểu và kiểm tra app chạy local.

Kết quả: khung dự án chạy được trên máy cá nhân và danh sách task phát triển.

### Bước 5. Xây dựng backend và chức năng thu thập dữ liệu

- Viết chức năng gọi hai nguồn, truyền tham số, phân trang, kiểm tra và chuẩn hóa dữ liệu.
- Làm trước luồng tối thiểu: một trạm, khoảng thời gian nhỏ → gọi API → xử lý → endpoint trả dữ liệu.
- Sau đó hoàn thiện thêm/cập nhật SQLite, chống trùng, đọc lại và nút cập nhật theo yêu cầu.
- Xử lý timeout, mất kết nối, dữ liệu rỗng/thiếu, lỗi xác thực và vượt hạn mức; retry có giới hạn theo chính sách thiết kế.
- Giữ khóa API ở backend qua biến môi trường; ghi log lỗi không chứa bí mật.
- Xây endpoint danh sách, tìm kiếm, lọc, dữ liệu chart và thống kê. Tái sử dụng dữ liệu SQLite; lịch tự thu thập chỉ xét nếu bổ sung mở rộng.

Kết quả: backend lấy, xử lý, lưu và cung cấp dữ liệu đúng yêu cầu, có kiểm thử và bằng chứng đối chiếu.

### Bước 6. Xây dựng frontend và tích hợp hệ thống

- Ngay khi endpoint tối thiểu ở bước 5 chạy được, dựng màn hình thử để hiển thị dữ liệu thật từ endpoint đó; sau đó tiếp tục hoàn thiện backend/frontend.
- Xây danh sách, chi tiết, tìm kiếm, lọc múi giờ/thời gian và phân trang theo phạm vi đã chốt.
- Kết nối backend, nút cập nhật, chart ba đường, chế độ giờ/ngày/tháng và bảng thống kê.
- Hiển thị đang tải, lỗi, rỗng, chưa kiểm tra và trạng thái xanh/vàng/xám; ghi nguồn và thời điểm dữ liệu.
- Điều chỉnh giao diện dùng được trên máy tính và điện thoại, kiểm tra thao tác thực tế trong trình duyệt.

Kết quả: người dùng thực hiện được các chức năng chính, với luồng gọi API → xử lý → hiển thị đã chạy từ sớm rồi mở rộng lưu trữ, tìm kiếm, lọc và thống kê.

### Bước 7. Kiểm thử và hoàn thiện

- Kiểm tra từng chức năng và toàn luồng từ nguồn API đến SQLite, backend và giao diện.
- Đối chiếu giá trị, đơn vị, timestamp và thống kê với response nguồn/bộ dữ liệu có kết quả biết trước.
- Thử phản hồi chậm, lỗi API, lỗi xác thực, hết hạn mức, dữ liệu rỗng và thiếu giờ.
- Kiểm tra cập nhật lặp không tạo bản ghi trùng, khởi động lại vẫn xem được dữ liệu và múi giờ không gây ghép sai.
- Kiểm tra chart, bộ lọc, bố cục máy tính/điện thoại; sửa lỗi và kiểm tra lại.

Kết quả: bảng kiểm thử có các cột ID, tình huống, bước thực hiện, kết quả mong đợi, kết quả thực tế, đạt/chưa đạt và đường dẫn evidence. Chỉ điền kết quả thực tế sau khi đã chạy kiểm tra.

### Bước 8. Đóng gói và triển khai

- Viết README hướng dẫn cài đặt, cấu hình, khởi tạo SQLite và chạy website.
- Chuẩn bị `.env.example`, danh sách dependency và script khởi tạo database theo thiết kế.
- Kiểm tra cài lại từ bộ mã nguồn trong môi trường local sạch; chạy lại các chức năng chính.
- Chuẩn bị dữ liệu mẫu và cách demo dự phòng nếu API gặp sự cố, hiển thị rõ nhãn “Dữ liệu mẫu”.
- Với phạm vi hiện tại, triển khai là chạy local trên máy demo; đưa lên Internet chỉ xét khi có yêu cầu bổ sung.

Kết quả: bộ mã nguồn có thể cài đặt lại, hướng dẫn sử dụng và website local sẵn sàng demo.

### Bước 9. Hoàn thiện báo cáo và bảo vệ

- Hoàn thiện báo cáo theo mẫu khoa/trường nếu có: giới thiệu, cơ sở lý thuyết, phân tích thiết kế, cài đặt, kiểm thử, kết quả và hướng phát triển.
- Nêu rõ phần tự xây dựng, phần dùng thư viện/dịch vụ và nguồn dữ liệu bên thứ ba.
- Chuẩn bị slide, kịch bản demo và phần trình bày dành cho một người.
- Giải thích được gọi API, chuẩn hóa/ghép dữ liệu, bảo vệ API key, xử lý lỗi, thống kê và hạn chế dữ liệu.

Kết quả: báo cáo, slide, mã nguồn và kịch bản bảo vệ hoàn chỉnh.

### Phân bổ 8 tuần

| Tuần | Bước trọng tâm | Mốc kiểm chứng |
|---|---|---|
| 1 | Bước 1–2 | Đề cương và kết quả gọi thử cả hai API, endpoint và response mẫu |
| 2 | Bước 3–4 | Thiết kế dựa trên kết quả API; khung dự án khởi động local được |
| 3 | Bước 5 và tích hợp tối thiểu bước 6 | Một trạm/khoảng thời gian nhỏ: gọi hai API → chuẩn hóa → hiển thị trên trình duyệt |
| 4 | Hoàn thiện bước 5, tiếp tục bước 6 | SQLite, cập nhật thủ công, chống trùng và xử lý lỗi hoạt động |
| 5 | Bước 6 | Danh sách, tìm kiếm, bộ lọc, phân trang, chart và trạng thái dữ liệu |
| 6 | Hoàn thiện bước 6, bắt đầu tổng kiểm bước 7 | Tổng hợp giờ/ngày/tháng và thống kê được đối chiếu; giao diện dùng được trên máy tính/điện thoại |
| 7 | Bước 7–8 | Sửa lỗi, bảng kiểm thử có evidence, thử cài lại và demo dự phòng |
| 8 | Hoàn thiện bước 8–9 | README, báo cáo, slide, demo trọn luồng; dự phòng sửa lỗi |

### Cách thực hiện xuyên suốt

- Làm luồng nhỏ chạy được trước, mở rộng từng chức năng sau; không đợi hoàn thành mọi thành phần mới tích hợp.
- Kiểm thử và cập nhật tài liệu trong mỗi bước. Bảng kiểm thử được bổ sung dần, không để đến tuần 7 mới bắt đầu ghi nhận.
- Mỗi task có mục tiêu, danh sách file, đầu ra, tiêu chí hoàn thành và lệnh/kịch bản kiểm tra; lưu output, ảnh hoặc response đã loại bí mật khi phù hợp.
- Phân biệt việc đã làm, việc đã kiểm chứng và việc còn dự kiến; không đánh dấu hoàn thành chỉ vì đã tạo file.
- Báo cáo được ghi chú từ đầu và hoàn thiện ở bước 9. Chức năng mở rộng chỉ làm khi chức năng bắt buộc đã đạt kiểm thử và còn thời gian.

Trạng thái cập nhật 16/10/2026: đã có tài liệu phạm vi bước 1 và thiết kế đề xuất bước 3; bước 2 có khảo sát nhưng chưa đủ evidence API; bước 4 mới kiểm tra hiện diện công cụ và lập kế hoạch. Chưa triển khai code, cấu hình môi trường hay chạy test sản phẩm. Lịch bên trên là khung tám tuần ban đầu; lịch tiếp theo và tiêu chí test nằm trong [kế hoạch coding/test](ke_hoach_coding_test.md).

## 7. Tiêu chí hoàn thành bản bắt buộc

- Làm theo hướng dẫn có thể cấu hình và mở website local.
- Danh sách trạm lấy từ OpenAQ; tìm kiếm và lọc múi giờ hoạt động.
- Chọn trạm, thời gian, bấm cập nhật có thể lấy và lưu dữ liệu thực tế từ hai nguồn.
- Chart hiển thị ba đường đúng đơn vị/thời gian; có tooltip và chuyển giờ/ngày/tháng.
- Thống kê và tỷ lệ dữ liệu đúng khi đối chiếu với dữ liệu kiểm thử.
- Trạng thái đầy đủ/thiếu được đánh giá đúng khoảng thời gian; chưa kiểm tra và lỗi API có nhãn riêng.
- Giờ thiếu hiện khoảng trống, không bị biến thành số 0 hoặc dữ liệu nội suy.
- Cập nhật lặp lại không sinh dữ liệu trùng; khởi động lại vẫn xem được dữ liệu đã lưu.
- Có kiểm thử cho trường hợp đủ dữ liệu, thiếu một số giờ, thiếu toàn bộ một chỉ số và lỗi API; có kịch bản demo cùng bằng chứng chạy.

## 8. Những điểm cần xác minh trước thiết kế chi tiết

Đây là các việc nghiên cứu ở tuần 1, không phải cam kết API luôn đáp ứng:

1. Endpoint Open-Meteo cho dữ liệu mới nhất và lịch sử, độ trễ dữ liệu và cách kết hợp nguồn theo giai đoạn.
2. Metadata thành phố/quốc gia/múi giờ thực tế trên OpenAQ, cách phân trang danh mục và tìm kiếm.
3. Chọn cảm biến PM2.5 nếu một vị trí có nhiều cảm biến, cách chuẩn hóa đơn vị và khoảng thời gian đo.
4. Quy ước ngày bắt đầu/kết thúc, ghép theo giờ UTC và xác định giờ đã kết thúc để đánh giá dữ liệu đầy đủ.
5. Khả năng truy cập lịch sử dài, số lượng request và giới hạn tài nguyên; thiết kế chia đợt thay vì tải toàn bộ cùng lúc.
6. Phân biệt thiếu từ nguồn, chưa tải vào SQLite và lỗi truy vấn để không tô màu sai.

## 9. Tài liệu nguồn

- [OpenAQ — Locations](https://docs.openaq.org/api/operations/locations_get_v3_locations_get): metadata vị trí, cảm biến và múi giờ.
- [OpenAQ — Measurements](https://docs.openaq.org/resources/measurements): dữ liệu đo và tổng hợp theo thời gian, thông tin coverage.
- [OpenAQ — Pagination](https://docs.openaq.org/using-the-api/pagination): truy vấn danh mục/dữ liệu theo trang.
- [OpenAQ — Rate limits](https://docs.openaq.org/using-the-api/rate-limits): giới hạn request và xử lý HTTP 429.
- [OpenAQ — API Key](https://docs.openaq.org/using-the-api/api-key): xác thực truy cập API.
- [Open-Meteo — Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api): dữ liệu tái phân tích lịch sử, nhiệt độ và độ ẩm theo giờ.
- [Open-Meteo — Weather API](https://open-meteo.com/en/docs): dữ liệu thời tiết hiện tại và theo giờ.
- [FastAPI](https://fastapi.tiangolo.com/), [Chart.js — Multi Axis](https://www.chartjs.org/docs/latest/samples/line/multi-axis.html), [SQLite](https://www.sqlite.org/zeroconf.html): tài liệu công nghệ đã chọn.
