# Minh chứng: bảo vệ dữ liệu nếp sinh hoạt

Cập nhật 2026-12-09: nhà cung cấp giọng nói và LLM cũ đã gỡ khỏi hệ thống 2026-12-02 (xem [spec gỡ nhà cung cấp cũ](../../work/2026-12-02-remove-old-provider/spec.md)). Hiện chỉ OpenRouter nhận chat, embedding và giọng nói. Giọng nói chạy lại qua OpenRouter (chuyển giọng thành chữ `microsoft/mai-transcribe-2.5`, đọc `microsoft/mai-voice-2.1-flash`, dự phòng `elevenlabs/eleven-flash-v2.5` khi Microsoft không đọc được; OpenRouter định tuyến tới Microsoft, hoặc ElevenLabs với câu cần đọc khi dự phòng, từ 2026-12-10); mọi lời gọi kèm `provider: {zdr: true, data_collection: "deny"}`; 503 `voice_unavailable` nghĩa là thiếu khóa hoặc OpenRouter lỗi. Giọng nói dùng chung đồng ý `wappi` với chat (không còn hộp riêng); `/copilot/voice/speak` đọc to câu trả lời đang viết, không lưu. Các dòng nhắc nhà cung cấp cũ dưới đây mô tả trạng thái trước ngày gỡ, và dữ liệu đã gửi trước đó vẫn được công bố.

Hiện trạng ngày 28/11/2026, đã triển khai lên prod (dev và prod chung API và database). Trang này đối chiếu với mã nguồn; các test nêu dưới đây là test có
trong repo, **không được chạy lại khi viết trang này**. Yêu cầu gốc:
[intent.md](../../work/2026-11-28-privacy-load-data/intent.md).

**Trên prod:** chặn theo đồng ý đang bật (`CONSENT_ENFORCED=true`, đã thử trên prod: chưa đồng ý thì máy chủ từ chối) và
việc dọn hằng đêm cho bảng thường đang bật (`RETENTION_TIERS=true`; ngày bật chưa có dòng nào tới hạn). Mặc định trong mã
vẫn là tắt: máy mới phải đặt hai biến này. Phần còn lại ở mục "Chưa làm".

## Ba minh chứng ban giám khảo yêu cầu

| Minh chứng | Ở đâu |
|---|---|
| Sơ đồ luồng dữ liệu | [Sơ đồ tổng quan](diagrams/privacy-data-flow.svg); bộ chi tiết (tác nhân, chức năng, hai ma trận, DFD) đang được vẽ lại |
| Màn hình quyền riêng tư | [ảnh](privacy/anh/0-man-hinh-01-quyen-rieng-tu-chu-nha.png); toàn bộ ảnh ở [privacy/anh](privacy/anh/README.md) |
| Thử phân quyền | [Trước khi sửa](privacy/permission-matrix-before.md); [sau khi sửa](privacy/permission-matrix-after.md) (chạy thật 28/11, 57 thao tác khớp, 6 ca database đạt); test `services/core/tests/test_permissions.py` |

Bổ sung: [bảng mối đe dọa](privacy/threats.md); [quy trình sự cố 72 giờ và đầu vào đánh giá tác động](privacy/incident-72h.md) (bản nháp).

## Từng ý của đề

### "Dữ liệu phụ tải theo giờ có thể tiết lộ lịch sinh hoạt gia đình"

Chúng tôi rà toàn bộ nơi lưu, người đọc và nơi gửi đi trước khi sửa: [audit.md](../../work/2026-11-28-privacy-load-data/audit.md).

### "Giảm độ chi tiết phải lưu/chia sẻ"

**Chia sẻ: đã làm. Lưu: thời hạn theo bậc cho số đo và việc dọn hằng đêm cho bảng thường.**

| Đã làm | Minh chứng |
|---|---|
| AI mặc định chỉ xem theo ngày; chủ nhà tự bật theo giờ. Nhà demo (dữ liệu công khai) đặt theo giờ | `services/core/tests/db/test_roles.py::test_a_daily_token_sees_days_not_hours`; `tests/contract/test_copilot_scope.py::test_text2sql_claims_carry_the_home_and_level` |
| AI không còn đọc được view theo phút, lượt bật/tắt, tên nhà, mã bưu chính, số người | `services/core/tests/db/test_roles.py::test_copilot_reads_no_minute_runs_or_identity` |
| Ở mức ngày: không đọc số theo phút ban đêm, cảnh báo bỏ giờ | `services/core/tests/test_copilot_tools.py`: `test_at_daily_standby_reads_no_night_minutes`, `test_at_daily_alerts_give_the_day_only`, `test_at_daily_an_odd_hour_alert_keeps_no_start_hour` |
| Email, số điện thoại, số giấy tờ trong câu hỏi bị che trước khi lưu và gửi | `services/copilot/tests/test_privacy.py`; `services/copilot/tests/test_copilot_api.py::test_the_guard_reads_the_redacted_question` |
| Gọi OpenRouter kèm yêu cầu không lưu, không dùng để huấn luyện | `services/copilot/tests/test_copilot_llm.py::test_openrouter_is_asked_to_keep_and_train_on_nothing` |
| Thời hạn theo bậc cho số đo, áp ngày 28/11/2026 | `services/core/scripts/apply_retention.py`; so trước và sau trên database dùng chung (không phải trên bản sao): hóa đơn và tổng theo giờ, theo ngày không đổi; database 3161 MB còn 1165 MB |
| Đo chất lượng Wappi ở hai mức (một nhà, một lượt) | [d2-ai-detail](../wappi/results/d2-ai-detail-2026-11-28.md) |

Ở mức theo giờ, công cụ xem điện chờ vẫn đọc số theo phút trong hệ thống và gửi cho AI kết quả theo từng đêm.

Thời gian lưu hôm nay: số thô 30 ngày; tổng theo phút 90; theo giờ 400; theo ngày 800; lượt bật/tắt 90; dự đoán theo
giờ 400 (nhà có mô hình); cảnh báo 400; chi tiết lần tra cứu của Wappi 30; nhật ký NILM và lô công tơ 90; dự báo không có hạn; hóa đơn 25 kỳ; trò chuyện đến khi xóa; âm thanh đọc 30 ngày; nhật ký gửi ngoài 90 ngày.

### "Giới hạn quyền truy cập"

| Đã làm | Minh chứng |
|---|---|
| Chủ nhà mời người thân bằng mã dùng một lần; mức mặc định là chỉ theo ngày; đổi mức, gỡ; thành viên tự rời | `services/account/tests/test_members.py` |
| Người "chỉ theo ngày" bị từ chối số mịn hơn một ngày, kể cả khi hỏi Wappi, đặt nhắc, nhận mail cảnh báo | `services/core/tests/test_member_detail.py::test_a_daily_member_gets_no_figure_finer_than_a_day`, `services/core/tests/test_energy_api.py::test_a_daily_member_gets_the_series_by_day_only` (biểu đồ chỉ theo ngày), `services/core/tests/test_member_detail.py::test_a_daily_member_sets_no_watch_on_the_moment`, `test_wappi_answers_a_daily_member_by_day`; `services/notification/tests/test_sending.py::test_daily_member_gets_the_generic_text_without_device` |
| Mỗi thao tác API có mã trả về mong đợi cho bảy chủ thể; thêm route mà thiếu dòng thì test đỏ | `services/core/tests/test_permissions.py` |
| Vai database của AI chỉ thấy nhà trong token; không đọc bảng gốc, không ghi | `services/core/tests/db/test_roles.py` |
| Dịch vụ text2sql đòi khóa ở mọi router | `services/text2sql/tests/test_text2sql_chat.py::test_service_key_is_required_once_set` |
| Admin chỉ xem danh sách tài khoản, không có API đọc dữ liệu một nhà | cột admin của bảng thử quyền |

Giới hạn: người vận hành có quyền máy chủ và database vẫn đọc được mọi dữ liệu.

### "Cho phép xóa lịch sử"

| Đã làm | Minh chứng |
|---|---|
| Chủ nhà xóa lịch sử điện trước một ngày hoặc tất cả, ở mọi tầng lưu; nhà khác không đổi; nhà demo từ chối | `services/core/tests/test_erase_history.py` (API `DELETE /homes/current/history`) |
| Công tơ gửi lại lô cũ không đưa dữ liệu đã xóa quay lại | `test_a_meter_cannot_send_the_erased_readings_again` |
| Hóa đơn tính lại theo số còn giữ; dự đoán hằng đêm không dựng lại ngày đã xóa | `test_bills_follow_the_daily_totals`, `test_the_nightly_refresh_does_not_predict_erased_days_again` |
| Mỗi người xóa mọi trò chuyện của mình kèm âm thanh | `services/copilot/tests/test_erase.py::test_all_my_chats_go_at_once` |
| Xóa tài khoản xóa cả lựa chọn, thư đã xếp và nhật ký gửi ra ngoài ở dịch vụ thông báo; dịch vụ đó ngừng thì saga chờ, gọi lại và trả 202 | `services/account/tests/test_delete_account.py`, `services/notification/tests/test_sending.py::test_erase_removes_one_users_rows_and_twice_is_fine` |

Xóa lịch sử điện **không** xóa trò chuyện (câu trả lời cũ có thể còn chứa số liệu); đó là nút riêng. Dữ liệu đã gửi
cho dịch vụ ngoài không xóa được từ WattPrint.

### "Nêu rõ khi gọi dịch vụ ngoài"

| Đã làm (phần máy chủ) | Minh chứng |
|---|---|
| Một cửa ra chung; địa chỉ bên ngoài chỉ nằm ở cấu hình và cửa này | `libs/wattprint_common/wattprint_common/outbound.py`; `services/core/tests/test_outbound.py` |
| Nhật ký mỗi lần gửi (bên nhận, mục đích, loại dữ liệu, mức; không ghi nội dung), xem 30 ngày, giữ 90 ngày | `services/account/tests/test_consent.py::test_outbound_merges_the_three_senders_newest_first` |
| Mỗi câu trả lời của Wappi kèm danh sách đã gửi | `services/copilot/tests/test_copilot_api.py::test_each_answer_lists_what_it_sent_out` |
| Đồng ý theo mục đích (`wappi` phủ cả chat và giọng nói, `email`), mỗi lần đổi thêm một dòng; chưa đồng ý thì máy chủ từ chối (bật trên prod) | `services/account/tests/test_consent.py` (test tự bật việc chặn nếu cần) |
| Bấm 👎 chỉ gửi đánh giá; nội dung đi Telegram khi người dùng tích chọn | `tests/contract/test_outbound_merge.py::test_a_shared_thumbs_down_shows_in_my_outbound_log` |
| API tóm tắt "đang giữ gì, từ ngày nào" | `GET /homes/current/privacy`; `services/core/tests/test_privacy_overview.py` |

| Bên nhận | Nhận gì |
|---|---|
| OpenRouter (ngoài Việt Nam; chuyển tiếp giọng nói tới các mô hình của Microsoft, câu cần đọc tới ElevenLabs khi Microsoft lỗi) | Câu hỏi đã che, hội thoại, số liệu theo mức ngày hoặc giờ; âm thanh gốc khi nói với Wappi (không che được); câu trả lời cần đọc to |
| ~~Nhà cung cấp cũ~~ (đã gỡ 2026-12-02; dữ liệu đã gửi trước đó vẫn được công bố; vị trí máy chủ chưa từng rõ) | Trước ngày gỡ: như trên khi làm dự phòng; âm thanh gốc (không che được); câu trả lời cần đọc. Nay không gửi gì |
| OpenWeather | Tọa độ tỉnh, không kèm người |
| Telegram | Đánh giá 👎; nội dung nếu người dùng tích |
| SMTP | Địa chỉ email, cảnh báo, tóm tắt tuần |
| Google và mail tài khoản của Keycloak | Đăng nhập, xác minh; **không** qua cửa ra chung, không ghi nhật ký |

## Ảnh chụp

Chụp ngày 28/11/2026: một phần trên prod, phần còn lại trên dashboard dev (ghi rõ trong danh sách). Danh sách đầy đủ: [privacy/anh/README.md](privacy/anh/README.md).

- [x] `ANH-1` Trang Quyền riêng tư (khách demo trên prod): [ảnh](privacy/anh/0-man-hinh-01-quyen-rieng-tu-chu-nha.png)
- [x] `ANH-2` Trang Quyền riêng tư, thành viên chỉ theo ngày: [ảnh](privacy/anh/2-gioi-han-quyen-09-man-hinh-thanh-vien-theo-ngay.png)
- [x] `ANH-3` Hộp đồng ý Wappi: [ảnh](privacy/anh/4-dich-vu-ngoai-04-man-hinh-dong-y-wappi.png)
- [x] `ANH-4` Hộp đồng ý giọng nói (chụp 28/11, trước khi gộp vào đồng ý Wappi): [ảnh](privacy/anh/4-dich-vu-ngoai-05-man-hinh-dong-y-giong-noi.png)
- [x] `ANH-5` Dòng báo dưới ô chat và mục "Đã gửi ra ngoài": [ảnh](privacy/anh/4-dich-vu-ngoai-06-man-hinh-thong-bao-va-da-gui.png)
- [x] `ANH-6` Hộp xác nhận xóa lịch sử: [ảnh](privacy/anh/3-xoa-lich-su-03-man-hinh-xac-nhan-xoa.png)

## Chưa làm

1. Dự báo giữ không có hạn; `widgets` trong câu trả lời của Wappi giữ đến khi xóa trò chuyện.
2. Người "theo ngày": số hôm nay của từng thiết bị và tiền điện hôm nay vẫn chạy liên tục ([attacks.md](privacy/attacks.md) "Còn mở").
3. Chưa tự thử đủ ba loại người dùng và chưa chạy checklist UX (Đ6-W9 trong [checklist](../../work/2026-11-28-privacy-load-data/checklist.md)).
4. Câu chữ trang chính sách về chặn đồng ý và dọn dữ liệu đã sửa trong repo web; trang trên prod đổi ở lần triển khai web kế tiếp.
5. Nhà cung cấp cũ (đã gỡ 2026-12-02): dữ liệu gửi trước đó nằm ở nơi chưa biết, thời gian giữ chưa biết; không bao giờ gửi kèm yêu cầu không lưu. Không còn gửi mới.
6. Che dữ liệu cá nhân chỉ theo mẫu, chưa nhận ra tên người và địa chỉ.
7. Tệp mô hình tách thiết bị riêng của nhà chưa xóa theo tài khoản (hiện chỉ huấn luyện từ dữ liệu công khai).
8. Đã thử tấn công ([attacks.md](privacy/attacks.md)); chưa kiểm cấu hình bảo mật máy prod.
9. Căn cứ pháp lý chưa đối chiếu bản Công báo.
