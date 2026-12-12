# Keycloak auth

How WattPrint signs users in and checks who they are: the realm, the five clients, native account settings, and what each of the backend, the web dashboard, the mobile app and the text2sql service verifies. Database and home roles are in [design.md](../database/design.md).

## Containers and clients

Keycloak 26.4.7 (pinned to `quay.io/keycloak/keycloak:26.4.7` for `kc_action=idp_link:google`) runs in `docker-compose.yml` (`keycloak` and `keycloak-db`) with `start --import-realm`. It imports realm `wattprint` from `keycloak/realm/wattprint-realm.json`. Production uses `https://auth-wattprint.ript.vn`. The container listens on port 11095 (`KEYCLOAK_PORT`). Demo Compose publishes port 21095. Upgrading from 26.2 to 26.4.7 runs Liquibase schema migrations automatically on startup; database schema upgrades are not reversible in place, so always take a `pg_dump` of `keycloak-db` before upgrading.

| Client | Type | Used by | Notes |
|---|---|---|---|
| `wattprint-web` | confidential, PKCE S256 | dashboard (`wattprint-nextjs`) | redirect `/auth/callback` on 11092, 11091 and `wattprint-web.vercel.app`. The only client with Direct Access Grants on, for demo guests |
| `wattprint-mobile` | public, PKCE S256 | Expo app | redirect `wattprint://auth`, `wattprint-dev://auth`, `wattprint-preview://auth` |
| `wattprint-api` | bearer-only | FastAPI | its name is the token audience (`KEYCLOAK_AUDIENCE`) |
| `wattprint-demo-admin` | service account | FastAPI | roles `manage-users` and `view-users` of `realm-management`. Secret is `DEMO_ADMIN_CLIENT_SECRET` |
| `wattprint-account-admin` | service account | FastAPI (`account`) | roles `manage-users` and `view-users` of `realm-management` for native account settings. Secret is `ACCOUNT_ADMIN_CLIENT_SECRET`. Added to a running realm with `keycloak/scripts/account-admin-client.sh` |

Realm settings that matter:

| Setting | Value |
|---|---|
| Sign-up | on (`registrationAllowed`), email as username, email verification and password reset on |
| Login theme | `wattprint` from `wattprint-nextjs/apps/keycloak-theme` (Keycloakify), mounted from `keycloak/providers/`. Dark, except client `wattprint-mobile`, which follows the device (`prefers-color-scheme`). The jar is committed (`keycloak/providers/wattprint-keycloak-theme.jar`); after a theme change run `pnpm --filter keycloak-theme build:jar` there, then restart Keycloak |
| Languages | `vi` (default) and `en`, picked by `ui_locales` |
| Google | identity provider `google`. Clients that send `kc_idp_hint=google` skip the login page |
| Default roles | `default-roles-wattprint` = `user`, `offline_access`, `uma_authorization`. The role `admin` exists for staff |
| Password policy | 12 or more characters, an uppercase, a lowercase, a digit, a special character, not the username |
| Brute force | lockout after 10 failures (`failureFactor`), wait grows by 60 s up to 900 s |
| Tokens | access token 900 s, refresh-token rotation on (`revokeRefreshToken`, `refreshTokenMaxReuse` 0) |
| Mail | `SMTP_*`. Dev default is the `mailpit` service, inbox http://localhost:21099 |

![PKCE sign-in: the client sends a code_challenge, trades the code and code_verifier for tokens at Keycloak, then calls the API through Envoy, which checks the token with Keycloak's JWKS](../diagrams/keycloak-pkce-sequence.svg)

*Figure 1. Sign-in with PKCE and the token check in Envoy (`jwt_authn`).*

## What each side verifies

| Side | Checks | Source |
|---|---|---|
| Envoy | RS256 signature by JWKS, `iss`, `aud`, `exp` (`jwt_authn`) | `envoy/envoy.yaml` |
| FastAPI | `typ` = `Bearer`, `azp` in `KEYCLOAK_CLIENT_IDS` in `/internal/authz`; without the gateway (`TRUST_GATEWAY_HEADERS` off) the full check, signature included | `services/account/account_service/routes/internal.py`, `services/account/account_service/services/token.py` |
| Web | `iss`, `exp`, `sub`, `typ`, `azp` = `KEYCLOAK_CLIENT_ID`. It does not check `aud` | [JWKS client](../../../../wattprint-nextjs/packages/auth/src/keycloak/jwks.ts) |
| Mobile | does not verify tokens. It stores the refresh token in SecureStore and sends the access token to the API | [Expo auth client](../../../../wattprint-expo/src/lib/auth-client.ts), [auth service](../../../../wattprint-expo/src/lib/auth-service.ts) |
| text2sql | no JWT. Every route but health needs `X-Service-Key` (`TEXT2SQL_SERVICE_KEY`); an empty key stops the service from starting. Chat also checks the signed claim | `services/text2sql/text2sql_service/dependencies.py`, `modules/text2sql/services/claim_scope.py` |

FastAPI on the first valid request makes the `tb_users` row with a local UUIDv7 `id` and stores `sub` in `keycloak_sub` (`provision_user`). Errors: behind Envoy a bad token or a JWKS that cannot be fetched gives 401 `invalid_credentials` from the gateway (a dead `/internal/authz` gives 503 `gateway_unavailable`); a bare api answers 503 for an unreachable JWKS and 401 for a bad token; an inactive user gives 403 `inactive_user`, an email that belongs to another `sub` gives 409 `email_taken`.

Roles come from `realm_access.roles`. The backend reads only `admin` (`GET /users`, 403 `admin_required`). Access inside a home is not a Keycloak role. It is the `tb_home_member` row: `owner`, `member` or `viewer`, and `detail` `full` or `daily` (`services/core/app/modules/home/dependencies.py`). The web maps any role it does not know to `customer` and uses only `account:view`.

## Clients

| Client | Sign-in | Session | Sign-out |
|---|---|---|---|
| Web | server actions `signInWithGoogleAction` and `signInWithEmailAction`, callback `web:apps/dashboard/app/auth/callback/route.ts` | httpOnly cookies `nmb-dashboard-auth.{access,refresh,id}`. The [Dashboard proxy](../../../../wattprint-nextjs/apps/dashboard/proxy.ts) refreshes when under 60 s is left | RP-initiated: `id_token_hint` and `post_logout_redirect_uri` (`/sign-in`, `/en/sign-in` on the client). Back-channel POST when the id cookie is missing |
| Mobile | system browser, PKCE, always `kc_idp_hint=google`; demo guests: no browser, see below | refresh token in SecureStore, access token in memory | back-channel POST of the refresh token, best effort |

The web verifies the access token locally. It never calls Keycloak to learn who the user is. A 401 from FastAPI sends the user to `/auth/expired`, which clears the cookies. Details: [authentication.md](https://github.com/daFoggo/wattprint-nextjs/blob/main/docs/authentication.md).

## Demo access

| Case | Call | Result |
|---|---|---|
| List | `GET /api/v1/demo/homes`, public | seeded homes of `scripts/demo_homes.toml`, no emails |
| Real account views a home | `POST /api/v1/demo/homes/{key}/view` | the account becomes a read-only `viewer`. 409 `demo_not_for_members` for a member of a real home |
| Guest (web) | `POST /api/v1/demo/homes/{key}/guest`, no token, `X-Demo-Secret` | tokens of a new guest viewer |
| Guest (mobile) | `POST /api/v1/demo/homes/{key}/guest/mobile`, no token, no secret | the same |
| Guest refresh | `POST /api/v1/demo/guest/refresh`, form `refresh_token` | new tokens; 400 `invalid_grant`; 503 `demo_unavailable` (the app keeps its session) |
| Guest sign-out | `POST /api/v1/demo/guest/logout`, form `refresh_token` | 204; 400 `invalid_grant`; 503 `demo_unavailable` (the app keeps its session) |

A viewer gets 403 `home_read_only` on every write to the home. No alert or weekly mail goes to a viewer.

Guest flow, from `services/account/account_service/routes/demo.py` and `services/account/account_service/services/demo.py`:

1. Web only. The dashboard sends `X-Demo-Secret` (the `wattprint-web` client secret). A wrong value gives 403 `demo_forbidden`. It also sends `X-Demo-Visitor`, the visitor address.
2. FastAPI logs in as `wattprint-demo-admin` and creates the user `guest-<hex>@guest.wattprint.local` with a random password that is never stored.
3. It password-grants the guest through `wattprint-web` and adds a `viewer` row on the home.
4. Limits: 5 guests a minute per visitor, 20 a minute in all (429 `demo_rate_limited`), 500 at once (503 `demo_full`). The minute windows count per API process. A guest lives 24 h. Each call purges up to 50 expired guests.
5. A failure after the Keycloak user exists deletes it again. A missing Keycloak or secret gives 503 `demo_unavailable`.

Mobile guests. The app cannot keep a secret and the tokens belong to `wattprint-web`, so the account service refreshes and signs out for it. The realm is unchanged.

- `tb_guest_provision.channel` is `web` or `mobile`. At most 100 mobile guests live at once (503 `demo_full`), inside the 500.
- The per-visitor limit uses `x-client-ip`, which Envoy overwrites with the address it trusts; `X-Demo-Visitor` is not read. Set `XFF_TRUSTED_HOPS` to the number of proxies in front of Envoy ([deploy.md](../deploy.md)).
- Refresh and sign-out first require the token's `sub` (read unverified, as a filter) to be an `ACTIVE` guest, and only then call Keycloak, which verifies the token. A real account's token never reaches Keycloak this way.
- Device attestation (Play Integrity) is not done; add it if the endpoint is abused.

## Account deletion

`DELETE /api/v1/users/me` requires a fresh identity check (`X-Step-Up` for purpose `delete`, or `auth_time` at most 300 s old; missing proof answers 403 `step_up_required`) and refuses demo guests (403 `guest_account`). It runs a saga (`services/account/account_service/services/account.py`): the account stops working, then energy, copilot and notification erase their data in that order, then the Keycloak user is deleted and the account row last. It returns 204 when done, or 202 with `saga_id` when it is still running; a sweeper finishes it. Expired guests are purged through the same saga.

| Case | Result |
|---|---|
| Missing or expired step-up proof | 403 `step_up_required`, nothing erased |
| Demo guest | 403 `guest_account` |
| `DEMO_ADMIN_CLIENT_SECRET` unset | 503 `account_delete_unavailable`, checked before anything is erased |
| Owner while others belong to the home | 409 `home_has_members`, nothing erased. Viewers count as others |
| A delete is already running | 409 `account_deleting` |
| Energy refuses | 503 `account_delete_unavailable`, the account works again |
| A service or Keycloak is down | 202; retried until it succeeds |

## Account settings

Every account task except sign-in, turning 2FA on (`kc_action=CONFIGURE_TOTP`), linking Google (`kc_action=idp_link:google`), and the link inside a forgot-password email runs through native routes in `services/account/account_service/routes/account.py`. All authenticated routes refuse demo guests (`@guest.wattprint.local`) with 403 `guest_account` and require `ACCOUNT_ADMIN_CLIENT_SECRET` (empty answers 503 `account_admin_unavailable`).

### Step-up verification

Sensitive changes (`password`, `email`, `unlink_google`, `totp_off`, `delete`) accept either of two proofs:

1. A fresh browser sign-in whose verified access token carries `auth_time` at most 300 s old. Envoy forwards `Authorization` (`forward: true`), and `get_token_claims` verifies the bearer token and checks its `sub`.
2. A single-use `X-Step-Up` token (5 min TTL, stored hashed in `tb_account_codes` under `step_up:<purpose>`). Non-TOTP users request a 6-digit code (`POST /api/v1/users/me/step-up`, 10 min TTL, 5 tries, atomic `attempts` counter) and exchange it at `POST /api/v1/users/me/step-up/verify`. The step-up token is consumed in the mutation's transaction and commits only when the change succeeds, so a 422 or 503 refusal leaves the token usable.

TOTP users receive 409 `step_up_browser` on `POST /api/v1/users/me/step-up` and re-authenticate in the browser (`prompt=login&max_age=0`).

### Routes and error codes

| Route | Proof | Success | Errors (`code`) |
|---|---|---|---|
| `GET /api/v1/users/me/account` | Bearer | 200 account flags | 403 `guest_account`, 503 `account_admin_unavailable` |
| `PATCH /api/v1/users/me` | Bearer | 200 user | 403 `guest_account`, 422 `validation_error`, 503 `account_admin_unavailable` |
| `GET /api/v1/users/me/sessions` | Bearer | 200 sessions (`current` from `sid`) | 403 `guest_account`, 503 `account_admin_unavailable` |
| `DELETE /api/v1/users/me/sessions/{session_id}` | Bearer | 204 | 404 `session_not_found`, 503 `account_admin_unavailable` |
| `POST /api/v1/users/me/sessions/sign-out-others` | Bearer | 204 | 503 `account_admin_unavailable` |
| `POST /api/v1/users/me/step-up` | Bearer | 202 | 409 `step_up_browser`, 429 `rate_limited`, 503 `account_admin_unavailable`, `mail_unavailable` |
| `POST /api/v1/users/me/step-up/verify` | Bearer | 200 `{token, expires_in: 300}` | 400 `code_invalid` (`attempts_left`) |
| `PUT /api/v1/users/me/password` | Step-up (`password`) | 200 `{sessions_revoked}` | 403 `step_up_required`, 422 `password_policy`, 503 `account_admin_unavailable` |
| `POST /api/v1/users/me/email` | Step-up (`email`) | 202 | 403 `step_up_required`, 409 `email_taken`, 429 `rate_limited`, 503 `mail_unavailable` |
| `POST /api/v1/users/me/email/confirm` | Bearer | 200 user with `sessions_revoked` | 400 `code_invalid`, 409 `email_taken`, 503 `account_admin_unavailable` |
| `DELETE /api/v1/users/me/identities/google` | Step-up (`unlink_google`) | 204 | 403 `step_up_required`, 409 `last_credential`, 503 `account_admin_unavailable` |
| `DELETE /api/v1/users/me/totp` | Step-up (`totp_off`) | 204 | 403 `step_up_required`, 503 `account_admin_unavailable` |
| `POST /api/v1/users/password-reset` | Public (no token) | 202 always | 422 `validation_error`, 429 `rate_limited` |

`DELETE /api/v1/users/me/sessions/{session_id}` lists the caller's own sessions first and returns 404 `session_not_found` without calling Keycloak DELETE if the id is absent (IDOR protection). `POST /api/v1/users/me/sessions/sign-out-others` loops `DELETE /admin/realms/wattprint/sessions/{id}` for every session whose id differs from the token's `sid`.

A false `sessions_revoked` means the password or email changed and the user may need to end other sessions
from Account settings.

### Rate limits and mail

- Step-up and email-change code mail: 5 per hour per account, counted from `tb_account_codes` rows (survives restarts). Failed SMTP sends roll back so they do not count.
- Forgot password (`POST /api/v1/users/password-reset`): 3 per hour per email and 20 per hour per IP in per-process sliding windows (429 `rate_limited`, `Retry-After: 3600`). The dashboard sends `X-Demo-Secret` (the `wattprint-web` secret) and `X-Demo-Visitor` so web callers do not share one server IP bucket. Keycloak lookup and `execute-actions-email ["UPDATE_PASSWORD"]` run in FastAPI `BackgroundTasks` after answering 202 so known and unknown emails answer identically.
- Mail language comes from Keycloak user attribute `locale` (`vi` or `en`, default `vi`). Every security change writes a row to `tb_account_audit`.

### Verified Keycloak behavior (live checks)

Run `KEYCLOAK_LIVE=1` with `services/account/tests/test_keycloak_live.py` to recheck these facts against the running realm:

- Admin `PUT /users/{id}/reset-password` enforces the realm `passwordPolicy` and returns 400 with `error_description`.
- Authorization Code + PKCE access tokens include both `sid` and `auth_time` through the default `basic` scope (`oidc-usersessionmodel-note-mapper` for `AUTH_TIME`); Direct Access Grant (demo guests only) omits `auth_time`.
- `wattprint-account-admin` (`manage-users`, `view-users`) lists user sessions (`id == sid`) and revokes them immediately (`DELETE /sessions/{id}` causes 400 `invalid_grant` on refresh).
- Updating `email` with `emailVerified: true` automatically moves `username` because `registrationEmailAsUsername` is enabled.
- `lastName` is optional in the realm's declarative User Profile (`keycloak/scripts/account-admin-client.sh` and `wattprint-realm.json`) so single-word names store `firstName=<name>, lastName=""` without blocking sign-in.
- `find_by_email` returns an empty list for an unknown address.

## Decisions

- Step-up mail is refused to TOTP users (409 `step_up_browser`): a user who enabled 2FA expects email access alone never to bypass their authenticator app, so they re-verify in the browser instead.
- `provision_user` sets `tb_users.full_name` from the token only when creating the row, never on subsequent requests. An access token lives 900 s and its old `name` claim would overwrite a rename made through `PATCH /api/v1/users/me`.
- Google sign-in for an email that already has a password account links only after re-authentication (flow `first broker login (re-auth)`). Without it, someone could pre-register a victim's address, wait for the victim to link Google, and keep a working password. The victim uses "Forgot password", which replaces that password.
- Change password rules only in the realm. The theme's sign-up checklist reads them from Keycloak.
- Never set `KEYCLOAKIFY_SPA_DEV_SERVER_PORT` outside local theme work. The theme would load scripts from `localhost` on the visitor's machine.
- A custom URL scheme for mobile is acceptable with PKCE. App Links would be stricter.

## Run

| Task | Command |
|---|---|
| Start | `docker compose up -d` |
| Provision account admin client | `ACCOUNT_ADMIN_CLIENT_SECRET=<secret> bash keycloak/scripts/account-admin-client.sh` (or `--write-env` locally) |
| Google photo on a running realm | `KEYCLOAK_ADMIN_PASSWORD=<password> bash keycloak/scripts/google-picture.sh` (the `picture` claim appears after the user's next Google sign-in) |
| Phone | `adb reverse tcp:11094 tcp:11094`, `tcp:21093`, `tcp:21095` |
| Env | `.env.example`: `KEYCLOAK_ADMIN_PASSWORD` (12 or more characters), `WATTPRINT_WEB_CLIENT_SECRET`, `DEMO_ADMIN_CLIENT_SECRET`, `ACCOUNT_ADMIN_CLIENT_SECRET`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` |

To re-import the realm, remove the `keycloak` and `keycloak-db` containers and the Keycloak database volume, then start again. A new realm gives users a new `sub`. Delete stale `tb_users` rows or they answer 409. The Google consent screen is in Testing mode: only listed test users can sign in.

## Open items

- At the reverse proxy, rate-limit `/login-actions/registration` and `/login-actions/reset-credentials` at the reverse proxy, add a captcha to sign-up, set real `SMTP_*` with SPF and DKIM.
- `default-roles-wattprint` keeps `offline_access`. Drop it if no client needs offline tokens.
- `sslRequired` is `external`. Production needs a domain, HTTPS and `sslRequired=all`.
- An access token stays valid until `exp` after sign-out. There is no revocation check.
