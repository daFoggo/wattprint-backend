# Thiết kế WattPrint nhận diện và học thiết bị mới

## Hộ mới và thiết bị mới

Từ ngày đầu, WattPrint đo tổng điện và ghi nhật ký các ứng viên tải chưa biết. Tín hiệu tốt nhất để thử tiếp là công suất tác dụng theo pha ở 1 Hz, kèm công suất biểu kiến hoặc Q có đo thật. Nếu công tơ tính được đặc trưng dạng sóng, gửi một bản tóm tắt quanh sự kiện có chứa độ biến thiên P/Q, RMS, đặc trưng hài và cờ chất lượng. Dữ liệu 15 giây dùng được để theo dõi điện năng và làm đầu vào cho mô hình chạy thưa. Kiểm từng cấu hình cảm biến trên cùng bản ghi trước khi chọn cấu hình sản xuất.

Bộ mã hóa dùng chung đọc hai cửa sổ. Cửa sổ vài giây mô tả bước chuyển trạng thái, còn cửa sổ vài phút đến một chương trình ghi nhận trình tự pha tải. Trước khi đặt tên, gom các lần tái diễn thành ứng viên của riêng hộ dựa trên độ gần chữ ký, nhịp tái diễn và bất định. Gắn định danh cục bộ ổn định cho ứng viên, kể cả khi tên chưa biết. Cho phép nhiều pha của cùng thiết bị và nhiều thiết bị cùng loại trong một hộ.

So chữ ký của ứng viên với các mẫu đã xác minh. Chỉ đề xuất tên nếu các lần chạy độc lập ủng hộ cùng một nhãn. Khi các ứng viên trùng đặc trưng, chọn đo bổ sung hoặc để tên chưa xác định. Trường hợp cần xác minh, gợi ý một thao tác bật/tắt có chủ đích hoặc tạm đo bằng smart plug tương thích. Với máy nhiều pha, yêu cầu ghi nhận cả chu kỳ. Mẫu xác nhận cập nhật các mẫu chữ ký của hộ trong cùng mô hình chung. Mô hình phải chứng minh hiệu quả trên những lần chạy tiếp theo sau khi bỏ công tơ phụ. Trong lúc cắm công tơ phụ, dùng số đo trực tiếp và trừ đúng công suất ấy khỏi ngân sách còn lại trước khi gán tải suy luận.

## Giả thuyết kỹ thuật cần kiểm chứng

Dùng điều kiện đồng thời về chữ ký và khả năng giải thích tín hiệu thừa. Khi mô hình đề xuất một thiết bị, kiểm xem lấy đi ước tính của nó có làm tín hiệu còn lại nhất quán hơn quanh các cạnh hoặc các pha lặp lại hay không. Chấm lợi ích so với một tải chưa biết có công suất và thời lượng tương tự. Cho phép nhiều ứng viên đồng thời với điều kiện tổng công suất ước tính nằm trong công suất đo. Một thiết bị chỉ qua khi chữ ký, trình tự trạng thái và ngân sách công suất cùng ủng hộ. Cách này nhắm vào báo nhầm từ máy có cùng công suất. Cần đối chứng bỏ từng điều kiện và so precision tại cùng recall. Đây là giả thuyết WattPrint, chưa xác nhận là phương pháp mới trong nghiên cứu.

## Học từ cộng đồng

Phân biệt xác nhận bằng công tơ phụ, bài kiểm bật/tắt, và tên người dùng tự nhập. Chỉ đưa các mẫu có đồng ý chia sẻ và bằng chứng đo vào tập mẫu huấn luyện ban đầu. Lưu phiên bản bộ mã hóa, loại cảm biến, nhịp mẫu, loại thiết bị, nguồn xác nhận và quyền thu hồi. Tên tự nhập giúp hiển thị trong hộ và tạo gợi ý, tránh dùng nguyên trạng làm nhãn chuẩn. Hạn chế gửi dữ liệu nhận diện thói quen như dòng thời gian chi tiết. Gộp bằng chứng từ nhiều hộ độc lập, giữ nhiều cụm biến thể một lớp, và ngăn một hộ đóng góp quá nhiều mẫu gần giống. Đo mẫu và model mới ở chế độ shadow trước khi phát hành. Duy trì khả năng loại mẫu bị sửa nhãn hoặc thu hồi khỏi danh mục và bản huấn luyện tiếp theo.

Đối với một loại thiết bị mới hoàn toàn, hệ thống có thể phát hiện ứng viên chưa biết từ các lần chạy lặp lại. Tên cần bằng chứng bên ngoài như xác nhận của chủ hộ, loại thiết bị đã biết từ công tơ phụ, hoặc chữ ký cộng đồng đã được xác minh. Kiểm khả năng thêm một loại mà không đổi trọng số và đo lại sau khi huấn luyện định kỳ.

## Điều kiện đánh giá trước pilot

Khóa hộ, thiết bị vật lý, ngày, loại công tơ và lớp chưa từng huấn luyện trước khi mở tập test. Chấm riêng nhận diện hộ mới không nhãn, hỗ trợ xác nhận ở hộ mới và phát hiện lớp chưa biết. Đo precision tại cùng recall, false alerts mỗi hộ mỗi ngày, số lần người dùng phải xác nhận, thời gian đến ứng viên đầu tiên, tỷ lệ loại chưa biết bị gán nhầm tên, sai số kWh và độ phủ. Giữ gate precision 0,75 và recall 0,30 ở các hộ đủ điều kiện cho so sánh với nghiên cứu cũ. Dùng dữ liệu Việt Nam để kiểm điều hòa inverter, bình nóng lạnh và nhiễu tải chồng lấp. Trước khi rollout cần chứng minh ít nhất một lớp hoạt động qua nhiều hộ mới và đo riêng tác dụng của thư viện cộng đồng bằng cách giữ toàn bộ mẫu từ các hộ test ngoài thư viện.
