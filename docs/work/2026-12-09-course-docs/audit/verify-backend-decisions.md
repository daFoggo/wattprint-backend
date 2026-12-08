# Thẩm định quyết định backend (wattprint-fastapi), 2026-12-09

Chỉ đọc. Không chạy stack, không chạy test. Đường dẫn tương đối từ `D:\Dev_Projects\project-wattprint\wattprint-fastapi`. "audit-F" = `audit-fastapi-conventions.md`, "audit-S" = `audit-soa-requirements.md`.

Phiên bản đọc từ `uv.lock`: fastapi 0.162.0, starlette 1.10.0, lightgbm 4.7.0, sqlalchemy 2.1.6, aio-pika 10.2.3; Envoy 1.34.1, RabbitMQ `4-management` (docs repo nói đã đo trên 4.4.1), Keycloak 26.2.

## Tóm tắt

| Kết luận | Số | Điểm |
|---|---|---|
| Đã có lý do chính đáng, chỉ sửa docs | 9 | B1, B3, B4, B5, B6, B7, B8, B11, B15 |
| Code cần đổi (đều nhỏ) | 5 | B2 (chỉ phần half-open), B12, B13 (cạnh energy→text2sql), B14 (check_ownership), B9 (phụ: `HTTPException` nội bộ, tùy) |
| Cần chủ dự án quyết | 2 | B10 (đo trước), B16 (chế độ demo một lệnh); B14 phần bảng legacy cũng cần duyệt (debt.md:16) |

Đề xuất ban đầu của orchestrator, đánh giá thẳng:

| Đề xuất | Đánh giá |
|---|---|
| Giữ ext_authz fail-closed | **Đúng.** Docs đã chọn và ghi chi phí (target.md:131, :216, :337) |
| Breaker trong app | **Đúng**, docs đã ghi lý do bỏ `outlier_detection` (target.md:127, envoy.yaml:221-223). Cách đếm theo lần thử là lựa chọn hợp lệ; chỉ sửa half-open |
| Giữ consumer trong API + heartbeat | Giữ là đúng (target.md:31). **Heartbeat file là thừa**: năm vòng đều tự bắt lỗi và chạy lại. Nếu muốn, chỉ cần `/health` kiểm `task.done()` |
| Reject không requeue cho tin hỏng | **Không cần.** Docs chủ ý cho tin hỏng đi 6 lần rồi vào DLQ (target.md:102, :142, :253). Lợi ích gần 0 vì outbox luôn ghi JSON hợp lệ |
| Handler 422 chung | **Sai hướng cho text2sql**: thân 422/500 riêng là "khác chủ ý" (agent-merge/plan.md:149), text2sql chỉ nhận gọi nội bộ. Bốn service còn lại đã cùng dạng 422 mặc định của FastAPI (`ValidationBody`, libs exceptions.py:77) |
| Khóa service theo cặp | **Quá tay.** Hệ thống đã có 4 khóa tách theo vai trò; mọi khóa nằm chung một `.env`, nên tách thêm không giảm rủi ro thật. Sửa target §8 cho khớp |
| Migration thành job một lần | **Chưa cần.** Mỗi DB chỉ một container migrate (worker ghi đè `command`). Docs đã ghi job `migrate` là đường lên HA (target.md:212) |

---

## B1. ext_authz: account là điểm hỏng duy nhất

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:131 "account chết thì mọi route đó trả 503... được đo như một kịch bản lỗi (M7), không giấu"; target.md:14 (D6) loại "mỗi service tự kiểm JWT"; target.md:216 đường HA "≥2 bản account; cache ngắn cho authz"; target.md:337 rủi ro + giảm thiểu; đã đo: `docs/course/soa/api/fault-results.md:127-136` (theo audit-S) |
| (2) Docs chính thức | Envoy ext_authz proto: `failure_mode_allow` mặc định `false`; `status_on_error` mặc định 403 (repo đặt 503). **Không có trường cache quyết định nào** (chỉ `clear_route_cache`). https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/filters/http/ext_authz/v3/ext_authz.proto |
| (3) Kết luận | **Đã có lý do chính đáng, chỉ sửa docs.** Chắc chắn cao |
| (4) Phương án | Giữ fail-closed. Fail-open sẽ cho request đi tiếp không có `X-Home-*` hợp lệ. Phương án (c) "bật cache ext_authz" của audit-F X1 **không tồn tại trong Envoy** (phải tự viết cache trong account hoặc thêm filter khác). Chỉ cần câu vấn đáp sẵn và giữ kịch bản tắt account trong fault-results |
| (5) Giải thích | Cổng hỏi account "người này được vào nhà nào" cho mọi yêu cầu. Nếu account tắt mà cổng vẫn cho qua, người lạ có thể đọc dữ liệu nhà khác. Nhóm chọn thà báo "tạm hỏng" (503) còn hơn lộ dữ liệu; đổi lại account tắt thì phần cần đăng nhập ngừng. |

## B2. Circuit breaker trong ServiceClient vs outlier_detection

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:127 "Không dùng `outlier_detection`... mỗi cluster chỉ một host nên Envoy vào chế độ panic"; envoy.yaml:221-223 cùng lý do; soa-m1/review.md:9 đã sửa sau review. target.md:80 "breaker (5 lỗi liên tiếp mở 30 s)" — không nói lỗi tính theo lời gọi hay theo lần thử |
| Code | `libs/wattprint_common/wattprint_common/http.py:115-131`: `_failed()` gọi ở mỗi lần thử. GET mặc định `retries=2` → 3 lần thử, nên breaker 5 mở sau 2 lời gọi hỏng (3+2). Half-open (`:68-70`): đặt `_failures = 4`, lần thử đầu lỗi mở lại breaker **nhưng vòng `for` vẫn gửi tiếp 2 lần nữa** vào đích đang hỏng. Test chỉ dùng `retries=0` (`services/core/tests/test_http_client.py:80,146,168`) nên không bắt được |
| (2) Docs chính thức | Envoy outlier detection với một host: panic threshold mặc định 50 %, cluster một host bị đẩy ra thì vào panic (đã đọc trong review M1 của repo; trang: https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/panic_threshold — chưa đọc lại trong phiên này). Đếm theo từng lần thử là cách mặc định khi Retry bọc ngoài CircuitBreaker trong resilience4j (chưa xác nhận URL) |
| (3) Kết luận | Breaker trong app: **đã có lý do, giữ**. Cách đếm: **chỉ sửa docs** (ghi "5 lần thử hỏng liên tiếp", tức khoảng 2 lời gọi GET). Half-open: **code cần đổi, nhỏ** (khoảng 3 dòng + 1 test). Chắc chắn cao |
| (4) Phương án | Trong vòng lặp, sau `_failed()` nếu `self._open_until > now` thì dừng thử lại và trả 503 ngay. Thêm test `retries=2` cho half-open. Không đổi cách đếm (đếm theo lần thử nhạy hơn, phù hợp timeout 2 s) |
| (5) Giải thích | Cầu dao tự ngắt khi một dịch vụ hỏng liên tục, để không dồn thêm yêu cầu vào nó. Đếm từng lần gõ cửa thì ngắt sớm hơn đếm từng lượt khách, cả hai đều chấp nhận được. Lỗi thật chỉ là lúc thử lại sau khi ngắt, nó vẫn gõ thêm hai lần dù đã biết hỏng. |

## B3. Consumer RabbitMQ trong process API

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:31 notification "consumer + vòng gửi trong lifespan" là thiết kế; debt.md:87 "lease (60 s) is safe only with one notification process"; core và text2sql có file heartbeat vì insight/nilm/text2sql-worker là process riêng không có HTTP (soa-m5/plan.md:17 "R11 health worker") |
| Code | `services/notification/notification_service/worker.py:17-27` consumer bọc `while True` + `except Exception` + backoff; `services/sender.py:291-302`, `services/weekly.py:77-83` cũng vậy. Năm vòng không chết vì `Exception`; chỉ dừng khi bị hủy hoặc `BaseException`. audit-F C19 "health báo xanh khi các vòng này đã chết" là **phóng đại** |
| (2) Docs chính thức | FastAPI lifespan: mã trước `yield` chạy lúc khởi động, sau `yield` lúc tắt; chạy tác vụ nền ở đây là cách được hướng dẫn. https://fastapi.tiangolo.com/advanced/events/ (chưa đọc lại trong phiên này) |
| (3) Kết luận | **Đã có lý do chính đáng, chỉ sửa docs.** Tùy chọn: `/health` trả 503 nếu một task trong `start()` đã `done()` (khoảng 5 dòng). Chắc chắn cao |
| (4) Phương án | Giữ trong process. Không tách worker (tách làm hai process, phải lo lease và deploy thêm một container). Không cần heartbeat file. Nếu muốn health "thấy" consumer: giữ list task ở `app.state`, health kiểm `any(t.done())` |
| (5) Giải thích | Dịch vụ thông báo vừa nhận yêu cầu web vừa chạy năm "người làm nền" (gửi thư, thư tuần, ba hàng đợi). Mỗi người làm nền tự đứng dậy khi vấp lỗi, nên ít khi chết âm thầm. Tách ra container riêng thì gọn về lý thuyết nhưng thêm việc vận hành mà không giải quyết lỗi nào đang có. |

## B4. Một uv.lock chung, image kéo đủ dependency

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:201 "Dockerfile riêng chỉ copy `libs/` và mã của mình" (nói về **mã**, không nói thư viện); agent-merge/spec.md:27 R5 "image service khác không cài thêm gói" (của text2sql); spec.md:73 rủi ro "`uv lock` chung có thể nâng gói của service khác"; plan.md:130 nhóm `nilm`/`text2sql` khai `conflicts` vì numpy |
| Code | `pyproject.toml:5-20` dependency chính gồm lightgbm, pandas, pgvector, aio-pika: mọi image account/copilot/notification đều cài. Dockerfile chỉ copy `libs` + thư mục service (trừ account copy `services/core/scripts/demo_homes.toml`, `services/account/Dockerfile:13`). `uv sync` mặc định còn cài nhóm `dev` (pytest, ruff) vào image |
| (2) Docs chính thức | uv workspace **cũng chỉ một lockfile** ("the workspace shares a single lockfile") và "not suited for cases in which members have conflicting requirements". https://docs.astral.sh/uv/concepts/projects/workspaces/ |
| (3) Kết luận | **Đã có lý do, chỉ sửa docs.** "Một lock" không phải vấn đề (workspace cũng vậy); điều lệch là dependency chính dùng chung. Chắc chắn cao |
| (4) Phương án | Sửa target §9: "mã riêng; thư viện bên thứ ba dùng chung một lock, ảnh lớn hơn cần thiết". Nếu muốn ảnh gọn: chuyển lightgbm/pandas sang nhóm `energy`, Dockerfile core thêm `--group energy`, các image khác thêm `--no-dev` (thay đổi nhỏ, không cần workspace). audit-F X5 (a) "uv workspace" vướng xung đột numpy nilm/text2sql |
| (5) Giải thích | Mỗi dịch vụ có mã riêng, nhưng cùng một danh sách thư viện nên ảnh Docker nào cũng chở đồ của dịch vụ khác. Tách bằng workspace tốn công và vướng xung đột phiên bản. Đổi nhỏ hơn là đánh dấu thư viện nặng cho riêng energy. |

## B5. Alembic chạy lúc container khởi động

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:201 "Mỗi service migrate DB của mình lúc khởi động"; target.md:212 bảng HA: "mọi bản chạy `alembic upgrade head`... → job `migrate` chạy một lần, `service_completed_successfully`"; deploy.md:54 "Mỗi service tự chạy `alembic upgrade head` khi khởi động" |
| Code | `services/*/Dockerfile` CMD `alembic upgrade head && uvicorn`. insight, nilm, replay, text2sql-worker ghi đè `command` (`docker-compose.yml:490,555,587,621`) nên **mỗi DB chỉ một container migrate** |
| (2) Docs chính thức | Alembic không tự khóa giữa nhiều tiến trình; nhiều bản cùng chạy cần tự sắp xếp (chưa xác nhận URL) |
| (3) Kết luận | **Đã có lý do chính đáng, chỉ sửa docs** (đã ghi). Chắc chắn cao |
| (4) Phương án | Giữ. Làm job `migrate` khi thật sự chạy ≥2 bản. Đề xuất orchestrator làm ngay là sớm |
| (5) Giải thích | Mỗi dịch vụ tự nâng cấp bảng lúc bật. Hiện mỗi database chỉ có một người nâng cấp nên không giành nhau. Khi chạy nhiều bản mới cần một bước nâng cấp riêng chạy một lần. |

## B6. SSE dùng StreamingResponse

| Mục | Nội dung |
|---|---|
| (1) Docs repo | Không có quyết định ghi rõ. design.md:105 ghi luồng SSE energy "keep-alive mỗi 15 giây". Code đã tự làm điều EventSourceResponse làm: header `Cache-Control: no-cache`, `X-Accel-Buffering: no` (`copilot/routes/copilot.py:70`, `core/.../energy/routes/dashboard.py:110`, text2sql `router_chat.py:21`), ping (`dashboard.py:104`, text2sql `chat_stream.py:66`). Copilot chat không ping, chỉ phát `step` mỗi công cụ |
| (2) Docs chính thức | `EventSourceResponse` có từ FastAPI 0.135.0 (repo đang 0.162.0, dùng được); tự gửi ping mỗi 15 s, đặt `Cache-Control: no-cache`, `X-Accel-Buffering: no`. Trang không nói StreamingResponse sai. https://fastapi.tiangolo.com/tutorial/server-sent-events/ |
| (3) Kết luận | **Đã có lý do (hành vi tương đương), chỉ sửa docs.** audit-F C37 "sai chuẩn" là quá; đây là khác phong cách. Chắc chắn cao |
| (4) Phương án | Giữ. Chuyển dần khi sửa route đó (lợi ích chính: ping tự động cho copilot chat, giúp B12). Ghi một dòng vào `.claude/rules/copilot.md` hoặc skill |
| (5) Giải thích | Luồng trả lời từng chữ đang chạy đúng, đã có các header chống đệm và nhịp "còn sống". FastAPI mới có sẵn một lớp làm hộ những việc đó. Đổi không sửa lỗi nào, chỉ gọn mã. |

## B7. Poison message trong quorum queue: 6 lần giao rồi DLQ

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:102 "Lỗi tạm: `reject(requeue=True)`, sau 5 lần giao lại... broker chuyển vào DLQ. Đã đo trên RabbitMQ 4.4.1: `nack(requeue=True)` không được tính"; target.md:142 "requeue-và-DLQ chỉ còn dành cho tin hỏng thật (5 lần rồi DLQ)"; target.md:253 test M2.1 "tin hỏng → 5 lần giao rồi vào DLQ"; events.py:237-241 |
| (2) Docs chính thức | Từ 4.3, giới hạn dựa trên `delivery-count`; `basic.reject` tăng đếm, `basic.nack` **không**; mặc định 20 từ 4.0; vượt giới hạn thì "dropped or dead-lettered". Khớp đúng phép đo của repo. https://www.rabbitmq.com/docs/quorum-queues |
| (3) Kết luận | **Đã có lý do chính đáng, chỉ sửa docs** (không cần sửa). Chắc chắn cao |
| (4) Phương án | Giữ. Tin hỏng chỉ đến từ tay người (outbox luôn ghi JSON có `event_id`); 6 lần giao tốn vài mili giây. Phân loại lỗi parse → `reject(requeue=False)` là tùy chọn 3 dòng, không ưu tiên |
| (5) Giải thích | Tin nhắn hỏng được thử 6 lần rồi đưa vào "hộp thư lỗi" để người xem lại. Đẩy thẳng vào hộp lỗi ngay lần đầu nhanh hơn một chút. Vì tin hỏng gần như không xảy ra, đổi hay không đều không ảnh hưởng người dùng. |

## B8. Keycloak re-import realm làm đổi `sub`

| Mục | Nội dung |
|---|---|
| (1) Docs repo | `docs/system/auth/keycloak.md:112` "A new realm gives users a new `sub`. Delete stale `tb_users` rows or they answer 409"; keycloak.md:44 email trùng `sub` khác → 409 `email_taken` (chống chiếm tài khoản theo email); deploy.md:66 "Realm đã import thì không tự cập nhật"; `deploy/backup.sh` dump cả DB keycloak (deploy.md:73) |
| (2) Docs chính thức | "If a realm already exists in the server, the import operation is skipped." https://www.keycloak.org/server/importExport |
| (3) Kết luận | **Đã có lý do, chỉ sửa docs** (đã ghi). Chắc chắn cao |
| (4) Phương án | Giữ. `sub` chỉ đổi khi chủ động xóa DB Keycloak; khi đó người dùng tự đăng ký (không nằm trong file realm) cũng mất, nên "ghim id trong realm export" (audit-F X10) gần như vô ích. "Khớp theo email" mở đường chiếm tài khoản. Chỉ cần: không bao giờ xóa volume keycloak-db trên server; khôi phục từ backup |
| (5) Giải thích | Mỗi lần dựng lại hệ thống đăng nhập từ đầu, mọi người dùng nhận mã định danh mới. Bình thường hệ thống không dựng lại (Keycloak bỏ qua bước nhập khi đã có). Gắn lại theo email thì tiện nhưng kẻ gian có thể chiếm tài khoản. |

## B9. Dạng lỗi 422, HTTPException không có `code`, handler riêng của text2sql

| Mục | Nội dung |
|---|---|
| (1) Docs repo | agent-merge/plan.md:149 "Khác chủ ý với service khác: body 422/500 riêng, tự kiểm `X-Service-Key`..."; agent-merge/spec.md:43 `{detail, code}`; `.claude/rules/text2sql.md` "Error messages are client-safe"; libs exceptions.py:77-80 `ValidationBody` = 422 mặc định của FastAPI cho 4 service còn lại; agent-merge/baseline.md:19 hợp đồng "Thiếu/sai `X-Service-Key` → 401" |
| Code | `HTTPException` chỉ ở route **nội bộ** của core: `tools/routes/export.py:21,99`, `tools/routes/internal.py:56,60,67`. Người gọi (text2sql worker, copilot `tool_client.py:72-77`) chỉ đọc mã trạng thái |
| (2) Docs chính thức | FastAPI cho phép ghi đè handler `RequestValidationError` và `HTTPException`. https://fastapi.tiangolo.com/tutorial/handling-errors/ (chưa đọc lại trong phiên này) |
| (3) Kết luận | text2sql: **đã có lý do, chỉ sửa docs** (ghi lý do vào `services/text2sql/README.md`). `HTTPException` nội bộ: code đổi nhỏ, **tùy chọn** (không tới client ngoài). Chắc chắn cao |
| (4) Phương án | Không xóa handler text2sql (nó che chi tiết lỗi theo luật client-safe). Nếu muốn đồng bộ: đổi 5 `HTTPException` thành `AppError` có `code`, giữ 401 ở export (hợp đồng) |
| (5) Giải thích | Lỗi trả cho người dùng đã cùng một khuôn. Text2sql chỉ nói chuyện với dịch vụ nội bộ nên được giữ khuôn riêng, ẩn chi tiết kỹ thuật. Vài lỗi nội bộ khác khuôn không ai ngoài hệ thống thấy. |

## B10. LightGBM predict chạy trên event loop

| Mục | Nội dung |
|---|---|
| (1) Docs repo | `billing/services/device_forecast.py:28-30` "each takes seconds of LightGBM. shortcut: per process... move it to the insight worker's hourly job"; debt.md:61-62 cùng việc; debt.md:48 `refresh_home` ~1,7 s/nhà/giờ (insight worker) |
| Code | Fit đã `to_thread` (`expect/services/device.py:220-221`, `refresh.py:134`), predict có `pred_contrib` cũng `to_thread` (`device.py:417`). Predict thường gọi thẳng: `device.py:76,239`, `insight/services/plans.py:281,304`, `refresh.py:154` |
| (2) Docs chính thức | FastAPI: trong `async def`, lời gọi chặn CPU giữ event loop; dùng `def` hoặc chạy trong threadpool. https://fastapi.tiangolo.com/async/ (chưa đọc lại trong phiên này) |
| (3) Kết luận | **Cần chủ dự án quyết, sau khi đo.** Chưa kiểm được thời gian predict (không chạy stack). Predict LightGBM trên vài trăm dòng thường cỡ mili giây; "seconds" trong comment có thể là cả chuỗi đọc DB + fit. Chắc chắn trung bình |
| (4) Phương án | Đo một lần (`time.perf_counter` quanh `predict` ở `device.py:239` trên nhà demo). Dưới ~50 ms: giữ, ghi số vào debt. Trên: bọc `asyncio.to_thread` như `device.py:417` (1 dòng mỗi chỗ) |
| (5) Giải thích | Máy chủ phục vụ nhiều người bằng một luồng; việc tính nặng làm mọi người chờ. Fit mô hình đã được chuyển ra luồng phụ; dự báo nhanh hơn nhiều nên có thể không đáng. Cần bấm giờ một lần rồi mới quyết. |

## B11. X-Service-Key chung vs theo cặp

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:193 "xác thực `X-Service-Key` riêng từng cặp" (chưa đúng thực tế). Thực tế 4 khóa: `GATEWAY_KEY` (Envoy → service, envoy.yaml:114-117), `INTERNAL_SERVICE_KEY` (giữa service + ext_authz), `TEXT2SQL_SERVICE_KEY` (copilot/energy → text2sql, cũng ký claim; rules/copilot.md), `TEXT2SQL_EXPORT_KEY` (text2sql → export của energy; README.md:142, deploy.md:41 "hai giá trị khác nhau"); soa-m6/spec.md:9 R1 |
| (2) Docs chính thức | Không áp dụng (quy ước nội bộ) |
| (3) Kết luận | **Chỉ sửa docs.** audit-F C22 "Toàn hệ thống dùng một `INTERNAL_SERVICE_KEY` chung" **sai một phần**. Chắc chắn cao |
| (4) Phương án | Sửa target §8 thành bảng 4 khóa và phạm vi. Không tách theo cặp: mọi khóa ở cùng một `.env` trên một máy nên lộ một là lộ hết; tách chỉ tăng số biến phải điền (đi ngược B16) |
| (5) Giải thích | Các dịch vụ trình "thẻ ra vào" khi gọi nhau. Hiện có bốn loại thẻ theo vai trò, không phải một thẻ chung. Làm thẻ riêng cho từng cặp nghe chặt hơn nhưng mọi thẻ cất cùng một ngăn kéo, nên không an toàn thêm bao nhiêu. |

## B12. Envoy `retry_on: unavailable`; copilot 130 s × 2 vs idle 150 s

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:126 "chỉ GET, 1 lần ở Envoy; thử lại giữa service do `http.py` lo; không để hai tầng cùng thử"; envoy.yaml:168,175,185,208; target.md:125 idle 150 s = "4 vòng công cụ + 120 s của text2sql"; `copilot/services/tool_client.py:20` `WRITE_TOTAL_S = 130`, `:35` `retries=1` |
| (2) Docs chính thức | `unavailable` chỉ có trong danh sách **gRPC** (`x-envoy-retry-grpc-on`); danh sách HTTP gồm `5xx, gateway-error, reset, connect-failure, refused-stream, retriable-status-codes...`. https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/router_filter |
| (3) Kết luận | **Code cần đổi, nhỏ.** audit-F C23, C27 **đúng**. Chắc chắn cao (retry_on), trung bình (130×2: chỉ xảy ra khi energy treo cả hai lần; lần hai thường trả 409 `BUSY` ngay vì cùng `Idempotency-Key`, `tool_client.py:72`) |
| (4) Phương án | Xóa `unavailable` ở 4 chỗ (giữ `connect-failure,refused-stream`; không thêm 503 vì sẽ thành hai tầng thử). Copilot: ghi có `total_s=130` thì `retries=0` (hoặc phát `: ping` trong luồng chat khi đợi công cụ; EventSourceResponse làm sẵn, xem B6) |
| (5) Giải thích | Một dòng cấu hình cổng ghi điều kiện thử lại chỉ dành cho loại kết nối khác, nên vô tác dụng, chỉ gây hiểu nhầm. Một công cụ ghi dữ liệu có thể chờ tối đa gần 4 phút trong khi cổng cắt luồng sau 2,5 phút im lặng. Xảy ra hiếm, sửa chỉ vài dòng. |

## B13. text2sql và Keycloak gọi bằng httpx trực tiếp

| Mục | Nội dung |
|---|---|
| (1) Docs repo | target.md:90 hợp đồng copilot → text2sql "1 / 120 s giữa hai gói, thử lại 0, kết quả công cụ báo lỗi"; target.md:95 account → Keycloak "10 s, vòng thử lại backoff 1 phút đến 1 giờ"; libs `outbound.py:14` "Every call that leaves WattPrint goes through here" và `:27` text2sql là party vì "it passes the question to OpenRouter" (nên phải ghi sổ outbound, `copilot tools.py:160`, `core tools.py:759`); requirement-map.md:58 tự nhận "không map 503/504". **Không có dòng nào nói "cố ý không dùng ServiceClient"** |
| Code | Copilot `tools.py:161-165` đọc **luồng SSE** (`client.stream`); `ServiceClient.request` trả cả response, không stream được. Energy `tools.py:761` là POST thường, chờ JSON |
| (2) Docs chính thức | httpx stream: https://www.python-httpx.org/quickstart/#streaming-responses (chưa đọc lại trong phiên này) |
| (3) Kết luận | Copilot→text2sql và Keycloak: **đã có lý do (stream; IdP ngoài có vòng quét), chỉ sửa docs**. Energy→text2sql: **code cần đổi, nhỏ**. Chắc chắn cao |
| (4) Phương án | Energy: `ServiceClient("text2sql", total_s=120, retries=0)` dùng lại một bản (như `tool_client.energy()`), vẫn gọi `outbound.record` trước. Copilot: thêm `log.warning` khi `httpx.HTTPError`. Ghi vào target §4 một câu "luồng SSE và IdP ngoài không qua ServiceClient vì..." |
| (5) Giải thích | Phần lớn lời gọi giữa dịch vụ đi qua một "ống chuẩn" có hẹn giờ và cầu dao. Lời gọi trả lời từng đoạn (luồng) không đi qua ống đó được, nên dùng ống thường có hẹn giờ 120 s. Riêng lời gọi một lần của energy thì nên đi ống chuẩn cho đồng bộ. |

## B14. check_ownership bỏ sót notification và libs; bảng legacy

| Mục | Nội dung |
|---|---|
| (1) Docs repo | `services/core/scripts/check_ownership.py:103-111` ROOTS không có notification dù `SERVICE_TABLES` có (`:26`); không doc nào nói cố ý bỏ (soa-layout/plan.md:7, agent-merge/spec.md:24 chỉ nhắc thêm text2sql). Bảng legacy: debt.md:16 "Trả sau ngày 2026-12-10 nếu chạy ổn... Cần chủ repo duyệt trước khi xóa"; deploy.md:106 |
| (2) Docs chính thức | Không áp dụng |
| (3) Kết luận | ROOTS: **code cần đổi, rất nhỏ** (1 dòng; sót, không có lý do). libs: để ngoài là hợp lý (libs không thuộc service nào; `outbound.consented_sql` chỉ account gọi) — ghi một dòng. Bảng legacy: **cần chủ dự án quyết** (đúng như debt ghi). Chắc chắn cao |
| (4) Phương án | Thêm `(here.parent / "notification" / "notification_service", "notification")`, chạy verify. Bảng legacy: sau 10/12, một revision core xóa + sửa 2 test contract; cần dump trước |
| (5) Giải thích | Có một máy kiểm "dịch vụ không đụng dữ liệu của nhau", nhưng quên kiểm dịch vụ thông báo; thêm một dòng là xong. Các bảng cũ trong database energy được giữ làm đường lùi đến 10/12. Xóa hay giữ là quyết định của chủ dự án. |

## B15. README nói /docs mở được nhưng Envoy trả 404

| Mục | Nội dung |
|---|---|
| (1) Docs repo | `docs/work/2026-12-05-block-api-docs/spec.md:3` "the user never wants /docs, /redoc or /openapi.json served through Envoy"; envoy.yaml:150-153; README.md:20, :232 và deploy.md:15, :65 nói 404; **README.md:112 còn "Kiểm tra: http://localhost:21093/docs"** (cũ) |
| (2) Docs chính thức | Không áp dụng |
| (3) Kết luận | **Đã có lý do (quyết định 05/12), chỉ sửa docs**: sửa README.md:112 thành `/api/v1/health`. Chắc chắn cao |
| (4) Phương án | Một dòng README |
| (5) Giải thích | Chủ dự án đã quyết không mở trang tài liệu API ra ngoài. Một dòng hướng dẫn cũ chưa cập nhật. Chỉ cần sửa chữ. |

## B16. M7: clone mới không chạy một lệnh

| Mục | Nội dung |
|---|---|
| (1) Docs repo | README.md:86-145: chép `.env.example`, điền biến (compose dừng nếu thiếu, `:?`), cần `dataset/CLEAN_House<n>.csv` ngoài git (README.md:116), seed chạy trên host bằng `uv` (README.md:119), `analytics_setup` rồi ghi `TEXT2SQL_CONNECTION_ID` (README.md:145); deploy.md:54 "thiếu jar thì realm rơi về giao diện gốc" (trả lời điều audit-S để "chưa kiểm"); target.md:329 "Dữ liệu seed... dựng demo từ bản clone sạch" là rủi ro đã biết; debt.md:98 "add a CI job when a small committed seed exists"; target.md:338 "chưa có profile rút gọn". Server: deploy.md:19-26 `docker compose --env-file .env --env-file .env.prod up -d`, `COMPOSE_ENV_FILES`; domain `api-wattprint.ript.vn`, `auth-wattprint.ript.vn` (domain-request); CI không dùng compose (`.github/workflows/ci.yml` chỉ service container) |
| Phát hiện thêm | Server dùng chung `docker-compose.yml` nên `api` chạy `--reload` + mount mã (`docker-compose.yml:306`) cả trên server |
| (2) Docs chính thức | Compose profiles: service có `profiles` chỉ chạy khi bật profile; nhiều `--env-file` xếp lớp. https://docs.docker.com/compose/how-tos/profiles/ (chưa đọc lại trong phiên này) |
| (3) Kết luận | **Cần chủ dự án quyết** (có làm chế độ demo không, và có commit một lát dữ liệu REFIT nhỏ không). Chắc chắn cao về hiện trạng |
| (4) Phương án | Không đụng lệnh server. Thêm: (a) `.env.demo` **commit được** (giá trị giả, `GOOGLE_CLIENT_*` giả: Google login tắt, đăng nhập email vẫn chạy); (b) service `demo-seed` có `profiles: ["demo"]`, chạy một lần trong image core sau khi api/account healthy: seed từ **một lát CSV nhỏ commit trong repo** (ví dụ 14 ngày một nhà; REFIT là CC BY 4.0, cần ghi nguồn — chưa kiểm giấy phép trong repo) rồi `analytics_setup`; (c) để `analytics_setup` nhận `TEXT2SQL_CONNECTION_ID` cố định từ env thay vì in ra rồi bắt người dùng chép. Lệnh demo: `docker compose --env-file .env.demo --profile demo up -d --build`. Server không bật profile nên không đổi. Jar theme: để mặc định (đã tự lùi). Tùy chọn: `docker-compose.override.yml` cho `--reload`/mount (Compose tự đọc trên máy dev), bỏ khỏi file chính để server không chạy chế độ dev — **chú ý**: server hiện không có override nên đổi này làm server thôi `--reload`, đúng ý nhưng phải báo người vận hành |
| (5) Giải thích | Hiện người mới tải mã về phải điền khoảng 20 mật khẩu, tìm dữ liệu mẫu ở ngoài và chạy vài lệnh tay. Có thể thêm "chế độ demo" dùng mật khẩu giả và dữ liệu mẫu nhỏ đi kèm, bật bằng một lệnh. Máy chủ thật vẫn chạy như cũ vì không bật chế độ này. |

---

## Điểm audit trước kết luận "sai/thiếu/thừa" nhưng docs đã có lý do hoặc audit sai

| Mục audit | Audit nói | Thực tế (đường dẫn:dòng) |
|---|---|---|
| audit-F X1 (c) | "bật cache ext_authz" | Envoy ext_authz không có cache quyết định (proto page). Phương án không tồn tại |
| audit-F X2, C8 | breaker "sai chuẩn" | Bỏ outlier có lý do (target.md:127, envoy.yaml:221-223, soa-m1/review.md:9). Đếm theo lần thử là lựa chọn; chỉ half-open lỗi thật |
| audit-F C13, X9 | poison không vào DLQ ngay là "sai chuẩn" | Thiết kế chủ ý 6 lần rồi DLQ (target.md:102,142,253; events.py:237-241); khớp RabbitMQ docs |
| audit-F C19, X4 | notification health "báo xanh khi các vòng đã chết" | Năm vòng tự bắt lỗi và chạy lại (`worker.py:21-27`, `sender.py:293-302`, `weekly.py:78-83`); thiết kế "trong lifespan" ở target.md:31 |
| audit-F C21, X5 | một lock trái "mã riêng" | target.md:201 nói **mã**; uv workspace cũng một lock; xung đột numpy (agent-merge/plan.md:130) |
| audit-F C22, X13, D4 | "một `INTERNAL_SERVICE_KEY` chung toàn hệ thống" | Có 4 khóa tách vai trò (compose:6,268-269; README.md:142; deploy.md:41) |
| audit-F C3, X11 | handler 422/500 text2sql "sai chuẩn" | "Khác chủ ý" (agent-merge/plan.md:149) |
| audit-F C1, C2 | `HTTPException` 401 "sai chuẩn" | Route nội bộ; 401 là hợp đồng giữ nguyên (agent-merge/baseline.md:19, spec R8 "chạy y như trước") |
| audit-F C37, X7 | SSE `StreamingResponse` "sai chuẩn" | Đã tự đặt header + ping (copilot.py:70, dashboard.py:104-110, chat_stream.py:66); FastAPI docs không nói StreamingResponse sai |
| audit-F X6 | alembic ở mọi replica | Mỗi DB một container migrate; HA path đã ghi (target.md:212) |
| audit-F X10 | re-import realm đổi `sub` | Keycloak bỏ qua import khi realm đã có; đã ghi (keycloak.md:112); "ghim id" không cứu người dùng tự đăng ký |
| audit-F C6 | `analytics_sync` dùng `retries=0` trái "retry 2" | Có chủ ý: kéo lại lượt sau (target.md:91 "worker giữ watermark, kéo lại lượt sau"), agent-merge/plan.md:140 "30 giây là hạn cho cả lần gọi". Phần "ServiceClient tạo mỗi lần" thì đúng là breaker không nhớ (chưa kiểm lại code) |
| audit-F X8 | TimescaleDB + alembic | Audit đã kết luận "Giữ", đúng |
| audit-S M7 | "chưa kiểm Keycloak có lùi về theme mặc định" | deploy.md:54 ghi rõ: thiếu jar thì rơi về giao diện gốc |
| audit-S B1 | consumer `reject(requeue=True)` | Đúng; audit-S không coi là lỗi |

Điểm audit trước **đúng** (giữ): C23 (`retry_on: unavailable` vô tác dụng), C27 (130 s × 2 > 150 s, hiếm), 1.1 (notification ngoài check_ownership), C5 cạnh energy→text2sql, D1 (README.md:112), C46/debt.md:16 hạn 10/12.

Chưa kiểm được: thời gian thật của LightGBM predict (B10); RabbitMQ thật đang chạy bản nào; giấy phép REFIT trong repo; nội dung `services/core/tests/test_events.py`.

---

## Thẩm định toàn bộ phát hiện (Next.js, Expo, đề Web)

Phân loại: **A**: phát hiện đúng, sửa code. **B**: đúng, chỉ sửa docs. **C**: bỏ, vì audit sai hoặc đã có lý do hợp lệ. **D**: chủ dự án quyết.

Mã: `N` là `audit-nextjs-conventions.md` (số = hàng mục 1, §3/§4 = mục 3/4). `E` là `audit-expo-conventions.md`. `W` là `audit-web-requirements.md` (số = nhóm).

### Đã kiểm lại tận nơi

Các trích dẫn sau đúng, trừ chỗ ghi khác:

- `features/auth/server.ts:3,5`.
- `privacy/actions.ts:98-104`: parse trước, auth nằm trong `change()` ở :84.
- `lib/dal.ts:40-43`: `redirect`, không trả 401.
- `.claude/rules/dashboard-data.md:17-18`: rule card ghi cả `updateTag` lẫn `React.cache`, tự lệch.
- `docs/authentication.md:28`: refresh trong proxy, vì "Server Components cannot write cookies".
- `filter-bar.tsx:61-62`: nằm trong thư mục vendored, sdlc chặn sửa.
- Glob `loading.tsx`: 0 file. `global-error.tsx`: chỉ dashboard có.
- Expo, kiểm theo từng dòng:

| Phát hiện | Tình trạng trích dẫn | Ghi chú |
|---|---|---|
| `home.tsx:180` | Đúng | Nhánh `last_owner` chết. Backend trả `home_read_only` ở `members.py:179`. Nhánh `:182` cho mã này hiện câu chung chung |
| `auth-store.ts:19` | Đúng | |
| `session.ts:81` | Đúng | |
| `notifications.tsx:39-40` | Đúng | |
| `profile/queries.ts:7` | Đúng | Chú thích lý do cũ còn nguyên |

**Audit Expo S1 nói quá một phần.** Ý "nút xoá hiện cho chính mình" sai: `home.tsx:305` có `canManage = isOwner && !isMe && member.role !== 'owner'`, và chủ nhà luôn mang role owner. Ý `isGuest` sai ở `notifications.tsx` là đúng.

Kiểm Next 16.4.6 trong `node_modules/next/dist/docs`:
- `16-proxy.md:31`: proxy "not intended for slow data fetching". Proxy chỉ dành cho kiểm tra lạc quan, không thay cho quản lý phiên.
- `content-security-policy.md:397`: PPR không dùng được với CSP nonce.

Link docs, dẫn ra từ đường dẫn docs cục bộ:

| Mã | Trang |
|---|---|
| L1 | https://nextjs.org/docs/app/guides/data-security |
| L2 | https://nextjs.org/docs/app/api-reference/functions/refresh |
| L3 | https://nextjs.org/docs/app/api-reference/functions/updateTag |
| L4 | https://nextjs.org/docs/app/api-reference/directives/use-cache-private |
| L5 | https://nextjs.org/docs/app/api-reference/file-conventions/loading |
| L6 | https://nextjs.org/docs/app/api-reference/file-conventions/error |
| L7 | https://nextjs.org/docs/app/getting-started/proxy |
| L8 | https://nextjs.org/docs/app/guides/content-security-policy |
| L9 | https://nextjs.org/docs/app/api-reference/config/next-config-js/poweredByHeader |
| L10 | https://nextjs.org/docs/app/api-reference/functions/connection |
| L11 | https://nextjs.org/docs/app/api-reference/functions/forbidden |
| L12 | https://nextjs.org/docs/app/getting-started/mutating-data |
| L13 | https://nextjs.org/docs/app/guides/authentication |

Trang Expo, React và TanStack không đọc trong phiên này, nên ghi "chưa xác nhận URL". Ô "—" là quy ước nội bộ của repo, không có docs ngoài.

### Bảng

| Mã | Loại | Hành động | Cỡ | Link docs |
|---|---|---|---|---|
| N1 | A | Sửa import tương đối `energy/__tests__/confidence.test.ts:3-4`; thêm rule ESLint chặn `../../<feature>` | nhỏ | — |
| N2, N§3.3 | B | project-structure: cho `server.ts` nhận secret qua hàm DAL (đúng như code đang làm) | nhỏ | L1 |
| N4a | A | `privacy/actions.ts:98-104`: authorize trước parse | nhỏ | L12, L1 |
| N4b | A | Đổi `.parse` thành `safeParse` + `{ok:false,code}` (copilot, privacy, insight) | nhỏ | L12 |
| N5a, N§3.2 | B | Rule card, adding-a-feature, skill: `refresh()` thay `updateTag` | nhỏ | L2, L3 |
| N5b | C | Copilot đọc phía client, `refresh()` vô tác dụng | — | L2 |
| N5c | A | `acknowledgeAlertAction` thêm `refresh()` (chưa kiểm lại code) | nhỏ | L2 |
| N6, N§3.1 | B | Bỏ "use cache: private + cacheTag" khỏi 3 docs; code đúng | nhỏ | L4 |
| N7a | A | Bỏ `.catch(() => null/{})` ở `dashboard/page.tsx:92`, `crumbs.tsx:30` hoặc ghi ngoại lệ | nhỏ | — |
| N7b | B | Rule card ghi ngoại lệ 404→null (`missingHome`) | nhỏ | — |
| N8 | A | `settings/account/page.tsx:30` đọc provider qua DAL | nhỏ | L1 |
| N9, N§4.4 | D | Giữ Guard (status 200) hay authorize trước Suspense | nhỏ | L11 |
| N10 | C | Đúng chuẩn | — | — |
| N11a, N§4.6 | D | Chốt VN-only (bỏ `calendar.timezone` khỏi docs) hay helper timezone; khuyên VN-only | vừa | chưa xác nhận URL |
| N11b | A | `erase-history.tsx:29` `Date.now()` trong khởi tạo state: lệch hydrate | nhỏ | chưa xác nhận URL |
| N12 | C | Ngoại lệ đã ghi (performance §1.1) | — | L10 |
| N13 | A | = W3 (đề bắt buộc Zustand/Redux) | vừa | — |
| N14 | B | Ghi `useTransition` + tham số typed là mẫu chuẩn | nhỏ | L12 |
| N15, N§3.4 | B | Chọn một: cho import `actions.ts` | nhỏ | — |
| N16a | B | Docs thêm "helper thuần" vào anatomy | nhỏ | — |
| N16b | A | Dời `plan/components/plan-data.ts` ra khỏi `components/` | nhỏ | — |
| N17 | A | Dời 2 file vào `_components` | nhỏ | — |
| N18 | B | Bỏ quy tắc §3.1 cho component feature | nhỏ | — |
| N19 | C | Lệch nhẹ, dời file không lợi gì | — | — |
| N20a | A | Test weather | nhỏ | — |
| N20b | A | Smoke e2e thêm route | vừa | — |
| N21a, N§3.12 | B | Gộp rule card `ui.md` với skill design-system về sheet | nhỏ | — |
| N21b | A | `detail-sheet.tsx:8`, `add-alert.tsx:24` sang Hairline | nhỏ | — |
| N22 | A | Bỏ `text-sm` `dashboard-breadcrumb.tsx:41` | nhỏ | — |
| N23 | A | Thay raw `<button>` (chưa kiểm từng chỗ; trigger primitive có thể hợp lệ) | nhỏ | — |
| N24, N27, N29, N30, N32 | C | Đúng | — | L6 (N29) |
| N25 | B | Thay thang spacing bằng thang dashboard thực tế | nhỏ | — |
| N26, N§3.8 | B | design-system §1 thừa nhận token brand | nhỏ | — |
| N28, N§4.7 | C | Landing 211 key, gửi cả catalog rẻ | — | — |
| N31 | A | Rule lint bắt cả directive cấp file | nhỏ | — |
| N-Thiếu poweredByHeader | A | `poweredByHeader: false` ở dashboard | nhỏ | L9 |
| N-Thiếu global-error web | A | = W8b | nhỏ | L6 |
| N-Thừa client-state.md | D | Theo quyết định W3 | — | — |
| N-Thừa perf checklist, Redis | B | Xoá mục không áp dụng, sửa link §2 | nhỏ | — |
| N-Thừa CSP+ajv lặp | C | 2 bản, debt.md:22 đã theo dõi | — | L8 |
| N§3.5, §3.6, §3.7, §3.9, §3.10, §3.11 | B | Sửa skill/docs về một câu | nhỏ | — |
| N docs lỗi thời (7) | B | Sửa 7 chỗ (README features, phiên bản, anchor, link, project-structure, §7.4, instant.spec) | nhỏ | — |
| N§4.1, N§4.2 | B | Chốt (a), ghi debt | nhỏ | L4 |
| N§4.3 | C | Lý do có ở `authentication.md:28`; refresh token là việc nhanh, không phải fetch chậm | — | L7, L13 |
| N§4.5 | D | Khuyên giữ ngoại lệ copilot | — | — |
| N§4.8 | B | Ghi: `io()` cho RSC, `connection()` cho route handler | nhỏ | L10 |
| N§4.9 | A | `key={userId}` trên CopilotProvider | nhỏ | — |
| N§4.10 | C | Docs Next xác nhận PPR không đi với nonce; đã ghi trong next.config | — | L8 |
| E-S1 | A | Đọc `useMe()` thay `auth-store.user`. Lỗi thật: `isGuest` ở notifications; ý "xoá chính mình" sai | nhỏ | — |
| E-S2 | A | Map `home_read_only` + role owner → `home.leave.lastOwner`, bỏ `last_owner` | nhỏ | — |
| E-S3, S12, S13 | A | So theo `code` | nhỏ | — |
| E-S4, E§4.3 | D | Chọn chỗ đặt key dùng chung | nhỏ | chưa xác nhận URL |
| E-S5, T5, E§4.7 | A | Bảng `code → i18n`, mặc định `errors.generic` | vừa | — |
| E-S6, D8 | A | `staleTime` về mặc định + sửa doc | nhỏ | chưa xác nhận URL |
| E-S7, E§4.4 | D | Key gốc theo home hay invalidate toàn bộ khi đổi nhà; khuyên invalidate | nhỏ | chưa xác nhận URL |
| E-S8, S9, S11, S14, S15 | A | Sửa cục bộ | nhỏ | — |
| E-S10, E§4.1 | D | Ghi ngoại lệ layout (khuyên) | nhỏ | chưa xác nhận URL |
| E-S16, D5 | B | Sửa doc theo thực tế | nhỏ | — |
| E-T1 | A | Test cho 8 module | vừa | — |
| E-T2, X2, X5, E§4.8 | D | Nối backend hay giữ mock; quyết luôn số phận code mock chết | lớn | — |
| E-T3 | A | Danh sách ảo cho chat | vừa | chưa xác nhận URL |
| E-T4 | B | Ghi backlog font | nhỏ | — |
| E-X1 | D | Bỏ 5 dep, hoặc giữ FlashList cho T3 | nhỏ | — |
| E-X3, X4, X6 | A | Bỏ `useMemo`, layout iOS, `setScenario` chết | nhỏ | — |
| E-D1..D19 trừ D5, D8, D9 | B | Sửa 16 doc | nhỏ | — |
| E-D9 | A | 6 màn dùng Banner khi refresh lỗi lúc có cache | nhỏ | — |
| E§4.2, §4.5, §4.6 | B | Ghi ngoại lệ tên file, inline style, ưu tiên Compiler | nhỏ | — |
| W1a | B | `any` ở code vendored (chặn sửa): nêu trong báo cáo | nhỏ | — |
| W1b, W2b, W7b | C | Chấp nhận được, giải thích trong báo cáo | — | — |
| W2a | A | 2 hook generic dùng thật | nhỏ | — |
| W3 | A | Zustand cho state copilot (đề bắt buộc) | vừa | — |
| W4a | A | Danh sách ≥200 dòng có phân trang server | vừa | — |
| W4b | A | Lighthouse trước/sau | vừa | — |
| W5a, W5b | A | RTL + jsdom + test tương tác; coverage-v8 | vừa | — |
| W6a | A | Bỏ role chết, sửa chú thích Supabase | nhỏ | — |
| W6b | A | `/api/*` trả 401 JSON thay vì redirect (`dal.ts:42`) | nhỏ | L13 |
| W7a | A | Handler chung 422/404 có `code`, trừ text2sql (xem B9) | nhỏ | — |
| W7c, W§3 guard | A | Một kiểu kết quả action, `errorCode()` dùng chung | nhỏ | — |
| W8a | A | `loading.tsx` cho từng khu | nhỏ | L5 |
| W8b | A | `apps/web/app/global-error.tsx` | nhỏ | L6 |
| W+ mobile | A | Project Playwright mobile | nhỏ | — |
| W Nộp README | A | Bảng tài khoản demo theo vai trò | nhỏ | — |
| W+ nhánh/PR, tên repo, báo cáo/video | D | Quy trình nộp | lớn | — |
| W§3 `http.ts:79` | B | Sửa chú thích RFC 7807 | nhỏ | — |
| W§4 (12 hàng requirement-map) | B | Cập nhật số liệu | nhỏ | — |

**Đếm theo phát hiện gốc.** Dòng gộp được đếm từng mục. Có khoảng 6 mục trùng giữa N, W và E.

| Bộ audit | A | B | C | D |
|---|---|---|---|---|
| Next.js | 19 | 35 | 14 | 6 |
| Expo | 19 | 24 | 0 | 11 |
| Đề Web | 15 | 14 | 3 | 3 |
| **Tổng** | **53** | **73** | **17** | **20** |

Chưa kiểm tận nơi: N8, N17, N20-N23, N31, phần lớn E-S8 đến S15, E-X, E-D.
Với các mục này tôi dựa vào trích dẫn của audit; tôi không phủ nhận chúng.
