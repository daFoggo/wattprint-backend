# Kết quả thử nghiệm

ECO có sáu hộ. Mỗi lượt giữ một hộ ngoài huấn luyện, dùng ngày đầu hộ đó để thử xác nhận ngưỡng, rồi chấm bốn ngày sau. Mọi biến thể dùng cùng các bin. Nhãn làm lạnh cộng công tơ tủ lạnh và tủ đông khi có cả hai. Bổ sung P theo pha và VA theo pha cùng lúc nên kết quả không tách được đóng góp của từng tín hiệu. ECO đã được xem ở nghiên cứu trước, vì vậy đây là probe phát triển.

| Hộ | Độ phủ | F1 điện năng P tổng | F1 điện năng thêm pha | Precision thêm pha | Recall thêm pha |
|---|---:|---:|---:|---:|---:|
| H1 | 100,0% | 0,559 | 0,368 | 0,581 | 0,307 |
| H2 | 99,7% | 0,590 | 0,665 | 0,880 | 0,753 |
| H3 | 91,1% | 0,527 | 0,560 | 0,531 | 0,957 |
| H4 | 99,0% | 0,248 | 0,147 | 1,000 | 0,293 |
| H5 | 100,0% | 0,480 | 0,463 | 0,443 | 0,950 |
| H6 | 100,0% | 0,517 | 0,358 | 0,289 | 0,568 |

Các hàng dùng ngưỡng cố định 0,5. H4 không có trạng thái tắt trong các bin được chấm, nên precision ở đó không phản ánh khả năng loại báo nhầm. Sau khi dùng ngày đầu để chọn ngưỡng, cấu hình thêm pha chỉ xác nhận được H2. Ở H2, precision 0,881, recall 0,896, Energy F1 0,731. Nhánh P tổng chấp nhận H2 và H6 ngày đầu, nhưng precision của H6 chỉ 0,640 ở các ngày sau. Kết quả ủng hộ thử mẫu chữ ký cục bộ và xác nhận trên nhiều ngày, đồng thời giữ cơ chế từ chối. Dữ liệu chưa chứng minh thêm kênh là mặc định tốt hơn.

Số liệu đầy đủ trong [results.json](results.json). Probe đi qua review đọc độc lập, kiểm hộ và ngày, mặt nạ chung, ý nghĩa đơn vị và giới hạn diễn giải. CLI đối chiếu manifest tải với manifest ECO đã khóa. Bộ test cô lập cũng kiểm rằng thay đổi bốn ngày sau không ảnh hưởng ngưỡng và chuỗi không có trạng thái tắt bị từ chối.

Tham khảo. [ECO](https://vs.inf.ethz.ch/publ/papers/beckel-2015-dissertation.pdf), [học từ vài phiên xác nhận](https://doi.org/10.1016/j.apenergy.2025.125943), [FM4NILM](https://arxiv.org/abs/2609.23146).
