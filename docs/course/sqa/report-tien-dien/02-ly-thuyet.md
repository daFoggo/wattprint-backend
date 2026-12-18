# 2. Cơ sở chọn kỹ thuật kiểm thử

## 2.1. Kỹ thuật hộp đen: phân tích giá trị biên

Lỗi thường nằm ở biên của miền giá trị. Khi đầu vào là một vùng giá trị, Test Case lấy điểm bắt đầu và điểm kết thúc của vùng (giá trị hợp lệ) và giá trị ngay ngoài vùng. Kỹ thuật này hợp vì mỗi bậc giá là một vùng kWh, và lỗi hay gặp nhất của tính tiền lũy tiến là dùng nhầm `<` với `<=` tại ngưỡng bậc.

## 2.2. Kỹ thuật hộp trắng: phủ nhánh

Thuộc kiểm thử luồng điều khiển. Phủ cấp 2 (phủ nhánh) yêu cầu mỗi điểm quyết định nhận cả TRUE và FALSE ít nhất một lần; phủ nhánh bảo đảm phủ mọi lệnh. Kỹ thuật này hợp với `_tier_split` vì hàm ngắn, có một vòng lặp qua các bậc và mỗi điểm quyết định chỉ có một điều kiện.
