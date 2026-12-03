# Chương 1. Bài toán và nghiệp vụ

Chương này nêu bài toán WattPrint giải, người dùng, phạm vi của hệ thống và các quy tắc nghiệp vụ. Mục 1.7 đối chiếu với yêu cầu số 1 của đề bài.

## 1.1 Bối cảnh

Một hộ gia đình ở Việt Nam trả tiền điện theo biểu giá bậc thang. Càng dùng nhiều, mỗi kWh càng đắt. Hóa đơn đến cuối kỳ, một con số duy nhất, không cho biết thiết bị nào gây ra phần lớn chi phí và ngày nào dùng bất thường. Muốn tiết kiệm, hộ phải biết cái gì đang tốn điện trước khi hóa đơn về.

Biểu giá thay đổi theo văn bản của Bộ Công Thương. Cơ sở dữ liệu của energy giữ ba phiên bản biểu giá, mỗi phiên bản có ngày hiệu lực riêng.

| Phiên bản | Hiệu lực từ | Số bậc | VAT |
|---|---|---|---|
| Quyết định 1279/QĐ-BCT | 10/05/2025 | 6 | 8% |
| Quyết định 2892/QĐ-BCT | 01/11/2026 | 5 | 8% |
| Quyết định 2892/QĐ-BCT, giá giữ nguyên | 01/01/2027 | 5 | 10% |

Một kỳ hóa đơn vắt qua ngày đổi giá được chia theo số ngày của từng đoạn, mỗi đoạn dùng bậc giá và VAT riêng (`services/core/app/modules/billing/services/bill.py`).

## 1.2 Bài toán cần giải

WattPrint đọc công suất từ công tơ tổng của hộ và giải bốn bài toán.

| Bài toán | Cách giải | Service |
|---|---|---|
| Hộ đang dùng bao nhiêu điện, ngay lúc này và theo thời gian | Nhận số đo công suất, tổng hợp theo phút, giờ, ngày; đẩy điểm mới qua luồng SSE | energy (api), TimescaleDB |
| Thiết bị nào dùng bao nhiêu | Tách điện năng theo thiết bị từ công tơ tổng (NILM) bằng mô hình học máy chạy trên CPU | energy (nilm) |
| Hóa đơn cuối kỳ sẽ là bao nhiêu, khi nào bất thường | Tính hóa đơn theo bậc giá, dự báo cuối kỳ, so với mức dùng kỳ vọng, phát cảnh báo; thông báo gửi thư | energy (insight), notification |
| Hỏi bằng lời, nhận câu trả lời có số liệu thật | Wappi gọi công cụ tính toán; mô hình ngôn ngữ chỉ lập kế hoạch và diễn đạt | copilot, energy, text2sql |

Nguyên tắc chung: con số (kWh, đồng) do SQL và mã tính, không do mô hình ngôn ngữ nghĩ ra. Mỗi lần gọi công cụ lưu lại công cụ, trạng thái và thời gian chạy (`ai_tool_call` trong copilot-db).

## 1.3 Người dùng và tác nhân

| Tác nhân | Là ai | Quyền chính |
|---|---|---|
| Khách vãng lai | Người mở trang giới thiệu | Xem trang giới thiệu, chọn nhà demo |
| Khách demo | Tài khoản Keycloak tạo tự động, sống 24 giờ | Chỉ đọc nhà demo (vai trò `viewer`) |
| Chủ nhà (`owner`) | Người đăng nhập, sở hữu một nhà | Sửa nhà, mời thành viên, xóa lịch sử, xóa tài khoản |
| Thành viên (`member`) | Người vào nhà bằng mã mời | Xem số liệu theo mức chi tiết chủ nhà đặt (`full` hoặc `daily`) |
| Người xem (`viewer`) | Tài khoản thật xem một nhà demo | Chỉ đọc |
| Quản trị (`admin`) | Vai trò realm của Keycloak | Một endpoint liệt kê người dùng |
| Người vận hành | Nhóm phát triển | Nhận cảnh báo Telegram, quản trị text2sql |
| Tiến trình hệ thống | replay, insight, nilm | Nạp số đo, tính toán nền |

Quyền trong một nhà không phải vai trò Keycloak. Nó là một dòng `tb_home_member` trong account-db, gồm `role` (`owner`, `member`, `viewer`) và `detail` (`full`, `daily`). Mỗi người dùng một dòng, do ràng buộc `uq_home_member_user_id` (`services/account/alembic/versions/20261203_7c4e2a91b6d3_initial.py`). Envoy hỏi account quyền này cho mỗi yêu cầu có token và chuyển kết quả cho service đích bằng tiêu đề (mục 2.5).

## 1.4 Phạm vi

Hai điểm hẹp hơn mong đợi.

| Điểm | Thực tế | Bằng chứng |
|---|---|---|
| Không có số đo thật từ công tơ | Không có endpoint tạo nhà, gắn công tơ hay nhận số đo. Nhà chỉ có từ `services/core/scripts/seed_demo_homes.py`. Nguồn số đo là tiến trình `replay`, phát lại bộ dữ liệu REFIT mỗi 5 giây | `docs/course/soa/api/openapi-energy.json` chỉ có `GET` và `PATCH` cho `/homes/current` |
| Giọng nói tạm dừng | `/copilot/voice/transcribe` và `/copilot/messages/{id}/speech` còn trong OpenAPI nhưng trả 503 `voice_unavailable` | `services/copilot/copilot_service/utils/exceptions.py` |

Ứng dụng web (`wattprint-nextjs`) và di động (`wattprint-expo`) nằm ở repo riêng và ngoài phạm vi báo cáo này. Theo kiểm kê ngày 02/12/2026 (chưa kiểm lại), ứng dụng di động mới gọi thật một endpoint, `GET /users/me`.

Vì vậy bài toán hệ thống chứng minh được là: **với một nhà đã có số đo, phân tích, tính tiền, cảnh báo và trả lời câu hỏi cho các thành viên của nhà đó, đúng quyền riêng tư**. Đăng ký nhà mới và nhận số đo thật là việc chưa làm.

## 1.5 Các luồng nghiệp vụ

Cột "Qua" liệt kê các service tham gia. Luồng đi qua từ hai service trở lên dùng cho yêu cầu số 6.

| Mã | Luồng | Kích hoạt | Qua | Nguồn |
|---|---|---|---|---|
| B1 | Đăng nhập, tạo hồ sơ lần đầu | Yêu cầu có token, Envoy gọi `ext_authz` | Envoy, account | `services/account/account_service/routes/internal.py` (`authz`) |
| B2 | Tạo khách demo | `POST /demo/homes/{key}/guest` | account, Keycloak | `services/account/account_service/services/demo.py` (`create_guest`) |
| B3 | Tài khoản thật xem nhà demo | `POST /demo/homes/{key}/view` | account, energy | `demo.py` (`view_demo_home`) |
| B4 | Nạp số đo | Tiến trình replay mỗi 5 giây | energy | `services/core/scripts/replay_refit.py` |
| B5 | Tách điện năng theo thiết bị | Worker nilm | energy | `services/core/app/modules/nilm/worker.py` |
| B6 | Bảng điều khiển trực tiếp | `/energy/overview`, `/series`, `/stream` | energy | `services/core/app/modules/energy/routes/dashboard.py` |
| B7 | Hóa đơn, dự báo, bậc giá | `/billing/*`, tác vụ `bills`, `forecasts` | energy | `services/core/app/modules/billing/services/bill.py` |
| B8 | Cảnh báo bất thường, gửi thư | Tác vụ `alerts` mỗi 5 phút; sự kiện `energy.alert.opened` | energy, RabbitMQ, notification | `services/core/app/modules/insight/worker.py`, `services/notification/notification_service/services/consumers.py` |
| B9 | Theo dõi theo ngưỡng người dùng | `POST /insights/watches` | energy, text2sql | `services/core/app/modules/insight/services/watches.py` |
| B10 | Kế hoạch tiết kiệm | `POST /insights/plans` | energy | `services/core/app/modules/insight/routes/plans.py` |
| B11 | Chat Wappi | `POST /copilot/chat` | copilot, energy, LLM | `services/copilot/copilot_service/routes/copilot.py` |
| B12 | Câu hỏi dữ liệu tự do | Công cụ `query_data` | copilot, text2sql | `services/copilot/copilot_service/services/tools.py` |
| B13 | Tra cứu văn bản pháp luật | Công cụ `search_documents` | copilot, embedding | `tools.py` |
| B14 | Đồng ý, minh bạch dữ liệu gửi ra ngoài | `PUT /users/me/consents/{purpose}` | account; copilot, energy đọc `X-Consents` | `libs/wattprint_common/wattprint_common/outbound.py` |
| B15 | Chia sẻ nhà bằng mã mời | `POST /homes/current/invites`, `/homes/invites/accept` | account | `services/account/account_service/services/members.py` |
| B16 | Quyền riêng tư: mức chi tiết, xóa lịch sử | `GET /homes/current/privacy`, `DELETE /homes/current/history` | energy | `services/core/app/modules/home/services/home.py` |
| B17 | Xóa tài khoản | `DELETE /users/me` | account, energy, copilot, notification, Keycloak | `services/account/account_service/services/account.py` |
| B18 | Đổi hoặc rút thành viên | `PATCH/DELETE /homes/current/members/...` | account, RabbitMQ, energy, copilot | `members.py`, `services/core/app/consumers.py` |
| B19 | Thời tiết | `GET /energy/weather` | energy, OpenWeather | `services/core/app/modules/energy/services/weather.py` |
| B20 | Cảnh báo vận hành, đánh giá kém câu trả lời | Sự kiện `energy.nilm.lagging`, `copilot.feedback.negative` | energy hoặc copilot, notification, Telegram | `consumers.py` của notification |

Ba luồng có xử lý lỗi giữa chừng được phân tích ở chương 4 và 8: B2, B17 và B11.

## 1.6 Quy tắc nghiệp vụ

Có chín nhóm quy tắc, mỗi nhóm trả một mã lỗi riêng. Đề bài yêu cầu tối thiểu năm. Bảng đầy đủ kèm số dòng nằm ở `requirement-map.md`.

| # | Quy tắc | Mã HTTP, mã lỗi | Service |
|---|---|---|---|
| R1 | Mỗi người chỉ thuộc một nhà | 409 `already_has_home` | account |
| R2 | Người xem không ghi vào trạng thái chung của nhà | 403 `home_read_only` | energy |
| R3 | Thành viên mức `daily` không xem số liệu mịn hơn ngày | 403 `detail_restricted` | energy |
| R4 | Chỉ chủ nhà mời, sửa nhà, xóa lịch sử. Nhà demo không nhận thành viên và không xóa lịch sử | 403 `home_owner_required`, 403 `demo_home_read_only` | account, energy |
| R5 | Mã mời sống 7 ngày; thử sai tối đa 10 lần trong 15 phút; khách demo không vào nhà | 404 `invite_invalid`, 429 `invite_rate_limited`, 403 `guest_cannot_join` | account |
| R6 | Chủ nhà còn thành viên khác thì không xóa được tài khoản | 409 `home_has_members` | account |
| R7 | Khách demo sống 24 giờ; tối đa 500 khách cùng lúc, 20 khách mỗi phút, 5 khách mỗi người truy cập | 503 `demo_full`, 429 `demo_rate_limited`, 403 `demo_forbidden` | account |
| R8 | Tài khoản đã là thành viên không chuyển sang xem nhà demo | 409 `demo_not_for_members` | account |
| R9 | Phải đồng ý trước khi gửi dữ liệu ra AI (khi bật `CONSENT_ENFORCED`, mặc định tắt) | 403 `consent_required` | copilot |

Thêm: chat Wappi giới hạn 20 câu mỗi người mỗi phút, vượt thì 429 `copilot_rate_limited` (`services/copilot/copilot_service/services/conversations.py`).

| Quy tắc | Lý do |
|---|---|
| R1 | Số đo thuộc về một hộ. Một người thuộc nhiều nhà buộc mọi truy vấn phải chọn nhà và dễ lộ chéo dữ liệu. Ràng buộc nằm ở database nên hai tab trình duyệt không vượt được |
| R2, R4 | Nhà demo là dữ liệu dùng chung. Khách không được sửa tên, mời người lạ hay xóa lịch sử |
| R3 | Số liệu theo giờ cho biết giờ người ở nhà đi ngủ hoặc vắng nhà. Chủ nhà chọn mức cho từng thành viên |
| R5 | Mã mời chỉ lưu dạng băm. Giới hạn số lần thử chặn dò mã |
| R6 | Xóa chủ nhà khi còn người khác sẽ xóa nhà của họ. Từ chối an toàn hơn |
| R7 | Mỗi khách là một tài khoản Keycloak thật. Không giới hạn thì endpoint công khai này làm đầy danh bạ danh tính |
| R9 | Số đo điện suy ra thói quen sinh hoạt. Gửi cho nhà cung cấp mô hình cần đồng ý rõ ràng, và mỗi lần gửi được ghi lại |

## 1.7 Yêu cầu phi chức năng

| Yêu cầu | Biểu hiện |
|---|---|
| Quyền riêng tư | Dữ liệu cá nhân (điện thoại, căn cước, email, số thẻ) bị thay bằng nhãn trước khi lưu hoặc gửi cho mô hình (`copilot_service/services/privacy.py`). Câu hỏi tiêm lệnh bị từ chối (`guard.py`). Mức chi tiết gửi cho AI mặc định `daily` |
| Cô lập dữ liệu giữa các nhà | Mọi truy vấn có điều kiện nhà của người gọi. Text2sql nhận một claim ký, có hạn 5 phút, chỉ định đúng một nhà và một mức chi tiết (mục 2.5) |
| Số liệu đúng | Phút thiếu số đo tính 0 Wh, không nội suy. Hóa đơn có độ phủ dưới 95% mang trạng thái `partial` |
| Chịu lỗi của service khác và dịch vụ ngoài | Mọi lời gọi có timeout; lỗi hạ tầng thành 503 hoặc 504 (chương 4) |
| Dựng lại được | Mỗi service có cây Alembic riêng, chạy khi container khởi động |

## 1.8 Đối chiếu yêu cầu số 1

| Đề bài đòi | Hệ thống | Kết luận |
|---|---|---|
| Nêu rõ bài toán | Mục 1.1, 1.2 | Có |
| Nêu rõ người dùng | Mục 1.3 | Có |
| Ít nhất 5 quy tắc nghiệp vụ | Chín nhóm R1 đến R9, mỗi nhóm có mã lỗi và nguồn mã | Có |
