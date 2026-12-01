# Ba bài trả phí: đối chiếu tính mới

Ngày 2026-12-02. Castangia và E&B đọc toàn văn (PDF trong thư mục này, bản text cạnh bên). Pusceddu chỉ có highlights, abstract, introduction.

| Bài | Bài toán, dữ liệu | Nhãn tại hộ đích | Kết quả chính |
|---|---|---|---|
| Castangia 2024, IEEE TII 20(4) 5440–5448 (bản accepted, IRIS PoliTo) | CNN seq2seq phát hiện bật/tắt cho tủ lạnh, rửa bát, giặt. Huấn luyện bằng nhãn người gắn trên tổng 1 s của hộ Ý (100 hộ, dữ liệu riêng). Chỉ P | Người dùng xác nhận lượt đầu (phải sạch, không chồng tải); có vòng gắn nhãn lại khi sai | UK-DALE H1, H2, 1 tuần: F1 tủ lạnh 0,86/0,98, rửa bát 0,85/0,90, giặt 0,93/0,94. Baseline chép từ bài khác |
| Pusceddu 2025, Applied Energy | CNN huấn luyện trên dữ liệu giả lập LPG, fine-tune bằng vài lượt người dùng đánh dấu; giặt và rửa bát; tổng 1 phút P | Có: khoảng bật do người dùng đánh dấu, 1 vài ngày | Chưa đọc số; thử trên SYND, UK-DALE, GREEND |
| Moghadam & Fekr 2026, E&B 364 117632 (EdgeTCNformer) | TCN + transformer có giám sát, chỉ P, chạy Raspberry Pi; REDD, UK-DALE, REFIT, ENERTALK | Không (zero-shot), nhưng tập máy cố định | ENERTALK LOHO MAE 13,0 W, F1 0,89; chéo bộ dữ liệu F1 0,56–0,69. Code: github.com/Pourya-Moghadam74/EdgeTCNformer |

## So với 5 tuyên bố của WattPrint

| Tuyên bố | Castangia | Pusceddu | E&B |
|---|---|---|---|
| (a) Đường học theo ngày trên nhiều hộ chưa thấy | Không (2 hộ, 1 tuần) | Không rõ; trục là "số lượt gắn nhãn" | Không (một điểm zero-shot) |
| (b) Không nhãn, so 1 Hz P+Q với 15 s P cùng phương pháp | Không (chỉ P) | Không (1 phút P) | Không (chỉ P, có giám sát) |
| (c) Giao thức chấm khám phá rõ ràng | Không | Không | Không |
| (d) Prior chung gieo khám phá và đặt tên | Một phần: bộ dò chung đặt tên loại đã biết | Một phần: prior giả lập + fine-tune | Rất yếu |
| (e) Giữ danh tính máy qua thời gian | Yếu: lưu mức công suất sau xác nhận | Không | Không |

## Kết luận

- Tuyên bố an toàn: khám phá và nối lượt chạy **không cần xác nhận tại hộ**, kể cả máy lạ; đường học ngày 1/3/7/14/21 trên 15 hộ ENERTALK khóa; đo giá trị của Q và của 1 Hz so với 15 s; thước đo danh tính.
- Không được tuyên bố: "đầu tiên bỏ công tơ phụ", "đầu tiên có prior chung đặt tên ở hộ mới" (Castangia đã làm dạng yếu), "đầu tiên NILM xuyên quốc gia" (E&B).
- Dùng lại: ngưỡng ON 15 W để sinh lượt thật; báo thêm MAE và SAE 1 giờ; bài thử nhiễu của E&B (thiếu 10%, nhiễu 5%, mất 10 s); trừ trung bình cửa sổ khi học prior. Baseline có giám sát trên ENERTALK: chạy lại EdgeTCNformer LOHO trên hộ khóa, không trích số của họ (chia hộ khác, GSS rò rỉ).
- Còn mở: Pusceddu chưa đọc số liệu; chưa quét Scopus/IEEE.
