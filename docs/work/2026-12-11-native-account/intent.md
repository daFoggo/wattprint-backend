# Intent: account settings inside the app and the web

Record: none. Lane L (three repos: fastapi, nextjs, expo; `services/account/**`, `keycloak/realm/**`,
`envoy/**`, `packages/auth/**` are risky paths). Approval: the owner, 2026-12-11, "t đồng ý làm sao để native hết mức
có thể, cứ triển khai đi" (decisions delegated; this file and the spec stand approved by that line).

## Problem (owner's words)

"các phần settings tài khoản đều đang yêu cầu chạy ra ngoài để đăng nhập, xong lại sửa ở ngoài giao diện nào đó,
hoặc còn redirect tới cả trang keycloak … tập trung toàn bộ các tính năng liên quan tài khoản, cấu hình native luôn
trong app, web thay vì bị bắt đẩy ra ngoài"

## Outcome

Every account task that a standard allows runs on WattPrint's own screens, in the app and on the web: name, email,
password, sessions, forgot password, Google unlink, 2FA off, account deletion with a fresh check of identity. Only
sign-in, turning 2FA on and linking Google stay in the browser (RFC 8252, RFC 9700, Keycloak required actions).

## Touches

- `wattprint-fastapi`: account service (new routes, Keycloak Admin API client, OTP mail, audit table, migration),
  realm JSON and a script for the new admin client, Envoy route for the anonymous forgot-password call, docs.
- `wattprint-nextjs`: dashboard settings/account page, auth feature actions, i18n, sign-in page link.
- `wattprint-expo`: settings/account screens, profile feature, sign-in screen link, i18n.

## Constraints

- No password grant (ROPC) for checks; the browser stays the sign-in path.
- Secrets only in env; the new client secret never reaches the apps.
- Realm is never re-imported (new `sub` values break `tb_users`); the client is created on the running realm.
- Migrations are new revisions only.

## Open questions

None blocking; research `wattprint-expo/docs/work/2026-12-11-native-account/research.md` lists what is unverified
against Keycloak 26.2, which the build checks with integration tests against the running Keycloak.
