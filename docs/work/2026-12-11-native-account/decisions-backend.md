# Backend decisions: native account settings (Stage 1)

## B1: `account-admin-client.sh` and `.env` secret handling

- `keycloak/scripts/account-admin-client.sh` refuses to run with an empty `ACCOUNT_ADMIN_CLIENT_SECRET` by default (safe for production), and adds `--write-env` for local dev to generate a 32-byte hex secret and write it to `.env` without echoing it.
- On `account` in `docker-compose.yml` and `docker-compose.prod.yml`, SMTP uses the same six variables as `notification` (`SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_STARTTLS`), without `SMTP_AUTH` (Python `smtplib` authenticates whenever `SMTP_USER` is non-empty, matching `notification_service`).
- In `.env.prod.example`, `ACCOUNT_ADMIN_CLIENT_SECRET` is documented as a commented entry (like `SMTP_*`), because `.env.prod` layers over `.env` and an uncommented empty line would blank out the secret in `.env`.

## B2: Live checks against Keycloak 26.2 (`wattprint` realm)

| Check | Result | Action / consequence |
| --- | --- | --- |
| `test_admin_reset_applies_the_password_policy` | **PASS** — Admin `PUT /users/{id}/reset-password` enforces the realm's `passwordPolicy` (short password rejected with HTTP 400 + `error_description`). | No duplicate client-side `check_password_policy` needed in `keycloak_admin.py` (B3/B7). |
| `test_access_token_has_sid_and_auth_time` | **PASS (Authorization Code flow)** — Client scope `basic` is already a default scope on `wattprint-web` and `wattprint-mobile` and already contains the `auth_time` mapper (`oidc-usersessionmodel-note-mapper`, `user.session.note=AUTH_TIME`, `access.token.claim=true`). Authorization Code + PKCE tokens carry both `sid` (str) and `auth_time` (int). Direct Access Grant (ROPC/password grant, used only for demo guests) does not populate Keycloak's `AUTH_TIME` session note, so `auth_time` is absent on password-grant tokens. | No mapper addition needed in realm JSON or script. `test_access_token_has_sid_and_auth_time` exercises Authorization Code + PKCE (`prompt=login&max_age=0`), matching web and mobile sign-in. |
| `test_manage_users_lists_and_deletes_sessions` | **PASS** — `wattprint-account-admin` (`manage-users`, `view-users`) lists user sessions (`sid` matches `id`) and `DELETE /admin/realms/wattprint/sessions/{sid}` revokes the session immediately (refresh grant returns 400 `invalid_grant`). | B6 works as planned without extra roles. |
| `test_email_change_moves_the_username` | **PASS** — With `registrationEmailAsUsername: true`, `update_user(sub, {"email": new, "emailVerified": True})` automatically moves `username` to `new`. | B8 does not need to send `username` separately. |
| `test_single_word_name_needs_no_profile_update` | **FAILED initially, then FIXED -> PASS** — Keycloak's default declarative User Profile required `lastName` for role `user`, so setting `lastName=""` left the account failing login with `Account is not fully set up`. | Removed `required` from `lastName` in the running realm's User Profile via `keycloak/scripts/account-admin-client.sh` (`kcadm.sh update users/profile -r wattprint -f -`) and persisted `org.keycloak.userprofile.UserProfileProvider` in `keycloak/realm/wattprint-realm.json` for fresh stacks. B5 splits single-word names to `firstName=name, lastName=""` without repeating the word. |
| `test_unknown_email_lookup_is_empty` | **PASS** — `find_by_email` returns `[]` for an unknown email. | B8/B10 work as planned. |

## B8/B10: Email validation without `email-validator`

- `email-validator` (for `pydantic.EmailStr`) is not installed in `pyproject.toml` or the service Docker images (`schema_user.py` already documents Keycloak as the validator of record).
- `schema_account.py` defines `EmailAddress` with `StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=320, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")`, matching the frozen Zod contract (`z.string().email().max(320)`) and returning FastAPI 422 `validation_error` on malformed addresses without adding a package.

## R1: Account changes and session revocation

- Password changes return 200 with `sessions_revoked`. Email confirmations return the updated user with the same
  flag. A credential change can succeed before Keycloak fails to end another session. The 200 tells clients the
  change took effect. A false flag after one retry, or when the token has no `sid`, tells clients and security
  notices that the user may need to end other sessions from Account settings.
- Email confirmation commits the attempt count first. It claims the code before updating Keycloak and commits the
  claim with the account change. A Keycloak 409 or 503 or a local email conflict releases the claim on rollback.
  Holding the code lock during conflict recovery prevents a retry from racing the Keycloak rollback.
- Keycloak 26.4.7 refused the split name `Hùng & Lan` with HTTP 400 and
  `errorMessage: error-person-name-invalid-character`. The rename route returns that message as 422
  `validation_error`.
- The admin provisioning script uses Python to encode the client secret as JSON on stdin. Python is required
  when creating or updating the client. The read-only `--check` still works without it.
