# Trạng thái chạy (cập nhật sau mỗi gói)

## Nạp lại sau compact hoặc /clear (làm đủ trước khi tiếp tục)

1. Đọc `START-PROMPT.md` (quy trình), `decisions.md` (kể cả mục 6), `plan.md` (kể cả mục "Sửa sau G1"), file này.
2. Gọi skill `sdlc:sdlc` (lane L). ponytail mức ultra. Gói code: `superpowers:subagent-driven-development`, brief tối đa 150 lượt công cụ, tối đa 2 subagent cùng lúc, luôn truyền `model` (implementer sonnet, reviewer opus, scout/runner haiku).
3. Trước khi sửa file: `node <plugin-root>/hooks/sdlc.mjs suggest <path>` hoặc đọc skill repo (`wattprint-nextjs:next-mono-base`, `wattprint-fastapi:fastapi`, `wattprint-base` cho Expo). Viết tài liệu: `technical-writing`, `unslop`; sơ đồ: `diagram-design`.
4. Bash tool hỏng (thiếu `block-dangerous.py`): dùng PowerShell.
5. Quota hết: đổi model ngay, ghi vào mục "Bàn giao" dưới đây, khi quota hồi thì model cũ làm nốt.

## Tiến độ

| Gói | Trạng thái | Commit |
|---|---|---|
| G1 | xong, plan đã sửa | |
| 0a baseline Web/Expo, WEB-1a | xong | NX 272c73c, FA 6f2e728 |
| 0a baseline FA (fault, predict, newman) | đang chạy | |

## Bàn giao

WEB-2 (2026-12-09), repo NX, commit 8963d6c, fead46b, 41e9ad0, 66de29b, 69f4342. Đã làm hết bốn mục; quyết định tự đưa ra:
- Zustand: store giữ dữ liệu (threads, loaded, activeId, reaction, consents, asking); fetch, stream và Server Action vẫn ở provider. "Key theo user id" làm bằng `adoptUser` (đổi user thì store rỗng, `CopilotUser` dưới `<Suspense>` ở layout), không remount, vì layout không được `await` session. Provider còn useMemo cho `panel` (có comment lý do).
- RBAC: bỏ hẳn `Role` và `Session.role` (realm role không cấp quyền gì), không chỉ bỏ ba tên. Quyền theo vai trò nhà ở `permissions.ts`; vai trò nhà lấy từ backend (`/homes/current`, thêm `detail` vào `HomeSchema` với default `full`). Route mới `/dashboard/settings/members` (chủ nhà), tab Nhà trỏ chủ nhà tới đó; `Members` tile vẫn hiển thị cho member và viewer. UserMenu hiện email thay cho nhãn vai trò. Không thêm e2e Playwright cho route mới (lệnh cấm).
- Hook: `usePaginatedList<T>`, `useDebouncedValue<T>` trong `apps/dashboard/hooks`, có test. WEB-3 chưa dùng.
- Chưa làm: `DetailSheet` dùng thêm một chỗ ngoài `add-alert.tsx` (không có chỗ hợp lý, không ép; cần thiết kế UI mới). Guard component: ghi ở docs/authentication.md là dự phòng (D10).
- `any`: không còn `any` do nhóm viết (chỉ `filter-bar.tsx` vendored). Thêm `errorCode()` thay 11 chỗ ép `error.body`.

## Thiếu, chờ Giang

Mã nhóm, ngày nộp hai môn, video demo.
