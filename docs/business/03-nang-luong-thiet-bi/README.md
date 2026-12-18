# 03. Năng lượng và thiết bị

Core đọc công tơ, tổng hợp điện năng, ước lượng điện từng thiết bị bằng NILM và trả dữ liệu theo quyền trong hộ. Chủ hộ, thành viên và viewer demo xem trên web. Worker NILM và tiến trình replay ghi dữ liệu. Account, Copilot và Text2SQL gọi các route nội bộ. [Đăng ký router][main] · [Quyền trong hộ][membership] · [Tiến trình][compose]

## Nghiệp vụ

| Mã | Nghiệp vụ và người thực hiện | Quy tắc | API | Màn |
| --- | --- | --- | --- | --- |
| 03-NV-01 | Xem tổng quan điện. Thành viên hộ. | Core trả mẫu công suất gần nhất và điện hôm nay. Trường thiếu dữ liệu nhận `null`.<br>Thành viên xem theo ngày không nhận công suất tức thời. Điện hôm nay của họ chốt ở mốc 00, 06, 12 hoặc 18 giờ gần nhất. [Router][dashboard-api] · [Công tơ][meter] | `GET /energy/overview` | 03-MH-01 đến 03-MH-04 |
| 03-NV-02 | Xem chuỗi công tơ. Thành viên hộ. | `since` và `until` phải có múi giờ, `until` sau `since`, cách nhau tối đa 90 ngày.<br>`max_points` từ 1 đến 2.000, mặc định 600.<br>Core chọn bước từ 1 phút đến 1 ngày. Dữ liệu cũ có thể trả bước thô hơn kèm cờ `coarsened`.<br>Thành viên xem theo ngày chỉ nhận các ngày đã kết thúc.<br>Đầu vào sai trả 422. [Router][dashboard-api] · [Công tơ][meter] | `GET /energy/series` | 03-MH-01, 03-MH-02 |
| 03-NV-03 | Theo dõi trực tiếp. Thành viên xem theo giờ. | Luồng SSE phát lại mẫu 5 phút gần nhất, sau đó đọc mẫu mới mỗi 3 giây.<br>Luồng gửi sự kiện `reading` và `nilm.updated`.<br>Kết nối kéo dài tối đa 10 phút. Core đóng sớm khi client ngắt hoặc khi thành viên chuyển sang xem theo ngày. [Router][dashboard-api] · [Kiểm quyền][recheck] | `GET /energy/stream` | Không có UI |
| 03-NV-04 | Xem thiết bị ước lượng. Thành viên hộ. | Danh sách trả phòng, trạng thái, công suất, điện hôm nay, 7 ngày, tháng và mức tin cậy.<br>Mẫu cũ hơn 10 phút không dùng làm trạng thái hiện tại.<br>Chi tiết trả điện từng ngày, công suất và các lượt chạy 24 giờ.<br>Một lượt chạy nối các khoảng nghỉ đến 2 phút và có ít nhất 5 Wh.<br>Thiết bị ngoài hộ trả 404 `device_not_found`.<br>Thành viên xem theo ngày nhận trạng thái rỗng, không có công suất và lượt chạy.<br>Timeline chỉ dành cho thành viên xem theo giờ.<br>Dữ liệu thiết bị chỉ đọc, Core không điều khiển thiết bị. [Router][devices-api] · [Dịch vụ thiết bị][devices] | `GET /energy/devices`, `GET /energy/devices/{device_id}`, `GET /energy/activity` | 03-MH-01 đến 03-MH-04 |
| 03-NV-05 | Xem thời tiết. Thành viên hộ. | `lang` nhận `vi` hoặc `en`, mặc định `vi`.<br>Hộ có tỉnh dùng OpenWeather, cache 10 phút.<br>Hộ chưa có tỉnh dùng thời tiết ERA5 đã lưu cho hộ.<br>Kết quả gồm hiện tại và 24 giờ tới theo bước 3 giờ.<br>Không có vị trí và dữ liệu lưu thì trả 404 `home_location_unset`.<br>OpenWeather thiếu khóa hoặc lỗi trả 503 `weather_unavailable`. [Router][weather-api] · [Dịch vụ][weather] | `GET /energy/weather` | 03-MH-01 |
| 03-NV-06 | Nạp số đo và replay. Vận hành. | Ops tìm công tơ theo serial.<br>Mẫu trùng giữ bản đầu.<br>Replay phát dữ liệu REFIT cho nhà demo, bù khoảng thiếu rồi ghi tiếp.<br>Chi tiết ở [mục nạp số đo và replay](#nap-so-do). | Hàm nội bộ và CLI | 03-MH-01 đến 03-MH-04 |
| 03-NV-07 | Phân rã điện thành thiết bị. Worker NILM. | Worker chọn hộ có công tơ chính và mô hình đang bật.<br>Worker quét mỗi 60 giây.<br>Chi tiết ở [mục phân rã điện bằng NILM](#nilm). | Worker | 03-MH-01 đến 03-MH-04 |
| 03-NV-08 | Xuất bản sao phân tích. Text2SQL. | Text2SQL dùng khóa export riêng.<br>Core chỉ trả các bảng và chuỗi trong danh sách cho phép.<br>`limit` từ 1 đến 20.000, mặc định 5.000. Dataset lạ trả 404.<br>Route `erased` báo mốc đã xóa để Text2SQL xóa theo. [Export][export-api] · [Đồng bộ][sync] | `GET /internal/export/{dataset}`, `GET /internal/export/erased` | Không có UI |
| 03-NV-09 | Chạy công cụ cho Wappi. Copilot. | Có 15 công cụ: `devices_breakdown`, `current_bill`, `bill_forecast`, `bill_history`, `device_forecast`, `explain_usage`, `compare_periods`, `weather`, `cohort`, `alerts`, `standby`, `propose_plan`, `create_watch`, `list_watches`, `cancel_watch`.<br>Viewer demo không chạy được `create_watch` và `cancel_watch`.<br>Mức theo ngày chặn `standby` và `explain_usage` cho hôm nay.<br>Công cụ ghi cần `Idempotency-Key`, thiếu thì trả 422.<br>Khóa đã xong trả lại kết quả cũ. Khóa đang chạy trả 409. Tên công cụ lạ trả 404. [Router][tools-api] · [Công cụ][tools] | `POST /internal/tools/{name}` | Không có UI |
| 03-NV-10 | Kê dữ liệu gửi ra và xóa theo người dùng. Account. | Account đọc nhật ký gửi ra 30 ngày.<br>Lệnh xóa chạy nền theo khóa idempotency. Core trả 202 khi đang chạy và 200 khi xong.<br>Lệnh lỗi hoặc treo quá 15 phút được chạy lại.<br>Core xóa dữ liệu insight của người đó.<br>Người đó là chủ duy nhất thì Core xóa cả hộ và số đo. [API nội bộ][energy-internal] · [Xóa hộ][home] | `GET /internal/energy/outbound`, `POST /internal/energy/users/{user_id}/erase` | Không có UI |
| 03-NV-11 | Dựng nhà demo. Vận hành. | Script tạo tài khoản, thành viên, hộ, công tơ, mô hình và tên thiết bị theo `demo_homes.toml`.<br>Script nạp thời tiết, lịch sử số đo và kịch bản lò sưởi.<br>Docker Compose mặc định dựng hộ `2`, đổi bằng `DEMO_HOMES`. [Seed][seed] · [Cấu hình][demo-homes] | CLI | Không có UI |
| 03-NV-12 | Bật và tắt sự kiện demo. Vận hành. | Có năm sự kiện: `forgotten_load`, `base_up`, `away`, `cold_spell`, `echo_run`.<br>Replay cộng sự kiện vào số đo của nhà demo.<br>`cold_spell` chỉ đổi thời tiết.<br>Mô hình mức dùng không học các giờ có sự kiện. [Lệnh][scenario] · [Tác động][scenarios] | CLI | Không có UI |
| 03-NV-13 | Rút ngắn thời hạn lưu số đo. Vận hành. | Mặc định script chỉ xem trước.<br>`--apply` xóa dữ liệu và không khôi phục được. `--revert` chỉ trả lại chính sách cũ.<br>Số đo thô còn 30 ngày, bản 1 phút 90 ngày, bản giờ 400 ngày, bản ngày 800 ngày.<br>Lượt chạy thiết bị còn 90 ngày. [Script][retention] | CLI | Không có UI |
| 03-NV-14 | Bù ước lượng thiết bị cho nhà demo. Vận hành. | Script sinh ước tính cho các ngày còn thiếu, tới checkpoint hiện tại.<br>Script không đổi checkpoint và bỏ qua ngày đã có số. [Script][backfill] | CLI | 03-MH-01 đến 03-MH-04 |
| 03-NV-15 | Nhận biết thời gian vắng nhà. Thành viên hộ. | Core tự tìm từ số đo của chính hộ, không dùng ngày lễ hay cấu hình: ít nhất 24 giờ liền chỉ còn mức nền (ngưỡng p5 công suất giờ của 28 ngày trước), không có thiết bị lớn bật, và điện mỗi ngày dưới một nửa ngày thường của hộ.<br>Hộ mới dưới 7 ngày đủ số, hoặc hộ phẳng quá nửa thời gian, không bao giờ bị đánh dấu.<br>Thành viên xem theo ngày chỉ nhận trọn các ngày đã qua có từ 18 giờ vắng.<br>Mô hình dự báo, mức 7 ngày, thói quen có người, lịch sử thiết bị và ngày của kế hoạch tiết kiệm bỏ qua giai đoạn vắng. Hóa đơn không đổi. [Router][dashboard-api] · [Quy tắc][away] | `GET /energy/away` | 03-MH-01, 03-MH-02 |

<a id="nap-so-do"></a>

### 03-NV-06. Nạp số đo và replay

- Ops loại mẫu sai kênh, thiếu múi giờ, giá trị ngoài miền hoặc `quality` sai.
- Mẫu cũ hơn mốc xóa lịch sử bị bỏ.
- Replay với `--once` chỉ bù khoảng thiếu.
- Hết bản ghi, replay phát lại từ đầu và dời theo số tuần nguyên.
- Khóa PostgreSQL chỉ cho một replay chạy.

[Ingest][ingest] · [Replay][replay] · [Đổi thời gian][refit]

<a id="nilm"></a>

### 03-NV-07. Phân rã điện bằng NILM

- Lượt đầu lùi tối đa `nilm_history_days`, mặc định 90.
- Docker Compose đặt 365.
- Mỗi lượt xử lý tối đa một ngày trên lưới 15 giây và lấp khoảng trống đến 60 giây.
- Lỗi giữ nguyên checkpoint.
- Hộ lỗi chờ 1 phút, tăng gấp đôi đến tối đa 10 phút.
- Mức tin cậy theo F1 của mô hình.
- Từ 0,7 là cao, từ 0,5 là trung bình.

[Worker][nilm-worker] · [Runner][nilm] · [Mức tin cậy][scores]

## API

14 decorator, gồm 8 route người dùng của energy, 2 route nội bộ của energy, 3 route nội bộ của tools và 1 healthcheck. Gateway xác định thành viên và hộ. Thiếu danh tính trả 401, thiếu hộ trả 404. Thành viên xem theo ngày gọi route theo giờ nhận 403 `detail_restricted`. [Core main][main]

| API đầy đủ | Handler | Quyền | Màn hoặc bên gọi |
| --- | --- | --- | --- |
| `GET /api/v1/health` | [`health`](../../../services/core/app/routers/health.py#L9) | Công khai | Healthcheck vận hành |
| `GET /api/v1/energy/overview` | [`overview`][dashboard-api] | Thành viên | 03-MH-01 đến 03-MH-04 |
| `GET /api/v1/energy/series` | [`series`][dashboard-api] | Thành viên, theo mức chi tiết | 03-MH-01, 03-MH-02 |
| `GET /api/v1/energy/away` | [`away`][dashboard-api] | Thành viên, theo mức chi tiết | 03-MH-01, 03-MH-02 |
| `GET /api/v1/energy/stream` | [`stream`][dashboard-api] | Thành viên xem theo giờ | Không có UI. Web đọc theo từng lượt tải trang. |
| `GET /api/v1/energy/devices` | [`list_devices`][devices-api] | Thành viên | 03-MH-01 đến 03-MH-04 |
| `GET /api/v1/energy/devices/{device_id}` | [`get_device`][devices-api] | Thành viên, thiết bị của hộ | 03-MH-04 |
| `GET /api/v1/energy/activity` | [`activity`][devices-api] | Thành viên xem theo giờ | 03-MH-01 |
| `GET /api/v1/energy/weather` | [`weather`][weather-api] | Thành viên | 03-MH-01 |
| `GET /api/v1/internal/energy/outbound` | [`read_outbound`][energy-internal] | Khóa dịch vụ | [Account][account-user] cho trang Quyền riêng tư |
| `POST /api/v1/internal/energy/users/{user_id}/erase` | [`erase`][energy-internal] | Khóa dịch vụ, khóa idempotency | [Saga xóa tài khoản][account-saga] |
| `POST /api/v1/internal/tools/{name}` | [`call_tool`][tools-api] | Khóa dịch vụ | [ToolClient của Copilot][tool-client] |
| `GET /api/v1/internal/export/erased` | [`export_erased`][export-api] | Khóa export | [Đồng bộ Text2SQL][sync] |
| `GET /api/v1/internal/export/{dataset}` | [`export_dataset`][export-api] | Khóa export | [Đồng bộ Text2SQL][sync] |

Dataset bảng gồm `home`, `device`, `series`, `bill`, `bill_item`, `alert`, `suggestion`, `forecast_snapshot`. Dataset chuỗi gồm `reading_1h`, `reading_1d`, `device_estimate_1h`, `device_estimate_1d`.

## Màn hình

Nhóm có 4 page. Chúng dùng [dashboard layout][layout] và [pages layout][pages]. Người chưa có hộ thấy [NoHome][nohome]. Dự báo tiền điện thuộc [04](../04-hoa-don-tien-dien/README.md), cảnh báo thuộc [05](../05-ke-hoach-canh-bao/README.md).

| Mã | Route và page | Component và hành động | Trạng thái |
| --- | --- | --- | --- |
| 03-MH-01 | [`/dashboard`][page-overview] | Xem phân bổ thiết bị, hóa đơn, cảnh báo, lượt chạy và thời tiết.<br>[Phân bổ][mix] chuyển giữa hôm nay và 7 ngày.<br>[Thẻ thời tiết][weathercard] mở popover dự báo. | Các ô có skeleton.<br>Thành viên xem theo ngày thấy ghi chú, không thấy timeline.<br>Hộ chưa có vị trí thấy liên kết cài đặt.<br>Lỗi thời tiết chỉ ẩn thẻ thời tiết. |
| 03-MH-02 | [`/dashboard/statistics`][page-stats] | Xem tiền theo thiết bị, dự báo, công suất, so sánh và tải nền.<br>[Biểu đồ công suất][power] đổi ngày, tuần, tháng, quý.<br>[So sánh mức dùng][compare] đổi theo ngày hoặc theo tuần. | Các ô có skeleton.<br>Thành viên xem theo ngày không thấy công suất và tải nền.<br>So sánh với hộ khác ẩn khi chưa đủ dữ liệu. |
| 03-MH-03 | [`/dashboard/devices`][page-devices] | [Bảng thiết bị][list] sắp xếp theo cột, mặc định theo tiền tháng giảm dần.<br>Mỗi dòng mở chi tiết thiết bị.<br>Web chia tiền kỳ cho tổng kWh tháng của thiết bị để ra đơn giá. Không tính được thì dùng 2.700 đ/kWh. | Có skeleton và trạng thái chưa có hộ. |
| 03-MH-04 | [`/dashboard/devices/[id]`][page-device] | Chuyển thiết bị trước và sau.<br>Xem số liệu, điện từng ngày, công suất 24 giờ và lượt chạy.<br>Ô dự báo thuộc 04. Ô cảnh báo thiết bị thuộc 05. | Các ô có skeleton. Thiết bị lạ ra trang 404.<br>Thành viên xem theo ngày không thấy công suất và lượt chạy. |

## Sơ đồ

[Replay và ước lượng thiết bị](diagrams/replay-nilm.html) nối dữ liệu demo, bước nạp và lượt suy luận NILM.

[main]: ../../../services/core/app/main.py
[membership]: ../../../services/core/app/modules/home/dependencies.py
[compose]: ../../../docker-compose.yml
[recheck]: ../../../services/core/app/common/membership.py
[dashboard-api]: ../../../services/core/app/modules/energy/routes/dashboard.py
[devices-api]: ../../../services/core/app/modules/energy/routes/devices.py
[weather-api]: ../../../services/core/app/modules/energy/routes/weather.py
[energy-internal]: ../../../services/core/app/modules/energy/routes/internal.py
[export-api]: ../../../services/core/app/modules/tools/routes/export.py
[tools-api]: ../../../services/core/app/modules/tools/routes/internal.py
[tools]: ../../../services/core/app/modules/tools/services/tools.py
[meter]: ../../../services/core/app/modules/energy/services/meter.py
[away]: ../../../services/core/app/modules/energy/services/away.py
[devices]: ../../../services/core/app/modules/energy/services/devices.py
[weather]: ../../../services/core/app/modules/energy/services/weather.py
[home]: ../../../services/core/app/modules/home/services/home.py
[ingest]: ../../../services/core/app/modules/ops/services/ingest.py
[replay]: ../../../services/core/scripts/replay_refit.py
[refit]: ../../../services/core/scripts/refit.py
[nilm-worker]: ../../../services/core/app/modules/nilm/worker.py
[nilm]: ../../../services/core/app/modules/nilm/services/runner.py
[scores]: ../../../services/core/app/modules/nilm/services/scores.py
[seed]: ../../../services/core/scripts/seed_demo_homes.py
[demo-homes]: ../../../services/core/scripts/demo_homes.toml
[scenario]: ../../../services/core/scripts/scenario.py
[scenarios]: ../../../services/core/scripts/scenarios.py
[retention]: ../../../services/core/scripts/apply_retention.py
[backfill]: ../../../services/core/scripts/backfill_nilm.py
[sync]: ../../../services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py
[account-user]: ../../../services/account/account_service/routes/user.py
[account-saga]: ../../../services/account/account_service/services/account.py
[tool-client]: ../../../services/copilot/copilot_service/services/tool_client.py
[layout]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/layout.tsx
[pages]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/layout.tsx
[nohome]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/_components/no-home.tsx
[page-overview]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/page.tsx
[page-stats]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/statistics/page.tsx
[page-devices]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/devices/page.tsx
[page-device]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/devices/%5Bid%5D/page.tsx
[mix]: ../../../../wattprint-nextjs/apps/dashboard/features/energy/components/device-mix.tsx
[weathercard]: ../../../../wattprint-nextjs/apps/dashboard/features/weather/components/weather-card.tsx
[power]: ../../../../wattprint-nextjs/apps/dashboard/features/energy/components/power-chart.tsx
[compare]: ../../../../wattprint-nextjs/apps/dashboard/features/energy/components/usage-compare.tsx
[list]: ../../../../wattprint-nextjs/apps/dashboard/features/energy/components/device-list.tsx
