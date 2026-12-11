# 04. Hóa đơn tiền điện

Thành viên hộ, kể cả viewer demo, xem tiền điện ước tính, các kỳ trước và dự báo. Core tính tiền từ công tơ và biểu giá. Mô hình `expect` dự báo phần còn lại của kỳ khi đủ dữ liệu. Insight worker lưu hóa đơn và bản chụp dự báo. [Router billing][route] · [Insight jobs][jobs] · [Quyền trong hộ][membership]

## Nghiệp vụ

| Mã | Nghiệp vụ và người thực hiện | Quy tắc | API | Màn |
|---|---|---|---|---|
| 04-NV-01 | Tính kỳ hiện tại. Thành viên. | Kỳ bắt đầu ở ngày chốt của hộ, mặc định ngày 1, theo giờ Việt Nam.<br>Core cộng kWh công tơ chính, áp giá bậc thang và VAT.<br>Tiền hôm nay là phần tiền kỳ tăng thêm nhờ điện hôm nay.<br>Khi giá đổi giữa kỳ, Core chia kWh và ngưỡng bậc theo số ngày của từng biểu giá.<br>Web và Android ước tính tiền thiết bị và phòng bằng đơn giá bình quân, lấy tổng tiền chia cho kWh của chính kỳ hóa đơn.<br>Thang bậc trên màn dùng giá hiện hành, nên tổng các bậc có thể lệch.<br>Hộ thiếu biểu giá trả 404 `tariff_not_found`. [Tính tiền][bill] | `GET /billing/current` | 04-MH-01 |
| 04-NV-02 | Lưu và xem kỳ đã kết thúc. Insight worker, thành viên. | Job `bills` chạy mỗi giờ và tính lại tối đa 25 kỳ, gồm kỳ đang chạy.<br>Mỗi hóa đơn lưu kèm phần phân bổ theo thiết bị.<br>Kỳ thiếu biểu giá bị bỏ qua.<br>Đổi ngày chốt làm worker xóa các kỳ không còn khớp.<br>Độ phủ dưới 95% cho trạng thái `partial`. Kỳ đủ phủ là `open` hoặc `closed`.<br>API trả các kỳ đã qua, cũ trước. [Tính tiền][bill] · [Lịch sử][history] · [Lịch job][worker] | `GET /billing/history` | 04-MH-01 |
| 04-NV-03 | Dự báo tổng tiền cuối kỳ. Thành viên, insight worker. | Core cộng điện đã dùng với dự báo phần còn lại.<br>Cách `context` cần mô hình không thua trung bình theo thứ khi kiểm định.<br>Cách `weekday` lấy trung bình theo thứ của 28 ngày gần nhất.<br>Chi tiết ở [mục dự báo cuối kỳ](#du-bao). | `GET /billing/forecast` | 04-MH-01 |
| 04-NV-04 | Dự báo và gợi ý theo thiết bị. Thành viên. | Core dự báo 7 ngày từ ngày mai và phần còn lại của kỳ.<br>Cần dự báo của hộ có kWh dương.<br>Thiết bị `other` và thiết bị không có mô hình bị bỏ.<br>Mô hình thua khi kiểm định thì Core dùng trung bình theo thứ và giờ.<br>Mỗi thiết bị có mức tin cậy và tối đa ba lý do thay đổi.<br>Gợi ý gồm giảm lượt giặt hoặc rửa, đun vừa đủ, kiểm tra tủ lạnh và chỉnh lò sưởi.<br>Core chỉ nêu gợi ý tiết kiệm từ 5.000 đồng theo cấu hình.<br>Mỗi thiết bị có tối đa ba gợi ý. [Dự báo thiết bị][devforecast] · [Chọn phương pháp][deviceoutlook] | `GET /billing/devices/forecast` | Thống kê, chi tiết thiết bị, Kế hoạch |

<a id="du-bao"></a>

### 04-NV-03. Dự báo cuối kỳ

- Cách `context` cũng cần mô hình phủ 90% số giờ còn lại.
- Cách `weekday` cần ít nhất 7 ngày đủ phủ.
- Thiếu cả hai trả 404 `forecast_unavailable`.
- Kết quả gồm kWh, tiền sau VAT, bậc cuối kỳ và ngày qua bậc.
- Cách `context` thêm khoảng P10 đến P90 và xác suất qua bậc.
- Core giải thích mức thay đổi so với hôm qua khi đạt 2% hoặc 10.000 đồng.
- Độ chính xác lấy từ kỳ đã chốt hoặc từ kiểm định.

[Dự báo kỳ][forecast] · [Bản chụp][jobs]

## API

4 decorator trong [`billing/routes/bill.py`][route], dưới prefix `/api/v1/billing`. Mọi thành viên gọi được, kể cả viewer demo và người xem theo ngày. Thiếu danh tính trả 401, thiếu hộ trả 404. [Core main][main] · [Router][prefix] · [Quyền trong hộ][membership]

| Method và path | Handler | Quyền | Màn hoặc bên gọi |
|---|---|---|---|
| `GET /api/v1/billing/current` | [`bill.py:current`][route] | Thành viên | 04-MH-01, [Tổng quan][overview], [Thống kê][stats], [Thiết bị][devices], [chi tiết thiết bị][device], [Cảnh báo][alerts], [Kế hoạch][plan], [chi tiết kế hoạch][record] |
| `GET /api/v1/billing/history` | [`bill.py:history`][route] | Thành viên | 04-MH-01, [Thống kê][stats], [Cảnh báo][alerts] |
| `GET /api/v1/billing/forecast` | [`bill.py:forecast`][route] | Thành viên | 04-MH-01, [Thống kê][stats], [Kế hoạch][plan] |
| `GET /api/v1/billing/devices/forecast` | [`bill.py:device_forecast`][route] | Thành viên | [Thống kê][stats], [chi tiết thiết bị][device], [Kế hoạch][plan] |

Web gọi qua [Truy vấn hóa đơn][queries] và [Trình gọi API][server]. [Watch][watches], [kế hoạch][plans] và [detector][detectors] gọi thẳng hàm tính hóa đơn trong Core.

## Màn hình

| Mã | Route và page | Component và hành động | Trạng thái |
|---|---|---|---|
| 04-MH-01 | [`/dashboard/bill`][billpage] | [Tổng quan kỳ][billoverview] hiện kWh, tiền, dự báo và bậc tiếp theo, kèm liên kết sang Kế hoạch.<br>[Thang bậc giá][ladder] hiện bậc đang dùng.<br>[Kỳ trước][past] hiện tối đa 6 kỳ và liên kết sang Thống kê. | Ba vùng tải riêng bằng skeleton.<br>Thiếu hộ hoặc biểu giá hiện trạng thái rỗng.<br>Thiếu dự báo thì ẩn phần dự báo.<br>Kỳ `partial` hoặc đổi giá giữa kỳ có dòng ghi chú.<br>Lỗi khác đi tới [trang lỗi][error]. |

## Sơ đồ

[Cách chọn dự báo cuối kỳ](diagrams/du-bao-cuoi-ky.html) cho thấy khi nào Core dùng `context`, `weekday` hoặc trả 404.

[route]: ../../../services/core/app/modules/billing/routes/bill.py
[prefix]: ../../../services/core/app/modules/billing/routes/__init__.py
[main]: ../../../services/core/app/main.py
[membership]: ../../../services/core/app/modules/home/dependencies.py
[bill]: ../../../services/core/app/modules/billing/services/bill.py
[history]: ../../../services/core/app/modules/billing/services/history.py
[forecast]: ../../../services/core/app/modules/billing/services/forecast.py
[devforecast]: ../../../services/core/app/modules/billing/services/device_forecast.py
[deviceoutlook]: ../../../services/core/app/modules/expect/services/device.py
[jobs]: ../../../services/core/app/modules/insight/services/jobs.py
[worker]: ../../../services/core/app/modules/insight/worker.py
[watches]: ../../../services/core/app/modules/insight/services/watches.py
[plans]: ../../../services/core/app/modules/insight/services/plans.py
[detectors]: ../../../services/core/app/modules/insight/services/detectors.py
[queries]: ../../../../wattprint-nextjs/apps/dashboard/features/billing/queries.ts
[server]: ../../../../wattprint-nextjs/apps/dashboard/features/billing/server.ts
[billoverview]: ../../../../wattprint-nextjs/apps/dashboard/features/billing/components/bill-overview.tsx
[ladder]: ../../../../wattprint-nextjs/apps/dashboard/features/billing/components/tier-ladder.tsx
[past]: ../../../../wattprint-nextjs/apps/dashboard/features/billing/components/past-bills.tsx
[billpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/bill/page.tsx
[overview]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/page.tsx
[stats]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/statistics/page.tsx
[devices]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/devices/page.tsx
[device]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/devices/%5Bid%5D/page.tsx
[alerts]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/alerts/page.tsx
[plan]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/plan/page.tsx
[record]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/plan/%5Bid%5D/page.tsx
[error]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/error.tsx
