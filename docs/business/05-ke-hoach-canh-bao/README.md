# 05. Kế hoạch và cảnh báo

Thành viên hộ lập kế hoạch tiết kiệm, nhận cảnh báo, đặt watch theo ngưỡng riêng và so sánh mức dùng. Insight worker của Core tính kỳ vọng, ghi cảnh báo và phát sự kiện. Notification gửi email. Wappi đặt watch qua công cụ nội bộ. [Core main][main] · [Insight worker][worker] · [Công cụ Wappi][tools] · [Notification][sender]

## Nghiệp vụ

| Mã | Nghiệp vụ và người thực hiện | Quy tắc | API | Màn |
|---|---|---|---|---|
| 05-NV-01 | Lập kế hoạch cho kỳ điện. Thành viên, kể cả viewer demo. | Mỗi người có một kế hoạch `active` trong mỗi hộ.<br>Kế hoạch chọn 1 đến 3 việc, không lặp.<br>Chi tiết ở [mục điều kiện lập kế hoạch](#lap-ke-hoach). | `GET /insights/plans/basis`, `POST /insights/plans` | 05-MH-01 |
| 05-NV-02 | Đo và dừng kế hoạch. Thành viên, insight worker. | Worker đo ngày đã qua có ít nhất 20 giờ thực đo.<br>Hết kỳ, kế hoạch vẫn `active` và còn chốt ngày trong 7 ngày.<br>Chi tiết ở [mục đo và dừng kế hoạch](#do-ke-hoach). | `GET`, `DELETE /insights/plans/current` | 05-MH-01 |
| 05-NV-03 | Xem lịch sử và chi tiết kế hoạch. Thành viên. | Lịch sử có tối đa 12 kế hoạch đã có ngày đo, mới trước.<br>Kế hoạch của mình vào lịch sử khi đã dừng.<br>Kế hoạch của chủ hộ vào khi đã dừng hoặc đã qua cuối kỳ.<br>Đọc theo ID được kế hoạch của mình hoặc của chủ hộ.<br>Ngoài phạm vi trả 404 `plan_not_found`. [Phạm vi][plans] | `GET /insights/plans/history`, `GET /insights/plans/{plan_id}` | 05-MH-01 đến 05-MH-03 |
| 05-NV-04 | Phát hiện và đọc cảnh báo. Insight worker, thành viên. | Job 5 phút chạy các detector và đóng cảnh báo khi điều kiện hết.<br>API xếp cảnh báo chưa giải quyết trước, mới trước.<br>Thành viên xem theo ngày không thấy giờ.<br>Chi tiết ở [mục detector và danh sách cảnh báo](#phat-hien). | `GET /insights/alerts` | 05-MH-04, Tổng quan, chi tiết thiết bị |
| 05-NV-05 | Đánh dấu đã xem và phản hồi. Thành viên có quyền ghi. | Đã xem chuyển `open` thành `acknowledged`.<br>Phản hồi là `useful` hoặc `not_anomaly`, lưu theo người và sửa được.<br>Mỗi phiếu `not_anomaly` của hộ trong 90 ngày nới ngưỡng bất thường thêm 0,5 lần, trần 3 lần.<br>Viewer demo không thấy nút phản hồi, gọi thẳng API nhận 403 `home_read_only`. Cảnh báo ngoài hộ trả 404 `alert_not_found`. [Cập nhật][alertservice] · [Phản hồi][feedback] | `PATCH /insights/alerts/{alert_id}`, `POST /insights/alerts/{alert_id}/feedback` | 05-MH-04, Tổng quan, chi tiết thiết bị |
| 05-NV-06 | Đặt và hủy watch. Thành viên, Wappi. | Mỗi người có tối đa 10 watch đang chạy trong hộ.<br>Điều kiện là `gt` hoặc `lt` với một ngưỡng hữu hạn.<br>Thành viên xem theo ngày không đặt được watch cần số theo giờ.<br>Chi tiết ở [mục đặt và hủy watch](#dat-watch). | `GET`, `POST /insights/watches`, `DELETE /insights/watches/{watch_id}` | 05-MH-04, chi tiết thiết bị |
| 05-NV-07 | Kiểm tra watch và phát cảnh báo. Insight worker. | Worker kiểm công suất và lượt chạy thiết bị mỗi phút.<br>Điện trong ngày và câu hỏi riêng kiểm mỗi 10 phút.<br>Hóa đơn và dự báo kiểm mỗi giờ.<br>Chi tiết ở [mục kiểm tra watch](#kiem-watch). | `GET /insights/watches` | 05-MH-04 |
| 05-NV-08 | So mức dùng với hộ khác. Thành viên, insight worker. | Job ngày tính P10, P33, P66, P90 của 30 ngày gần nhất.<br>Một hộ cần độ phủ 90%. Một nhóm cần ít nhất 10 hộ.<br>Core ưu tiên nhóm cùng loại nhà, sau đó dùng nhóm toàn bộ.<br>Thiếu thống kê trả 404 `cohort_too_small`.<br>Hộ thiếu dữ liệu nhận `kwh` rỗng và web ẩn so sánh. [Cohort][cohort] | `GET /insights/cohort` | Thống kê |
| 05-NV-09 | Dựng và đọc điện kỳ vọng. Insight worker, thành viên xem theo giờ. | Mô hình LightGBM dùng thời tiết, lịch, hiện diện và xu hướng.<br>Mô hình hộ huấn luyện lại mỗi 7 ngày, cần 28 ngày có ít nhất 22 giờ.<br>Worker cũng huấn luyện mô hình theo thiết bị mỗi tuần.<br>Job giờ tính kỳ vọng từ 70 ngày trước tới 35 ngày sau.<br>API nhận khoảng `from`, `to` tối đa 8 ngày, trả P10, P50, P90 và kWh đo.<br>Khoảng sai trả 422. Chưa có mô hình trả mảng rỗng. [Huấn luyện][train] · [Làm mới][refresh] · [Mô hình thiết bị][devmodel] · [Router][expectr] | `GET /expected` | Tổng quan, Thống kê |
| 05-NV-10 | Cấp số liệu cho thông báo. Notification, insight worker. | Core phát `energy.alert.opened` một lần cho cảnh báo `tier_near`, `warning` hoặc `critical`.<br>Notification hỏi trạng thái trước khi gửi và bỏ cảnh báo đã đóng.<br>Cảnh báo watch chỉ gửi cho người đặt.<br>Viewer demo không nhận email. Người xem theo ngày nhận email không có chi tiết.<br>Email tuần lấy điện hai tuần trước, hóa đơn kỳ này và số cảnh báo `open`.<br>Tuần sai trả 422 `bad_week`. [Phát sự kiện][alertservice] · [Tổng hợp tuần][weekly] · [Gửi][sender] | `GET /internal/alerts/{alert_id}/status`, `GET /internal/homes/{home_id}/weekly-summary` | Không có UI |
| 05-NV-11 | Bật tắt cảnh báo tự động. Người dùng đã đăng nhập. | Trang Cảnh báo bật tắt `notify_anomaly` và `notify_tier`.<br>Quy tắc ở [06-NV-02](../06-thong-bao/README.md). [AutoAlerts][auto] · [Action][homeactions] · [Router tùy chọn][preferences] | `PATCH /api/v1/users/me/preferences` | 05-MH-04 |
| 05-NV-12 | Chạy việc nền định kỳ. Insight worker. | Mỗi job có một khóa riêng, nên hai worker không chạy trùng.<br>Một hộ lỗi không dừng hộ khác.<br>`watches` chạy mỗi phút, `alerts` mỗi 5 phút.<br>`bills`, `expect`, `upkeep`, `plan_checkins` chạy mỗi giờ (`plan_checkins` chỉ phát `energy.plan.checkin` trong khung 08:00 giờ nhà).<br>`expect_train`, `forecasts`, `cohorts`, `cleanup`, `nilm_lag` chạy mỗi ngày.<br>`upkeep` dọn token hết hạn, watch cũ và nhật ký gửi ra quá 90 ngày.<br>`cleanup` chỉ xóa khi bật `retention_tiers`.<br>`nilm_lag` báo khi NILM chậm công tơ từ 20 ngày, xem [06-NV-06](../06-thong-bao/README.md). [Lịch job][worker] · [Job][jobs] | Không có API | Không có UI |
| 05-NV-13 | Dọn dữ liệu theo thành viên. Consumer của Core. | Xóa tài khoản hoặc khách demo hết hạn xóa watch, kế hoạch, phản hồi và nhật ký gửi ra.<br>Thành viên rời hộ mất watch và kế hoạch ở hộ đó.<br>Thành viên chuyển sang xem theo ngày mất các watch cần số theo giờ và watch câu hỏi riêng. [Consumer][consumers] · [Watch][watches] | Sự kiện, không có API | Không có UI |
| 05-NV-14 | Dựng lịch sử kế hoạch demo. Vận hành. | Script tạo kế hoạch đã dừng cho chủ nhà demo trên các kỳ đã kết thúc.<br>Mô hình đo chỉ học dữ liệu trước ngày bắt đầu kế hoạch.<br>Chạy lại thay các kế hoạch demo cũ. [Script][seedplans] | CLI | 05-MH-02 |
| 05-NV-15 | Tạo cảnh báo mô phỏng. Vận hành. | Script tạo cảnh báo đã giải quyết với khóa `sim:` để danh sách có nhiều trang.<br>Chạy lại không nhân đôi. `--purge` xóa đúng các dòng đó.<br>Cảnh báo mô phỏng không gửi email. [Script][seedalerts] | CLI | 05-MH-04 |

<a id="lap-ke-hoach"></a>

### 05-NV-01. Điều kiện lập kế hoạch

- Hộ phải có biểu giá và dự báo.
- Ngày bắt đầu nằm trong kỳ, không sau hôm nay.
- Ngày sớm nhất là đầu kỳ, hoặc ngày huấn luyện mô hình nếu muộn hơn.
- Chỉ `always_on` không gắn thiết bị.
- Nhãn dài 1 đến 200 ký tự.
- kWh mỗi việc không âm và không vượt dự báo.
- Lỗi là 404 `tariff_not_found`, 409 `plan_exists`, 422 `bad_start`, `bad_actions`, `no_forecast`.

[Schema][planschema] · [Kiểm và tạo][plans]

<a id="do-ke-hoach"></a>

### 05-NV-02. Đo và dừng kế hoạch

- Ngày đã đo giữ nguyên khi mô hình huấn luyện lại.
- Ngày vắng nhà (vắng từ 18 giờ) vẫn hiện trong kế hoạch nhưng không tính vào tiến độ: số ngày đo, kWh và tiền tiết kiệm.
- Thiết bị có mô hình tin cậy được đo riêng.
- Worker chờ số liệu NILM tối đa 2 ngày.
- Dừng kế hoạch chuyển nó sang `stopped`.
- Không có kế hoạch đang chạy trả 404 `plan_not_found`.
- Web so kết quả với ngưỡng ±2σ√n.
- Dưới 14 mẫu sai số thì chưa có σ.

[Đo và dừng][plans] · [Tiến độ][progress]

<a id="phat-hien"></a>

### 05-NV-04. Detector và danh sách cảnh báo

- `standby_high` báo điện chờ ba đêm vượt 1,3 lần mức thường và thêm 50 W.
- `tier_near` báo khi đã ở bậc 2 trở lên hoặc sắp qua bậc trong 3 ngày.
- `usage_anomaly` báo khi điện vượt kỳ vọng đủ lớn về tiền.
- Hộ chưa có mô hình dùng `unexplained_load`.
- Phần chưa rõ phải cao thêm 300 W trong 30 phút.
- `device_anomaly` báo thiết bị chạy lâu, lạ giờ, dày hơn hoặc tốn hơn thường ngày.
- `status` lọc `open`, `acknowledged`, `resolved`.
- `limit` từ 1 đến 100, mặc định 20.
- Header `X-Total-Count` trả tổng số.

[Detector][detectors] · [Tín hiệu thiết bị][signals] · [Router][alertsr]

<a id="dat-watch"></a>

### 05-NV-06. Đặt và hủy watch

- Watch một lần đã vượt ngưỡng trả 409 `already_crossed` kèm giá trị.
- Đủ 10 trả 409 `too_many`.
- Đầu vào sai trả 422 kèm mã lỗi.
- Hủy watch không có trả 404 `watch_not_found`.
- Đặt tay mặc định lặp và hết hạn sau 365 ngày.
- Watch một lần hết hạn cuối kỳ, cuối ngày hoặc sau 30 ngày, tối đa 90 ngày.
- Watch theo lượt chạy thiết bị luôn lặp.
- Web đặt ngưỡng tiền ngày, tiền kỳ, công suất và thiết bị.
- Watch theo câu hỏi riêng chỉ đặt qua Wappi.

[Schema][watchschema] · [Vòng đời][watches] · [Mẫu web][templates]

<a id="kiem-watch"></a>

### 05-NV-07. Kiểm tra watch

- Cảnh báo thường có loại `watch_hit`.
- Watch lượt chạy tạo `device_on`, `device_off`, `device_long_run` hoặc `device_high_power`, một lần mỗi lượt.
- Watch một lần thành `fired`.
- Watch lặp giữ `active` và báo một lần mỗi giờ, ngày hoặc kỳ.
- Hết hạn thành `expired`.
- Ba lỗi đo liên tiếp thành `broken` và tạo `watch_broken`.
- Danh sách trả tối đa 50 watch, `active` trước.
- Watch kết thúc được dọn sau 90 ngày.

[Watch][watches] · [Lịch job][worker]

## API

16 decorator, gồm 13 route dưới `/insights`, 2 route nội bộ và 1 route `/expected`. Thiếu danh tính trả 401, thiếu hộ trả 404. Viewer demo gọi route cần quyền ghi nhận 403 `home_read_only`. Người xem theo ngày gọi route theo giờ nhận 403 `detail_restricted`. Route nội bộ dùng khóa dịch vụ, cổng công khai không mở chúng. [Quyền trong hộ][membership] · [Khóa dịch vụ][key] · [Envoy][envoy]

| Method và path | Handler | Quyền | Màn hoặc bên gọi |
|---|---|---|---|
| `POST /api/v1/insights/plans` | [`plans.py:create`][plansr] | Thành viên, gồm viewer demo | 05-MH-01 |
| `GET /api/v1/insights/plans/basis` | [`plans.py:basis`][plansr] | Thành viên | 05-MH-01 |
| `GET /api/v1/insights/plans/history` | [`plans.py:history`][plansr] | Thành viên | 05-MH-01 đến 05-MH-03 |
| `GET /api/v1/insights/plans/current` | [`plans.py:current`][plansr] | Thành viên, kế hoạch của mình | 05-MH-01 |
| `DELETE /api/v1/insights/plans/current` | [`plans.py:stop`][plansr] | Thành viên, kế hoạch của mình | 05-MH-01 |
| `GET /api/v1/insights/plans/{plan_id}` | [`plans.py:one`][plansr] | Kế hoạch của mình hoặc của chủ hộ | 05-MH-03 |
| `GET /api/v1/insights/alerts` | [`alerts.py:alerts`][alertsr] | Thành viên | 05-MH-04, [Tổng quan][overview], [chi tiết thiết bị][device] |
| `PATCH /api/v1/insights/alerts/{alert_id}` | [`alerts.py:update_alert`][alertsr] | Quyền ghi | 05-MH-04, [Tổng quan][overview], [chi tiết thiết bị][device] |
| `POST /api/v1/insights/alerts/{alert_id}/feedback` | [`alerts.py:feedback`][alertsr] | Quyền ghi | 05-MH-04, [Tổng quan][overview], [chi tiết thiết bị][device] |
| `GET /api/v1/insights/watches` | [`watches.py:watches`][watchr] | Watch của mình | 05-MH-04, [Tổng quan][overview], [chi tiết thiết bị][device], [Wappi][copilot] |
| `POST /api/v1/insights/watches` | [`watches.py:create`][watchr] | Quyền ghi | 05-MH-04, [chi tiết thiết bị][device] |
| `DELETE /api/v1/insights/watches/{watch_id}` | [`watches.py:cancel`][watchr] | Quyền ghi, watch của mình | 05-MH-04, [chi tiết thiết bị][device] |
| `GET /api/v1/insights/cohort` | [`cohort.py:cohort`][cohortr] | Thành viên | [Thống kê][stats] |
| `GET /api/v1/expected` | [`expect/routes/__init__.py:hours`][expectr] | Thành viên xem theo giờ | [Tổng quan][overview], [Thống kê][stats], [Cảnh báo][alertpage] |
| `GET /api/v1/internal/homes/{home_id}/weekly-summary` | [`internal.py:read_weekly_summary`][internal] | Khóa dịch vụ | [Worker email tuần][notifyweekly] |
| `GET /api/v1/internal/alerts/{alert_id}/status` | [`internal.py:alert_status`][internal] | Khóa dịch vụ | [Notification sender][sender] |

## Màn hình

Nhóm có 4 page. Chúng dùng [dashboard layout][layout], [pages layout][pages] và [trang lỗi][error].

| Mã | Route và page | Component và hành động | Trạng thái |
|---|---|---|---|
| 05-MH-01 | [`/dashboard/plan`][planpage] | [`SavingsPlan`][savings] hiện [trình lập kế hoạch][builder] hoặc [tiến độ][progress].<br>Người dùng chọn gợi ý thiết bị hoặc giảm điện chờ, rồi chọn ngày bắt đầu.<br>Liên kết từ thiết bị và Wappi chọn sẵn gợi ý.<br>Tiến độ có tab việc, tuần và ngày.<br>Giữ nút để dừng. Hết kỳ có nút bắt đầu lại. | Có skeleton.<br>Thiếu hộ, biểu giá hoặc dự báo hiện trạng thái rỗng.<br>Lỗi tạo hiện trong trình lập kế hoạch.<br>Viewer demo lập và dừng kế hoạch riêng. |
| 05-MH-02 | [`/dashboard/plan/history`][historypage] | [Lịch sử][historyui] hiện kết quả, khoảng ngày và mở từng kế hoạch. | Có skeleton và trạng thái rỗng.<br>Kế hoạch của người khác có nhãn mẫu. |
| 05-MH-03 | [`/dashboard/plan/[id]`][recordpage] | [Bản ghi kế hoạch][recordui] hiện kết quả, việc đã chọn và thiết bị.<br>Hai nút chuyển kế hoạch cũ và mới. | ID lạ ra trang 404.<br>Thiếu biểu giá chỉ còn tiêu đề.<br>Kế hoạch của người khác có nhãn mẫu. |
| 05-MH-04 | [`/dashboard/alerts`][alertpage] | [Thêm cảnh báo][add] mở sheet chọn mẫu và ngưỡng.<br>[Danh sách cảnh báo][list] đánh dấu đã xem, phản hồi và mở thiết bị hoặc watch.<br>[Danh sách watch][watchui] hiện watch `active` và `broken`, hủy có xác nhận.<br>[Cảnh báo tự động][auto] bật tắt email và mở Cài đặt thông báo. | Mỗi trang 5 cảnh báo qua `?page=`, xem [bộ chuyển trang][pager].<br>Viewer demo không thấy nút thêm, đã xem và phản hồi.<br>Người xem theo ngày không có mẫu công suất và thiết bị. |

Trang chi tiết thiết bị có [ô cảnh báo thiết bị](../../../../wattprint-nextjs/apps/dashboard/features/insight/components/device-alerts.tsx). Người dùng bật báo khi thiết bị bật hoặc tắt. Họ cũng đặt ngưỡng phút chạy, công suất hoặc tiền ngày. Viewer demo không thấy ô này.

## Sơ đồ

- [Kế hoạch từ lúc đo tới lịch sử](diagrams/vong-doi-ke-hoach.html) tách mốc hết kỳ và mốc dừng.
- [Watch lặp và watch một lần](diagrams/vong-doi-watch.html) cho thấy khi nào watch kết thúc hoặc báo lỗi.

[main]: ../../../services/core/app/main.py
[membership]: ../../../services/core/app/modules/home/dependencies.py
[key]: ../../../libs/wattprint_common/wattprint_common/identity.py
[envoy]: ../../../envoy/envoy.yaml
[consumers]: ../../../services/core/app/consumers.py
[plansr]: ../../../services/core/app/modules/insight/routes/plans.py
[alertsr]: ../../../services/core/app/modules/insight/routes/alerts.py
[watchr]: ../../../services/core/app/modules/insight/routes/watches.py
[cohortr]: ../../../services/core/app/modules/insight/routes/cohort.py
[internal]: ../../../services/core/app/modules/insight/routes/internal.py
[expectr]: ../../../services/core/app/modules/expect/routes/__init__.py
[worker]: ../../../services/core/app/modules/insight/worker.py
[jobs]: ../../../services/core/app/modules/insight/services/jobs.py
[plans]: ../../../services/core/app/modules/insight/services/plans.py
[planschema]: ../../../services/core/app/modules/insight/schemas/schema_plan.py
[watches]: ../../../services/core/app/modules/insight/services/watches.py
[watchschema]: ../../../services/core/app/modules/insight/schemas/schema_watch.py
[detectors]: ../../../services/core/app/modules/insight/services/detectors.py
[signals]: ../../../services/core/app/modules/insight/services/device_signals.py
[alertservice]: ../../../services/core/app/modules/insight/services/alerts.py
[feedback]: ../../../services/core/app/modules/insight/services/feedback.py
[cohort]: ../../../services/core/app/modules/insight/services/cohort.py
[train]: ../../../services/core/app/modules/expect/services/train.py
[refresh]: ../../../services/core/app/modules/expect/services/refresh.py
[devmodel]: ../../../services/core/app/modules/expect/services/device.py
[weekly]: ../../../services/core/app/modules/insight/services/weekly.py
[tools]: ../../../services/core/app/modules/tools/services/tools.py
[seedplans]: ../../../services/core/scripts/seed_demo_plans.py
[seedalerts]: ../../../services/core/scripts/seed_alerts_demo.py
[notifyweekly]: ../../../services/notification/notification_service/services/weekly.py
[sender]: ../../../services/notification/notification_service/services/sender.py
[preferences]: ../../../services/notification/notification_service/routes/preference.py
[builder]: ../../../../wattprint-nextjs/apps/dashboard/features/plan/components/plan-builder.tsx
[progress]: ../../../../wattprint-nextjs/apps/dashboard/features/plan/components/plan-progress.tsx
[savings]: ../../../../wattprint-nextjs/apps/dashboard/features/plan/components/savings-plan.tsx
[historyui]: ../../../../wattprint-nextjs/apps/dashboard/features/plan/components/plan-history.tsx
[recordui]: ../../../../wattprint-nextjs/apps/dashboard/features/plan/components/plan-record.tsx
[add]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/add-alert.tsx
[list]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/alert-list.tsx
[pager]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/alert-pager.tsx
[watchui]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/watch-list.tsx
[auto]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/auto-alerts.tsx
[templates]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/templates.ts
[copilot]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/actions.ts
[homeactions]: ../../../../wattprint-nextjs/apps/dashboard/features/home/actions.ts
[planpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/plan/page.tsx
[historypage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/plan/history/page.tsx
[recordpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/plan/%5Bid%5D/page.tsx
[alertpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/alerts/page.tsx
[overview]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/page.tsx
[stats]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/statistics/page.tsx
[device]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/devices/%5Bid%5D/page.tsx
[layout]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/layout.tsx
[pages]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/layout.tsx
[error]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/error.tsx
