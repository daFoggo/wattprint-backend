# M6 spec

Record: target.md 7.5, 10 (M6). Duyệt: ủy quyền 2026-12-03.

## Yêu cầu

| ID | Yêu cầu |
|---|---|
| R1 | Energy có `GET /internal/export/{dataset}` cho 12 tập: home, device, series, reading_1h, reading_1d, device_estimate_1h, device_estimate_1d, bill, bill_item, alert, suggestion, forecast_snapshot; và `GET /internal/export/erased`. Xác thực `X-Service-Key = TEXT2SQL_SERVICE_KEY`; khóa rỗng thì từ chối. Envoy đã trả 404 cho `/internal/*`. |
| R2 | Mỗi dòng xuất có đúng cột của view `copilot_ro` cùng tên, thêm `home_id`. Không xuất số đo thô, không xuất view `*_1m`. Bốn tập theo thời gian nhận `since`, phân trang theo khóa `(bucket, series_id)`. |
| R3 | Xóa lịch sử nhà cũng ghi `tb_erased_home` (`before` = mốc cắt); xóa cả nhà đã ghi sẵn. |
| R4 | Worker của agent kéo theo lịch (`ANALYTICS_PULL_SECONDS`, mặc định 300) vào schema `analytics`, một giao dịch mỗi lượt: áp tập xóa trước; 8 tập nhỏ thay toàn bộ; 4 tập thời gian thay cửa sổ `bucket >= max(bucket) - lookback` (30 ngày cho `_1h`, 60 ngày cho `_1d`), mỗi 24 giờ thay toàn bộ. Lỗi giữa chừng thì giữ bản cũ. |
| R5 | Agent có schema `copilot_ro` gồm 12 view `security_barrier` cùng tên, cùng cột, cùng quy tắc `daily`/`hourly` với energy, đọc từ `analytics`. Tên schema giữ nguyên để SQL sinh ra chạy được trên cả hai nơi (theo dõi tùy chỉnh). |
| R6 | Role `analytics_ro` chỉ đọc 12 view; không đọc được `analytics`, `public`, bảng token. Thiếu hoặc hết hạn token thì view trả 0 dòng. |
| R7 | `ChatIn.claim` (HMAC bằng `TEXT2SQL_SERVICE_KEY`, `home_id`, `detail`, `exp` ≤ 300 s) thay `scope_token`. Claim sai thì 401. Claim đúng thì agent ghi một token mờ (home, detail, hạn) và đặt GUC `app.copilot_token`; `user_id` trong body bị bỏ. |
| R8 | Copilot (`query_data`) và energy (tạo theo dõi tùy chỉnh) gửi claim; bỏ `POST /internal/tools/query_data/scope`. `tb_scope_token` ở lại energy cho việc chạy SQL theo dõi. |
| R9 | Connection của WattPrint trong agent trỏ sang `analytics_ro` trên PostgreSQL của agent, giữ nguyên id (metadata, chỉ mục vector giữ). Có lệnh đặt mật khẩu role và đổi URI. |
| R10 | Cổng host của account-db, copilot-db đổi sang 11112, 11113 để hai stack chạy cùng lúc. Worker của agent vào mạng compose của WattPrint qua file `compose.wattprint.yaml`. |

## Thiết kế và lựa chọn

- Cột hợp đồng nằm trong một file JSON giống nhau ở hai repo; mỗi repo có test đối chiếu phía mình. Cuối mốc so trực tiếp hai database.
- Khác target.md: view nằm trong schema `copilot_ro` (không phải `analytics`) để SQL không phải đổi tên; `analytics` chỉ chứa bảng nền. Bill không cần `lookback` vì thay toàn bộ (bỏ được điều "chưa kiểm mã billing").
- Nạp bằng `jsonb_populate_recordset`; xuất bằng `json_agg`.
- Không dùng hàng đợi job của ingestion: một nhịp trong vòng worker, lỗi thì lượt sau.

## Areas of concern

- SQL do LLM sinh: có thể gọi `set_config`; token mờ không đoán được và `analytics_ro` không đọc được bảng token.
- Bản đọc trễ tối đa một chu kỳ kéo; thành viên bị hạ mức: claim mới mang mức mới ngay, không phụ thuộc bản đọc.
- Dữ liệu đã xóa còn trong bản đọc tới lượt kéo kế tiếp; energy tắt thì còn lâu hơn.
- Dữ liệu cũ hơn cửa sổ được tính lại (nhà mới backfill) vào bản đọc ở lượt thay toàn bộ (≤ 24 giờ).
- Chỉ một worker kéo (`shortcut`).
