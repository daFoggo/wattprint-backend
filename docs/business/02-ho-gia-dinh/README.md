# 02. Hộ gia đình

Account quản lý thành viên và lời mời. Core giữ hồ sơ nhà, vị trí và lịch sử điện. Chủ nhà chỉnh hồ sơ, cấp mã mời và quản lý quyền. Thành viên đọc dữ liệu theo quyền được cấp. Khách demo có vai trò `viewer` và chỉ đọc. Web và Android dùng cùng quyền theo hộ. Core nhận định danh và quyền từ Envoy. [Account](../../../services/account/account_service/dependencies.py) · [Core](../../../services/core/app/modules/home/dependencies.py) · [Envoy](../../../envoy/envoy.yaml)

## Nghiệp vụ

| Mã | Nghiệp vụ và người thực hiện | Quy tắc | API | Màn |
|---|---|---|---|---|
| 02-NV-01 | Xem hộ đang dùng · owner, member, viewer | Mỗi tài khoản có tối đa một nhà. Core trả hồ sơ, vai trò, mức chi tiết và mức AI hiệu lực. Chưa có nhà trả `404 home_not_found`. Thành viên mức `daily` luôn có mức AI là ngày. [Membership][member-model] · [Hồ sơ][home-service] | `GET /homes/current` | 02-MH-01, [01-MH-03](../01-tai-khoan-xac-thuc/README.md#man-hinh) và các trang Dashboard |
| 02-NV-02 | Cập nhật hồ sơ · owner | Chỉ owner sửa được. Mã tỉnh phải tồn tại, nếu không trả `422 unknown_province`. Diện tích nhận từ 1 đến 10.000 m², tối đa hai chữ số thập phân. Đổi ngày chốt làm mới bộ đệm dự báo thiết bị. Chi tiết ở [mục hồ sơ](#ho-so). | `PATCH /homes/current` · `GET /homes/provinces` | 02-MH-01 |
| 02-NV-03 | Tạo mã mời · owner | Mã có 10 ký tự, tránh ký tự dễ nhầm. Mã dùng một lần và hết hạn sau 7 ngày. Account chỉ lưu hash. Nhà demo bị chặn với `403 demo_home_read_only`. [Dịch vụ thành viên][members-service] · [Model lời mời](../../../services/account/account_service/models/model_home_invite.py) | `POST /homes/current/invites` | 02-MH-03 |
| 02-NV-04 | Gia nhập bằng mã · người đăng nhập | Người gia nhập thành member mức `daily`. Khách demo bị chặn với `403 guest_cannot_join`. Chi tiết ở [mục gia nhập](#gia-nhap). | `POST /homes/invites/accept` | 02-MH-01, màn chưa có nhà |
| 02-NV-05 | Xem thành viên · owner, member | Chủ nhà đứng đầu, sau đó theo thời điểm gia nhập. Danh sách không gồm viewer. Chỉ owner thấy email. Viewer nhận `403 home_read_only`. [Dịch vụ thành viên][members-service] | `GET /homes/current/members` | 02-MH-01, 02-MH-03 |
| 02-NV-06 | Đổi mức chi tiết hoặc gỡ thành viên · owner | Chỉ tác động lên người có vai trò member trong nhà, người khác trả `404 member_not_found`. Hạ từ `full` xuống `daily` phát `account.member.changed`. Gỡ thành viên phát `account.member.removed`. [Dịch vụ thành viên][members-service] | `PATCH, DELETE /homes/current/members/{user_id}` | 02-MH-03 |
| 02-NV-07 | Rời nhà · member | Owner và viewer nhận `403`. Rời nhà phát cùng sự kiện như khi bị gỡ. [Dịch vụ thành viên][members-service] | `DELETE /homes/current/membership` | 02-MH-01 |
| 02-NV-08 | Xem hạn giữ và xóa lịch sử điện · thành viên đọc, owner xóa | Chỉ owner ngoài nhà demo xóa được. Mốc xóa là 00:00 giờ Việt Nam của ngày chọn, không vượt quá hiện tại. Chi tiết ở [mục xóa lịch sử](#xoa-lich-su). | `GET /homes/current/privacy` · `DELETE /homes/current/history` | [01-MH-03](../01-tai-khoan-xac-thuc/README.md#man-hinh) |
| 02-NV-09 | Tra quyền và người nhận · Core, Notification | Core tra mức chi tiết của một thành viên và danh sách chủ nhà. Notification tra mọi người nhận của nhà kèm trạng thái và đồng ý email. Core nhớ kết quả 30 giây. Khi Account không trả lời, Core coi thành viên là `daily` và nhà không có chủ. [Account internal][account-internal] · [Core client](../../../services/core/app/common/membership.py) | `GET /internal/users/{user_id}/membership` · `GET /internal/homes/{home_id}/recipients` | Không có UI |
| 02-NV-10 | Dọn dữ liệu theo thành viên · consumer | Khi thành viên bị hạ mức, bị gỡ hoặc rời nhà, Copilot xóa hội thoại của họ ở nhà đó. Core dọn watch và kế hoạch theo [05-NV-13](../05-ke-hoach-canh-bao/README.md). [Core consumer](../../../services/core/app/consumers.py) · [Copilot consumer](../../../services/copilot/copilot_service/consumers.py) | Sự kiện `account.member.changed` và `account.member.removed` | Không có UI |

<a id="ho-so"></a>

### 02-NV-02. Trường hồ sơ

| Trường | Giới hạn |
|---|---|
| Tên | 1 đến 255 ký tự |
| Loại nhà | `apartment`, `house` hoặc `other` |
| Diện tích | Từ 1 đến 10.000 m², tối đa 2 số lẻ |
| Số người | 1 đến 30 |
| Ngày chốt | 1 đến 28 |
| Mã tỉnh | Tối đa 16 ký tự |
| `ai_detail` | `daily`, `hourly` hoặc `null` để theo mặc định của hệ thống |

PATCH giữ nguyên trường vắng mặt. Giá trị `null` xóa trường tùy chọn. Tên và ngày chốt không nhận `null`, giá trị cũ được giữ. Trường lạ bị từ chối. [Schema][home-schema] · [Hồ sơ][home-service] · [Form][home-ui]

<a id="gia-nhap"></a>

### 02-NV-04. Gia nhập bằng mã

- Body chỉ nhận `code` dài 1 đến 32 ký tự. Mã được bỏ khoảng trắng đầu cuối và viết hoa trước khi băm.
- Mỗi tài khoản được thử 10 lần trong 15 phút, tính theo từng tiến trình Account. Vượt ngưỡng trả `429 invite_rate_limited` với `Retry-After`.
- Mã sai, hết hạn hoặc đã dùng trả `404 invite_invalid`.
- Nhà đang bị xóa trả `409 home_closing`.
- Tài khoản đã có nhà trả `409 already_has_home` và mã vẫn dùng được.
- Viewer của nhà demo được chuyển sang nhà mới.
- Sau khi lưu thành viên, Account đọc hồ sơ nhà từ Core.
- Core không trả lời ở bước đọc thì API trả `503 energy_unavailable` hoặc `504 energy_timeout`. Việc gia nhập đã lưu, nên web vẫn mở Dashboard.

[Schema](../../../services/account/account_service/schemas/schema_home.py) · [Dịch vụ thành viên][members-service] · [Hồ sơ Account][account-home-service]

<a id="xoa-lich-su"></a>

### 02-NV-08. Hạn giữ và xóa lịch sử

- API đọc trả hạn giữ và ngày cũ nhất của bốn mức dữ liệu gốc, phút, giờ và ngày.
- API đọc trả thêm mốc đã xóa và quyền xóa.
- Chủ nhà xóa trước một ngày hoặc xóa toàn bộ, sau bước xác nhận.
- Bỏ `before` thì Core xóa đến thời điểm hiện tại.
- Core xóa số đo, ước lượng thiết bị, dữ liệu gộp, cảnh báo, dự báo và gợi ý trước mốc.
- Core giữ kế hoạch tiết kiệm và bỏ các ngày đã xóa khỏi kế hoạch.
- Core tính lại hóa đơn và bỏ bộ đệm dự báo.
- Core ghi mốc xóa để Text2SQL xóa bản sao của mình.

[Router][core-home-routes] · [Dịch vụ hồ sơ][home-service] · [Lịch dọn tự động](../01-tai-khoan-xac-thuc/README.md#luu-giu)

## API

Có 14 decorator. Account có 6 route trong `routes/home.py` và 2 route tra cứu trong `routes/internal.py`. Core có 5 route hồ sơ và 1 route nội bộ. Tiền tố `/api/v1` được gắn ở [Account main](../../../services/account/account_service/main.py) và [Core main](../../../services/core/app/main.py). Route authz, nhà demo và dữ liệu cá nhân thuộc [01](../01-tai-khoan-xac-thuc/README.md).

| Method và đường dẫn | Handler | Quyền | Màn hoặc bên gọi |
|---|---|---|---|
| `POST /api/v1/homes/current/invites` | [`invite`][account-routes] | Owner, nhà ngoài demo | 02-MH-03 |
| `POST /api/v1/homes/invites/accept` | [`accept`][account-routes] | Người đăng nhập, không phải khách demo | [JoinHome][join-ui] ở Cài đặt và màn chưa có nhà |
| `GET /api/v1/homes/current/members` | [`list_members`][account-routes] | Owner hoặc member | 02-MH-01, 02-MH-03, tải dữ liệu |
| `PATCH /api/v1/homes/current/members/{user_id}` | [`set_member`][account-routes] | Owner | 02-MH-03 |
| `DELETE /api/v1/homes/current/members/{user_id}` | [`remove`][account-routes] | Owner | 02-MH-03 |
| `DELETE /api/v1/homes/current/membership` | [`leave`][account-routes] | Member | 02-MH-01 |
| `GET /api/v1/internal/homes/{home_id}/recipients` | [`recipients`][account-internal] | `X-Service-Key` | Core và Notification, chặn từ ngoài |
| `GET /api/v1/internal/users/{user_id}/membership` | [`membership`][account-internal] | `X-Service-Key` | Core, chặn từ ngoài |
| `GET /api/v1/homes/current` | [`read_current_home`][core-home-routes] | Có membership | 02-MH-01, 01-MH-03, kiểm quyền ở các trang khác, tải dữ liệu |
| `GET /api/v1/homes/current/privacy` | [`read_privacy`][core-home-routes] | Có membership | 01-MH-03, [Kept](../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/kept.tsx) |
| `PATCH /api/v1/homes/current` | [`update_current_home`][core-home-routes] | Owner | [HomeSettingsForm][home-ui], mức AI ở [SentOutside][sent-outside] |
| `DELETE /api/v1/homes/current/history` | [`erase_my_history`][core-home-routes] | Owner ngoài demo | [EraseHistory][history-ui] |
| `GET /api/v1/homes/provinces` | [`list_provinces`][core-home-routes] | Công khai | Ô chọn tỉnh ở 02-MH-01 |
| `GET /api/v1/internal/homes/{home_id}` | [`profile`](../../../services/core/app/modules/home/routes/internal.py#L22) | `X-Service-Key` | Account, chặn từ ngoài |

## Màn web

Route bên dưới có thể mang tiền tố locale. [SettingsLayout][settings-layout] dựng các tab Nhà, Tài khoản, Thông báo và Riêng tư.

| Mã | Route và file | Component và hành động | Trạng thái |
|---|---|---|---|
| 02-MH-01 | `/[locale]/dashboard/settings` · [page][settings-page] | Sửa hồ sơ và tỉnh. Owner có ô dẫn tới trang thành viên. Member thấy danh sách và nút rời. Viewer thấy ô nhập mã mời. | Skeleton khi tải. Chưa có nhà thì hiện ô nhập mã và bộ chọn nhà demo. Hồ sơ tự lưu và cảnh báo khi rời trang lúc chưa lưu. Chọn tỉnh lỗi thì trả về lựa chọn trước. [Form][home-ui] · [Members][members-ui] · [NoHome][no-home] |
| 02-MH-03 | `/[locale]/dashboard/settings/members` · [page][members-page] | Tạo mã mời, đổi mức `full` hoặc `daily`, gỡ thành viên. | Chỉ owner mở được, người khác nhận trang 403. Gỡ có xác nhận. Có ô tìm kiếm khi từ 8 người. [Members][members-ui] · [ManageMembers][manage-ui] |

Route `/dashboard/settings/privacy` mang mã [01-MH-03](../01-tai-khoan-xac-thuc/README.md#man-hinh). Chủ nhà xóa lịch sử và đổi mức số liệu cho Wappi ở màn đó.

Gia nhập thành công thì Dashboard mở theo locale. Vì vậy luồng chào mừng không có page riêng. [Server action](../../../../wattprint-nextjs/apps/dashboard/features/home/actions.ts)

## Sơ đồ

- [Xóa lịch sử điện của hộ](diagrams/xoa-lich-su.html) đi theo quyền chủ nhà, mốc xóa, hóa đơn và bản sao Text2SQL. [Dịch vụ hồ sơ][home-service]
- [Gia nhập hộ bằng mã mời](diagrams/gia-nhap.html) đi theo giao dịch nhận mã. [Dịch vụ thành viên][members-service]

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
[no-home]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/_components/no-home.tsx
[members-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/members.tsx
[home-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/home/components/home-settings.tsx
[join-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/home/components/join-home.tsx
[sent-outside]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/privacy/_components/sent-outside.tsx
[history-ui]: ../../../../wattprint-nextjs/apps/dashboard/features/privacy/components/erase-history.tsx
[members-page]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/members/page.tsx
[manage-ui]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/_components/manage-members.tsx
