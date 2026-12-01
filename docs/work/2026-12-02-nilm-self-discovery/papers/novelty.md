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


## Quét tính mới ID-limit (2026-12-02)

Câu hỏi: đã có so sánh có kiểm soát về khả năng nhận diện sự kiện/máy của NILM qua các mức 15 s P, 1 Hz P, 1 Hz P+Q, 15 Hz P+Q **trên cùng hộ** chưa? Cách quét: WebSearch chuẩn (8 truy vấn của plan X6 cộng 8 truy vấn bổ sung, chỉ dùng từ khóa NILM chung), rồi WebFetch trang tạp chí/arXiv. API Semantic Scholar trả 429 nên không dùng được. ScienceDirect, ResearchGate chặn (403). Ba PDF (Huchtkoetter, Le Quy, Ombiro) tải được nhưng không giải nén được chữ, nên chỉ có snippet/abstract. Chưa dùng chế độ mở rộng vì kết quả chính đã đủ rõ: không thấy bài nào trùng thiết kế.

Nhãn đọc: [FULL TEXT READ] đọc trọn văn bản trang (hình không đọc được số), [ABSTRACT ONLY], [SNIPPET ONLY] chỉ đoạn trích trong kết quả tìm kiếm, kể cả tóm tắt thứ cấp.

| # | Bài | Venue, năm | Biến đổi gì | Dữ liệu | Cùng hộ? | Thước | Ảnh hưởng tới (b) và Q | Mức đọc |
|---|---|---|---|---|---|---|---|---|
| 1 | Shin, Rho, Lee, Rhee, "Data Requirements for Applying Machine Learning to Energy Disaggregation" | Energies 12(9) 1696, 2019 | Tần số lấy mẫu 10 Hz xuống 0,03 Hz; số hộ huấn luyện. Đầu vào CNN/LSTM/SGN gồm cả P và Q, **không tách P với P+Q**; 59 đặc trưng thủ công | ENERTALK bản 58 hộ, 10 Hz, riêng tư (TV, máy giặt, nồi cơm); 5-fold | Có, hạ mẫu cùng khối dữ liệu. Chia theo khối 90 s, không rõ có chia theo hộ | AUROC (phân loại bật/tắt), MAE Wh (hồi quy) | **Đe dọa mạnh nhất cho tuyên bố "1 Hz thêm so với 15 s"**: đã kết luận cần ≥1 Hz (phân loại), ≥3 Hz (hồi quy) trên ENERTALK. Khác: bài đo cửa sổ 90 s theo máy, không đo tỷ lệ sự kiện dò thấy, không tách Q, không có mức 15 s theo nghĩa công tơ, không có trần. Không đe dọa Q, 15 Hz so 1 Hz, M4 theo sự kiện | [FULL TEXT READ] (số theo tần số nằm ở Hình 10-11, chưa đọc) |
| 2 | Dong, Ratliff, Ohlsson, Sastry, "Fundamental Limits of Nonintrusive Load Monitoring" | HiCoNS (ACM), arXiv 1310.7850, 2013 | Cận trên xác suất phân biệt kịch bản theo nhiễu, tần số lấy mẫu (hạ mẫu hệ số K từ 12 Hz), mức dùng thiết bị | Tự đo RMS dòng 12 Hz, 2 đến 6 thiết bị (ấm, lò nướng...), một lắp đặt | Không (một bố trí, không đa hộ). Chỉ dòng RMS, không có Q | Xác suất thành công tối đa | **Gần nhất về ý tưởng "trần trên"** cho câu 2 của spec. Hạ mẫu hệ số 60 (một mẫu mỗi 5 s) thì kết quả chỉ nhỉnh hơn đoán. Khác: lý thuyết Gauss, vài thiết bị, không Q, không hộ thật, không đếm sự kiện. Cần trích dẫn và nói rõ khác biệt. Không đe dọa (b) | [FULL TEXT READ] (số cận chỉ nằm trong hình) |
| 3 | Valenti, Bonfigli, Principi, Squartini, "Exploiting the Reactive Power in Deep Neural Models for NILM" | IJCNN 2018 | Thêm Q vào đầu vào dAE, so P với P+Q | AMPds, UK-DALE (tăng F1 theo năng lượng 8,1% và 8,4%, nguồn thứ cấp) | Có (cùng bộ); có thử một nhà chưa thấy, chưa xác nhận chi tiết | F1 theo năng lượng | **Hỗ trợ giả thuyết Q có ích**, nhưng ở tần số 1 phút/6 s, mô hình có giám sát, không đo sự kiện/phân biệt. Q-claim của spec (Q thêm vào khả năng phân biệt bước cùng mức công suất) khác thước và tần số. Không phủ nhận được tính mới | [SNIPPET ONLY] (qua tóm tắt thứ cấp; ResearchGate 403) |
| 4 | Bài Antwerp "Disaggregation of digital meter data for synthetic load profile classification/generation" (BS2021; tác giả chưa xác nhận) | IBPSA Building Simulation 2021 | Hạ mẫu P+Q từ 60 Hz xuống 30, 15, 1, 0,1 Hz bằng trung bình, NILM theo sự kiện | Dữ liệu 60 Hz (chưa rõ tên) | Có (hạ mẫu cùng dữ liệu), số hộ chưa rõ | Độ chính xác NILM (chưa rõ) | **Có thể trùng nhiều nhất thang tần số** (30 đến 0,1 Hz với P+Q). Không rõ có tách P với P+Q, hộ nào, thước gì. Phải đọc toàn văn trước khi khóa tuyên bố (b) | [SNIPPET ONLY] |
| 5 | Le Quy, Zerr, Ntoutsi, Nejdl, "Data augmentation for dealing with low sampling rates in NILM" | arXiv 2104.02055, 2021 | Hạ về 1/60 Hz rồi tăng mẫu; so Weiss (dùng P+Q) với Parson | Chưa rõ trong abstract | Có (hạ mẫu cùng dữ liệu, ngầm hiểu) | F-score | Gợi ý phương pháp dùng Q nhạy hơn với hạ mẫu (nguồn thứ cấp). Hỗ trợ giả thuyết "Q cần tần số cao", không phải thiết kế của ta | [ABSTRACT ONLY] |
| 6 | Huchtkoetter, Reinhardt, "On the Impact of Temporal Data Resolution on the Accuracy of NILM" | BuildSys 2020, tr. 270-273 | Độ phân giải thời gian; kết luận trích lại: 1/30 Hz đủ | Chưa rõ (tên hình: tủ lạnh, lò vi sóng, giặt/sấy, rửa bát) | Có thể (hạ mẫu), chưa xác nhận | F1, MAE | Cạnh tranh với (b) ở phần "tần số thấp vẫn đủ"; có thể ngược với giả thuyết Δ lớn giữa 1 Hz và 15 s. Cần đọc (PDF đã tải, chữ không giải nén được ở công cụ này) | [SNIPPET ONLY] |
| 7 | Eibl, Engel, "Influence of data granularity on nonintrusive appliance load monitoring" | IH&MMSec 2014, tr. 147-151 | Khoảng đo | Chưa rõ | Chưa rõ | Tỷ lệ dò sự kiện | Hỗ trợ M1: tỷ lệ dò sự kiện giảm khi khoảng đo dài, giá trị sự kiện vẫn ước được. Hướng giống nhưng không có Q, không ENERTALK | [SNIPPET ONLY] |
| 8 | Ombiro, "Non-intrusive appliance state detection in unseen homes using classical machine learning" | arXiv 2611.00920, 2026 (preprint) | Bộ phân loại, đặc trưng, mất cân bằng lớp, giao thức hộ chưa thấy | REFIT 20 hộ | Không (leave-house-out). Không biến đổi tần số hay Q | F1 | Chỉ liên quan giao thức hộ chưa thấy cho tuyên bố (a); không đe dọa (b) hay Q | [ABSTRACT ONLY] |
| 9 | Hosseini et al., "Towards Feasible Solutions for Load Monitoring in Quebec Residences" | Sensors 23(16) 7288, 2023 | So 1 phút (công khai) với 15 phút (Quebec); chỉ P | 10 hộ Quebec, UK-DALE, ECO | Một phần (một nhà 1 và 15 phút) | Thống kê dữ liệu, phân rã | Không cạnh tranh; chỉ ghi chú Q làm tăng giá thiết bị | [ABSTRACT ONLY] (tóm tắt qua công cụ, trang đầy đủ chưa đọc kỹ) |
| 10 | Petralia et al., "Appliance Detection Using Very Low-Frequency Smart Meter Time Series" | ACM e-Energy 2023 | Bộ phân loại chuỗi thời gian, ước lượng lợi từ tần số cao hơn (30 phút trở lên) | 5 bộ dữ liệu, 13 máy | Chưa rõ | Độ chính xác phát hiện máy có mặt | Khác tầm: 30 phút, có mặt hay không, không sự kiện. Biên | [ABSTRACT ONLY] |
| 11 | Rubio-Bustos et al., "Building-Level Energy Disaggregation Using AI-Based NILM in Heterogeneous Environments" | AI (MDPI) 7(4) 122, 2026 | Mô hình theo loại tòa nhà | AMPds 1 phút, COmBED 30 s, IMDELD 1 s | Không (tần số lẫn với loại tòa nhà), chỉ P | Chưa ghi | Ví dụ ngược: so tần số trên các tòa khác nhau, tự nhận bị nhiễu. Cho thấy khoảng trống thiết kế có kiểm soát vẫn còn | [FULL TEXT READ] |

Không đọc được (trả phí hoặc bị chặn): bài tổng quan "NILM in high frequency domain" (ScienceDirect S1364032125001704), "NILM by using active and reactive power in additive FHMM" (Applied Energy, S0306261917312369), ACM Comprehensive Review 3814607. Người dùng có thể đưa PDF.

### Kết luận

- **Chưa tìm thấy** bài nào so 15 s P, 1 Hz P, 1 Hz P+Q, 15 Hz P+Q trên cùng hộ với thước đo sự kiện dò được, khả năng phân biệt có trần và số sự kiện cần. Quét chỉ gồm WebSearch chuẩn và trang tóm tắt, không phải Scopus/IEEE đầy đủ, nên "chưa tìm thấy" chưa phải "không tồn tại".
- **Còn an toàn:** (1) bộ bốn mức theo thang cùng giây hợp lệ, từng nhánh một cấu hình bộ dò; (2) thước M3 (TPR tại FPR 1% có âm khó) và M4 (số sự kiện đạt 90% trần, đổi ra ngày); (3) M5 (phủ kWh theo cặp lên-xuống); (4) hạ mẫu trên hộ chưa dùng khóa 15 hộ với đối chứng dịch thời gian; (5) phần tách riêng Q và 15 Hz quá độ trên cùng hộ.
- **Phải nới:** (i) C1 "1 Hz thêm Δ so với 15 s": Shin 2019 đã kết luận ≥1 Hz, nên chỉ được nói "đo định lượng lại bằng tỷ lệ sự kiện và trần nhận diện", không nói "lần đầu cho thấy 1 Hz cần". (ii) "Q thêm vào": Valenti 2018 và Le Quy 2021 gợi ý Q có ích, nên chỉ nêu là đo trên thước phân biệt cùng mức công suất. (iii) "Trần trên": Dong 2013 đã đặt khái niệm, chỉ được gọi là trần thực nghiệm trên hộ thật cho đặc trưng bước/quá độ đã nêu. (iv) Không viết "lần đầu" hay "duy nhất" cho thang tần số nếu chưa đọc bài Antwerp và Huchtkoetter.
- **Phải đọc toàn văn tiếp:** bài Antwerp (BS2021, thang 60/30/15/1/0,1 Hz với P+Q), Huchtkoetter-Reinhardt 2020, Shin 2019 (Hình 10-13), Valenti 2018, Dong 2013 (hình cận). Nếu bài Antwerp tách P và P+Q trên cùng hộ, C2 sẽ phải đổi lời.

### 5 bài gần nhất

1. Shin et al. 2019 (Energies 12(9) 1696): tần số lấy mẫu trên ENERTALK, cùng dữ liệu.
2. Bài Antwerp BS2021: thang 60 xuống 0,1 Hz với P+Q, theo sự kiện.
3. Dong et al. 2013 (arXiv 1310.7850): cận trên lý thuyết theo tần số lấy mẫu.
4. Valenti et al. 2018 (IJCNN): lợi ích của Q so với chỉ P.
5. Huchtkoetter, Reinhardt 2020 (BuildSys): tác động độ phân giải thời gian; kết luận 1/30 Hz đủ.
