# 03 · Năng lượng và thiết bị

Core đọc công tơ, tổng hợp điện năng, ước lượng điện thiết bị bằng NILM và trả dữ liệu theo quyền của hộ. Chủ nhà, thành viên và khách demo xem các màn web. Worker NILM và tiến trình replay ghi dữ liệu. Account gọi audit/xóa theo người dùng, Copilot gọi công cụ, Text2SQL đồng bộ bản sao phân tích. [Đăng ký router](../../../services/core/app/main.py) · [Quyền truy cập](../../../services/core/app/modules/home/dependencies.py) · [Tiến trình](../../../docker-compose.yml)

## Nghiệp vụ

| Mã | Nghiệp vụ và người thực hiện | Quy tắc và trạng thái | API | Màn |
| --- | --- | --- | --- | --- |
| 03-NV-01 | Xem tổng quan · người có nhà | Trả mẫu công suất gần nhất và điện hôm nay nếu có. Quyền `daily` bỏ công suất tức thời, chốt điện hôm nay ở đầu khối 6 giờ hiện tại theo UTC+7. Không có dữ liệu thì trường tương ứng là null. [Router][dashboard-api] · [Công tơ][meter] | `GET /energy/overview` | 03-MH-01, dữ liệu dùng chung cho 03-MH-02–04 |
| 03-NV-02 | Xem chuỗi công tơ · người có nhà | `since` và `until` có múi giờ, `until > since`, tối đa 90 ngày. `max_points` từ 1 đến 2.000, mặc định 600, là mục tiêu. Bậc từ 1 phút đến 1 ngày, căn theo nửa đêm UTC+7. Dữ liệu cũ có thể dùng bậc thô hơn theo retention. Khoảng trống giữ nguyên. Quyền `daily` chỉ có các ngày đã kết thúc. Sai đầu vào trả 422, không có mẫu trả mảng rỗng. [Router][dashboard-api] · [Công tơ][meter] | `GET /energy/series` | 03-MH-01, 03-MH-02 |
| 03-NV-03 | Theo dõi trực tiếp · quyền chi tiết | SSE gửi lại mẫu 5 phút gần nhất, poll mỗi 3 giây, ping sau mỗi 5 poll rỗng. Có `reading` và `nilm.updated`. Kết nối tối đa 10 phút, dừng khi client ngắt hoặc khi lần poll thấy quyền giảm xuống daily hay bị gỡ. Kết quả tra Account có thể được cache 30 giây. Quyền daily bị từ chối lúc mở. [Router][dashboard-api] · [Kiểm tra lại quyền](../../../services/core/app/common/membership.py) | `GET /energy/stream` | Không có UI gọi trực tiếp |
| 03-NV-04 | Xem thiết bị ước lượng · người có nhà | Danh sách theo nhà có phòng, công suất/trạng thái, tổng ngày/tuần/tháng và độ tin cậy nếu có. Mẫu cũ quá 10 phút không được dùng làm trạng thái hiện tại. Chi tiết gồm tổng theo ngày, công suất 24 giờ và lượt chạy. Chu kỳ dùng ngưỡng theo loại, nối khoảng nghỉ tối đa 2 phút, bỏ lượt dưới 5 Wh. Thiết bị sai nhà hoặc không tồn tại trả 404. Quyền daily nhận `on/watts=null`, `power/cycles=[]`. Activity chỉ cho quyền chi tiết, lọc thiết bị bật hiển thị timeline và lượt bắt đầu trong 24 giờ. [Router][devices-api] · [Dịch vụ thiết bị][devices] | `GET /energy/devices`, `GET /energy/devices/{device_id}`, `GET /energy/activity` | 03-MH-01, 03-MH-03, 03-MH-04 |
| 03-NV-05 | Xem thời tiết · người có nhà | `lang=vi/en`, mặc định vi. Có tỉnh thì gọi OpenWeather, cache 10 phút theo tọa độ và ngôn ngữ. Thiếu tỉnh thì thử dữ liệu ERA5 lưu theo nhà. Trả hiện tại và dự báo 24 giờ theo các bước 3 giờ có dữ liệu. Thiếu cả vị trí lẫn dữ liệu: 404. OpenWeather thiếu khóa hoặc lỗi: 503. [Router][weather-api] · [Dịch vụ thời tiết](../../../services/core/app/modules/energy/services/weather.py) | `GET /energy/weather` | 03-MH-01 |
| 03-NV-06 | Nạp số đo và replay · vận hành | Ops tìm công tơ theo serial rồi kiểm tra kênh, múi giờ, giá trị hữu hạn trong miền REAL và quality nguyên 0–32.767. Bỏ mẫu trước mốc đã xóa, giữ lần đầu khi trùng series/thời điểm và đếm mẫu mới, trùng, sai. Batch ghi mẫu hợp lệ và cập nhật checkpoint. Khi ghi lỗi, savepoint rollback, bản ghi lỗi chỉ được giữ nếu bên gọi commit. Replay đọc REFIT của nhà demo đã seed, dời thời gian, chèn kịch bản theo cửa sổ, bù khoảng thiếu và tiếp tục phát, hoặc chạy một lượt với `--once`. Khóa PostgreSQL ngăn hai replay chạy song song. Qua cuối bản ghi dùng lại tuần cuối, lỗ hổng bản ghi vẫn rỗng. [Ingest][ingest] · [Replay][replay] · [Kịch bản demo](../../../services/core/app/modules/ops/models/model_demo_scenario.py) · [Seed](../../../services/core/scripts/seed_demo_homes.py) | Hàm nội bộ và CLI | Ảnh hưởng số liệu 03-MH-01–04 |
| 03-NV-07 | Phân rã số đo thành điện thiết bị · worker NILM | Chọn nhà có đồng hồ chính và cấu hình model. Worker quét mỗi 60 giây (`nilm_poll_s`), lượt đầu của nhà lùi tối đa 90 ngày và mỗi lượt báo nhịp sống (`beat`). Nhà lỗi thử lại sau 1, 2, 4 phút đến tối đa 10 phút mà không chặn các nhà khác. Độ tin cậy thiết bị theo F1 của model: từ 0,7 là cao, từ 0,5 là trung bình. Theo checkpoint, worker phân tích tối đa một ngày/lượt khi bắt kịp, chuẩn bị cửa sổ trên lưới 15 giây, lấp khoảng trống ngắn tối đa 60 giây, ghi ước lượng và metadata lần chạy. Khoảng trống dài có thể được bỏ qua bằng checkpoint. Giữ checkpoint khi lỗi, khóa theo nhà để tránh chạy chồng. Có tác vụ backfill và công việc áp retention riêng. [Worker](../../../services/core/app/modules/nilm/worker.py) · [Runner][nilm] · [Ingest][ingest] · [Backfill](../../../services/core/scripts/backfill_nilm.py) · [Retention](../../../services/core/scripts/apply_retention.py) | Worker và CLI | Ước lượng dùng ở 03-MH-01, 03-MH-03, 03-MH-04 |
| 03-NV-08 | Xuất bản sao phân tích · Text2SQL | Khóa export riêng. Danh sách bảng cho phép được cố định trong handler. Bảng nhỏ trả cả bảng, chuỗi hỗ trợ `since`, cursor `(bucket,series_id)` khi đủ hai trường và limit 1–20.000, mặc định 5.000. Dataset lạ trả 404. Mốc xóa có `before=null` khi xóa cả nhà. [Export][export-api] · [Đồng bộ](../../../services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py) | `GET /internal/export/{dataset}`, `GET /internal/export/erased` | Không có UI trực tiếp |
| 03-NV-09 | Chạy công cụ năng lượng · Copilot | Khóa dịch vụ. Tool chọn theo tên, hiện có 15: `devices_breakdown`, `current_bill`, `bill_forecast`, `bill_history`, `device_forecast`, `explain_usage`, `compare_periods`, `weather`, `cohort`, `alerts`, `standby`, `propose_plan`, `create_watch`, `list_watches`, `cancel_watch`. Khách demo (`read_only`) bị từ chối ở `create_watch` và `cancel_watch`. Tên lạ 404. Tool ghi bắt buộc `Idempotency-Key` (422 nếu thiếu), trả kết quả đã lưu khi xong và 409 khi đang chạy. Ngữ cảnh mang home, user, quyền đọc ghi và độ chi tiết. [Router][tools-api] · [Quy tắc tool](../../../services/core/app/modules/tools/services/tools.py) | `POST /internal/tools/{name}` | Wappi gọi gián tiếp qua Copilot |
| 03-NV-10 | Kiểm kê outbound và xóa theo người dùng · Account | Outbound lấy 30 ngày. Xóa dùng khóa idempotency và chạy nền, 202 khi chạy, 200 khi hoàn tất, lỗi có thể chạy lại cùng khóa. Xóa dữ liệu insight của user. Nếu người đó là chủ duy nhất, ghi mốc xóa cả nhà rồi xóa nhà và số đo. [API nội bộ][energy-internal] · [Xóa nhà](../../../services/core/app/modules/home/services/home.py) | `GET /internal/energy/outbound`, `POST /internal/energy/users/{user_id}/erase` | Gọi gián tiếp từ Quyền riêng tư và Xóa tài khoản |

## API

13 decorator. Energy có 7 route người dùng qua gateway và 2 route nội bộ. Tools có 3 route nội bộ. Core có 1 healthcheck. Ops có router rỗng, NILM chạy worker và script. [Core main](../../../services/core/app/main.py) · [Router Ops](../../../services/core/app/modules/ops/routes/__init__.py) · [NILM](../../../services/core/app/modules/nilm/worker.py)

| API đầy đủ | Handler | Quyền | Màn hoặc bên gọi |
| --- | --- | --- | --- |
| `GET /api/v1/health` | [`health`](../../../services/core/app/routers/health.py#L9) | Công khai qua Envoy. Kiểm DB bằng `SELECT 1`. | Healthcheck vận hành |
| `GET /api/v1/energy/overview` | [`overview`][dashboard-api] | Membership | 03-MH-01–04, [getOverview][energy-queries] |
| `GET /api/v1/energy/series` | [`series`][dashboard-api] | Membership, giới hạn theo detail | 03-MH-01, 03-MH-02, [getDashboard/getPower][energy-queries] |
| `GET /api/v1/energy/stream` | [`stream`][dashboard-api] | Membership có detail ngoài daily | Không có UI gọi trực tiếp trong web/Expo |
| `GET /api/v1/energy/devices` | [`list_devices`][devices-api] | Membership | 03-MH-01–04, [getDevices/getDevice][energy-queries] |
| `GET /api/v1/energy/devices/{device_id}` | [`get_device`][devices-api] | Membership, thiết bị của nhà | 03-MH-04, [getDevice][energy-queries] |
| `GET /api/v1/energy/activity` | [`activity`][devices-api] | Membership có detail ngoài daily | 03-MH-01, [DeviceTimeline](../../../../wattprint-nextjs/apps/dashboard/features/energy/components/device-timeline.tsx) |
| `GET /api/v1/energy/weather` | [`weather`][weather-api] | Membership, nhà có vị trí hoặc ERA5 | 03-MH-01, [WeatherCard](../../../../wattprint-nextjs/apps/dashboard/features/weather/components/weather-card.tsx) |
| `GET /api/v1/internal/energy/outbound` | [`read_outbound`][energy-internal] | Khóa dịch vụ | Không có UI trực tiếp. [Account user router](../../../services/account/account_service/routes/user.py) tổng hợp cho trang Riêng tư. |
| `POST /api/v1/internal/energy/users/{user_id}/erase` | [`erase`][energy-internal] | Khóa dịch vụ, khóa idempotency | Không có UI trực tiếp. [Saga Account](../../../services/account/account_service/services/account.py) khi xóa tài khoản. |
| `POST /api/v1/internal/tools/{name}` | [`call_tool`][tools-api] | Khóa dịch vụ, tool ghi cần khóa idempotency | Không có UI trực tiếp. [ToolClient Copilot](../../../services/copilot/copilot_service/services/tool_client.py) |
| `GET /api/v1/internal/export/erased` | [`export_erased`][export-api] | Khóa export Text2SQL | Không có UI. [Đồng bộ Text2SQL](../../../services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py) |
| `GET /api/v1/internal/export/{dataset}` | [`export_dataset`][export-api] | Khóa export Text2SQL | Không có UI. [Đồng bộ Text2SQL](../../../services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py) |

Các tên dataset nằm sau cùng một decorator. Bảng đối tượng gồm `home`, `device`, `series`, `bill`, `bill_item`, `alert`, `suggestion`, `forecast_snapshot`. Chuỗi gồm `reading_1h`, `reading_1d`, `device_estimate_1h`, `device_estimate_1d`. [Danh mục và cột][export-api]

## Màn web

4 file `page.tsx`. [Dashboard layout](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/layout.tsx) dựng khung phiên đăng nhập và demo. [Pages layout](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/layout.tsx) dựng breadcrumb và điều khiển Copilot. Thiếu nhà dẫn đến [NoHome](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/_components/no-home.tsx). Dự báo tiền điện và cảnh báo dùng API ở [04](../04-hoa-don-tien-dien/README.md) và [05](../05-ke-hoach-canh-bao/README.md).

| Mã | Route và file | Component và hành động | Trạng thái, điều khiển con |
| --- | --- | --- | --- |
| 03-MH-01 | `/[locale]/dashboard` · [page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/page.tsx) | `DeviceMix`, `BillSummary`, `DeviceTimeline`, `AlertList`, `WeatherCard`. Xem điện hôm nay, phân bổ thiết bị, hóa đơn, lượt chạy, cảnh báo và thời tiết. [DeviceMix](../../../../wattprint-nextjs/apps/dashboard/features/energy/components/device-mix.tsx) chuyển giữa hôm nay và 7 ngày. Đi tới thiết bị hoặc cài đặt vị trí. | Skeleton theo ô. NoHome khi thiếu nhà. Daily hiện `ByDayNote`, bỏ timeline và công suất tức thời. Thiếu cả tỉnh lẫn dữ liệu thời tiết lưu sẵn thì hiện liên kết cài đặt, lỗi thời tiết được ẩn bởi `HideOnError`. [Popover thời tiết](../../../../wattprint-nextjs/apps/dashboard/features/weather/components/weather-card.tsx) hiện nhiệt độ cảm nhận và dự báo theo giờ khi có dữ liệu dự báo. |
| 03-MH-02 | `/[locale]/dashboard/statistics` · [page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/statistics/page.tsx) | `PowerChart`, `RoomSpending`, `BillForecast`, `DailyTrend`, `UsageCompare`, `CycleCompare`, `Standby`, `PeerCompare`. Đổi khoảng công suất ngày/tuần/tháng/quý, xem phòng, dự báo, đối chiếu ngày, tuần, kỳ, tải nền và hộ tương tự. | Skeleton toàn trang và theo ô, lỗi/thiếu dữ liệu tùy ô, NoHome khi thiếu nhà. Daily ẩn biểu đồ công suất chi tiết, có ghi chú theo ngày. Chart có tooltip và lựa chọn khoảng. [UsageCompare](../../../../wattprint-nextjs/apps/dashboard/features/energy/components/usage-compare.tsx) có lựa chọn tuần hoặc tháng. [Chart](../../../../wattprint-nextjs/apps/dashboard/features/energy/components/power-chart.tsx) |
| 03-MH-03 | `/[locale]/dashboard/devices` · [page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/devices/page.tsx) | `DeviceList`, liên kết đến chi tiết, trình bày theo phòng với công suất và chi phí ước tính. | `DeviceListSkeleton`, NoHome hoặc danh sách rỗng. Giấu dữ liệu hiện tại khi daily. [Danh sách](../../../../wattprint-nextjs/apps/dashboard/features/energy/components/device-list.tsx) |
| 03-MH-04 | `/[locale]/dashboard/devices/[id]` · [page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/devices/%5Bid%5D/page.tsx) | Bước trước/sau, `DeviceStats`, `DeviceDays`, `PowerChart`, `DeviceTimeline`, `DeviceAbout`, dự báo, bất thường và thiết lập theo dõi. | Skeleton theo ô, 404 cho id sai hoặc thiết bị vắng. Daily ẩn trạng thái, công suất chi tiết và lượt chạy, còn thống kê theo ngày. Theo dõi thuộc 05, dự báo thuộc 04. |

## Mobile Expo

| Màn/Nghiệp vụ | Hiện trạng |
| --- | --- |
| 03-MH-01 · 03-NV-01, 03-NV-04 | Tab Bây giờ (`/`) đọc hộ, kỳ hóa đơn và danh sách thiết bị thật (`/homes/current`, `/billing/current`, `/energy/devices`), kế hoạch vẫn là dữ liệu giả lập. Hộ `daily` bỏ thẻ công suất tức thời và hiện ghi chú theo ngày. Chưa có `/energy/overview`, thời tiết, timeline và hoạt động. [Màn Bây giờ](../../../../wattprint-expo/src/screens/now/index.tsx) · [API thiết bị](../../../../wattprint-expo/src/features/devices/api.ts) |
| 03-MH-02 · 03-NV-02 | Tab Thống kê chỉ là màn "sắp có" (`ComingSoonTab`). Truy vấn chuỗi, đối chiếu và tải nền còn là fixture chưa gắn vào route. [Route](../../../../wattprint-expo/src/app/(app)/(tabs)/stats.tsx) · [Fixture](../../../../wattprint-expo/src/features/energy/queries.ts) |
| 03-MH-03 · 03-NV-04 | Tab Thiết bị cũng là màn "sắp có". Hàm lấy `/energy/devices` đã có và chỉ Tab Bây giờ dùng. Không có công tắc bật/tắt thiết bị. [Route](../../../../wattprint-expo/src/app/(app)/(tabs)/devices.tsx) |
| 03-MH-04 · 03-NV-04 | Chưa có route chi tiết thiết bị. Truy vấn chi tiết chỉ trả fixture. [Truy vấn](../../../../wattprint-expo/src/features/devices/queries.ts) |
| 03-NV-03, 05 | Chưa có client SSE và chưa gọi `/energy/weather`. |
| 03-NV-06–10 | Vận hành hoặc tích hợp dịch vụ. Expo chưa có màn quản trị tương ứng. |
## Điểm lệch

| Quan sát | Dẫn chiếu |
| --- | --- |
| Các route thiết bị Core chỉ đọc kết quả NILM, không có lệnh bật/tắt. Expo đã bỏ công tắc giả lập. | [API thiết bị][devices-api] · [Expo devices](../../../../wattprint-expo/src/features/devices/api.ts) |
| Web dùng request theo trang cho dữ liệu điện. Tìm `/energy/stream`, `EventSource` và `nilm.updated` trong mã TS/TSX web và Expo không thấy client SSE. | [Web server](../../../../wattprint-nextjs/apps/dashboard/features/energy/server.ts) · [SSE][dashboard-api] |
| Màn web ước tính chi phí thiết bị bằng tiền kỳ chia tổng kWh thiết bị, fallback 2.700 đ/kWh nếu thiếu phép chia. Expo chưa ước tính chi phí theo thiết bị. | [Web query][energy-queries] |
| Thiết bị ở chế độ daily vẫn trả kWh, công suất đỉnh và các thống kê vận hành theo ngày. | [API thiết bị][devices-api] |

## Sơ đồ

- [Replay và ước lượng thiết bị](diagrams/replay-nilm.html) nối dữ liệu demo, ingest và lượt suy luận mới. Chế độ chạy một lượt và chi tiết retention nằm trong 03-NV-06–07.

[dashboard-api]: ../../../services/core/app/modules/energy/routes/dashboard.py
[devices-api]: ../../../services/core/app/modules/energy/routes/devices.py
[weather-api]: ../../../services/core/app/modules/energy/routes/weather.py
[energy-internal]: ../../../services/core/app/modules/energy/routes/internal.py
[export-api]: ../../../services/core/app/modules/tools/routes/export.py
[tools-api]: ../../../services/core/app/modules/tools/routes/internal.py
[meter]: ../../../services/core/app/modules/energy/services/meter.py
[devices]: ../../../services/core/app/modules/energy/services/devices.py
[ingest]: ../../../services/core/app/modules/ops/services/ingest.py
[replay]: ../../../services/core/scripts/replay_refit.py
[nilm]: ../../../services/core/app/modules/nilm/services/runner.py
[energy-queries]: ../../../../wattprint-nextjs/apps/dashboard/features/energy/queries.ts
