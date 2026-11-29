# Thuật ngữ kiến trúc WattPrint

| Thuật ngữ | Nghĩa trong WattPrint |
|---|---|
| Backend nghiệp vụ | Một ứng dụng FastAPI theo mô-đun, phục vụ `/api/v1` và dùng kho nghiệp vụ TimescaleDB. |
| Worker | Tiến trình xử lý nền với entrypoint riêng. NILM và insight dùng chung kho nghiệp vụ với API. |
| Replay | Tiến trình đọc CSV và nạp số đo demo qua mã ingest dùng chung. |
| NILM | Tách tải thiết bị từ số công suất tổng. Kết quả là ước tính theo thiết bị. |
| Continuous aggregate | Dữ liệu tổng hợp do TimescaleDB làm mới. API và tác vụ nền sử dụng theo độ chi tiết cần thiết. |
| Wappi | Trợ lý năng lượng. Chat chạy qua SSE và có thể gọi công cụ nghiệp vụ hoặc Text2SQL. |
| Text2SQL | Agent độc lập, dùng catalog và chỉ mục Qdrant để lập kế hoạch truy vấn. Lớp thực thi đọc dữ liệu từ nguồn được cấp quyền. |
| Scope token | Token mang phạm vi đọc của một lượt truy vấn. Repository nguồn đặt token trong giao dịch. |
| API gateway, RabbitMQ, outbox, saga | Các thành phần và mẫu thiết kế trong phương án môn học. Xem [bảng đối chiếu](../architecture/README.md#phương-án-môn-học-và-bản-triển-khai). |
