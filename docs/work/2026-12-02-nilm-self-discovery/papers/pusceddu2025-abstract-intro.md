# Pusceddu, Manca, Massidda 2025, Applied Energy 10.1016/j.apenergy.2025.125943

Nguồn: người dùng dán highlights, abstract, introduction (2026-12-02). Toàn văn trả phí, chưa đọc.

## Những gì đọc được

- Mục tiêu: nhận trạng thái bật (start, duration) của máy có chu kỳ ngắn, rõ: máy giặt, máy rửa bát. Không làm HVAC/tải nhiệt.
- Dữ liệu: tổng công suất 1 phút (smart meter thế hệ mới). Không P+Q, không tần số cao, không sub-meter.
- Mô hình: CNN huấn luyện trước trên dữ liệu tổng hợp LPG (LoadProfileGenerator), khác vùng địa lý và loại nhà.
- Thích nghi: fine-tune bằng nhãn người dùng đánh dấu khoảng bật của máy trong 1 hoặc vài ngày; "một vài lần bật" là đủ.
- Kiểm thử: SYND, UK-DALE, GREEND; trước và sau fine-tune; metric NILM chuẩn.
- Có web service để người dùng gắn nhãn (Mục 5).

## Suy ra từ abstract (chưa kiểm chứng)

- Phân loại theo nhóm máy định trước; không khám phá máy lạ, không giữ danh tính thiết bị theo thời gian, không đường học theo ngày trên nhiều hộ chưa thấy.
- Cần nhãn người dùng, trái với hướng không nhãn tại hộ của WattPrint.
- Có thể dùng làm baseline "few-shot có nhãn người dùng" và làm bằng chứng rằng 1 phút P đủ cho máy giặt/rửa bát.
