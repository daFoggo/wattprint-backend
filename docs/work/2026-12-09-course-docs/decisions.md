# Quyết định đã chốt (2026-12-09)

Giang đã duyệt toàn bộ đề xuất. Reviewer coi các mục này là chuẩn, không xem là lỗi. Muốn đổi thì ghi quyết định mới ở cuối file này.

## 1. Quyết định kỹ thuật

| # | Chủ đề | Quyết định |
|---|---|---|
| D1 | Demo SOA một lệnh | `docker compose up` tự chạy đủ: `.env.example` dùng được, seed và `analytics_setup` chạy trong container init, dữ liệu mẫu đi kèm. Thêm `docker-compose.prod.yml` cho server (secrets thật, database ngoài, domain `*.ript.vn`, tắt cổng loopback). Chạy server: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up`. Kiểm trên máy sạch |
| D2 | Theme Keycloak | Build jar trong image (multi-stage), không dựa vào file bị gitignore |
| D3 | Bảng legacy account và copilot trong DB energy (`docs/debt.md:16`, hết hạn 2026-12-10) | Xóa bằng migration sau khi kiểm không còn code nào đọc, sao lưu trước |
| D4 | Khóa dịch vụ | Code đang có 4 khóa theo vai trò. Sửa `target.md §8` cho khớp, không đổi code |
| D5 | `uv.lock` chung | Sửa docs ngay. Thêm `uv sync --package` cho từng image nếu còn thời gian |
| D6 | Khóa dịch vụ sai | Giữ 401 |
| D7 | OpenAPI | Khai 503 và 504 ở các route gọi service khác; khai 4xx cho text2sql và 3 route khách demo của account |
| D8 | DLQ | Thêm script demo DLQ (poison message vào hàng chết, phát lại) |
| D9 | Timezone web | Chỉ giờ Việt Nam: một hằng và một helper, thay 18 chỗ hardcode, bỏ `calendar.timezone` khỏi docs |
| D10 | Guard component | Giữ, ghi docs là dự phòng khi thêm vai trò |
| D11 | Expo | Gỡ Pacer và TanStack Form. Giữ FlashList và victory-native. Nối API thật cho 6 domain mock ở đợt cuối, từng domain, bắt đầu từ domain web đã dùng |
| D12 | Quy trình git | Commit thẳng `main`, không nhánh, không PR. Author sửa lại sau bằng session rewrite author nếu cần |
| D13 | State toàn cục Web | Zustand chỉ cho state Wappi copilot (factory + provider theo `docs/client-state.md`, key theo user id). Sidebar, detail sheet giữ Context |
| D14 | Thư viện test Web | Được cài `jsdom`, `@testing-library/react`, `@testing-library/user-event`, `@vitest/coverage-v8` |
| D15 | Danh sách dài | Cảnh báo: phân trang phía server, trang trong URL. Lịch sử chat Wappi và danh sách thiết bị: virtualization. Dùng dữ liệu mô phỏng ≥200 dòng sinh bằng script seed. Báo cáo ghi rõ đây là dữ liệu mô phỏng và kèm lệnh chạy lại |

## 2. Việc làm theo mặc định, không cần hỏi

Sửa `retry_on: unavailable` của Envoy (không có tác dụng với HTTP) và lỗi half-open của breaker. Web: lọc messages i18n gửi xuống client (W7), tải lại hẳn trang sau khi xóa tài khoản để dọn dữ liệu chat cũ (W9). Expo: đánh dấu mọi dữ liệu là cũ khi vào nhà mới (M4), đọc mã lỗi `inactive_user`, `email_taken` thay vì so chuỗi tiếng Anh (M7), sửa lỗi `isGuest` ở `settings/notifications.tsx:40`, sửa mã `last_owner` ở `settings/home.tsx:180`. Đo LightGBM trước, chỉ chuyển sang threadpool nếu predict >50 ms. Sửa docs cho khớp code ở mọi chỗ loại B trong `audit/verify-*.md`.

## 3. Đề xuất đã sai, đừng làm lại

- Dùng `connection()` thay `io()`: sai. Quy tắc hiện tại đúng, `io()` cho Server Component, `connection()` cho Route Handler SSE (`docs/advanced-patterns.md:88-90`, `docs/data-fetching.md:28-31`).
- Đổi sang `"use cache: private"` + `updateTag` cho dữ liệu theo người dùng: sai. Code đọc tươi bằng `React.cache` và gọi `refresh()` vì private cache từng treo (`docs/data-fetching.md:32`). Sửa bốn docs nói ngược.
- Cache quyết định `ext_authz` trong Envoy: không tồn tại.
- Khóa dịch vụ "dùng chung một khóa": sai, đã có 4 khóa.
- Hai CSP gộp làm một: sai, hai CSP khác nhau có chủ ý. CSP không nonce là do PPR.

## 4. Quy trình (bắt buộc)

- Quy trình `sdlc`, `ponytail` mức `ultra`, `superpowers`. Lane L: intent, spec, plan, build, review. Plan nằm ở `plan.md` cùng thư mục này. `superpowers:subagent-driven-development` cho các gói độc lập, mỗi gói tối đa ~150 lượt công cụ. Tối đa 2 subagent chạy cùng lúc. Model theo vai trò: scout và runner Haiku, implementer Sonnet, planner và reviewer Opus.
- Review qua `sdlc:reviewer`, R1 đầy đủ, R2 và R3 theo phạm vi, tối đa 3 vòng mỗi gói. Reviewer ở ngữ cảnh mới, không nhận tóm tắt hay nhận định của người làm.
- Năm cổng: G1 phản biện plan trước khi code, G2 review từng gói, G3 `sdlc:verifier` dùng thử thật, G4 chạy lại bộ audit trên cây cuối rồi so với baseline, G5 chấm thử theo thang đề.
- Đo baseline trước khi sửa (bước 0): số vi phạm audit, số test, coverage (sau khi cài gói), Lighthouse, kết quả đo lỗi SOA, thời gian `docker compose up` trên máy sạch. Đo lại sau khi sửa. Kết quả thành bảng trước/sau dùng cho báo cáo.
- Chỉ commit khi Giang bảo, nhưng lần này đã cho phép: commit thẳng `main`, từng giai đoạn nhỏ. Không thêm dòng `Co-Authored-By`, "Generated with Claude" hay bất kỳ attribution nào vào commit hay PR. Chỉ commit file mình đổi.
- Văn phong: `docs/writing-standard.md` (kỹ năng `technical-writing`, rồi `unslop`). Mọi câu về hệ thống lấy từ mã hoặc dịch vụ đang chạy. Chỉ giữ bản mới nhất, không để bản cũ cạnh bản mới.
- Mỗi luận điểm kỹ thuật trong tài liệu có hai lớp bằng chứng: đường dẫn:dòng trong repo và link docs chính thức đã đọc thật. Không bịa URL.
- Mỗi con số trong báo cáo có một lệnh tái lập. Dữ liệu mô phỏng phải ghi rõ là mô phỏng.
- Sơ đồ trong tài liệu dùng kỹ năng `diagram-design`. Không dùng Playwright để kiểm UI (theo quy chuẩn dự án). Sau việc UI, chụp ảnh emulator hoặc trình duyệt cho Giang xem.
- Không khôi phục các tài liệu đã xóa (chương báo cáo SOA cũ, thư mục `build/` cũ).
- Máy Windows. Công cụ `Bash` có thể lỗi do thiếu `~/.claude/hooks/block-dangerous.py`; dùng PowerShell. Word cài sẵn; khi dùng Word COM, chạy từng lệnh riêng, không lồng PowerShell.

## 5. Còn thiếu

- Mã nhóm `<MãNhóm>` cho tên repo và bìa.
- Ngày nộp (hai môn).
- Trường/khoa trên bìa: đã có "Học viện Công nghệ Bưu chính Viễn thông, Viện KHKT Bưu điện" trong template.

## 6. Quyết định bổ sung sau G1 (2026-12-09, tự quyết theo ủy quyền của Giang)

| # | Chủ đề | Quyết định | Lý do |
|---|---|---|---|
| D16 | Theme Keycloak (thay D2) | Commit jar đã build vào `keycloak/providers/`, ghi lệnh tái tạo; không multi-stage | Mã nguồn theme ở repo NX, image FA không với tới mà vẫn clone sạch một repo |
| D17 | Danh sách dài (sửa D15) | Alerts phân trang server (thêm `offset`, `total`); virtualization chỉ cho lịch sử chat Wappi; không seed thiết bị giả | `.claude/rules/data.md`: số theo thiết bị chỉ từ NILM; đề chỉ cần một danh sách ≥200 dòng |
| D18 | Seed | Mỗi service seed dữ liệu của mình (alerts ở energy, chat ở copilot) | `check_ownership`: không ghi chéo DB |
| D19 | Demo env | `CONSENT_ENFORCED=true` trong bản demo | Postman và quy tắc `consent_required` cần bật |
| D20 | Web RBAC | Thêm ma trận quyền theo vai trò nhà ở `packages/auth` và một route chặn theo vai trò | Đề nhóm 6: chặn ở route và kiểm lại ở dữ liệu |
| D21 | Expo | Cắt đầu tiên khi thiếu thời gian; không chặn DOC/G4/G5 | Expo không nằm trong đề nào |
| D22 | Tổng số alerts | `GET /alerts` trả mảng như cũ, thêm `offset` và header `X-Total-Count` (không đổi thành envelope) | Client Web (`insight/server.ts`: `schemas.parse` mảng) và Expo parse mảng trần; header không làm vỡ client nào. Cũng khai: 503/504 chỉ ở route thật sự trả chúng (`upstream()` trong `wattprint_common.exceptions`); energy không có route nào, vì membership fail-closed và lỗi text2sql nằm trong kết quả công cụ; chat Wappi báo lỗi trong luồng SSE (HTTP vẫn 200) |
| D23 | Xóa tài khoản (W9) | Không tải lại trang (`window.location`) sau khi xóa tài khoản; không thêm code | `store.adoptUser(userId)` đã dọn: user khác vào thì store Wappi về `getInitialState()` (threads, activeId, consents, asking, reaction) và provider hủy request đang chạy. Test sẵn: `copilot/__tests__/store.test.ts` ("adoptUser ... empties it for another") và `copilot-provider.test.tsx` ("empties what one user held when another signs in", "drops a late answer of the previous user"), 9/9 xanh 2026-12-09. Trình duyệt chỉ còn store này giữ dữ liệu theo user (Sidebar và detail sheet là UI, không phải dữ liệu user) |
| D24 | loading.tsx | Không có `loading.tsx`; mỗi trang có skeleton `<Suspense>` theo từng ô (quyết định của Giang) | Bảo vệ ở `docs/course/web/render-strategy.md` (mục "Vì sao không dùng loading.tsx") |

- D25 (Giang, 2026-12-09): c?t Expo kh?i k? ho?ch. Gi? c�c commit EX-1..EX-3 d� c�, kh�ng n?i th�m domain, kh�ng vi?t b?ng y�u c?u cho Expo. B�o c�o tr�nh b�y web v� app d? th�ng tin nhu m?t ph?n c?a h? th?ng; ch? n�o app d?c API th?t (billing, thi?t b?) hay c�n mock th� ghi d�ng, kh�ng n�u b?ng ch?ng ch?y tr�n m�y.

- D26 (Giang, 2026-12-09): m� nh�m = m� l?p. Web: RIPT1411-20261-02, nh�m b�i t?p 05, repo n?p RIPT1411-20261-02_LTWNC_CuoiKy. SOA: INT1448-20261-01, nh�m b�i t?p 06. Thay m?i placeholder <M�Nh�m> b?ng c�c gi� tr? n�y.

- D27 (Giang, 2026-12-09): ng�y ghi trong b�o c�o l� 09/12/2026. Video Giang t? quay, kh�ng c?n k?ch b?n. T�n th�nh vi�n l?y t? docs/course/phan-cong.md. B�o c�o KH�NG ch?a ph?n ai tr? l?i c�u n�o khi v?n d�p; ph?n d� ch? ? demo-runbook.md (t�i li?u n?i b?).
