# nginx: cấu hình mẫu (tham chiếu)

Server hiện tại **không dùng** thư mục này: TLS do một nginx của bên quản lý `ript.vn` terminate, ngoài máy chạy stack
(xem [docs/system/deploy.md](../../docs/system/deploy.md)). Giữ lại làm mẫu cho hai việc:

- tự chạy nginx cùng máy (`sudo ./apply.sh`, xin chứng chỉ Let's Encrypt);
- đối chiếu khi nhờ bên khác cấu hình proxy: header `X-Forwarded-*`, chặn `/admin`, `/realms/master` ở host auth
  (`/docs`, `/redoc`, `/openapi.json` do Envoy trả 404), `client_max_body_size 25m`, tắt buffering cho SSE.
