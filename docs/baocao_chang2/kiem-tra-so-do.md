# Kiểm tra sơ đồ luồng dữ liệu so với mã nguồn WattPrint

Ngày kiểm: 2026-11-28. Chỉ đọc, không sửa sơ đồ hay mã.

Nguồn đối chiếu:

- Mã backend nhánh `feat/privacy-load-data`, HEAD `f055bc1` cộng thay đổi chưa commit (đường dẫn `app/...`, `alembic/...`, `scripts/...` tính từ `wattprint-backend/`).
- Mã web: `wattprint-web/apps/dashboard/messages/vi/*.json`, `wattprint-web/apps/web/messages/vi/legal.json`.
- Dịch vụ `wattprint-text2sql-mcp`.
- Sơ đồ ở `baocao_chang2/so-do-nhom/` (đọc nhãn từ `.drawio`), phân tích ở `docs/superpowers/specs/2026-11-28-privacy-data-flow.md` (nhánh `main`).

Ký hiệu trạng thái: **Khớp**, **Sai** (mã làm khác hình), **Chưa có trong mã** (chỉ thiết kế), **Thiếu trên sơ đồ** (mã có luồng, kho, bên nhận mà hình không vẽ).

"Số luồng" là số mũi tên có tên trên bản vẽ (đếm từ drawio, sai số ±1). Luồng chỉ cần sửa nhãn vẫn tính là Khớp về hướng, nhưng được nêu trong bảng.

---

## 0. Tóm tắt, xếp theo mức quan trọng cho báo cáo quyền riêng tư

Sơ đồ đang mô tả một hệ thống chặt hơn bản đang chạy. Những chỗ dễ bị hỏi vặn nhất:

1. **"Chỉ gọi dịch vụ ngoài khi đã đồng ý" chưa đúng trên máy chủ.** `consent_enforced` mặc định `False` (`app/config.py:88`), `docker-compose.yml:13` đặt `${CONSENT_ENFORCED:-false}`, `.env` không đặt. Khi tắt, `outbound.require` bỏ qua (`app/common/outbound.py:102`) và `consented_sql` trả `TRUE` (`outbound.py:76`). Mọi hình 6.4, 6.1, 6.5, 7.3 và mục "Ràng buộc riêng tư" của TN10, TN11, TN13 đang nói điều mã chưa làm. Trang chính sách công khai đã thừa nhận (`apps/web/messages/vi/legal.json`, mục `bases.consent.body`). Cách sửa: ghi "đã có cơ chế chặn, đang tắt trên máy chủ" hoặc bật cờ trước khi nộp.
2. **Thư điện tử (TN13, L27, 2.4) sai nội dung.** Hình và L27 nói thư "không chứa số liệu điện hay giờ giấc". Mã gửi tên thiết bị, số phút chạy, W, kWh, đồng, "điện nền ban đêm tăng", "nhà có vẻ nhiều hoạt động" cho thành viên mức đầy đủ (`app/modules/insight/services/mail.py:60-157`, `:241`), tóm tắt tuần có kWh, tiền, tên nhà trong tiêu đề (`mail.py:274-329`). Không có thư mời: mã mời chỉ hiện cho chủ hộ (`members.py:46-54`).
3. **6.3 "Che thông tin cá nhân" làm ít hơn hình.** Chỉ 5 mẫu regex: email, thẻ (Luhn), CCCD/CMND, điện thoại, số tài khoản (`app/modules/copilot/services/privacy.py:25-60`); không che tên người, địa chỉ (chính sách công khai ghi rõ "tên và địa chỉ không được nhận ra"). Không có bước thay tên thiết bị/phòng bằng tên loại: `tools.py:134-142` và `:282` đưa nguyên `Device.name` cho mô hình, `copilot_ro.device` mở cả `name`, `room` cho text2sql. Che xảy ra ở route trước khi lưu (`routes/copilot.py:56`), không phải bước giữa 6.2 và 6.4.
4. **"Không bao giờ đọc D01, D02" sai.** Công cụ `standby` đọc `reading_1m` từng phút 00:00-05:00 khi nhà để Wappi ở mức theo giờ (`tools.py:627-675`, SQL `:640`) và gửi 5-percentile mỗi đêm cho mô hình. Chỉ chặn ở mức theo ngày (`tools.py:628`). Wappi còn gửi kèm 12 tin gần nhất của cuộc trò chuyện (`chat.py:26`, `:205-218`, `:326-331`), còn chú thích 10 nói "chỉ lượt đang hỏi".
5. **Thời hạn lưu theo từng nhà (7.1, D09, 3.4) không có.** Chỉ có chính sách chung theo bảng (`scripts/apply_retention.py:24-34`: 30/90/400/800 ngày, thô 30, phút 90, giờ 400, ngày 800, `tb_device_cycle` 90). Tổng theo ngày không phải "giữ đến khi chủ hộ xóa" mà bị xóa sau 800 ngày. Dọn bảng thường (cảnh báo 400 ngày, `tb_expect_hourly`, `tb_ingest_batch`...) chỉ chạy khi `RETENTION_TIERS=true` (`app/modules/insight/services/jobs.py:157-163`), mặc định tắt.
6. **AstralX bị vẽ sai vai trò và chỗ đặt.** Hình/phân tích: chỉ giọng nói, "tại Việt Nam". Mã: AstralX còn là nhà cung cấp chat dự phòng nhận cả câu hỏi, hội thoại, kết quả tra cứu (`llm.py:91`, `:156`) và embedding câu hỏi (`documents.py:124-150`); không có `provider.zdr` cho AstralX (`llm.py:68-83`). Giao diện nói rõ "chưa xác nhận được xử lý ở đâu" (`dashboard/messages/vi/copilot.json:210`, `:220`).
7. **Nhóm 8 và quyền hỗ trợ hầu như không có mã.** Không bảng, route, vai trò nào cho D13, D14, D15 (dạng kho), D16; không vai TN06; quản trị viên chỉ có `GET /users` (`auth/routes/user.py:61-63`); không route khóa/mở tài khoản. Người vận hành vẫn đọc được DB (chính sách công khai nói thẳng, mục `ai.items.training`).
8. **Telegram nhận thêm thứ hình không vẽ.** Báo "NILM trễ" gửi UUID nhà (`jobs.py:166-174`), không qua đồng ý. Đánh giá chỉ gửi khi bấm 👎 (`conversations.py:133`), có kèm id tin nhắn (`routes/copilot.py:124`); `purpose` của tin này không nằm trong `PURPOSES` nên không có cổng đồng ý (`outbound.py:21`).
9. **Thời tiết không nằm ở tiến trình 4.** Dự báo/NILM đọc bảng `tb_home_weather_hourly` (`energy/services/weather_inputs.py`), chỉ nạp bằng script `scripts/import_refit_weather.py` (Open-Meteo/ERA5, ngoại tuyến). OpenWeather chỉ được gọi từ trang thời tiết (`energy/routes/weather.py:51`) và công cụ `weather` của Wappi (`tools.py:505-522`).
10. **Không có đường vào cho nhà thật.** Không route tạo nhà (chỉ `PATCH /home/current`), không route gắn thiết bị đo, không route nhận lô số đo (`app/modules/ops/routes/__init__.py` rỗng; `ingest_readings` chỉ gọi từ script `scripts/replay_refit.py`), không route sửa tên thiết bị. TN07 và 2.1-3.1 là thiết kế. Sản phẩm cũng không có ứng dụng điện thoại, trong khi tài liệu 1.1 nói có.
11. **Hành vi xóa khác văn bản 2.6, 1.4.** Chủ hộ còn thành viên bị từ chối xóa tài khoản (`account.py:33-40`), không xóa cả nhà. Gỡ thành viên hoặc rời nhà **xóa** trò chuyện, kế hoạch, cảnh báo của người đó (`members.py:147-156`), trái với "trò chuyện vẫn thuộc tài khoản của họ". Xóa nhật ký gửi ra ngoài đi cùng tài khoản (FK `ondelete=CASCADE`, `app/models/privacy.py:56-61`).
12. **Hai ma trận có ô sai** (mục 5, 6): D01 TN03/TN04-Đ thực tế được đọc (live power, stream); D08 thành viên thấy cả danh sách; D12 chủ hộ không thấy lượt "nhân danh cả nhà"; D18 thành viên đọc kế hoạch đã kết thúc của chủ hộ; cột TN13 thiếu D04/D05/D06; cột TN11 thiếu việc nhận nội dung chat khi dự phòng; D11→TN10 là 12 tin gần nhất.

**Đúng hoàn toàn (không cần sửa nội dung):** hình 04-dfd-level1-4-1, 4-4, 4-5, 5-2, 5-3, 5-4, 5-5; 6-1; 6-4 (nhãn đúng nhưng xem mục 1 ở trên về đồng ý); 6-5; 6-6; 7-2; 7-4 (hai điều bổ sung nhỏ); 7-5; 7-6; 2-1 (chỉ sửa), 2-5, 3-3. Chi tiết ở mục 4.

---

## 1. `01-bfd` (sơ đồ phân rã chức năng)

Khớp: 31 trên 45 chức năng lá. Cả 8 nhóm và gốc khớp bố cục.

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 1.3 Cập nhật hồ sơ cá nhân | Chưa có trong mã (chỉ có lựa chọn thông báo) | `app/modules/auth/routes/user.py:18-45`: chỉ `GET /me`, `GET/PATCH /me/preferences`; không route đổi tên/email. Chính sách công khai: "tên hoặc email thì gửi yêu cầu tới email ở mục 1" | Đổi nhãn thành "Đặt lựa chọn thông báo" hoặc bỏ ô khỏi nhóm "giữ nguyên" |
| 1.5 Khóa, mở tài khoản | Chưa có trong mã | `is_active` chỉ được đọc (`auth/dependencies.py:44`); không route ghi; admin chỉ `GET /users` (`user.py:61-63`) | Tô lại là "thiết kế", hoặc ghi "qua bảng quản trị Keycloak" |
| 2.1 Khai báo thông tin nhà | Sai một phần | Chỉ `PATCH /home/current` (`home/routes/home.py:35`); không route tạo nhà (`grep Home(` chỉ có model) | "Sửa thông tin nhà" |
| 2.2 Gắn thiết bị đo | Chưa có trong mã | `Meter.claim_code_hash` có trong model (`home/models/model_meter.py:32`) nhưng không route `claim` | Đánh dấu thiết kế |
| 2.3 Quản lý thiết bị điện | Chưa có trong mã (chỉ xem) | `energy/routes/devices.py:42-75` chỉ `GET`; thiết bị do NILM tạo (`nilm/services/devices.py:51`) | "Xem thiết bị" |
| 3.1 Tiếp nhận lô số đo | Chưa có trong mã | `ops/routes/__init__.py:1-3` rỗng; `ingest_readings` (`ops/services/ingest.py:87`) chỉ gọi từ `scripts/replay_refit.py:71` | Đánh dấu thiết kế |
| 3.2 Kiểm tra lô trùng, lô trước mốc đã xóa | Sai nhãn | Trùng xét theo (series, ts) từng dòng, không có "mã lô": `ingest.py:165-166`; mốc xóa `ingest.py:154` | "Kiểm tra dòng trùng, dòng trước mốc đã xóa" |
| 3.4 Hạ độ chi tiết khi hết hạn lưu | Sai một phần | Chính sách chung theo bảng, không theo nhà: `scripts/apply_retention.py:24-34` | "Xóa số đo hết hạn theo chính sách chung" |
| 3.5 Nạp dữ liệu nhà mẫu | Sai một phần | Script chạy trên máy chủ (`scripts/seed_demo_homes.py`, `replay_refit.py`), không phải chức năng của quản trị viên | "Nạp dữ liệu nhà mẫu (người vận hành chạy lệnh)" |
| 7.1 Đặt thời hạn lưu của nhà | Chưa có trong mã | `Home` không có cột thời hạn (`home/models/model_home.py:17-47`); chỉ `GET /home/current/privacy` đọc `keep_days` (`energy/services/retention.py:28`) | Đổi thành "Xem dữ liệu đang giữ" |
| 7.7 Cấp quyền hỗ trợ có thời hạn | Chưa có trong mã | không bảng, route (toàn kho) | Đánh dấu thiết kế |
| 8.1, 8.2, 8.4, 8.5, 8.6 | Chưa có trong mã | `app/models/privacy.py` chỉ có `tb_consent`, `tb_outbound_log` | Đánh dấu thiết kế, hoặc ghi "quy trình thủ công" |
| 8.3 Quản lý danh mục bên nhận | Chưa có trong mã (chỉ là văn bản tĩnh) | danh mục là chuỗi JSON ở `dashboard/messages/*/copilot.json` (`consent.*`) và `web/messages/*/legal.json` (`sharing.items`), không là bảng | "Công bố danh mục bên nhận (văn bản)" |

---

## 2. `02-dfd-context`

Khớp: 19 trên 27 luồng.

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| L09 TN05→0 "Cấu hình, lệnh khóa/mở tài khoản" | Chưa có trong mã | Xem 1.5 ở trên; admin chỉ đọc danh sách | Bỏ nhãn "lệnh khóa/mở", giữ "yêu cầu danh sách tài khoản" |
| L10 0→TN05 "dữ liệu hỗ trợ được cấp" | Chưa có trong mã | Không có đường nào để quản trị viên đọc dữ liệu nhà qua API | Bỏ "dữ liệu hỗ trợ được cấp, thông báo được cấp quyền" |
| L11, L12 TN06↔0 | Chưa có trong mã | Không vai TN06 trong mã; `auth/dependencies.py:52-58` chỉ có vai `admin` | Ghi chú "thủ công ngoài phần mềm" như L13, L14 |
| L15 0→TN10 "Câu hỏi đã che, số liệu tối giản" | Sai nhãn | Chỉ che 5 mẫu regex (`copilot/services/privacy.py:25-60`); thêm 12 tin trò chuyện gần nhất (`chat.py:26`, `:205-218`); tên thiết bị gốc (`tools.py:134-142`) | "Câu hỏi (đã che email, số điện thoại, giấy tờ, thẻ, tài khoản), 12 tin gần nhất, kết quả tra số liệu theo ngày hoặc giờ" |
| L15 phần "chỉ khi người hỏi đã đồng ý" | Sai (mặc định tắt) | `app/config.py:88`, `docker-compose.yml:13` | Ghi "có cổng đồng ý, đang tắt trên máy chủ" |
| L17/L18 TN11 "Bên nhận đặt tại Việt Nam" | Chưa xác nhận | `dashboard/messages/vi/copilot.json:220` ("chưa xác nhận được"); `legal.json` `sharing.items.ai` | Bỏ "tại Việt Nam"; vẽ TN11 như "chưa xác nhận nơi xử lý" |
| 0→TN11 (luồng thiếu) | Thiếu trên sơ đồ | AstralX nhận cả chat khi OpenRouter lỗi và embedding câu hỏi: `llm.py:91`, `:156`; `documents.py:124-150` | Thêm vào L15 "câu hỏi, hội thoại, kết quả tra cứu (khi OpenRouter lỗi)" tới TN11 hoặc gộp AstralX vào TN10 |
| L19 0→TN14 | Khớp + Thiếu | `routes/copilot.py:116-128` (chỉ 👎); thêm báo NILM trễ `jobs.py:166-174` (UUID nhà) | Thêm "báo vận hành (mã nhà)" |
| L22/L23 TN12 | Khớp luồng, sai mục đích | `energy/services/weather.py:91-103` chỉ gửi lat/lon tỉnh; dữ liệu về dùng cho trang thời tiết và Wappi, không cho dự báo | Đổi nhãn L23 "Dữ liệu thời tiết (hiển thị, Wappi)" |
| L24, L25 TN07↔0 | Chưa có trong mã | không route nhận lô | Ghi "thiết kế" |
| L27 0→TN13 "Không chứa số liệu điện hay giờ giấc sinh hoạt" | Sai | `mail.py:60-157`, `:241-242`, `:274-329` | "Địa chỉ thư; thư cảnh báo (tên thiết bị, mức dùng, số phút), tóm tắt tuần (kWh, tiền), thư xác minh do Keycloak gửi; mức 'theo ngày' nhận thư chung không số liệu". Bỏ "thư mời", "thông báo kết quả xử lý yêu cầu", "thư thông báo sự cố" |
| L20/L21 TN09 | Khớp luồng, sai tên bên | Đăng nhập chạy qua Keycloak do WattPrint vận hành, Google là lựa chọn qua Keycloak (`keycloak/realm/wattprint-realm.json:14`, `:189-203`) | TN09 → "Google (đăng nhập, nếu chọn)"; bỏ khỏi hình nếu Keycloak đã nằm trong biên |
| Luồng thiếu: Keycloak → TN13 | Thiếu trên sơ đồ | Realm bật `verifyEmail`, `smtpServer` (`wattprint-realm.json:225-226`); chính sách: "Thư tài khoản do Keycloak gửi không có trong nhật ký" | Thêm "thư xác minh, đặt lại mật khẩu" |
| Kho Keycloak (mật khẩu băm, IP, phiên) | Thiếu trên sơ đồ | `docker-compose.yml:47-60` (`keycloak-db`), `legal.json` `collected.items.session` | Thêm kho "D19 Tài khoản đăng nhập (Keycloak)" |

---

## 3. `03-dfd-level0` (8 trang)

Số luồng khớp trên tổng: 1: 13/15; 2: 7/8; 3: 6/9; 4: 5/7; 5: 12/16; 6: 14/14 (nhưng thiếu 3 luồng); 7: 12/14; 8: 1/15.

### Trang 1, Quản lý tài khoản

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| TN05→1 "Lệnh khóa/mở tài khoản" | Chưa có trong mã | như 1.5 | Bỏ nhãn |
| Người dùng→1 "Hồ sơ sửa đổi" | Chưa có trong mã | như 1.3 | "Lựa chọn thông báo, yêu cầu xóa tài khoản" |
| 1→D12 (thiếu) | Thiếu trên sơ đồ | `tb_outbound_log.user_id`, `home_id` `ondelete=CASCADE` (`app/models/privacy.py:56-61`) cùng D10 | Thêm "Nhật ký gửi ra ngoài cần xóa" |
| 1→Keycloak (thiếu) | Thiếu trên sơ đồ | `account.py:61-73` xóa tài khoản Keycloak sau cùng | Thêm "Tài khoản đăng nhập cần xóa" |

### Trang 2, Quản lý hộ gia đình

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 2→TN13 "Thư mời" | Sai | `members.py:46-54` trả mã trong phản hồi API, không gửi thư | Bỏ luồng này |
| TN03→2 "thiết bị", 2→TN03 "kết quả gắn thiết bị" | Chưa có trong mã | như 2.2, 2.3 | Bỏ "thiết bị", "kết quả gắn thiết bị" |

### Trang 3, Thu nhận và lưu trữ số đo

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| TN07→3 và 3→TN07 | Chưa có trong mã | như 3.1 | Ghi "thiết kế"; hiện số đo vào qua script |
| TN05→3 "Lệnh nạp dữ liệu mẫu" | Sai | script vận hành, không qua tài khoản quản trị | Đổi tác nhân thành "người vận hành (dòng lệnh)" |
| D07–D09→3 "Thiết bị đo đã gắn, mốc đã xóa, thời hạn lưu" | Sai một phần | không có "thời hạn lưu" theo nhà; mốc xóa ở `tb_home.history_erased_before` (`model_home.py:46-47`) | Bỏ "thời hạn lưu" |
| D01–D04→3 "mã lô đã nhận" | Sai | trùng theo (series, ts) | "dòng đã nhận" |

### Trang 4, Phân tích điện năng

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 4→TN12 "Tọa độ cấp tỉnh", TN12→4 "Dữ liệu thời tiết" | Sai | Tiến trình 4 đọc `tb_home_weather_hourly` (`energy/services/weather_inputs.py:27-37`), nạp bằng script ngoại tuyến (`scripts/import_refit_weather.py:110`); không có lời gọi mạng | Bỏ TN12 khỏi trang 4; thêm vào trang 5 và 6 |
| D01–D04→4 | Khớp, nhưng phát hiện bất thường đọc theo phút (D02) | `insight/services/detectors.py:75-79` | Giữ, ghi "số đo theo phút" |

### Trang 5, Tra cứu và theo dõi

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| TN05↔5 "Yêu cầu xem hỗ trợ", "Dữ liệu hỗ trợ được cấp" | Chưa có trong mã | không route cho admin | Bỏ cả hai |
| 5↔D12–D13 "Quyền hỗ trợ còn hạn", "Nhật ký truy cập hỗ trợ" | Chưa có trong mã | không bảng D13 | Bỏ |
| D07–D09→5 "Mức xem, thời hạn lưu" | Sai một phần | không thời hạn lưu theo nhà | "Mức xem" |
| TN12 (thiếu) | Thiếu trên sơ đồ | `energy/routes/weather.py:51` gọi OpenWeather khi xem trang thời tiết | Thêm cặp luồng TN12↔5 "Tọa độ cấp tỉnh / thời tiết" |
| D01→5 (thiếu) | Thiếu trên sơ đồ | số liệu tức thời và luồng sự kiện đọc `tb_reading` thô (`meter.py:241-277`, `energy/routes/dashboard.py:31`, `:64-96`) | Thêm "Số đo chi tiết → 5" (chủ hộ, thành viên mức đầy đủ) |

### Trang 6, Hỏi đáp với trợ lý Wappi

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 6→TN10 "Câu hỏi đã che, số liệu tối giản" | Sai nhãn | như L15 | Dùng nhãn L15 mới |
| D01–D04→6 "Số liệu theo giờ, theo ngày" | Sai | công cụ `standby` đọc theo phút (`tools.py:640`) khi mức theo giờ | "Số liệu theo ngày; theo giờ; điện nền theo đêm (từ số phút)" |
| 6→TN11 | Khớp luồng, thiếu hướng chat dự phòng | `llm.py:91`, `:156` | Thêm "câu hỏi, hội thoại, kết quả tra cứu (dự phòng)" |
| TN12↔6 (thiếu) | Thiếu trên sơ đồ | `tools.py:505-522` | Thêm "Tọa độ tỉnh / thời tiết" |
| 6→D11 | Khớp, thiếu bản âm thanh đọc lưu 30 ngày | `voice.py:37`, `:214-229` (`tb_speech`) | Ghi "bản đọc thành tiếng (30 ngày)" |
| 6↔text2sql (thiếu) | Thiếu trên sơ đồ | `tools.py:809-870` gọi `text2sql`, dịch vụ này gửi câu hỏi và hàng kết quả lên OpenRouter (`wattprint-text2sql-mcp/backend/agent_package/get_chat_models.py:13`), nhật ký chỉ 1 dòng (`tools.py:825`) | Thêm "Truy vấn số liệu (dịch vụ trong nhà, đi tiếp tới TN10)" |
| 6→TN14 "Đánh giá câu trả lời" | Khớp + Thiếu | chỉ khi 👎 (`conversations.py:133`) | Nhãn: "Đánh giá 👎, mã câu trả lời; nội dung nếu tích gửi kèm" |

### Trang 7, Quản lý quyền riêng tư

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| TN03→7 "Thời hạn lưu", "quyền hỗ trợ"; 7→D07–D09 "Thời hạn lưu" | Chưa có trong mã | như 7.1, 7.7 | Bỏ hai nhãn này |
| 7→TN05 "Thông báo được cấp quyền hỗ trợ" | Chưa có trong mã | không route | Bỏ |
| 7↔D12–D13 "Quyền hỗ trợ", "nhật ký hỗ trợ" | Chưa có trong mã (D13) | không bảng | Chỉ giữ D12 |
| D15–D16→7 "Danh mục bên nhận" | Sai | không là kho; là chuỗi JSON frontend | Vẽ thành "Văn bản thông báo (giao diện)" thay vì kho |
| 7→D10 "Đồng ý kèm nội dung thông báo" | Sai | chỉ lưu `version`, thời điểm (`auth/services/consent.py:36-46`; `outbound.py:20`) | "Đồng ý kèm mã bản thông báo và thời điểm" |
| Mục đích đồng ý | Thiếu trên sơ đồ | ba mục đích `wappi`, `voice`, `email` (`outbound.py:21`, `app/models/privacy.py:28`) | Thêm "thư điện tử" vào 7.3 |

### Trang 8, Tuân thủ bảo vệ dữ liệu

Chỉ luồng 8→TN01 "Thông tin công khai" (trang chính sách tĩnh) khớp. Mọi luồng còn lại thuộc 8.1-8.6 là Chưa có trong mã (không bảng D14, D15 dạng kho, D16; không vai TN06; không thư thông báo). Sửa đề xuất: đánh dấu cả trang là "quy trình thủ công, chưa có phần mềm", hoặc bỏ nền xanh "đã làm" khỏi trang.

---

## 4. `04-dfd-level1-{1..8}-{n}`

Khớp theo nhóm: nhóm 1: 17/25 luồng; 2: 16/22; 3: 16/21; 4: 12/16; 5: 27/32; 6: 33/36; 7: 17/26; 8: 1/28.
(Nhóm 6 đếm đủ vì luồng đều tồn tại, nhưng xem điều kiện "đồng ý đang tắt" ở mục 0.)

### Nhóm 1, tài khoản

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 1.1, TN09 | Khớp luồng, sai tên bên | `provision_user` (`auth/services/user.py:11-47`) tạo hồ sơ từ `sub`, `email`, `name` | Nhãn TN09: "Keycloak (WattPrint vận hành), Google nếu chọn" |
| 1.2 | Khớp + Thiếu | `auth/services/demo.py:228-260` (tạo tài khoản Keycloak, 24 giờ), `:209-225` dọn khi có khách mới | Thêm ghi chú "tự xóa sau 24 giờ, khi có khách mới đến" |
| 1.3 | Chưa có trong mã | như BFD 1.3 | "Đặt lựa chọn thông báo" |
| 1.4 | Khớp + Sai điều kiện | Chủ hộ còn thành viên bị từ chối (`account.py:33-40`); mọi xóa đồng bộ; không có "20 ngày" | Thêm luồng 1.4→D12 và 1.4→Keycloak; ghi "chủ hộ cần gỡ thành viên trước" |
| 1.5 | Chưa có trong mã | như BFD 1.5 | thiết kế |

### Nhóm 2, hộ gia đình

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 2.2 (cả hình) | Chưa có trong mã | như BFD 2.2 | thiết kế |
| 2.3 TN03→2.3 "Tên, phòng của thiết bị", 2.3→D07 | Chưa có trong mã | không route ghi | Bỏ hai luồng; giữ D05→2.3 |
| 2.4 2.4→TN13 "Thư mời" | Sai | `members.py:46-54` | Bỏ luồng; mã mời hiển thị cho chủ hộ ở giao diện (`privacy/components/members.tsx`) |
| 2.5 | Khớp | `members.py:129-144`, mặc định `daily` ở `members.py:82` | Thêm "xóa trò chuyện và cảnh báo tức thời của người bị hạ mức" (`members.py:140-143`) |
| 2.6 | Khớp luồng, thiếu hệ quả | `_remove` xóa trò chuyện, kế hoạch, cảnh báo (`members.py:147-156`; `insight/services/watches.py:559-562`) | Thêm 2.6→D11 "trò chuyện cần xóa", 2.6→D18 "kế hoạch, cảnh báo cần xóa" |

### Nhóm 3, số đo

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 3.1 TN07→3.1 | Chưa có trong mã | như BFD 3.1 | thiết kế |
| 3.2 3.2→TN07 "Xác nhận nhận lô" | Chưa có trong mã (kết quả trả về cho hàm gọi, `ingest.py:24-30`) | | thiết kế |
| 3.2 D01→3.2 "Mã lô đã nhận" | Sai | trùng theo (series, ts) | "Dòng đã có (khóa theo thiết bị, thời điểm)" |
| 3.4 D09→3.4 "Thời hạn lưu của nhà" | Sai | `scripts/apply_retention.py:24-34` | "Chính sách lưu chung của hệ thống" |
| 3.4 (luồng thiếu) | Thiếu trên sơ đồ | D04 bị xóa sau 800 ngày; D06 cảnh báo 400 ngày chỉ khi `RETENTION_TIERS=true` (`jobs.py:30-40`, `:157-163`) | Thêm 3.4→D04 "bản theo ngày hết hạn (800 ngày)"; 3.4→D06 (nếu bật) |
| 3.5 TN05→3.5 | Sai | script vận hành | "Người vận hành (dòng lệnh)" |

### Nhóm 4, phân tích

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 4.2 D03→4.2 "Tổng hợp theo giờ" | Sai | đọc `reading_1m` (`detectors.py:76`) | "Tổng hợp theo phút" |
| 4.3 4.3→TN12, TN12→4.3 | Sai | thời tiết đọc từ bảng đã nạp (`weather_inputs.py`) | Thay bằng D? "Thời tiết theo giờ của nhà" (kho mới), bỏ TN12 |
| 4.3 D07→4.3 "Tỉnh của nhà" | Sai | dự báo không dùng tỉnh lúc chạy | bỏ |

### Nhóm 5, tra cứu

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 5.1 TN05↔5.1, D13↔5.1 | Chưa có trong mã | không route | Bỏ bốn luồng |
| 5.1 D09→5.1 "Thời hạn lưu" | Sai | `meter.py:132-143` đọc chính sách lưu của hệ thống (`keep_days`) | "Chính sách lưu chung" |
| 5.1 D01 (thiếu) | Thiếu trên sơ đồ | `meter.py:241-277`, `dashboard.py:31`, `:64-96` | Thêm D01→5.1 (mức đầy đủ) |
| 5.1 TN04 "Biểu đồ theo mức xem" | Khớp | `dashboard.py:47`: mức theo ngày nhận chuỗi theo ngày, trả 200 (không 403); `meter.py:169-173`; chỉ `/stream` và `/expected` trả 403 (`home/dependencies.py:34-38`, `dashboard.py:64`, `expect/routes/__init__.py:20`) | Ghi rõ "chuỗi theo ngày" |
| 5.1 (chi tiết) | Thiếu | thành viên mức ngày thấy tổng "hôm nay" cập nhật theo khối 6 giờ (`meter.py:104-110`, `dashboard.py:28-36`) | Ghi "ngày hiện tại theo khối 6 giờ" |
| 5.5 "Nhắc việc" | Sai nhẹ | mã có kế hoạch tiết kiệm (`insight/routes/plans.py`) và cảnh báo do người dùng đặt, không có nhắc việc | "Kế hoạch, cảnh báo tự đặt" |

(5.2, 5.3, 5.4: Khớp. Thành viên mức ngày không nhận "đang bật/công suất": `energy/routes/devices.py:22-37`; cảnh báo chỉ lấy ngày: `insight/routes/alerts.py:40-54`.)

### Nhóm 6, Wappi

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 6.1 (cổng đồng ý) | Khớp khi bật | `routes/copilot.py:54`, `:163` | Ghi chú "cổng đồng ý đang tắt" |
| 6.2 "Không bao giờ đọc D01, D02" (văn bản phân tích) | Sai | `tools.py:627-675` | Bỏ câu này; thêm luồng D02→6.2 "điện nền theo đêm (mức theo giờ)" |
| 6.3 toàn bộ | Sai | `copilot/services/privacy.py:25-60`; `routes/copilot.py:56` (che trước khi lưu, không giữa 6.2 và 6.4); `tools.py:134-142`, `:282` | Đổi tên tiến trình thành "Che email, số điện thoại, giấy tờ, thẻ, tài khoản"; chuyển vị trí lên trước 6.2; bỏ luồng D07→6.3 "Tên thiết bị, tên phòng" hoặc đổi thành "mã tên thiết bị gửi nguyên" |
| 6.4 D11→6.4 (thiếu) | Thiếu trên sơ đồ | 12 tin gần nhất gửi kèm (`chat.py:205-218`) | Thêm D11→6.4 "Lịch sử 12 tin" |
| 6.4 gọi phụ (thiếu) | Thiếu trên sơ đồ | Llama Guard (`guard.py:43-54`), embedding tìm tài liệu (`documents.py:105-121`), text2sql | Thêm ghi chú "ba lời gọi phụ cùng bên nhận" |
| 6.4 bên nhận | Sai một phần | AstralX nhận cả chat (`llm.py:91`) | TN10 gồm OpenRouter (ngoài nước) + AstralX (chưa xác nhận) |
| 6.5 | Khớp | `chat.py:443` (`sent`), `voice.py:188` | Thêm "bản đọc lưu 30 ngày (D11)" |
| 6.6 | Khớp | `routes/copilot.py:106-128` | Nhãn TN14 như L19 mới |

### Nhóm 7, quyền riêng tư

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 7.1 TN03→7.1, 7.1→D09 | Chưa có trong mã | như BFD 7.1 | Đổi thành "Xem dữ liệu đang giữ" (chỉ còn hai luồng đọc) |
| 7.3 7.3→D10 | Sai | `consent.py:36-46` | "Đồng ý kèm mã bản thông báo, thời điểm" |
| 7.3 D15→7.3 | Sai | chuỗi JSON frontend | "Văn bản thông báo (giao diện)" |
| 7.3 mục đích | Thiếu | `email` là mục đích thứ 3 | thêm |
| 7.4 | Khớp | `home/services/home.py:93-112`, `energy/services/erase.py` | Thêm 7.4→D18 "kế hoạch bị cắt các ngày đã xóa" (`erase.py:34-44`) |
| 7.5, 7.6 | Khớp | 7.6 chỉ thấy lượt gửi của chính mình (`outbound.py:137-150`), nhật ký giữ 90 ngày (`jobs.py:183`) | Bỏ chữ "nhân danh cả nhà" ở 7.6 |
| 7.7 (cả hình) | Chưa có trong mã | | thiết kế |

### Nhóm 8

8.1-8.6: Chưa có trong mã (tất cả luồng, trừ 8.3→TN01 "Thông tin công khai" là trang chính sách tĩnh). Sửa đề xuất: ghi "quy trình thủ công" trên cả 6 hình, bỏ D13, D14, D16 khỏi nhóm "kho đã có".

---

## 5. Ma trận tác nhân – chức năng (mục 3 của tài liệu)

Khớp: khoảng 70 trên 86 ô có ký hiệu.

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 2.4 × TN13 "T" | Sai | không gửi thư mời (`members.py:46-54`) | Xóa ô |
| 5.1 × TN05 "K<sup>c</sup>", 7.7 (cả hàng), 8.1-8.6 (cả hàng), 7.1 × TN03 "K" | Chưa có trong mã | như mục 1 | Ghi "thiết kế" |
| 7.1 × TN04 "N" | Chưa có trong mã | | như trên |
| 1.4 × TN03 "K" | Khớp có điều kiện | `account.py:33-40` | Thêm chú thích: "chủ hộ còn thành viên: bị từ chối" |
| 3.2 × TN07 "K", 3.4 chú thích a "lấy từ 7.1" | Chưa có trong mã / Sai | như BFD 3.2, 3.4 | "Chạy hằng ngày theo chính sách chung" |
| 6.1-6.5 chú thích d, f "chỉ khi đã đồng ý" | Khớp khi cờ bật | `config.py:88` | Thêm "(cờ đang tắt)" |
| 6.6 × TN05 "N", TN14 "T" | Khớp | `routes/copilot.py:106-128` | Thêm "chỉ khi 👎" |
| 5.1 × TN04 chú thích b "chỉ nhận số liệu theo ngày" | Khớp | `dashboard.py:47` | Ghi "chuỗi theo ngày, trả 200" |
| 2.6 × TN03, TN04 | Khớp | | Thêm "xóa trò chuyện, kế hoạch, cảnh báo của người rời" |

---

## 6. Ma trận tác nhân – quyền truy cập dữ liệu (mục 4 của tài liệu)

Khớp: khoảng 150 trên 190 ô có ký hiệu hoặc gạch.

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| D01 × TN03 "D" (chỉ xóa), TN04-Đ "–" | Sai | Chủ hộ và thành viên mức đầy đủ đọc số đo thô: `meter.py:241-277` (`latest_reading`), `:262` (`main_readings`), `energy/routes/dashboard.py:31`, `:64-96` | TN03 "R D", TN04-Đ "R" (D01 qua `/overview`, `/stream`) |
| D02 × TN10 "–" | Sai (mức theo giờ) | `tools.py:640` | Chú thích 2 mở rộng: "Gồm điện nền theo đêm, tính từ số theo phút" |
| D03, D04 × TN04-N | Khớp | `dashboard.py:47` | Ghi chú: trả 200 với chuỗi theo ngày; `/stream`, `/expected` 403 |
| D04 × TN04-N chú thích | Thiếu | ngày hiện tại theo khối 6 giờ: `meter.py:104-110` | Thêm vào chú thích 4 |
| D07 × TN10 "–" | Sai | tên thiết bị (`tools.py:134-142`, `:282`, `:602`), vùng (`tools.py:525`, `copilot_ro.home`: tỉnh, loại nhà, diện tích, năm xây — `alembic/versions/updates/20261128_5f7ab6bb083c_copilot_less_detail.py:62-65`) | TN10 "R" một phần |
| D08 × TN04-Đ/N "R<sup>6</sup> chỉ dòng của mình" | Sai | `members.py:100-119`: mọi thành viên không phải khách đọc cả danh sách (tên, mức xem); email chỉ chủ hộ | Chú thích 6: "đọc tên và mức xem của mọi thành viên; email chỉ chủ hộ" |
| D08 × TN13 "R<sup>7</sup>" | Sai | không gửi thư mời | Xóa ô |
| D10 × TN06 "R" | Chưa có trong mã | không route | thiết kế |
| D10 "U<sup>8</sup>" | Khớp theo nghĩa thêm dòng mới | `consent.py:36-46` chỉ INSERT | Ghi "ghi dòng mới" |
| D11 × TN10 "R<sup>10</sup> chỉ lượt đang hỏi" | Sai | `chat.py:26`, `:205-218`, `:326-331` | Chú thích 10: "lượt đang hỏi và tối đa 12 tin gần nhất của cuộc trò chuyện" |
| D11 × TN11, TN14 | Khớp | `voice.py:52-77`, `:180-198`; `routes/copilot.py:118-128` | giữ |
| D11 × TN11 (còn thiếu) | Thiếu | AstralX nhận chat dự phòng, embedding | Thêm "R" kèm D03, D04, D05, D06 khi OpenRouter lỗi |
| D12 × TN03 "R<sup>12</sup> cộng lượt nhân danh cả nhà" | Sai | `outbound.py:137-150` lọc `user_id` | Chú thích 12: chỉ lượt của chính mình |
| D12 × TN06 "R", D13 (cả hàng), D14 (cả hàng), D16 (cả hàng) | Chưa có trong mã | không bảng, route, vai | thiết kế |
| D13 × TN05, TN05-H "R" | Chưa có trong mã | | thiết kế |
| D02, D03, D04, D05, D06 × TN05-H "R" | Chưa có trong mã | không cơ chế quyền hỗ trợ | thiết kế |
| D17 × TN05 "R U<sup>14</sup>" | Sai | `user.py:61-63` chỉ đọc | "R" |
| D17 × TN13 "R<sup>7</sup>" | Khớp | `mail.py:25-32` | Thêm D04 (tóm tắt tuần), D05, D06 (cảnh báo) vào cột TN13, với chú thích "thành viên mức ngày nhận thư không số liệu" |
| D18 × TN04, TN02 "chỉ dữ liệu của chính người đó" | Sai | `insight/services/plans.py:332-357` và `:319-329`: thành viên đọc kế hoạch đã kết thúc của chủ hộ | Chú thích 8 cho D18: "cộng kế hoạch đã kết thúc của chủ hộ" |
| D12 sau khi xóa tài khoản | Thiếu | FK CASCADE (`privacy.py:56-61`) | D12 "D" theo tài khoản bị xóa |
| Kho chưa có trong danh mục | Thiếu | `tb_speech` (âm thanh đọc 30 ngày), `tb_notification_log` (đã gửi thư, `mail.py:191-197`), `tb_watch` (cảnh báo tự đặt kèm SQL), `tb_scope_token`, `tb_ingest_batch`, `tb_cohort_stat`, `ai.dim_home/dim_device` (bản sao nhà), Keycloak DB | Thêm vào danh mục D01-D18 hoặc ghi chú "kho kỹ thuật" |

---

## 7. Bảng tác nhân TN01-TN15 và từ điển luồng (văn bản phân tích)

Khớp: 8 trên 15 tác nhân (TN01, TN02, TN03, TN04, TN07 về nghĩa, TN08, TN12 về nhận, TN15 thủ tục).

| Phần tử | Trạng thái | Bằng chứng | Sửa đề xuất |
|---|---|---|---|
| 1.1 "ứng dụng điện thoại" | Sai | không có app điện thoại trong repo; `keycloak_client_ids` có `wattprint-mobile` (`config.py:22`) nhưng chưa có ứng dụng | Bỏ "ứng dụng điện thoại" |
| 1.1 "Máy chủ và kho dữ liệu đặt tại Việt Nam" | Chưa kiểm chứng trong mã | `docker-compose.yml` không nêu vị trí | Thêm "theo cấu hình triển khai" hoặc bỏ nếu chưa có bằng chứng |
| 1.1 "dịch vụ đăng nhập do WattPrint tự vận hành" + TN09 "hiện là Google" | Sai | Keycloak vận hành, Google chỉ là lựa chọn (`wattprint-realm.json:189-203`) | TN09 = "Google (tùy chọn), qua Keycloak" |
| TN05 "Cấu hình dịch vụ ngoài, lệnh nạp, khóa, mở", "Chỉ xem dữ liệu một nhà khi chủ hộ cấp quyền hỗ trợ" | Chưa có trong mã | | thiết kế; thêm "người vận hành có quyền máy chủ/DB vẫn đọc được" (chính sách công khai) |
| TN06 | Chưa có trong mã | không vai | "Chủ dự án (một cá nhân) theo trang chính sách" |
| TN07 "Khóa thiết bị chỉ cho ghi vào đúng nhà" | Chưa có trong mã | `ingest.py:112-114` tra theo `serial`, không khóa | thiết kế |
| TN10 "Chỉ gọi khi đã đồng ý", "Không nhận số theo phút…" | Sai/Chưa | `config.py:88`; `tools.py:640` | Xem mục 0 |
| TN10 "Nhà cung cấp cam kết không giữ để huấn luyện" | Khớp cho OpenRouter, Sai cho AstralX | `llm.py:68`, `:75-83` | "OpenRouter: yêu cầu không lưu; AstralX: chưa áp dụng được" |
| TN11 "AstralX, tại Việt Nam", "Không chuyển ra nước ngoài" | Chưa xác nhận | UI `copilot.json:220`; chính sách `sharing.items.ai` | "AstralX (chưa xác nhận nơi xử lý)" |
| TN12 "để hiệu chỉnh dự báo" | Sai | mục 3 trang 4 | "để hiển thị thời tiết và Wappi trả lời" |
| TN13 "Nội dung thư không chứa số liệu điện…" | Sai | mục 2 | như L27 |
| TN14 "Chỉ nhận điểm đánh giá" | Khớp + Thiếu | `jobs.py:166-174` | Thêm báo vận hành |
| TN02 "tự xóa khi hết hạn dùng thử" | Khớp một phần | chỉ xóa khi có khách mới (`demo.py:209-225`) | "tự xóa sau 24 giờ, khi có khách mới" |
| Từ điển L05 "thời hạn lưu… quyền hỗ trợ"; L06 "nhật ký truy cập hỗ trợ"; L08 "nhật ký gửi ra ngoài của chính thành viên" | Sai/Chưa có | | bỏ hai cụm đầu; L08 giữ |
| 5.3.9 mục 1.4 "Hoàn tất trong 20 ngày; chủ hộ xóa thì nhà bị xóa theo" | Sai | `account.py:33-41` xóa ngay; từ chối khi còn thành viên | "Xóa ngay; chủ hộ cần không còn thành viên" |
| 5.3.9 mục 2.6 "Trò chuyện và đồng ý của người đó vẫn thuộc tài khoản" | Sai | `members.py:147-156` | "Trò chuyện, kế hoạch, cảnh báo của người đó ở nhà này bị xóa" |
| 5.3.9 mục 3.4 "D04 giữ đến khi chủ hộ xóa" | Sai | `apply_retention.py:31-32` (800 ngày) | "D04 giữ 800 ngày" |
| 5.3.9 mục 6.3 | Sai | mục 4, nhóm 6 | Viết lại theo mã |
| 5.3.9 mục 7.3 "bản thông báo đã hiển thị" | Sai | `consent.py:36-46` | "mã bản thông báo" |

---

## 8. Việc làm thêm để hình khớp mà không đụng mã

1. Thêm một ghi chú ở đầu các hình nhóm 6, 7: "Cổng đồng ý có trong mã, đang tắt trên máy chủ (`CONSENT_ENFORCED=false`)". Hoặc bật cờ trước khi nộp và chạy lại ca thử trong `tests/test_consent.py`.
2. Vẽ đường nét đứt cho phần "thiết kế": 7.1, 7.7, 1.5, 2.2, 3.1, 8.x, TN05-H, TN06. Chính văn bản phân tích đã dùng nền xanh cho "bổ sung", dễ nhầm với "đã làm".
3. Tách "AstralX" thành bên riêng có nhãn "chưa xác nhận nơi xử lý", nối với 6.4 (chat dự phòng) và 6.1/6.5 (giọng nói).
4. Thêm kho Keycloak, `tb_speech`, `tb_notification_log`, `tb_watch` vào danh mục.

## 9. Không kiểm được

- DB đang chạy (giá trị thực của chính sách lưu, `jobs` TimescaleDB): chỉ đọc mã và migration, không truy vấn.
- Nơi đặt máy chủ SMTP, máy chủ WattPrint, AstralX: không có bằng chứng trong mã.
- Mã web ngoài các tệp thông điệp và `features/privacy` chỉ được xem lướt.
