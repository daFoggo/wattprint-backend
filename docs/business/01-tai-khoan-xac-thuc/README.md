# 01. Tài khoản, xác thực và quyền riêng tư

Keycloak quản lý danh tính và phiên đăng nhập. Account liên kết danh tính Keycloak với hồ sơ WattPrint. Account cũng quản lý nhà demo, quyền gửi dữ liệu và việc xóa tài khoản. Dashboard giữ phiên web và xuất dữ liệu cá nhân. Actor gồm khách, người đăng nhập, khách demo, chủ nhà, thành viên, quản trị viên, vận hành, gateway và các service nội bộ. [Realm](../../../keycloak/realm/wattprint-realm.json) · [Account router](../../../services/account/account_service/routes/__init__.py) · [Web auth](../../../../wattprint-nextjs/apps/dashboard/features/auth/actions.ts)

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc | API | Màn |
|---|---|---|---|---|---|
| 01-NV-01 | Đăng nhập, giữ và kết thúc phiên | Khách, người đăng nhập | Web đăng nhập bằng mã ủy quyền với PKCE S256. Keycloak khóa tạm tài khoản đăng nhập sai nhiều lần. Dashboard gửi CSP `frame-ancestors 'none'`, và robots.ts của nó chặn mọi crawler. Chi tiết ở [mục phiên đăng nhập](#phien). [CSP](../../../../wattprint-nextjs/apps/dashboard/next.config.ts) · [Robots](../../../../wattprint-nextjs/apps/dashboard/app/robots.ts) | OIDC auth, token, logout · `GET /auth/callback` · `GET /auth/expired` | 01-MH-01, 01-MH-04 |
| 01-NV-02 | Đăng ký, xác minh email và đặt lại mật khẩu | Khách | Email là tên đăng nhập, không được trùng và phải xác minh. Mật khẩu có ít nhất 12 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt. Mật khẩu phải khác tên đăng nhập. Email tài khoản có bản tiếng Việt. Realm cấu hình tin email từ Google và buộc xác thực lại khi liên kết tài khoản có sẵn. [Realm](../../../keycloak/realm/wattprint-realm.json) · [Register](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/pages/Register.tsx) · [Email](../../../../wattprint-nextjs/apps/keycloak-theme/src/email/messages/messages_vi.properties) | Keycloak login actions và email action token | 01-MH-04, 05, 06 |
| 01-NV-03 | Tạo và đọc hồ sơ, phân quyền | Người đăng nhập, quản trị viên, gateway | Account tìm hoặc tạo hồ sơ theo `sub` (chỉ sao chép tên từ token lúc tạo mới; đổi tên sau đó qua `PATCH /api/v1/users/me`). Hồ sơ được mời trước chỉ được nhận khi email đã xác minh. Token lỗi trả `401`, tài khoản bất hoạt trả `403`. Danh sách người dùng cần realm role `admin`, mặc định 100 dòng, xếp theo ngày tạo. [Provision](../../../services/account/account_service/services/user.py) · [Phân quyền](../../../services/account/account_service/dependencies.py) | `GET /api/v1/users/me` · `GET /api/v1/users` · `/api/v1/internal/authz/{rest:path}` | 01-MH-02. Danh sách người dùng là API quản trị, không có UI |
| 01-NV-04 | Xem nhà demo | Khách, người đăng nhập chưa ở nhà thật | Danh mục công khai chỉ gồm nhà đã seed. Người đăng nhập xem hoặc đổi nhà demo với vai trò `viewer`, chỉ đọc. Key lạ trả `404`. Thành viên nhà thật nhận `409 demo_not_for_members`. [Demo service](../../../services/account/account_service/services/demo.py) · [NoHome](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/_components/no-home.tsx) · [SessionDemo](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/_components/session-demo.tsx) | `GET /api/v1/demo/homes` · `POST /api/v1/demo/homes/{key}/view` | 01-MH-01, bộ chọn trong Dashboard |
| 01-NV-05 | Tạo và dọn khách demo | Khách, máy chủ Dashboard, tiến trình dọn | Máy chủ Dashboard gửi khóa riêng và địa chỉ của khách. Khách hết hạn sau 24 giờ. Account giới hạn số lượt tạo và số khách đang tồn tại. Chi tiết ở [mục khách demo](#khach-demo). | `POST /api/v1/demo/homes/{key}/guest` · Keycloak Admin và token | 01-MH-01 |
| 01-NV-06 | Quản lý danh tính, bảo mật và hiển thị | Người đăng nhập, khách demo | Web và Android gọi `account` để sửa tên, quản lý phiên, đổi email hoặc mật khẩu, hủy liên kết Google, tắt xác thực hai lớp và yêu cầu đặt lại mật khẩu. Thao tác nhạy cảm yêu cầu mã email 6 chữ số hoặc lần đăng nhập trong vòng 300 giây. Tài khoản bật xác thực hai lớp xác minh lại qua trình duyệt. Chỉ bật 2FA (`CONFIGURE_TOTP`) và liên kết Google (`idp_link:google`) mở trình duyệt Keycloak. Khách demo nhận `403 guest_account` trên các route này và chỉ đổi được giao diện, ngôn ngữ và đăng xuất. [Account router](../../../services/account/account_service/routes/account.py) · [Account page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/account/page.tsx) | `/api/v1/users/me/{account,sessions*,step-up*,password,email*,identities/google,totp}` · `PATCH /api/v1/users/me` · `POST /api/v1/users/password-reset` · OIDC `kc_action` (`CONFIGURE_TOTP`, `idp_link:google`) | 01-MH-02 |
| 01-NV-07 | Đồng ý chia sẻ và xem dữ liệu gửi ra ngoài | Người đăng nhập, chủ nhà | Mọi đồng ý mặc định tắt. Một đồng ý `wappi` bao cả chat và giọng nói. Người dùng xem được nhật ký gửi ra ngoài 30 ngày. Chi tiết ở [mục đồng ý](#dong-y). | `GET /api/v1/users/me/consents` · `PUT /api/v1/users/me/consents/{purpose}` · `GET /api/v1/users/me/outbound` · `PATCH /api/v1/homes/current` | 01-MH-03, [06-MH-01](../06-thong-bao/README.md#man-hinh) |
| 01-NV-08 | Xem hạn giữ và xóa lịch sử nhà | Người có nhà, chủ nhà | Quy tắc hạn giữ và xóa lịch sử ở [02-NV-08](../02-ho-gia-dinh/README.md#xoa-lich-su). [EraseHistory](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/erase-history.tsx) · [Action](../../../../wattprint-nextjs/apps/dashboard/features/privacy/actions.ts) · [Home router](../../../services/core/app/modules/home/routes/home.py) | `GET /api/v1/homes/current/privacy` · `DELETE /api/v1/homes/current/history?before=YYYY-MM-DD` | 01-MH-03 |
| 01-NV-09 | Tải dữ liệu của mình | Người đăng nhập | Tệp wattprint-my-data.json gồm hồ sơ, tùy chọn, đồng ý, nhật ký gửi ra ngoài, nhà, hạn giữ và thành viên. Khách demo không có danh sách thành viên. Chưa có nhà thì các phần của nhà là `null`. Thiếu một nguồn nhật ký thì lần xuất thất bại, để tệp không thiếu âm thầm. Route đòi quyền `account:view` và đặt `Cache-Control: no-store`. [Route](../../../../wattprint-nextjs/apps/dashboard/app/dashboard/settings/privacy/export/route.ts) · [Dữ liệu xuất](../../../../wattprint-nextjs/apps/dashboard/features/privacy/server.ts#L99) · [Schema](../../../../wattprint-nextjs/apps/dashboard/features/privacy/schemas.ts#L68) | `GET /dashboard/settings/privacy/export` | 01-MH-03 |
| 01-NV-10 | Xóa tài khoản | Người đăng nhập, các service | Yêu cầu xác minh bước hai (`X-Step-Up` mục đích `delete` hoặc `auth_time <= 300s`); khách demo bị từ chối `403 guest_account`. Chủ nhà còn thành viên bị từ chối `409`. Chủ nhà duy nhất xóa cả nhà và số đo. Account xóa lần lượt qua từng service theo một saga. Chi tiết ở [mục xóa tài khoản](#xoa-tai-khoan). | `DELETE /api/v1/users/me` · ba API erase nội bộ · Keycloak Admin | 01-MH-02 |
| 01-NV-11 | Cung cấp ngữ cảnh cho service | Gateway, Notification, Core, Copilot | Gateway hỏi Account trước mỗi request cần xác thực. Account trả danh tính, nhà, vai trò, mức chi tiết, đồng ý và realm role qua header `x-*`. Chi tiết ở [mục ngữ cảnh](#ngu-canh). | `/api/v1/internal/authz/{rest:path}` · `GET /api/v1/internal/users/{user_id}/recipient` · [02-NV-09](../02-ho-gia-dinh/README.md) | Không có UI |
| 01-NV-12 | Giữ phiên khách cho client công khai không giữ secret | Khách, Account, Keycloak | Client công khai không giữ secret không gửi được khóa máy chủ, nên route tạo khách của nó là công khai. Địa chỉ khách do gateway cấp. Khách của client này có trần riêng 100. Làm mới và đăng xuất nhận form `refresh_token` của khách đang hoạt động. Token sai trả `400 invalid_grant`, Keycloak lỗi trả `503`. [Route](../../../services/account/account_service/routes/demo.py) · [Demo service](../../../services/account/account_service/services/demo.py) | `POST /api/v1/demo/homes/{key}/guest/mobile` · `POST /api/v1/demo/guest/refresh` · `POST /api/v1/demo/guest/logout` | Không có UI web |
| 01-NV-13 | Dọn dữ liệu theo thời hạn lưu giữ | Vận hành, các worker | Database tự bỏ số đo quá 400 ngày. Vận hành có script chuyển sang hạn giữ phân tầng. Các worker dọn nhật ký và dữ liệu tạm. Chi tiết ở [mục lưu giữ](#luu-giu). | Không có API riêng. Hạn giữ hiện qua `GET /api/v1/homes/current/privacy` | 01-MH-03 xem hạn giữ |
| 01-NV-14 | Gateway xác thực và lọc request | Gateway Envoy, mọi client | Envoy kiểm JWT của Keycloak trước khi chuyển request, trừ các route công khai. Envoy không cho client giả header danh tính `x-*`. Cả gateway nhận tối đa 2.000 request mỗi giây. Chi tiết ở [mục gateway](#gateway). | Mọi route qua gateway | Không có UI |

<a id="phien"></a>

### 01-NV-01. Phiên đăng nhập

- Nút Google đi thẳng sang Google. Nút email mở form của Keycloak.
- Callback kiểm `state`, đổi mã lấy token, xác minh token rồi ghi cookie. Lỗi ở bước này quay về trang đăng nhập với `error=oauth`.
- Access token sống 15 phút. Refresh token chỉ dùng một lần.
- Phiên Keycloak hết hạn sau 30 ngày không hoạt động, tối đa 90 ngày.
- Web proxy làm mới token khi còn 60 giây trở xuống. Nhiều request cùng lúc dùng chung một lần làm mới.
- Chỉ khi Keycloak trả `invalid_grant` thì web proxy mới xóa phiên. Mất mạng hoặc lỗi máy chủ giữ nguyên cookie.
- Route `/auth/expired` dọn phiên rồi chuyển về đăng nhập. Request từ trang khác chỉ được chuyển hướng, phiên được giữ.
- Sau 10 lần đăng nhập sai, Keycloak khóa tạm tài khoản. Thời gian chờ tăng từng 60 giây, tối đa 900 giây.

[Web provider](../../../../wattprint-nextjs/packages/auth/src/keycloak/server.ts) · [Web proxy](../../../../wattprint-nextjs/packages/auth/src/keycloak/proxy.ts) · [Làm mới token](../../../../wattprint-nextjs/packages/auth/src/keycloak/oidc.ts) · [Realm](../../../keycloak/realm/wattprint-realm.json)

<a id="khach-demo"></a>

### 01-NV-05. Khách demo

| Điều kiện | Kết quả |
|---|---|
| Khóa của máy chủ Dashboard sai | `403 demo_forbidden` |
| Key nhà demo lạ | `404 demo_home_not_found` |
| Quá 20 lượt mỗi phút toàn hệ thống, hoặc 5 lượt mỗi phút mỗi địa chỉ | `429 demo_rate_limited`, `Retry-After: 60` |
| Đã có 500 khách đang tạo hoặc đang hoạt động | `503 demo_full` |
| Keycloak không trả lời | `503 demo_unavailable` |

Account ghi dấu khách trước khi gọi Keycloak, để lần tạo dở vẫn được dọn. Bộ đếm lượt tạo nằm trong từng tiến trình Account. Tiến trình dọn chuyển khách quá hạn sang trạng thái chờ xóa và phát `account.guest.expired`. Sau đó nó xóa danh tính Keycloak và bản ghi. [Demo service](../../../services/account/account_service/services/demo.py) · [Dashboard demo](../../../../wattprint-nextjs/apps/dashboard/features/auth/server.ts)

<a id="dong-y"></a>

### 01-NV-07. Đồng ý và nhật ký gửi ra ngoài

- API nhận ba mục đích `wappi`, `voice` và `email`.
- Mỗi lần bật hoặc rút ghi một bản mới. Lịch sử được giữ lại.
- Đồng ý theo phiên bản chữ cũ được tính là tắt. Phiên bản hiện hành là `2026-12-02`.
- Web có một công tắc `wappi` cho cả chat và giọng nói. Copilot đòi `wappi` cho chat và giọng nói, thiếu thì trả `403 consent_required`.
- Mục đích `voice` còn dùng làm nhãn trong nhật ký gửi ra ngoài.
- Bật Wappi mở hộp xác nhận, rút đồng ý được lưu ngay. Hộp này cũng tự mở khi mở panel Wappi mà chưa đồng ý.
- Quyền nhận email được bật ở tab Thông báo.
- Biến `CONSENT_ENFORCED` quyết định service có chặn hay không. Settings mặc định `False`, Docker Compose mặc định bật. [Settings](../../../services/account/account_service/settings.py) · [Compose](../../../docker-compose.yml)
- Chủ nhà chọn mức số liệu gửi Wappi theo giờ hoặc theo ngày. Thành viên mức `daily` luôn dùng mức ngày.
- Account gom nhật ký 30 ngày từ Core, Copilot và Notification. Account bỏ dòng trùng và xếp mới nhất trước.
- Khi một nguồn không trả lời, response có header `X-Missing-Services`.

[Consent](../../../services/account/account_service/services/consent.py) · [Mục đích và phiên bản](../../../libs/wattprint_common/wattprint_common/outbound.py) · [Cổng Copilot](../../../services/copilot/copilot_service/routes/copilot.py) · [Outbound](../../../services/account/account_service/routes/user.py#L48) · [SentOutside](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/privacy/_components/sent-outside.tsx)

<a id="xoa-tai-khoan"></a>

### 01-NV-10. Xóa tài khoản

- Account kiểm lần lượt: đang có saga mở thì trả `409 account_deleting`.
- Kế tiếp, tài khoản bất hoạt trả `403 inactive_user`.
- Sau đó, thiếu secret quản trị Keycloak thì trả `503 account_delete_unavailable`.
- Account khóa tài khoản và ghi saga. Saga gọi Core, Copilot, Notification, Keycloak rồi xóa hồ sơ cục bộ.
- Lệnh xóa trả `204` khi xong. Sau tối đa 8 giây còn dở thì trả `202` kèm `saga_id`.
- Core trả mã từ 300 đến 499 ở bước đầu thì Account mở lại tài khoản. Nếu phát hiện trong lúc chờ, lệnh xóa trả `503`.
- Các lỗi khác được thử lại. Lỗi Keycloak chờ 1, 5, 15 rồi 60 phút.
- Tiến trình nền quét mỗi 60 giây và chạy tiếp saga đứng yên quá 120 giây.
- Mỗi bước chạy lại được. Lệnh erase mang khóa idempotency theo saga và service.
- Trong lúc chủ nhà duy nhất đang bị xóa, mã mời của nhà trả `409 home_closing`. Mã dùng lại được nếu saga được hoàn tác.
- Web đăng xuất cả khi nhận `202`, vì saga chạy tiếp ở nền.

[User router](../../../services/account/account_service/routes/user.py#L80) · [Saga](../../../services/account/account_service/services/account.py) · [Model](../../../services/account/account_service/models/model_deletion_saga.py) · [Web delete](../../../../wattprint-nextjs/apps/dashboard/features/auth/actions.ts#L124)

<a id="ngu-canh"></a>

### 01-NV-11. Ngữ cảnh cho service

- Route authz đòi khóa dịch vụ. Token phải là loại Bearer và thuộc client được phép.
- Account trả `409 account_deleting` cho tài khoản đang xóa, `403` cho tài khoản bất hoạt khác.
- Với đường dẫn `/api/v1/copilot`, mức chi tiết là mức AI hiệu lực. Account chờ Core tối đa 1 giây, quá hạn thì dùng `daily`.
- Route recipient trả email, trạng thái hoạt động và đồng ý nhận email hiện tại.

[Internal router](../../../services/account/account_service/routes/internal.py) · [Envoy](../../../envoy/envoy.yaml) · [Notification clients](../../../services/notification/notification_service/services/clients.py)

<a id="luu-giu"></a>

### 01-NV-13. Thời hạn lưu giữ

| Cơ chế | Chạy khi nào | Dữ liệu bị xóa | Nguồn |
|---|---|---|---|
| Retention policy mặc định của TimescaleDB | Database tự chạy | Số đo gốc, ước lượng thiết bị và dữ liệu gộp phút quá 400 ngày | [Migration](../../../services/core/alembic/versions/public/20261101_f3a9c1e5b7d2_compress_1m_aggregates.py) |
| Script hạn giữ phân tầng | Vận hành chạy tay. Mặc định chỉ xem trước, `--apply` mới đổi policy | Dữ liệu gốc 30 ngày, gộp phút 90 ngày, gộp giờ 400 ngày, gộp ngày 800 ngày, chu kỳ thiết bị 90 ngày. `--revert` trả lại policy cũ, không lấy lại dòng đã xóa | [apply_retention](../../../services/core/scripts/apply_retention.py) |
| Job `cleanup` của insight worker | Mỗi ngày, chỉ khi `RETENTION_TIERS=true`. Mặc định tắt | Số liệu kỳ vọng theo giờ và cảnh báo quá 400 ngày. Lượt suy luận và lô nạp quá 90 ngày, giữ lượt thành công mới nhất của mỗi nhà | [jobs.py](../../../services/core/app/modules/insight/services/jobs.py) |
| Job `upkeep` của insight worker | Mỗi giờ | Token phạm vi hết hạn. Watch đã kết thúc quá 90 ngày. Nhật ký gửi ra ngoài của Core quá 90 ngày | [jobs.py](../../../services/core/app/modules/insight/services/jobs.py) · [Watch](../../../services/core/app/modules/insight/services/watches.py) |
| Upkeep của Copilot | Khi service khởi động, rồi mỗi ngày | Âm thanh trả lời quá 30 ngày. Nhật ký gửi ra ngoài của Copilot quá 90 ngày. Bản ghi gọi công cụ quá 30 ngày khi `RETENTION_TIERS=true` | [upkeep.py](../../../services/copilot/copilot_service/services/upkeep.py) · [voice.py](../../../services/copilot/copilot_service/services/voice.py) |
| Sender của Notification | Mỗi ngày | Nhật ký gửi ra ngoài của Notification quá 90 ngày | [sender.py](../../../services/notification/notification_service/services/sender.py) |
| Xóa tài khoản và consumer khách demo của Copilot | Khi tài khoản bị xóa hoặc khách demo hết hạn | Nhật ký gửi ra ngoài của Copilot theo người | [Erase](../../../services/copilot/copilot_service/routes/internal.py) · [Consumers](../../../services/copilot/copilot_service/consumers.py) |
| Outbox relay | Mỗi giờ | Sự kiện đã phát quá 7 ngày | [events.py](../../../libs/wattprint_common/wattprint_common/events.py) |
| Sự kiện của Keycloak | Keycloak tự chạy | Sự kiện đăng nhập quá 7 ngày | [Realm](../../../keycloak/realm/wattprint-realm.json) |

<a id="gateway"></a>

### 01-NV-14. Gateway xác thực và lọc request

- Envoy kiểm chữ ký, `issuer` và `audience` của token. Token chỉ được đọc từ header `Authorization` dạng Bearer.
- Sau bước JWT, Envoy hỏi Account theo [01-NV-11](#ngu-canh). Account không trả lời thì request bị từ chối `503`.
- Route công khai bỏ qua cả hai bước kiểm:

| Method | Route công khai |
|---|---|
| Mọi method | `/api/v1/health` |
| `GET` | `/api/v1/homes/provinces`, `/api/v1/demo/homes` |
| `POST` | `/api/v1/demo/homes/{key}/guest`, `/api/v1/demo/homes/{key}/guest/mobile` |
| `POST` | `/api/v1/demo/guest/refresh`, `/api/v1/demo/guest/logout`, `/api/v1/users/password-reset` |
| `OPTIONS` | Mọi đường dẫn, cho CORS preflight |

- `/docs`, `/redoc`, `/openapi.json` và mọi đường dẫn `/api/v1/internal` trả `404`.
- Trên route công khai được chuyển tiếp, Envoy xóa `x-account-id`, `x-home-*`, `x-consents`, `x-user-roles` và `x-jwt-payload` do client gửi.
- Trên route cần token, header do Account trả về ghi đè giá trị của client.
- Envoy luôn ghi đè `x-gateway-key` và `x-client-ip`.
- Trần 2.000 request mỗi giây tính chung cho cả gateway, không theo người dùng. Vượt trần trả `429 gateway_busy`.
- Token thiếu hoặc sai trả `401 invalid_credentials`.

[Envoy](../../../envoy/envoy.yaml) · [Authz](../../../services/account/account_service/routes/internal.py)

## Tiến trình nền và consumer

| Tên | Việc làm | Nguồn |
|---|---|---|
| Sweeper của Account | Mỗi 60 giây chạy tiếp saga xóa dở và dọn khách demo | [Saga](../../../services/account/account_service/services/account.py) |
| Outbox relay của Account | Phát sự kiện thành viên và `account.guest.expired` lên RabbitMQ | [Account main](../../../services/account/account_service/main.py) |
| `core.energy.guest` | Xóa dữ liệu theo người của khách hết hạn | [Core consumers](../../../services/core/app/consumers.py) |
| `core.copilot.guest` | Xóa hội thoại và nhật ký của khách hết hạn | [Copilot consumers](../../../services/copilot/copilot_service/consumers.py) |
| `notification.guest` | Xóa tùy chọn, thư và nhật ký của khách hết hạn | [Notification consumers](../../../services/notification/notification_service/services/consumers.py) |

Consumer của sự kiện thành viên thuộc [02. Hộ gia đình](../02-ho-gia-dinh/README.md).

## API do module sở hữu

Bảng liệt kê 15 decorator FastAPI của Account và 3 route handler của Dashboard. Route authz nhận 7 method trong cùng một decorator. Các route thành viên và tra cứu hộ của Account nằm ở [02. Hộ gia đình](../02-ho-gia-dinh/README.md). Tiền tố `/api/v1` được gắn ở [Account main](../../../services/account/account_service/main.py), định tuyến ở [Envoy](../../../envoy/envoy.yaml).

| Method và đường dẫn | Handler | Quyền | Màn hoặc bên gọi |
|---|---|---|---|
| `GET /api/v1/users/me` | [user.py](../../../services/account/account_service/routes/user.py#L19) | Tài khoản hoạt động | Route tải dữ liệu |
| `GET /api/v1/users/me/account` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật (không phải khách demo) | Tab Tài khoản (trạng thái mật khẩu, 2FA, Google) |
| `PATCH /api/v1/users/me` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật | Đổi tên hiển thị |
| `GET /api/v1/users/me/sessions` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật | Danh sách phiên đăng nhập |
| `DELETE /api/v1/users/me/sessions/{session_id}` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật, đúng chủ phiên | Kết thúc một phiên |
| `POST /api/v1/users/me/sessions/sign-out-others` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật | Đăng xuất mọi thiết bị khác |
| `POST /api/v1/users/me/step-up` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật, không bật TOTP | Gửi mã xác minh 6 chữ số |
| `POST /api/v1/users/me/step-up/verify` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật | Đổi mã lấy token step-up |
| `PUT /api/v1/users/me/password` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật + step-up `password` | Đặt hoặc đổi mật khẩu |
| `POST /api/v1/users/me/email` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật + step-up `email` | Gửi mã xác minh đến email mới |
| `POST /api/v1/users/me/email/confirm` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật | Xác nhận đổi email |
| `DELETE /api/v1/users/me/identities/google` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật + step-up `unlink_google` + có mật khẩu | Hủy liên kết Google |
| `DELETE /api/v1/users/me/totp` | [account.py](../../../services/account/account_service/routes/account.py) | Tài khoản thật + step-up `totp_off` | Tắt xác thực hai lớp |
| `POST /api/v1/users/password-reset` | [account.py](../../../services/account/account_service/routes/account.py) | Công khai (giới hạn tần suất) | Trang quên mật khẩu |
| `GET /api/v1/users/me/consents` | [user.py](../../../services/account/account_service/routes/user.py#L28) | Tài khoản hoạt động | Privacy, Thông báo, panel Wappi, tải dữ liệu |
| `PUT /api/v1/users/me/consents/{purpose}` | [user.py](../../../services/account/account_service/routes/user.py#L37) | Tài khoản hoạt động, mục đích hợp lệ | Privacy, Thông báo, hộp đồng ý của Wappi |
| `GET /api/v1/users/me/outbound` | [user.py](../../../services/account/account_service/routes/user.py#L48) | Tài khoản hoạt động | Nhật ký ở Privacy, tải dữ liệu |
| `DELETE /api/v1/users/me` | [user.py](../../../services/account/account_service/routes/user.py#L80) | Chính tài khoản. Saga kiểm trạng thái và quyền nhà | Nút xóa ở tab Tài khoản |
| `GET /api/v1/users` | [user.py](../../../services/account/account_service/routes/user.py#L99) | Realm role `admin` | API quản trị, không có UI |
| `GET /api/v1/demo/homes` | [demo.py](../../../services/account/account_service/routes/demo.py#L19) | Công khai | Trang đăng nhập, NoHome, menu nhà demo |
| `POST /api/v1/demo/homes/{key}/view` | [demo.py](../../../services/account/account_service/routes/demo.py#L24) | Tài khoản hoạt động, không ở nhà thật | NoHome, menu nhà demo |
| `POST /api/v1/demo/homes/{key}/guest` | [demo.py](../../../services/account/account_service/routes/demo.py#L39) | Header `X-Demo-Secret` của máy chủ Dashboard | Trang đăng nhập |
| `POST /api/v1/demo/homes/{key}/guest/mobile` | [demo.py](../../../services/account/account_service/routes/demo.py#L56) | Công khai, giới hạn theo địa chỉ và quota | Client công khai không giữ secret |
| `POST /api/v1/demo/guest/refresh` | [demo.py](../../../services/account/account_service/routes/demo.py#L93) | Refresh token của khách đang hoạt động | Client công khai không giữ secret |
| `POST /api/v1/demo/guest/logout` | [demo.py](../../../services/account/account_service/routes/demo.py#L103) | Refresh token của khách đang hoạt động | Client công khai không giữ secret |
| `GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS /api/v1/internal/authz/{rest:path}` | [internal.py](../../../services/account/account_service/routes/internal.py#L69) | `X-Service-Key` và claim đã kiểm ở gateway | Envoy ext_authz, chặn từ ngoài |
| `GET /api/v1/internal/users/{user_id}/recipient` | [internal.py](../../../services/account/account_service/routes/internal.py#L115) | `X-Service-Key` | Notification, route nội bộ |
| `GET /api/v1/health` | [health.py](../../../services/account/account_service/routes/health.py#L9) | Gọi thẳng service, kiểm DB | Healthcheck. Qua Envoy, đường dẫn này đi Core |
| `GET /auth/callback` | [callback](../../../../wattprint-nextjs/apps/dashboard/app/auth/callback/route.ts) | Cần code, state và cookie PKCE | Trình duyệt trở về từ Keycloak |
| `GET /auth/expired` | [expired](../../../../wattprint-nextjs/apps/dashboard/app/auth/expired/route.ts) | Công khai | Khi backend từ chối token |
| `GET /dashboard/settings/privacy/export` | [export](../../../../wattprint-nextjs/apps/dashboard/app/dashboard/settings/privacy/export/route.ts) | Đã đăng nhập | Nút tải ở Privacy |

### API phụ thuộc

| Method và đường dẫn | Mục đích | Nguồn |
|---|---|---|
| `/realms/wattprint/protocol/openid-connect/auth` và `/token` | Đăng nhập OIDC và làm mới token. Account dùng thêm để lấy token cho khách demo | [Web OIDC](../../../../wattprint-nextjs/packages/auth/src/keycloak/oidc.ts) · [Demo service](../../../services/account/account_service/services/demo.py#L140) |
| `/realms/wattprint/protocol/openid-connect/logout`, `/userinfo`, `/certs` | Đăng xuất, đọc thông tin phiên, tải khóa công khai | [Web OIDC](../../../../wattprint-nextjs/packages/auth/src/keycloak/oidc.ts) · [JWKS](../../../../wattprint-nextjs/packages/auth/src/keycloak/jwks.ts) |
| `/admin/realms/wattprint/users` và `/sessions` | Client quản trị (`wattprint-demo-admin`, `wattprint-account-admin`) quản lý danh tính, mật khẩu, phiên và khách demo | [Demo service](../../../services/account/account_service/services/demo.py#L140) · [Keycloak admin](../../../services/account/account_service/services/keycloak_admin.py) |
| `/realms/wattprint/login-actions/*` | Keycloak sở hữu form đăng ký, đặt lại mật khẩu và link email | [Theme](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/KcPage.tsx) |
| `GET /api/v1/users/me/preferences` · `/api/v1/homes/current` và các route con | Dữ liệu cho Privacy và tệp xuất, theo quyền người gọi | [FE Privacy](../../../../wattprint-nextjs/apps/dashboard/features/privacy/server.ts) · [02](../02-ho-gia-dinh/README.md) · [06](../06-thong-bao/README.md) |
| `GET /api/v1/internal/energy/outbound` ở Core · `GET /api/v1/internal/outbound` ở Copilot và Notification | Account gom nhật ký của người gọi, dùng `X-Service-Key` | [Account outbound](../../../services/account/account_service/routes/user.py#L48) |
| `POST /api/v1/internal/energy/users/{user_id}/erase` ở Core · `POST /api/v1/internal/users/{user_id}/erase` ở Copilot và Notification | Saga xóa tài khoản, dùng `X-Service-Key` và khóa idempotency | [Saga](../../../services/account/account_service/services/account.py#L35) |

<a id="man-hinh"></a>

## Màn hình

Có 3 page Dashboard, 3 page Keycloak được theme ghi đè, trang gốc và trang 404 của zone Dashboard. Tiền tố `[locale]` do [proxy](../../../../wattprint-nextjs/apps/dashboard/proxy.ts) xử lý.

| Mã | Route | Page và component chính | Hành động và trạng thái |
|---|---|---|---|
| 01-MH-01 | `/[locale]/sign-in` | [Page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(auth)/sign-in/page.tsx) · [Layout](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(auth)/layout.tsx) · [AuthFrame](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(auth)/_components/auth-frame.tsx) · [DemoHomesDialog](../../../../wattprint-nextjs/apps/dashboard/features/auth/components/demo-homes-dialog.tsx) | Đăng nhập Google hoặc email, đổi giao diện và ngôn ngữ, mở điều khoản. Báo lỗi khi callback lỗi. Nút xem demo ẩn khi không có nhà demo. Chọn nhà qua dialog hoặc sheet. |
| 01-MH-02 | `/[locale]/dashboard/settings/account` | [Page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/account/page.tsx) · [DeleteAccountRow](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/account/delete-account-row.tsx) | Hồ sơ, bảo mật, hiển thị và vùng xóa. Có skeleton và thông báo kết quả sau thao tác Keycloak. Xác nhận xóa liệt kê phần sẽ mất. Còn thành viên thì dẫn sang trang quản lý thành viên. |
| 01-MH-03 | `/[locale]/dashboard/settings/privacy` | [Page](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/privacy/page.tsx) · [SentOutside](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/privacy/_components/sent-outside.tsx) · [Kept](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/kept.tsx) · [DeleteData](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/privacy/_components/delete-data.tsx) · [HowAi](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/how-ai.tsx) · [EraseHistory](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/erase-history.tsx) · [DeleteRow](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/delete-row.tsx) | Công tắc Wappi, mức số liệu và nhật ký gửi ra ngoài. Chủ nhà đổi mức số liệu cho Wappi. Bảng hạn giữ, tải dữ liệu và xóa lịch sử nhà trước ngày chọn hoặc toàn bộ. Xóa cần xác nhận bằng dialog hoặc sheet, rồi báo kết quả hoặc lỗi. Không có quyền xóa thì hiện lời giải thích. Nút xóa mọi hội thoại thuộc [07](../07-tro-ly-copilot/README.md). Chưa có nhà thì ẩn bảng hạn giữ và khối xóa. |
| 01-MH-04 | Keycloak login.ftl | [Login](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/pages/Login.tsx) | Email, mật khẩu, Google, đổi ngôn ngữ, mở đăng ký và quên mật khẩu. Hiện lỗi do Keycloak trả. |
| 01-MH-05 | Keycloak register.ftl | [Register](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/pages/Register.tsx) | Tên, họ, email và mật khẩu. Danh sách điều kiện mật khẩu tự đánh dấu khi gõ. Nếu realm thêm captcha, điều khoản hoặc trường hồ sơ thì dùng form mặc định. |
| 01-MH-06 | Keycloak login-reset-password.ftl | [LoginResetPassword](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/pages/LoginResetPassword.tsx) | Nhập email để nhận link đặt lại. Hiện lỗi và quay về đăng nhập. |
| 01-MH-09 | `/`, `/en` của zone Dashboard | [HomePage](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/page.tsx) · [Proxy](../../../../wattprint-nextjs/apps/dashboard/proxy.ts) | Chuyển tới Dashboard theo locale. Khách chưa có phiên bị đưa về đăng nhập. |
| 01-MH-10 | Catch-all của zone Dashboard | [Catch-all](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%5B...rest%5D/page.tsx) · [404](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/not-found.tsx) | Trang 404 có liên kết về landing. |

| Thành phần dùng chung | Phạm vi |
|---|---|
| [Layout gốc](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/layout.tsx) | Cấp locale, bản dịch, font, theme và toast cho Dashboard. |
| [SettingsTabs](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/(pages)/dashboard/settings/_components/settings-tabs.tsx) · [ResponsiveDialog](../../../../wattprint-nextjs/apps/dashboard/components/shared/responsive-dialog.tsx) | Mỗi tab cài đặt là một route. Panel là dialog trên màn rộng, sheet trên màn hẹp. |
| [DemoHomePicker](../../../../wattprint-nextjs/apps/dashboard/features/auth/components/demo-home-picker.tsx) · [DemoHomeMenu](../../../../wattprint-nextjs/apps/dashboard/features/auth/components/demo-home-menu.tsx) · [NoHome](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/(dashboard)/_components/no-home.tsx) | Bộ chọn nhà demo ở trang đăng nhập, khi chưa có nhà và trên sidebar. |
| [KcPage](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/KcPage.tsx) · [Template](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/Template.tsx) · [Frame](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/components/frame.tsx) · [Google](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/components/social-providers.tsx) · [Đổi ngôn ngữ](../../../../wattprint-nextjs/apps/keycloak-theme/src/login/components/locale-switch.tsx) | Các bước Keycloak còn lại dùng trang mặc định trong khung WattPrint. |

## Sơ đồ

- [Đăng nhập web bằng Keycloak](diagrams/dang-nhap-web.html) đi từ lần bấm nút đến khi có cookie phiên. [Auth action](../../../../wattprint-nextjs/apps/dashboard/features/auth/actions.ts) · [Callback](../../../../wattprint-nextjs/apps/dashboard/app/auth/callback/route.ts)
- [Xóa tài khoản theo từng bước](diagrams/xoa-tai-khoan.html) chỉ ra bước Core còn từ chối được và thứ tự xóa sau đó. [Saga](../../../services/account/account_service/services/account.py)
