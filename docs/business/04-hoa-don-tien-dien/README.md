# Hóa đơn tiền điện

Thành viên hộ, kể cả người xem hộ demo, xem tiền điện ước tính, lịch sử kỳ và dự báo. FastAPI core đọc điện kế và biểu giá, dùng mô hình `expect` nếu đủ dữ liệu, còn insight worker lưu hóa đơn đã tính và bản chụp dự báo. Next.js dùng dữ liệu này ở màn Hóa đơn và các màn liên quan. [Router billing][route] · [Insight jobs][jobs] · [Quyền hộ][membership]

## Nghiệp vụ

| Mã | Tên | Actor | Quy tắc | API | Màn |
|---|---|---|---|---|---|
| 04-NV-01 | Tính kỳ hiện tại | Thành viên | Kỳ tính theo ngày chốt của hộ, mặc định ngày 1, theo UTC+7. Cộng kWh từ công tơ chính, áp giá lũy tiến và VAT. Tiền hôm nay là chênh lệch tiền cả kỳ giữa trước và sau khi cộng kWh hôm nay. Nếu đổi giá trong kỳ, chia kWh và ngưỡng bậc theo số ngày của từng biểu giá. Các hàng bậc trên màn dùng giá hiện hành, nên có thể không cộng đúng tổng khi `tariff_straddle=true`. Thiếu biểu giá hoặc phiên bản hợp lệ trả 404 `tariff_not_found`. [Tính tiền][bill] | GET current | 04-MH-01, Tổng quan, Thống kê, Thiết bị, Cảnh báo, Kế hoạch |
| 04-NV-02 | Lưu và xem kỳ đã kết thúc | Insight worker, thành viên | Job `bills` chạy mỗi giờ (insight worker), tính lại tối đa 25 kỳ (`MAX_CYCLES`, khoảng hai năm cùng kỳ đang chạy), gồm kỳ đang chạy. Upsert theo hộ và ngày bắt đầu, thay các dòng phân bổ theo thiết bị. Bỏ qua kỳ thiếu phiên bản giá, dọn kỳ ngoài danh sách tính lại khi đổi ngày chốt hoặc ngoài cửa sổ giữ. Độ phủ dưới 95% là `partial`; kỳ đủ độ phủ là `open` hoặc `closed` theo ngày kết thúc. API liệt kê mọi kỳ đã qua, gồm cả kỳ `partial`, cũ trước. [Tính tiền][bill] · [Lịch sử][history] · [Lịch job][worker] | GET history | 04-MH-01, Thống kê, Cảnh báo |
| 04-NV-03 | Dự báo tổng tiền cuối kỳ | Thành viên, insight worker | Cộng điện đã dùng với kỳ vọng phần còn lại. Dùng `context` khi backtest không thua trung bình theo thứ và có ít nhất 90% giờ còn lại. Nếu không, dùng trung bình theo thứ từ 28 ngày vừa qua, cần ít nhất 7 ngày có độ phủ 90%. Thiếu cả hai trả 404 `forecast_unavailable`. Trả kWh, số tiền sau VAT, bậc cuối kỳ và ngày dự kiến vượt bậc nếu có. Nhánh `context` có khoảng P10–P90, xác suất qua bậc và, nếu đủ điều kiện, phân rã biến động so với bản chụp hôm qua. Độ chính xác lấy từ kỳ đã chốt hoặc backtest. [Dự báo kỳ][forecast] · [Lưu bản chụp][jobs] | GET forecast | 04-MH-01, Thống kê, Kế hoạch |
| 04-NV-04 | Dự báo và gợi ý theo thiết bị | Thành viên | Dự báo 7 ngày trọn vẹn từ ngày mai và phần còn lại của kỳ. Cần dự báo hộ có kWh dương. Chỉ xét thiết bị có mô hình. Nếu mô hình thua khi kiểm định, dùng trung bình của thiết bị theo thứ và giờ. Quy đổi tiền theo đơn giá bình quân dự báo. Gợi ý theo loại và tín hiệu khả dụng, như giảm lượt giặt, đun vừa đủ, kiểm tra tủ lạnh hoặc chỉnh nước nóng. Tính tiền tránh được theo biểu giá, có thể kèm bậc tránh được. [Dự báo thiết bị][devforecast] · [Chọn phương pháp][deviceoutlook] | GET devices/forecast | Thống kê, chi tiết Thiết bị, Kế hoạch |

## API

**4 endpoint**, đối chiếu 4 decorator trong [`billing/routes/bill.py`][route]. Core gắn prefix `/api/v1` và router billing gắn `/billing`. Gateway xác định thành viên và hộ hiện tại. Thiếu danh tính trả 401, thiếu hộ trả 404. Các GET dùng `CurrentHome`, chấp nhận cả viewer và thành viên chỉ xem theo ngày. [Core main][main] · [Prefix billing][prefix] · [Quyền hộ][membership]

| Method và path | Handler | Quyền | Màn hoặc component gọi |
|---|---|---|---|
| `GET /api/v1/billing/current` | [`bill.py:current`][route] | Thành viên | 04-MH-01 `Overview`, `Ladder`; [Tổng quan][overview] `BillSummary`; [Thống kê][stats] giá và dự báo; [Thiết bị][devices] và [chi tiết][device] quy đổi tiền; [Cảnh báo][alerts] định giá ngưỡng; [Kế hoạch][plan] và [chi tiết kế hoạch][record] lấy bậc giá, VAT. |
| `GET /api/v1/billing/history` | [`bill.py:history`][route] | Thành viên | 04-MH-01 `Overview`, `Past`; [Thống kê][stats] kỳ trước; [Cảnh báo][alerts] lịch sử để gợi ý ngưỡng. |
| `GET /api/v1/billing/forecast` | [`bill.py:forecast`][route] | Thành viên | 04-MH-01 `Overview`; [Thống kê][stats] `BillForecast`; [Kế hoạch][plan] dữ liệu cho `SavingsPlan`. |
| `GET /api/v1/billing/devices/forecast` | [`bill.py:device_forecast`][route] | Thành viên | [Thống kê][stats] `DeviceForecastCard`, `DeviceForecastMarks`; [chi tiết Thiết bị][device] `DeviceForecastTile`; [Kế hoạch][plan] gợi ý hành động. |

Các màn gọi qua [`billing/queries.ts`][queries] và [`billing/server.ts`][server]. FastAPI cũng gọi trực tiếp các hàm tính hóa đơn từ [watch][watches], [kế hoạch][plans] và [detector][detectors].

## Màn hình

**1 page thuộc nhóm**. Route mặc định tiếng Việt và thêm `/en` với tiếng Anh. Màn dùng [dashboard layout][layout], [pages layout][pages] và [error boundary][error].

| Mã | Route | Page | Component và hành động | Trạng thái và vùng con |
|---|---|---|---|---|
| 04-MH-01 | `/dashboard/bill` | [`bill/page.tsx`][billpage] | [`BillOverview`][billoverview] xem kWh, tiền và thời gian của kỳ, kỳ trước, dự báo và bậc tiếp theo, mở Kế hoạch. [`TierLadder`][ladder] xem bậc giá đang dùng. [`PastBills`][past] xem tối đa 6 kỳ, mở Thống kê. | Ba vùng tải bằng skeleton độc lập. Thiếu hộ hoặc giá thì vùng tổng quan hiện trạng thái rỗng. Bậc giá và lịch sử ẩn khi thiếu dữ liệu. Không có dự báo thì ẩn phần tương ứng. Kỳ `partial` hoặc đổi biểu giá giữa kỳ (`tariff_straddle`) có dòng ghi chú ngay trên tổng quan, kèm mức chênh so với kỳ trước. `account:view` bắt buộc, demo xem được. Lỗi ngoài các 404 đã xử lý đi qua error boundary. Các vùng nằm cùng trang. [`BillForecast`](../../../../wattprint-nextjs/apps/dashboard/features/billing/components/bill-forecast.tsx) cũng mở popover giải thích sai số tại Thống kê khi có dữ liệu tương ứng. |

## Mobile

| Mã | Trạng thái trên Expo |
|---|---|
| 04-NV-01, 04-NV-02, 04-NV-03 | Tab Bây giờ gọi `/billing/current`, `/billing/history` và `/billing/forecast` thật qua `apiClient`, vẽ thang bậc giá (`TierLadder`) và bậc tiếp theo. Không có màn Hóa đơn riêng, tab Tiền (`money`) là màn "sắp có". Lịch sử kỳ và `partial` chưa có màn xem. [Tab Bây giờ][now] · [API Expo][expoapi] · [Tab Tiền][money] |
| 04-NV-04 | Chưa gọi `/billing/devices/forecast`, chưa có dự báo và gợi ý theo thiết bị. |
## Điểm lệch

- Hóa đơn là số tính từ điện kế và biểu giá. Các endpoint trong module chỉ đọc. Tính và lưu kỳ lịch sử nằm ở worker, vì vậy số kỳ hiện tại có thể xuất hiện trước lịch sử. [Router][route] · [Lịch sử][history]
- Màn Hóa đơn lấy dự báo tổng kỳ. Dự báo theo từng thiết bị nằm ở Thống kê, chi tiết Thiết bị và Kế hoạch. [Hóa đơn][billpage] · [Thống kê][stats] · [Chi tiết Thiết bị][device] · [Kế hoạch][plan]

## Sơ đồ

- [Cách chọn dự báo cuối kỳ](diagrams/du-bao-cuoi-ky.html) cho thấy khi mô hình ngữ cảnh được dùng, khi chuyển sang trung bình theo thứ và khi API trả 404.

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
[billpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/bill/page.tsx
[overview]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/page.tsx
[stats]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/statistics/page.tsx
[devices]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/devices/page.tsx
[device]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/devices/%5Bid%5D/page.tsx
[alerts]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/alerts/page.tsx
[plan]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/plan/page.tsx
[record]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/plan/%5Bid%5D/page.tsx
[layout]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/layout.tsx
[pages]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/layout.tsx
[error]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/error.tsx
[now]: ../../../../wattprint-expo/src/screens/now/index.tsx
[expoapi]: ../../../../wattprint-expo/src/features/billing/api.ts
[money]: ../../../../wattprint-expo/src/app/(app)/(tabs)/money.tsx
