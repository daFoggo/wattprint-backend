# Keycloak auth

How WattPrint signs users in and checks who they are: the realm, the four clients, and what each of the backend, the web dashboard, the mobile app and the text2sql agent verifies. Database and home roles are in [design.md](../database/design.md).

## Containers and clients

Keycloak 26.2 runs in `docker-compose.yml` (`keycloak` and `keycloak-db`) with `start --import-realm`. It imports realm `wattprint` from `keycloak/realm/wattprint-realm.json`. Dev port is 11095 (`KEYCLOAK_PORT`).

| Client | Type | Used by | Notes |
|---|---|---|---|
| `wattprint-web` | confidential, PKCE S256 | dashboard (`wattprint-nextjs`) | redirect `/auth/callback` on 11092, 11091 and `wattprint.ptitai.org`. The only client with Direct Access Grants on, for demo guests |
| `wattprint-mobile` | public, PKCE S256 | Expo app | redirect `wattprint://auth`, `wattprint-dev://auth`, `wattprint-preview://auth` |
| `wattprint-api` | bearer-only | FastAPI | its name is the token audience (`KEYCLOAK_AUDIENCE`) |
| `wattprint-demo-admin` | service account | FastAPI | roles `manage-users` and `view-users` of `realm-management`. Secret is `DEMO_ADMIN_CLIENT_SECRET` |

Realm settings that matter:

| Setting | Value |
|---|---|
| Sign-up | on (`registrationAllowed`), email as username, email verification and password reset on |
| Login theme | `wattprint` from `wattprint-nextjs/apps/keycloak-theme` (Keycloakify), mounted from `keycloak/providers/`. The jar is not committed: run `pnpm --filter keycloak-theme build:jar` there, then restart Keycloak |
| Languages | `vi` (default) and `en`, picked by `ui_locales` |
| Google | identity provider `google`. Clients that send `kc_idp_hint=google` skip the login page |
| Default roles | `default-roles-wattprint` = `user`, `offline_access`, `uma_authorization`. The role `admin` exists for staff |
| Password policy | 12 or more characters, an uppercase, a lowercase, a digit, a special character, not the username |
| Brute force | lockout after 10 failures (`failureFactor`), wait grows by 60 s up to 900 s |
| Tokens | access token 900 s, refresh-token rotation on (`revokeRefreshToken`, `refreshTokenMaxReuse` 0) |
| Mail | `SMTP_*`. Dev default is the `mailpit` service, inbox http://localhost:11099 |

![PKCE sign-in: the client sends a code_challenge, trades the code and code_verifier for tokens at Keycloak, then calls FastAPI, which checks the token with Keycloak's JWKS](../diagrams/keycloak-pkce-sequence.svg)

*Figure 1. Sign-in with PKCE and the token check in FastAPI.*

## What each side verifies

| Side | Checks | Source |
|---|---|---|
| Envoy | RS256 signature by JWKS, `iss`, `aud`, `exp` (`jwt_authn`) | `envoy/envoy.yaml` |
| FastAPI | `typ` = `Bearer`, `azp` in `KEYCLOAK_CLIENT_IDS` in `/internal/authz`; without the gateway (`TRUST_GATEWAY_HEADERS` off) the full check, signature included | `app/modules/auth/routes/internal.py`, `app/modules/auth/services/token.py` |
| Web | `iss`, `exp`, `sub`, `typ`, `azp` = `KEYCLOAK_CLIENT_ID`. It does not check `aud` | `wattprint-nextjs/packages/auth/src/keycloak/jwks.ts` |
| Mobile | does not verify tokens. It stores the refresh token in SecureStore and sends the access token to the API | `wattprint-expo/src/lib/auth-client.ts`, `auth-service.ts` |
| text2sql agent | no JWT. FastAPI sends `X-Service-Key` (`TEXT2SQL_SERVICE_KEY`). The agent requires it only when its own `TEXT2SQL_SERVICE_KEY` is set | `services/copilot/copilot_service/services/tools.py`, agent `router_chat.py:20-28` |

FastAPI on the first valid request makes the `tb_users` row with a local UUIDv7 `id` and stores `sub` in `keycloak_sub` (`provision_user`). Errors: behind Envoy a bad token or a JWKS that cannot be fetched gives 401 `invalid_credentials` from the gateway (a dead `/internal/authz` gives 503 `gateway_unavailable`); a bare api answers 503 for an unreachable JWKS and 401 for a bad token; an inactive user gives 403 `inactive_user`, an email that belongs to another `sub` gives 409 `email_taken`.

Roles come from `realm_access.roles`. The backend reads only `admin` (`GET /users`, 403 `admin_required`). Access inside a home is not a Keycloak role. It is the `tb_home_member` row: `owner`, `member` or `viewer`, and `detail` `full` or `daily` (`app/modules/home/dependencies.py`). The web maps any role it does not know to `customer` and uses only `account:view`.

## Clients

| Client | Sign-in | Session | Sign-out |
|---|---|---|---|
| Web | server actions `signInWithGoogleAction` and `signInWithEmailAction`, callback `web:apps/dashboard/app/auth/callback/route.ts` | httpOnly cookies `nmb-dashboard-auth.{access,refresh,id}`. `proxy.ts` refreshes when under 60 s is left | RP-initiated: `id_token_hint` and `post_logout_redirect_uri` (`/sign-in`, `/en/sign-in` on the client). Back-channel POST when the id cookie is missing |
| Mobile | system browser, PKCE, always `kc_idp_hint=google` | refresh token in SecureStore, access token in memory | back-channel POST of the refresh token, best effort |

The web verifies the access token locally. It never calls Keycloak to learn who the user is. A 401 from FastAPI sends the user to `/auth/expired`, which clears the cookies. Details: [authentication.md](https://github.com/daFoggo/wattprint-nextjs/blob/main/docs/authentication.md).

## Demo access

| Case | Call | Result |
|---|---|---|
| List | `GET /api/v1/demo/homes`, public | seeded homes of `scripts/demo_homes.toml`, no emails |
| Real account views a home | `POST /api/v1/demo/homes/{key}/view` | the account becomes a read-only `viewer`. 409 `demo_not_for_members` for a member of a real home |
| Guest | `POST /api/v1/demo/homes/{key}/guest`, no token | tokens of a new guest viewer |

A viewer gets 403 `home_read_only` on every write to the home. No alert or weekly mail goes to a viewer.

Guest flow, from `app/modules/auth/routes/demo.py` and `services/demo.py`:

1. The dashboard sends `X-Demo-Secret` (the `wattprint-web` client secret). A wrong value gives 403 `demo_forbidden`. It also sends `X-Demo-Visitor`, the visitor address.
2. FastAPI logs in as `wattprint-demo-admin` and creates the user `guest-<hex>@guest.wattprint.local` with a random password that is never stored.
3. It password-grants the guest through `wattprint-web` and adds a `viewer` row on the home.
4. Limits: 5 guests a minute per visitor, 20 a minute in all (429 `demo_rate_limited`), 500 at once (503 `demo_full`). The minute windows count per API process. A guest lives 24 h. Each call purges up to 50 expired guests.
5. A failure after the Keycloak user exists deletes it again. A missing Keycloak or secret gives 503 `demo_unavailable`.

## Account deletion

`DELETE /api/v1/users/me` returns 204 (`app/modules/auth/services/account.py`). The notification service erases the account's preferences, messages and outbound log first (`POST /internal/users/{id}/erase`, idempotent; temporary until the M3.3 saga calls erase on every service). Local data goes next and the Keycloak user last, through the same service account. A refusal leaves an empty account that can ask again. The same erase runs for each guest the purge deletes; a guest it cannot erase stays until the next purge.

| Case | Result |
|---|---|
| `DEMO_ADMIN_CLIENT_SECRET` unset | 503 `account_delete_unavailable`, checked before anything is erased |
| Notification service down | 503 `account_delete_unavailable`, nothing erased; the call can be repeated |
| Owner while others belong to the home | 409 `home_has_members`, nothing erased. Viewers count as others |
| Only member of the home | the home, its readings and aggregates, and the AI dimension rows are erased. The meter is unlinked |

## Decisions

- Google sign-in for an email that already has a password account links only after re-authentication (flow `first broker login (re-auth)`). Without it, someone could pre-register a victim's address, wait for the victim to link Google, and keep a working password. The victim uses "Forgot password", which replaces that password.
- Change password rules only in the realm. The theme's sign-up checklist reads them from Keycloak.
- Never set `KEYCLOAKIFY_SPA_DEV_SERVER_PORT` outside local theme work. The theme would load scripts from `localhost` on the visitor's machine.
- A custom URL scheme for mobile is acceptable with PKCE. App Links would be stricter.

## Run

| Task | Command |
|---|---|
| Start | `docker compose up -d` |
| Phone | `adb reverse tcp:11094 tcp:11094`, `tcp:11093`, `tcp:11095` |
| Env | `.env.example`: `KEYCLOAK_ADMIN_PASSWORD` (12 or more characters), `WATTPRINT_WEB_CLIENT_SECRET`, `DEMO_ADMIN_CLIENT_SECRET`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` |

To re-import the realm, remove the `keycloak` and `keycloak-db` containers and the Keycloak database volume, then start again. A new realm gives users a new `sub`. Delete stale `tb_users` rows or they answer 409. The Google consent screen is in Testing mode: only listed test users can sign in.

## Open items

- Before production: rate-limit `/login-actions/registration` and `/login-actions/reset-credentials` at the reverse proxy, add a captcha to sign-up, set real `SMTP_*` with SPF and DKIM.
- `default-roles-wattprint` keeps `offline_access`. Drop it if no client needs offline tokens.
- `sslRequired` is `external`. Production needs a domain, HTTPS and `sslRequired=all`.
- An access token stays valid until `exp` after sign-out. There is no revocation check.
- The agent's other routers (connections, metadata, conversations, knowledge) have no authentication. Only the text2sql chat router checks `X-Service-Key` (`wattprint-agent/backend/main.py:62-72`).
