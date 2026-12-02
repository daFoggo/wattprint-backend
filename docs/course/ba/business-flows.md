# Luồng nghiệp vụ WattPrint

Doc này cho môn BA: ai làm gì trong WattPrint, và luồng nào của client gọi luồng nào của backend. Mọi luồng dưới đây có trong code ngày 2026-12-02. Luồng chưa làm nằm ở mục "Khoảng trống". Mã lỗi và con số của từng quy tắc nằm ở [soa/requirement-map.md](../soa/requirement-map.md).

Quy ước: **B** là luồng backend (B1 đến B23), **C** là luồng client (C1 đến C15). Trong bảng, đường dẫn có tiền tố `web:` nằm trong repo wattprint-nextjs, `expo:` trong wattprint-expo, `agent:` trong wattprint-agent.

## Tác nhân và luồng

![Khách vãng lai xem landing, đăng nhập hoặc xem nhà demo; người dùng đã đăng nhập chuyển sang nhà demo qua backend](../../diagrams/ba-flows-access.svg)

*Hình 1. Truy cập: khách và người dùng.*

![Bốn màn hình của thành viên gọi bốn luồng backend: bảng điều khiển, hóa đơn, cảnh báo và chat Wappi](../../diagrams/ba-flows-member-views.svg)

*Hình 2. Thành viên và người xem.*

![Chủ nhà chia sẻ nhà, người dùng xóa tài khoản, job hệ thống nạp số đo, chạy NILM và cảnh báo, người vận hành quản trị agent](../../diagrams/ba-flows-owner-system.svg)

*Hình 3. Chủ nhà, xóa tài khoản và việc nền.*

## Luồng backend

| # | Luồng | Kích hoạt | Nguồn |
|---|---|---|---|
| B1 | Đăng nhập, tạo hồ sơ lần đầu | gọi API với token Keycloak | `app/modules/auth/dependencies.py:39-46` |
| B2 | Khách demo | `POST /demo/homes/{key}/guest` kèm `X-Demo-Secret` | `app/modules/auth/services/demo.py:228-260` |
| B3 | Tài khoản thật xem nhà demo | `POST /demo/homes/{key}/view` | `app/modules/auth/services/demo.py:104-131` |
| B4 | Số đo vào | container `replay` mỗi 5 giây (nhà demo) | `scripts/replay_refit.py`, `app/modules/ops/services/ingest.py:47-60` |
| B5 | Tách điện năng theo thiết bị (NILM) | worker `nilm` mỗi 60 giây | `app/modules/nilm/worker.py:93-128` |
| B6 | Bảng điều khiển trực tiếp | `/energy/overview`, `/series`, `/stream` | `app/modules/energy/routes/dashboard.py:24-102` |
| B7 | Hóa đơn, dự báo, bậc giá | `/billing/*`, job `bills` và `forecasts` | `app/modules/billing/services/bill.py`, `app/modules/insight/worker.py:30,33` |
| B8 | Cảnh báo bất thường | job `alerts` mỗi 5 phút | `app/modules/insight/worker.py:35` |
| B9 | Phản hồi cảnh báo | `PATCH /alerts/{id}`, `POST /alerts/{id}/feedback` | `app/modules/insight/routes/alerts.py:63,75` |
| B10 | Watch (ngưỡng của người dùng) | `POST /insights/watches` hoặc công cụ Wappi | `app/modules/insight/routes/watches.py:26` |
| B11 | Kế hoạch tiết kiệm | `POST /insights/plans` | `app/modules/insight/routes/plans.py:35` |
| B12 | So sánh với nhà tương tự | `GET /insights/cohort` | `app/modules/insight/worker.py:34` |
| B13 | Chat Wappi | `POST /copilot/chat` | `app/modules/copilot/routes/copilot.py:53` |
| B14 | Câu hỏi dữ liệu tự do | công cụ `query_data` | `app/modules/copilot/services/tools.py:809` |
| B15 | Tra cứu văn bản pháp luật | công cụ `search_documents` | `app/modules/copilot/services/tools.py:885` |
| B16 | Quản lý hội thoại, chấm điểm câu trả lời | `/copilot/conversations` | `app/modules/copilot/routes/copilot.py:70-128` |
| B17 | Đồng ý và minh bạch dữ liệu gửi ra ngoài | `PUT /users/me/consents/{purpose}`, `GET /users/me/outbound` | `app/common/outbound.py` |
| B18 | Chia sẻ nhà bằng mã mời | `POST /homes/current/invites`, `POST /homes/invites/accept` | `app/modules/home/services/members.py:46-168` |
| B19 | Quyền riêng tư: mức chi tiết, xóa lịch sử | `GET /homes/current/privacy`, `DELETE /homes/current/history` | `app/modules/home/services/home.py:78-112` |
| B20 | Xóa tài khoản | `DELETE /users/me` | `app/modules/auth/services/account.py:22-73` |
| B21 | Thời tiết | `GET /energy/weather` | `app/modules/energy/services/weather.py` |
| B22 | Cảnh báo vận hành tới người bảo trì | job `nilm_lag`, đánh giá kém câu trả lời | `app/modules/insight/worker.py:40`, `app/common/notify.py` |
| B23 | Quản trị agent text2sql | người vận hành dùng giao diện của agent | `agent:backend/main.py:62-72` |

## Luồng client và luồng backend tương ứng

| Luồng client | Tác nhân | Luồng backend | Ghi chú | Nguồn client |
|---|---|---|---|---|
| C1 Landing, nút kêu gọi | khách vãng lai | không có | nội dung tĩnh | `web:apps/web/app/[locale]/page.tsx` |
| C2 Đăng nhập Google hoặc email | người dùng | B1 | | `web:apps/dashboard/features/auth/actions.ts:46,50` |
| C3 Xem nhà demo bằng khách | khách vãng lai | B2 | | `web:apps/dashboard/features/auth/actions.ts:58` |
| C4 Xem demo từ tài khoản thật | người dùng | B3 | thành viên thật bị từ chối (409 `demo_not_for_members`) | `web:apps/dashboard/features/auth/actions.ts:82` |
| C5 Tổng quan, thống kê, thiết bị | owner, member, viewer | B6, B5, B8, B12, B21 | member mức daily chỉ thấy bucket ngày | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/page.tsx` |
| C6 Hóa đơn, dự báo | owner, member, viewer | B7 | | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/bill/page.tsx` |
| C7 Cảnh báo, watch | owner, member | B8, B9, B10 | viewer chỉ đọc (403 `home_read_only`) | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/alerts/page.tsx` |
| C8 Kế hoạch tiết kiệm | owner, member | B11 | viewer cũng tạo được kế hoạch của riêng mình | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/plan/page.tsx` |
| C9 Wappi | owner, member, viewer | B13 đến B17 | giọng nói tạm dừng (503 `voice_unavailable`) | `web:apps/dashboard/features/copilot/actions.ts:34` |
| C10 Cài đặt nhà, tùy chọn | owner | `GET,PATCH /homes/current`, `/users/me/preferences` | | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/settings/page.tsx` |
| C11 Quyền riêng tư, thành viên | owner, member | B17, B18, B19 | | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/settings/privacy/page.tsx` |
| C12 Xóa tài khoản | người dùng | B20 | còn thành viên thì bị từ chối (409 `home_has_members`) | `web:apps/dashboard/features/auth/actions.ts:110` |
| C13 Đăng xuất, hết phiên | người dùng | B1 | | `web:apps/dashboard/features/auth/actions.ts:133`, `web:apps/dashboard/app/auth/expired/route.ts` |
| C14 Mobile: đăng nhập, hồ sơ | người dùng | B1 (`/users/me`) | chỉ Google (`kc_idp_hint: 'google'`) | `expo:src/lib/auth-client.ts:40` |
| C15 Mobile: tab dữ liệu giả | người dùng | không có | khoảng trống: số liệu lấy từ `mock-data` | `expo:src/features/energy/hooks/use-energy-summary.ts:1` |
| (không có giao diện) | job hệ thống, vận hành | B4, B5, B22, B23 | | bảng backend |
| (chưa làm) | owner | tạo nhà, gắn công tơ, nhận số đo thật | khoảng trống | xem cuối doc |

## Ba luồng khó

### B13: chat Wappi

![Một lượt chat Wappi: API kiểm tra đồng ý và lưu câu hỏi, gọi LLM song song với bộ lọc, lặp tối đa 4 vòng gọi công cụ rồi stream câu trả lời](../../diagrams/ba-b13-wappi-chat.svg)

*Hình 4. B13, một lượt chat Wappi.*

Nguồn: `app/modules/copilot/routes/copilot.py:53-67`, `app/modules/copilot/services/chat.py:25,308-473`, `app/modules/copilot/services/tools.py:809-850`. Guard hỏng thì câu hỏi vẫn đi qua; agent lỗi thì công cụ trả về lỗi và câu chat vẫn là 200.

### B18: chia sẻ nhà

![Chia sẻ nhà: chủ nhà tạo mã, thành viên nhập mã và vào nhà, bị từ chối nếu quá 10 lần mỗi 15 phút, mã sai hoặc đã có nhà](../../diagrams/ba-b18-home-share.svg)

*Hình 5. B18, chia sẻ nhà bằng mã mời.*

Nguồn: `app/modules/home/services/members.py:31-95,129`.

### B20: xóa tài khoản

![Xóa tài khoản: bị từ chối nếu thiếu khóa Keycloak hoặc chủ nhà còn thành viên, ngược lại xóa dữ liệu cục bộ rồi Keycloak, trả 204 hoặc 503 nếu Keycloak lỗi](../../diagrams/ba-b20-account-delete.svg)

*Hình 6. B20, xóa tài khoản.*

Nguồn: `app/modules/auth/services/account.py:22-73`. Dữ liệu cục bộ xóa trước để lần gọi lại không để dữ liệu cá nhân sau một tài khoản không đăng nhập được nữa.

## Quy tắc nghiệp vụ

| Quy tắc | Ảnh hưởng tới | Luồng |
|---|---|---|
| Một người một nhà | thành viên mới | B18, B3 |
| Viewer chỉ đọc | khách demo | B9, B10, B13 |
| Thành viên mức daily chỉ thấy số liệu theo ngày | member | B6, B13 |
| Chủ nhà mới sửa nhà, mời, xóa lịch sử | owner | B18, B19 |
| Mã mời 7 ngày, 10 lần thử mỗi 15 phút | thành viên mới | B18 |
| Chủ nhà còn thành viên không xóa được tài khoản | owner | B20 |
| Khách demo 24 giờ, tối đa 500 | khách vãng lai | B2 |
| Tài khoản thật đã là thành viên không chuyển sang nhà demo | người dùng | B3 |
| Đồng ý trước khi gửi dữ liệu cho AI (mặc định chưa ép buộc) | mọi người dùng Wappi | B13, B17 |

## Khoảng trống

| Khoảng trống | Bằng chứng |
|---|---|
| Không có endpoint tạo nhà, gắn công tơ hay nhận số đo thật. Nhà chỉ có từ `scripts/seed_demo_homes.py`; số đo duy nhất là `replay` phát lại REFIT. Luồng "đăng ký nhà mới" là chưa làm | `/openapi.json` chỉ có `GET,PATCH /homes/current` và nhóm `/demo`, không có `POST /homes` |
| Mobile chưa có dữ liệu thật ngoài hồ sơ | `expo:src/features/energy/hooks/use-energy-summary.ts:1` |
| Landing không gọi backend | C1 |
