# Plan M3

Mỗi bước một brief implementer (≤150 lệnh), chỉ chạy file test bị đụng, một commit riêng. Full suite một lần ở cuối M3. **Standards:** `.claude/rules/auth.md`, `.claude/rules/copilot.md` (khi đụng chat), AGENTS.md (token budget), layout `services/<name>/`, `check_boundaries` cấm import chéo service.

| Bước | Việc | Chứng minh |
|---|---|---|
| 3.1a | `services/account`: package, settings, database, main, health; chuyển auth (models, services, routes, authz, internal, demo) và membership (models, members.py, routes invites/members) từ core; test chuyển sang `services/account/tests` | test account xanh; `check_boundaries` + `check_ownership` ok |
| 3.1b | Tách core: header-only `get_membership`, `MembershipClient` có cache, `/internal/homes/{id}` ở core, `X-Home-Demo`, consumer `account.member.*` ở core, account phát sự kiện, gỡ `User/HomeMember/HomeInvite` khỏi core | test core + contract xanh |
| 3.1c | Hạ tầng: Dockerfile account, compose, Envoy cluster và route, newman 14/14 qua gateway, `.claude/rules/auth.md`, README service | `docker compose up -d`, newman, test contract Envoy |
| 3.2 | `erase` ở energy (202, nền) và copilot trong core, `tb_idempotency`, `tb_erased_home` (migration) | gọi hai lần = một lần; test migration |
| 3.3 | `tb_deletion_saga`, `DELETE /users/me` 204/202, tác vụ quét, compensation, 409 | 5 kịch bản của target 10 M3.3 |
| 3.4 | `tb_guest_provision`, `ORPHAN`, quét, `account.guest.expired` | Keycloak tắt → ORPHAN → dọn |
| 3.5 | Gỡ SQL chéo còn lại, baseline ownership mới, debt | `check_ownership` giảm |

Web chấp nhận 202: ghi nợ vào `../wattprint-nextjs/docs/debt.md` (không sửa repo web).
Review: R1 Opus chỉ đưa spec, R2 Sonnet có phạm vi, sau full suite.
