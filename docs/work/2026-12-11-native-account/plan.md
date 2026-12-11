# Native account settings: implementation plan

> **For agentic workers:** execution is decided: one Orca worker per stage (one repo each), the coordinator reviews.
> Work task by task; steps use checkbox (`- [ ]`) syntax. Lane L (sdlc): failing test first for new logic, no
> tests for copy or styling, review through `sdlc:reviewer` after each stage.

**Goal:** every account task a standard allows (name, email, password, sessions, forgot password, Google unlink, 2FA
off, deletion with a fresh identity check) runs on WattPrint's own screens in the web dashboard and the expo app.

**Architecture:** the account service gets a Keycloak Admin API client of its own (`wattprint-account-admin`), a
step-up module (mailed 6-digit code, or a fresh `auth_time`), one table for codes and tokens, one audit table, and the
routes below. Web and app call those routes; only sign-in, 2FA on and Google link stay in the browser.

**Tech stack:** FastAPI, SQLAlchemy async, Alembic, httpx, Keycloak 26.2 → 26.4, Envoy; Next.js server actions,
Zod, Vitest, Hairline UI; Expo SDK 58, TanStack Query, Zod, Jest, Gluestack + Uniwind.

**Spec:** [spec.md](spec.md) (intent: [intent.md](intent.md); research:
`wattprint-expo/docs/work/2026-12-11-native-account/research.md`).

## Spec changes

Each one corrects or fills a gap in the spec. Both client stages and the backend follow this section, not the spec,
where they differ.

1. **`step_up_required` is 403, not 401.** A 401 ends the session in both clients: the web's `apiFetch`
   (`apps/dashboard/lib/http.ts`) calls `endRejectedSession()` on any 401 with a token, and the app's HTTP client
   refreshes and then expires the session. 401 stays reserved for a rejected token.
2. **`provision_user` stops copying `full_name` from the token** once the row exists. An access token lives 900 s:
   the old `name` claim would undo `PATCH /users/me` on the next request (`/internal/authz` provisions on every call).
   The name is now edited only through `PATCH /users/me`, which writes Keycloak and `tb_users` together. Creation
   still takes the token's name (cut to 255).
3. **`sid` and `auth_time` come from the forwarded token.** Behind the gateway, `get_claims` sees only the
   `X-Account-Id` headers. Envoy forwards `Authorization` (`forward: true` in `envoy/envoy.yaml`), so a new dependency
   verifies that bearer with `decode_access_token` (JWKS cached) and checks its `sub` is the caller's. The test hook
   `_as_gateway` keeps the `Authorization` header from now on, as Envoy does.
4. **Forgot password from the web names the visitor.** The dashboard calls the backend server-side, so `x-client-ip`
   is the dashboard's address and every web user would share one 20-per-hour bucket. The web sends `X-Demo-Secret`
   (its client secret) and `X-Demo-Visitor`, as guest creation does; the route keys the per-IP limit on the visitor
   when the secret matches, on `x-client-ip` otherwise.
5. **Errors the spec did not name:** 400 `code_invalid` (wrong, expired or used code; body adds `attempts_left`),
   404 `session_not_found`, 503 `account_admin_unavailable` also when Keycloak is down or refuses the admin client,
   503 `mail_unavailable` when the code mail cannot be sent, 422 `password_policy` also when the service's own policy
   check fails (Task B3 decides who checks).
6. **Rate-limit storage.** Step-up mail is counted from `tb_account_codes` rows (survives restarts). Forgot password
   keeps no rows for unknown emails: per-process sliding windows as `services/demo.py` `_quota` does, with a
   `shortcut:` comment and the existing `docs/debt.md` line extended.
7. **Mail language** is Keycloak's user attribute `locale` (`vi` or `en`, else `vi`): no service stores a language.
8. **`auth_time` proof is accepted for every user**, not only TOTP users: a browser sign-in under 300 s old is a
   fresh identity check. The step-up mail is still refused to TOTP users (409 `step_up_browser`). Clients offer the
   browser path only to TOTP users.
9. **Sign out others** loops `DELETE /admin/realms/{realm}/sessions/{id}` over the user's sessions except `sid`:
   Keycloak has no "all but one" call (`POST users/{id}/logout` ends the current one too).
10. **Forgot password does its Keycloak work after the answer** (FastAPI `BackgroundTasks`), so a known and an
    unknown email return in the same time.
11. **Password and email changes report session revocation separately.** Both return 200 after the change with
    `sessions_revoked`. When false, show that the change succeeded and that the user may need to end other sessions
    from Account settings. The security notice follows the same result.
12. **Email confirmation counts attempts on failures.** A Keycloak 409 or 503 or a database email conflict leaves
    the code usable while it is still within its attempt and expiry limits.

## Global constraints

- Realm is never re-imported; the new client is created on the running realm by script, and added to
  `keycloak/realm/wattprint-realm.json` for fresh stacks.
- No password grant in product code. The live check (Task B2) uses `wattprint-web`'s grant on a throwaway user only,
  as demo guests already do.
- Secrets only in env: `ACCOUNT_ADMIN_CLIENT_SECRET` (empty: account routes 503 `account_admin_unavailable`). It
  never reaches the web or the app. Never print it.
- Migrations: one new hand-written revision, `down_revision = "a1d4f7c92e50"`; never format `alembic/versions`.
- Codes: 6 digits, 10 min, 5 tries, hashed, bound to user and purpose, single use. Step-up token: 5 min
  (`expires_in: 300`), hashed, single use. `auth_time` proof: at most 300 s old.
- Rate limits: step-up mail 5 per hour per account; forgot password 3 per hour per email, 20 per hour per IP;
  over: 429 `rate_limited` with `Retry-After`.
- Guests (`@guest.wattprint.local`) get 403 `guest_account` on every route here.
- Name: 1-255 chars after trim; Keycloak `firstName`/`lastName` split on the last space.
- Web and app ship with the backend: `DELETE /users/me` without proof stops working.

## Review focus

1. **Two verify calls race on one code**: the 5-try cap must hold. Attempts are counted with one
   `UPDATE … SET attempts = attempts + 1 WHERE attempts < 5 RETURNING` (Task B4 test
   `test_parallel_wrong_codes_never_exceed_five_tries`).
2. **One step-up token used twice at once, or burned by a failed action**: the token is consumed in the route's
   transaction and commits only with the change; a Keycloak 422/503 leaves it usable (Task B7
   `test_policy_refusal_keeps_the_step_up_token` and `test_a_token_works_once`).
3. **Session revoke by another user's session id** (IDOR): 404, and Keycloak never gets the DELETE (Task B6).
4. **Email confirm when the DB write fails**: Keycloak's email goes back to the old one and the answer is 409
   `email_taken` (Task B8 `test_db_conflict_rolls_keycloak_back`).
5. **Forgot password probing**: same status, body and no Keycloak call before the answer, for a known and an unknown
   email (Task B10 `test_unknown_and_known_email_answer_alike`).

---

## API contract (frozen; both client stages build from it)

Base: `/api/v1`. Error body: `{"detail": string, "code": string, ...extra}` (FastAPI 422: `detail` is a list).
Every route but `password-reset` needs the bearer token. `X-Step-Up` is optional where the caller's token has
`auth_time` under 300 s.

```ts
import { z } from "zod"

export const AccountSchema = z.object({
  email: z.string(),
  email_verified: z.boolean(),
  full_name: z.string().nullable(),
  has_password: z.boolean(),
  totp_enabled: z.boolean(),
  google_linked: z.boolean(),
})
export const UserSchema = z.object({            // PATCH /users/me
  id: z.string().uuid(), email: z.string(), full_name: z.string().nullable(), is_active: z.boolean(),
})
export const PasswordChangeResultSchema = z.object({ sessions_revoked: z.boolean() })
export const EmailChangeResultSchema = UserSchema.extend({ sessions_revoked: z.boolean() })
export const SessionSchema = z.object({
  id: z.string(),
  ip: z.string(),
  started: z.string(),        // ISO 8601 UTC
  last_access: z.string(),    // ISO 8601 UTC
  clients: z.array(z.string()),  // client ids, e.g. "wattprint-web", "wattprint-mobile"
  current: z.boolean(),
})
export const SessionsSchema = z.array(SessionSchema)
export const StepUpPurpose = z.enum(["password", "email", "unlink_google", "totp_off", "delete"])
export const StepUpTokenSchema = z.object({ token: z.string(), expires_in: z.literal(300) })
export const DeleteResultSchema = z.union([z.undefined(), z.object({ saga_id: z.string() })])

// Request bodies
export const NameBody = z.object({ full_name: z.string().trim().min(1).max(255) })
export const StepUpBody = z.object({ purpose: StepUpPurpose })
export const VerifyBody = z.object({ purpose: StepUpPurpose, code: z.string().regex(/^\d{6}$/) })
export const PasswordBody = z.object({ new_password: z.string().min(1).max(256) })
export const EmailBody = z.object({ new_email: z.string().email().max(320) })
export const CodeBody = z.object({ code: z.string().regex(/^\d{6}$/) })
export const ResetBody = z.object({ email: z.string().email().max(320) })
```

| Route | Success | Errors (code) |
| --- | --- | --- |
| `GET /users/me/account` | 200 `AccountSchema` | 403 `guest_account`, 503 `account_admin_unavailable` |
| `PATCH /users/me` `NameBody` | 200 `UserSchema` | 403 `guest_account`, 422 `validation_error` (Keycloak refusals carry its `errorMessage` as `detail`), 503 |
| `GET /users/me/sessions` | 200 `SessionsSchema` | 403 `guest_account`, 503 |
| `DELETE /users/me/sessions/{id}` | 204 | 404 `session_not_found`, 503 |
| `POST /users/me/sessions/sign-out-others` | 204 | 503 |
| `POST /users/me/step-up` `StepUpBody` | 202 (no body) | 409 `step_up_browser`, 429 `rate_limited`, 503 `mail_unavailable` |
| `POST /users/me/step-up/verify` `VerifyBody` | 200 `StepUpTokenSchema` | 400 `code_invalid` (+`attempts_left`) |
| `PUT /users/me/password` `PasswordBody` + `X-Step-Up` | 200 `PasswordChangeResultSchema` | 403 `step_up_required`, 422 `password_policy` (detail is the reason), 503 `account_admin_unavailable` |
| `POST /users/me/email` `EmailBody` + `X-Step-Up` | 202 | 403 `step_up_required`, 409 `email_taken`, 503 `mail_unavailable` |
| `POST /users/me/email/confirm` `CodeBody` | 200 `EmailChangeResultSchema` | 400 `code_invalid`, 409 `email_taken`, 503 `account_admin_unavailable` |
| `DELETE /users/me/identities/google` + `X-Step-Up` | 204 | 403 `step_up_required`, 409 `last_credential` |
| `DELETE /users/me/totp` + `X-Step-Up` | 204 | 403 `step_up_required` |
| `DELETE /users/me` + `X-Step-Up` | 204, or 202 `{saga_id}` | 403 `step_up_required`, 409 `home_has_members`/`account_deleting`, 503 `account_delete_unavailable` |
| `POST /users/password-reset` `ResetBody` (no token) | 202 always | 422 `validation_error`, 429 `rate_limited` |

All authenticated routes can also answer 401 `invalid_credentials` and 403 `inactive_user`. The step-up token is
`purpose`-bound: a `password` token on `DELETE /users/me` is 403 `step_up_required`. Web only: `password-reset` may
carry `X-Demo-Secret` and `X-Demo-Visitor` (spec change 4).

---

## Stage 1: Backend (wattprint-fastapi)

Verify per task: `docker compose exec -T api pytest -q services/account/tests/<file>`; at stage end the sdlc
`verify` (ruff check, ruff format check, `check_boundaries.py`, `check_ownership.py`), the full account suite
`docker compose exec -T api pytest -q services/account/tests tests/contract`, and `-m migrations` once.

### Task B1: admin client, settings and Keycloak admin module

**Files:**
- Create: `keycloak/scripts/account-admin-client.sh`, `services/account/account_service/services/keycloak_admin.py`,
  `services/account/tests/test_keycloak_admin.py`
- Modify: `keycloak/realm/wattprint-realm.json` (client + service-account user), `docker-compose.yml` (keycloak and
  account env), `docker-compose.prod.yml` (`x-keycloak-clients` anchor), `.env.example`, `.env.prod.example`,
  `services/account/account_service/settings.py`, `services/account/account_service/utils/exceptions.py`,
  `services/account/tests/conftest.py` (fixture `kc_admin`)

**Interfaces:**
- Produces: `settings.account_admin_client_secret: str = ""`, `settings.smtp_host/smtp_port/smtp_from/smtp_user/
  smtp_password/smtp_starttls` (same names as notification's settings), `AccountAdminUnavailableError` (503
  `account_admin_unavailable`), and in `keycloak_admin.py`:

```python
ADMIN_CLIENT_ID = "wattprint-account-admin"
_transport: httpx.AsyncBaseTransport | None = None   # tests put a MockTransport here

class PasswordPolicyError(Exception):  # .message: Keycloak's error_description
    ...
async def get_user(sub: str) -> dict
async def update_user(sub: str, changes: dict) -> None        # GET the full representation, merge, PUT it back
async def find_by_email(email: str) -> list[dict]              # ?email=&exact=true
async def credentials(sub: str) -> list[dict]
async def delete_credential(sub: str, credential_id: str) -> None
async def reset_password(sub: str, password: str) -> None      # temporary=false; 400 -> PasswordPolicyError
async def federated_identities(sub: str) -> list[dict]
async def unlink_identity(sub: str, provider: str) -> None
async def sessions(sub: str) -> list[dict]
async def delete_session(session_id: str) -> None              # 404 counts as done
async def execute_actions_email(sub: str, actions: list[str], lifespan_s: int = 3600) -> None
def user_locale(rep: dict) -> str                              # attributes.locale[0] in {"vi","en"} else "vi"
```

Every call raises `AccountAdminUnavailableError` on an empty secret, `httpx.HTTPError`, a refused token, or a 5xx.
The client-credentials token is cached with its `expires_in` minus 30 s; a 401 on a call drops the cache and retries
once. PUT the whole representation: Keycloak 24+ user profile drops attributes a partial PUT leaves out.

- [ ] **Step 1: failing tests** in `test_keycloak_admin.py` against fixture `kc_admin` (a `MockTransport` that
  records requests and serves `/token`, `/users/{id}`, `/credentials`, `/federated-identity`, `/sessions`):
  - `test_token_is_fetched_once_and_reused`: two calls → one `client_credentials` POST with `client_id ==
    "wattprint-account-admin"`.
  - `test_expired_or_refused_token_is_fetched_again`: first call answers 401 → one new token, the call succeeds.
  - `test_empty_secret_is_unavailable`: `settings.account_admin_client_secret = ""` → raises
    `AccountAdminUnavailableError`, no request made.
  - `test_update_user_puts_the_whole_representation`: GET returns `attributes: {"locale": ["en"]}`; after
    `update_user(sub, {"firstName": "A"})` the PUT body still has `attributes.locale == ["en"]`.
  - `test_reset_password_policy_refusal`: Keycloak 400 `{"error": "invalidPasswordMinLengthMessage",
    "error_description": "Invalid password: minimum length 12."}` → `PasswordPolicyError` with that description.
  - `test_user_locale_defaults_to_vi`: `{}` → `"vi"`, `{"attributes": {"locale": ["en"]}}` → `"en"`,
    `["fr"]` → `"vi"`.
- [ ] **Step 2:** run `docker compose exec -T api pytest -q services/account/tests/test_keycloak_admin.py` → FAIL
  (module missing).
- [ ] **Step 3:** implement the module (pattern: `services/demo.py` `_Keycloak`, admin base URL derived the same
  way); settings and the error class.
- [ ] **Step 4:** realm JSON: client `wattprint-account-admin` like `wattprint-demo-admin` (confidential,
  `serviceAccountsEnabled: true`, standard and direct flows off, `secret: "${ACCOUNT_ADMIN_CLIENT_SECRET}"`) and user
  `service-account-wattprint-account-admin` with `realm-management` roles `manage-users`, `view-users`. Compose:
  `ACCOUNT_ADMIN_CLIENT_SECRET: ${ACCOUNT_ADMIN_CLIENT_SECRET:-demo-account-admin-secret-0123456789abcdef}` on
  `keycloak` and `account`; `SMTP_HOST/PORT/FROM/AUTH/USER/PASSWORD/STARTTLS` on `account` with the keycloak
  defaults; prod: `${ACCOUNT_ADMIN_CLIENT_SECRET:?set ACCOUNT_ADMIN_CLIENT_SECRET}` and the SMTP names as
  notification has them. `.env.example`: the name with the demo value; `.env.prod.example`: the name, empty.
- [ ] **Step 5:** `keycloak/scripts/account-admin-client.sh`: bash, `set -euo pipefail`, runs
  `docker compose exec -T keycloak /opt/keycloak/bin/kcadm.sh` with `config credentials --server
  http://localhost:11095 --realm master --user admin --password "$KEYCLOAK_ADMIN_PASSWORD"`; reads the secret from
  `ACCOUNT_ADMIN_CLIENT_SECRET` (refuses to run when empty); `get clients -r wattprint -q
  clientId=wattprint-account-admin` → create only when missing, else update its secret; `add-roles -r wattprint
  --uusername service-account-wattprint-account-admin --cclientid realm-management --rolename manage-users
  --rolename view-users` (idempotent). Flag `--check` prints the client, its service-account roles and the mappers of
  client scope `basic`, changing nothing. Never echoes the secret.
- [ ] **Step 6:** run the test file, then `docker compose exec -T api pytest -q tests/contract/test_prod_compose.py
  tests/contract/test_demo_env.py` → PASS.
- [ ] **Step 7: commit** `feat(auth): account admin client for the Keycloak Admin API`

**Standards:** `.claude/rules/auth.md` (separate service account; realm change without re-import), `AGENTS.md`
(secrets only in env).

### Task B2: live checks against the running Keycloak (Areas of concern)

The owner runs the script once (`ACCOUNT_ADMIN_CLIENT_SECRET=… bash keycloak/scripts/account-admin-client.sh`), then
recreates the account container so it reads the secret; ask the coordinator before restarting anything (sdlc
`approve`).

**Files:** Create `services/account/tests/test_keycloak_live.py`; modify `pyproject.toml` (`markers`: add
`keycloak_live: checks against the running Keycloak (KEYCLOAK_LIVE=1)`). The module is skipped unless
`KEYCLOAK_LIVE=1` and `ACCOUNT_ADMIN_CLIENT_SECRET` are set, so the default run and CI never reach Keycloak.

Each test is marked `keycloak_live`, uses the real `keycloak_admin` module (no MockTransport), creates a throwaway
user `live-<hex>@example.com` with a strong password through the admin API, and deletes it in a `finally`. A user
token comes from `wattprint-web`'s password grant (`WATTPRINT_WEB_CLIENT_SECRET`), as demo guests do.

Run: `docker compose exec -T -e KEYCLOAK_LIVE=1 -e ACCOUNT_ADMIN_CLIENT_SECRET -e WATTPRINT_WEB_CLIENT_SECRET api
pytest -q services/account/tests/test_keycloak_live.py` (the two names are exported in your shell from `.env`
without printing them).

| Test | Asserts | If it fails |
| --- | --- | --- |
| `test_admin_reset_applies_the_password_policy` | `reset_password(sub, "short")` raises `PasswordPolicyError`; a 16-char mixed password passes | Policy not applied: add `check_password_policy(password: str, email: str) -> str \| None` to `keycloak_admin.py` (length 12, upper, lower, digit, special, not the email, as `passwordPolicy` in the realm JSON), called before `reset_password`, with a unit test per rule |
| `test_access_token_has_sid_and_auth_time` | decoded token has `sid` (str) and `auth_time` (int, within 60 s of now) | `auth_time` missing: add mapper `oidc-usersessionmodel-note-mapper` (`user.session.note=AUTH_TIME`, `claim.name=auth_time`, `jsonType.label=long`, access token on) to scope `basic` in the script and the realm JSON. `sid` missing: run the script's `--check`, add the session-id mapper type it lists to `basic` the same way; if none exists, use claim `session_state` and say so in `docs/system/auth/keycloak.md` |
| `test_manage_users_lists_and_deletes_sessions` | `sessions(sub)` contains the token's `sid`; `delete_session(sid)` → then the refresh grant answers 400 `invalid_grant` | 403: stop and escalate to the coordinator (never give the client `realm-admin`) |
| `test_email_change_moves_the_username` | `update_user(sub, {"email": new, "emailVerified": True})` → `get_user` has `username == new` | Username stays: also set `username` in the same `update_user` call in Task B8 |
| `test_single_word_name_needs_no_profile_update` | `update_user(sub, {"firstName": "An", "lastName": ""})` → `requiredActions` is empty and the password grant still answers 200 | Keycloak demands `lastName`: make `lastName` optional for role `user` in the realm's user profile (script: `kcadm.sh update users/profile`, and the realm JSON), never repeat the word |
| `test_unknown_email_lookup_is_empty` | `find_by_email("nobody-<hex>@example.com") == []` | — |

- [ ] **Step 1:** write the tests; run them → they pass or fail per the table.
- [ ] **Step 2:** apply the "if it fails" column for each failure, rerun until all pass; record each answer (one line
  each) in `docs/system/auth/keycloak.md` in Task B11.
- [ ] **Step 3: commit** `test(auth): live checks of the account admin client against Keycloak`

**Standards:** `.claude/rules/auth.md`, `.claude/rules/tests.md` (markers excluded by default).

### Task B3: migration, models, audit and mail

**Files:**
- Create: `services/account/alembic/versions/20261211_<rev>_account_codes_audit.py`,
  `services/account/account_service/models/model_account_code.py`, `models/model_account_audit.py`,
  `services/account/account_service/services/mail.py`, `services/account/tests/test_account_mail.py`
- Modify: `models/__init__.py`

**Interfaces:**
- Produces: models `AccountCode`, `AccountAudit`; `async def audit(db, user_id: UUID | None, action: str, ip: str)
  -> None` (adds the row, no commit) in `services/account_settings.py` (created here, filled in B4-B10);
  `mail.py`: `async def send(to: str, kind: Kind, lang: str, **values) -> None` where
  `Kind = Literal["code", "password_changed", "email_changed"]`; raises `MailUnavailableError` (503
  `mail_unavailable`) on any `smtplib`/`OSError`.

Migration (approval gate: sdlc `approve` on `services/account/alembic/versions/**`), `down_revision =
"a1d4f7c92e50"`, raw SQL in the style of the initial revision:

```sql
CREATE TABLE public.tb_account_codes (
  id uuid DEFAULT uuidv7() NOT NULL, user_id uuid, purpose text NOT NULL, target text,
  code_hash varchar(128) NOT NULL, attempts integer DEFAULT 0 NOT NULL,
  expires_at timestamptz NOT NULL, used_at timestamptz, created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_tb_account_codes PRIMARY KEY (id),
  CONSTRAINT ck_tb_account_codes_purpose CHECK (purpose IN ('password','email','unlink_google','totp_off','delete',
    'step_up:password','step_up:email','step_up:unlink_google','step_up:totp_off','step_up:delete','email_change')),
  CONSTRAINT fk_tb_account_codes_user_id_tb_users FOREIGN KEY (user_id) REFERENCES public.tb_users (id) ON DELETE CASCADE);
CREATE INDEX ix_tb_account_codes_user_purpose ON public.tb_account_codes (user_id, purpose, created_at);
CREATE TABLE public.tb_account_audit (
  id uuid DEFAULT uuidv7() NOT NULL, user_id uuid, action text NOT NULL, ip text NOT NULL DEFAULT '',
  created_at timestamptz DEFAULT now() NOT NULL, CONSTRAINT pk_tb_account_audit PRIMARY KEY (id),
  CONSTRAINT fk_tb_account_audit_user_id_tb_users FOREIGN KEY (user_id) REFERENCES public.tb_users (id) ON DELETE CASCADE);
```

Cascade on user delete: the deletion saga erases both. Purposes: the five mailed step-up codes use the bare name,
their tokens `step_up:<purpose>`, the new-address code `email_change` (`target` = new email). Runtime grants come from
`grant_runtime_role` in `alembic/env.py`; nothing to add.

Mail bodies, plain text, `vi` and `en` (exact copy is the implementer's; the code and its 10-minute life must appear):
`code` (subject "Mã xác minh WattPrint" / "WattPrint verification code"), `password_changed`, `email_changed` (to the
old address, names the new one). Send with `smtplib` in `asyncio.to_thread`, as notification's `sender._smtp`.

- [ ] **Step 1: failing tests** `test_account_mail.py` (monkeypatch `smtplib.SMTP` with a recorder):
  `test_code_mail_in_english_carries_the_code` (lang `en`, `code="042137"` → body contains `042137`, subject is the
  English one); `test_unknown_language_falls_back_to_vietnamese`; `test_smtp_failure_is_mail_unavailable`
  (`OSError` → `MailUnavailableError`).
- [ ] **Step 2:** run → FAIL. **Step 3:** implement models, migration, `mail.py`, `audit`.
- [ ] **Step 4:** run the file → PASS. The account conftest migrates `account_test` to head on start, which proves
  the upgrade; write `downgrade()` (drop both tables) but run a downgrade only with the owner's approval (sdlc
  `approve` on `alembic downgrade`).
- [ ] **Step 5: commit** `feat(db): account codes and audit tables`

**Standards:** `.claude/rules/migrations.md` (new revision only, account tree, never format), `.claude/rules/auth.md`.

### Task B4: caller guards and step-up

**Files:**
- Create: `services/account/account_service/services/step_up.py`, `services/account/account_service/routes/account.py`
  (router prefix `/users`, included in `routes/__init__.py` before `user_router`), `schemas/schema_account.py`,
  `services/account/tests/test_step_up.py`
- Modify: `dependencies.py`, `utils/exceptions.py`, `routes/__init__.py`, `services/account/tests/conftest.py`
  (`_as_gateway` keeps `Authorization`; fixtures `mailbox` and `step_up`)

**Interfaces:**
- Produces in `dependencies.py`:
  - `async def get_token_claims(request: Request, user: AnyUser) -> dict` (`AnyUser`: `DELETE /users/me` must
    still work for an account that is mid-deletion) → verified claims of the bearer
    (`decode_access_token`); 401 `invalid_credentials` when missing, invalid, or `sub != user.keycloak_sub`.
    `TokenClaims = Annotated[dict, Depends(get_token_claims)]`.
  - `async def get_real_user(user: CurrentUser) -> User` → 403 `guest_account` for `@{GUEST_DOMAIN}` emails.
    `RealUser = Annotated[User, Depends(get_real_user)]`.
  - `def client_ip(request: Request) -> str` → `x-client-ip` header, else `request.client.host`, else `""`.
  - `def require_step_up(purpose: Purpose)` → a dependency returning `None`; passes when
    `now - claims["auth_time"] <= 300`, else consumes the `X-Step-Up` token with
    `step_up.consume_token(db, user.id, purpose, token)` **without commit** (the route commits with its change);
    raises 403 `step_up_required` otherwise.
- Produces in `step_up.py`:
  - `Purpose = Literal["password", "email", "unlink_google", "totp_off", "delete"]`
  - `CODE_TTL = timedelta(minutes=10)`, `TOKEN_TTL = timedelta(minutes=5)`, `MAX_TRIES = 5`, `MAILS_PER_HOUR = 5`
  - `def hash_secret(user_id: UUID, purpose: str, secret: str) -> str` (sha256 hex of `f"{user_id}:{purpose}:{secret}"`)
  - `async def issue_code(db, user: User, purpose: str, target: str | None = None) -> str` → 6 digits
    (`secrets.randbelow(10**6)`, zero-padded); marks earlier unused codes of the same user and purpose used; counts
    the user's rows with purpose in the five step-up purposes or `email_change` created in the last hour → 429
    `rate_limited` (`Retry-After: 3600`) at 5.
  - `async def check_code(db, user_id: UUID, purpose: str, code: str) -> AccountCode` → the newest unused unexpired
    row; one `UPDATE … SET attempts = attempts + 1 WHERE id = :id AND attempts < 5 RETURNING attempts`; no row or no
    match → 400 `code_invalid` with `extra={"attempts_left": 5 - attempts}`; match → sets `used_at`.
  - `async def issue_token(db, user_id: UUID, purpose: Purpose) -> str` (`secrets.token_urlsafe(32)`, row
    `step_up:<purpose>`, `expires_at = now + 5 min`)
  - `async def consume_token(db, user_id, purpose, token) -> bool` (one `UPDATE … SET used_at = now() WHERE
    code_hash = :h AND user_id = :u AND purpose = :p AND used_at IS NULL AND expires_at > now() RETURNING id`)
- Routes: `POST /users/me/step-up` (`RealUser`, body `StepUpRequest{purpose}`): reads the Keycloak user; `totp_enabled`
  → 409 `step_up_browser`; else `issue_code`, `mail.send(email, "code", locale, code=…)`, audit `step_up_sent`,
  commit, 202. A mail failure rolls back (no row counts against the user). `POST /users/me/step-up/verify`
  (`StepUpVerify{purpose, code}`) → `check_code`, `issue_token`, audit `step_up_verified`, commit →
  `StepUpToken{token, expires_in: 300}`.
- Errors (in `utils/exceptions.py`): `GuestAccountError` 403, `StepUpRequiredError` 403, `StepUpBrowserError` 409,
  `CodeInvalidError` 400, `RateLimitedError` 429 (`rate_limited`); `MailUnavailableError` comes from B3.

Fixtures: `mailbox` monkeypatches `mail.send` to append `(to, kind, values)`; `step_up(member, purpose) -> dict`
inserts a token with `issue_token` and returns `{"X-Step-Up": token}`. `kc_admin` from B1 answers `credentials` with
`[{"id": "pw", "type": "password"}]` by default; `kc_admin.totp = True` adds `{"id": "otp1", "type": "otp"}`.

- [ ] **Step 1: failing tests** `test_step_up.py`:
  - `test_code_is_mailed_and_exchanged_for_a_token`: POST step-up `{"purpose": "password"}` → 202, `mailbox` has one
    `code` to the user's email; verify with that code → 200, `expires_in == 300`, token length ≥ 40.
  - `test_wrong_code_counts_down_then_locks`: five wrong codes → `attempts_left` 4,3,2,1,0; the right code after
    that → 400 `code_invalid`.
  - `test_parallel_wrong_codes_never_exceed_five_tries`: 10 concurrent wrong verifies (`asyncio.gather`) → the row's
    `attempts == 5`.
  - `test_code_expires_after_ten_minutes`: set the row's `expires_at` to the past → 400.
  - `test_code_is_bound_to_purpose`: code sent for `password`, verified as `delete` → 400.
  - `test_sixth_mail_in_an_hour_is_rate_limited`: 5 × 202, the 6th → 429 `rate_limited`, `Retry-After` set.
  - `test_totp_user_is_sent_to_the_browser`: `kc_admin.totp = True` → 409 `step_up_browser`, no mail.
  - `test_guest_is_refused`: token with `email="guest-ab12@guest.wattprint.local"` → 403 `guest_account`.
  - `test_consume_token_is_single_use` (service level): first call True, second False; an expired token False;
    another purpose False. The route-level proof tests (`auth_time`, reuse) live in B7.
  - `test_mail_failure_is_503_and_not_counted`: `mail.send` raises → 503 `mail_unavailable`; no `tb_account_codes`
    row left.
- [ ] **Step 2:** run → FAIL. **Step 3:** implement. **Step 4:** run `test_step_up.py` plus `test_api.py`
  `test_gateway.py` (the hook change) → PASS.
- [ ] **Step 5: commit** `feat(auth): step-up by mailed code or fresh sign-in`

**Standards:** `.claude/rules/auth.md` (identity only from trusted headers or a verified JWT; guests), sdlc test policy.

### Task B5: account read and name

**Files:** Modify `routes/account.py`, `services/account_settings.py`, `services/user.py` (spec change 2),
`schemas/schema_account.py`; Test `services/account/tests/test_account_settings.py`, `test_api.py` (name-sync test).

**Interfaces:**
- `AccountRead` (fields of `AccountSchema` above); `NameUpdate{full_name: Annotated[str, StringConstraints(
  strip_whitespace=True, min_length=1, max_length=255)]}`.
- `async def read_account(user: User) -> AccountRead`: `get_user`, `credentials`, `federated_identities` in
  `asyncio.gather`; `has_password` = any `type == "password"`, `totp_enabled` = any `type == "otp"`,
  `google_linked` = any `identityProvider == "google"`; `email`/`email_verified` from Keycloak.
- `async def rename(db, user: User, full_name: str, ip: str) -> User`: split on the last space
  (`"Trần Văn An"` → `firstName "Trần Văn"`, `lastName "An"`; one word → `lastName ""` unless B2 changed that),
  `update_user`, then `tb_users.full_name`, audit `name_changed`, commit.
- Routes `GET /users/me/account` → `AccountRead`; `PATCH /users/me` → `UserRead`.

- [ ] **Step 1: failing tests:** `test_account_reflects_keycloak` (credentials password+otp, identity google → all
  three flags true); `test_rename_splits_on_the_last_space` (PUT body `firstName == "Trần Văn"`, `lastName == "An"`,
  `GET /users/me` `full_name == "Trần Văn An"`, one `tb_account_audit` row `name_changed`); `test_blank_name_is_422`
  (`"   "`); `test_rename_fails_cleanly_when_keycloak_is_down` (503, `tb_users.full_name` unchanged);
  `test_api.py`: rewrite the sync test as `test_a_later_token_does_not_overwrite_the_stored_name` (create with name
  "A", call again with name "B" → still "A"); keep the 255-cut test for creation.
- [ ] **Step 2:** FAIL. **Step 3:** implement; remove the name update branch in `provision_user`.
- [ ] **Step 4:** run both files → PASS. **Step 5: commit** `feat(auth): read account security and rename`

**Standards:** `.claude/rules/auth.md`; FastAPI skill (route `responses=errors(...)` with the codes above).

### Task B6: sessions

**Files:** Modify `routes/account.py`, `services/account_settings.py`, `schemas/schema_account.py`; Test
`services/account/tests/test_account_sessions.py`.

**Interfaces:**
- `SessionRead{id, ip, started: datetime, last_access: datetime, clients: list[str], current: bool}` from Keycloak's
  `{id, ipAddress, start (ms), lastAccess (ms), clients: {uuid: clientId}}`; `clients` = the dict's values, sorted.
- `async def list_sessions(user, sid: str | None) -> list[SessionRead]` (newest `last_access` first).
- `async def revoke_session(db, user, session_id, ip) -> None`: id not in `sessions(sub)` → 404
  `session_not_found` with no DELETE sent; else `delete_session`, audit `session_revoked`, commit.
- `async def revoke_others(user, sid: str | None) -> int`: deletes every listed session whose id != `sid`;
  also used by B7 and B8. `sid` None (no claim, see B2) deletes nothing and logs a warning. Route adds audit `sessions_revoked`.
- Routes: `GET /users/me/sessions`, `DELETE /users/me/sessions/{session_id}` (204),
  `POST /users/me/sessions/sign-out-others` (204). `sid` from `TokenClaims`.

- [ ] **Step 1: failing tests:** `test_sessions_mark_the_current_one` (token `sid="s1"`, Keycloak lists s1, s2 →
  `current` true only on s1, ISO times); `test_revoking_someone_elses_session_is_404` (id `"x"` not listed → 404,
  `kc_admin` saw no DELETE); `test_sign_out_others_keeps_the_current_session` (s1, s2, s3 → DELETEs for s2 and s3
  only); `test_guest_cannot_list_sessions` (403).
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): list and end account sessions`

**Standards:** `.claude/rules/auth.md` (IDOR: data stays the caller's).

### Task B7: password, Google unlink, TOTP off

**Files:** Modify `routes/account.py`, `services/account_settings.py`; Test
`services/account/tests/test_account_credentials.py`.

**Interfaces:**
- `PUT /users/me/password` (`PasswordUpdate{new_password: str, max 256}`, `require_step_up("password")`):
  `reset_password` → `PasswordPolicyError` → 422 `password_policy` with its message; then `revoke_others`, audit
  `password_changed`, commit, `password_changed` mail in `BackgroundTasks` (a failure is logged, never raised).
- `DELETE /users/me/identities/google` (`require_step_up("unlink_google")`): no `password` credential → 409
  `last_credential`; else `unlink_identity(sub, "google")`, audit `google_unlinked`, commit.
- `DELETE /users/me/totp` (`require_step_up("totp_off")`): `delete_credential` for every `type == "otp"`, audit
  `totp_removed`, commit.
- Errors: `PasswordPolicyError` → new `PasswordPolicyRefusedError` 422 `password_policy`; `LastCredentialError` 409.

- [ ] **Step 1: failing tests:** `test_password_without_proof_is_403` (403 `step_up_required`, no reset call);
  `test_password_change_revokes_other_sessions_and_mails` (step-up header, sid s1 → reset body `temporary is False`,
  s2 deleted, `mailbox` has `password_changed`); `test_policy_refusal_is_422_with_keycloaks_reason`;
  `test_policy_refusal_keeps_the_step_up_token` (422, then the same header with a good password → 200);
  `test_token_for_another_purpose_is_refused` (`delete` token on password → 403);
  `test_fresh_auth_time_is_proof` (`auth_time = now - 60`, no header → 200) and `test_stale_auth_time_is_not`
  (`now - 400` → 403); `test_a_token_works_once` (second call with the same header → 403);
  `test_unlink_google_without_password_is_409`; `test_unlink_google`; `test_totp_off_removes_every_otp_credential`
  (two otp → two DELETEs).
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): password, Google unlink and two-factor off behind step-up`

**Standards:** `.claude/rules/auth.md` (password policy lives in the realm; B2 decides who checks).

### Task B8: email change

**Files:** Modify `routes/account.py`, `services/account_settings.py`; Test `services/account/tests/test_account_email.py`.

**Interfaces:**
- `POST /users/me/email` (`EmailChange{new_email: EmailStr}`, lowercased, `require_step_up("email")`): same as current
  → 409 `email_taken`; taken in `tb_users` (another id) or `find_by_email` non-empty → 409 `email_taken`;
  `issue_code(db, user, "email_change", target=new_email)` (counts toward the hourly mail limit), `mail.send(new_email, "code", locale)`, audit `email_change_requested`, commit → 202.
- `POST /users/me/email/confirm` (`EmailConfirm{code}`, `RealUser`, `TokenClaims`) commits the verification
  attempt and claims the code in a new transaction. Update the address in Keycloak and then write
  `tb_users.email` and the `email_changed` audit entry. Commit those writes with the code claim. On a local
  email conflict, restore the old Keycloak address, release the claim, and return 409 `email_taken`.
  After success, revoke other sessions and send the old address an `email_changed` background notice.
  Return `EmailChangeResultSchema` with the revocation result.

- [ ] **Step 1: failing tests:** `test_email_change_mails_a_code_to_the_new_address`; `test_taken_email_is_409`
  (another `tb_users` row; and Keycloak `find_by_email` non-empty); `test_confirm_moves_keycloak_then_the_database`
  (PUT body `email == new`, `emailVerified is True`; `GET /users/me` email is new; old address got
  `email_changed`; other sessions deleted); `test_db_conflict_rolls_keycloak_back` (insert a `tb_users` row with the
  new email between request and confirm → 409, and the last PUT restores the old email);
  `test_wrong_confirm_code_is_400`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): change email with a code to the new address`

**Standards:** `.claude/rules/auth.md` (email under another id answers 409).

### Task B9: step-up on account deletion

**Files:** Modify `routes/user.py` (`delete_me`), `services/account/tests/test_delete_account.py`,
`test_deletion_saga.py`, `test_permissions.py`, `test_members.py`, `test_api.py` (any `client.delete("/api/v1/users/me"`).

**Interfaces:** `delete_me(user: AnyUser, db, _: Annotated[None, Depends(require_step_up("delete"))])`. Keep
`AnyUser`: an account mid-deletion answers its own DELETE (409 `account_deleting`). `require_step_up` therefore
depends on `AnyUser` and `get_token_claims`, never on `CurrentUser`; the routes add `RealUser` for the guest check.
In `delete_me`, a guest email → 403 `guest_account` before the saga (no test deletes a guest today). The consumed
token commits with the saga's first commit (`account.start` commits the session the dependency used).

- [ ] **Step 1: failing test** `test_delete_without_proof_is_403` (403 `step_up_required`, user still active, no
  saga row); update every existing delete call to pass `headers={**member.headers, **await step_up(member,
  "delete")}`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** run the five files → PASS.
- [ ] **Step 5: commit** `feat(auth): account deletion needs a fresh identity check`

**Standards:** `.claude/rules/auth.md`.

### Task B10: forgot password, Envoy route, OpenAPI

**Files:**
- Modify: `routes/account.py` (public route), `services/account_settings.py`, `envoy/envoy.yaml`,
  `tests/contract/test_envoy_config.py`, `tests/contract/test_openapi_contract.py` (`CALLS_PROVIDER` gets every new
  route that calls Keycloak), `docs/course/soa/api/openapi-account.json` (regenerate), `docs/debt.md`
- Test: `services/account/tests/test_password_reset.py`

**Interfaces:**
- `POST /users/password-reset` (`PasswordReset{email: EmailStr}`, headers `X-Demo-Secret`, `X-Demo-Visitor` max 64):
  no token dependency. Key per IP: `x_demo_visitor` when `hmac.compare_digest(secret, settings.
  wattprint_web_client_secret)` and the secret is set, else `client_ip(request)`. Windows (spec change 6): email 3/h,
  IP 20/h → 429 `rate_limited` (`Retry-After: 3600`). Then `background.add_task(send_reset, email, ip)` and 202.
- `async def send_reset(email: str, ip: str) -> None`: `find_by_email`; for a match that is not a guest,
  `execute_actions_email(sub, ["UPDATE_PASSWORD"])`; audit `password_reset_requested` (user id or None) in its own
  session; every error is logged by type only (never the email), never raised.
- `def hit(key: str, cap: int, window_s: int) -> bool` in `services/account_settings.py`: per-process sliding window
  (deque per key, idle keys dropped), `# shortcut: counts per API process (N workers allow N times as much); move to
  the database or Redis when the account service runs several workers`. Extend the `docs/debt.md` line that lists
  `demo.py:46` with this file.
- Envoy: before the account routes, next to the demo public routes:
  `- match: { path: /api/v1/users/password-reset, headers: [{ name: ":method", string_match: { exact: POST } }] }`,
  `route: { cluster: account, timeout: 10s }`, `typed_per_filter_config: *public`, `request_headers_to_remove: *forged`.

- [ ] **Step 1: failing tests:** `test_unknown_and_known_email_answer_alike` (monkeypatch
  `account_settings.send_reset` with a recorder: both answers 202 with the same empty body, and the recorder got both
  emails, so the route itself never asked Keycloak); `test_known_email_gets_update_password_mail` (call `send_reset`
  directly: `execute-actions-email` body `["UPDATE_PASSWORD"]`); `test_unknown_email_sends_nothing`; `test_fourth_request_for_one_email_is_429`; `test_twenty_first_from_one_ip_is_429`;
  `test_web_names_the_visitor_with_its_secret` (21 requests from one `x-client-ip` with the secret and 21 different
  visitors → all 202); `test_wrong_secret_ignores_the_visitor_header`; `test_guest_email_gets_no_mail`.
  `test_envoy_config.py`: add `"/api/v1/users/password-reset"` to the open list in
  `test_only_the_named_routes_skip_the_token_check`, and assert it is POST-only.
- [ ] **Step 2:** FAIL. **Step 3:** implement; regenerate the export with
  `docker compose exec -T api python services/core/scripts/export_openapi.py`.
- [ ] **Step 4:** `docker compose exec -T api pytest -q services/account/tests/test_password_reset.py tests/contract`
  → PASS. **Step 5: commit** `feat(auth): native forgot password through the gateway`

**Standards:** `.claude/rules/auth.md` (public routes are named and listed in the contract test; forged headers
dropped), `AGENTS.md` (debt).

### Task B11: docs

**Files:** `docs/system/auth/keycloak.md` (client table: `wattprint-account-admin`; new section "Account settings":
step-up, routes table, error codes, rate limits, the B2 answers, sessions and `sid`; "Decisions": why the step-up
mail is refused to TOTP users), `docs/business/00-tong-quan/README.md:44`, `docs/business/01-tai-khoan-xac-thuc/README.md`
(screens now native), `.claude/rules/auth.md` (the service accounts are `wattprint-demo-admin` and
`wattprint-account-admin`; add the public route `POST /users/password-reset`), `services/account/README.md`.

- [ ] **Step 1:** write; `grep -rn "accountConsole\|account console" docs` → no stale claim left.
- [ ] **Step 2: commit** `docs(auth): native account settings and the account admin client`

**Standards:** `technical-writing`, `.claude/rules/auth.md`.

### Task B12: Keycloak 26.4 (last backend task)

Ask the coordinator before Step 2 (sdlc `approve`: docker stop/up on the shared server).

- [ ] **Step 1:** read the 26.3 and 26.4 release notes and upgrading guide; write the latest 26.4.x patch and any
  database migration note into `docs/system/auth/keycloak.md`.
- [ ] **Step 2:** back up: `docker compose exec -T keycloak-db pg_dump -U keycloak -d keycloak -Fc >
  backups/keycloak-$(date +%Y%m%d-%H%M).dump` (port and user as in `docker-compose.yml`; folder git-ignored), and
  check the file is non-empty with `pg_restore -l | head`.
- [ ] **Step 3:** pin `quay.io/keycloak/keycloak:26.4.<x>` in `docker-compose.yml` and, if it names the image,
  `docker-compose.prod.yml`; `docker compose up -d keycloak`; logs show the Liquibase migration and "started".
- [ ] **Step 4:** rerun `-m keycloak_live`; sign in on the web (Google and email) and in the app; run
  `kc_action=idp_link:google` once from the web and check `google_linked` flips in `GET /users/me/account`.
- [ ] **Step 5:** update `docs/system/auth/keycloak.md` ("Keycloak 26.4 runs…"). **Commit**
  `build(auth): Keycloak 26.4 for idp_link`. Prod deploy is the owner's.

**Standards:** `.claude/rules/auth.md`, `AGENTS.md` (stack never restarted by verify).

---

## Stage 2: Web (wattprint-nextjs, `apps/dashboard` and `packages/auth`)

Starts from the API contract above, in parallel with stage 1. Verify per task: `pnpm --filter dashboard exec vitest
run <file>` (and `pnpm --filter @workspace/auth exec vitest run <file>`); at stage end the sdlc `verify`
(`pnpm check && diff -rq --strip-trailing-cr -x impeccable .agents/skills .claude/skills && cmp
apps/dashboard/i18n/routing.ts apps/web/i18n/routing.ts`) and `pnpm build`.

UI standards for every web UI task: `.claude/skills/hairline-ui/SKILL.md` (Hairline first, shadcn only where it has
no fit, data-prop API, never edit vendored files), `.claude/skills/design-system/SKILL.md`, rule cards
`.claude/rules/ui.md`, `.claude/rules/i18n.md`. Hairline parts used: `Dialog` (every flow), `CodeInput` (6-digit
codes), `PasswordInput` with `strength`, `Input`, `Field`, `InlineEdit` (name), `Button`, `StatusButton`, `Alert`,
`Badge` (current session), `Tooltip` (why a row is disabled), `RelativeTime` (last access), `ConfirmAction` (end one session), `EmptyState` (no other
sessions), toasts via `toast` from `toast-stack`. Rows stay `SettingRow` inside `Tile`.

### Task W1: contract schemas and server calls

**Files:** Modify `apps/dashboard/features/auth/schemas.ts`, `features/auth/server.ts`; Test
`features/auth/__tests__/account-server.test.ts`.

**Interfaces:**
- Schemas: copy the API contract's Zod block into `schemas.ts` (names as there).
- `server.ts`: `fetchAccount(token)`, `renameAccount(token, fullName)`, `fetchSessions(token)`,
  `endSession(token, id)`, `endOtherSessions(token)`, `sendStepUp(token, purpose)`,
  `verifyStepUp(token, purpose, code) -> {token, expires_in}`, `changePassword(token, password, stepUp?)`,
  `requestEmailChange(token, email, stepUp?)`, `confirmEmailChange(token, code)`, `unlinkGoogle(token, stepUp?)`,
  `disableTotp(token, stepUp?)`, `deleteAccount(token, stepUp?)` (signature change), `requestPasswordReset(email,
  visitor)` (no token; sends `X-Demo-Secret: demoGuestSecret()` and `X-Demo-Visitor`, as `createDemoGuest`). A
  `stepUp` argument becomes header `X-Step-Up` only when given. Each parses with its schema.
- [ ] **Step 1: failing tests** (mock `@/lib/http` `apiFetch`): `sends X-Step-Up only when given`;
  `password reset sends the visitor and the secret`; `fetchSessions rejects a malformed answer` (ZodError).
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): account API calls for native settings`

**Standards:** `.claude/rules/dashboard-data.md` (parse every response, throw on failure).

### Task W2: account actions and step-up

**Files:**
- Create: `apps/dashboard/features/auth/account-actions.ts` (`"use server"`),
  `features/auth/components/step-up-dialog.tsx`, `features/auth/__tests__/account-actions.test.ts`
- Modify: `features/auth/account.ts`, `features/auth/actions.ts` (`startSignIn` gains `reauth`),
  `packages/auth/src/types.ts` + `packages/auth/src/keycloak/oidc.ts` + `server.ts` (`oauth.start` option
  `reauth?: boolean` → `prompt=login`, `max_age=0`), `packages/auth/src/__tests__/keycloak-jwks-oidc.test.ts`,
  `apps/dashboard/app/auth/callback/route.ts`

**Interfaces:**
- `type StepUpResult = { ok: true; token: string } | ActionFailure`. Actions, each `requirePermission("account:view")`
  → refuse guests → Zod-parse input → call → map codes to `t(...)` text: `sendStepUpAction(purpose)`,
  `verifyStepUpAction(purpose, code): StepUpResult`, `reauthAction()` (sets cookie `wp-after-sign-in=reauth`, path
  `/`, `maxAge` 600, httpOnly, then `startSignIn({ reauth: true })`).
- A shared mapper `accountError(error, t): ActionFailure & { stepUp?: true }`: `step_up_required` → `{ stepUp: true }`
  (the UI opens the dialog), `code_invalid` → text with `attempts_left`, `rate_limited`, `step_up_browser`,
  `password_policy` (Keycloak's `detail`), `email_taken`, `last_credential`, `session_not_found`,
  `account_admin_unavailable`/`mail_unavailable` → "try again later"; any other error rethrows.
- `afterSignInHref(status, after?)`: `after === "reauth"` → `${ACCOUNT_SETTINGS_PATH}?action=reauth`; the callback
  reads and deletes the cookie. `ACTION_STATUSES` gains `"reauth"`.
- `StepUpDialog({ purpose, totp, open, onClose, onVerified: (token: string | null) => void })`: Hairline `Dialog`.
  Non-TOTP: "Gửi mã" `StatusButton` → `CodeInput` (`onComplete` calls `verifyStepUpAction`; wrong code → its error
  state with the attempts text) → `onVerified(token)`. TOTP: one `Button` "Xác minh lại" → `reauthAction()`; after the
  redirect the page shows `Alert` "verified for 5 minutes" and actions run without a token (`onVerified(null)`).
- [ ] **Step 1: failing tests:** `account-actions.test.ts`: `verify returns the token`; `a wrong code returns the
  attempts left`; `step_up_required maps to stepUp`; `guests are refused before any call`; `reauth sets the return
  cookie and redirects with prompt=login`. `keycloak-jwks-oidc.test.ts`: `reauth adds prompt=login and max_age=0`.
  `account.test.ts`: `afterSignInHref("x", "reauth")` → `/dashboard/settings/account?action=reauth`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): step-up dialog with code or browser re-sign-in`

**Standards:** `.claude/rules/auth.md` (packages/auth is lane L), `.claude/rules/dashboard-data.md` (actions:
authorize → validate → write), `.claude/rules/ui.md`, skills `hairline-ui`, `design-system`.

### Task W3: name, email, password, 2FA, Google

**Files:** Modify `features/auth/account-actions.ts`, `features/auth/account.ts` (`ACCOUNT_ACTIONS` becomes
`{ twoFactor: "CONFIGURE_TOTP", linkGoogle: "idp_link:google" }`); Create
`apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/settings/account/{name-row,email-row,password-row,
two-factor-row,google-row}.tsx`; Test `features/auth/__tests__/account-actions.test.ts`.

**Interfaces:**
- `renameAction(fullName)`, `requestEmailChangeAction(email, stepUp: string | null)`, `confirmEmailChangeAction(code)`,
  `changePasswordAction(password, stepUp)`, `disableTotpAction(stepUp)`, `unlinkGoogleAction(stepUp)`; each ends with
  `refresh()`. `confirmEmailChangeAction` also calls `updateTag(SESSION_TAG)`. The password and email actions use
  the response flag to show when the user may need to end other sessions from Account settings.
- Rows: name = Hairline `InlineEdit` (`onSave` throws the action's error text to reopen); email = `Dialog` with
  `Field` + `Input` → `CodeInput`; password = `Dialog` with `PasswordInput strength` ("Đặt mật khẩu" when
  `has_password` is false); 2FA on = existing `IntentButton intent="external"` form on `accountAction("twoFactor")`,
  off = `Button` → step-up → `disableTotpAction`; Google: linked → `Button` "Huỷ liên kết" (disabled with a `Tooltip`
  when `has_password` is false); not linked → external form `accountAction("linkGoogle")`. A `stepUp` failure opens
  `StepUpDialog` with the row's purpose, then retries the action with the token.
- [ ] **Step 1: failing tests:** `rename trims and refuses empty`; `password_policy shows Keycloak's reason`;
  `email confirm refreshes the session tag`; `unlink without a password maps last_credential`;
  `account action accepts linkGoogle and refuses UPDATE_PASSWORD` (`account-action.test.ts`).
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): native name, email, password, two-factor and Google rows`

**Standards:** `.claude/rules/ui.md`, `.claude/rules/i18n.md`, `.claude/rules/dashboard-data.md`, skills
`hairline-ui`, `design-system`.

### Task W4: sessions, deletion, page assembly, console removal

**Files:** Create `.../settings/account/sessions-row.tsx`; Modify `.../settings/account/page.tsx`,
`delete-account-row.tsx`, `features/auth/actions.ts` (`deleteAccountAction(stepUp: string | null)`),
`packages/auth/src/types.ts`, `packages/auth/src/keycloak/server.ts` (remove `accountConsoleUrl`),
`features/auth/__tests__/delete-account.test.ts`, `features/auth/queries.ts` (`getAccount`, `getSessions` with
`React.cache`, keyed by nothing secret).

**Interfaces:**
- `endSessionAction(id)`, `endOtherSessionsAction()`.
- Sessions: a `Tile` list, one row per session: client names, `ip`, `RelativeTime` of `last_access`, `Badge`
  "Phiên này" on `current`; `ConfirmAction` to end a non-current one; `Button` "Đăng xuất nơi khác" when more than one;
  no other sessions → `EmptyState`.
- Delete: the confirm runs `deleteAccountAction(token)`; `stepUp` → `StepUpDialog purpose="delete"` first, then the
  existing `DeleteRow` confirm.
- Page: loads `getAccount()` and `getSessions()` in `Promise.all` inside the existing `Suspense`; the profile
  section drops the external "edit" button (name is inline now). The `action=reauth` status gets its `Alert`.
- [ ] **Step 1: failing tests:** `delete-account.test.ts`: `passes the step-up token`, `step_up_required returns
  stepUp`; `account-actions.test.ts`: `ending another user's session maps session_not_found`.
- [ ] **Step 2:** FAIL. **Step 3:** implement; `grep -rn accountConsoleUrl apps packages` → none.
- [ ] **Step 4:** PASS. **Step 5: commit** `feat(auth): native sessions and step-up before deleting the account`

**Standards:** `.claude/rules/ui.md` (EmptyState, progressive disclosure), `.claude/rules/auth.md`, skills
`hairline-ui`, `design-system`.

### Task W5: forgot password page

**Files:** Create `apps/dashboard/app/[locale]/(auth)/forgot-password/page.tsx`,
`features/auth/components/forgot-password-form.tsx`; Modify `config/routes.ts` (`FORGOT_PASSWORD_PATH =
"/forgot-password"`, added to `AUTH_PAGES`), `features/auth/actions.ts` (`forgotPasswordAction(email)`), the sign-in
page (link "Quên mật khẩu?" under the email button), `features/auth/__tests__/account-actions.test.ts`.

**Interfaces:** `forgotPasswordAction(email): Promise<{ ok: true } | ActionFailure>`: Zod email → visitor from
`x-real-ip`/`x-forwarded-for` as `createDemoGuest` → `requestPasswordReset`; 202 → `{ ok: true }` (the page always
says "if an account exists, a mail is on its way"); 429 → rate text. Form: `Field` + `Input type="email"` +
`StatusButton`, inside the auth frame (`AuthMain`, `AuthBody`, `AuthHeading`).
- [ ] **Step 1: failing tests:** `forgot password always reports sent on 202`; `invalid email never calls the API`;
  `429 returns the wait text`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): native forgot password page`

**Standards:** `.claude/rules/auth.md` (auth pages list), `.claude/rules/ui.md`, `.claude/rules/i18n.md`, skills
`hairline-ui`, `design-system`.

### Task W6: copy, docs and the browser check

- [ ] **Step 1:** i18n `apps/dashboard/messages/{vi,en}/auth.json`: keys under `auth.account` for every new row,
  dialog, error code and status (`reauth`), `auth.forgotPassword.*`, `auth.signIn.forgot`; drop
  `sessions.open`, `profile.edit`, `password.open`. `tsc` proves en has every key.
- [ ] **Step 2:** docs: `docs/authentication.md`, `docs/providers.md` (account console gone, step-up, `reauth`).
- [ ] **Step 3:** run the sdlc `verify` and `pnpm build` → green.
- [ ] **Step 4: browser check** (backend stage done, local stack, Mailpit at http://localhost:21099): as an email
  user: rename; change password (code from Mailpit), other browser session ends; change email (code to the new
  address, old address gets the notice); list sessions, end one; 2FA on in Keycloak, then a 2FA-protected change
  goes through "Xác minh lại"; 2FA off; Google link (after B12) and unlink; forgot password from sign-in; delete a
  throwaway account. 375/768/1024/1440 px, both themes, `vi` and `/en`. Write what was exercised into the stage
  report.
- [ ] **Step 5: commit** `docs(auth): native account settings on the web`

**Standards:** `.claude/rules/i18n.md`, `.claude/rules/ui.md`, `docs/writing-standard.md`.

---

## Stage 3: App (wattprint-expo)

Starts from the API contract above, in parallel with stage 1. Verify per task: `pnpm jest <file>`; at stage end
`pnpm format:check && pnpm check` and `npx expo-doctor`.

UI standards for every app UI task: `docs/design-system.md`, `docs/components.md`, rule card `.claude/rules/ui.md`
(Gluestack parts in `src/components/ui`, Uniwind tokens, 48 dp targets, i18n keys in en and vi). Parts used:
`ListGroup`/`ListRow`, `Actionsheet` + `SheetHeader` (every flow), `FormField` + `Input` (`keyboardType="number-pad"`,
`textContentType="oneTimeCode"`, `autoComplete="one-time-code"`, `maxLength={6}` for codes; `secureTextEntry` for
passwords), `Button`, `Banner`, `Badge`, `ConfirmDialog`, `showSnackbar`, states from `components/states`.

### Task A1: profile API, schemas, queries

**Files:** Modify `src/features/profile/{schemas,api,queries}.ts`; Test `src/features/profile/api.test.ts`.

**Interfaces:**
- `schemas.ts`: the API contract's Zod block (`accountSchema`, `sessionsSchema`, `stepUpTokenSchema`, `userSchema`
  reused from `@/lib/auth-service`).
- `api.ts` (all through `apiClient.request` with a `schema`): `fetchAccount(signal?)`, `renameMe(fullName)`,
  `fetchSessions(signal?)`, `endSession(id)`, `endOtherSessions()`, `sendStepUp(purpose)`, `verifyStepUp(purpose,
  code)`, `changePassword(password, stepUp?)`, `requestEmailChange(email, stepUp?)`, `confirmEmailChange(code)`,
  `unlinkGoogle(stepUp?)`, `disableTotp(stepUp?)`, `deleteMe(stepUp?)` (signature change, keeps
  `beforeAccountDeletion`). `stepUp` → header `X-Step-Up` only when given. 204/202 bodies: `z.undefined()`.
  Password and email confirmation parse their 200 response schemas. Use the response flag to show when the user
  may need to end other sessions from Account settings.
- `queries.ts`: `profileKeys.account = ['profile', 'account']`, `profileKeys.sessions = ['profile', 'sessions']`,
  `accountQuery()`, `sessionsQuery()`.
- [ ] **Step 1: failing tests:** `sends X-Step-Up only when given`; `fetchSessions throws ContractError on a bad
  shape`; `deleteMe passes the step-up header`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(profile): account settings API`

**Standards:** `.claude/rules/data-layer.md`, `docs/data-fetching.md`.

### Task A2: hooks, step-up and re-sign-in

**Files:**
- Create: `src/features/profile/hooks/use-account.ts` (`useAccount`, `useSessions`),
  `src/features/profile/hooks/use-account-mutations.ts` (+ `.test.tsx`), `src/features/profile/step-up-error.ts`
  (+ `.test.ts`), `src/features/auth/hooks/use-reauthenticate.ts` (+ `.test.tsx`)
- Modify: `src/lib/auth-service.ts` (+ test), `src/lib/auth-client.ts`, `src/features/auth/hooks/use-account-action.ts`

**Interfaces:**
- `use-account-mutations.ts`: `useSendStepUp()`, `useVerifyStepUp()` (returns the token), `useRename()`,
  `useChangePassword()`, `useRequestEmailChange()`, `useConfirmEmailChange()`, `useEndSession()`,
  `useEndOtherSessions()`, `useUnlinkGoogle()`, `useDisableTotp()`. Each invalidates `profileKeys.account`,
  `profileKeys.me` or `profileKeys.sessions` as its change needs. `useDeleteAccount` takes `stepUp?: string`.
- `step-up-error.ts`: `isStepUpRequired(error): boolean` (ApiError 403, code `step_up_required`);
  `accountErrorKey(error): string | null` maps `code_invalid`, `rate_limited`, `step_up_browser`, `password_policy`,
  `email_taken`, `last_credential`, `session_not_found`, `account_admin_unavailable`, `mail_unavailable` to i18n keys.
- `auth-service.ts`: `AccountAction = 'CONFIGURE_TOTP' | 'idp_link:google'`; `ReauthOptions.promptReauth?: () =>
  Promise<ActionCode | null>`; `reauthenticate(): Promise<ActionResult>` sharing the code exchange and the `sub`
  check of `runAction` (extract `exchangeAction(auth: ActionCode, current: string)`); success saves the new refresh
  token and returns the access token. `auth-client.ts`: `promptReauth()` = the same `AuthRequest` as `promptAction`
  with `prompt: Prompt.Login` and `extraParams: { max_age: '0', ui_locales }`, no `kc_action`.
- `useReauthenticate()`: mutation → `authService.reauthenticate()`; success → `primeAccessToken(accessToken)`.
- `useAccountAction`: unchanged API, new action type.
- [ ] **Step 1: failing tests:** `auth-service.test.ts`: `reauthenticate exchanges the code and keeps the
  session`, `reauthenticate refuses another account (mismatch) and revokes its token`, `runAction no longer accepts
  UPDATE_PASSWORD` (type test via `// @ts-expect-error`); `step-up-error.test.ts`: `403 step_up_required is
  recognised`, `401 is not`; `use-account-mutations.test.tsx`: `rename invalidates me and account`,
  `ending a session invalidates sessions`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(profile): account hooks, step-up and browser re-sign-in`

**Standards:** `.claude/rules/auth.md` (lane L paths; tokens in SecureStore; rotation), `.claude/rules/data-layer.md`.

### Task A3: account screen and sheets

**Files:**
- Create: `src/screens/settings/step-up-sheet.tsx`, `name-sheet.tsx`, `password-sheet.tsx`, `email-sheet.tsx`,
  `sessions.tsx` (+ `sessions.test.tsx`), route `src/app/(app)/settings/sessions.tsx`
- Modify: `src/screens/settings/account.tsx` (+ `account.test.tsx`)

**Interfaces:**
- `StepUpSheet({ purpose, totp, isOpen, onClose, onVerified: (token: string | null) => void })`: non-TOTP: send
  button → code `Input` → verify; TOTP: one `Button` → `useReauthenticate`, `onVerified(null)` on `success`,
  snackbar on `mismatch`/`cancelled`.
- Account rows: name (opens `NameSheet`), email (`EmailSheet`: new address, then code), password (`PasswordSheet`,
  "Set password" when `has_password` is false), 2FA (on: `useAccountAction('CONFIGURE_TOTP')`; off: step-up →
  `useDisableTotp`), Google (linked: step-up → `useUnlinkGoogle`, disabled when no password, with a hint; not linked:
  `useAccountAction('idp_link:google')`), sessions (navigates to `sessions`), language, delete. Every sensitive
  mutation: on `isStepUpRequired` open `StepUpSheet`, then retry with the token. Delete: step-up sheet first, then
  the existing `ConfirmDialog`. Guests keep today's disabled rows.
- `sessions.tsx`: `useSessions`; rows with client names, `ip`, last access (`Intl.RelativeTimeFormat` through the
  i18n helpers already used for times), `Badge` on current; a row press asks `ConfirmDialog` then `useEndSession`;
  "Sign out everywhere else" button; states from `components/states`.
- Remove `handleOpenSessions`, the `env.EXPO_PUBLIC_KEYCLOAK_URL/account` link and the `UPDATE_PROFILE`/
  `UPDATE_PASSWORD` calls.
- [ ] **Step 1: failing tests:** `account.test.tsx`: `delete asks for step-up before the confirm dialog`,
  `a TOTP user sees the browser check, not a code`, `Google unlink is disabled without a password`, `no row opens the
  account console`; `sessions.test.tsx`: `the current session has no end button`, `ending a session asks first`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(settings): native account screens`

**Standards:** `.claude/rules/ui.md`, `docs/design-system.md`, `docs/components.md`.

### Task A4: forgot password screen

**Files:** Create `src/screens/auth/forgot-password.tsx` (+ test), route `src/app/(auth)/forgot-password.tsx`,
`src/features/auth/hooks/use-forgot-password.ts` (+ test); Modify `src/screens/auth/sign-in.tsx` (+ test): link
"Quên mật khẩu?".

**Interfaces:** `useForgotPassword()`: mutation → `apiClient.request('/users/password-reset', { method: 'POST',
auth: false, body: { email }, schema: z.undefined() })`. The screen always shows the same "sent" banner on success;
429 → wait text; validation with Zod email before the call.
- [ ] **Step 1: failing tests:** `sends without a token`; `invalid email makes no request`; `sign-in links to
  forgot password`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5: commit**
  `feat(auth): native forgot password screen`

**Standards:** `.claude/rules/auth.md`, `.claude/rules/data-layer.md`, `.claude/rules/ui.md`.

### Task A5: copy, docs and the device check

- [ ] **Step 1:** i18n `src/i18n/locales/areas/account.{en,vi}.json` and `auth.{en,vi}.json`: keys for every row,
  sheet, error code and status; drop `actionStatus.openFailed` if unused. `src/i18n/locales.test.ts` proves parity.
- [ ] **Step 2:** docs that mention the account console or `UPDATE_PASSWORD` (`grep -rn "account console\|
  UPDATE_PASSWORD\|/account\`" docs README.md`), and `.claude/skills/wattprint-base` if it states them.
- [ ] **Step 3:** `pnpm format:check && pnpm check` and `npx expo-doctor` → green.
- [ ] **Step 4: device check** (AGENTS.md "Device verification", backend stage done): the same scenario list as
  Task W6 Step 4 on the physical Android phone, plus: a session started on the web appears in the app's list and
  can be ended from there; after a password change in the app, the web session ends. Record what was exercised.
- [ ] **Step 5: commit** `docs(settings): native account settings in the app`

**Standards:** `.claude/rules/ui.md`, AGENTS.md doc maintenance.

---

## Order and hand-offs

- Stages 2 and 3 build against the contract with mocked HTTP; their browser and device checks (W6, A5) wait for
  B1-B10 on the local stack, and the Google link check waits for B12.
- B2 runs as soon as B1's script has run; its answers can change B3 (policy check), B5 (one-word names) and B8
  (username). Report them to the coordinator in one message.
- Release: backend (B1-B11) and both clients go out together (spec, Areas of concern); B12 follows on its own with
  the owner's prod step.
