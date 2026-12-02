# Plan M1

Spec: spec.md. Approved by: user delegated the decisions (kickoff.md), 2026-12-02. Base d10bdd6.

| Task | Files | Test that proves it | Standards |
|---|---|---|---|
| 1.1 identity + authz | app/common/identity.py, app/modules/auth/{dependencies.py,routes/internal.py}, app/modules/home/dependencies.py, config.py | tests/test_gateway.py (headers name the caller; forged key or switch off ignored; no home 404; viewer write 403; authz headers, first login, missing key, bad token, foreign azp) | auth.md |
| 1.2 Envoy | envoy/envoy.yaml, docker-compose.yml, .env.example | tests/test_envoy_config.py (route order, public set, /internal 404, stream timeouts); live: no token 401, tampered 401, forged X-Home-Id ignored, SSE energy stream, newman 14/14 through the gateway | auth.md |
| 1.3 http client | app/common/http.py | tests/test_http_client.py (4xx pass, retry matrix, 503/504, breaker open/half-open/reset, bulkhead) | - |
| 1.4 request id | app/common/request_id.py, main.py, uvicorn flags | live: x-request-id in the response and the access log | - |

Known gap, recorded not hidden: `/health` for the three worker processes (insight, nilm, replay) has no HTTP port; their compose healthcheck comes with M5.4 (compose rework).
