# Hồ sơ nghiên cứu (2026-12-02)
Sáu lượt đọc mã (backend, agent, web, expo), chỉ ghi điều có file:line. Gạch **[đã tự kiểm]** là điều người viết tự đọc lại mã; còn lại do trợ lý đọc, chưa kiểm lại. Đường dẫn backend tính từ wattprint-fastapi/.

## 1. Dữ liệu và ranh giới (route 57 [đã tự kiểm])
- 48 bảng có ORM (6 account, 30 energy, 10 copilot, 2 thông báo). Ngoài ORM: ai.dim_*, ai.fact_*, copilot_ro.*, aggregate liên tục reading_1m/1h/1d và device_estimate_1m/1h/1d, etl.tb_watermark, tb_refresh_tokens.
- **15 khóa ngoại chéo nhóm**: tb_home_member.home_id và tb_home_invite.home_id → tb_home (model_home_member.py:26, model_home_invite.py:23); tb_alert_feedback / tb_savings_plan / tb_watch .user_id → tb_users (model_alert_feedback.py:24, model_savings_plan.py:50, model_watch.py:55); tb_notification_log.user_id, tb_outbound_log.user_id và .home_id (model_notification_log.py:19, app/models/privacy.py:57,60); tb_scope_token.home_id, ai_conversation.home_id và .user_id, tb_suggestion.home_id/.device_id/.alert_id, tb_suggestion_feedback.user_id (model_copilot.py:46,69,72,151,154,157,182).
- 14 câu SQL thô chéo nhóm: account.py:44-47 (xóa ai.dim_*, tb_ingest_batch), outbound.py:79,91 (đọc tb_consent), tools.py:121,640 (reading_1d/1m), jobs.py:34 (xóa ai.ai_tool_call), mail.py:175,312 (account) và :224,265 (energy), watches.py:93,106-110 (tb_scope_token, tb_home_member).
- 28 dòng import chéo nhóm đều qua api.py: bộ kiểm ranh giới (scripts/check_boundaries.py, chỉ quét app/ và đường import) không thấy 15 FK và 14 SQL.
- Mô-đun home gồm hai nhóm: thành viên/lời mời (account) và hồ sơ nhà (energy).
- Tiền đề kiểm thử: 98 tệp, 884 dòng def test_ (AGENTS.md: 1074 chọn chạy); 9 tệp test chạm hơn một nhóm.

## 2. Pipeline số đo → NILM → insight
- Chỉ có một nơi ghi số đo: ops.ingest_readings (ops/services/ingest.py:56-87); đường vào duy nhất là replay_refit.py:71 và seed (seed_demo_homes.py:272); router ops rỗng (ops/routes/__init__.py:3): chưa có nhà thật gửi số đo.
- NILM là process riêng (docker-compose.yml:203-226) nhưng cùng schema public. Ghi: tb_device, tb_series (devices.py:49-67), tb_inference_run, tb_device_estimate, tb_ingest_checkpoint. **Ước tính, checkpoint và trạng thái ok nằm trong một giao dịch** (nilm/services/runner.py:260-278) (trợ lý đọc, chưa tự kiểm lại).
- Người đọc ước tính: insight (detectors.py:128,140,227,233; watches.py:401; cycles.py:52), expect (expect/services/device.py:129,151), billing (device_forecast.py:171-212), copilot (dim). Không có trigger nào: NILM poll 60 s (nilm/worker.py:55), insight tick 60 s, alerts mỗi 300 s (insight/worker.py:35).
- Alert được tạo ở: detectors.py:324-347, 304-321, 483-506 và watches.py:431-462; payload gồm id, home_id, device_id, kind, severity, ts, payload JSONB, dedup_key.
- NILM không kiểm history_erased_before (chỉ ingest_readings kiểm, ingest.py:154); bundle mô hình là tệp ngoài DB (dataset/models/nilm, không có trong checkout).
- Số liệu khối lượng chép từ doc cũ, chưa chạy lại: 196.881.280 số đo, ~105k số đo/nhà/ngày (design.md:158,165-166).

## 3. Thông báo
- Thư cảnh báo: job mail 60 s (insight/worker.py:37, jobs.py:152-153); chỉ gửi alert open, chưa notified_at, và kind tier_near hoặc mức warning/critical, tuổi ≤ 1 ngày (mail.py:206-222). Thư tuần: thứ Hai từ 8h ICT (mail.py:302-331).
- **SMTP chạy trong giao dịch có khóa dòng**: s.get(Alert, with_for_update=skip_locked) rồi send trong cùng s.begin() (mail.py:214-250), timeout 20 s mỗi người [đã tự kiểm].
- Claim trước khi gửi: commit lỗi sau khi SMTP xong thì lượt sau gửi lại (mail.py:247-259). tb_notification_log không có cột trạng thái.
- Telegram chỉ cho phản hồi thumbs-down và NILM lag (notify.py:15-40; copilot.py:109-128; jobs.py:166-174): một lần, không thử lại, không kiểm đồng ý.
- Thư đọc thô bảng của account và energy (mail.py:175,224,265,312). Cấu hình mail người dùng: tb_user_preference có ba cột notify_anomaly, notify_tier, weekly_summary [đã tự kiểm]; web: home-settings.tsx:62, auto-alerts.tsx.
- Không có push điện thoại, không có locale (nội dung tiếng Việt viết cứng, mail.py:60-165). Thư xác minh/đặt lại mật khẩu do Keycloak gửi (docs/system/auth/keycloak.md:20).

## 4. Copilot, Wappi, text2sql
- 17 công cụ (tools.py:1140-1290). Đọc energy/billing/expect/insight qua api.py; ghi: create_watch (tools.py:1015-1071) và cancel_watch (:1111-1119). **WRITES = {"create_watch"}**: người xem demo (read_only) vẫn hủy được theo dõi [đã tự kiểm tools.py:1295].
- query_data → text2sql qua tb_scope_token (home_id, detail, hết hạn 5 phút; model_copilot.py:29-55), tools.py:813-823; agent đặt app.copilot_token (source_query_repository.py:84-85); view copilot_ro lọc theo current_home() và current_detail() (alembic …4d7b1e9a3c52, …5f7ab6bb083c).
- copilot_ro hiện có: home, device, series, bill, bill_item, alert (daily cắt giờ), suggestion, forecast_snapshot, reading_1h, device_estimate_1h (chỉ hourly), reading_1d, device_estimate_1d; **không có 1m và device_cycle** (5f7ab6).
- Agent không ép vai trò copilot_ro (README:55). Agent giữ hội thoại theo user_id do bên gọi gửi (README:88). Chỉ SCOPE_TOKEN là riêng của WattPrint; còn lại generic. Vector: agent 1536 chiều, WattPrint tb_chunk 1024 chiều (knowledge.py:76).
- Theo dõi tùy chỉnh chạy SQL đã lưu trên copilot_ro ngay trong insight (watches.py:96-130).
- Dữ liệu hội thoại: ai_conversation/message/speech/tool_call (cascade); xóa khi gỡ thành viên (members.py:147-156). Giọng nói là stub (voice.py:38-41,130-132).

## 5. Route, danh tính, client
- 57 route [đã tự kiểm bằng đếm decorator]: account 17 (demo 3, users 8, mời/thành viên 6), energy 30 (home 5, energy 7, billing 4, expect 1, insight 13), copilot 9, health 1. Preferences (2 route) là cấu hình thông báo.
- Membership đọc từ DB ở home/dependencies.py:13-21 (28 route trực tiếp, +6 Writable, +3 Detailed, +6 CurrentHome): đổi một chỗ.
- JWT kiểm trong FastAPI (auth/services/token.py:9); lần đăng nhập đầu tạo hồ sơ (auth/services/user.py:11-43).
- **Xóa tài khoản commit trước rồi mới gọi Keycloak** (account.py:61-73) [đã tự kiểm]; khách demo: demo.py:228-260, _purge chỉ quét tb_users (:209-225).
- Web là BFF: trình duyệt gọi route của Next; máy chủ Next gọi API (lib/http.ts:51-70, features/copilot/server.ts:100-107). Expo chỉ gọi GET /users/me (src/features/profile/api.ts:6); màn năng lượng dùng dữ liệu giả.
- envoy-gateway-design.md (cũ): 5 service theo kế hoạch cũ, tiền tố /api/core… không khớp /api/v1.

## 6. Vận hành và trạng thái
- Trạng thái trong process: bộ đếm khách demo (demo.py:50-67), thử mã mời (members.py:32-34), giọng nói (copilot.py:131-149), cooldown LLM (llm.py:70), cache dự báo/thời tiết, jobs insight tự chạy theo next_at của từng bản (insight/worker.py:21-26,61-68): mỗi bản chạy mọi job (khóa advisory chỉ chặn chồng lấn).
- Mọi bản API chạy alembic upgrade head lúc khởi động (Dockerfile:21). Compose: api không có healthcheck; insight và nilm chỉ chờ api service_started (docker-compose.yml:193-197,216-220). Không có request id, metrics, tracing. CI chỉ chạy ruff và kiểm ranh giới (ci.yml:20-22); repo agent không có CI.
- Test: conftest tạo <db>_test và chạy alembic mỗi lần (conftest.py:22-75); 4 test role cố định trong tests/db/test_roles.py.
