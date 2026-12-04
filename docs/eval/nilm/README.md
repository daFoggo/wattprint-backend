# NILM trong WattPrint

Trang này mô tả NILM (tách điện năng của từng thiết bị từ công tơ tổng) như đang chạy trong repo, cách đo chất lượng, và trạng thái nghiên cứu tính đến 2026-12-02. Bộ dữ liệu ở [datasets.md](datasets.md). Số đo chất lượng ở [eval.md](eval.md).

## Đường đi của số đo

Đường dẫn mã trong trang này tính từ `services/core/` (`nilm/...` là `app/modules/nilm/...`).

![Worker nilm đọc kênh main của tb_reading, chạy bundle GRU và NILMFormer, ghi tb_device_estimate cùng checkpoint trong một giao dịch; api đọc các aggregate device_estimate và dashboard hiển thị](diagrams/nilm-pipeline.svg)

| Việc | Cách làm | Nguồn |
|---|---|---|
| Chọn nhà | Nhà có kênh `main` (`power_w`) và một model đang bật: model riêng của nhà, nếu không có thì model dùng chung (`home_id` rỗng) | `app/modules/nilm/services/runner.py` (`TARGETS`) |
| Lịch chạy | Mỗi `NILM_POLL_S` (60 giây) worker duyệt từng nhà và bắt kịp tới số đo mới nhất, mỗi lượt đọc tối đa 1 ngày | `nilm/worker.py`, `runner.py` (`CHUNK`) |
| Khóa | `pg_try_advisory_lock` theo khóa `nilm:<home_id>` giữ suốt đợt bắt kịp. Khóa đang bị giữ thì bỏ qua nhà đó | `runner.py` (`run_home`) |
| Điểm bắt đầu | Checkpoint `nilm` trong `tb_ingest_checkpoint`. Lần đầu của một nhà: số đo đầu tiên trong `NILM_HISTORY_DAYS` ngày gần nhất | `runner.py` (`_start`) |
| Suy luận | Lưới 15 giây, lấp khe tới 60 giây, cửa sổ 256 bin. Mỗi bundle là 5 bộ dò GRU cộng 5 bộ hồi quy NILMFormer. Phần còn lại sau khi trừ các thiết bị là `Other` | `nilm/services/windows.py`, `engine.py` |
| Ghi | `ingest_estimates` upsert vào `tb_device_estimate`, dời checkpoint và đánh dấu `tb_inference_run` là `ok` trong cùng một giao dịch. `tb_reading` không bị sửa | `runner.py` (`run_pass`), `ops/services/ingest.py` |
| Lỗi | Run đặt `failed` kèm lỗi, checkpoint giữ nguyên. Nhà lỗi thử lại sau 1, 2, 4 phút, tối đa 10 phút, không chặn nhà khác | `nilm/worker.py` |
| Tới dashboard | Ba continuous aggregate `device_estimate_1m`, `_1h`, `_1d`. `GET /api/v1/energy/devices` đọc chúng và gắn mức tin cậy (`high`, `medium`, `low`) từ file JSON cạnh bundle | `energy/services/devices.py`, `nilm/services/scores.py` |
| Chạy lại | Dời checkpoint `nilm` về trước. Run mới nhất thắng. Đổi model của nhà cũng làm vậy | `alembic/versions/public/20261117_7c1e5a9d3b20_nilm_models.py` |
| Cảnh báo trễ | Job `nilm_lag` của `insight` chạy mỗi ngày, báo người vận hành khi nhà chậm hơn 20 ngày so với công tơ (số đo thô chỉ giữ 30 ngày) | `insight/services/jobs.py` |

## Nhà nào có model

Trạng thái đọc từ `tb_nilm_model` và `dataset/models/nilm` ngày 2026-12-02.

| Nhà | Bundle | Thiết bị | File JSON điểm held-out |
|---|---|---|---|
| REFIT House 2 | `house2/nilm_pipeline.pt` (cũng là model dùng chung) | Fridge, WashMach, Dishwash, Microwave, Toaster, Kettle | Có |
| REFIT House 5 | `house5/nilm_pipeline.pt` | cùng sáu thiết bị | Có |
| Plegma House 1 | `house101/nilm_pipeline.pt` | AC, Boiler, Fridge, WashMach | Không, nên API không trả mức tin cậy |
| (chưa gắn nhà) | `house200/nilm_pipeline.pt`, nhãn ENERTALK | Fridge, Kimchi, WashMach, RiceCooker, Microwave | Không. Không có hàng trong `tb_nilm_model` |

Cả ba nhà đều là nhà demo phát lại từ bộ dữ liệu công khai. Chưa có nhà thật nào được tách thiết bị.

## Container nilm cần gì

| Cần | Giá trị |
|---|---|
| Image | build với `WITH_NILM=1` (PyTorch CPU). Image `api` không có torch |
| Biến môi trường | `DATABASE_URL`, `NILM_MODEL_DIR` (`/data/models/nilm`; `tb_nilm_model.artifact` tính từ thư mục này), `NILM_THREADS` (4), `NILM_HISTORY_DAYS` (365 trong compose, 90 mặc định trong `app/config.py`) |
| Mount | `./services/core/app`, `./services/core/scripts`, `./libs`; `./dataset` ở `/data` chỉ đọc |
| Thứ tự khởi động | sau `db` khỏe và `api` đã chạy (api chạy migration) |
| Lệnh | `python -m app.modules.nilm.worker` |

`api` cũng đặt `NILM_MODEL_DIR` vì nó đọc file JSON điểm số. Nguồn: `docker-compose.yml`.

## Cách đo chất lượng

`scripts/eval_nilm.py` so ước tính trong database với kênh cắm riêng của REFIT trên 30 ngày gần nhất. Thước chính là energy F1 (khớp năng lượng từng bước 15 giây) và sai số kWh. Mỗi bundle còn mang điểm trên tập held-out lúc huấn luyện, và điểm này quyết định mức tin cậy ở API (`NILM_HIGH_F1` 0,7, `NILM_MEDIUM_F1` 0,5). Các ngày REFIT chấm nằm trong thời gian huấn luyện nên báo cáo gọi chúng là in-sample. Số cụ thể chỉ đọc ở [eval.md](eval.md).

## Hướng nghiên cứu

Mục tiêu dài hạn: một nhà mới tự khám phá thiết bị, không cần nhãn. Pipeline ở trên chưa làm điều đó. Nó chạy model đã huấn luyện trước trên nhà có nhãn.

| Mục | Trạng thái | Nguồn |
|---|---|---|
| Hướng chính (nối lượt chạy từ P+Q 1 Hz, chấm theo ngày) | Dừng đúng theo ngưỡng đăng ký trước: 0 trên 11 cặp qua cổng, ngưỡng dừng là 4 | [E0 report](../../work/2026-12-02-nilm-e0/report.md), [quyết định sau E0](../../work/2026-12-02-nilm-self-discovery/decision-update.md) |
| Bài đo giới hạn nhận diện (ID-limit) | Đang ở giai đoạn thiết kế trên năm hộ phát triển. Chờ người dùng duyệt. Các hộ khóa chưa được mở | [spec](../../work/2026-12-02-nilm-limit/spec.md), [dev-report](../../work/2026-12-02-nilm-limit/dev-report.md) |

Kết quả E0 là một phép đo chưa đủ tin, chưa phải bằng chứng hướng sai. Hai loại nguyên nhân cần tách:

| Loại | Ví dụ trong E0 |
|---|---|
| Lỗi thước đo | Luật gán lượt tự thỏa với máy chạy liên tục (tủ lạnh). Đối chứng dịch 3 ngày 7 giờ vẫn đạt. Đơn vị đếm lượt thật và lượt dò không khớp. Cấu hình chọn trên chính dữ liệu chấm |
| Giới hạn của phương pháp hoặc tín hiệu | Mô hình hai trạng thái không khớp nồi cơm và máy giặt. Tủ kimchi gần như không thấy ở mọi nhánh. 15 giây làm mất bước ngắn. E0 chưa tách được hai khả năng này |

ID-limit đo trần trên: với nhãn hoàn hảo, tín hiệu nào đủ để thấy và phân biệt từng máy. Bài này không huấn luyện mô hình tự học.

## Chưa được tuyên bố

| Không nói | Lý do |
|---|---|
| Q (công suất phản kháng) giúp nhận diện | Cổng Q của E0 qua trên một thước không hợp lệ |
| Tính mới của hướng nghiên cứu | Mới đọc toàn văn vài bài. Chưa quét Scopus và IEEE |
| Chuyển được sang nhà mới, nhà ở Việt Nam hoặc điều hòa | Chưa có dữ liệu Việt Nam. ENERTALK không có điều hòa |
| Độ chính xác trên nhà thật | Ba nhà đang chạy là nhà demo. Điểm REFIT là in-sample. Nhà Plegma chưa có điểm held-out |
| Khám phá thiết bị không cần xác nhận | Hướng đó đã dừng |
