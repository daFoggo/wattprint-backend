# 02 · Hộ gia đình

Account quản lý thành viên và lời mời. Core giữ hồ sơ nhà, vị trí và lịch sử điện. Chủ nhà chỉnh hồ sơ, cấp mã và quản lý quyền. Thành viên đọc dữ liệu theo quyền được cấp. Khách demo có vai trò `viewer`. Dashboard lấy định danh và quyền từ phiên đăng nhập. Core nhận quyền qua Envoy, còn các route thành viên đọc membership từ Account. [Account](../../../services/account/account_service/dependencies.py) · [Core](../../../services/core/app/modules/home/dependencies.py) · [Envoy](../../../envoy/envoy.yaml)

## Nghiệp vụ

| Mã | Nghiệp vụ và người thực hiện | Quy tắc | API | Màn |
| --- | --- | --- | --- | --- |
| 02-NV-01 | Xem hộ đang dùng · owner, member, viewer | Mỗi tài khoản có tối đa một nhà. Core trả hồ sơ, vai trò, mức dữ liệu và mức AI hiệu lực. Thiếu nhà trả `404 home_not_found`. `daily` giới hạn mức AI xuống ngày. [Membership][member-model] · [Hồ sơ][home-service] | `GET /homes/current` | 02-MH-01, 02-MH-02 và các trang dashboard |
| 02-NV-02 | Cập nhật hồ sơ · owner | PATCH giữ trường vắng, `null` xóa trường tùy chọn, riêng tên và ngày chốt giữ nguyên. Tên 1–255 ký tự, loại apartment/house/other, diện tích >0 đến 10.000 m² với tối đa 2 số lẻ, 1–30 người, ngày chốt 1–28, mã tỉnh tối đa 16 ký tự và phải tồn tại. Đổi ngày chốt làm mới bộ nhớ đệm dự báo thiết bị. `ai_detail` nhận daily/hourly hoặc null để theo mặc định. Viewer bị từ chối, member thiếu quyền owner. [Schema][home-schema] · [Hồ sơ][home-service] | `PATCH /homes/current`, `GET /homes/provinces` | 02-MH-01 |
| 02-NV-03 | Tạo mã mời · owner | Nhà demo bị chặn. Mã 10 ký tự tránh ký tự dễ nhầm, dùng một lần, hết hạn sau 7 ngày. Account chỉ lưu hash và trả mã rõ khi tạo. [Dịch vụ thành viên][members-service] · [Model lời mời](../../../services/account/account_service/models/model_home_invite.py) | `POST /homes/current/invites` | 02-MH-01 |
| 02-NV-04 | Gia nhập bằng mã · tài khoản đăng nhập | Body chỉ nhận `code` dài 1–32, chuẩn hóa trim và chữ hoa khi băm. Tối đa 10 lần trong 15 phút mỗi tài khoản mỗi tiến trình, vượt ngưỡng trả `429` với `Retry-After`. Guest bị chặn. Mã sai, hết hạn hoặc đã dùng trả `404`. Nhà đang đóng hoặc đã có nhà trả `409`, mã vẫn dùng được nếu giao dịch bị rollback do đã có nhà. Viewer có thể được thay membership, quyền ban đầu là member/daily. Sau commit, Account đọc hồ sơ Core. [Schema](../../../services/account/account_service/schemas/schema_home.py) · [Dịch vụ thành viên][members-service] · [Hồ sơ Account][account-home-service] | `POST /homes/invites/accept`, `GET /internal/homes/{home_id}` | 02-MH-01 và `NoHome` |
| 02-NV-05 | Xem thành viên · owner, member | Chủ nhà trước, sau đó theo thời điểm gia nhập. Loại viewer. Email chỉ trả owner. Viewer gọi trực tiếp nhận `403 home_read_only`. [Dịch vụ thành viên][members-service] | `GET /homes/current/members` | 02-MH-01 |
| 02-NV-06 | Chỉnh quyền hoặc gỡ thành viên · owner | Chỉ tác động người có vai trò member trong cùng nhà. `full` hoặc `daily` qua PATCH, không hợp lệ trả 422. Hạ từ full xuống daily phát `account.member.changed` để Core xóa watch chi tiết và Copilot xóa hội thoại của người đó. Gỡ phát `account.member.removed` để dọn dữ liệu theo thành viên. [Dịch vụ thành viên][members-service] · [Core consumer](../../../services/core/app/consumers.py) · [Copilot consumer](../../../services/copilot/copilot_service/consumers.py) | `PATCH/DELETE /homes/current/members/{user_id}` | 02-MH-01 |
| 02-NV-07 | Rời nhà · member | Owner và viewer nhận `403`. Member mất membership, phát cùng sự kiện như khi bị gỡ. [Dịch vụ thành viên][members-service] | `DELETE /homes/current/membership` | 02-MH-01 |
| 02-NV-08 | Xem lưu giữ, xóa lịch sử điện · thành viên đọc, owner thực hiện | Trả mức raw/1m/1h/1d, ngày cũ nhất, thời hạn giữ và mốc đã xóa. Chỉ owner ngoài demo được xóa. `before` là 00:00 UTC+7, chặn ở hiện tại. Bỏ `before` thì xóa đến hiện tại. Tính lại hóa đơn, làm mất hiệu lực bộ nhớ đệm dự báo và lưu mốc cho bản sao Text2SQL. [Schema][home-schema] · [Dịch vụ hồ sơ][home-service] | `GET /homes/current/privacy`, `DELETE /homes/current/history` | 02-MH-02 |
| 02-NV-09 | Tra quyền và người nhận nội bộ · Core, Notification | Membership tra theo user, tùy chọn lọc home, sai nhà trả 404. Danh sách người nhận trả mọi membership của nhà kèm trạng thái kích hoạt và đồng ý nhận email để bên gọi quyết định gửi. [Account internal][account-internal] · [Core client](../../../services/core/app/common/membership.py) | `GET /internal/users/{user_id}/membership`, `GET /internal/homes/{home_id}/recipients` | Không có UI trực tiếp |

## API

14 decorator. Account có 6 route trong `routes/home.py` và 2 route tra cứu hộ trong `routes/internal.py`. Core có 5 route hồ sơ và 1 route hồ sơ nội bộ. Tiền tố `/api/v1` được gắn tại [Account main](../../../services/account/account_service/main.py) và [Core main](../../../services/core/app/main.py). Gateway authz, tài khoản demo, quyền riêng tư cá nhân và xuất dữ liệu cá nhân thuộc [01](../01-tai-khoan-xac-thuc/README.md). Gửi thông báo thuộc [06](../06-thong-bao/README.md).

| API đầy đủ | Handler | Quyền | Màn hoặc bên gọi |
| --- | --- | --- | --- |
| `POST /api/v1/homes/current/invites` | [`invite`][account-routes] | Owner, nhà ngoài demo | 02-MH-01, [Members][members-ui] |
| `POST /api/v1/homes/invites/accept` | [`accept`][account-routes] | Tài khoản đăng nhập đang hoạt động, guest bị từ chối | 02-MH-01, [JoinHome][join-ui] trong Settings và NoHome |
| `GET /api/v1/homes/current/members` | [`list_members`][account-routes] | Owner hoặc member | 02-MH-01, [Members][members-ui] |
| `PATCH /api/v1/homes/current/members/{user_id}` | [`set_member`][account-routes] | Owner | 02-MH-01, [Members][members-ui] |
| `DELETE /api/v1/homes/current/members/{user_id}` | [`remove`][account-routes] | Owner | 02-MH-01, [Members][members-ui] |
| `DELETE /api/v1/homes/current/membership` | [`leave`][account-routes] | Member | 02-MH-01, [Members][members-ui] |
| `GET /api/v1/internal/homes/{home_id}/recipients` | [`recipients`][account-internal] | Khóa dịch vụ | Không có UI. Core tra người nhận và Notification gửi email. [Core](../../../services/core/app/common/membership.py) · [Sender](../../../services/notification/notification_service/services/sender.py) |
| `GET /api/v1/internal/users/{user_id}/membership` | [`membership`][account-internal] | Khóa dịch vụ | Không có UI. Core tra quyền hiện tại cho stream và watch. [Core](../../../services/core/app/common/membership.py) |
| `GET /api/v1/homes/current` | [`read_current_home`][core-home-routes] | Có membership | 02-MH-01, 02-MH-02, kiểm tra quyền ở các trang năng lượng và trong luồng xuất riêng tư |
| `GET /api/v1/homes/current/privacy` | [`read_privacy`][core-home-routes] | Có membership | 02-MH-02, [Kept](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/kept.tsx) |
| `PATCH /api/v1/homes/current` | [`update_current_home`][core-home-routes] | Owner, chặn viewer | 02-MH-01, [HomeSettingsForm][home-ui]. 02-MH-02, [SentOutside][sent-outside] khi đổi mức AI. |
| `DELETE /api/v1/homes/current/history` | [`erase_my_history`][core-home-routes] | Owner ngoài demo | 02-MH-02, [EraseHistory][history-ui] |
| `GET /api/v1/homes/provinces` | [`list_provinces`][core-home-routes] | Công khai | 02-MH-01, [HomeLocation][home-ui] |
| `GET /api/v1/internal/homes/{home_id}` | [`profile`](../../../services/core/app/modules/home/routes/internal.py) | Khóa dịch vụ | Không có UI trực tiếp. Account đọc khi nhận lời mời, xác định mức AI hoặc tra người nhận. [Client][account-home-service] · [Account internal][account-internal] |

## Màn web

3 file `page.tsx`. Route bên dưới có thể mang tiền tố locale. [SettingsLayout][settings-layout] dựng các tab Nhà, Tài khoản, Thông báo và Riêng tư. Các tab ngoài phạm vi hộ gia đình được kiểm kê ở 01 và 06.

| Mã | Route và file | Component, hành động | Trạng thái và điều khiển con |
| --- | --- | --- | --- |
| 02-MH-01 | `/[locale]/dashboard/settings` · [page][settings-page] | `HomeSettingsForm`, `HomeLocation`, `Members`, `ManageMembers`. Sửa hồ sơ và tỉnh. Owner thấy ô dẫn tới trang thành viên 02-MH-03, member thấy danh sách và nút rời, viewer thấy `JoinHome`. | Skeleton trong Suspense. Khi thiếu nhà, `NoHome` hiện form nhập mã và bộ chọn nhà demo nếu phù hợp. Chỉ owner sửa được hồ sơ, member có nút rời. Hồ sơ tự lưu, có cảnh báo nếu rời khi còn thay đổi. Chọn hoặc bỏ tỉnh tự lưu, lỗi thì trả về lựa chọn trước. Rời có xác nhận. [Form][home-ui] · [Members][members-ui] · [NoHome][no-home] |
| 02-MH-02 | `/[locale]/dashboard/settings/privacy` · [page][privacy-page] | `Kept`, `DeleteData`, `EraseHistory`. Xem hạn giữ và xóa trước ngày chọn hoặc toàn bộ. Owner đổi mức Wappi theo giờ hoặc ngày trong [SentOutside][sent-outside]. Nhật ký dữ liệu gửi ra ngoài mở qua dialog/sheet. Xuất cá nhân thuộc 01. | Skeleton. Thiếu nhà thì ẩn dữ liệu và thao tác của nhà. `can_erase` bật xác nhận, UI có thông báo thành công hoặc lỗi. [Xóa lịch sử][history-ui] · [DeleteRow](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/delete-row.tsx) dựng dialog xác nhận hoặc sheet trên màn hẹp. |
| 02-MH-03 | `/[locale]/dashboard/settings/members` · [page][members-page] | `Members` với dữ liệu từ `getMembersToManage`. Tạo mã mời, đổi mức `full`/`daily` của từng thành viên, gỡ thành viên. | Chỉ owner: tab Nhà chỉ hiện ô dẫn tới đây. Không đủ quyền `members:manage` thì route trả 403 (`forbidden()`) trước khi đọc dữ liệu, `getMembersToManage` kiểm vai trò lần nữa và FastAPI từ chối ghi lần ba. Gỡ có xác nhận. Skeleton trong Suspense. [Members][members-ui] · [ManageMembers][manage-ui] |

`NoHome` là trạng thái dùng lại trên các trang dashboard. Gia nhập thành công chuyển về dashboard theo locale, nên onboarding không có `page.tsx` riêng. [NoHome][no-home] · [Server Action](../../../../wattprint-nextjs/apps/dashboard/features/home/actions.ts)

## Mobile Expo

| Màn hoặc nghiệp vụ | Hiện trạng |
| --- | --- |
| 02-NV-01, 02-NV-02, 02-NV-03, 02-NV-05, 02-NV-06, 02-NV-07 | `/settings/home` đọc `/homes/current` và `/homes/current/members`. Owner sửa hồ sơ trong sheet (tên, loại nhà, số người, ngày chốt, tỉnh qua `/homes/provinces`), tạo mã mời và chia sẻ hoặc tạo lại, đổi mức dữ liệu hoặc gỡ từng thành viên. Member rời nhà. Nhà demo hiện banner chỉ đọc. [Màn](../../../../wattprint-expo/src/screens/settings/home.tsx) · [Sheet hồ sơ](../../../../wattprint-expo/src/screens/settings/home-edit-sheet.tsx) · [API](../../../../wattprint-expo/src/features/household/api.ts) |
| 02-NV-04 | Màn `NoHome` nhập mã mời (kiểm trống và độ dài ở máy), hoặc chọn nhà demo, hoặc đăng xuất. [NoHome](../../../../wattprint-expo/src/screens/no-home/index.tsx) |
| 02-MH-02 · 02-NV-08 | `/settings/privacy` có thời hạn giữ, đổi mức Wappi (`daily`/`hourly`, chỉ owner), xóa lịch sử trước ngày chọn hoặc toàn bộ, kèm công tắc consent Wappi và log gửi ra ngoài. [Màn](../../../../wattprint-expo/src/screens/settings/privacy.tsx) · [API](../../../../wattprint-expo/src/features/privacy/api.ts) |
| 02-NV-09 | Tích hợp giữa dịch vụ, không có màn riêng. [Core client](../../../services/core/app/common/membership.py) |

Lỗi từ Account và Core được đổi sang thông báo qua [`use-home-error`](../../../../wattprint-expo/src/features/household/hooks/use-home-error.ts). Bộ chọn tỉnh và dữ liệu hộ dùng phiên thật, không còn fixture ở các màn trên. Kiểm thử trên thiết bị chưa chạy.
## Điểm lệch

| Quan sát | Dẫn chiếu |
| --- | --- |
| Core áp dụng quyền dữ liệu theo thành viên. Expo đã đọc hồ sơ hộ nhưng các tab dữ liệu mới nối phần Bây giờ. | [Quyền Core][core-home-routes] · [Expo household](../../../../wattprint-expo/src/features/household/api.ts) |
| Form web đặt diện tích tối thiểu 1 m², schema Core nhận mọi giá trị dương đến 10.000 m² với tối đa 2 số lẻ. | [Form][home-ui] · [Schema][home-schema] |
| Bộ đếm nhập mã chỉ tồn tại trong bộ nhớ của từng tiến trình Account. Lỗi từ Core khi đọc hồ sơ xảy ra sau commit thành viên, nên có thể có membership dù phản hồi gia nhập lỗi. | [Dịch vụ thành viên][members-service] · [Handler Account][account-routes] |
| Web cập nhật hồ sơ nhà và tùy chọn thông báo qua hai lượt PATCH nối tiếp nếu cả hai đổi. Có thể cập nhật nhà xong rồi gặp lỗi lưu tùy chọn. | [`saveHomeSettingsAction`](../../../../wattprint-nextjs/apps/dashboard/features/home/actions.ts) |

## Sơ đồ

- [Xóa lịch sử điện của hộ](diagrams/xoa-lich-su.html) theo quyền chủ hộ, mốc xóa, hóa đơn và bản sao Text2SQL. [Dịch vụ hồ sơ][home-service] · [Đồng bộ Text2SQL](../../../services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py)

- [Gia nhập hộ bằng mã mời](diagrams/gia-nhap.html) theo dấu giao dịch nhận mã. Trạng thái lỗi xác thực và quá số lần thử nằm trong 02-NV-04.

[account-routes]: ../../../services/account/account_service/routes/home.py
[account-internal]: ../../../services/account/account_service/routes/internal.py
[account-home-service]: ../../../services/account/account_service/services/home.py
[members-service]: ../../../services/account/account_service/services/members.py
[member-model]: ../../../services/account/account_service/models/model_home_member.py
[core-home-routes]: ../../../services/core/app/modules/home/routes/home.py
[home-service]: ../../../services/core/app/modules/home/services/home.py
[home-schema]: ../../../services/core/app/modules/home/schemas/schema_home.py
[settings-layout]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/layout.tsx
[settings-page]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/page.tsx
[privacy-page]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/privacy/page.tsx
[no-home]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/_components/no-home.tsx
[members-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/members.tsx
[home-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/home/components/home-settings.tsx
[join-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/home/components/join-home.tsx
[sent-outside]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/privacy/_components/sent-outside.tsx
[history-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/erase-history.tsx
[members-page]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/members/page.tsx
[manage-ui]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/_components/manage-members.tsx
