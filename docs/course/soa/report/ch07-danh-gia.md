# Chương 7. Đánh giá

Chương này đối chiếu kết quả với từng yêu cầu của đề, rồi nêu điểm mạnh và hạn chế.

## 7.1. Đối chiếu với yêu cầu bắt buộc

Bảng 7.1 đối chiếu từng yêu cầu bắt buộc với phần việc và bằng chứng trong báo cáo.

| Yêu cầu | Kết quả trong WattPrint | Bằng chứng |
|---|---|---|
| Ít nhất 5 quy tắc nghiệp vụ | 15 quy tắc, mỗi quy tắc có `code` lỗi riêng | Bảng 1.2, OpenAPI |
| Ít nhất 3 service, mỗi service có mã và dữ liệu riêng | 5 service, 5 cơ sở dữ liệu, `check_ownership.py` báo 0 tham chiếu chéo | Bảng 2.1, 2.2 |
| Ít nhất 4 endpoint REST mỗi service, có lỗi 4xx nghiệp vụ, có OpenAPI | 8 tới 63 thao tác mỗi service, 85 thao tác qua Envoy, 5 tệp OpenAPI 3.1 | Bảng 3.1, 3.2 |
| Gateway là điểm vào duy nhất, không chứa luật nghiệp vụ | Envoy là điểm vào duy nhất của ứng dụng khách, chỉ xác thực, định tuyến, giới hạn tải | Mục 2.5, Bảng 3.5 |
| Timeout và thử lại, phân biệt 4xx với 503/504, địa chỉ từ biến môi trường, `GET /health` | `ServiceClient` dùng chung, timeout riêng từng đường gọi, `/api/v1/health` chạy `SELECT 1` | Bảng 4.2, 5.1, mục 5.4 |
| Luồng qua ít nhất 2 service có hoàn tác hoặc trạng thái chờ | Saga xóa tài khoản qua 4 bên có `COMPENSATED`, tạo khách có `PROVISIONING` và `ORPHAN` | Mục 4.4, 4.5 |
| Dockerfile mỗi service, Compose chạy bằng một lệnh | 5 Dockerfile, 22 container, `docker compose up -d --wait` không cần `.env` | Mục 6.1, 6.2 |
| Postman ít nhất 10 yêu cầu, ít nhất 2 tình huống lỗi có số liệu trước và sau | 64 yêu cầu, 0 lỗi. Tình huống lỗi đo trước và sau khi tách service | Bảng 5.3, 5.5, 6.4 |

Bảng 7.1. Đối chiếu với yêu cầu bắt buộc.

## 7.2. Đối chiếu với phần mở rộng

Bảng 7.2 làm tương tự cho bốn phần mở rộng.

| Phần mở rộng | Kết quả | Bằng chứng |
|---|---|---|
| Message broker, xử lý trùng, queue lỗi | RabbitMQ, outbox ở 3 service, inbox ở 3 service, 10 quorum queue đều có DLQ | Mục 4.3, Bảng 5.4 |
| Xác thực JWT ở gateway | `jwt_authn` kiểm chữ ký bằng khóa công khai của Keycloak, `ext_authz` hỏi quyền ở `account` | Mục 2.5 |
| Circuit breaker và bulkhead | Có ở `ServiceClient`, đo trên service bị treo | Mục 5.3, Bảng 5.5 |
| CI và theo dõi log | CI ba job ở mỗi lần đẩy mã. Mỗi dòng log mang `X-Request-Id` của yêu cầu | Mục 4.2, 6.4 |

Bảng 7.2. Đối chiếu với phần mở rộng.

## 7.3. Điểm mạnh

- **Ranh giới đo được.** Ranh giới service được kiểm bằng script trong CI, không chỉ vẽ trên sơ đồ. Một khóa ngoại hay câu SQL sang dữ liệu của service khác làm CI đỏ.
- **Lỗi khoanh trong service gây ra nó.** Bảng 5.2 cho thấy tắt một cơ sở dữ liệu hay một service chỉ làm lỗi các route cần đến nó. Ở bản một API, tắt TimescaleDB làm mọi route lỗi.
- **Không mất việc đã nhận.** Outbox, inbox, DLQ, hàng gửi thư và saga đều lưu trạng thái trong cơ sở dữ liệu. Vì vậy dừng một thành phần chỉ làm việc chậm lại, không làm mất việc.
- **Hợp đồng API được giữ.** OpenAPI xuất từ mã và được CI so khớp. Mỗi lỗi nghiệp vụ có `code` riêng, kể cả lỗi do Envoy sinh ra.

## 7.4. Hạn chế

Bảng 7.3 nêu các hạn chế còn lại, ảnh hưởng của từng hạn chế và hướng xử lý.

| Hạn chế | Ảnh hưởng | Hướng xử lý |
|---|---|---|
| `account` là điểm phụ thuộc của mọi route cần đăng nhập | `account` dừng thì mọi route cần đăng nhập trả 503 | Chạy nhiều bản `account`, hoặc cho Envoy nhớ kết quả `ext_authz` trong vài giây |
| Mỗi service chạy một bản | Chưa có cân bằng tải, Envoy không có máy thứ hai để chuyển tới | Chạy nhiều bản sau Envoy rồi bật `outlier_detection` |
| Giới hạn tần suất đếm trong bộ nhớ của từng tiến trình | Chạy N tiến trình thì giới hạn thực tế gấp N lần | Đưa bộ đếm vào cơ sở dữ liệu hoặc Redis khi chạy nhiều tiến trình |
| Địa chỉ upstream của Envoy viết trong `envoy.yaml` | Đổi địa chỉ service phải sửa tệp cấu hình | Dùng service discovery khi chạy nhiều máy |
| Luồng `copilot` tới `text2sql` không đi qua `ServiceClient` | Không có breaker trên đường này, lỗi hiện ra dưới dạng kết quả công cụ báo lỗi | Bọc luồng SSE bằng breaker riêng |
| Log chưa gom về một chỗ | Dò một yêu cầu qua nhiều service phải đọc log từng container theo `X-Request-Id` | Thêm Loki hoặc OpenTelemetry |
| Các service dùng chung `uv.lock` và `libs/wattprint_common` | Nâng phiên bản một thư viện chung ảnh hưởng mọi image | Tách gói chung thành thư viện có phiên bản riêng |
| Newman chưa chạy trong CI | Collection Postman chỉ chạy khi có stack đầy đủ trên máy | Thêm job dựng Compose rồi chạy Newman |
| Một test về lưu trữ dữ liệu theo giờ chập chờn trên CI | Lần chạy 50216715129 đỏ ở test này dù mã không đổi, chạy lại trên máy thì đạt | Cố định thời điểm trong test thay vì dùng giờ hệ thống |

Bảng 7.3. Hạn chế và hướng xử lý.
