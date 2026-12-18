# Hướng dẫn tự kiểm tra Open-Meteo và OpenAQ trong 1 ngày

Ngày soạn: 11/10/2026. Thuộc bước 2 — Khảo sát, lựa chọn và thử nghiệm API.

Đây là hướng dẫn thực hành, chưa phải báo cáo kết quả. Các status và cấu trúc dưới đây là kết quả mong đợi theo tài liệu; chỉ ghi “Đạt” sau khi bạn thực sự gọi API và kiểm tra response.

## 1. Lịch thực hành trong 1 ngày

Mục tiêu cuối ngày: có bộ request chạy lại được, response thật, bảng kiểm thử và kết luận API có đáp ứng đề tài không. Phạm vi là các endpoint cần cho đồ án và dữ liệu mẫu nhỏ; không phải kiểm chứng mọi endpoint hoặc tải toàn bộ lịch sử thế giới.

| Giờ gợi ý | Làm gì | Đọc mục | Đầu ra bắt buộc |
|---|---|---|---|
| 08:00–08:30 | Chuẩn bị Postman, khóa OpenAQ, thư mục evidence | 2, 3, 5 | Công cụ sẵn sàng, collection và khóa riêng tư |
| 08:30–09:15 | Open-Meteo hiện tại, lịch sử và múi giờ | 4 | OM-01, OM-02, OM-03 |
| 09:15–10:15 | Tìm PM2.5, trạm và cảm biến | 6 | AQ-01, AQ-02, AQ-03; ID/tọa độ thực tế |
| 10:15–10:30 | Nghỉ, lưu lại kết quả | 3 | Các response đã lưu |
| 10:30–11:30 | PM2.5 theo giờ, mới nhất và phân trang | 7, 8 | AQ-04, AQ-05, PAG-01, PAG-02, PAG-03 |
| 11:30–12:00 | Đối chiếu hai nguồn | 9 | JOIN-01 và ít nhất 3 dòng đối chiếu |
| 12:00–13:00 | Nghỉ trưa | | |
| 13:00–14:00 | Thử tham số sai, khóa sai, đường dẫn sai và dữ liệu rỗng | 10 | ERR-01 đến ERR-08, EMPTY-01 |
| 14:00–14:30 | Thử mất mạng/timeout, ghi hạn mức và điều kiện dùng | 10, 11 | NET-01, NET-02 và ghi chú nguồn |
| 14:30–14:45 | Nghỉ | | |
| 14:45–15:30 | Hoàn thiện báo cáo và xuất collection không có bí mật | 12, 13 | Bảng kết quả, danh mục endpoint, evidence |
| 15:30–17:00 | Dự phòng: sửa request lỗi, thử cảm biến khác, kiểm tra lại | 14 | Các điểm chưa đạt có kết luận rõ |

Nếu bắt đầu vào giờ khác, giữ thời lượng tương ứng. Chỉ dùng một trạm và khoảng 1–2 ngày; nếu ổn mới mở rộng 7 ngày trong giờ dự phòng. Chưa cần xây backend, SQLite hoặc dashboard.

Ưu tiên tạo khóa OpenAQ ngay đầu ngày. Nếu không lấy được khóa, vẫn làm phần Open-Meteo và khảo sát tài liệu; các bài OpenAQ có xác thực ghi “Bị chặn: chưa có khóa”, không ghi đã hoàn thành toàn bộ. Với một trạm không có dữ liệu, thử tối đa 3 cảm biến/khoảng thời gian trong 20 phút rồi ghi vấn đề để tránh mất cả ngày.

## 2. Hiểu các khái niệm trước khi thao tác

- Endpoint: địa chỉ của một chức năng API, ví dụ `/v3/locations` để lấy danh sách địa điểm.
- Method: loại yêu cầu. Trong bài này chủ yếu dùng `GET` để đọc dữ liệu.
- Query parameters: bộ lọc sau dấu `?`, ví dụ `limit=2&page=1`.
- Path parameter: giá trị nằm trong đường dẫn, ví dụ mã trạm trong `/v3/locations/123`.
- Header: thông tin đi kèm request, ví dụ `X-API-Key`.
- Response: kết quả API trả về, gồm status, headers và body.
- JSON: dữ liệu có cặp tên/giá trị; `{}` là object, `[]` là danh sách, `null` là không có giá trị.
- HTTP 200 chỉ xác nhận request thành công; vẫn phải kiểm tra có bản ghi và đủ dữ liệu cần dùng hay không.

## 3. Chuẩn bị Postman và nơi lưu bằng chứng

1. Cài/mở [Postman](https://www.postman.com/downloads/). Dùng ứng dụng desktop để gửi request trực tiếp từ máy.
2. Tạo collection tên `Weather-Air-API-Survey` để lưu các request.
3. Trong collection tạo hai folder `Open-Meteo` và `OpenAQ`.
4. Tạo request mới, chọn `GET`, nhập URL, bấm `Send`; xem status, thời gian phản hồi, tab Body và Headers.
5. Dùng chế độ định dạng JSON trong Body để dễ đọc. Lưu request với tên ID ở bảng kiểm thử cuối tài liệu.
6. Trên máy, tạo thư mục `evidence/api_survey/` khi bắt đầu lưu kết quả. Với mỗi lần chạy, dùng thư mục con riêng theo ngày/giờ để tránh ghi đè bằng chứng.

Ví dụ một bài test có ba file:

```text
evidence/api_survey/<ngay-gio-chay>/OM-01_request.txt
evidence/api_survey/<ngay-gio-chay>/OM-01_response.json
evidence/api_survey/<ngay-gio-chay>/OM-01_result.txt
```

Request chỉ ghi method, URL và tên header; thay giá trị khóa bằng `[REDACTED]`. Response lưu nguyên body thực tế nếu không chứa bí mật. File kết quả ghi status, thời gian gửi, thời gian phản hồi, nhận xét và đạt/chưa đạt. Có thể chụp thêm ảnh status và JSON; tránh chụp màn hình có khóa.

### Thao tác chi tiết cho mỗi request

1. Trong collection, tạo HTTP request mới và đặt tên, ví dụ `OM-01_Current`.
2. Chọn method `GET` ở bên trái ô URL.
3. Dán URL đầy đủ trong hướng dẫn. Nếu URL đã có query, Postman sẽ đưa chúng vào Params; không nhập thêm hàng trùng tên.
4. Trong tab Authorization chọn `No Auth`. Riêng OpenAQ sẽ xác thực bằng header bạn thêm thủ công; không cần Bearer token.
5. Để Body trống. Với OpenAQ, vào Headers thêm đúng một dòng `X-API-Key` theo mục 5; Open-Meteo không dùng dòng này.
6. Save request vào folder phù hợp, rồi bấm Send một lần.
7. Đọc status (ví dụ 200 OK), thời gian phản hồi và Body. Bấm Headers ở vùng response để xem header trả về; đây là vùng khác với Headers của request.
8. Nếu thành công, làm checklist của bài test rồi lưu body. Dùng chức năng lưu/download response nếu có; hoặc copy riêng nội dung response vào file `.json` bằng trình soạn thảo và lưu UTF-8.
9. Điền kết quả ngay, không đợi cuối ngày. Khi sửa request, lưu bằng tên mới như `OM-01_retry1` để giữ bằng chứng lần trước.
10. Với bài thử lỗi, nhân bản request thành công, đổi tên ID rồi chỉ đổi tham số được yêu cầu. Không sửa request gốc.

Tên nút có thể khác giữa các phiên bản Postman; thao tác cần tìm là tạo request, Params, Headers, Body của response và lưu request.

### Mẫu nội dung file kết quả

```text
ID: OM-01
Thời điểm chạy (kèm múi giờ): <điền thực tế>
Method: GET
URL và query: <URL thực tế, không có API key>
Header xác thực: không dùng / X-API-Key: [REDACTED]
HTTP status: <điền thực tế hoặc “không có response”>
Thời gian phản hồi: <điền thực tế>
Content-Type response: <điền thực tế>
Số bản ghi/mốc giờ: <điền thực tế nếu áp dụng>
Các trường và đơn vị đã kiểm tra: <điền>
Giá trị null hoặc giờ thiếu: <điền>
Kết luận: Đạt / Chưa đạt / Bị chặn
Lý do: <điền>
Response: <đường dẫn file>
```

## 4. Open-Meteo: gọi request đầu tiên

### OM-01 — Dữ liệu hiện tại

Tạo request GET với URL sau, không cần header OpenAQ:

```text
https://api.open-meteo.com/v1/forecast?latitude=21.0245&longitude=105.84117&current=temperature_2m,relative_humidity_2m&timezone=UTC
```

Tọa độ này chỉ dùng để thử request, chưa phải lựa chọn trạm PM2.5 của dự án.

Trong tab Params, bạn sẽ thấy:

| Tham số | Ý nghĩa |
|---|---|
| latitude, longitude | Vĩ độ, kinh độ cần lấy thời tiết |
| current | Các chỉ số hiện tại muốn lấy |
| timezone | Múi giờ của timestamp trả về; dùng UTC để đối chiếu hai nguồn |

Bấm Send và kiểm tra:

- Status mong đợi: 200, body đọc được dưới dạng JSON.
- Có `current.time`, `current.temperature_2m`, `current.relative_humidity_2m` và `current_units`.
- Đọc đơn vị thực tế; kiểm tra nhiệt độ/độ ẩm có giá trị số hay null.
- Ghi thời điểm dữ liệu, không dùng thời điểm bấm Send thay cho thời điểm dữ liệu.
- Tọa độ response có thể là tọa độ ô lưới mô hình, không nhất thiết trùng tuyệt đối tọa độ request.

Lưu request, response và kết quả. Tham khảo [Weather API](https://open-meteo.com/en/docs).

### OM-02 — Lịch sử theo giờ

Tạo request GET:

```text
https://archive-api.open-meteo.com/v1/archive?latitude=21.0245&longitude=105.84117&start_date=2025-01-01&end_date=2025-01-02&hourly=temperature_2m,relative_humidity_2m&timezone=UTC
```

Khoảng 2025-01-01 đến 2025-01-02 là ví dụ lịch sử cố định để dễ chạy lại.

Kiểm tra status 200; tìm `hourly_units` và `hourly`. Trong `hourly` có ba mảng:

```text
time[i]                  → thời điểm của phần tử thứ i
temperature_2m[i]        → nhiệt độ tại phần tử thứ i
relative_humidity_2m[i]  → độ ẩm tại phần tử thứ i
```

Ba mảng phải có cùng độ dài. Với hai ngày trọn vẹn theo UTC, mong đợi 48 mốc giờ. Kiểm tra mốc đầu/cuối, thứ tự thời gian, bước một giờ, số giá trị null và đơn vị. Có 48 timestamp không đồng nghĩa có 48 giá trị hợp lệ cho mỗi chỉ số.

Để không phải đếm bằng mắt, ở request OM-02 mở `Scripts → Post-response` (phiên bản cũ có thể gọi là Tests), dán đoạn kiểm tra dưới đây rồi Send. Đọc tab Test Results. Chỉ dùng đoạn này cho OM-02 với đúng hai ngày UTC, không gắn chung cả collection:

```javascript
pm.test("HTTP 200", () => pm.response.to.have.status(200));
pm.test("48 moc gio UTC va hai mang gia tri dong bo", () => {
  const d = pm.response.json();
  const h = d.hourly;
  pm.expect(h.time).to.be.an("array").with.lengthOf(48);
  pm.expect(h.temperature_2m).to.have.lengthOf(48);
  pm.expect(h.relative_humidity_2m).to.have.lengthOf(48);
  pm.expect(h.time[0]).to.eql("2025-01-01T00:00");
  pm.expect(h.time[47]).to.eql("2025-01-02T23:00");
  pm.expect(d.utc_offset_seconds).to.eql(0);
  for (let i = 1; i < h.time.length; i++) {
    const gap = Date.parse(h.time[i] + "Z") - Date.parse(h.time[i - 1] + "Z");
    pm.expect(gap).to.eql(3600000);
  }
});
pm.test("Don vi dung va co gia tri so cho ca hai chi so", () => {
  const d = pm.response.json();
  pm.expect(d.hourly_units.temperature_2m).to.eql("°C");
  pm.expect(d.hourly_units.relative_humidity_2m).to.eql("%");
  for (const field of ["temperature_2m", "relative_humidity_2m"]) {
    const values = d.hourly[field];
    pm.expect(values.every(v => v === null || typeof v === "number")).to.eql(true);
    pm.expect(values.some(v => typeof v === "number")).to.eql(true);
  }
});
```

Các test trên kiểm tra cấu trúc và có dữ liệu, chưa khẳng định không thiếu giá trị. Để ghi số thiếu, đếm null trong hai mảng; có thể xem bằng Console với biểu thức `console.log(d.hourly.temperature_2m.filter(v => v === null).length)` đặt trong script có khai báo `d`. Không log request/header chứa khóa.

Khi nhân bản OM-02 thành OM-03 hoặc JOIN-01, xóa phần script cố định ngày/UTC này hoặc sửa kỳ vọng tương ứng; không kết luận API lỗi chỉ vì quên đổi test.

Dữ liệu lịch sử là dữ liệu tái phân tích/mô hình; không ghi trong báo cáo rằng đây là nhiệt độ do thiết bị OpenAQ đo. Tham khảo [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api).

### OM-03 — Đổi múi giờ

Nhân bản OM-02, đổi `timezone=Asia/Ho_Chi_Minh`. So sánh `timezone`, `utc_offset_seconds`, mốc đầu/cuối với bản UTC. Ngày được yêu cầu lúc này là ngày địa phương, nên không ghép hai response bằng cùng chỉ số mảng; phải quy về cùng thời điểm UTC trước khi đối chiếu giá trị.

### Open-Meteo có phân trang không?

Hai endpoint thời tiết đang khảo sát không dùng `page/limit` để phân trang. Giảm/chia khoảng `start_date`–`end_date` khi tải lịch sử dài. Không thêm `page=2` rồi coi HTTP 200 là bằng chứng API hỗ trợ phân trang: tham số không được hỗ trợ có thể bị bỏ qua.

## 5. Chuẩn bị khóa OpenAQ

1. Đăng ký tài khoản tại [OpenAQ Explorer](https://explore.openaq.org/register).
2. Vào [Account](https://explore.openaq.org/account) để lấy API key.
3. Trong Postman, lưu khóa ở Vault hoặc biến cục bộ riêng tư tên `OPENAQ_API_KEY`. Không chia sẻ/sync giá trị bí mật, không xuất environment có chứa khóa.
4. Nếu dùng Vault, tạo secret tên `openaq-key`, dùng `{{vault:openaq-key}}` làm giá trị header. Nếu dùng biến cục bộ, dùng `{{OPENAQ_API_KEY}}`.
5. Chỉ trong request OpenAQ, tab Headers thêm `X-API-Key` với tham chiếu tương ứng. Không đặt khóa ở query URL hoặc header chung cho cả collection có Open-Meteo.

Ví dụ cấu hình header dùng biến cục bộ:

```text
X-API-Key: {{OPENAQ_API_KEY}}
```

Postman không tự đọc file `.env` của dự án. Chỉ cấu hình khóa tại công cụ bạn đang dùng; không cần gửi khóa cho agent để thực hiện hướng dẫn này. Xem [hướng dẫn khóa OpenAQ](https://docs.openaq.org/using-the-api/api-key).

## 6. OpenAQ: tìm trạm và chọn đúng cảm biến

### AQ-01 — Tra danh mục chỉ số

Gọi GET `https://api.openaq.org/v3/parameters?limit=100&page=1` với header khóa.

Tìm trong `results` phần tử có `name` là `pm25`; ghi lại `id` và `units`. Nếu chưa thấy, đọc metadata và chuyển trang. Không lấy ID của chỉ số khác hoặc coi ID chỉ số là ID cảm biến.

### AQ-02 — Lấy danh sách trạm

Gọi GET `https://api.openaq.org/v3/locations`, nhập ở tab Params:

| Key | Value |
|---|---|
| parameters_id | ID PM2.5 vừa lấy |
| limit | 2 |
| page | 1 |
| order_by | id |
| sort_order | asc |

Có thể thêm `iso=VN` để thử Việt Nam. Nếu kết quả rỗng, ghi nhận rồi bỏ `iso` để tìm trạm khác có dữ liệu cho bài test.

Response mong đợi có `meta` và mảng `results`. Với một phần tử, ghi lại:

- `id`: mã địa điểm, đặt tên ghi chú là `location_id`.
- `name`, `locality`, `country`, `timezone`, `coordinates`.
- Trong `sensors`, chọn phần tử có `parameter.name=pm25`; lấy `sensors[].id`, đặt tên ghi chú là `sensor_id`.
- Đơn vị từ `parameter.units`; nguồn/provider và thông tin license nếu có.

`location_id` và `sensor_id` phục vụ các endpoint khác nhau. Nếu một trạm có nhiều cảm biến PM2.5, ghi lại tình huống đó; dùng một cảm biến cụ thể cho bài thử và chưa kết luận quy tắc chọn cảm biến cho sản phẩm.

Lọc múi giờ/tên thành phố là nhu cầu của website. Danh sách tham số của endpoint locations đã khảo sát không liệt kê bộ lọc timezone hoặc tìm tên thành phố; dự kiến backend sẽ xử lý trên metadata. Một request có tham số tự thêm trả 200 không chứng minh đã lọc đúng. Xem [Locations](https://docs.openaq.org/api/operations/locations_get_v3_locations_get).

### AQ-03 — Kiểm tra cảm biến và khoảng lịch sử

Gọi GET:

```text
https://api.openaq.org/v3/sensors/<sensor_id>
```

Thay `<sensor_id>` bằng số thực tế, bỏ cả dấu `< >`. Kiểm tra `results`, `parameter`, `datetimeFirst`, `datetimeLast` và `latest` nếu có. Chọn 1–2 ngày nằm giữa thời điểm đầu/cuối và đã kết thúc để thử lịch sử. Metadata đầu/cuối không đảm bảo mọi giờ ở giữa đều có dữ liệu. Nếu không có dữ liệu, thử khoảng khác hoặc cảm biến khác và ghi lại.

Tham khảo [Sensors](https://docs.openaq.org/api/operations/sensor_get_v3_sensors__sensors_id__get).

### Phiếu thông tin trạm — điền trước khi làm tiếp

Copy bảng này vào báo cáo, điền từ response, không lấy các số ID minh họa trên Internet:

| Thông tin | Giá trị thực tế |
|---|---|
| ID chỉ số PM2.5 | |
| location_id | |
| Tên trạm / locality / quốc gia | |
| sensor_id PM2.5 | |
| Đơn vị PM2.5 | |
| Latitude / longitude | |
| Timezone | |
| datetimeFirst.utc | |
| datetimeLast.utc | |
| Hai ngày lịch sử chọn để thử | |
| Provider / license | |

Ví dụ giả định: nếu cảm biến có dữ liệu từ 2025-01-01 đến 2025-01-31, có thể thử 2025-01-15 và 2025-01-16. Đây chỉ là cách chọn khoảng, không phải thông tin một trạm thật. Nếu ngày cuối rất mới, chọn một khoảng đã qua ít nhất một tuần và nằm trong metadata để giảm ảnh hưởng độ trễ lịch sử thời tiết.

## 7. OpenAQ: lấy lịch sử PM2.5 và kiểm tra JSON

### AQ-04 — Dữ liệu theo giờ

Gọi GET `https://api.openaq.org/v3/sensors/<sensor_id>/hours`.

Nhập Params sau, thay ngày bằng khoảng thực tế đã chọn:

| Key | Value minh họa |
|---|---|
| datetime_from | 2025-01-01T00:00:00Z |
| datetime_to | 2025-01-03T00:00:00Z |
| limit | 2 |
| page | 1 |

Tên query là `datetime_from`/`datetime_to`; các trường trong JSON có thể dùng tên kiểu `datetimeFrom`/`datetimeTo`. Không nhầm cách viết giữa query và response.

Kiểm tra `meta`, `results` và từng bản ghi: `value`, `parameter`, `period`, `coverage`, `flagInfo`. Đọc `period.datetimeFrom.utc` và `period.datetimeTo.utc` nếu có để biết khoảng giờ mà giá trị đại diện. `/hours` cung cấp giá trị theo giờ đã được tổng hợp trước. Xem [Hourly measurements](https://docs.openaq.org/api/operations/sensor_hourly_measurements_get_v3_sensors__sensors_id__hours_get).

Ghi nhận các điểm sau:

- Có đúng PM2.5 không? Đơn vị gì? Giá trị số hay null?
- Bản ghi đại diện cho khoảng nào? Mốc đầu/cuối truy vấn được tính bao gồm hay loại trừ?
- Có giờ thiếu hoặc hai bản ghi cùng khoảng giờ không?
- `coverage` có tồn tại không và thể hiện gì? Có một giá trị theo giờ chưa chắc dữ liệu đo bên trong giờ đó đầy đủ.
- Có cờ chất lượng không? Chưa tự coi mọi giá trị là hợp lệ nếu chưa hiểu cờ.

Không kết luận có 48 giờ đầy đủ chỉ vì đã yêu cầu hai ngày, và không nhầm `results.length=2` do `limit=2` với chỉ có hai giờ dữ liệu.

### AQ-05 — Dữ liệu mới nhất

Gọi GET `https://api.openaq.org/v3/locations/<location_id>/latest`.

Lấy phần tử có `sensorsId` khớp cảm biến PM2.5 đã chọn. Kiểm tra `value` và `datetime.utc/local`. Có thể endpoint trả nhiều loại cảm biến; không mặc định phần tử đầu là PM2.5. Giá trị mới nhất có thể đã cũ, cần so thời điểm dữ liệu với lúc kiểm tra. Xem [Latest](https://docs.openaq.org/api/operations/location_latest_get_v3_locations__locations_id__latest_get).

## 8. Kiểm tra phân trang OpenAQ

Thực hiện riêng cho danh sách locations và lịch sử hours:

1. Giữ nguyên các bộ lọc, dùng `limit=2&page=1`; lưu response.
2. Đổi duy nhất `page=2`; lưu response thứ hai.
3. Kiểm tra `meta.page`, số bản ghi và nội dung có khác trang 1 không.
4. Với locations, so `id`; với hours, so cảm biến và khoảng thời gian. Không so bằng `value`, vì hai giờ có thể cùng nồng độ.
5. Để kiểm tra đi đến hết dữ liệu, dùng khoảng lịch sử nhỏ và `limit=100`, tăng trang khi cần; ghi lại trang cuối và một trang sau cuối.

Theo tài liệu, limit mặc định là 100 và tối đa 1.000. Đừng dùng 1.000 ngay trong bài thử nếu không cần. `meta.found` có thể khác kiểu dữ liệu theo schema; không mặc định luôn là số nguyên. Dừng khi mảng kết quả rỗng hoặc đã xác nhận trang cuối, đặt giới hạn số trang thử và không lặp vô hạn. Nếu chưa tới cuối thì ghi “mới kiểm tra hai trang”, không ghi “đã tải hết”. Xem [Pagination](https://docs.openaq.org/using-the-api/pagination).

### Ba bài phân trang cần lưu riêng

- `PAG-01`: locations, limit=2, page=1 và page=2. Lưu cả hai response; so danh sách ID khi cùng bộ lọc và cùng thứ tự `id asc`.
- `PAG-02`: hours, khoảng đã có dữ liệu, limit=2, page=1 và page=2. Lưu cả hai response; ghi khoảng giờ của từng bản ghi để kiểm tra trùng/khác trang.
- `PAG-03`: hours, giới hạn khoảng khoảng 6 giờ đã biết có dữ liệu, limit=100. Gọi page=1 rồi page=2. Nếu trang 1 có ít hơn 100 và trang 2 rỗng, ghi đây là kết thúc phân trang của khoảng nhỏ đã thử. Nếu khác, lưu kết quả để tìm nguyên nhân; không đổi dữ liệu cho khớp kỳ vọng.

Không cần đi đến trang cuối của toàn bộ danh mục trạm trên thế giới trong ngày khảo sát này.

## 9. Đối chiếu hai nguồn tại cùng vị trí và thời gian

1. Lấy latitude/longitude từ trạm AQ-02.
2. Nhân bản OM-02; thay tọa độ bằng tọa độ trạm.
3. Chọn ngày lịch sử bao phủ khoảng PM2.5 có dữ liệu thật, đặt `timezone=UTC`.
4. Chọn vài mốc giờ PM2.5; ghi khoảng đo bắt đầu/kết thúc, nhiệt độ và độ ẩm tương ứng.
5. Không ghép theo thứ tự phần tử JSON. Hai nguồn có thể khác số bản ghi và ngữ nghĩa timestamp.
6. Nếu dùng đầu giờ hoặc cuối giờ để ghép, ghi rõ đó là quy tắc đang khảo sát; chưa kết luận phép ghép đúng khi chưa đối chiếu tài liệu.

Mẫu ghi chú:

| Mốc Open-Meteo UTC | Nhiệt độ | Độ ẩm | Khoảng PM2.5 UTC | PM2.5 | Ghi chú |
|---|---|---|---|---|---|
| Điền từ response | | | Điền cả đầu và cuối khoảng | | |

Kết quả cần trả lời được: có lấy được đủ ba chỉ số cho ít nhất một trạm trong một khoảng lịch sử chung không, và dữ liệu thiếu ở đâu. Muốn khảo sát nhiều năm thì tăng dần khoảng truy vấn sau bước này, không tải cả kho dữ liệu để chứng minh khả năng.

Đặt ID cho bài này là `JOIN-01`. Ví dụ nếu OpenAQ được gọi từ 2025-01-15T00:00:00Z đến 2025-01-17T00:00:00Z, gọi Open-Meteo với start_date=2025-01-15 và end_date=2025-01-16 để lấy hai ngày trọn vẹn. Vẫn phải kiểm tra các bản ghi sát ranh giới OpenAQ thực sự trả về.

Chọn ba khoảng PM2.5 có giá trị; ghi cả nhiệt độ/độ ẩm ở đầu và cuối khoảng nếu chưa chốt quy tắc ghép. Kết luận “có dữ liệu chung” là đủ cho bài khảo sát; lựa chọn đầu giờ/cuối giờ cho sản phẩm phải được ghi thành quyết định thiết kế sau đó.

## 10. Thử mã lỗi và dữ liệu rỗng

Nhân bản request đã chạy thành công trước mỗi bài thử. Mỗi lần chỉ thay một yếu tố, để biết nguyên nhân. Các bài thử validation OpenAQ vẫn dùng khóa hợp lệ; nếu khóa sai, lỗi xác thực có thể che lỗi tham số.

| ID | Cách thử | Mong đợi/cách đánh giá |
|---|---|---|
| ERR-01 | OM-01 đổi latitude thành 91 | Dự kiến HTTP 400, JSON mô tả tham số không hợp lệ |
| ERR-02 | OM-02 đổi hourly thành not_a_real_variable | Dự kiến 400, ghi nguyên body lỗi |
| ERR-03 | OM-02 đặt ngày bắt đầu sau ngày kết thúc | Dự kiến 400, ghi lỗi thực tế |
| ERR-04 | OpenAQ locations bỏ header khóa, bảo đảm không có auth kế thừa | Dự kiến 401; lưu status/body thực tế |
| ERR-05 | OpenAQ dùng khóa giả test-invalid-key | Dự kiến 401; nếu khác thì ghi khác biệt, không dùng khóa của người khác |
| ERR-06 | OpenAQ locations: page=abc, khóa hợp lệ | Dự kiến 422 và thông tin lỗi tham số |
| ERR-07 | OpenAQ locations: coordinates=21.0245,105.8412 và radius=25001 | Dự kiến 422 vì vượt giới hạn bán kính được tài liệu nêu |
| ERR-08 | Gọi đường dẫn không tồn tại /v3/this-endpoint-does-not-exist | Dự kiến 404; ghi response thực tế |
| EMPTY-01 | Cảm biến hợp lệ, khoảng ngày hoàn toàn trước datetimeFirst | Có thể 200 với results rỗng; kiểm tra thực tế, phân biệt với lỗi HTTP |
| NET-01 | Ngắt mạng rồi Send một request | Lỗi kết nối phía máy khách; thường không có HTTP status |
| NET-02 | Đặt request timeout rất ngắn rồi Send, sau đó phục hồi cấu hình | Có thể timeout phía máy khách; nếu vẫn thành công thì ghi chưa tái hiện |

Open-Meteo thường mô tả lỗi bằng `error`/`reason`; OpenAQ lỗi validation có thể dùng `detail`. Lưu đúng JSON thực tế, không tự viết body lỗi giả làm evidence.

Các mã 403, 405, 408, 410, 429 có trong tài liệu lỗi OpenAQ; xem ý nghĩa tại [OpenAQ Docs — Errors](https://docs.openaq.org/). Không phải mã nào cũng cần hoặc có thể tạo ra bằng một request bình thường.

Không cố vượt hạn mức để gây 429 hoặc gây lỗi máy chủ. Với 429/5xx chưa gặp, ghi “đã đọc tài liệu, chưa kiểm chứng live”; bài thử xử lý bằng mock sẽ thực hiện khi có backend. Timeout của Postman không được ghi là HTTP 408 nếu không nhận response 408.

### Cách thực hiện nhóm lỗi trong 60 phút

1. 10 phút: làm ERR-01, ERR-02, ERR-03 từ bản sao các request Open-Meteo. Đọc `reason`, ghi status và lưu response.
2. 10 phút: làm ERR-04, ERR-05 từ bản sao AQ-02. Bỏ tick header để thử thiếu khóa; bật lại rồi thay giá trị bằng `test-invalid-key` để thử khóa sai. Sau đó quay lại request AQ-02 gốc và xác nhận khóa thật vẫn hoạt động.
3. 15 phút: làm ERR-06, ERR-07, ERR-08 với khóa hợp lệ. Đọc `detail` nếu có, ghi tên trường gây lỗi. Nếu response là HTML thay vì JSON, lưu đuôi `.html`/`.txt` và ghi rõ, không đổi thành JSON giả.
4. 15 phút: làm EMPTY-01 từ AQ-04, chọn khoảng một ngày kết thúc trước `datetimeFirst.utc`. Nếu response khác 200/rỗng, ghi chính xác khác biệt.
5. 10 phút: kiểm tra evidence từng ca, ghi Pass/Fail theo kỳ vọng. Lỗi nhận được khác dự kiến là một phát hiện cần giải thích, không phải lý do sửa kỳ vọng hồi tố để có toàn Pass.

Với NET-01, chỉ ngắt mạng khi không ảnh hưởng tác vụ khác, thử một lần rồi bật lại ngay. NET-02: ghi lại timeout cũ trong Settings, đặt 1 ms nếu công cụ cho phép, thử một lần rồi phục hồi giá trị cũ. Request nhận response trước timeout thì ghi “chưa tái hiện”.

## 11. Xác thực, giới hạn và điều kiện sử dụng

Ghi ngày khảo sát vì chính sách có thể thay đổi:

- Open-Meteo Free API phục vụ phi thương mại; tài liệu hiện nêu ngưỡng 600 lượt/phút, 5.000/giờ, 10.000/ngày và giấy phép CC BY 4.0. Đọc cách tính request và điều kiện ở [Terms](https://open-meteo.com/en/terms) trước khi thử lịch sử dài.
- OpenAQ dùng khóa; tài liệu hiện nêu 60 lượt/phút và 2.000/giờ cho mức dùng thông thường. Trong response Headers, ghi lại các header hạn mức nếu có. Khi nhận 429, dừng và chờ theo hướng dẫn của nguồn. Xem [Rate limits](https://docs.openaq.org/using-the-api/rate-limits).
- Ghi nguồn Open-Meteo/OpenAQ và nhà cung cấp dữ liệu trạm. Kiểm tra license/điều kiện của nguồn trạm được chọn theo [OpenAQ Terms](https://docs.openaq.org/about/terms).
- API lịch sử có phạm vi và độ trễ phụ thuộc dataset/trạm. Không hứa tất cả trạm có đủ toàn bộ lịch sử hoặc dữ liệu hiện tại đồng thời.

## 12. Cách ghi kết quả và quyết định đã test xong

Tạo bản báo cáo riêng khi thực hành, ví dụ `docs/ket_qua_khao_sat_api.md`. Dùng bảng sau, thêm một dòng cho mỗi ID và lần chạy:

| ID | Ngày giờ | Method/URL/params | Mong đợi | Status và kết quả thực tế | Đạt/Chưa đạt/Chưa chạy | Evidence |
|---|---|---|---|---|---|---|
| OM-01 | | | 200, current có hai chỉ số và đơn vị | Chưa chạy | Chưa chạy | |
| OM-02 | | | Hai ngày UTC, mảng giờ đồng bộ | Chưa chạy | Chưa chạy | |
| AQ-04 | | | PM2.5 đúng cảm biến, có khoảng giờ và đơn vị | Chưa chạy | Chưa chạy | |

Một bài thử lỗi có thể “Đạt” khi API từ chối đúng request sai. Một request 200 có thể “Chưa đạt” nếu không có dữ liệu cần dùng. Luôn ghi lý do, không sửa kết quả thực tế cho giống mong đợi.

Checklist hoàn thành bước khảo sát:

- [ ] Có danh sách endpoint cần dùng và tham số thực tế đã chạy được.
- [ ] Có response thật của Open-Meteo hiện tại/lịch sử và OpenAQ locations/sensor/hours/latest.
- [ ] Xác định được một location_id, sensor_id PM2.5, tọa độ, múi giờ và khoảng lịch sử chung của hai nguồn.
- [ ] Kiểm tra phân trang locations và hours, ghi rõ mức độ đã thử và cách kết thúc.
- [ ] Hiểu khác biệt JSON mảng song song của Open-Meteo và mảng bản ghi của OpenAQ.
- [ ] Có kết quả thử lỗi, rỗng và kết nối; phân biệt trường hợp chưa kiểm chứng.
- [ ] Ghi giới hạn, chi phí/điều kiện sử dụng, nguồn và các quyết định còn thiếu.
- [ ] Evidence và collection xuất ra không chứa API key thật.

Khi xong, bạn có thể gửi bảng kết quả và response đã loại bí mật để review. Không cần gửi API key. Các vấn đề về lựa chọn cảm biến, ghép giờ, bộ lọc múi giờ và lịch sử chưa đủ sẽ được giải quyết trước bước thiết kế hệ thống.

## 13. Bộ tài liệu bàn giao cuối ngày

### Danh mục endpoint

Ghi trạng thái “Đã gọi thành công / Đã gọi nhưng lỗi / Chưa gọi” và evidence cho từng dòng:

| Nguồn | Method và endpoint | Tham số chính | Dùng để làm gì |
|---|---|---|---|
| Open-Meteo | GET api.open-meteo.com/v1/forecast | latitude, longitude, current, timezone | Nhiệt độ/độ ẩm mới nhất |
| Open-Meteo | GET archive-api.open-meteo.com/v1/archive | latitude, longitude, start_date, end_date, hourly, timezone | Lịch sử thời tiết |
| OpenAQ | GET api.openaq.org/v3/parameters | limit, page | Xác định ID chỉ số PM2.5 |
| OpenAQ | GET api.openaq.org/v3/locations | parameters_id, limit, page, order_by, sort_order; iso nếu dùng | Danh mục trạm có PM2.5 |
| OpenAQ | GET api.openaq.org/v3/sensors/{sensor_id} | ID trong path | Metadata cảm biến, phạm vi lịch sử |
| OpenAQ | GET api.openaq.org/v3/sensors/{sensor_id}/hours | datetime_from, datetime_to, limit, page | PM2.5 theo giờ |
| OpenAQ | GET api.openaq.org/v3/locations/{location_id}/latest | ID trong path | Giá trị mới nhất tại trạm |

### Cấu trúc báo cáo cần viết

1. Mục tiêu, ngày giờ và công cụ sử dụng.
2. Danh mục endpoint trên, xác thực, giới hạn và điều kiện dùng kèm link nguồn.
3. Phiếu thông tin trạm, cảm biến và khoảng thời gian đã thử.
4. Bảng kết quả từng ID: OM-01–03, AQ-01–05, PAG-01–03, JOIN-01, ERR-01–08, EMPTY-01, NET-01–02.
5. JSON: các trường cần dùng, kiểu dữ liệu, đơn vị, nullable; trích vài trường từ response thật và dẫn file đầy đủ.
6. Kết luận đáp ứng/chưa đáp ứng và những quyết định còn mở về thời gian, cảm biến, dữ liệu thiếu.

### Cách xuất và kiểm tra bằng chứng

1. Save toàn bộ request đã dùng vào collection.
2. Dùng chức năng Export collection của Postman nếu phiên bản đang dùng hỗ trợ. Nếu không, bàn giao request.txt và response riêng vẫn có thể tái hiện được.
3. Mở file xuất bằng trình soạn thảo; kiểm tra phần headers/auth/scripts/examples để chắc chắn không có khóa thật. Chỉ giữ tham chiếu biến/Vault.
4. Không xuất environment hoặc Vault chứa bí mật. Ảnh chụp chỉ gồm params, status, body và kết quả test đã che bí mật.
5. Kiểm tra từng dòng báo cáo mở được file evidence tương ứng.

Hoàn thành tốt ngày khảo sát khi có một trường hợp lấy được ba chỉ số cùng vị trí/khoảng lịch sử, phân trang đã được kiểm tra, lỗi phổ biến có evidence và endpoint đã được ghi đủ. Những ca bị chặn hoặc chưa tái hiện phải nêu rõ. Nếu hai nguồn chưa lấy được dữ liệu chung thì kết luận bước khảo sát còn vướng, không khẳng định đã đủ điều kiện thiết kế.

## 14. Gỡ lỗi nhanh để không mất cả ngày

| Hiện tượng | Kiểm tra theo thứ tự |
|---|---|
| Biến trong URL/header không được thay thế | Chọn đúng environment nếu dùng; kiểm tra tên biến/secret, giá trị cục bộ và Vault đã mở |
| OpenAQ 401 | Đúng host api.openaq.org, header X-API-Key được bật, không có khoảng trắng thừa, khóa còn hiệu lực |
| OpenAQ 422 | Xem trường trong detail; kiểm tra page/limit là số, latitude trước longitude, đúng định dạng ngày |
| HTTP 200 nhưng results rỗng | Đúng sensor_id, khoảng ngày nằm trong metadata; bỏ bộ lọc iso khi tìm trạm; thử trạm khác |
| Sensor không phải PM2.5 | Quay lại sensors của location, chọn bằng parameter.name; không lấy tùy ý phần tử đầu |
| Current có dữ liệu nhưng archive trống/gần hiện tại thiếu | Kiểm tra ngày/dataset và độ trễ lịch sử; thử khoảng đã qua ít nhất một tuần |
| Thời gian lệch 7 giờ | Kiểm tra timezone và UTC offset; dùng UTC khi đối chiếu, không chỉ so chuỗi giờ |
| Hai trang trả cùng ID | Kiểm tra page thực sự đổi trong URL gửi đi, không có hai tham số page; lưu cả response để đối chiếu |
| Chỉ có 2 dòng PM2.5 | Kiểm tra limit=2 trước khi kết luận thiếu dữ liệu |
| Body HTML/không có HTTP status | Phân biệt proxy, mất mạng, TLS và lỗi API; giữ nguyên evidence, không tắt kiểm tra TLS tùy tiện |
| 429 | Dừng gửi, xem header hạn mức và thời gian reset; chuyển sang ghi báo cáo trong lúc chờ |

Mỗi vướng mắc dành khoảng 10–15 phút để kiểm tra theo bảng. Nếu vẫn chưa được, ghi request đã che khóa, status/body và việc đã thử để nhờ hỗ trợ; không đổi hàng loạt tham số khiến không biết nguyên nhân.

Tham khảo thao tác công cụ: [Postman post-response tests](https://learning.postman.com/docs/tests-and-scripts/write-scripts/test-scripts), [biến cục bộ và chia sẻ](https://learning.postman.com/latest-v-12/docs/use/send-requests/variables/share-variables), [Postman Vault](https://learning.postman.com/latest-v-12/docs/use/postman-vault/manage-vault-secrets).
