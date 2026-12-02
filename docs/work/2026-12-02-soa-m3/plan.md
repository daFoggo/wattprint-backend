# Plan M3

Mỗi bước một brief implementer (≤150 lệnh), chỉ chạy file test bị đụng, một commit riêng. Full suite một lần ở cuối M3. **Standards:** `.claude/rules/auth.md`, `.claude/rules/copilot.md` (khi đụng chat), AGENTS.md (token budget), layout `services/<name>/`, `check_boundaries` cấm import chéo service.

| Bước | Việc | Chứng minh |
|---|---|---|
| 3.1a | **Tách core tại chỗ** (core vẫn xanh): `get_membership` chỉ từ header gateway; `MembershipClient` (cache 30 s, đóng khi lỗi) cho `watches.py`, `plans.py`, `dashboard.py`, `chat.py`; `X-Home-Demo` thay `is_demo_home` ở core; core `GET /internal/homes/{id}`; account phát `account.member.*` qua outbox, hai consumer ở core thay lời gọi lazy trong `members.py`; core hết import `User`/`HomeMember`/`HomeInvite` ngoài auth và phần thành viên của home; fixture test core gắn header gateway | test core đụng tới xanh; `check_ownership` import giảm |
| 3.1b | `services/account`: package, settings, database, main, health; chuyển auth (models, services, routes, authz, internal, demo) và membership (models, members.py, routes invites/members) từ core; test chuyển sang `services/account/tests`; core hết mã này | test account xanh; `check_boundaries` + `check_ownership` ok |
| 3.1c | Hạ tầng: Dockerfile account, compose, Envoy cluster và route, newman 14/14 qua gateway, `.claude/rules/auth.md`, README service | `docker compose up -d`, newman, test contract Envoy |
| 3.2 | `erase` ở energy (202, nền) và copilot trong core, `tb_idempotency`, `tb_erased_home` (migration) | gọi hai lần = một lần; test migration |
| 3.3 | `tb_deletion_saga`, `DELETE /users/me` 204/202, tác vụ quét, compensation, 409 | 5 kịch bản của target 10 M3.3 |
| 3.4 | `tb_guest_provision`, `ORPHAN`, quét, `account.guest.expired` | Keycloak tắt → ORPHAN → dọn |
| 3.5 | Gỡ SQL chéo còn lại, baseline ownership mới, debt | `check_ownership` giảm |

Web chấp nhận 202: ghi nợ vào `../wattprint-nextjs/docs/debt.md` (không sửa repo web).
Review: R1 Opus chỉ đưa spec, R2 Sonnet có phạm vi, sau full suite.
