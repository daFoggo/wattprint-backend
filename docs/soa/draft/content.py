"""Nguồn nội dung cho báo cáo kiến trúc SOA WattPrint."""

REFS = {
    "backend": "WattPrint Backend, mã nguồn và cấu hình tại 5ae67bf. https://github.com/daFoggo/wattprint-backend/tree/5ae67bf",
    "agent": "WattPrint Agent, mã nguồn và Compose tại 6157dd2. https://github.com/daFoggo/wattprint-agent/tree/6157dd2",
    "web": "WattPrint Next.js, mã nguồn và Compose tại a1c91af. https://github.com/daFoggo/wattprint-nextjs/tree/a1c91af",
    "mobile": "WattPrint Expo, mã nguồn và hướng dẫn tại 381ca61. https://github.com/daFoggo/wattprint-expo/tree/381ca61",
    "privacy": "WattPrint, minh chứng quyền riêng tư. docs/evidence/privacy.md, mốc 5ae67bf.",
    "nilm": "WattPrint, bộ dữ liệu và đánh giá NILM. docs/nilm-datasets.md và docs/nilm-eval.md, mốc 5ae67bf.",
    "proposal": "WattPrint, đề xuất SOA của học phần. docs/architecture/README.md tại 5ae67bf. https://github.com/daFoggo/wattprint-backend/blob/5ae67bf/docs/architecture/README.md",
}

ABBR = [
    ("API", "Giao diện lập trình ứng dụng"),
    ("C4", "Mô hình mô tả bối cảnh, container, component và mã"),
    ("CI", "Tích hợp liên tục"),
    ("DLQ", "Hàng đợi chứa thông điệp không xử lý được"),
    ("JWT", "Token có chữ ký dùng để xác thực"),
    ("LLM", "Mô hình ngôn ngữ lớn"),
    ("NILM", "Tách tải thiết bị từ số đo điện tổng"),
    ("OIDC", "OpenID Connect"),
    ("SSE", "Luồng sự kiện từ máy chủ tới client"),
    ("SOA", "Kiến trúc hướng dịch vụ"),
    ("Text2SQL", "Truy vấn dữ liệu từ câu hỏi ngôn ngữ tự nhiên"),
]

SUMMARY = [
    "WattPrint theo dõi điện năng theo thiết bị, giải thích hóa đơn và hỗ trợ hộ gia đình lập kế hoạch tiết kiệm. Bản hiện tại dùng một FastAPI theo mô-đun. Ba tiến trình replay, NILM và insight chạy riêng trên cùng kho nghiệp vụ TimescaleDB. Agent Text2SQL hoạt động độc lập và nhận quyền đọc giới hạn khi Wappi cần truy vấn số liệu.",
    "Báo cáo đối chiếu thiết kế môn học với mã và cấu hình tại ngày 30/11/2026. Nội dung bao gồm ranh giới triển khai, đường đi của dữ liệu, hợp đồng giao tiếp, quyền riêng tư, và mức độ đáp ứng yêu cầu SOA. Phần kiến trúc đề xuất được giữ để giải thích đánh đổi và nêu điều kiện cần trước khi tách thêm.",
]

KEYWORDS = "SOA, FastAPI, TimescaleDB, NILM, Keycloak, Wappi, Text2SQL"

BODY = [
    ("h1", "CHƯƠNG 1. BÀI TOÁN VÀ PHẠM VI"),
    ("h2", "1.1 Bài toán"),
    ("p", "Hộ gia đình có thể xem số điện tổng nhưng khó biết thiết bị nào tạo ra biến động và phải thay đổi hành vi nào để giảm chi phí. WattPrint kết hợp ước tính công suất theo thiết bị, phân tích tiêu thụ, hóa đơn, cảnh báo và trợ lý Wappi. Luồng demo hiện dùng số đo đã ghi từ dataset thay cho nguồn cảm biến đang phát trực tiếp. [@backend] [@nilm]"),
    ("h2", "1.2 Phạm vi đối chiếu"),
    ("p", "Nhóm đối chiếu Compose, entrypoint, router và các worker tại các commit ghi trong tài liệu tham khảo. Năm repo được đọc gồm FastAPI, Next.js, Expo, Agent và video. Repo video dùng Remotion để giải thích sản phẩm và là tư liệu bàn giao. Nó không tham gia xử lý yêu cầu của hệ thống. Các chi tiết deployment trong báo cáo mô tả cấu hình có trong mã, vì mỗi môi trường có thể đặt cổng, địa chỉ hoặc biến môi trường khác nhau."),
    ("table", "Bảng 1. Mốc mã nguồn dùng khi đối chiếu", ["Repo", "Mốc", "Phần dùng trong báo cáo"], [
        ["wattprint-backend", "5ae67bf", "API nghiệp vụ, cơ sở dữ liệu, định danh, replay và các worker."],
        ["wattprint-agent", "6157dd2", "Text2SQL, kho metadata, tìm kiếm ngữ nghĩa và thực thi truy vấn nguồn."],
        ["wattprint-nextjs", "a1c91af", "Trang giới thiệu, dashboard, phiên web và proxy Wappi."],
        ["wattprint-expo", "381ca61", "Ứng dụng mobile, đăng nhập và phần tích hợp API đã có."],
        ["wattprint-video", "38ff603", "Kịch bản và mã dựng video, dùng khi bàn giao."],
    ], [2380, 1400, 5291]),
    ("h2", "1.3 Thiết kế môn học"),
    ("p", "Đề xuất ban đầu chọn Envoy, năm service, cơ sở dữ liệu theo service, RabbitMQ và một saga để minh họa hệ phân tán. Theo đề bài ghi trong báo cáo ban đầu, nhóm ba người cần ít nhất ba service nghiệp vụ có kho riêng và các API REST, một luồng liên service có xử lý lỗi, bộ Postman và số đo ở tối thiểu hai kịch bản lỗi. Chương 5 đối chiếu những yêu cầu này với bản hiện tại. Bằng chứng triển khai được trình bày ở các chương về cấu hình, luồng thực tế và kiểm chứng. [@proposal]"),

    ("h1", "CHƯƠNG 2. KIẾN TRÚC TRIỂN KHAI"),
    ("h2", "2.1 Bối cảnh hệ thống"),
    ("p", "Người dùng truy cập trang giới thiệu và dashboard Next.js hoặc ứng dụng Expo. Keycloak xác thực và phát token. Dashboard dùng proxy phía máy chủ cho các tuyến Wappi như chat và giọng nói. Mobile có luồng đăng nhập và một số feature nối API, đồng thời giữ dữ liệu mô phỏng ở các màn hình chưa hoàn tất tích hợp. Vì vậy phạm vi minh chứng giao diện web và mobile được ghi riêng. [@web] [@mobile]"),
    ("h2", "2.2 Container và kho dữ liệu"),
    ("fig", "as-built-topology", "Hình 1. Các khối chạy và kết nối dữ liệu của WattPrint"),
    ("table", "Bảng 2. Trách nhiệm của từng khối", ["Khối chạy", "Trách nhiệm", "Dữ liệu và ranh giới"], [
        ["api", "Một FastAPI gắn router nghiệp vụ dưới /api/v1. Chạy Alembic trước khi khởi động.", "TimescaleDB của WattPrint. Xác thực bằng Keycloak và kiểm quyền theo nhà."],
        ["replay", "Phát lại số đo từ CSV theo thời gian demo.", "Gọi hàm ingest nội bộ của backend và ghi cùng kho nghiệp vụ."],
        ["nilm", "Đọc số đo tổng và suy ra ước tính tiêu thụ theo thiết bị.", "Đọc model bundle từ volume và ghi ước tính vào TimescaleDB."],
        ["insight", "Chạy định kỳ cho hóa đơn, dự báo, làm mới dữ liệu phân tích và cảnh báo.", "Dùng cùng TimescaleDB. Compose cung cấp SMTP và cấu hình gọi dịch vụ khi cần."],
        ["Keycloak", "Quản lý realm wattprint và phát token cho ứng dụng.", "Có PostgreSQL riêng trong Compose backend."],
        ["Agent Text2SQL", "Giữ catalog, chỉ mục và API hỏi đáp dữ liệu. Có frontend quản trị và worker nạp chỉ mục.", "PostgreSQL metadata và Qdrant riêng. Truy vấn nguồn qua kết nối được cấp quyền đọc."],
    ], [1750, 3350, 3971]),
    ("h2", "2.3 Ranh giới mã nguồn"),
    ("p", "Router, tầng nghiệp vụ và truy cập dữ liệu thuộc các mô-đun trong backend. Giao tiếp qua api.py của mô-đun giúp giới hạn phụ thuộc. Worker có entrypoint riêng vì tải suy luận và các công việc định kỳ có nhịp chạy khác API. Khả năng khởi động hay dừng một worker riêng không thay đổi quyền sở hữu kho nghiệp vụ. Text2SQL có ranh giới khác vì đóng gói riêng và chỉ kết nối với backend qua hợp đồng HTTP và quyền đọc nguồn. [@backend] [@agent]"),

    ("h1", "CHƯƠNG 3. CÁC LUỒNG NGHIỆP VỤ"),
    ("h2", "3.1 Từ số đo tổng tới thống kê thiết bị"),
    ("ol", [
        "replay_refit đọc CSV của nhà demo, ánh xạ mốc thời gian và gọi ingest_readings trong mô-đun ops. Tiến trình lấy khóa trong PostgreSQL để tránh hai replay cùng chạy.",
        "Worker NILM đọc số đo tổng và dùng bundle theo nhà. Lượt xử lý ghi ước tính thiết bị và tiến điểm tiếp tục trong cùng giao dịch. Lỗi ở một nhà giữ lại điểm tiếp tục của nhà đó.",
        "API đọc chuỗi và số liệu tổng hợp phù hợp với từng màn hình. Worker insight chạy các công việc như hóa đơn, dự báo và cảnh báo theo lịch. Màn hình có thể nhận số đo mới trước khi ước tính thiết bị hoặc hóa đơn kịp cập nhật.",
    ]),
    ("p", "Kết quả NILM trong tài liệu đánh giá phải đọc cùng bộ dữ liệu, mẫu chia và nhà tương ứng. Một kết quả trên nhà demo không dự báo được độ chính xác trên nhà mới. [@backend] [@nilm]"),
    ("h2", "3.2 Hỏi đáp số liệu qua Wappi"),
    ("ol", [
        "Dashboard gửi yêu cầu chat đến tuyến proxy của Next.js. FastAPI kiểm tra thành viên của nhà, rồi trả sự kiện SSE cho cuộc trò chuyện.",
        "Backend chọn công cụ theo câu hỏi. Với câu cần truy vấn tự do, Wappi gửi yêu cầu HTTP tới Text2SQL, kèm X-Service-Key nếu đã cấu hình và scope token của lượt truy vấn.",
        "Agent dùng catalog và chỉ mục Qdrant, để mô hình sinh kế hoạch có cấu trúc, rồi biên dịch kế hoạch sang SQL. Repository nguồn đặt timeout, giao dịch chỉ đọc và token phạm vi ở cấp giao dịch.",
        "Kết quả quay về backend để hiển thị số liệu, giải thích hoặc biểu đồ khi có. Hội thoại Wappi thuộc kho nghiệp vụ WattPrint. Agent có lưu trữ hội thoại riêng cho ứng dụng của nó.",
    ]),
    ("p", "Cấu hình cùng một TEXT2SQL_SERVICE_KEY ở backend và agent để bật xác thực khóa dịch vụ. Compose mặc định để khóa rỗng. Agent bỏ qua kiểm tra X-Service-Key nếu chính nó chưa được cấu hình khóa. Phạm vi dữ liệu còn phụ thuộc vào role của kết nối nguồn và migration của backend. [@agent] [@backend] [@privacy]"),
    ("h2", "3.3 Lập và theo dõi kế hoạch tiết kiệm"),
    ("p", "Wappi có thể gợi ý kế hoạch dựa trên số liệu và lời khuyên. Người dùng tạo, xem và dừng kế hoạch qua nhóm tuyến /insights/plans. Logic và thao tác ghi kế hoạch thuộc mô-đun insight. Các yêu cầu xử lý ở cùng backend và kho nghiệp vụ. Một saga phân tán chỉ có ý nghĩa khi giao dịch sau này thực sự đi qua nhiều kho có quyền sở hữu độc lập. [@backend]"),

    ("h1", "CHƯƠNG 4. HỢP ĐỒNG VÀ VẬN HÀNH"),
    ("h2", "4.1 Hợp đồng giao tiếp"),
    ("table", "Bảng 3. Các điểm vào tiêu biểu", ["Bên cung cấp", "Điểm vào trong mã", "Mục đích"], [
        ["FastAPI nghiệp vụ", "GET /api/v1/energy/overview", "Số đo hiện tại và điện năng hôm nay của nhà đang chọn."],
        ["FastAPI nghiệp vụ", "GET /api/v1/energy/devices", "Thống kê theo thiết bị dựa trên dữ liệu ước tính."],
        ["FastAPI nghiệp vụ", "POST /api/v1/insights/plans", "Tạo kế hoạch tiết kiệm cho kỳ hóa đơn hiện tại."],
        ["FastAPI nghiệp vụ", "POST /api/v1/copilot/chat", "Trò chuyện Wappi qua SSE."],
        ["Agent Text2SQL", "POST /api/v1/text2sql/chat", "Hỏi đáp số liệu. Backend WattPrint là bên gọi trong luồng Wappi."],
    ], [2080, 3630, 3361]),
    ("p", "Xem OpenAPI của mỗi FastAPI tại môi trường đang chạy để lấy schema, tham số, phản hồi lỗi và phiên bản cụ thể. Các worker hiện có entrypoint xử lý nền, nên hợp đồng của chúng nằm ở lời gọi mô-đun, thao tác lưu trữ và trách nhiệm vận hành. [@backend] [@agent]"),
    ("h2", "4.2 Quyền riêng tư và giới hạn truy cập"),
    ("p", "Backend API dùng danh tính Keycloak và quyền thành viên của nhà. Truy vấn nguồn của Text2SQL dùng role giới hạn cùng scope token để xác định dữ liệu được phép đọc. Tầng repository đặt token trong giao dịch và sử dụng kết nối nguồn chỉ đọc. Backend có các quy tắc về độ chi tiết và xóa hội thoại. Trong Compose, CONSENT_ENFORCED và RETENTION_TIERS mặc định đều là false. Đặt CONSENT_ENFORCED=true để chặn lời gọi cần đồng ý và RETENTION_TIERS=true để bật tác vụ dọn theo tầng cho bảng thường. Tài liệu minh chứng ghi nhận hai cờ đã bật ở môi trường được kiểm và nêu các phần còn mở. [@privacy] [@agent]"),
    ("h2", "4.3 Khôi phục và kiểm tra"),
    ("ul", [
        "Replay dùng khóa PostgreSQL và hàm ingest dùng chung. Đánh giá khi dừng và chạy lại cần quan sát số dòng mới, số trùng và khoảng thời gian thiếu.",
        "NILM giữ tiến độ theo nhà. Đánh giá khi dừng worker cần kiểm điểm tiếp tục, dữ liệu nguồn và kết quả của lượt tiếp theo.",
        "Text2SQL giới hạn thời gian và số dòng đọc ở thực thi nguồn. Diễn tập lỗi phụ thuộc cần kiểm riêng luồng Wappi có truy vấn tự do và nhóm API năng lượng.",
        "CI backend chạy Ruff và kiểm ranh giới mô-đun. Bộ kiểm thử tích hợp cần môi trường phù hợp. Nhóm web và Expo có quy trình kiểm tra trong repo riêng.",
    ]),
    ("p", "Bản đối chiếu này không công bố số đo độ trễ, tải tối đa hoặc kết quả diễn tập lỗi trên hệ thống chạy. Lịch xử lý và tình trạng phục vụ tại một môi trường cần xác minh bằng log, metrics hoặc kịch bản chạy tại môi trường đó. [@backend] [@web] [@mobile]"),

    ("h1", "CHƯƠNG 5. ĐỐI CHIẾU ĐỀ XUẤT SOA"),
    ("h2", "5.1 Mức triển khai theo từng hạng mục"),
    ("table", "Bảng 4. Từ đề xuất học phần tới bản hiện tại", ["Đề xuất học phần", "Bản hiện tại", "Mức bằng chứng"], [
        ["Envoy và năm API nghiệp vụ", "Một FastAPI nghiệp vụ. Agent Text2SQL có API riêng. Keycloak cung cấp danh tính.", "Compose và entrypoint."],
        ["Cơ sở dữ liệu riêng cho core, nilm, insight, copilot", "Một TimescaleDB nghiệp vụ. PostgreSQL riêng cho Keycloak và PostgreSQL metadata riêng của agent.", "Compose và cấu hình kết nối."],
        ["RabbitMQ, outbox, inbox và DLQ", "Replay và các worker backend phối hợp qua kho nghiệp vụ. Agent có worker nạp chỉ mục riêng.", "Một đề xuất học phần, không có cấu hình stack hiện tại tương ứng."],
        ["Saga tiết kiệm giữa Copilot và insight", "Kế hoạch do mô-đun insight thực hiện trong cùng backend.", "Router kế hoạch và tầng nghiệp vụ."],
        ["Timeout, retry, circuit breaker và bulkhead dùng chung", "Cần xét từng ranh giới đang có. Ví dụ executor Text2SQL đặt timeout truy vấn nguồn.", "Mã nguồn tại từng ranh giới. Chưa có số đo chịu lỗi trước và sau."],
    ], [2520, 3551, 3000]),
    ("p", "Bản hiện tại có hợp đồng REST và tích hợp liên thành phần, tiêu biểu là Wappi gọi Text2SQL. Cấu hình hiện tại chưa đáp ứng tiêu chí ba service nghiệp vụ có kho riêng. Báo cáo không lấy kiểm tra tĩnh thay cho bộ Postman hoặc số đo trước và sau khi chạy hai kịch bản lỗi của học phần. [@proposal]"),
    ("h2", "5.2 Khi nào xem xét tách thêm"),
    ("p", "Bắt đầu từ sự cố hoặc số đo có thể tái lập. Nếu tải NILM làm chậm việc phục vụ, đo thời gian xử lý, backlog theo nhà và ảnh hưởng tới truy vấn TimescaleDB trước khi đổi kho dữ liệu. Nếu gọi LLM hoặc Text2SQL mất nhiều thời gian, ưu tiên kiểm đường gọi và cách biểu diễn lỗi. Với một mô-đun thực sự cần đội vận hành, chu kỳ phát hành và kho dữ liệu riêng, thiết kế hợp đồng phiên bản và đường chuyển dữ liệu trước khi đặt broker hay gateway."),
    ("p", "Một thiết kế SOA có thể giữ ranh giới API và triển khai độc lập ở nơi có nhu cầu rõ. Trong WattPrint hiện tại, Text2SQL là ví dụ có hợp đồng và kho metadata riêng. Ranh giới giữa các worker trong backend cho phép tách tải xử lý trong khi giữ đường đọc và ghi dùng chung."),
]
