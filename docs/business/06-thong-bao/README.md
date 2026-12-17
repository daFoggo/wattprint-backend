# 06. Thông báo

Notification lưu tùy chọn thông báo và mã thiết bị của từng người, nhận sự kiện, xếp hàng rồi gửi qua SMTP, FCM HTTP v1 (đẩy điện thoại) hoặc Telegram. Account xác nhận người nhận, vai trò và quyền gửi email. Core cung cấp trạng thái cảnh báo và số liệu tuần. Hệ thống có ba kênh gửi là `email`, `push` và `telegram`. Actor gồm người đăng nhập, chủ nhà, thành viên, vận hành, tiến trình gửi và các service nội bộ. [Router](../../../services/notification/notification_service/routes/__init__.py) · [Worker](../../../services/notification/notification_service/worker.py) · [Clients](../../../services/notification/notification_service/services/clients.py)

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc | API hoặc sự kiện | Màn |
|---|---|---|---|---|---|
| 06-NV-01 | Cho phép nhận email | Người đăng nhập | Quyền `email` mặc định tắt. Bật hoặc rút ghi một bản mới ở Account. Đổi phiên bản chữ thì quyền cũ hết hiệu lực. Quyền tắt vẫn lưu được loại thư và web cảnh báo điều đó. [Consent](../../../services/account/account_service/services/consent.py) · [NotificationSettings](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/notifications/notification-settings.tsx) | `GET /api/v1/users/me/consents` · `PUT /api/v1/users/me/consents/email` | 06-MH-01 |
| 06-NV-02 | Chọn loại thông báo | Người đăng nhập | `notify_anomaly`, `notify_tier` và `weekly_summary` mặc định tắt; áp cho cả kênh `email` và `push` (quyền `email` chỉ chặn kênh email). PATCH chỉ đổi trường có giá trị, bỏ qua `null` và từ chối trường lạ. Hai công tắc `notify_anomaly` và `notify_tier` cũng có ở trang Cảnh báo. Lưu lỗi thì công tắc trở về trạng thái cũ. [Schema](../../../services/notification/notification_service/schemas/schema_preference.py) · [Preference](../../../services/notification/notification_service/services/preference.py) · [Action](../../../../wattprint-nextjs/apps/dashboard/features/home/actions.ts) | `GET, PATCH /api/v1/users/me/preferences` | 06-MH-01, trang Cảnh báo |
| 06-NV-03 | Gửi cảnh báo (email & push) | Core, chủ nhà, thành viên | Mỗi nhà nhận tối đa một đợt mỗi ngày cho một nguyên nhân. Người có thiết bị nhận thêm kênh `push` (FCM HTTP v1); người không có quyền email và không có thiết bị vẫn có bản ghi hiện trong `GET /notifications`. Chi tiết ở [mục thư cảnh báo](#thu-canh-bao). | `energy.alert.opened` · tra trạng thái và người nhận | Email có link tới Cảnh báo; push mang `{notification_id, target}` |
| 06-NV-04 | Gửi tóm tắt tuần | Người đã chọn, tiến trình theo lịch | Tiến trình gửi từ 08:00 thứ Hai giờ Việt Nam cho cả email (khi có quyền email) và push (khi có thiết bị), kèm bản ghi xem trong app. Chi tiết ở [mục thư tuần](#thu-tuan). | `GET /api/v1/internal/homes/{home_id}/weekly-summary?week=YYYY-Www` | Email có link tới Dashboard; push `target=stats` |
| 06-NV-05 | Danh sách thông báo, trạng thái đọc, thiết bị và gửi thử | Người đăng nhập | `GET /notifications` trả tối đa 50 sự việc mới nhất của người gọi (gộp `email`/`push` cùng sự việc thành một dòng, bỏ `telegram`), gồm `title`, `body`, `target`, `read_at`, không lộ payload hay địa chỉ. `POST /notifications/{id}/read` và `POST /notifications/read-all` đánh dấu đã đọc. `PUT/DELETE /notifications/devices` đăng ký (chuyển chủ nếu trùng token) và gỡ token Android. Gửi thử cần `Idempotency-Key` dài 1 đến 200 ký tự; chưa đồng ý email trả `409 no_email_consent`. [Notification service](../../../services/notification/notification_service/services/notification.py) · [Schema](../../../services/notification/notification_service/schemas/schema_notification.py) | `GET /api/v1/notifications` · `POST /api/v1/notifications/{notification_id}/read` · `POST /api/v1/notifications/read-all` · `PUT, DELETE /api/v1/notifications/devices` · `POST /api/v1/notifications/test` | App di động |
| 06-NV-06 | Báo vận hành qua Telegram | Core, Copilot, vận hành | Sự kiện NILM chậm hoặc phản hồi tiêu cực tạo một tin. Nội dung hội thoại chỉ được kèm khi người dùng chọn chia sẻ. Chưa cấu hình bot thì tin được đánh dấu bỏ qua. Tin dài tối đa 3.500 ký tự. [Ops consumer](../../../services/notification/notification_service/services/consumers.py) · [Sender](../../../services/notification/notification_service/services/sender.py) | `energy.nilm.lagging` · `copilot.feedback.negative` | Telegram của vận hành |
| 06-NV-07 | Gửi, thử lại và ghi nhật ký | Tiến trình gửi, SMTP, FCM, Telegram | Tiến trình gửi chạy mỗi 5 giây và thử lại khi lỗi. Token FCM không hợp lệ/đã hủy đăng ký bị xóa khỏi `tb_device_token`. Chi tiết ở [mục gửi thư](#gui-thu). | `GET /api/v1/internal/outbound?user_id=…` | Nhật ký hiện ở Privacy của [01](../01-tai-khoan-xac-thuc/README.md#man-hinh) |
| 06-NV-08 | Xóa dữ liệu thông báo của một người | Account, consumer khách demo | Xóa token thiết bị, tùy chọn, thông báo, nhật ký và khóa gửi thử của người đó. Gọi lại vẫn trả `200`. [Consumers](../../../services/notification/notification_service/services/consumers.py) · [Erase](../../../services/notification/notification_service/routes/internal.py#L28) | `account.guest.expired` · `POST /api/v1/internal/users/{user_id}/erase` | Gián tiếp qua nút xóa tài khoản |
| 06-NV-09 | Báo kế hoạch tiết kiệm giữa kỳ | Core, chủ kế hoạch | Insight chạy mỗi giờ và chỉ phát trong khung 08:00 giờ nhà, mỗi ngày từ nửa kỳ tới ngày cuối của kế hoạch đang chạy, phát `energy.plan.checkin`. Mỗi kế hoạch chỉ có một push (`kind=plan_checkin`, ref là id kế hoạch); nội dung là câu tiến độ như thư tuần. Thành viên mức `daily` nhận câu chung không có kWh. Người đã rời nhà không nhận. [Check-in][checkin] · [Consumers](../../../services/notification/notification_service/services/consumers.py) | `energy.plan.checkin` | Push `target=plan` |
| 06-NV-10 | Báo Wappi đã chuẩn bị đề xuất | Copilot, chủ watch tiền điện | Một push cho mỗi hội thoại Wappi mở sẵn (`kind=wappi`, ref là id hội thoại). Người đã rời nhà không nhận. Danh sách và dữ liệu push có thêm `conversation_id` để app mở đúng hội thoại; dòng khác có `conversation_id = null`. Xem [07-NV-13](../07-tro-ly-copilot/README.md). | `copilot.proposal.ready` | Push `target=wappi`, `{notification_id, target, conversation_id}` |

<a id="thu-canh-bao"></a>

### 06-NV-03. Thư cảnh báo

- Consumer tạo một bản ghi cho mỗi nhà, nguyên nhân và ngày theo giờ Việt Nam.
- Tiến trình gửi bỏ cảnh báo cũ hơn một ngày hoặc không còn mở.
- Người nhận phải còn hoạt động, có vai trò khác `viewer` và đủ điều kiện theo tùy chọn hoặc sở hữu watch. Kênh email cần đồng ý gửi thư. Kênh đẩy dùng token Android đã đăng ký.
- Cảnh báo từ watch chỉ tới chủ watch.
- Cảnh báo sắp lên bậc cần `notify_tier`. Cảnh báo khác cần `notify_anomaly`.
- Thành viên mức `daily` nhận thư chung, không có thiết bị, công suất hay thời gian. Thành viên mức `full` nhận chi tiết.
- Ngay trước khi gửi, tiến trình kiểm lại tài khoản, đồng ý, nhà và mức chi tiết của người nhận.
- Người bị hạ xuống `daily` sau khi thư đã xếp hàng nhận bản chung.

[Consumer](../../../services/notification/notification_service/services/consumers.py) · [Sender](../../../services/notification/notification_service/services/sender.py) · [Mẫu thư](../../../services/notification/notification_service/services/templates.py)

<a id="thu-tuan"></a>

### 06-NV-04. Thư tuần

- Tiến trình kiểm mỗi 5 phút, từ 08:00 đến hết thứ Hai.
- Mỗi người có một bản ghi cho mỗi tuần.
- Người nhận cần đang hoạt động, có nhà và có vai trò khác `viewer`. Email cần sự đồng ý. Android nhận thông báo qua FCM và xem lại trong danh sách.
- Thư nêu điện năng tuần trước và mức đổi so với tuần trước đó nếu có số nền.
- Thư thêm tiền điện đến nay và số cảnh báo đang mở khi có.
- Lỗi của một người không chặn người khác và được thử lại ở lượt sau.

[Weekly job](../../../services/notification/notification_service/services/weekly.py) · [Số liệu Core](../../../services/core/app/modules/insight/services/weekly.py) · [Mẫu thư](../../../services/notification/notification_service/services/templates.py#L141)

<a id="gui-thu"></a>

### 06-NV-07. Gửi và thử lại

- Bản ghi đi qua các trạng thái `PENDING`, `SENDING`, `SENT`, `SKIPPED` và `DEAD`.
- Mỗi lượt nhận tối đa 20 bản ghi và giữ quyền gửi 60 giây.
- Lỗi gửi được thử lại sau 1, 5 rồi 30 phút. Lần lỗi thứ năm chuyển sang `DEAD`.
- Khi Account hoặc Core không sẵn sàng, tiến trình hoãn 30 giây và không tính lỗi.
- Thư là văn bản thuần, SMTP có hạn chờ 20 giây.
- Tiến trình ghi nhật ký gửi ra ngoài trước khi gửi. Account đọc tối đa 5.000 dòng trong 30 ngày.
- Nhật ký quá 90 ngày được dọn mỗi ngày.

Máy chủ thư được cấu hình bằng các biến `SMTP_*`. Bản dev dùng Mailpit tại `http://localhost:21099`. Bản server dùng SMTP thật và không rơi về Mailpit. Keycloak gửi email tài khoản bằng SMTP khai trong realm, lấy cùng các biến. [Compose prod](../../../docker-compose.prod.yml) · [Triển khai](../../system/deploy.md) · [Cấu hình](../../../services/notification/notification_service/settings.py) · [Realm](../../../keycloak/realm/wattprint-realm.json)

## Tiến trình nền và consumer

| Tên | Việc làm | Nguồn |
|---|---|---|
| Sender | Mỗi 5 giây xếp thông báo cho từng người nhận và gửi qua kênh đã đăng ký. Mỗi ngày dọn nhật ký cũ | [Sender](../../../services/notification/notification_service/services/sender.py) |
| Weekly | Mỗi 5 phút kiểm tra thời điểm xếp tổng kết tuần | [Weekly](../../../services/notification/notification_service/services/weekly.py) |
| `notification.alerts` | Nhận `energy.alert.opened` | [Consumers](../../../services/notification/notification_service/services/consumers.py) |
| `notification.ops` | Nhận `energy.nilm.lagging` và `copilot.feedback.negative` | [Consumers](../../../services/notification/notification_service/services/consumers.py) |
| `notification.plans` | Nhận `energy.plan.checkin` (06-NV-09) | [Consumers](../../../services/notification/notification_service/services/consumers.py) |
| `notification.wappi` | Nhận `copilot.proposal.ready` (06-NV-10) | [Consumers](../../../services/notification/notification_service/services/consumers.py) |
| `notification.guest` | Nhận `account.guest.expired` và xóa dữ liệu của khách | [Consumers](../../../services/notification/notification_service/services/consumers.py) |

Consumer chỉ chạy khi có `RABBITMQ_URL`. Khi broker lỗi, consumer chờ tăng dần tối đa 30 giây. [Worker](../../../services/notification/notification_service/worker.py)

## API do module sở hữu

Envoy chuyển 8 thao tác công khai đến `notification`. Service có 13 decorator trong `preference.py`, `notification.py`, `internal.py` và `health.py`. Tiền tố service là `/api/v1`. Envoy chuyển các route công khai đến Notification và chặn route nội bộ từ ngoài. [Service main](../../../services/notification/notification_service/main.py) · [Envoy](../../../envoy/envoy.yaml)

| Method và đường dẫn | Handler | Quyền | Màn hoặc bên gọi |
|---|---|---|---|
| `GET /api/v1/users/me/preferences` | [preference.py](../../../services/notification/notification_service/routes/preference.py#L12) | Người gọi, tùy chọn của mình | 06-MH-01, Cảnh báo, tải dữ liệu |
| `PATCH /api/v1/users/me/preferences` | [preference.py](../../../services/notification/notification_service/routes/preference.py#L21) | Người gọi, tùy chọn của mình | 06-MH-01, Cảnh báo |
| `GET /api/v1/notifications` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L14) | Người gọi, bản ghi của mình | App di động |
| `PUT /api/v1/notifications/devices` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L24) | Người gọi, đăng ký hoặc chuyển chủ token Android | App di động |
| `DELETE /api/v1/notifications/devices` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L36) | Người gọi, gỡ token của mình | App di động |
| `POST /api/v1/notifications/read-all` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L49) | Người gọi, đánh dấu đọc toàn bộ | App di động |
| `POST /api/v1/notifications/{notification_id}/read` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L60) | Người gọi, đánh dấu đọc một thông báo (`404` nếu của người khác) | App di động |
| `POST /api/v1/notifications/test` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L73) | Người gọi đã đồng ý email, cần khóa idempotency | Không có UI |
| `GET /api/v1/internal/outbound` | [internal.py](../../../services/notification/notification_service/routes/internal.py#L14) | `X-Service-Key` | Account, chặn từ ngoài |
| `POST /api/v1/internal/users/{user_id}/erase` | [internal.py](../../../services/notification/notification_service/routes/internal.py#L30) | `X-Service-Key` | Saga của Account, chặn từ ngoài |
| `PATCH /api/v1/internal/users/{user_id}/preferences` | [internal.py](../../../services/notification/notification_service/routes/internal.py#L43) | `X-Service-Key` | Copilot (hành động `set_notification_preference`), chặn từ ngoài |
| `POST /api/v1/internal/users/{user_id}/notifications/read-all` | [internal.py](../../../services/notification/notification_service/routes/internal.py#L50) | `X-Service-Key` | Copilot (đánh dấu đã đọc), chặn từ ngoài |
| `GET /api/v1/health` | [health.py](../../../services/notification/notification_service/routes/health.py#L9) | Gọi thẳng service, kiểm DB | Healthcheck. Qua Envoy, đường dẫn này đi Core |

### API và kênh phụ thuộc

| Đường dẫn hoặc kênh | Bên gọi và mục đích | Nguồn |
|---|---|---|
| `GET /api/v1/users/me/consents` · `PUT /api/v1/users/me/consents/email` | Dashboard đọc và lưu quyền email ở Account | [User router](../../../services/account/account_service/routes/user.py) |
| `GET /api/v1/internal/homes/{home_id}/recipients` · `GET /api/v1/internal/users/{user_id}/recipient` | Notification lấy người nhận và kiểm lại từng người, dùng `X-Service-Key` | [Account internal](../../../services/account/account_service/routes/internal.py) |
| `GET /api/v1/internal/alerts/{alert_id}/status` · `GET /api/v1/internal/homes/{home_id}/weekly-summary` | Sender và weekly hỏi Core. `404` khi cảnh báo không còn, `422 bad_week` khi tuần sai định dạng | [Core internal](../../../services/core/app/modules/insight/routes/internal.py) |
| SMTP | Gửi email | [Sender](../../../services/notification/notification_service/services/sender.py) |
| FCM HTTP v1 | Gửi thông báo đẩy tới thiết bị Android, dùng Application Default Credentials cho dự án Firebase `wattprint-8de4f`. Cấu hình đọc đường dẫn ADC từ `FCM_CREDENTIALS_FILE` hoặc `GOOGLE_APPLICATION_CREDENTIALS` | [FCM](../../../services/notification/notification_service/services/fcm.py) |
| Telegram `sendMessage` | Gửi tin cho vận hành, cần `FEEDBACK_TELEGRAM_TOKEN` và `FEEDBACK_TELEGRAM_CHAT` | [Sender](../../../services/notification/notification_service/services/sender.py) |

<a id="man-hinh"></a>

## Màn hình

Module có một page Dashboard.

| Mã | Route | Page và component | Hành động và trạng thái |
|---|---|---|---|
| 06-MH-01 | `/[locale]/dashboard/settings/notifications` | [Page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/notifications/page.tsx) · [SettingsLayout](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/layout.tsx) · [NotificationSettings](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/notifications/notification-settings.tsx) | Một công tắc quyền email và ba công tắc loại thư. Skeleton khi tải. Báo khi quyền email đang tắt. Lưu lỗi thì công tắc quay lại và hiện cảnh báo. |

| Màn liên quan | Vai trò |
|---|---|
| [Cảnh báo](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/alerts/page.tsx) · [AutoAlerts](../../../../wattprint-nextjs/apps/dashboard/features/insight/components/auto-alerts.tsx) | Bật tắt thư bất thường và thư lên bậc. Có link sang tab Thông báo. |
| [01-MH-03](../01-tai-khoan-xac-thuc/README.md#man-hinh) | Có link sang tab Thông báo. Nhật ký và tệp xuất gồm dữ liệu của Notification. |

## Sơ đồ

- [Từ cảnh báo đến hộp thư](diagrams/gui-thu-canh-bao.html) đặt hai lần kiểm điều kiện quanh bước xếp thư. [Consumer](../../../services/notification/notification_service/services/consumers.py) · [Sender](../../../services/notification/notification_service/services/sender.py)

[checkin]: ../../../services/core/app/modules/insight/services/plans.py
