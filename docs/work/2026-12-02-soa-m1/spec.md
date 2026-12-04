# Spec M1: cổng vào

Lane L (auth, riskyPaths). Intent và quyết định: [target.md](../../system/architecture/target.md) mục 6, mục 10 M1; user giao quyền quyết (kickoff.md). Base: d10bdd6.

## Yêu cầu
1. `GET/POST... /api/v1/internal/authz/{path}`: chỉ với `X-Service-Key`; đọc bearer token (đã được Envoy kiểm chữ ký, iss, aud, exp), kiểm `typ` và `azp`, tạo hồ sơ lần đầu, 403 khi `is_active` false, trả `X-Account-Id, X-Home-Id, X-Home-Role, X-Home-Detail, X-Home-Demo, X-Home-Owner, X-Consents, X-User-Roles` (`none` khi rỗng).
2. `app/common/identity.py`: API chỉ tin các header đó khi `TRUST_GATEWAY_HEADERS` bật **và** yêu cầu mang `X-Gateway-Key` đúng; tắt thì kiểm JWT như cũ. Đổi **một chỗ** `home/dependencies.py` (+ `auth/dependencies.py` cho người dùng và vai trò).
3. `envoy/envoy.yaml` + compose: `jwt_authn`, `ext_authz`, bảng định tuyến, timeout theo route, SSE, route công khai, `/internal` → 404, breaker (`outlier_detection`), bulkhead (`circuit_breakers`), GET retry 1 lần, trần tải, `X-Request-Id`; cổng 11093 chỉ còn Envoy.
4. `app/common/http.py`: timeout, retry (GET hoặc có Idempotency-Key, tối đa 2), 503 `<svc>_unavailable` + Retry-After, 504 `<svc>_timeout`, 4xx giữ nguyên, breaker 5 lỗi/30 s, bulkhead, chuyển `X-Request-Id`.
5. `X-Request-Id` vào log và phản hồi; uvicorn `--proxy-headers`.

## Areas of concern
- Header giả: route công khai không qua ext_authz nên xóa header danh tính của client; route có đăng nhập bị ext_authz ghi đè; `X-Gateway-Key` do Envoy ghi đè ở virtual host.
- `/internal/authz` giải mã token **không kiểm chữ ký** (Envoy đã kiểm); an toàn chỉ khi `/internal/*` không ra ngoài (Envoy 404) và có `X-Service-Key`.
- Hành vi đổi: JWKS không tải được → 401 ở gateway (trước: 503); lỗi gateway có dạng `{code, message}` (local_reply_config) thay vì `detail`.
- Compose có `GATEWAY_KEY`, `INTERNAL_SERVICE_KEY` bắt buộc trong `.env`.
- `http.py` chưa có người gọi (M2+): kiểm bằng test mô phỏng.
