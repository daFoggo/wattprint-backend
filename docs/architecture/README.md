# Kiến trúc WattPrint hiện tại

Đối chiếu mã nguồn và cấu hình ngày 30/11/2026. Backend nghiệp vụ là một ứng dụng FastAPI theo mô-đun. Các tiến trình xử lý nền triển khai bằng container riêng và dùng chung kho nghiệp vụ của backend. Agent Text2SQL có mã nguồn, API, worker và kho metadata riêng. Bảng dưới mô tả cấu hình trong repo. Trạng thái và cấu hình của từng máy triển khai có thể khác.

## Các khối chạy

| Khối | Trách nhiệm | Bằng chứng |
|---|---|---|
| Next.js | Trang giới thiệu, dashboard, phiên web, proxy cho các tuyến Wappi. Hai ứng dụng chạy từ cùng image trong Compose web. | [Compose web](https://github.com/daFoggo/wattprint-nextjs/blob/a1c91af/compose.yaml), [dashboard](https://github.com/daFoggo/wattprint-nextjs/tree/a1c91af/apps/dashboard) |
| Expo | Ứng dụng mobile dùng Expo Router. Đăng nhập qua Keycloak và dùng các API được nối từ client. Một số màn hình của bản mobile vẫn dùng dữ liệu mô phỏng. | [README mobile](https://github.com/daFoggo/wattprint-expo/blob/381ca61/README.md), [feature mobile](https://github.com/daFoggo/wattprint-expo/tree/381ca61/src/features) |
| FastAPI `api` | Router nghiệp vụ dưới `/api/v1`, OpenAPI, kiểm tra danh tính và quyền theo nhà. Khởi động sau khi chạy migration. | [Điểm vào](../../app/main.py), [Compose backend](../../docker-compose.yml), [xác thực](../keycloak-auth.md) |
| `replay`, `nilm`, `insight` | Phát lại số đo demo, suy luận công suất thiết bị và tính toán định kỳ. Ba tiến trình chạy riêng, dùng các mô-đun trong cùng repo và truy cập TimescaleDB của backend. | [Replay](../../scripts/replay_refit.py), [NILM worker](../../app/modules/nilm/worker.py), [Insight worker](../../app/modules/insight/worker.py) |
| Keycloak | Cấp token từ realm `wattprint`. Compose backend cấu hình cả PostgreSQL riêng của Keycloak. | [Compose backend](../../docker-compose.yml), [hướng dẫn xác thực](../keycloak-auth.md) |
| WattPrint Agent | FastAPI riêng cho Text2SQL, giao diện quản trị, worker nạp chỉ mục, PostgreSQL metadata và Qdrant. Agent dùng một kết nối nguồn riêng có giới hạn với dữ liệu WattPrint. | [Compose agent](https://github.com/daFoggo/wattprint-agent/blob/6157dd2/compose.yaml), [README agent](https://github.com/daFoggo/wattprint-agent/blob/6157dd2/README.md) |

```mermaid
flowchart LR
    User["Người dùng"] --> Web["Next.js web và dashboard"]
    User --> Mobile["Ứng dụng Expo"]
    Web --> IdP["Keycloak"]
    Mobile --> IdP
    Web -->|"HTTPS và SSE"| API
    Mobile -->|"HTTPS"| API
    subgraph Backend["Một backend nghiệp vụ WattPrint"]
        API["FastAPI /api/v1"] --> DB[("TimescaleDB")]
        Replay["replay demo"] --> DB
        NILM["Worker NILM"] --> DB
        Insight["Worker insight"] --> DB
    end
    API -->|"JWKS"| IdP
    API -->|"HTTP Text2SQL"| Agent["WattPrint Agent"]
    Agent -->|"Vai chỉ đọc và phạm vi được cấp"| DB
    Agent --> Metadata[("PostgreSQL metadata")]
    Agent --> Vector[("Qdrant")]
```

## Luồng dữ liệu

1. **Số đo và thiết bị.** Replay đọc CSV demo và ghi dữ liệu vào kho nghiệp vụ qua mã ingest dùng chung. Worker NILM đọc số đo tổng, ghi ước tính thiết bị và cập nhật điểm tiếp tục trong cùng giao dịch. API đọc dữ liệu tổng hợp theo màn hình, còn insight xử lý các công việc định kỳ như hóa đơn, dự báo và cảnh báo. Xem [thiết kế dữ liệu](../database-design.md) và [nguồn NILM](../nilm-datasets.md).
2. **Wappi.** Dashboard mở luồng trò chuyện với FastAPI. Khi cần truy vấn số liệu tự do, Wappi gọi Text2SQL bằng HTTP và gửi token phạm vi. Cấu hình cùng một `TEXT2SQL_SERVICE_KEY` ở backend và agent để xác thực khóa dịch vụ. Mặc định Compose để khóa rỗng. Khi agent chưa có khóa, tuyến chat Text2SQL bỏ qua kiểm tra `X-Service-Key`. Agent dùng catalog và chỉ mục Qdrant để lập kế hoạch, biên dịch SQL và truy vấn trong giao dịch chỉ đọc. API lưu hội thoại WattPrint trong kho nghiệp vụ. Agent có lưu trữ hội thoại riêng cho ứng dụng của nó. Xem [công cụ Wappi](../../app/modules/copilot/services/tools.py), [router Text2SQL](https://github.com/daFoggo/wattprint-agent/blob/6157dd2/backend/modules/text2sql/routes/router_chat.py) và [tầng truy vấn nguồn](https://github.com/daFoggo/wattprint-agent/blob/6157dd2/backend/modules/text2sql/repositories/source_query_repository.py).
3. **Kế hoạch tiết kiệm.** Wappi có thể gợi ý kế hoạch. Việc tạo kế hoạch chạy qua API insight trong FastAPI. Người dùng có thể xem hoặc dừng kế hoạch qua cùng API. Xem [router kế hoạch](../../app/modules/insight/routes/plans.py).
4. **Quyền riêng tư.** Backend kiểm tra quyền thành viên. Compose mặc định để `CONSENT_ENFORCED=false` và `RETENTION_TIERS=false`. Đặt `CONSENT_ENFORCED=true` để máy chủ chặn lời gọi cần đồng ý và `RETENTION_TIERS=true` để bật tác vụ dọn theo tầng cho bảng thường. [Minh chứng quyền riêng tư](../evidence/privacy.md) ghi kết quả ở môi trường đã bật hai cờ. Kiểm tra cấu hình của từng môi trường khi vận hành.

## Phương án môn học và bản triển khai

| Phương án môn học | Hiện trạng theo mã nguồn |
|---|---|
| Envoy trước năm API nghiệp vụ | API nghiệp vụ chung trong FastAPI. Giữ riêng ứng dụng Text2SQL và dịch vụ danh tính Keycloak. |
| `core_db`, `nilm_db`, `insight_db`, `copilot_db` riêng | API và các worker xử lý trên TimescaleDB của WattPrint. PostgreSQL của Keycloak và PostgreSQL metadata của agent có vai trò riêng. |
| RabbitMQ, AMQP, outbox/inbox, DLQ | Worker đọc và ghi kho nghiệp vụ. Replay và NILM có cơ chế tiếp tục từ dữ liệu đã xử lý. |
| Saga cho kế hoạch tiết kiệm | API và tầng nghiệp vụ insight nằm trong cùng backend. |
| Đo độ chịu lỗi trước và sau khi thêm middleware | Có ca kiểm thử và cấu hình CI trong repo. Bản đối chiếu này xác nhận mã và cấu hình, chưa có kết quả chạy diễn tập lỗi trên stack. |

Các file Excalidraw `00` đến `07` và `gen_excalidraw.py` trong thư mục này thuộc **đề xuất SOA lịch sử**. Chúng vẫn mô tả các khối và luồng dự kiến ở học phần. Xem [mô tả gốc](https://github.com/daFoggo/wattprint-backend/blob/5ae67bf/docs/architecture/README.md) và [báo cáo SOA đã đối chiếu](../soa/README.md).
