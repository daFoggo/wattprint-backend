---
paths:
  - "services/account/account_service/**"
  - "services/core/app/core/security.py"
  - "keycloak/**"
---

# Auth (Keycloak): rules an agent must not miss

Source of truth: docs/auth/keycloak.md. This card is the short version; open the doc when a case is not here.

- Behind Envoy the token is verified once, at the gateway: `jwt_authn` does RS256/JWKS, `iss`, `aud`, `exp`; `/internal/authz` does `typ=Bearer`, `azp` in `KEYCLOAK_CLIENT_IDS`, creates the profile, and returns `X-Account-Id`/`X-Home-*`. The API trusts those headers only with `TRUST_GATEWAY_HEADERS` and the request's `X-Gateway-Key`; never read identity from a header otherwise. JWKS down at the gateway 401, bad token 401, inactive 403, email under another id 409. A bare api (tests) checks the whole JWT itself and answers 503 for a dead JWKS.
- Every endpoint needs a token except health, provinces, `GET /demo/homes` and `POST /demo/homes/{key}/guest` (the dashboard's secret instead; `services/account/tests/test_api.py` checks this); data stays within the caller's home.
- A demo `viewer` only reads: writes to the home's shared state take `WritableMembership` (403 `home_read_only`). Only `wattprint-web` has Direct Access Grants (demo guests, server-side with its secret) and the one service account is `wattprint-demo-admin` (manage-users: creates and deletes guests, and deletes a real account on `DELETE /users/me`); keep every other client without them (docs/auth/keycloak.md).
- Password policy, brute force and token rotation live only in the realm (`keycloak/realm/`); the theme reads them from Keycloak. A realm change applies only on re-import, which issues new `sub`s (stale `tb_users` rows answer 409): ask first.
- Never set `KEYCLOAKIFY_SPA_DEV_SERVER_PORT` outside local theme development.
