# 08. Text2SQL

Text2SQL trả lời câu hỏi dữ liệu và cung cấp API quản trị ngữ nghĩa. Người vận hành gọi API kết nối, metadata, từ điển, mô hình, metric, thuật ngữ, luật và ingestion. Copilot hỏi dữ liệu hộ qua SSE. Core dùng JSON khi kiểm tra và chạy theo dõi tùy chỉnh. Worker đồng bộ bản sao phân tích và chỉ mục Qdrant. Compose giới hạn cổng quản trị ở loopback và gateway không có route riêng cho Text2SQL. [Ứng dụng](../../../services/text2sql/text2sql_service/main.py) · [Copilot client](../../../services/copilot/copilot_service/services/tools.py) · [Core client](../../../services/core/app/modules/tools/services/tools.py) · [Worker](../../../services/text2sql/text2sql_service/worker.py) · [Compose](../../../docker-compose.yml) · [Gateway](../../../envoy/envoy.yaml)

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc, trạng thái và lỗi | API | Màn |
|---|---|---|---|---|---|
| 08-NV-01 | Quản lý kết nối PostgreSQL | Vận hành | Liệt kê theo offset và limit 1–100. Kiểm URI và thử nguồn. Tạo, sửa, bật/tắt, xóa kết nối. Kiểm tên trùng, ID và pattern phạm vi schema hoặc bảng. Mỗi danh sách tối đa 100 pattern, mỗi pattern tối đa 255 ký tự. Phản hồi kết nối trả thông tin tóm tắt. [Kết nối](../../../services/text2sql/text2sql_service/modules/database_connection/services/connection_service.py) · [Phạm vi](../../../services/text2sql/text2sql_service/modules/database_connection/services/metadata_scope.py) | `/api/v1/database-connections…` | không có UI |
| 08-NV-02 | Đồng bộ và đọc metadata | Vận hành | Đồng bộ kết nối đang hoạt động và áp dụng bộ lọc schema, bảng. Lưu schema, bảng và cột để đọc theo ID. Nguồn không sẵn sàng, kết nối bị tắt và ID thiếu có lỗi riêng. [Metadata](../../../services/text2sql/text2sql_service/modules/database_connection/services/metadata_service.py) | `POST /api/v1/database-connections/{connection_id}/sync`, ba API đọc metadata | không có UI |
| 08-NV-03 | Duy trì từ điển dữ liệu | Vận hành | Đọc và lưu mô tả, vai trò cột, đồng nghĩa, phép tổng hợp và mức thời gian. Kiểm cột thuộc bảng, ID lặp, trường bắt buộc và tổ hợp vai trò. Autofill dùng SSE, cho chọn phạm vi, chặn job trùng và trả lỗi khi mô hình không sẵn sàng. Có tóm tắt và thống kê theo kết nối. [Từ điển](../../../services/text2sql/text2sql_service/modules/data_dictionary/services/dictionary_service.py) · [Autofill](../../../services/text2sql/text2sql_service/modules/data_dictionary/services/autofill_service.py) | `/api/v1/tables/{table_id}/dictionary…`, summary và stats | không có UI |
| 08-NV-04 | Mô hình hóa tầng, miền và lineage | Vận hành | Tên 1–255 ký tự, màu dạng `#RRGGBB`. Sắp xếp gửi đủ mỗi tầng một lần. Gán tầng cho bảng, khai báo miền với bảng hợp lệ. Lưu bố cục canvas dưới dạng JSON tối đa 1 MiB. Cạnh lineage thuộc kết nối, loại `flow` hoặc `relation`, nhãn tối đa 32 ký tự. Tên trùng và ID sai trả lỗi. [Mô hình](../../../services/text2sql/text2sql_service/modules/business_model/services/business_model_service.py) | `/api/v1/business-model/…` | không có UI |
| 08-NV-05 | Khai báo metric | Vận hành | Quản lý tên, biểu thức, bảng, nhãn, định dạng và miền. Tên 1–255 ký tự, biểu thức 1–10.000, tối đa 50 miền. Kiểm bảng, miền, tên trùng và ID. Metric hoạt động được dùng khi truy hồi và liên kết luật. [Metric](../../../services/text2sql/text2sql_service/modules/metric_management/services/metric_service.py) · [Schema](../../../services/text2sql/text2sql_service/modules/metric_management/schemas/schema_metric.py) | `/api/v1/metrics…` | không có UI |
| 08-NV-06 | Quản lý thuật ngữ | Vận hành | Tạo thuật ngữ, cập nhật bản nháp, duyệt hoặc thu hồi, đọc phiên bản, khám phá và xóa. Service kiểm kết nối, tên, liên kết và trạng thái phiên bản trước khi thay đổi. [Thuật ngữ](../../../services/text2sql/text2sql_service/modules/glossary_management/services/glossary_service.py) | `/api/v1/glossary…` | không có UI |
| 08-NV-07 | Quản lý luật chuyên gia | Vận hành | Tạo, khám phá, đọc bản sửa đổi, sửa nháp, duyệt, thu hồi và xóa. Chỉ duyệt bản nháp hiện hành. Xác thực bảng, cột điều kiện, glossary và metric cùng phạm vi. Từ chối liên kết trùng, metric đã tắt và thu hồi khi chưa có bản duyệt. [Luật](../../../services/text2sql/text2sql_service/modules/expert_rule_management/services/expert_rule_service.py) | `/api/v1/expert-rules…` | không có UI |
| 08-NV-08 | Đồng bộ chỉ mục và tìm metric | Vận hành, worker | Chỉ mục có năm topic `table`, `column`, `metric`, `glossary`, `expert_rule`. Sync trực tiếp trả số mục cập nhật, giữ nguyên và xóa. Job thủ công trả 202. Thay đổi dữ liệu và lịch định kỳ cũng lên lịch job. Worker đánh dấu `succeeded` khi xong. Khi lỗi, hết lượt thì chuyển `failed`. Nếu còn lượt và đã có job cùng phạm vi đang chờ, chuyển `superseded`. Các lỗi còn lại được lên lịch lại. API xem tối đa 200 job, mặc định 50. Retrieve nhận câu hỏi tối đa 2.000 ký tự và `k` 1–10. [Topic](../../../services/text2sql/text2sql_service/modules/text2sql/utils/topics.py) · [Trigger](../../../services/text2sql/text2sql_service/modules/text2sql/services/ingestion_triggers.py) · [Job](../../../services/text2sql/text2sql_service/modules/text2sql/repositories/ingestion_job_repository.py) · [Worker](../../../services/text2sql/text2sql_service/worker.py) | `/api/v1/text2sql/ingestion/…`, `POST /api/v1/text2sql/retrieve` | không có UI |
| 08-NV-09 | Hỏi dữ liệu và làm rõ | Copilot, Core | Nhận `connection_id`, câu hỏi 1–2.000 ký tự, tối đa 50 lượt lịch sử. Claim có chữ ký xác định chủ và phạm vi khi có. Xử lý câu hỏi, truy hồi tri thức, chạy SELECT chỉ đọc trên bảng được phép, giới hạn truy vấn và che dữ liệu cá nhân. Có thể trả `needs_clarification` với `resume_id` và hạn. Checkpoint gắn người gọi và kết nối. SSE gửi `tool_started` khi agent bắt đầu một công cụ (`get_metric`, `get_table`, `get_expert_rule`, `get_column_values`, `query_metric`, `run_sql`, `make_chart`; `ask_user` không báo), `tool` khi công cụ xong, `clarification` khi cần hỏi lại, rồi `done` hoặc `error`, và dòng `: keep-alive` mỗi 10 giây khi im. Agent chạy tối đa 12 bước mỗi câu hỏi, truy vấn quá 15 giây bị hủy, kết quả đọc tối đa 200 hàng và đưa cho mô hình 50 hàng, mỗi lượt lịch sử đưa vào prompt chỉ lấy 6 lượt gần nhất, câu trả lời cũ cắt 500 ký tự. Lỗi: 400 `text2sql_invalid_request`, 401 `unauthorized` hoặc `text2sql_claim_rejected` (claim sai chữ ký hoặc hết hạn), 404 `text2sql_connection_not_found` hoặc `text2sql_clarification_not_found`, 503 `text2sql_index_unavailable`, `text2sql_agent_unavailable` hoặc `text2sql_query_failed`. Phía Copilot, công cụ `query_data` chỉ chạy khi cấu hình `text2sql_connection_id`, ký claim 5 phút theo hộ và mức chi tiết (`daily` thì không thấy số theo giờ), đặt giới hạn 120 giây cho luồng, và biến các `tool_started` thành bước tiến trình cho người dùng. Lỗi mạng hoặc status khác 200 làm công cụ trả lỗi và Wappi trả lời không có nó. [Schema](../../../services/text2sql/text2sql_service/modules/text2sql/schemas/schema_text2sql.py) · [Claim](../../../services/text2sql/text2sql_service/modules/text2sql/services/claim_scope.py) · [Chat](../../../services/text2sql/text2sql_service/modules/text2sql/services/chat_service.py) · [Stream](../../../services/text2sql/text2sql_service/modules/text2sql/services/chat_stream.py) · [SQL guard](../../../services/text2sql/text2sql_service/modules/text2sql/services/sql_guard.py) | `POST /api/v1/text2sql/chat`, `POST /api/v1/text2sql/chat/stream` | 07-MH-01 gián tiếp, theo dõi tùy chỉnh phía Core |
| 08-NV-10 | Đề xuất và kiểm biểu đồ | Text2SQL, vận hành | Trả danh mục được bật. Kiểm loại biểu đồ, field và hàng tương thích. API nhận tối đa 100 field, 1.000 hàng và cờ hàng đầy đủ. Trả spec chuẩn hóa, cảnh báo, loại tương thích hoặc lỗi. Agent có thể đưa biểu đồ hoặc bảng vào kết quả chat. [Chart API](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chart.py) · [Bộ kiểm](../../../services/text2sql/text2sql_service/charts/validate.py) · [Schema](../../../services/text2sql/text2sql_service/modules/text2sql/schemas/schema_text2sql.py) | `GET /api/v1/text2sql/chart-types`, `POST /api/v1/text2sql/charts/validate`, chat | Biểu đồ hoặc bảng gián tiếp ở 07-MH-01 |
| 08-NV-11 | Đồng bộ bản sao phân tích và kiểm dịch vụ | Vận hành, worker | Worker kéo dữ liệu phân tích từ Core với khóa export riêng. Text2SQL dùng bản sao cho truy vấn và có health kiểm DB. [Đồng bộ](../../../services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py) · [Core export](../../../services/core/app/modules/tools/routes/export.py) · [Health](../../../services/text2sql/text2sql_service/main.py) | `GET /api/v1/health`, worker gọi Core export | không có UI |

## API

64 endpoint FastAPI theo decorator. Có 63 endpoint dùng `X-Service-Key` và một healthcheck. Service từ chối chạy khi thiếu khóa, trừ khi bật `ALLOW_INSECURE_DEV`. Lỗi kiểm tra dữ liệu trả 422 `validation_error`, lỗi hệ thống ngoài dự kiến trả 500 `internal_error`, thiếu hoặc sai khóa trả 401 `unauthorized`, cơ sở dữ liệu hoặc khóa chưa cấu hình trả 503 `service_unavailable` hoặc `database_unavailable`. Các lỗi này đã khai báo trong OpenAPI của mọi router. Ingestion và retrieve khai báo thêm 404 `text2sql_connection_not_found` và 503 `text2sql_index_unavailable`. [Gắn router](../../../services/text2sql/text2sql_service/main.py) · [Kiểm khóa](../../../services/text2sql/text2sql_service/dependencies.py)

### Vận hành

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/health` | [`health`](../../../services/text2sql/text2sql_service/main.py#L60) | Công khai tại service | không có UI, healthcheck |

### Mô hình nghiệp vụ

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/business-model/layers` | [`list_layers`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L32) | `X-Service-Key` | không có UI |
| `POST /api/v1/business-model/layers` | [`create_layer`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L37) | `X-Service-Key` | không có UI |
| `PUT /api/v1/business-model/layers/order` | [`reorder_layers`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L44) | `X-Service-Key` | không có UI |
| `PUT /api/v1/business-model/layers/{layer_id}` | [`update_layer`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L53) | `X-Service-Key` | không có UI |
| `DELETE /api/v1/business-model/layers/{layer_id}` | [`delete_layer`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L60) | `X-Service-Key` | không có UI |
| `GET /api/v1/business-model/domains` | [`list_domains`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L67) | `X-Service-Key` | không có UI |
| `POST /api/v1/business-model/domains` | [`create_domain`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L72) | `X-Service-Key` | không có UI |
| `PUT /api/v1/business-model/domains/{domain_id}` | [`update_domain`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L79) | `X-Service-Key` | không có UI |
| `DELETE /api/v1/business-model/domains/{domain_id}` | [`delete_domain`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L86) | `X-Service-Key` | không có UI |
| `PUT /api/v1/business-model/tables/{table_id}/layer` | [`assign_layer`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L93) | `X-Service-Key` | không có UI |
| `GET /api/v1/business-model/connections/{connection_id}` | [`get_business_model`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L100) | `X-Service-Key` | không có UI |
| `PUT /api/v1/business-model/connections/{connection_id}/canvases/{view}` | [`save_canvas`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L105) | `X-Service-Key` | không có UI |
| `PUT /api/v1/business-model/connections/{connection_id}/lineage-edges` | [`save_edge`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L114) | `X-Service-Key` | không có UI |
| `DELETE /api/v1/business-model/connections/{connection_id}/lineage-edges/{edge_id}` | [`delete_edge`](../../../services/text2sql/text2sql_service/modules/business_model/routes/router_business_model.py#L121) | `X-Service-Key` | không có UI |

### Từ điển dữ liệu

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/tables/{table_id}/dictionary` | [`get_table_dictionary`](../../../services/text2sql/text2sql_service/modules/data_dictionary/routes/router_data_dictionary.py#L41) | `X-Service-Key` | không có UI |
| `PUT /api/v1/tables/{table_id}/dictionary` | [`save_table_dictionary`](../../../services/text2sql/text2sql_service/modules/data_dictionary/routes/router_data_dictionary.py#L48) | `X-Service-Key` | không có UI |
| `PUT /api/v1/tables/{table_id}/dictionary/columns` | [`save_column_dictionaries`](../../../services/text2sql/text2sql_service/modules/data_dictionary/routes/router_data_dictionary.py#L61) | `X-Service-Key` | không có UI |
| `POST /api/v1/tables/{table_id}/dictionary/autofill` | [`autofill_table_dictionary`](../../../services/text2sql/text2sql_service/modules/data_dictionary/routes/router_data_dictionary.py#L75) | `X-Service-Key` | không có UI |
| `GET /api/v1/database-connections/{connection_id}/dictionary-summary` | [`get_dictionary_summary`](../../../services/text2sql/text2sql_service/modules/data_dictionary/routes/router_data_dictionary.py#L123) | `X-Service-Key` | không có UI |
| `GET /api/v1/database-connections/{connection_id}/dictionary-stats` | [`get_dictionary_stats`](../../../services/text2sql/text2sql_service/modules/data_dictionary/routes/router_data_dictionary.py#L132) | `X-Service-Key` | không có UI |

### Kết nối cơ sở dữ liệu

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/database-connections` | [`list_connections`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_connection.py#L32) | `X-Service-Key` | không có UI |
| `GET /api/v1/database-connections/dialects` | [`list_dialects`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_connection.py#L44) | `X-Service-Key` | không có UI |
| `POST /api/v1/database-connections/test` | [`test_connection`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_connection.py#L49) | `X-Service-Key` | không có UI |
| `POST /api/v1/database-connections` | [`create_connection`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_connection.py#L57) | `X-Service-Key` | không có UI |
| `GET /api/v1/database-connections/{connection_id}` | [`get_connection`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_connection.py#L76) | `X-Service-Key` | không có UI |
| `PATCH /api/v1/database-connections/{connection_id}` | [`update_connection`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_connection.py#L81) | `X-Service-Key` | không có UI |
| `DELETE /api/v1/database-connections/{connection_id}` | [`delete_connection`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_connection.py#L93) | `X-Service-Key` | không có UI |

### Metadata nguồn

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `POST /api/v1/database-connections/{connection_id}/sync` | [`sync_connection`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_metadata.py#L24) | `X-Service-Key` | không có UI |
| `GET /api/v1/database-connections/{connection_id}/schemas` | [`list_schemas`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_metadata.py#L36) | `X-Service-Key` | không có UI |
| `GET /api/v1/schemas/{schema_id}/tables` | [`list_tables`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_metadata.py#L41) | `X-Service-Key` | không có UI |
| `GET /api/v1/tables/{table_id}/columns` | [`list_columns`](../../../services/text2sql/text2sql_service/modules/database_connection/routes/router_database_metadata.py#L46) | `X-Service-Key` | không có UI |

### Luật chuyên gia

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/expert-rules` | [`list_rules`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L28) | `X-Service-Key` | không có UI |
| `GET /api/v1/expert-rules/options` | [`rule_options`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L33) | `X-Service-Key` | không có UI |
| `GET /api/v1/expert-rules/discovery` | [`discover_rules`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L38) | `X-Service-Key` | không có UI |
| `POST /api/v1/expert-rules` | [`create_rule`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L43) | `X-Service-Key` | không có UI |
| `GET /api/v1/expert-rules/{rule_id}` | [`get_rule`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L50) | `X-Service-Key` | không có UI |
| `GET /api/v1/expert-rules/{rule_id}/revisions` | [`list_revisions`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L55) | `X-Service-Key` | không có UI |
| `PUT /api/v1/expert-rules/{rule_id}/draft` | [`update_rule`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L60) | `X-Service-Key` | không có UI |
| `POST /api/v1/expert-rules/{rule_id}/approve` | [`approve_rule`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L67) | `X-Service-Key` | không có UI |
| `POST /api/v1/expert-rules/{rule_id}/revoke` | [`revoke_rule`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L74) | `X-Service-Key` | không có UI |
| `DELETE /api/v1/expert-rules/{rule_id}` | [`delete_rule`](../../../services/text2sql/text2sql_service/modules/expert_rule_management/routes/router_expert_rule.py#L81) | `X-Service-Key` | không có UI |

### Thuật ngữ

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/glossary` | [`list_terms`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L27) | `X-Service-Key` | không có UI |
| `GET /api/v1/glossary/discovery` | [`discover_terms`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L32) | `X-Service-Key` | không có UI |
| `POST /api/v1/glossary` | [`create_term`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L37) | `X-Service-Key` | không có UI |
| `GET /api/v1/glossary/{term_id}` | [`get_term`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L44) | `X-Service-Key` | không có UI |
| `GET /api/v1/glossary/{term_id}/revisions` | [`list_revisions`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L49) | `X-Service-Key` | không có UI |
| `PUT /api/v1/glossary/{term_id}/draft` | [`update_term`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L54) | `X-Service-Key` | không có UI |
| `POST /api/v1/glossary/{term_id}/approve` | [`approve_term`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L61) | `X-Service-Key` | không có UI |
| `POST /api/v1/glossary/{term_id}/revoke` | [`revoke_term`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L68) | `X-Service-Key` | không có UI |
| `DELETE /api/v1/glossary/{term_id}` | [`delete_term`](../../../services/text2sql/text2sql_service/modules/glossary_management/routes/router_glossary.py#L75) | `X-Service-Key` | không có UI |

### Metric

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/metrics` | [`list_metrics`](../../../services/text2sql/text2sql_service/modules/metric_management/routes/router_metric.py#L19) | `X-Service-Key` | không có UI |
| `POST /api/v1/metrics` | [`create_metric`](../../../services/text2sql/text2sql_service/modules/metric_management/routes/router_metric.py#L24) | `X-Service-Key` | không có UI |
| `GET /api/v1/metrics/{metric_id}` | [`get_metric`](../../../services/text2sql/text2sql_service/modules/metric_management/routes/router_metric.py#L31) | `X-Service-Key` | không có UI |
| `PATCH /api/v1/metrics/{metric_id}` | [`update_metric`](../../../services/text2sql/text2sql_service/modules/metric_management/routes/router_metric.py#L36) | `X-Service-Key` | không có UI |
| `DELETE /api/v1/metrics/{metric_id}` | [`delete_metric`](../../../services/text2sql/text2sql_service/modules/metric_management/routes/router_metric.py#L45) | `X-Service-Key` | không có UI |

### Biểu đồ

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /api/v1/text2sql/chart-types` | [`chart_types`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chart.py#L21) | `X-Service-Key` | không có UI |
| `POST /api/v1/text2sql/charts/validate` | [`validate`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chart.py#L26) | `X-Service-Key` | không có UI |

### Hỏi dữ liệu

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `POST /api/v1/text2sql/chat` | [`chat`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chat.py#L37) | `X-Service-Key` | không có UI trực tiếp, Core kiểm tra và cập nhật theo dõi tùy chỉnh |
| `POST /api/v1/text2sql/chat/stream` | [`chat_stream`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chat.py#L49) | `X-Service-Key` | không có UI trực tiếp, Copilot `query_data` phục vụ 07-MH-01 |

### Đồng bộ chỉ mục và truy hồi

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `POST /api/v1/text2sql/ingestion/sync` | [`sync_index`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L43) | `X-Service-Key` | không có UI |
| `POST /api/v1/text2sql/ingestion/jobs` | [`enqueue_ingestion`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L59) | `X-Service-Key` | không có UI |
| `GET /api/v1/text2sql/ingestion/jobs` | [`list_ingestion_jobs`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L69) | `X-Service-Key` | không có UI |
| `POST /api/v1/text2sql/retrieve` | [`retrieve_metrics`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L80) | `X-Service-Key` | không có UI |

## Màn hình

0 `page.tsx` thuộc Text2SQL trong Next.js. [Danh sách app Next.js](../../../../wattprint-nextjs/apps) · [Route Expo](../../../../wattprint-expo/src/app)

| Bề mặt liên quan | Route và file | Component và hành vi |
|---|---|---|
| 07-MH-01 | [Copilot](../07-tro-ly-copilot/README.md) | [CopilotWidget](../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/widgets.tsx) hiển thị kết quả do Copilot chuyển đổi. Kiểu không vẽ được hiển thị bảng. Giao diện không gọi trực tiếp API catalog hay validate. |
| Theo dõi tùy chỉnh | [Công cụ Core](../../../services/core/app/modules/tools/services/tools.py) | Core gọi JSON để lấy số cho biểu thức theo dõi. Endpoint Text2SQL không có màn riêng. |

## Mobile

| Mã | WattPrint Expo |
|---|---|
| 08-NV-01 đến 08-NV-08, 08-NV-11 | Tác vụ vận hành và API quản trị không có màn Text2SQL trên web hoặc Expo. |
| 08-NV-09, 08-NV-10 | Expo thiếu Copilot, nên thiếu phần hỏi dữ liệu và hiển thị bảng hoặc biểu đồ từ Text2SQL. Chưa thấy client hay mock Text2SQL. [Features Expo](../../../../wattprint-expo/src/features) |

## Điểm lệch

| Quan sát | Nguồn |
|---|---|
| API quản trị, ingestion, retrieve và chart tồn tại nhưng không có màn quản trị tương ứng trong ba repo. | [Routers](../../../services/text2sql/text2sql_service/main.py) · [Next.js](../../../../wattprint-nextjs/apps) · [Expo](../../../../wattprint-expo/src/app) |
| Text2SQL có checkpoint làm rõ. Client Copilot phân tích kết quả luồng Text2SQL nhưng không chuyển `resume_id` vào lượt gọi tiếp theo. | [Chat schema](../../../services/text2sql/text2sql_service/modules/text2sql/schemas/schema_text2sql.py) · [Copilot query_data](../../../services/copilot/copilot_service/services/tools.py) |

[Sơ đồ xử lý câu hỏi dữ liệu](diagrams/hoi-du-lieu.html) · [Sơ đồ hàng đợi ingestion](diagrams/ingestion.html)
