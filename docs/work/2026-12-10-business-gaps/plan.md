# Chín lỗi nghiệp vụ Implementation Plan

> **For agentic workers:** build inline theo `sdlc`. Người dùng giao quyết định, không dừng ở cổng duyệt, không commit.

**Goal:** chín mục R1, R3 đến R10 trong spec chạy đúng, có test cho phần có logic.

**Architecture:** sửa tại chỗ trong từng service và dashboard. Không thêm API, không migration.

**Tech Stack:** FastAPI, pytest, Next.js, Vitest.

**Spec:** [spec.md](spec.md)

## Global Constraints

- Không đổi hợp đồng API ngoài việc `GET /internal/users/{id}/recipient` thêm khóa `detail`.
- Chữ trên giao diện có cả `vi` và `en`.
- Base: fastapi `5b47d29952f778e9c847bfa29823dcdbb59cf777`, nextjs `ed21c8f9d8b843ee81ecd795e47fb55f93c72ae4`.

## Review Focus

- Thư đã xếp hàng trước khi triển khai không có khóa `generic`: vẫn gửi được.
- Người rời nhà giữa lúc xếp hàng và lúc gửi: vẫn bị bỏ qua.
- Lỗi 503 không phải `energy_*` khi nhận lời mời: vẫn ném lỗi.
- Lưu cài đặt khi chỉ một phần thay đổi: không báo "lưu một phần".
- `forget_user` không xóa khóa idempotency của người khác.

---

### Task 1: Email theo mức chi tiết hiện tại (R1)

**Files:** `account/account_service/routes/internal.py`, `notification/notification_service/services/sender.py`; test `notification/tests/test_sending.py`, `account/tests/test_internal_routes.py`.

**Interfaces:** recipient trả thêm `detail: str | None`. Payload thư con mức hourly thêm `generic: {subject, body}`.

- [ ] Test: member hourly, `expand_parents`, đổi `detail="daily"`, `deliver`, thư là bản chung, không có tên thiết bị. Thấy fail.
- [ ] Sửa, chạy lại cho pass. Thêm assert `detail` ở test recipient.

### Task 2: Xóa khóa gửi thử (R6)

**Files:** `notification/notification_service/services/consumers.py`; test `test_sending.py::test_a_guest_expiry_erases_their_rows_once`.

- [ ] Test: chèn `tb_idempotency` khóa `{uid}:k` và `{other}:k`, sau `on_guest` chỉ còn khóa của `other`. Thấy fail rồi sửa.

### Task 3: Dashboard (R3, R5, R7)

**Files:** `features/home/actions.ts`, `features/insight/actions.ts`, `devices/[id]/page.tsx`, `messages/{vi,en}/{home,insight}.json`; test `features/home/__tests__/actions.test.ts`, `features/insight/__tests__/watches.test.ts`.

- [ ] R3 test: `acceptInvite` ném `ApiError(503, code energy_unavailable)` thì `redirect` được gọi. 503 code khác vẫn ném.
- [ ] R7 test: `needs_hourly` trả đúng khóa `errors.needs_hourly`.
- [ ] R5: truyền `onSeen`, `onFeedback` là `undefined` khi `viewer`, như trang cảnh báo. Không có test, kiểm trên app.

### Task 4: Diện tích, landing, chú thích (R8, R9, R10)

**Files:** core `schema_home.py`, `jobs.py`, `scripts/replay_refit.py`; dashboard `features/home/schemas.ts`; `apps/web/components/landing/structured-data.tsx`.

- [ ] R9 test: PATCH `floor_area_m2: 0.5` trả 422; dashboard schema từ chối `0.5`. Thấy fail rồi sửa thành tối thiểu 1.
- [ ] R8, R10: sửa chữ.

### Task 5: Verify, docs, review

- [ ] Toàn bộ test backend trên stack, `verify` của hai repo, sdlc verifier, review R1.
- [ ] Cập nhật `docs/business`, chạy bộ kiểm docs.
