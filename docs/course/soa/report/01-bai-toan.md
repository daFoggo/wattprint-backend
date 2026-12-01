# Chương 1. Bài toán và nghiệp vụ

Chương này nêu bài toán WattPrint giải, người dùng, phạm vi hệ thống đang chạy và các quy tắc nghiệp vụ. Mục 1.7 đối chiếu với yêu cầu số 1 của đề bài.

## 1.1 Bối cảnh

Một hộ gia đình ở Việt Nam trả tiền điện theo biểu giá bậc thang. Càng dùng nhiều, mỗi kWh càng đắt. Hóa đơn đến cuối kỳ, một con số duy nhất, không cho biết thiết bị nào gây ra phần lớn chi phí và không cho biết ngày nào dùng bất thường. Muốn tiết kiệm, hộ phải biết cái gì đang tốn điện trước khi hóa đơn về.

Biểu giá cũng thay đổi theo văn bản của Bộ Công Thương. Cơ sở dữ liệu của WattPrint giữ ba phiên bản biểu giá, mỗi phiên bản có ngày hiệu lực riêng.

| Phiên bản | Hiệu lực từ | Số bậc | VAT |
|---|---|---|---|
| Quyết định 1279/QĐ-BCT | 10/05/2025 | 6 | 8% |
| Quyết định 2892/QĐ-BCT | 01/11/2026 | 5 | 8% |
| Quyết định 2892/QĐ-BCT, giá giữ nguyên | 01/01/2027 | 5 | 10% |

Nguồn: bảng `tb_tariff_version` và `tb_tariff_tier`, mô tả trong `docs/database/design.md`. Một kỳ hóa đơn vắt qua ngày đổi giá được chia theo số ngày của từng đoạn, mỗi đoạn dùng bậc giá và VAT riêng (`app/modules/billing/services/bill.py`, hàm `_parts` và `_scaled`).

## 1.2 Bài toán cần giải

WattPrint đọc công suất từ công tơ tổng của hộ, rồi giải bốn bài toán.

| Bài toán | Cách WattPrint giải | Thành phần chính |
|---|---|---|
| Biết hộ đang dùng bao nhiêu điện, ngay lúc này và theo thời gian | Nhận số đo công suất, tổng hợp theo phút, giờ, ngày, đẩy điểm mới qua luồng SSE | api, TimescaleDB |
| Biết thiết bị nào dùng bao nhiêu | Tách điện năng theo thiết bị từ công tơ tổng (NILM, non-intrusive load monitoring) bằng mô hình học máy chạy trên CPU | nilm |
| Biết hóa đơn cuối kỳ sẽ là bao nhiêu và khi nào bất thường | Tính hóa đơn theo bậc giá, dự báo cuối kỳ, so với mức dùng kỳ vọng, gửi cảnh báo và thư | insight |
| Hỏi bằng lời và nhận câu trả lời có số liệu thật | Trợ lý Wappi gọi công cụ tính toán, mô hình ngôn ngữ chỉ lập kế hoạch và diễn đạt, mọi con số đến từ SQL hoặc dịch vụ tính | api, Text2SQL, OpenRouter |

Nguyên tắc chung: con số (kWh, đồng) do SQL và mã tính, không do mô hình ngôn ngữ nghĩ ra. Mỗi lần gọi công cụ lưu lại câu SQL và đơn vị của từng con số (`ai.ai_tool_call`).

## 1.3 Người dùng và tác nhân

| Tác nhân | Là ai | Quyền chính |
|---|---|---|
| Khách vãng lai | Người mở trang giới thiệu, chưa đăng nhập | Xem trang giới thiệu, chọn xem nhà demo |
| Khách demo | Tài khoản Keycloak tạo tự động, sống 24 giờ | Chỉ đọc nhà demo (vai trò `viewer`) |
| Chủ nhà (`owner`) | Người đăng nhập, sở hữu một nhà | Sửa nhà, mời thành viên, xóa lịch sử, xóa tài khoản |
| Thành viên (`member`) | Người vào nhà bằng mã mời | Xem số liệu theo mức chi tiết chủ nhà đặt (`full` hoặc `daily`) |
| Người xem (`viewer`) | Tài khoản thật xem một nhà demo | Chỉ đọc, mọi thao tác ghi bị từ chối |
| Quản trị (`admin`) | Vai trò realm của Keycloak | Chỉ một endpoint liệt kê người dùng |
| Người vận hành | Nhóm phát triển | Quản trị agent Text2SQL, nhận cảnh báo Telegram |
| Tiến trình hệ thống | replay, insight, nilm | Nạp số đo, tính toán nền |

Quyền trong một nhà không phải vai trò Keycloak. Nó là một dòng ở bảng `tb_home_member` gồm hai cột: `role` (`owner`, `member`, `viewer`) và `detail` (`full`, `daily`). Mỗi người dùng chỉ có một dòng, do ràng buộc `uq_home_member_user_id` (xem `alembic/versions/public/20261101_7a91e4d2b6c8_initial_home_module.py:159`).

## 1.4 Phạm vi của hệ thống đang chạy

Báo cáo mô tả hệ thống như nó tồn tại ngày 02/12/2026. Hai điểm hẹp hơn mong đợi cần nêu ngay.

| Điểm | Thực tế | Bằng chứng |
|---|---|---|
| Không có số đo thật từ công tơ | Không có endpoint tạo nhà, gắn công tơ hay nhận số đo. Nhà chỉ có từ script `scripts/seed_demo_homes.py`. Nguồn số đo duy nhất là tiến trình `replay` phát lại bộ dữ liệu REFIT mỗi 5 giây, theo đồng hồ thật | `/openapi.json` chỉ có `GET` và `PATCH` cho `/homes/current`, nhóm `/demo`, không có `POST /homes` |
| Ba nhà demo | `GET /api/v1/demo/homes` trả 3 nhà, khóa `2`, `5`, `101` | Gọi trực tiếp API ngày 02/12/2026 |
| Ứng dụng di động mới là khung | Ba tab Home, Devices, Energy dùng dữ liệu giả. Ứng dụng chỉ gọi thật một endpoint, `GET /users/me`, cùng Keycloak | `docs/work/2026-12-02-docs-rebuild/audit/clients.md` |
| Giọng nói tạm dừng | Hai tuyến `/copilot/voice/transcribe` và `/copilot/messages/{id}/speech` còn trong OpenAPI nhưng trả 503 `voice_unavailable` | `app/modules/copilot/utils/exceptions.py:10` |

Vì vậy bài toán nghiệp vụ mà hệ thống chứng minh được là: **với một nhà đã có số đo, phân tích, tính tiền, cảnh báo và trả lời câu hỏi cho các thành viên của nhà đó, đúng quyền riêng tư**. Phần đăng ký nhà mới và nhận số đo thật là việc chưa làm.

## 1.5 Các luồng nghiệp vụ

Bảng dưới liệt kê các luồng backend có trong mã. Cột "Qua nhiều thành phần" đánh dấu luồng đi qua từ hai thành phần độc lập trở lên, dùng cho yêu cầu số 6.

| Mã | Luồng | Kích hoạt | Qua nhiều thành phần | Nguồn |
|---|---|---|---|---|
| B1 | Đăng nhập, tạo hồ sơ lần đầu | Gọi API với token Keycloak | Keycloak, api | `app/modules/auth/dependencies.py:39-46` |
| B2 | Tạo khách demo | `POST /demo/homes/{key}/guest` | api, Keycloak | `app/modules/auth/services/demo.py:228-260` |
| B3 | Tài khoản thật xem nhà demo | `POST /demo/homes/{key}/view` | api | `demo.py:104-131` |
| B4 | Nạp số đo | Tiến trình replay mỗi 5 giây | replay, TimescaleDB | `scripts/replay_refit.py` |
| B5 | Tách điện năng theo thiết bị | Worker nilm mỗi 60 giây | nilm, TimescaleDB | `app/modules/nilm/worker.py` |
| B6 | Bảng điều khiển trực tiếp | `/energy/overview`, `/series`, `/stream` | api | `app/modules/energy/routes/dashboard.py:24-102` |
| B7 | Hóa đơn, dự báo, bậc giá | `/billing/*`, job `bills` và `forecasts` | api, insight | `app/modules/billing/services/bill.py` |
| B8 | Cảnh báo bất thường | Job `alerts` mỗi 5 phút | insight | `app/modules/insight/worker.py:35` |
| B9 | Phản hồi cảnh báo | `PATCH /insights/alerts/{id}` | api | `app/modules/insight/routes/alerts.py` |
| B10 | Theo dõi theo ngưỡng người dùng | `POST /insights/watches` | api, insight, Text2SQL | `app/modules/insight/services/watches.py` |
| B11 | Kế hoạch tiết kiệm | `POST /insights/plans` | api, insight | `app/modules/insight/routes/plans.py` |
| B12 | So sánh với nhà tương tự | `GET /insights/cohort` | api, insight | `app/modules/insight/worker.py:34` |
| B13 | Chat Wappi | `POST /copilot/chat` | api, OpenRouter, Text2SQL | `app/modules/copilot/routes/copilot.py:44-67` |
| B14 | Câu hỏi dữ liệu tự do | Công cụ `query_data` | api, Text2SQL, TimescaleDB | `app/modules/copilot/services/tools.py:809` |
| B15 | Tra cứu văn bản pháp luật | Công cụ `search_documents` | api, OpenRouter (embedding) | `tools.py:885` |
| B16 | Quản lý hội thoại, chấm điểm câu trả lời | `/copilot/conversations` | api | `copilot.py:70-128` |
| B17 | Đồng ý và minh bạch dữ liệu gửi ra ngoài | `PUT /users/me/consents/{purpose}` | api | `app/common/outbound.py` |
| B18 | Chia sẻ nhà bằng mã mời | `POST /homes/current/invites`, `POST /homes/invites/accept` | api | `app/modules/home/services/members.py:46-168` |
| B19 | Quyền riêng tư: mức chi tiết, xóa lịch sử | `GET /homes/current/privacy`, `DELETE /homes/current/history` | api | `app/modules/home/services/home.py:78-112` |
| B20 | Xóa tài khoản | `DELETE /users/me` | api, TimescaleDB, Keycloak | `app/modules/auth/services/account.py:22-73` |
| B21 | Thời tiết | `GET /energy/weather` | api, OpenWeather | `app/modules/energy/services/weather.py` |
| B22 | Cảnh báo vận hành cho người bảo trì | Job `nilm_lag`, đánh giá kém câu trả lời | insight hoặc api, Telegram | `app/common/notify.py` |

Ba luồng có xử lý lỗi giữa chừng được phân tích ở chương 4: B2 (tạo khách demo), B20 (xóa tài khoản) và B13 (chat Wappi).

## 1.6 Quy tắc nghiệp vụ

Hệ thống có chín nhóm quy tắc, mỗi nhóm trả một mã lỗi riêng khi từ chối. Đề bài yêu cầu tối thiểu năm.

| # | Quy tắc | Mã HTTP và mã lỗi | Nguồn |
|---|---|---|---|
| R1 | Mỗi người chỉ thuộc một nhà. Nhập mã mời khi đã có nhà bị từ chối | 409 `already_has_home` | `app/modules/home/services/members.py:95` |
| R2 | Người xem không ghi vào trạng thái chung của nhà | 403 `home_read_only` | `app/modules/home/dependencies.py:27` |
| R3 | Thành viên mức `daily` không xem số liệu mịn hơn ngày | 403 `detail_restricted` | `app/modules/home/dependencies.py:37`, `app/modules/energy/routes/dashboard.py:64` |
| R4 | Chỉ chủ nhà sửa nhà, mời thành viên, xóa lịch sử. Nhà demo không nhận thành viên và không xóa được lịch sử | 403 `home_owner_required`, 403 `demo_home_read_only` | `app/modules/home/services/home.py:41,96-99`, `members.py:43,49` |
| R5 | Mã mời sống 7 ngày. Thử sai tối đa 10 lần trong 15 phút. Khách demo không vào nhà | 404 `invite_invalid`, 429 `invite_rate_limited`, 403 `guest_cannot_join` | `members.py:31-32,60,67,81` |
| R6 | Chủ nhà còn thành viên khác thì không xóa được tài khoản | 409 `home_has_members` | `app/modules/auth/services/account.py:34-40` |
| R7 | Khách demo sống 24 giờ. Tối đa 500 khách cùng lúc, 20 khách mỗi phút, 5 khách mỗi người truy cập | 503 `demo_full`, 429 `demo_rate_limited`, 403 `demo_forbidden` | `demo.py:44-47,65,233,247` |
| R8 | Tài khoản thật đã là thành viên thì không chuyển sang xem nhà demo | 409 `demo_not_for_members` | `demo.py:128` |
| R9 | Phải đồng ý trước khi gửi dữ liệu ra AI, chỉ khi bật `CONSENT_ENFORCED` (mặc định tắt) | 403 `consent_required` | `app/common/outbound.py:37,100-102`, `app/config.py:87` |

Bổ sung: chat Wappi bị giới hạn 20 câu hỏi mỗi người mỗi phút, vượt thì trả 429 `copilot_rate_limited` kèm tiêu đề `Retry-After: 60` (`app/modules/copilot/services/conversations.py:14,44`).

Lý do của từng quy tắc, để giải thích khi vấn đáp.

| Quy tắc | Lý do |
|---|---|
| R1 | Số đo thuộc về một hộ. Cho một người thuộc nhiều nhà làm mọi truy vấn phải chọn nhà và làm lộ chéo dữ liệu. Ràng buộc nằm ở cơ sở dữ liệu nên hai tab trình duyệt không vượt được |
| R2, R4 | Nhà demo là dữ liệu dùng chung. Khách không được sửa tên, mời người lạ hay xóa lịch sử của nó |
| R3 | Mức chi tiết quyết định mức riêng tư. Số liệu theo giờ và theo phút cho biết giờ người ở nhà đi ngủ hoặc vắng nhà. Chủ nhà chọn mức cho từng thành viên |
| R5 | Mã mời 10 ký tự chỉ lưu dạng băm. Giới hạn số lần thử chặn dò mã |
| R6 | Xóa chủ nhà khi còn người khác sẽ xóa nhà của họ. Từ chối là lựa chọn an toàn hơn |
| R7 | Mỗi khách là một tài khoản Keycloak thật. Không giới hạn thì endpoint công khai này làm đầy danh bạ danh tính |
| R9 | Số đo điện suy ra thói quen sinh hoạt. Gửi cho nhà cung cấp mô hình ngôn ngữ cần đồng ý rõ ràng, và mỗi lần gửi được ghi lại (`tb_outbound_log`, không ghi nội dung) |

## 1.7 Yêu cầu phi chức năng liên quan

| Yêu cầu | Biểu hiện trong hệ thống |
|---|---|
| Quyền riêng tư | Dữ liệu cá nhân (điện thoại, số căn cước, email, số thẻ) bị thay bằng nhãn trước khi lưu hoặc gửi cho mô hình (`app/modules/copilot/services/privacy.py`). Câu hỏi tiêm lệnh bị từ chối, câu hỏi có hại bị lọc (`guard.py`). Mức chi tiết gửi cho AI mặc định là `daily` (`app/config.py:84`) |
| Cô lập dữ liệu giữa các nhà | Mọi truy vấn có điều kiện nhà của người gọi. Wappi đọc qua các view `copilot_ro` chỉ trả dòng khi có token phạm vi 5 phút, nếu không trả 0 dòng |
| Số liệu đúng | Phút thiếu số đo tính 0 Wh, không nội suy. Hóa đơn có độ phủ dưới 95% mang trạng thái `partial` |
| Chịu lỗi của dịch vụ ngoài | Mọi lời gọi ra ngoài có timeout. Chi tiết ở chương 4 |
| Dựng lại được | Cơ sở dữ liệu dựng từ volume rỗng bằng `alembic upgrade head`, 58 tệp revision, một head `b7d3e1a9c625` |

## 1.8 Đối chiếu yêu cầu số 1

| Đề bài đòi | Hệ thống | Kết luận |
|---|---|---|
| Nêu rõ bài toán | Mục 1.1, 1.2 | Có |
| Nêu rõ người dùng | Mục 1.3 | Có |
| Ít nhất 5 quy tắc nghiệp vụ | Chín nhóm quy tắc R1 đến R9 ở mục 1.6, mỗi nhóm có mã lỗi và nguồn mã | Có |

Phần đánh giá tổng hợp nằm ở chương 6.
