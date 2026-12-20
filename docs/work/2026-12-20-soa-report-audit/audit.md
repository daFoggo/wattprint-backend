# Rà soát báo cáo SOA với mã nguồn (20/12/2026)

Phạm vi: `docs/course/soa/report/ch01..ch08`, tài liệu đi kèm, README ba repo. Mốc mã: backend HEAD sau `7e462ce` chỉ thêm `57b4f40` (map 504 ở Envoy, báo cáo đã ghi) và commit test/docs, nên số đo trong báo cáo vẫn khớp mã.

Đã kiểm khớp, không ghi thành phát hiện: số thao tác OpenAPI và mã trạng thái (Bảng 3.1, 3.2, `count_openapi.py`), mọi giá trị Envoy ở Bảng 5.1 có mặt, RabbitMQ (10 queue, DLX, delivery limit 5), saga và trạng thái, compose (22 container, image, healthcheck), hằng số quy tắc nghiệp vụ, mã lỗi trong Bảng 1.2, 3.2, 3.3, 6.5, Postman (64 request, số assertion), số đo lỗi (khớp `fault-raw.txt`, `breaker-raw.txt`), CI (run 50215371867: 1638 passed, 398 passed), phiên bản (Next 16.4.6, React 19.3.0, RN 0.88.2, Expo ~58.1.4, Keycloak 26.4.7, Envoy 1.34.1), nội dung chữ của 6 hình SVG, `check_ownership.py` (0 vi phạm), API production `/demo/homes` (3 nhà).

## docs/course/soa/report/ch05-do-tin-cay.md

| Vị trí | Báo cáo ghi | Thực tế | Đề xuất sửa | Mức |
|---|---|---|---|---|
| ch05:26-34 (Bảng 5.1) | Không có dòng `energy` tới `account` | `common/membership.py:30` tạo `ServiceClient` mặc định (2 s, 2 lần thử lại) và cache kết quả 30 s | Thêm dòng: `\| \`energy\` tới \`account\` \| 2 s \| 2 lần \| Hỏi thành viên của nhà, nhớ 30 s \|` | thiếu |
| ch05:26-34 (Bảng 5.1) | Không có dòng `notification` tới `energy` | `notification_service/clients.py:21` dùng mặc định; gọi ở `services/sender.py:106`, `services/weekly.py:41` | Sửa dòng 28 thành: `\| \`notification\` tới \`account\`, \`energy\` \| 2 s \| 2 lần \| Hỏi địa chỉ, quyền người nhận và số liệu tổng kết tuần \|` | thiếu |
| ch05:21-22 | Route chậm liệt kê 20 s, 30 s, 90 s, 120 s | Còn 15 s cho làm mới/đăng xuất khách (`envoy/envoy.yaml:151`), 10 s cho đặt lại mật khẩu (`:156`), nghỉ tối đa 60 s cho SSE kết quả hành động và phát giọng nói (`:205-210`) | Dòng 22 thêm: `, 15 s làm mới hoặc đăng xuất khách, 10 s đặt lại mật khẩu`; dòng 24 đổi thành `Envoy tới luồng SSE của \`copilot\` \| Không giới hạn tổng, nghỉ tối đa 150 s cho chat, 60 s cho kết quả hành động và giọng nói` | nhỏ |

Các chương còn lại (ch01-ch04, ch06-ch08) không có sai lệch đã kiểm được với mã.

## wattprint-fastapi/README.md

| Vị trí | Báo cáo ghi | Thực tế | Đề xuất sửa | Mức |
|---|---|---|---|---|
| README.md:69 | "Envoy phục vụ 84 thao tác nghiệp vụ" | `count_openapi.py`: account 31 + energy 31 + copilot 15 + notification 8 = 85; báo cáo Bảng 3.1 và Hình 2.1 cũng ghi 85 | `Envoy phục vụ 85 thao tác nghiệp vụ.` | sai |
| README.md:102 | Schema `ai` là "bản cũ của bảng hội thoại chưa xóa" | Migration `20261209_c5e9a2d7f1b8` xóa các bảng `ai.ai_*` (`DROP_ORDER`) | `` `ai` (dữ liệu tham chiếu) `` | lỗi thời |
| README.md:142 | `/docs` bị Envoy trả 404, `envoy.yaml:152` | Route chặn nằm ở `envoy/envoy.yaml:160` | `envoy.yaml:160` | nhỏ |

## docs/system/architecture/target.md

| Vị trí | Báo cáo ghi | Thực tế | Đề xuất sửa | Mức |
|---|---|---|---|---|
| target.md:29 | energy "30: home 5, energy 7, …" | `openapi-energy.json` có 31 thao tác; thêm `/energy/away` | `31: home 5, energy 8, billing 4, expect 1, insight 13` | lỗi thời |
| target.md:34 | "Envoy chuyển 84 thao tác … `energy` (30)" | 85, energy 31 (`count_openapi.py`) | `Envoy chuyển 85 thao tác nghiệp vụ. Số này là tổng OpenAPI của \`account\` (31), \`energy\` (31), \`copilot\` (15) và \`notification\` (8)` | sai |
| target.md:310 | M1 "9 quy tắc nghiệp vụ" | Báo cáo Bảng 1.2 có 15 quy tắc, mỗi quy tắc có mã lỗi trong code | `15 quy tắc nghiệp vụ (báo cáo Bảng 1.2)` | lỗi thời |
| target.md:312 | "energy 30, copilot 10" | energy 31, copilot 15 (`openapi-*.json`) | `account 31, energy 31, copilot 15, notification 8` | sai |
| target.md:85 | notification → energy "1 / 5 s" | `notification_service/clients.py:21` dùng mặc định `ServiceClient`: kết nối 0,5 s, tổng 2 s (`libs/wattprint_common/wattprint_common/http.py:42-44`) | `0,5 / 2 s` | sai |
| target.md:87 | copilot → energy "15 công cụ", "1 / 30 s", "1 thử lại" | 19 công cụ ở energy; `copilot_service/services/tool_client.py:21-36`: connect 1, tổng 30 s, công cụ ghi 130 s, `retries=0` | `(19 công cụ đọc/ghi dữ liệu) \| 1 / 30 s, công cụ ghi 130 s \| 0` | sai |
| target.md:88 | `tools.py:828` | `copilot_service/services/tools.py` có 296 dòng; shortcut ở dòng 186 | `tools.py:186` | nhỏ |
| target.md:90 | account erase "0,5 / 10 s \| 2" | `account_service/services/clients.py`: energy, copilot dùng mặc định 0,5 / 2 s, 2 lần; notification `retries=1` | `0,5 / 2 s \| 2 (notification: 1)` | sai |
| target.md:93 | "saga ở `IDENTITY_DELETING`" | Không có trạng thái này. Khi Keycloak lỗi saga giữ `NOTIFICATION_ERASED`, ghi `attempts`, `last_error`, lùi `next_at` theo `KEYCLOAK_BACKOFF_S = (60, 300, 900, 3600)` (`services/demo.py:55`, `services/account.py:45`); báo cáo Hình 5.3 vẽ đúng | `saga giữ \`NOTIFICATION_ERASED\`, hẹn lại bằng \`next_at\`` | sai |
| target.md:211, 321 | "B4 đạt bằng CI chạy pytest và newman" | `.github/workflows/ci.yml` chỉ có job lint, test, text2sql; không chạy newman. Báo cáo mục 7.4 cũng ghi vậy | `B4 đạt bằng CI chạy ruff, pytest và bộ test text2sql; newman chạy tay trên stack cục bộ` | sai |
| target.md:82 | Envoy → account "0,5 / 2 s" | Cluster `account` có `connect_timeout: 1s` (`envoy/envoy.yaml:242`); ext_authz tổng 2 s (`:86`) | `1 / 2 s` | nhỏ |
| target.md:120 | Route công khai: health, GET demo/homes, POST guest, provinces | Còn POST `/demo/guest/mobile`, làm mới/đăng xuất khách, đặt lại mật khẩu, `OPTIONS` (`envoy/envoy.yaml:140-160`) | Thêm `POST /demo/guest/mobile`, `POST /demo/guest/refresh`, `POST /demo/guest/logout`, `POST /users/password-reset`, mọi `OPTIONS` | thiếu |
| target.md:11, 110 | "~105k số đo/nhà/ngày" | Báo cáo mục 2.3 đo khoảng 10 nghìn dòng/nhà/ngày | Ghi theo số đã đo ở báo cáo 2.3, hoặc bỏ con số | nhỏ |
| target.md:78 | `tools/services/tools.py:737-745` | Lời gọi energy → text2sql nay ở `tools.py:925-945` (`ServiceClient` ở `:934`) | `tools/services/tools.py:925-945` | lỗi thời |

Dòng 230, 255, 276, 300 là kế hoạch migration cũ (newman 14/14, 15 công cụ), giữ làm lịch sử, không tính.

## docs/course/soa/requirement-map.md

| Vị trí | Báo cáo ghi | Thực tế | Đề xuất sửa | Mức |
|---|---|---|---|---|
| requirement-map.md:69 | Lỗi gateway (401, 429, 503) là `{"code", "message"}`, `envoy.yaml:20-33` | `local_reply_config` trả `{code, detail}` cho 401, 503, 504, 429 (`envoy/envoy.yaml:21-35`); cùng dạng với lỗi service | `Lỗi do gateway tự sinh (401, 429, 503, 504) dùng cùng dạng \`{"code", "detail"}\` (\`envoy/envoy.yaml:21-35\`).` | sai |
| requirement-map.md (M4) | `docker-compose.yml:511-512`; `envoy.yaml:152,160-161` | Cổng ở `docker-compose.yml:529`; route chặn `/docs` ở `envoy.yaml:160`, `/internal` ở `:169` | Đổi số dòng như cột Thực tế | lỗi thời |
| requirement-map.md (B2) | `envoy.yaml:57,78-84` | ratelimit `:58-61`, ext_authz `:82-90` | `envoy.yaml:58-61,82-90` | lỗi thời |
| requirement-map.md (B3) | `envoy.yaml:223` | `circuit_breakers` ở `:236` | `envoy.yaml:236` | lỗi thời |
| requirement-map.md (M5) | `envoy.yaml:78-87`, `:174,182,191,220`; `tools.py:737-745` | `:82-90`; `:178,186,195,224`; `tools.py:925-945` | Đổi số dòng như cột Thực tế | lỗi thời |
| requirement-map.md (M1) | `services/demo.py:47-50`; `conversations.py:45` | Hằng số khách ở `demo.py:48-53`; `PER_MINUTE` ở `conversations.py:16`, kiểm ở `:46` | `demo.py:48-53`; `conversations.py:16,46` | lỗi thời |

## docs/course/soa/demo-runbook.md

| Vị trí | Báo cáo ghi | Thực tế | Đề xuất sửa | Mức |
|---|---|---|---|---|
| demo-runbook.md:14 | `/docs` 404 ở `envoy/envoy.yaml:152` | `envoy/envoy.yaml:160` | `envoy/envoy.yaml:160` | lỗi thời |
| demo-runbook.md:94 | ext_authz fail-closed ở `envoy/envoy.yaml:78-84` | `envoy/envoy.yaml:82-90` | `envoy/envoy.yaml:82-90` | lỗi thời |

## docs/course/soa/api/postman/README.md

| Vị trí | Báo cáo ghi | Thực tế | Đề xuất sửa | Mức |
|---|---|---|---|---|
| postman/README.md:3 | Mỗi bộ "tạo một khách demo ở đầu và xóa ở cuối" | Request cuối mỗi bộ là `POST /demo/guest/logout`, chỉ đăng xuất phiên Keycloak; khách tự hết hạn sau 24 giờ (`account_service/services/demo.py:48`) | `…tạo một khách demo ở đầu và đăng xuất ở cuối; khách tự bị xóa sau 24 giờ.` | nhỏ |
| postman/README.md:5, 8 | Cần chạy với `CONSENT_ENFORCED=true` | Compose đặt mặc định `true` (`docker-compose.yml:27,395,448`) | `Compose bật \`CONSENT_ENFORCED\` mặc định; chỉ cần stack đã seed nhà demo.` và bỏ tiền tố ở dòng 8 | nhỏ |

## wattprint-nextjs (README.md, docs/handoff.md) và wattprint-expo (README.md)

Không có sai lệch. Phiên bản (Next 16, React 19.3, Expo SDK 58, RN 0.88.2, Keycloak 26.4.7, Envoy 1.34.1, Uniwind 1.13, Skia 2.14, Victory Native 42, FlashList 2) khớp `package.json`; domain đúng production (`api-wattprint.ript.vn`, `auth-wattprint.ript.vn`, `wattprint-dashboard.vercel.app`); không còn `ptitai.org`.

## Đối chiếu yêu cầu đề bài (`de-bai-soa.pdf`)

| Mục | Yêu cầu | Báo cáo đáp ứng | Đạt |
|---|---|---|---|
| 1 | Bài toán, người dùng, ≥5 quy tắc | 15 quy tắc, Bảng 1.2 | có |
| 2 | Nhóm 3 người: ≥3 service, mã và dữ liệu riêng, lý do chia | 5 service, 5 DB, 0 tham chiếu chéo (`check_ownership.py`) | có |
| 3 | ≥4 endpoint/service, ≥1 4xx nghiệp vụ, OpenAPI riêng | 8 đến 63 thao tác, file `openapi-*.json` mỗi service | có |
| 4 | Gateway là điểm vào duy nhất, không luật nghiệp vụ | Envoy, chỉ cổng 21093 ra ngoài | có |
| 5 | Timeout, thử lại, 4xx khác 503/504, URL từ env, `/health` | `ServiceClient`, Bảng 5.1, `/health` chạy `SELECT 1` | có (Bảng 5.1 thiếu 2 đường gọi, xem trên) |
| 6 | Luồng ≥2 service, xử lý lỗi giữa chừng | Saga xóa tài khoản, cấp khách demo có hoàn tác | có |
| 7 | Dockerfile từng service, một lệnh `docker compose up` | 5 Dockerfile, 22 container | có |
| 8 | Postman ≥10 request, ≥2 kịch bản lỗi có số trước/sau | 64 request, 0 lỗi; Bảng 5.2, 5.4, 5.5 | có |
| +0,5 | RabbitMQ, consumer idempotent, DLQ | outbox, inbox, quorum queue, `.dlq` | có |
| +0,25 | JWT tại gateway | `jwt_authn` | có |
| +0,25 | Circuit breaker hoặc bulkhead | `ServiceClient` và `circuit_breakers` của Envoy | có |
| +0,25 | CI hoặc log tập trung | GitHub Actions (lint, test, text2sql) | có |
| Nộp | Báo cáo ≥30 trang, khai báo AI | PDF 58 trang; `build_docx.py:51,176` thêm mục "Khai báo sử dụng AI" | có |

## Ảnh chụp sản phẩm

Báo cáo chưa có ảnh giao diện nào; 7 hình hiện có đều là sơ đồ. Thư mục `report/img/` đã có `app-tong-quan.png` và `app-hoa-don.png` nhưng không chương nào dùng.

Đề xuất chính: thêm mục **1.5 Sản phẩm** ở `ch01-gioi-thieu.md`, sau Hình 1.1 và trước mục Phân công (đánh số lại thành 1.6). Đề bài chấm "Demo hệ thống chạy, luồng chính đúng" nên người đọc cần thấy sản phẩm trước khi đọc kiến trúc.

| Ảnh | Nguồn | Chỗ đặt |
|---|---|---|
| Dashboard web: trang Tổng quan | wattprint-dashboard.vercel.app, nhà demo | 1.5 |
| Android: Tổng quan (`app-tong-quan.png`) và Hóa đơn (`app-hoa-don.png`) | đã có sẵn | 1.5, hai ảnh đặt cạnh nhau |
| Web: Wappi chat có thẻ đề xuất hành động | dashboard | 4.6 (luồng Wappi, cạnh Hình 5.4) |
| Android: danh sách thông báo FCM | app | 4.3 hoặc mục sự kiện RabbitMQ, minh họa đầu ra của `notification` |
| Web hoặc app: màn xóa tài khoản (bước xác thực lại) | dashboard | 4.4 (saga xóa tài khoản) |
| Web: Cảnh báo và theo dõi | dashboard | 1.2 (quy tắc nghiệp vụ về cảnh báo) |
| Android: chọn nhà demo khi chưa đăng nhập | app | 4.5 (luồng cấp khách demo) |

Phương án gọn nếu bị giới hạn trang: chỉ thêm 1.5 với 4 ảnh (2 web, 2 app).

## Chưa kiểm

- `tests/contract/test_openapi_contract.py` cần database, không chạy (không dùng docker). Lịch sử git cho thấy OpenAPI được xuất lại ngày 18/12 sau khi thêm `/energy/away`, và `count_openapi.py` khớp báo cáo.
- Hành vi live của stack (thời gian hồi phục, DLQ) không đo lại; chỉ đối chiếu số trong báo cáo với tệp thô.
