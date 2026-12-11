# Spec: native account settings (fastapi, nextjs, expo)

Intent: [intent.md](intent.md). Research: `wattprint-expo/docs/work/2026-12-11-native-account/research.md` (sources,
per-feature table). Written against Keycloak 26.2 (`docker-compose.yml`), the account service at `c86cb0c`, the web
dashboard and the expo app at their 2026-12-11 heads.

## What stays in the browser

Sign-in and sign-up (RFC 8252, RFC 9700: no password grant), turning 2FA on (`kc_action=CONFIGURE_TOTP`, Keycloak
required action), linking Google (`kc_action=idp_link:google`, Keycloak 26.3+), the link inside the forgot-password
mail. Everything else below is native.

## Backend (account service)

### Keycloak admin client

- New confidential client `wattprint-account-admin`, service account only, realm-management roles `manage-users` and
  `view-users`. Secret env `ACCOUNT_ADMIN_CLIENT_SECRET` (empty means the account routes below answer 503
  `account_admin_unavailable`, the same pattern as `DEMO_ADMIN_CLIENT_SECRET`).
- Created on the running realm by an idempotent script `keycloak/scripts/account-admin-client.sh` (kcadm inside the
  keycloak container), and added to `keycloak/realm/wattprint-realm.json` for fresh stacks. The realm is never
  re-imported.
- One module `account_service/services/keycloak_admin.py`: httpx, client-credentials token cached until expiry, a
  `MockTransport` hook for tests (as `services/demo.py` does). The deletion saga keeps its client.

### Step-up

A sensitive change needs a proof of a fresh identity check, sent as header `X-Step-Up: <token>`:

1. `POST /users/me/step-up` `{purpose}` → 202. Mails a 6-digit code to the account's verified email. Purposes:
   `password`, `email`, `unlink_google`, `totp_off`, `delete`.
2. `POST /users/me/step-up/verify` `{purpose, code}` → `{token, expires_in: 300}`. Code: 10 minutes, 5 tries, stored
   hashed, bound to user and purpose, single use; the token likewise (stored hashed, single use, 5 minutes).
3. Alternative proof for users with TOTP on: an access token whose `auth_time` is at most 300 s old (the client
   re-authenticates in the browser with `prompt=login&max_age=0`). The step-up mail route refuses them with 409
   `step_up_browser` so email alone never bypasses 2FA. Check during the build that Keycloak 26 access tokens carry
   `auth_time`; if not, add the claim with a protocol mapper in the realm (script and JSON).

Rate limits (in the service, by account and by `x-client-ip`): step-up mail 5 per hour per account; verify tries as
above; forgot password 3 per hour per email and 20 per hour per IP. Over the limit: 429 `rate_limited`.

### Routes (all under `/api/v1`, account service; guests get 403 `guest_account`)

| Route | Body / header | Result |
| --- | --- | --- |
| `GET /users/me/account` | | `{email, email_verified, full_name, has_password, totp_enabled, google_linked}` from the Admin API |
| `PATCH /users/me` | `{full_name}` (1-255 chars, trimmed) | Keycloak `firstName`/`lastName` split on the last space, `tb_users.full_name`; returns the user |
| `GET /users/me/sessions` | | `[{id, ip, started, last_access, clients[], current}]`, `current` from the token's `sid` |
| `DELETE /users/me/sessions/{id}` | | 204; 404 when the session is not the caller's (no IDOR) |
| `POST /users/me/sessions/sign-out-others` | | 204; every session but `sid` |
| `PUT /users/me/password` | `{new_password}`, `X-Step-Up` (`password`) | 204; Keycloak policy failure → 422 `password_policy` with Keycloak's message; other sessions revoked; mail to the account |
| `POST /users/me/email` | `{new_email}`, `X-Step-Up` (`email`) | 202; code to the new address; 409 `email_taken` (Keycloak or `tb_users`) |
| `POST /users/me/email/confirm` | `{code}` | 200 user; Keycloak `email` + `emailVerified=true` and `tb_users.email` in one step (Keycloak first, DB second, Keycloak rolled back if the DB write fails); mail to the old address; other sessions revoked |
| `DELETE /users/me/identities/google` | `X-Step-Up` (`unlink_google`) | 204; 409 `last_credential` when the user has no password |
| `DELETE /users/me/totp` | `X-Step-Up` (`totp_off`) | 204; removes every `otp` credential |
| `DELETE /users/me` | `X-Step-Up` (`delete`) | as today; 401 `step_up_required` without proof |
| `POST /users/password-reset` (public) | `{email}` | always 202; Keycloak `execute-actions-email ["UPDATE_PASSWORD"]` when the user exists |

Errors use the service's existing error body. A missing or bad step-up proof is 401 `step_up_required`.

### Data

One new Alembic revision in `services/account/alembic/versions/`:

- `tb_account_codes`: id, user_id (nullable for none), purpose, target (email for `email`), code_hash, attempts,
  expires_at, used_at, created_at. Also holds step-up tokens (purpose `step_up:<purpose>`).
- `tb_account_audit`: id, user_id, action, ip, created_at. Written on every change above.

### Mail

The account service sends its own mail (code, password changed, email changed) over the same `SMTP_*` settings
Keycloak uses (Mailpit in dev), Vietnamese and English by the user's language preference (`vi` default), plain text.

### Gateway

Envoy: `POST /api/v1/users/password-reset` public (before the account default route, forged headers dropped).
Everything else already routes to account under `/api/v1/users`.

## Web (`apps/dashboard`)

`settings/account`: native rows and dialogs for name, email (new address → code), password (set or change),
sessions (list, sign out one, sign out others), 2FA (on: `kc_action` as today; off: native), Google (link:
`kc_action=idp_link:google`; unlink: native), delete (step-up first). Step-up dialog: send code, enter code, or for
TOTP users a browser re-auth. Sign-in page: "Quên mật khẩu?" link to a native page that posts the email. Remove
`accountConsoleUrl` and its link. Server actions call `apiFetch` through `features/auth/server.ts`; i18n en and vi.

## App (expo)

`settings/account`: the same rows as native screens or sheets, `features/profile` API, schemas and hooks per
`docs/data-fetching.md`; step-up sheet as on the web; delete flow asks step-up before the confirm dialog. Sign-in
screen: "Quên mật khẩu?" link to a native screen. 2FA on and Google link keep `useAccountAction` / `promptAction`
(add `idp_link:google`). Remove the account-console browser link and `UPDATE_PROFILE`/`UPDATE_PASSWORD` actions.

## Keycloak upgrade

Pin `quay.io/keycloak/keycloak:26.4.x` (latest 26.4 patch; check the release notes for DB migration notes) in
`docker-compose.yml` and `docker-compose.prod.yml`, back up the Keycloak database first (`pg_dump`), restart, check
sign-in on web and app. Needed for `idp_link`. Prod deploy is the owner's step.

## Docs

`docs/system/auth/keycloak.md` (admin client, step-up, routes), `docs/business/00-tong-quan/README.md:44` and
`docs/business/01-tai-khoan-xac-thuc/README.md` (screens now native), `.env.example` (new secret name), web and app
docs that mention the account console.

## Areas of concern

- `manage-users` covers every user: the secret leaks, every account leaks. Separate client, separate secret.
- Whether admin `reset-password` applies the realm password policy: integration test against the running Keycloak.
- Whether `manage-users` lets the client read and delete sessions; whether `sid` is in our access tokens; `auth_time`.
- Email change: Keycloak and DB can disagree if the second write fails; the order and rollback above must be tested.
- Guests (demo) must not reach any of these routes.
- Web and app must ship with the backend: `DELETE /users/me` without step-up stops working.
- Forgot password must not reveal whether an email has an account (same answer and similar time).
