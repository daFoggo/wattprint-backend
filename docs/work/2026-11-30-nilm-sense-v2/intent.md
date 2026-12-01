# NILM kiểu Sense v2 cho hộ mới (Cluster-First, Fleet-Labeled)

Xây dựng pipeline NILM ngoại tuyến lấy cảm hứng từ cách Sense công bố về phát hiện tải lặp lại trên lưới 15 giây của WattPrint: tách nền Always On, dò sự kiện đa thang đo (chịu được cạnh chia qua 2 bin), gom cụm không nhãn thành các "thiết bị ứng viên" ngay trên công suất tổng của hộ mới, rồi mới dùng mô hình fleet huấn luyện gộp trên nhiều hộ REFIT để gán tên ở **cấp cụm** (kèm đặc trưng hành vi lặp: tần suất/ngày, tỷ lệ ban đêm, khoảng cách lặp/burst, độ ổn định công suất).

Khác với v1 (`docs/work/2026-11-30-nilm-fleet/`, vốn chỉ phân loại từng sự kiện đơn bằng 5 đặc trưng trên 4 hộ nguồn nên thất bại trên H7), v2 khai thác toàn bộ 20 hộ REFIT (14 hộ train, 3 hộ validation, 3 hộ test giữ ngoài quá trình fit và calibration v2) và giữ cơ chế từ chối nghiêm ngặt: cụm nào không đủ tin cậy vẫn được phát hiện như thiết bị ứng viên chưa đặt tên để chờ người dùng xác nhận, còn năng lượng giữ ở `Other` thay vì đoán bừa.

Người dùng đã ủy quyền nghiên cứu và triển khai ngoại tuyến ("yep t muốn làm ra bản đúng chuẩn như sense làm, nghiên cứu đi nhé"). Không ghi DB, không đăng ký model vào production trong đợt này.
