# Kế hoạch ID-limit

Spec: [spec.md](spec.md). Thư mục: `docs/work/2026-12-02-nilm-limit/`. Không dùng GPU. Thời gian là ước tính: E0 mất khoảng 1 h cho 5 hộ.

## Kỷ luật đăng ký trước

| Trước khóa (X1–X7, chỉ hộ phát triển) | Sau khóa |
|---|---|
| Được đổi: θ_X, τ, luật khớp, đặc trưng, k, cấu hình bộ dò từng nhánh, danh sách lớp, các ngưỡng cổng | Không đổi gì |
| Mỗi thay đổi thêm một dòng vào `design-log.md`: ngày, thay đổi, lý do, số liệu dev đã xem | Chạy lại chỉ khi sửa lỗi không liên quan tới thước; báo cả hai kết quả |
| Không đổi `scripts/nilm_e0.py`, trừ thêm tham số `opener` vào `load_home`, giữ mặc định cũ. Test E0 phải vẫn qua | |

## Chạy tối nay, không cần giám sát (chỉ hộ phát triển)

| Bước | Việc | Script / kiểm chứng | Thời gian | Đầu ra | Quyết định |
|---|---|---|---|---|---|
| X0 | Tạo thư mục. Tải zip 20, 21 nếu thiếu, kiểm md5 theo `manifest.json`, không giải nén | `dl_enertalk.sh`, md5 khớp | ~30 phút tải | Zip đủ 22 | L2 có đủ hộ |
| X1 | Kiểm định lỗi E0 từ cache: tỷ lệ gán/thật; số lượt dò trong mỗi lượt thật; phân bố thời lượng; chu kỳ làm việc và công suất ON trung vị của từng ổ; khoảng cách giữa đối chứng và thật; tên ổ trong 5 hộ | `scripts/nilm_limit_audit.py` đọc `e0_cache/analysed.pkl`. Test: dữ liệu tổng hợp 1 ổ, biết trước tỷ lệ vỡ vụn | ~5 phút | `x1_audit.json`, bảng trong `dev-report.md` | Xác nhận lỗi đo (a); tủ kimchi nhỏ hay bị trùng; danh sách lớp; θ_X |
| X2 | Tầng dữ liệu và sự kiện thật: đọc zip, lưu theo hộ P/Q 1 Hz của tổng, cạnh tổng của 4 nhánh × 12 cấu hình, cửa sổ 15 Hz ±3 s quanh cạnh, sự kiện thật của các ổ. Kiểm số lên/xuống mỗi cặp: \|lên − xuống\|/lên ≤ 0,1 | `scripts/nilm_limit.py --split dev --stage events`, `tests/test_nilm_limit.py` (sóng vuông → 1 cặp; hai tải chồng nhau; tải nhiều mức) | ~1–1,5 h | `limit_cache/dev_XX.pkl`, `x2_events.json` | θ_X cuối; có cần tách bậc của tải nhiều mức không |
| X3 | Khớp, đối chứng, M1, M1b, M2. Chọn một cấu hình mỗi nhánh theo trung vị M1 trên dev | `--stage detect` (từ cache). Test: đối chứng trên dữ liệu tổng hợp cho R^dịch ≈ 0 | ~15 phút | `x3_detect.json` | V0 trên dev (R^dịch ≤ 0,05?); τ; cấu hình bị khóa |
| X4 | M3 (kNN bỏ-một-ngày, hai tập âm), M4. Hằng chuẩn hóa đặc trưng 15 Hz | `--stage ident`. Test: hai lớp cùng P, khác Q → AUC ≈ 1 ở pq, ≈ 0,5 ở p | ~20 phút | `x4_ident.json` | M3 có phân biệt được không; n tối đa khả thi |
| X5 | M5, bootstrap theo hộ, viết `dev-report.md` ("thiết kế, không phải bằng chứng") | `--stage report`. Test bootstrap: 1 hộ lặp lại → CI độ rộng 0 | ~10 phút | `dev-report.md`, `dev-results.json` | Độ rộng CI kỳ vọng; ngưỡng C1–C6 hợp lý không |
| X6 | Quét tính mới: IEEE Xplore, Google Scholar: "NILM sampling rate reactive power same households identifiability" | Ghi vào `papers/novelty.md` kèm mức đọc | ~1 h | Cập nhật novelty | Tuyên bố (b) còn an toàn không |
| X7 | Bản nháp khóa: hằng số cuối, `design-log.md`, nháp `lock.json` (chưa ký) | Ruff check và format trên `scripts tests`; `pytest tests/test_nilm_limit.py tests/test_nilm_e0.py` | ~15 phút | Gói đưa người dùng duyệt | Sang L1 |

Mọi bước X chạy với `--split dev`. Ở X2, code chỉ có `DEV_HOMES`; `LOCKED_HOMES` chỉ được thêm ở L1.

## Chờ người dùng duyệt (mở hộ khóa)

| Bước | Việc | Điều kiện | Thời gian | Đầu ra |
|---|---|---|---|---|
| L1 | Người dùng duyệt `dev-report.md`, `design-log.md`, ngưỡng. Thêm `LOCKED_HOMES`. Ký `lock.json` (sha256 của spec, `nilm_limit.py`, `nilm_e0.py`, hằng số). Commit | Người dùng nói rõ là đồng ý | – | Commit khóa |
| L2 | `--split locked --check`: chỉ in ngày hợp lệ, số sự kiện thật, cặp đủ điều kiện. Không in thước. Áp luật loại trừ, commit danh sách | Script từ chối chạy nếu hash khác `lock.json` | ~1 h | `locked-check.json` |
| L3 | Một lần chạy đầy đủ trên hộ khóa. Nhánh 15 Hz xử lý từng ngày | Như L2 | ~3–5 h | `results.json`, `report.md` kèm hash khóa |
| L4 | Áp cổng V0, C1–C6, N đúng như đã khóa. Viết kết quả, cập nhật `decision.md` | – | – | Quyết định cuối và khung bài báo |

Nếu thiếu thời gian: ưu tiên X1 → X2 → X3. C1 và V0 chỉ cần ba bước này.
