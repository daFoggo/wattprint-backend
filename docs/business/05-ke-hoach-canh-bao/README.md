# Kế hoạch và cảnh báo

Thành viên hộ lập kế hoạch tiết kiệm cá nhân, nhận cảnh báo của hộ, theo dõi ngưỡng riêng và so sánh mức dùng điện. FastAPI core dùng dữ liệu điện, NILM và hóa đơn để tính kỳ vọng, ghi kết quả và phát sự kiện cảnh báo. Notification đọc trạng thái trước khi gửi và lấy số tổng hợp cho email tuần. Wappi đặt watch qua công cụ nội bộ, còn Next.js dùng các route insight để hiển thị và thao tác. [Core main][main] · [Insight worker][worker] · [Công cụ Wappi][tools] · [Notification][sender]

## Nghiệp vụ

| Mã | Tên | Actor | Quy tắc | API | Màn |
|---|---|---|---|---|---|
| 05-NV-01 | Lập kế hoạch cho kỳ điện | Thành viên, kể cả viewer demo | Một kế hoạch `active` mỗi người mỗi hộ. Cần biểu giá và dự báo. Bắt đầu trong kỳ hiện tại, từ ngày cơ sở cho phép tới hôm nay. Ngày sớm nhất là ngày bắt đầu kỳ hoặc ngày mô hình được huấn luyện nếu muộn hơn. Chọn 1–3 hành động, cặp thiết bị/hành động không lặp. Chỉ `always_on` có thiết bị rỗng. Thiết bị phải còn trong hộ. Số liệu hữu hạn, không âm, kWh mỗi hành động không vượt dự báo. Nhãn sau cắt khoảng trắng dài 1–200 ký tự. Lỗi 404 `tariff_not_found`, 409 `plan_exists`, 422 `bad_start`, `bad_actions`, `no_forecast`. [Schema][planschema] · [Kiểm tra và tạo][plans] | GET basis, POST plans | 05-MH-01 |
| 05-NV-02 | Đo và dừng kế hoạch | Thành viên, insight worker | Worker đo ngày đã qua có ít nhất 20 giờ thực đo. Tính kỳ vọng với thời tiết quan sát, giữ mức dùng nền và lịch hiện diện tại đầu kế hoạch. Chỉ thêm ngày mới, giữ nguyên ngày đã chốt khi huấn luyện lại. Thiết bị có mô hình tin cậy và có mức tham chiếu thì đo riêng. Khi có mốc NILM, đợi số liệu thiết bị tối đa 2 ngày. Kế hoạch qua cuối kỳ vẫn `active`, worker còn chốt ngày trong cửa sổ 7 ngày. Dừng chuyển sang `stopped`. Thiếu kế hoạch đang chạy trả 404 `plan_not_found`. UI dùng ngưỡng ±2σ√n cho kết quả, với σ rỗng khi dưới 14 mẫu sai số ngoài tập huấn luyện. [Đo và dừng][plans] · [Tiến độ][progress] | GET/DELETE plans/current | 05-MH-01 |
| 05-NV-03 | Xem lịch sử và chi tiết kế hoạch | Thành viên | Lịch sử tối đa 12, theo ngày bắt đầu mới nhất. Chỉ có kế hoạch đã đo và đã dừng của mình, hoặc kế hoạch người khác là chủ hộ đã dừng hay qua cuối kỳ. Đọc theo ID cho kế hoạch của mình hoặc của chủ hộ trong cùng hộ, kể cả khi chưa có trong lịch sử. Trả cờ `mine`. Không thấy bản ghi hợp lệ trả 404 `plan_not_found`. [Phạm vi kế hoạch][plans] | GET plans/history, GET plans/{plan_id} | 05-MH-01, 05-MH-02, 05-MH-03 |
| 05-NV-04 | Phát hiện và đọc cảnh báo | Insight worker, thành viên | Job 5 phút kiểm tra sắp vượt bậc, điện chờ, tải không giải thích được hoặc bất thường điện theo mô hình và bất thường thiết bị qua NILM. Bản ghi cùng khóa được cập nhật. Detector đóng cảnh báo khi điều kiện hết. API xếp chưa giải quyết trước, mới trước trong mỗi nhóm. Lọc `open`, `acknowledged`, `resolved`, giới hạn 1–100 mặc định 20, `offset` từ 0, tổng số khớp bộ lọc nằm ở header `X-Total-Count`. Web đọc 5 cảnh báo mỗi trang qua `?page=` trong URL, trang quá cuối hiện trang cuối, trang sai về trang đầu. Quyền theo ngày bỏ giờ, `resolved_at` và chi tiết giờ trong payload. [Detector][detectors] · [Router alerts][alertsr] · [Lịch job][worker] | GET alerts | 05-MH-04, Tổng quan, chi tiết Thiết bị |
| 05-NV-05 | Đánh dấu đã xem và phản hồi | Thành viên có quyền ghi | Chỉ cập nhật cảnh báo thuộc hộ. Đã xem chuyển `open` thành `acknowledged`, có thể gọi lại. Phản hồi `useful` hoặc `not_anomaly` lưu riêng theo người và cảnh báo, có thể sửa. Với quy tắc dùng độ nhạy, mỗi phiếu `not_anomaly` trong 90 ngày cộng 0,5 lần dải chuẩn, trần 3 lần. Viewer trả 403 `home_read_only`, ID ngoài hộ hoặc thiếu trả 404 `alert_not_found`. [Cập nhật][alertservice] · [Phản hồi][feedback] · [Schema][alertschema] | PATCH alerts/{alert_id}, POST alerts/{alert_id}/feedback | 05-MH-04, Tổng quan, chi tiết Thiết bị |
| 05-NV-06 | Đặt và hủy watch | Thành viên, Wappi | Watch riêng theo người/hộ, tối đa 10 đang chạy. Dùng ngưỡng `gt`/`lt` hữu hạn, trị tuyệt đối dưới 10¹¹. Thiết bị phải thuộc hộ. Chỉ xem theo ngày thì không đặt được các metric cần chi tiết theo giờ, ví dụ công suất trực tiếp và sự kiện thiết bị. Watch một lần đã vượt ngưỡng trả 409 `already_crossed` kèm giá trị hiện tại, đủ 10 trả 409 `too_many`. Lỗi 422: `bad_metric`, `bad_op`, `bad_threshold`, `no_device`, `bad_device` (phần "khác" không có lượt chạy), `no_tariff`, `ends_in_past`, `needs_hourly`, và `custom_sql_disabled`, `not_one_number` cho watch truy vấn riêng. Hủy watch không phải của mình hoặc không có trả 404 `watch_not_found`. Đặt tay mặc định `repeat=true`. Mặc định một lần hết cuối kỳ cho hóa đơn, cuối ngày cho điện trong ngày, còn lại 30 ngày, trần 90 ngày. Loại lặp tối đa 365 ngày, sự kiện thiết bị luôn lặp. Người tạo mới được hủy watch của mình. [Schema][watchschema] · [Vòng đời watch][watches] · [Quyền ghi][membership] | GET/POST watches, DELETE watches/{watch_id} | 05-MH-04, chi tiết Thiết bị, Wappi |
| 05-NV-07 | Kiểm tra watch và phát cảnh báo | Insight worker | Job lấy watch đến hạn mỗi phút. Metric được kiểm tra mỗi 1 phút (công suất và lượt chạy thiết bị), 10 phút (điện trong ngày, thiết bị trong ngày, truy vấn riêng) hoặc 60 phút (hóa đơn, dự báo). Watch lượt chạy thiết bị (`device_on`, `device_off`, `device_run_min`, `device_power_w`) cảnh báo một lần cho mỗi lượt. Cảnh báo watch có kind `watch_hit` hoặc `watch_broken`. Watch một lần thành `fired` khi trúng ngưỡng. Loại lặp giữ `active` và chống trùng theo giờ, ngày, kỳ hoặc lượt thiết bị. Hết hạn thành `expired`, ba lỗi đo liên tiếp thành `broken` và phát cảnh báo lỗi. Hủy được `active` hoặc `broken`. API danh sách trả tối đa 50 bản ghi, ưu tiên `active`. Job dọn watch đã kết thúc khi mốc `coalesce(fired_at, last_checked_at, created_at)` cũ hơn 90 ngày. [Watch service][watches] · [Lịch job][worker] | GET watches để xem kết quả | 05-MH-04, chi tiết Thiết bị, Wappi |
| 05-NV-08 | So mức dùng với các hộ khác | Thành viên, insight worker | Job ngày tính P10, P33, P66, P90 cho 30 ngày trọn vẹn, yêu cầu ≥90% độ phủ và ít nhất 10 hộ mỗi nhóm. Ưu tiên loại hộ ở kỳ mới nhất, dùng nhóm toàn bộ nếu kỳ đó thiếu nhóm cùng loại. Thiếu thống kê trả 404 `cohort_too_small`. Hộ không đủ độ phủ trả `kwh=null`, web ẩn so sánh. [Cohort][cohort] · [Query web][insightqueries] | GET cohort | Thống kê |
| 05-NV-09 | Dựng và đọc điện kỳ vọng | Thành viên xem theo giờ, insight worker | Mô hình LightGBM dùng thời tiết, lịch, hiện diện và xu hướng. Job ngày kiểm tra lịch huấn luyện, thường cách 7 ngày, cần ≥28 ngày có ≥22 giờ hợp lệ cho mô hình hộ. Job giờ tính lại kỳ vọng từ 70 ngày qua tới 35 ngày tới, tôn trọng mốc xóa lịch sử. API lấy khoảng `[from,to)` tối đa 8 ngày, trả P10/P50/P90 và kWh đo nếu có. P50 là giá trị trung tâm ước lượng theo trung bình. Khoảng sai trả 422, chỉ xem theo ngày trả 403 `detail_restricted`, chưa có giờ kỳ vọng trả mảng rỗng. [Huấn luyện][train] · [Làm mới][refresh] · [Router expect][expectr] | GET expected | Tổng quan, Thống kê, Cảnh báo dùng chung truy vấn công suất |
| 05-NV-10 | Cấp số liệu cho thông báo | Notification, insight worker | `energy.alert.opened` phát một lần khi cảnh báo `open` đạt `warning`/`critical` hoặc là `tier_near`. Notification dùng trạng thái để bỏ thư/gửi chậm khi cảnh báo đã qua. Tổng hợp tuần nhận `YYYY-Www`, trả điện hai tuần trước tuần yêu cầu, tiền/kWh kỳ hiện tại nếu có giá và số cảnh báo `open`. Tuần sai trả 422 `bad_week`. [Phát sự kiện][alertservice] · [Tổng hợp tuần][weekly] · [Gửi][sender] | GET internal weekly-summary, GET internal alert status | Không có UI |
| 05-NV-11 | Đổi tùy chọn cảnh báo tự động | Người dùng đã đăng nhập | Hai công tắc `notify_anomaly`, `notify_tier` lưu tùy chọn cá nhân ở notification. Có link sang Cài đặt thông báo. Nếu lưu lỗi, toast và hoàn tác công tắc. [AutoAlerts][auto] · [Action cài đặt][homeactions] · [Router tùy chọn][preferences] | PATCH /api/v1/users/me/preferences, ngoài module | 05-MH-04 |
| 05-NV-12 | Việc nền định kỳ của insight | Insight worker | Mỗi job chạy dưới khóa advisory theo tên, nhiều worker không chạy trùng, một nhà lỗi không dừng nhà khác. Chu kỳ: `bills` 1 giờ, `expect_train` 1 ngày, `expect` 1 giờ (chốt kế hoạch trước, rồi làm mới kỳ vọng), `forecasts` 1 ngày (lưu dự báo hóa đơn kỳ đang chạy để theo dõi độ chính xác), `cohorts` 1 ngày, `alerts` 5 phút, `watches` 1 phút, `upkeep` 1 giờ (xóa token phạm vi hết hạn và watch đã kết thúc), `cleanup` 1 ngày (xóa bảng thường theo tuổi, chỉ khi bật `retention_tiers`), `nilm_lag` 1 ngày (phát `energy.nilm.lagging` khi NILM chậm hơn công tơ từ 20 ngày, thành thông báo Telegram ở [06-NV-06](../06-thong-bao/README.md)). [Lịch job][worker] · [Job][jobs] | Không có API | Không có UI |
| 05-NV-13 | Dọn dữ liệu theo thành viên | Account, consumer | Xóa tài khoản xóa watch, kế hoạch, phản hồi cảnh báo, phản hồi gợi ý và log gửi ra của người đó ở mọi hộ. Thành viên rời hộ mất watch và kế hoạch ở hộ đó. Khi mức chi tiết của thành viên rút về theo ngày, các watch theo thời điểm hoặc truy vấn riêng của họ bị xóa vì có thể đọc số theo giờ. [Watch][watches] | Sự kiện thành viên, không có API riêng | Không có UI |

## API

**16 endpoint**, gồm 13 decorator dưới `/insights`, 2 dưới `/internal` và 1 dưới `/expected`. [Core main][main] · [Insight router][insightr] · [Expect router][expectr]

Thành viên là danh tính do gateway xác định và có hộ hiện tại, gồm viewer demo. Thiếu danh tính trả 401 `invalid_credentials`, thiếu hộ trả 404 `home_not_found`. Quyền ghi chặn viewer với 403 `home_read_only`. Quyền chi tiết chặn thành viên chỉ xem theo ngày với 403 `detail_restricted`. Route nội bộ dùng service key và Envoy chặn từ cổng công khai. [Quyền hộ][membership] · [Service key][key] · [Envoy][envoy]

| Method và path | Handler | Quyền | Màn hoặc component gọi |
|---|---|---|---|
| `POST /api/v1/insights/plans` | [`plans.py:create`][plansr] | Thành viên, gồm viewer demo cho kế hoạch riêng | 05-MH-01 `PlanBuilder` |
| `GET /api/v1/insights/plans/basis` | [`plans.py:basis`][plansr] | Thành viên | 05-MH-01 `Content` |
| `GET /api/v1/insights/plans/history` | [`plans.py:history`][plansr] | Thành viên, lịch sử của mình và chủ hộ | 05-MH-01 `HistoryLink`, 05-MH-02 `PlanHistory`, 05-MH-03 `Stepper` |
| `GET /api/v1/insights/plans/current` | [`plans.py:current`][plansr] | Thành viên, kế hoạch của mình | 05-MH-01 `Content` |
| `DELETE /api/v1/insights/plans/current` | [`plans.py:stop`][plansr] | Thành viên, kế hoạch của mình, gồm viewer demo | 05-MH-01 `PlanProgress` |
| `GET /api/v1/insights/plans/{plan_id}` | [`plans.py:one`][plansr] | Thành viên, kế hoạch của mình hoặc của chủ hộ | 05-MH-03 `Head`, `PlanRecord` |
| `GET /api/v1/insights/alerts` | [`alerts.py:alerts`][alertsr] | Thành viên, giấu giờ với quyền theo ngày, phân trang `limit`/`offset`, tổng ở `X-Total-Count` | 05-MH-04 danh sách đã phát, [Tổng quan][overview] tóm tắt, [chi tiết Thiết bị][device] lọc theo thiết bị |
| `PATCH /api/v1/insights/alerts/{alert_id}` | [`alerts.py:update_alert`][alertsr] | Thành viên có quyền ghi | 05-MH-04, [Tổng quan][overview] và [chi tiết Thiết bị][device] qua `SeenAlert` |
| `POST /api/v1/insights/alerts/{alert_id}/feedback` | [`alerts.py:feedback`][alertsr] | Thành viên có quyền ghi | 05-MH-04, [Tổng quan][overview] và [chi tiết Thiết bị][device] qua `AlertFeedback` |
| `GET /api/v1/insights/watches` | [`watches.py:watches`][watchr] | Thành viên, watch của mình | 05-MH-04 `WatchList`, [Tổng quan][overview] liên kết tới watch, [chi tiết Thiết bị][device] `DeviceAlertTile`, [Wappi][copilot] làm mới trạng thái |
| `POST /api/v1/insights/watches` | [`watches.py:create`][watchr] | Thành viên có quyền ghi, có ràng buộc chi tiết theo metric | 05-MH-04 `AddAlert`, [chi tiết Thiết bị][device] `DeviceAlertTile` |
| `DELETE /api/v1/insights/watches/{watch_id}` | [`watches.py:cancel`][watchr] | Thành viên có quyền ghi, watch của mình | 05-MH-04 `WatchList`, `AddAlert` và [chi tiết Thiết bị][device] cho công tắc bật/tắt |
| `GET /api/v1/insights/cohort` | [`cohort.py:cohort`][cohortr] | Thành viên | [Thống kê][stats] `PeerCompare` |
| `GET /api/v1/expected` | [`expect/routes/__init__.py:hours`][expectr] | Thành viên xem theo giờ | [Tổng quan][overview] so điện hôm nay với thường lệ, [Thống kê][stats] đường công suất thường lệ ở khung ngày. 05-MH-04 lấy chung `getPower`, sheet dùng lịch sử đo khung tuần. [Query năng lượng][energyqueries] |
| `GET /api/v1/internal/homes/{home_id}/weekly-summary` | [`internal.py:read_weekly_summary`][internal] | Service key, chỉ nội bộ | Không có UI. [Worker email tuần][notifyweekly] |
| `GET /api/v1/internal/alerts/{alert_id}/status` | [`internal.py:alert_status`][internal] | Service key, chỉ nội bộ | Không có UI. [Notification sender][sender] kiểm tra trạng thái, trả 404 `alert_not_found` nếu mất bản ghi. |

## Màn hình

**4 page thuộc nhóm**. Route mặc định tiếng Việt, thêm `/en` khi dùng tiếng Anh. Các màn dùng [dashboard layout][layout], [pages layout][pages] và [error boundary][error]. Các query dùng `account:view`.

| Mã | Route | Page | Component và hành động | Trạng thái và vùng con |
|---|---|---|---|---|
| 05-MH-01 | `/dashboard/plan` | [`plan/page.tsx`][planpage] | [`SavingsPlan`][savings] chọn [`PlanBuilder`][builder] hoặc [`PlanProgress`][progress]. Chọn gợi ý thiết bị hoặc giảm điện chờ, xem công sức và tiền ước tính, chỉnh ngày bắt đầu bằng DatePicker. Nhận gợi ý chọn sẵn từ liên kết của thiết bị/Wappi. Khi chạy, xem kết quả hộ và thiết bị, dừng bằng giữ nút. Sau cuối kỳ có nút bắt đầu lại qua thao tác dừng kế hoạch cũ. | Skeleton vùng nội dung và nút lịch sử. Thiếu cơ sở/hộ/giá thì có màn rỗng, có thông báo riêng nếu mất giá khi đang chạy. Lỗi tạo hiển thị trong builder. Chưa đo đủ thì báo sớm/chưa đủ. Tiến độ có [Tabs theo tuần][progress] để chọn nhóm ngày và link lịch sử khi có bản ghi. Viewer demo được lập/dừng kế hoạch riêng. |
| 05-MH-02 | `/dashboard/plan/history` | [`plan/history/page.tsx`][historypage] | [`PlanHistory`][historyui] xem danh sách, kết quả, khoảng ngày và mở từng bản ghi. | Skeleton, trạng thái rỗng khi chưa có kế hoạch phù hợp, nhãn mẫu cho kế hoạch người khác. Viewer demo xem kế hoạch chủ hộ theo quyền. |
| 05-MH-03 | `/dashboard/plan/[id]` | [`plan/[id]/page.tsx`][recordpage] | [`PlanRecord`][recordui] xem kết quả, hành động và thiết bị. Nút chuyển sang kế hoạch cũ/mới liền kề trong lịch sử. | Skeleton tiêu đề và nội dung. ID sai, không tồn tại hoặc ngoài quyền đi tới 404. Thiếu biểu giá thì tiêu đề còn, thân ẩn. Nhãn mẫu khi `mine=false`. |
| 05-MH-04 | `/dashboard/alerts` | [`alerts/page.tsx`][alertpage] | [`AddAlert`][add] mở sheet lưu ngưỡng ngày, kỳ, công suất hoặc theo thiết bị. [`AlertList`][list] xem cảnh báo đã phát, đánh dấu đã xem, phản hồi cảnh báo mô hình, mở thiết bị/watch. [`WatchList`][watchui] xem `active` và `broken`, hủy có xác nhận. [`AutoAlerts`][auto] đổi tùy chọn và mở Cài đặt thông báo. | Skeleton nút thêm và hai cột. Cột cảnh báo đã phát có [bộ chuyển trang][pager] 5 cảnh báo mỗi trang, ẩn khi chỉ một trang. `NoHome` nếu thiếu hộ/dữ liệu, danh sách rỗng có lời dẫn. Sheet chọn mẫu và hiển thị lỗi khi lưu. Viewer demo ẩn nút thêm, đánh dấu và phản hồi. Quyền theo ngày loại mẫu công suất và thiết bị khỏi sheet. |

Ở chi tiết thiết bị, [DeviceAlerts](../../../../wattprint-nextjs/apps/dashboard/features/insight/components/device-alerts.tsx) có bộ chọn mức chi tiết của biểu đồ bất thường khi dữ liệu cho phép.

## Mobile

| Mã | Trạng thái trên Expo |
|---|---|
| 05-MH-01–03, 05-NV-01–03 | Thiếu lập kế hoạch, đo tiến độ, dừng, lịch sử và chi tiết. |
| 05-MH-04, 05-NV-04–07, 05-NV-11 | Thiếu danh sách cảnh báo, phản hồi, cài watch, hủy watch và tùy chọn tự động. |
| 05-NV-08–09 | Thiếu so sánh hộ và điện kỳ vọng. Tab Năng lượng đọc mock, chưa gọi `cohort` hoặc `expected`. |
| 05-NV-10 | Handoff service nội bộ cho email và trạng thái cảnh báo, không có màn Expo tương ứng. |

Expo hiện có tab Nhà, Thiết bị, Năng lượng và Cài đặt. [Tab Expo][tabs] · [Nguồn dữ liệu năng lượng][energymock]

## Điểm lệch

- Form thêm cảnh báo chỉ cung cấp một phần metric của API. Tiền ngày quy đổi sang `today_kwh`. Watch SQL chỉ đi qua công cụ Wappi, schema POST thủ công không nhận metric đó. Các trạng thái `fired`, `expired`, `cancelled` có trong API nhưng danh sách Đang theo dõi chỉ hiện `active` và `broken`. [Mẫu UI][templates] · [Schema watch][watchschema] · [Công cụ Wappi][tools] · [WatchList][watchui]
- Kế hoạch qua cuối kỳ vẫn chiếm vị trí kế hoạch hiện tại. Lịch sử của chính mình chỉ nhận bản đã dừng và đã đo ít nhất một ngày. [Kế hoạch backend][plans] · [Tiến độ web][progress]
- Chi tiết Thiết bị ẩn phần tạo watch với viewer demo nhưng vẫn truyền thao tác đã xem và phản hồi vào danh sách bất thường. Backend vẫn chặn hai thao tác ghi với viewer. [Chi tiết Thiết bị][device] · [Router cảnh báo][alertsr]
- Cả hai endpoint `/internal` có consumer trong notification. So sánh hộ và điện kỳ vọng xuất hiện ở các màn dùng chung, không có page riêng trong nhóm. [Notification tuần][notifyweekly] · [Sender][sender] · [Thống kê][stats] · [Tổng quan][overview]

## Sơ đồ

- [Kế hoạch từ lúc đo tới lịch sử](diagrams/vong-doi-ke-hoach.html) cho thấy hết kỳ và dừng là hai mốc khác nhau.
- [Watch lặp và watch một lần](diagrams/vong-doi-watch.html) cho thấy khi nào tiếp tục kiểm tra, kết thúc hoặc phát lỗi.

[main]: ../../../services/core/app/main.py
[membership]: ../../../services/core/app/modules/home/dependencies.py
[key]: ../../../libs/wattprint_common/wattprint_common/identity.py
[envoy]: ../../../envoy/envoy.yaml
[insightr]: ../../../services/core/app/modules/insight/routes/__init__.py
[plansr]: ../../../services/core/app/modules/insight/routes/plans.py
[alertsr]: ../../../services/core/app/modules/insight/routes/alerts.py
[watchr]: ../../../services/core/app/modules/insight/routes/watches.py
[cohortr]: ../../../services/core/app/modules/insight/routes/cohort.py
[internal]: ../../../services/core/app/modules/insight/routes/internal.py
[expectr]: ../../../services/core/app/modules/expect/routes/__init__.py
[worker]: ../../../services/core/app/modules/insight/worker.py
[jobs]: ../../../services/core/app/modules/insight/services/jobs.py
[pager]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/alert-pager.tsx
[plans]: ../../../services/core/app/modules/insight/services/plans.py
[planschema]: ../../../services/core/app/modules/insight/schemas/schema_plan.py
[watches]: ../../../services/core/app/modules/insight/services/watches.py
[watchschema]: ../../../services/core/app/modules/insight/schemas/schema_watch.py
[detectors]: ../../../services/core/app/modules/insight/services/detectors.py
[alertservice]: ../../../services/core/app/modules/insight/services/alerts.py
[alertschema]: ../../../services/core/app/modules/insight/schemas/schema_alert.py
[feedback]: ../../../services/core/app/modules/insight/services/feedback.py
[cohort]: ../../../services/core/app/modules/insight/services/cohort.py
[train]: ../../../services/core/app/modules/expect/services/train.py
[refresh]: ../../../services/core/app/modules/expect/services/refresh.py
[weekly]: ../../../services/core/app/modules/insight/services/weekly.py
[tools]: ../../../services/core/app/modules/tools/services/tools.py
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
[watchui]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/watch-list.tsx
[auto]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/components/auto-alerts.tsx
[templates]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/templates.ts
[insightqueries]: ../../../../wattprint-nextjs/apps/dashboard/features/insight/queries.ts
[energyqueries]: ../../../../wattprint-nextjs/apps/dashboard/features/energy/queries.ts
[copilot]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/actions.ts
[homeactions]: ../../../../wattprint-nextjs/apps/dashboard/features/home/actions.ts
[planpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/plan/page.tsx
[historypage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/plan/history/page.tsx
[recordpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/plan/%5Bid%5D/page.tsx
[alertpage]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/alerts/page.tsx
[overview]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/page.tsx
[stats]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/statistics/page.tsx
[device]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/devices/%5Bid%5D/page.tsx
[layout]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/layout.tsx
[pages]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/layout.tsx
[error]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/error.tsx
[tabs]: ../../../../wattprint-expo/src/app/(app)/_layout.tsx
[energymock]: ../../../../wattprint-expo/src/features/energy/hooks/use-energy-summary.ts
