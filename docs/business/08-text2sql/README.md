# 08. Text2SQL

Text2SQL trả lời câu hỏi dữ liệu bằng truy vấn chỉ đọc. Dịch vụ cũng cung cấp API quản trị ngữ nghĩa cho người vận hành. Copilot hỏi dữ liệu của hộ qua SSE. Core gọi API JSON khi tạo watch tùy chỉnh. Worker đồng bộ bản sao phân tích và chỉ mục Qdrant. Gateway không mở route nào cho Text2SQL. Compose chỉ mở cổng quản trị trên loopback. [Ứng dụng](../../../services/text2sql/text2sql_service/main.py) · [Copilot client](../../../services/copilot/copilot_service/services/tools.py) · [Core client](../../../services/core/app/modules/tools/services/tools.py) · [Worker](../../../services/text2sql/text2sql_service/worker.py) · [Compose](../../../docker-compose.yml) · [Gateway](../../../envoy/envoy.yaml)

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc, trạng thái và lỗi | API | Màn |
|---|---|---|---|---|---|
| 08-NV-01 | Quản lý kết nối PostgreSQL | Vận hành | Chỉ nhận URI `postgresql+psycopg` có host và tên database. Service thử kết nối trong 5 giây trước khi lưu. URI được mã hóa khi lưu. Chi tiết ở [mục kết nối PostgreSQL](#ket-noi). | `/api/v1/database-connections…` | không có UI |
| 08-NV-02 | Đồng bộ và đọc metadata | Vận hành | Đồng bộ lưu schema, bảng và cột theo bộ lọc của kết nối. Đối tượng không còn ở nguồn bị xóa. Kết nối đang tắt trả 409 `database_connection_inactive`. Nguồn không truy cập được trả 503 `source_database_unavailable`. ID không có trả 404. [Metadata](../../../services/text2sql/text2sql_service/modules/database_connection/services/metadata_service.py) | `POST /api/v1/database-connections/{connection_id}/sync`, ba API đọc metadata | không có UI |
| 08-NV-03 | Duy trì từ điển dữ liệu | Vận hành | Từ điển lưu mô tả, vai trò cột, đồng nghĩa, phép tổng hợp và mức thời gian. Mỗi cột có tối đa 20 từ đồng nghĩa, mỗi từ tối đa 100 ký tự. Service kiểm cột thuộc bảng, cột không lặp và vai trò hợp lệ. Dữ liệu sai trả 422 `invalid_data_dictionary`. Có API tóm tắt và thống kê theo kết nối. [Từ điển](../../../services/text2sql/text2sql_service/modules/data_dictionary/services/dictionary_service.py) · [Ràng buộc](../../../services/text2sql/text2sql_service/modules/data_dictionary/services/semantics.py) | `/api/v1/tables/{table_id}/dictionary…`, summary và stats | không có UI |
| 08-NV-04 | Mô hình hóa tầng, miền và lineage | Vận hành | Tên tầng và tên miền dài 1 đến 255 ký tự, không trùng. Cạnh lineage nối hai bảng khác nhau của cùng kết nối. Chi tiết ở [mục tầng, miền và lineage](#mo-hinh). | `/api/v1/business-model/…` | không có UI |
| 08-NV-05 | Khai báo metric | Vận hành | Metric gắn với một bảng đã đồng bộ. Tên dài 1 đến 255 ký tự và không trùng trong bảng. Biểu thức dài 1 đến 10.000 ký tự và không chứa dấu `;`. Mỗi metric thuộc tối đa 50 miền. Lỗi trả 400 `invalid_metric`, 404 `metric_not_found` hoặc 409 `metric_exists`. [Metric](../../../services/text2sql/text2sql_service/modules/metric_management/services/metric_service.py) · [Schema](../../../services/text2sql/text2sql_service/modules/metric_management/schemas/schema_metric.py) | `/api/v1/metrics…` | không có UI |
| 08-NV-06 | Quản lý thuật ngữ | Vận hành | Thuật ngữ có các phiên bản nháp, đã duyệt và đã thu hồi. Tên không trùng trong một kết nối, không phân biệt hoa thường. Định nghĩa dài tối đa 10.000 ký tự. Sửa, duyệt và thu hồi phải gửi `expected_revision`. Số phiên bản cũ trả 409 `glossary_conflict`. Chỉ thu hồi được khi đã có bản duyệt. API khám phá chỉ trả thuật ngữ đang có bản duyệt. [Thuật ngữ](../../../services/text2sql/text2sql_service/modules/glossary_management/services/glossary_service.py) | `/api/v1/glossary…` | không có UI |
| 08-NV-07 | Quản lý luật chuyên gia | Vận hành | Mỗi luật gắn một bảng, có 1 đến 50 điều kiện và ít nhất một thuật ngữ. Chỉ duyệt được bản nháp mới nhất. Thuật ngữ liên kết phải đang có bản duyệt. Metric liên kết phải còn hoạt động và thuộc cùng bảng. Khi thuật ngữ hoặc metric đổi, luật đã duyệt ngừng được dùng cho đến khi duyệt lại. Lỗi trả 400 `expert_rule_invalid`, 404 `expert_rule_not_found` hoặc 409 `expert_rule_conflict`. [Luật](../../../services/text2sql/text2sql_service/modules/expert_rule_management/services/expert_rule_service.py) | `/api/v1/expert-rules…` | không có UI |
| 08-NV-08 | Đồng bộ chỉ mục và tìm metric | Vận hành, worker | Chỉ mục có năm topic `table`, `column`, `metric`, `glossary`, `expert_rule`. Đồng bộ chỉ nhúng lại mục có nội dung thay đổi. Đồng bộ trực tiếp trả số mục cập nhật, giữ nguyên và xóa. API retrieve nhận câu hỏi tối đa 2.000 ký tự và `k` từ 1 đến 10. Qdrant lỗi trả 503 `text2sql_index_unavailable`. [Topic](../../../services/text2sql/text2sql_service/modules/text2sql/utils/topics.py) · [Đồng bộ](../../../services/text2sql/text2sql_service/modules/text2sql/services/ingestion_service.py) | `POST /api/v1/text2sql/ingestion/sync`, `POST /api/v1/text2sql/retrieve` | không có UI |
| 08-NV-09 | Hỏi dữ liệu | Copilot, Core | Request gồm `connection_id`, câu hỏi 1 đến 2.000 ký tự và tối đa 50 lượt lịch sử. Dịch vụ chỉ đưa 6 lượt gần nhất vào prompt và cắt câu trả lời cũ ở 500 ký tự. Claim có chữ ký giới hạn dữ liệu theo hộ và mức chi tiết. Câu hỏi được viết lại, tách ý và truy hồi tri thức trước khi agent truy vấn. API stream gửi tiến trình, từng đoạn trả lời và sự kiện `done` hoặc `error`. Khi không có gì mới, stream gửi `keep-alive` mỗi 10 giây. [Chat](../../../services/text2sql/text2sql_service/modules/text2sql/services/chat_service.py) · [Stream](../../../services/text2sql/text2sql_service/modules/text2sql/services/chat_stream.py) · [Claim](../../../services/text2sql/text2sql_service/modules/text2sql/services/claim_scope.py) · [Schema](../../../services/text2sql/text2sql_service/modules/text2sql/schemas/schema_text2sql.py) | `POST /api/v1/text2sql/chat`, `POST /api/v1/text2sql/chat/stream` | 07-MH-01 gián tiếp |
| 08-NV-10 | Đề xuất và kiểm biểu đồ | Text2SQL, vận hành | Danh mục chỉ gồm loại biểu đồ được bật. API kiểm nhận tối đa 100 field và 1.000 hàng. Kết quả gồm biểu đồ đã chuẩn hóa, cảnh báo và các loại tương thích. Biểu đồ sai trả 400 `text2sql_chart_invalid`. Agent có thể gắn biểu đồ vào kết quả chat. [Chart API](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chart.py) · [Bộ kiểm](../../../services/text2sql/text2sql_service/charts/validate.py) | `GET /api/v1/text2sql/chart-types`, `POST /api/v1/text2sql/charts/validate` | Biểu đồ hoặc bảng gián tiếp ở 07-MH-01 |
| 08-NV-11 | Đồng bộ bản sao phân tích và kiểm dịch vụ | Vận hành, worker | Worker kéo dữ liệu từ Core bằng khóa export riêng, mặc định 300 giây một lần. Truy vấn của agent chạy trên bản sao này. Chi tiết ở [mục đồng bộ bản sao phân tích](#ban-sao). | `GET /api/v1/health`, worker gọi Core export | không có UI |
| 08-NV-12 | Hỏi lại và tiếp tục | Copilot, Core | Agent dừng và hỏi lại khi câu hỏi thiếu thông tin bắt buộc. Mỗi câu được hỏi lại tối đa 2 lần. Dịch vụ trả `needs_clarification` kèm `resume_id` và hạn 24 giờ. Chỉ cùng người gọi và cùng kết nối mới tiếp tục được. `resume_id` sai hoặc hết hạn trả 404 `text2sql_clarification_not_found`. [Chat](../../../services/text2sql/text2sql_service/modules/text2sql/services/chat_service.py) · [Công cụ agent](../../../services/text2sql/text2sql_service/modules/text2sql/services/agent_tools.py) | `POST /api/v1/text2sql/chat`, `POST /api/v1/text2sql/chat/stream` | không có UI |
| 08-NV-13 | Giới hạn truy vấn và che dữ liệu cá nhân | Text2SQL | Agent chỉ chạy một câu `SELECT` mỗi lần, trong transaction chỉ đọc. Bộ chặn từ chối bảng ngoài kết nối và hàm hệ thống. Chi tiết ở [mục giới hạn truy vấn và che dữ liệu](#gioi-han). | `POST /api/v1/text2sql/chat`, `POST /api/v1/text2sql/chat/stream` | không có UI |
| 08-NV-14 | Khởi tạo kết nối bản đọc | Vận hành | Lệnh một lần đặt mật khẩu cho role chỉ đọc `analytics_ro`. Lệnh tạo hoặc cập nhật kết nối `wattprint` trỏ vào schema `copilot_ro`. Sau đó lệnh đồng bộ metadata, xếp job lập chỉ mục và in `TEXT2SQL_CONNECTION_ID`. Compose chạy lệnh này bằng service `analytics-setup`. [Khởi tạo](../../../services/text2sql/text2sql_service/analytics_setup.py) · [Compose](../../../docker-compose.yml) | lệnh `python -m text2sql_service.analytics_setup` | không có UI |
| 08-NV-15 | Xử lý hàng đợi ingestion | Vận hành, worker | Job được tạo thủ công, theo thay đổi dữ liệu hoặc theo lịch. API tạo job trả 202. Chi tiết ở [mục hàng đợi ingestion](#ingestion). | `/api/v1/text2sql/ingestion/jobs` | không có UI |
| 08-NV-16 | Tự động điền từ điển | Vận hành | Mô hình gợi ý mô tả cho một bảng và gửi tiến trình qua SSE. Gợi ý chỉ điền vào trường đang trống. Mỗi bảng tối đa 300 cột. Một bảng chỉ có một lượt chạy cùng lúc, lượt trùng trả 409 `dictionary_autofill_in_progress`. Mô hình không sẵn sàng trả 503 `dictionary_autofill_unavailable`. [Autofill](../../../services/text2sql/text2sql_service/modules/data_dictionary/services/autofill_service.py) | `POST /api/v1/tables/{table_id}/dictionary/autofill` | không có UI |

Copilot gọi Text2SQL bằng công cụ `query_data`. Công cụ cần `TEXT2SQL_CONNECTION_ID`. Copilot ký claim có hạn 5 phút theo hộ và mức chi tiết. Ở mức `daily`, truy vấn không đọc được số theo giờ. Copilot đặt timeout 120 giây cho lời gọi này. Khi Text2SQL lỗi, Wappi trả lời mà không dùng công cụ này.

Core chỉ gọi Text2SQL khi tạo watch tùy chỉnh. Core lưu câu SQL nhận được và tự chạy câu SQL đó ở các lần kiểm sau. [Watch](../../../services/core/app/modules/insight/services/watches.py)

<a id="ket-noi"></a>

### 08-NV-01. Kết nối PostgreSQL

- Phản hồi không trả lại URI.
- Tên kết nối dài 1 đến 255 ký tự và không trùng.
- Phạm vi schema, bảng gồm bốn danh sách pattern.
- Mỗi danh sách tối đa 100 pattern, mỗi pattern tối đa 255 ký tự.
- Liệt kê phân trang với `limit` 1 đến 100.
- Lỗi trả 422 `invalid_database_connection`, 404 `database_connection_not_found`, 409 `database_connection_exists` hoặc 503 `source_database_unavailable`.

[Kết nối](../../../services/text2sql/text2sql_service/modules/database_connection/services/connection_service.py) · [Phạm vi](../../../services/text2sql/text2sql_service/modules/database_connection/services/metadata_scope.py)

<a id="mo-hinh"></a>

### 08-NV-04. Tầng, miền và lineage

- Màu có dạng `#RRGGBB`.
- Khi sắp xếp, request liệt kê mỗi tầng đúng một lần.
- Bố cục canvas là JSON tối đa 1.000.000 byte.
- Cạnh thuộc loại `flow` hoặc `relation`, nhãn tối đa 32 ký tự.
- Quan hệ khai trong từ điển tự hiện thành cạnh.
- Cạnh ẩn loại quan hệ đó khỏi sơ đồ.
- Lỗi trả 422 `business_model_invalid`, 404 `business_model_not_found` hoặc 409 `business_model_conflict`.

[Mô hình](../../../services/text2sql/text2sql_service/modules/business_model/services/business_model_service.py)

<a id="ban-sao"></a>

### 08-NV-11. Đồng bộ bản sao phân tích

- Bảng nhỏ được thay toàn bộ.
- Số đo theo giờ kéo lại 30 ngày gần nhất, số đo theo ngày kéo lại 60 ngày.
- Mỗi ngày worker thay toàn bộ số đo một lần.
- Dữ liệu đã xóa ở Core cũng bị xóa khỏi bản sao.
- Kéo lỗi thì bản sao cũ được giữ nguyên.
- Health của dịch vụ kiểm database.

[Đồng bộ](../../../services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py) · [Core export](../../../services/core/app/modules/tools/routes/export.py) · [Health](../../../services/text2sql/text2sql_service/main.py)

<a id="gioi-han"></a>

### 08-NV-13. Giới hạn truy vấn và che dữ liệu

- Truy vấn quá 15 giây bị hủy.
- Kết quả đọc tối đa 200 hàng và đưa cho mô hình 50 hàng.
- Mỗi câu hỏi có tối đa 12 vòng gọi công cụ.
- Dữ liệu cá nhân trong kết quả được thay bằng nhãn trước khi tới mô hình.
- Người hỏi vẫn thấy giá trị thật.
- Cột đánh dấu `contains_pii` luôn bị che.

[SQL guard](../../../services/text2sql/text2sql_service/modules/text2sql/services/sql_guard.py) · [Chạy truy vấn](../../../services/text2sql/text2sql_service/modules/text2sql/repositories/source_query_repository.py) · [Che dữ liệu](../../../services/text2sql/text2sql_service/modules/text2sql/services/pii_masker.py) · [Cấu hình](../../../services/text2sql/text2sql_service/settings.py)

<a id="ingestion"></a>

### 08-NV-15. Hàng đợi ingestion

- Lịch mặc định là 5 phút cho metric, thuật ngữ, luật và 15 phút cho bảng, cột.
- Mỗi kết nối và topic chỉ có một job đang chờ.
- Job lỗi được thử tối đa 3 lần với thời gian chờ tăng dần.
- Job chạy quá 900 giây bị thu hồi.
- Job đã kết thúc được giữ 7 ngày.
- API liệt kê tối đa 200 job, mặc định 50.

[Trigger](../../../services/text2sql/text2sql_service/modules/text2sql/services/ingestion_triggers.py) · [Hàng đợi](../../../services/text2sql/text2sql_service/modules/text2sql/repositories/ingestion_job_repository.py) · [Worker](../../../services/text2sql/text2sql_service/worker.py)

## API

64 endpoint FastAPI theo decorator. 63 endpoint yêu cầu `X-Service-Key`. Endpoint còn lại là healthcheck. Service từ chối khởi động khi thiếu khóa, trừ khi bật `ALLOW_INSECURE_DEV`.

Lỗi chung của các router:

- 401 `unauthorized` khi khóa thiếu hoặc sai.
- 422 `validation_error` khi request sai dạng.
- 500 `internal_error` khi có lỗi ngoài dự kiến.
- 503 `service_unavailable` hoặc `database_unavailable` khi dịch vụ chưa sẵn sàng.

API chat còn trả các lỗi sau:

- 400 `text2sql_invalid_request` khi kết nối đang tạm dừng.
- 401 `text2sql_claim_rejected` khi claim sai chữ ký hoặc hết hạn.
- 404 `text2sql_connection_not_found` hoặc `text2sql_clarification_not_found`.
- 503 `text2sql_index_unavailable`, `text2sql_agent_unavailable` hoặc `text2sql_query_failed`.

[Gắn router](../../../services/text2sql/text2sql_service/main.py) · [Kiểm khóa](../../../services/text2sql/text2sql_service/dependencies.py)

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
| `POST /api/v1/text2sql/chat` | [`chat`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chat.py#L37) | `X-Service-Key` | không có UI trực tiếp, Core gọi khi tạo watch tùy chỉnh |
| `POST /api/v1/text2sql/chat/stream` | [`chat_stream`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_chat.py#L49) | `X-Service-Key` | không có UI trực tiếp, Copilot `query_data` phục vụ 07-MH-01 |

### Đồng bộ chỉ mục và truy hồi

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `POST /api/v1/text2sql/ingestion/sync` | [`sync_index`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L43) | `X-Service-Key` | không có UI |
| `POST /api/v1/text2sql/ingestion/jobs` | [`enqueue_ingestion`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L59) | `X-Service-Key` | không có UI |
| `GET /api/v1/text2sql/ingestion/jobs` | [`list_ingestion_jobs`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L69) | `X-Service-Key` | không có UI |
| `POST /api/v1/text2sql/retrieve` | [`retrieve_metrics`](../../../services/text2sql/text2sql_service/modules/text2sql/routes/router_ingestion.py#L80) | `X-Service-Key` | không có UI |

## Màn hình

0 `page.tsx` thuộc Text2SQL trong Next.js. [Danh sách app Next.js](../../../../wattprint-nextjs/apps)

| Bề mặt liên quan | Route và file | Component và hành vi |
|---|---|---|
| 07-MH-01 | [Copilot](../07-tro-ly-copilot/README.md) | [CopilotWidget](../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/widgets.tsx) hiển thị biểu đồ do Copilot chuyển đổi. Loại không vẽ được thì hiện bảng. Giao diện không gọi API Text2SQL. |
| Watch tùy chỉnh | [Công cụ Core](../../../services/core/app/modules/tools/services/tools.py) | Core gọi Text2SQL để lấy câu SQL cho điều kiện watch. |

Người vận hành dùng API quản trị trực tiếp, không qua giao diện.

[Sơ đồ xử lý câu hỏi dữ liệu](diagrams/hoi-du-lieu.html) · [Sơ đồ hàng đợi ingestion](diagrams/ingestion.html)
