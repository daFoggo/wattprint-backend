# Spec M3: account tách service, erase, saga xóa tài khoản

Lane L (auth, xóa dữ liệu, migration). Nguồn: [target.md](../../system/architecture/target.md) mục 3, 4, 7.2, 7.3, 10 (M3); user giao quyền quyết. Base: `git rev-parse` đầu M3 (ghi ở review.md).

## Yêu cầu
1. **Service account** `services/account/account_service` là tiến trình riêng (settings riêng, `/health`, Dockerfile, compose, cụm Envoy). Sở hữu mã và ORM của `tb_users`, `tb_consent`, `tb_home_member`, `tb_home_invite` và mọi route: `/users/*`, `/demo/*`, `/homes/invites/accept`, `/homes/current/{invites,members,membership}`, `/internal/authz`, `recipients`, `recipient`. Envoy: ext_authz và các route này đi tới account; phần còn lại vẫn tới `api` (core). Cho đến M5 account và core dùng chung một database vật lý; ORM của account không có FK sang `tb_home` (cột id thường), cây alembic vẫn ở core (đến M5.1).
2. **Core không còn `User`, `HomeMember`, `HomeInvite`.** Danh tính chỉ từ header gateway (bỏ nhánh đọc DB trong `get_membership`). Chỗ core cần chi tiết thành viên khác (`watches.py`, `plans.py`, SSE `dashboard.py`, `chat.py`) gọi account `GET /internal/users/{id}/membership?home_id=` qua `ServiceClient`, cache 30 s, **đóng khi lỗi** (coi là `daily`). `is_demo_home` ở core đọc `X-Home-Demo`. Account đọc hồ sơ nhà qua core `GET /internal/homes/{id}` (hồ sơ + `ai_detail`).
3. **Sự kiện thành viên:** account phát `account.member.removed` và `account.member.changed` qua outbox cùng giao dịch; core có hai consumer (energy: `forget_member`/`forget_fine_watches`; copilot: `delete_all_conversations`), idempotent qua inbox. Lời gọi trực tiếp cũ (`members.py` lazy import) bị gỡ.
4. **erase:** `POST /internal/users/{id}/erase` ở energy, copilot (hai tiền tố nội bộ trong core đến M4: `/internal/energy`, `/internal/copilot`), notification (đã có). Body `{home_id?, owner_alone}`, `Idempotency-Key = <saga_id>:<service>`, lần gọi lại cho cùng kết quả. Energy trả 202 và xóa như tác vụ nền (nhà, số đo, `ai.dim_*`, `tb_ingest_batch`, meter về nobody, `tb_erased_home` khi `owner_alone`); copilot xóa hội thoại và sổ gửi ra ngoài của người đó.
5. **Saga xóa tài khoản** (mục 7.2): `tb_deletion_saga` ở account, các bước 0-6, `DELETE /users/me` chờ tối đa 8 s rồi 204 hoặc 202 + `saga_id`; tác vụ quét 60 s gửi lại saga treo quá 2 phút (hai mốc từ biến môi trường). Energy trả 4xx rõ ràng → `COMPENSATED` (bật lại người dùng, mở lại lời mời). Nhận mời khi đang xóa → 409 `home_closing`; đã có saga → 409 `account_deleting`; còn thành viên khác → 409 `home_has_members`.
6. **Khách demo** (mục 7.3): `tb_guest_provision` (username ghi trước khi gọi Keycloak), hoàn tác ngược khi lỗi, `ORPHAN` được quét xóa theo username (404 là thành công); khách hết hạn → `EXPIRING`, phát `account.guest.expired` (energy, copilot, notification gọi cùng `erase`), xóa Keycloak, xóa dòng.
7. **Gỡ SQL chéo** (3.5): `account.py:43-47` (đã thuộc erase của energy), `outbound.py:79,91` (đồng ý qua header hoặc `recipients`), `_is_demo_home`. `check_ownership` của account không tăng; baseline FK/SQL/import giảm hoặc giữ, ghi số mới.

## Areas of concern
- Nhận diện nhà demo: hôm nay do email chủ nhà trong `demo_home_entries()`; account tính được từ bảng của nó, nhưng `X-Home-Demo` phải đúng cho mọi route core.
- Cache membership 30 s: thành viên bị hạ mức vẫn thấy mịn tối đa 30 s trên luồng SSE đang mở (route mới bị `ext_authz` chặn ngay).
- Saga: energy đã commit nhưng trả 503 (thử lại phải thấy trạng thái, không xóa nhầm); Keycloak chết; hai saga cùng người; chết giữa hai bước.
- Quyền riêng tư: `erase` xóa hết dữ liệu cá nhân ở mọi service; không còn đường xóa nhà nào khác (kiểm).
- Tests: toàn bộ test thành viên/auth chuyển sang account; fixture `make_member` ghi DB trực tiếp; core dùng header.
- Nhánh DB của `get_membership` bị xóa: mọi test core cần danh tính gateway.
