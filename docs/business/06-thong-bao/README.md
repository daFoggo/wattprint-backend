# 06. Thông báo

Notification lưu lựa chọn cá nhân, nhận sự kiện, xếp thư và thông báo vận hành rồi gửi qua SMTP hoặc Telegram. Account xác nhận người nhận, vai trò và quyền gửi email. Energy cung cấp trạng thái cảnh báo và dữ liệu tuần. Actor gồm người đăng nhập, chủ nhà, thành viên, viewer, vận hành, tiến trình gửi và các service nội bộ. [Router](../../../services/notification/notification_service/routes/__init__.py) · [Worker](../../../services/notification/notification_service/worker.py) · [Clients](../../../services/notification/notification_service/services/clients.py)

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc | API hoặc sự kiện | Màn |
|---|---|---|---|---|---|
| 06-NV-01 | Cho phép nhận email | Người đăng nhập | Đồng ý theo mục đích `email` mặc định tắt. Bật hoặc rút ghi bản mới ở Account. Đồng ý hết hiệu lực nếu phiên bản thay đổi. Ba lựa chọn nội dung được lưu độc lập. UI cảnh báo khi quyền gửi đang tắt, vẫn cho lưu lựa chọn. [Consent](../../../services/account/account_service/services/consent.py) · [NotificationSettings](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/notifications/notification-settings.tsx) | `GET /api/v1/users/me/consents` · `PUT /api/v1/users/me/consents/email` | 06-MH-01 |
| 06-NV-02 | Chọn nội dung email | Người đăng nhập | `notify_anomaly`, `notify_tier`, `weekly_summary` đều mặc định false. PATCH chỉ cập nhật trường có giá trị, bỏ qua `null`, từ chối field lạ. Notification trả bản mới hoặc mặc định. Web làm mới màn sau khi lưu. [Schema](../../../services/notification/notification_service/schemas/schema_preference.py) · [Preference](../../../services/notification/notification_service/services/preference.py) · [Action](../../../../wattprint-nextjs/apps/dashboard/features/home/actions.ts) | `GET, PATCH /api/v1/users/me/preferences` | 06-MH-01 · 05 Alerts và 01 Privacy export dùng chung |
| 06-NV-03 | Gửi email cảnh báo | Energy, chủ nhà, thành viên có quyền | Consumer tạo một bản ghi nhà theo nhà, nguyên nhân và ngày ICT. Bỏ qua cảnh báo quá một ngày hoặc không còn ở trạng thái `open`. Loại tài khoản bất hoạt, thiếu đồng ý và viewer. Cảnh báo watch chỉ tới chủ watch. Cảnh báo bậc hoặc bất thường cần lựa chọn tương ứng. Mức `daily` chỉ thấy lời báo chung, `full` có chi tiết cảnh báo. Khi tách bản ghi của hộ thành thư từng người, worker kiểm trạng thái cảnh báo. Trước SMTP, worker kiểm lại tài khoản còn hoạt động, consent và hộ của người nhận. [Consumer](../../../services/notification/notification_service/services/consumers.py) · [Sender](../../../services/notification/notification_service/services/sender.py) · [Mẫu thư](../../../services/notification/notification_service/services/templates.py) | `energy.alert.opened` · tra trạng thái và recipients | Nhận email, link tới Alerts |
| 06-NV-04 | Gửi tóm tắt tuần | Thành viên đã chọn, tiến trình theo lịch | Chạy mỗi 5 phút từ 08:00 đến hết thứ Hai ICT. Dùng năm và tuần ISO hiện tại làm khóa; Core tính số liệu tuần trước. Mỗi người một bản ghi tuần, cần tài khoản hoạt động, consent, có nhà và vai trò khác viewer khi xếp. Lấy điện năng tuần, so sánh tuần trước nếu có số nền và thêm số kỳ hoặc cảnh báo mở khi có. Lỗi của một người được thử lại ở tick sau. [Weekly job](../../../services/notification/notification_service/services/weekly.py) · [Weekly Core](../../../services/core/app/modules/insight/services/weekly.py) · [Template](../../../services/notification/notification_service/services/templates.py#L141) | `GET /api/v1/internal/homes/{home_id}/weekly-summary?week=YYYY-Www` | Nhận email, link tới Dashboard |
| 06-NV-05 | Xếp thư thử và tra lịch sử thư | Người đăng nhập | POST cần `Idempotency-Key` dài 1–200 ký tự. Cùng tài khoản và khóa trả response đã lưu. Tài khoản bất hoạt, không tìm thấy hoặc chưa đồng ý trả 409 `no_email_consent` khi xếp mới. 202 trả ID và `PENDING`. GET trả tối đa 50 bản ghi riêng của người gọi, mới nhất trước, có trạng thái và thời điểm, bỏ payload và địa chỉ. [Notification service](../../../services/notification/notification_service/services/notification.py) · [Schema](../../../services/notification/notification_service/schemas/schema_notification.py) | `POST /api/v1/notifications/test` · `GET /api/v1/notifications` | Không có UI gọi hai API |
| 06-NV-06 | Báo vận hành qua Telegram | Energy, Copilot, vận hành | Khi tiến trình nhận sự kiện chậm NILM hoặc phản hồi tiêu cực, xếp một bản ghi theo ID sự kiện hoặc ID tin nhắn. Transcript chỉ thêm khi sự kiện có `share_content`. Chưa cấu hình bot hoặc chat thì bỏ qua. Nội dung giới hạn 3.500 ký tự. [Ops consumer](../../../services/notification/notification_service/services/consumers.py#L44) · [Sender](../../../services/notification/notification_service/services/sender.py) | `energy.nilm.lagging` · `copilot.feedback.negative` · Telegram `sendMessage` | Telegram của vận hành. Không có UI Notification |
| 06-NV-07 | Gửi, thử lại và ghi dữ liệu gửi ra ngoài | Worker, SMTP, Telegram | Worker chạy mỗi 5 giây, nhận lô tối đa 20 với lease 60 giây. Trạng thái `PENDING`, `SENDING`, `SENT`, `SKIPPED`, `DEAD`. Lỗi đích dùng lùi 1, 5, 30 phút, dừng sau 5 lần lỗi. Account hoặc Energy không sẵn sàng hoãn 30 giây và không tính lượt lỗi khi rơi vào nhánh xử lý tương ứng. Thư là văn bản thuần, gửi qua SMTP với hết hạn 20 giây. Máy chủ thư cấu hình bằng `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_STARTTLS`, `SMTP_USER`, `SMTP_PASSWORD`. Bản dev dùng Mailpit (hộp thư `http://localhost:21099`), bản server dùng SMTP thật và bắt buộc đặt các biến này, không rơi về Mailpit. Worker ghi log trước khi gửi, Account đọc tối đa 5.000 dòng trong 30 ngày; worker dọn log trên 90 ngày mỗi ngày một lần. [Compose prod](../../../docker-compose.prod.yml) · [Triển khai](../../system/deploy.md) · [Cấu hình](../../../services/notification/notification_service/settings.py) [Sender](../../../services/notification/notification_service/services/sender.py) · [Model](../../../services/notification/notification_service/models/model_notification.py) · [Internal router](../../../services/notification/notification_service/routes/internal.py) | `GET /api/v1/internal/outbound?user_id=…` | 01 Privacy OutboundLog qua Account |
| 06-NV-08 | Dọn dữ liệu thông báo | Account, consumer guest | Khi khách hết hạn hoặc Account yêu cầu xóa, xóa thuê bao, bản ghi tin nhắn theo người và log gửi ra ngoài. Gọi lặp vẫn trả 200, kể cả không còn dữ liệu. [Consumers](../../../services/notification/notification_service/services/consumers.py) · [Erase handler](../../../services/notification/notification_service/routes/internal.py#L28) | `account.guest.expired` · `POST /api/v1/internal/users/{user_id}/erase` | 01 Account DeleteAccountRow gọi gián tiếp |
| 06-NV-09 | Thông báo đẩy | Người dùng | Schema hàng đợi chỉ có kênh `email` và `telegram`. Không thấy route đăng ký thiết bị, gửi push, yêu cầu quyền thông báo hoặc xử lý push trong Expo. [Model](../../../services/notification/notification_service/models/model_notification.py) · [Notification routes](../../../services/notification/notification_service/routes) · [Expo routes](../../../../wattprint-expo/src/app) | Chưa có API push trong phạm vi kiểm kê | Chưa có màn push |

## API do module sở hữu

**Kiểm kê.** Notification có **7 decorator router** trong `preference.py` (2), `notification.py` (2), `internal.py` (2), `health.py` (1). Prefix service là `/api/v1`. Envoy chuyển các route công khai có xác thực đến Notification và chặn route nội bộ từ ngoài. [Service main](../../../services/notification/notification_service/main.py) · [Envoy](../../../envoy/envoy.yaml)

| Method và đường dẫn | Handler | Quyền | Màn hoặc bên gọi |
|---|---|---|---|
| `GET /api/v1/users/me/preferences` | [preference.py](../../../services/notification/notification_service/routes/preference.py#L12) | Người gọi được gateway xác thực, tùy chọn của mình | 06-MH-01, Alerts AutoAlerts, route Privacy export |
| `PATCH /api/v1/users/me/preferences` | [preference.py](../../../services/notification/notification_service/routes/preference.py#L21) | Người gọi được gateway xác thực, tùy chọn của mình | 06-MH-01 và Alerts AutoAlerts qua `saveHomeSettingsAction` |
| `GET /api/v1/notifications` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L14) | Người gọi được gateway xác thực, bản ghi của mình | Không có UI |
| `POST /api/v1/notifications/test` | [notification.py](../../../services/notification/notification_service/routes/notification.py#L24) | Người gọi được gateway xác thực, khóa idempotency, Account hoạt động và đồng ý email khi xếp mới | Không có UI |
| `GET /api/v1/internal/outbound` | [internal.py](../../../services/notification/notification_service/routes/internal.py#L14) | `X-Service-Key`, bắt buộc `user_id` UUID | Account lấy log khi Privacy hoặc export gọi |
| `POST /api/v1/internal/users/{user_id}/erase` | [internal.py](../../../services/notification/notification_service/routes/internal.py#L28) | `X-Service-Key` | Account saga, không có UI trực tiếp |
| `GET /api/v1/health` | [health.py](../../../services/notification/notification_service/routes/health.py#L9) | Service trực tiếp, kiểm DB | Healthcheck. Route cùng tên trên Envoy đi Core |

### API và kênh phụ thuộc

| Method, đường dẫn hoặc kênh | Caller và quyền | Nguồn |
|---|---|---|
| `GET /api/v1/users/me/consents` · `PUT /api/v1/users/me/consents/email` | Dashboard đọc trạng thái và lưu consent của người gọi ở Account | [Account user router](../../../services/account/account_service/routes/user.py) · [Copilot server](../../../../wattprint-nextjs/apps/dashboard/features/copilot/server.ts) |
| `GET /api/v1/internal/homes/{home_id}/recipients` · `GET /api/v1/internal/users/{user_id}/recipient` | Notification đọc danh sách và kiểm lại từng người trước khi gửi. `X-Service-Key` | [Account internal](../../../services/account/account_service/routes/internal.py) |
| `GET /api/v1/internal/alerts/{alert_id}/status` · `GET /api/v1/internal/homes/{home_id}/weekly-summary` | Sender và weekly job gọi Core. `X-Service-Key`. 404 khi cảnh báo mất, 422 khi tuần sai định dạng | [Core internal](../../../services/core/app/modules/insight/routes/internal.py) |
| RabbitMQ `notification.alerts`, `notification.guest`, `notification.ops` | Consumer chạy khi có cấu hình broker, chờ tăng dần tối đa 30 giây khi lỗi broker | [Worker](../../../services/notification/notification_service/worker.py) · [Consumer bindings](../../../services/notification/notification_service/services/consumers.py) |
| SMTP · Telegram `POST /bot{token}/sendMessage` | SMTP cho email (cấu hình thật bằng `SMTP_*`, xem 06-NV-07), Telegram cho vận hành. Keycloak dùng SMTP riêng trong realm cho email tài khoản, cùng bộ biến `SMTP_*` | [Sender](../../../services/notification/notification_service/services/sender.py) · [Realm](../../../keycloak/realm/wattprint-realm.json) |

<a id="man-hinh"></a>

## Màn hình

**Kiểm kê.** Có **1 page Dashboard** trong module và **0 màn Expo** dành cho thông báo. Alerts và Privacy là các module gọi hoặc hiển thị dữ liệu liên quan.

| Mã | Route | Page hoặc layout và component chính | Hành động, trạng thái, dialog và tab |
|---|---|---|---|
| 06-MH-01 | `/[locale]/dashboard/settings/notifications` | [Page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/notifications/page.tsx) · [SettingsLayout](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/layout.tsx) · [SettingsTabs](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/_components/settings-tabs.tsx) · [NotificationSettings](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/notifications/notification-settings.tsx) | Skeleton khi tải tùy chọn và consent. Hai khối quyền email và loại thư. Bật hoặc tắt quyền email và ba loại thư. Báo khi email bị tắt hoặc lưu lỗi, switch quay lại khi action trả thất bại. Tab dùng `account:view` qua DAL, component không tách nhánh demo. Không có dialog riêng, nút gửi thử hoặc danh sách thư. |

| Màn liên quan | Dữ liệu hoặc điều hướng |
|---|---|
| [Alerts](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/alerts/page.tsx) · [AutoAlerts](../../../../wattprint-nextjs/apps/dashboard/features/insight/components/auto-alerts.tsx) | Đọc và cập nhật hai lựa chọn bất thường và bậc. Có link sang Thông báo. Link trong thư cảnh báo đi Alerts. |
| [01-MH-03 Privacy](../01-tai-khoan-xac-thuc/README.md#man-hinh) · [SentOutside](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/privacy/_components/sent-outside.tsx) | Dẫn sang tab Thông báo để đổi consent email. Log nhận dữ liệu qua Account, export gồm tùy chọn và log. |

## Expo

| Mã | Tình trạng |
|---|---|
| 06-MH-01 · 06-NV-01, 02 | Chưa có tab thông báo, quyền gửi email, hoặc ba tùy chọn thư. `preferences-store` của Expo chỉ lưu giao diện. |
| 06-NV-03, 04, 06, 07, 08 | Worker và kênh email hoặc Telegram chạy phía server. Chưa có màn native nhận deep link nghiệp vụ, log gửi ra ngoài hoặc thao tác xóa dữ liệu. |
| 06-NV-05, 09 | Chưa có thư thử, lịch sử thông báo hoặc push. Không thấy caller router Notification hay mock cho các luồng này trong Expo. |

[Expo settings](../../../../wattprint-expo/src/screens/settings/index.tsx) · [Expo preferences store](../../../../wattprint-expo/src/stores/preferences-store.ts) · [Expo routes](../../../../wattprint-expo/src/app)

## Điểm lệch và giới hạn kiểm chứng

| Phát hiện | Bằng chứng |
|---|---|
| API liệt kê và gửi email thử đã có nhưng Web và Expo chưa gọi. Alerts là màn nghiệp vụ cảnh báo của Core. | [Notification router](../../../services/notification/notification_service/routes/notification.py) · [Notifications web](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/notifications/notification-settings.tsx) · [Alerts page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/alerts/page.tsx) |
| Worker ghi log trước khi SMTP hoặc Telegram trả kết quả. Một lần gửi lỗi hoặc thử lại vẫn có thể tạo thêm dòng log. `SENT` trên bản ghi nhà nghĩa là đã có người hợp lệ để xếp bản ghi con. | [Sender](../../../services/notification/notification_service/services/sender.py) |
| Worker kiểm lại consent và nhà lúc gửi cảnh báo, nhưng nội dung theo mức chi tiết và lựa chọn loại thư lấy từ lúc tách bản ghi. Đổi mức hoặc tùy chọn giữa hai lúc có thể để thư đang chờ dùng nội dung cũ. | [Fan-out và delivery](../../../services/notification/notification_service/services/sender.py) |
| Dọn người dùng xóa ba bảng theo `user_id`. Cache trả lời thư thử nằm ở `tb_idempotency`, không nằm trong ba bảng đó. | [forget_user](../../../services/notification/notification_service/services/consumers.py#L19) · [send_test](../../../services/notification/notification_service/services/notification.py#L26) |
| Kiểm kê đọc source. Cấu hình SMTP đã có trong compose và tài liệu triển khai. Chưa chạy gửi thật qua SMTP và Telegram, broker hoặc lịch thứ Hai với dữ liệu thật, dẫn link từ mail và xử lý trên thiết bị Expo. | [Worker](../../../services/notification/notification_service/worker.py) · [Sender](../../../services/notification/notification_service/services/sender.py) |

## Sơ đồ

- [Từ cảnh báo đến hộp thư](diagrams/gui-thu-canh-bao.html) đặt hai lần kiểm điều kiện quanh bước xếp thư theo người nhận. [Consumer](../../../services/notification/notification_service/services/consumers.py) · [Sender](../../../services/notification/notification_service/services/sender.py)
