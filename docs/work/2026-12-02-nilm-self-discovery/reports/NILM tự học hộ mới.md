# Đo khả năng NILM tự học hộ mới

**Trả lời ngắn: chưa có bằng chứng đầy đủ, nhưng có thể kiểm chứng trong phạm vi hẹp.** Trong các nguồn đã đọc, không công trình nào chứng minh cùng lúc: tự phát hiện, giữ ID, theo dõi điện năng và tiến bộ trong 1–3 tuần ở hộ mới không nhãn. Bằng chứng tốt nhất thuộc về tủ lạnh và tải điện trở lớn, trên ít hộ. **Đề xuất: học cách nối các lượt chạy của cùng một máy từ P+Q, chấm đường cong ngày 1/3/7/14/21 trên các tuần sau.** Trước khi huấn luyện, thử trên 5 hộ ENERTALK; nếu không đạt, chuyển sang bài đo giới hạn. "Không tìm thấy" không có nghĩa "chưa ai làm".

Trạng thái theo ghi chú: [FULL TEXT READ] là đọc thân bài; [FULL TEXT READ, targeted] và [PARTIAL] là đọc phần liên quan; [ABSTRACT/SNIPPET ONLY] là chưa kiểm chứng. Báo cáo không đọc lại bài gốc.

## Từng mảnh đã có, toàn bộ chuỗi thì chưa

| Công trình | Đã cho thấy | Còn thiếu so với câu hỏi | Trạng thái |
|---|---|---|---|
| eNILM 2026 | Khởi động từ 0 trên FIRED (1 hộ, 101 ngày, 8 kHz); DARCK 1 Hz chỉ P: macro F1 <15% ([nguồn](https://www.comsys.rwth-aachen.de/publication/2026/2026_breyer_enilm/2026_breyer_enilm.pdf)) | Không chấm điện năng, độ ổn định ID; bỏ lỡ máy ít dùng | [FULL TEXT READ] |
| Castangia 2022 | 53 hộ, 10 tháng; trung bình 40 lượt/cụm; đa số <5 tháng ([nguồn](https://doi.org/10.1186/s42162-022-00242-3)) | Phần dư của NILM có sẵn; dữ liệu riêng; không thấy đối chiếu công tơ phụ | [FULL TEXT READ] |
| Egarter 2014 | Số trạng thái tìm được theo ngày, 30 ngày, REDD 1 ([nguồn](https://arxiv.org/abs/1412.2877)) | Tổng ghép từ 6 kênh; mô hình ON/OFF | [FULL TEXT READ] |
| Dong 2013; Parson 2012 | Chữ ký chung, cần >1 tuần ([nguồn](https://arxiv.org/abs/1804.11049)); prior chỉnh bằng tổng: sai số kWh/ngày tủ lạnh 21%, vi sóng 53%, sấy 55% ([nguồn](https://cdn.aaai.org/ojs/8162/8162-13-11689-1-2-20201228.pdf)) | Lớp có sẵn, ít nhà, không đường cong | Cả hai [FULL TEXT READ] |
| Parson 2014 | Gần nhất với "prior học một lần": Tracebase, chỉnh trên REDD 1–3 ([nguồn](https://ora.ox.ac.uk/objects/uuid:6e52938f-522c-4eb5-9c33-be39998370ed/files/m350d5d8bd2b0757c3267ed7da23172c0)) | Chấm log-odds, không chấm tách tải | [FULL TEXT READ] (kết quả ở dạng hình) |
| Castangia 2024 | Tuyên bố huấn luyện không cần công tơ phụ của hộ; 3 loại thiết bị ([nguồn](https://doi.org/10.1109/TII.2023.3334279)) | Không rõ số hộ, ngày và nhãn nguồn; **bài phải đọc đầu tiên** | [ABSTRACT/SNIPPET ONLY] |
| FM4NILM 2026 | Mô hình chung, yêu cầu theo tên. Lớp chưa gặp: AUPRC 13,2% (vi sóng), 6,0% (rửa bát); tỷ số điện năng 2,54 ([nguồn](https://arxiv.org/abs/2609.23146)) | Không ID, không học trong hộ; 2 hộ thử tách rời; chỉ P | [FULL TEXT READ] (preprint) |

Các bằng chứng dễ bị hiểu quá mức:

| Chủ đề | Điều có thể nói | Điều không được nói |
|---|---|---|
| Phát hiện | Phương pháp đồ thị, P 1 Hz hoặc ~8 s: F tủ lạnh/tủ đông 0,83–0,92, ấm 0,77–0,90, TV 0,38 ([nguồn](https://pmc.ncbi.nlm.nih.gov/articles/PMC7699329/)) [FULL TEXT READ, via extraction] | Tự động hoàn toàn: K đặt trước, tên gán theo công suất kỳ vọng |
| Hộ chưa gặp | REFIT, CNN hiệu chuẩn, giữ hộ ngoài: F1 máy giặt 0,632; ấm 0,533; rửa bát 0,390 ([nguồn](https://arxiv.org/abs/2611.00920)) [FULL TEXT READ], preprint, chưa đọc phụ lục | Cùng thước đo với F1 sự kiện/điện năng |
| Tải theo mô hình | NILMBench: REFIT máy giặt MAE tốt nhất 2,13 W nhưng F1 0,00 ([nguồn](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)) [FULL TEXT READ] | MAE thấp nghĩa là đã nhận ra thiết bị |
| Sản phẩm thực địa | "Product A", 1 MHz: tốt với nước nóng, trung bình với tủ lạnh/sấy, kém với giặt/rửa bát ([nguồn](https://pmc.ncbi.nlm.nih.gov/articles/PMC10575275/)) [FULL TEXT READ] | Product A là Sense. Bài **không nêu tên hãng** |
| Sense | Hãng nói tìm "một vài" thiết bị trong tháng đầu ([nguồn](https://help.sense.com/hc/en-us/articles/360001486688-How-Sense-Learns-About-Your-Home-s-Energy-Use)) | Đã được kiểm chứng độc lập |

**Suy luận:** prior chung hợp với *hình dạng và cách nối*; mức công suất phải học tại hộ. FM4NILM tự nêu điều này: ghép cạnh trên tín hiệu tổng giảm MAE-on từ 753 xuống 470 W ([nguồn](https://arxiv.org/abs/2609.23146)). Đây là rủi ro trùng hướng lớn.

## ENERTALK đỡ phần chính, các tập khác chỉ bổ sung

| Tập | Tín hiệu tổng và nhãn | Dài | Dùng cho | Hạn chế | Trạng thái |
|---|---|---|---|---|---|
| **ENERTALK** | 22 hộ Hàn Quốc; P+Q 15 Hz ở tổng và ổ cắm ([nguồn](https://www.nature.com/articles/s41597-019-0212-5)) | 29–122 ngày lịch ([nguồn](https://www.nature.com/articles/s41597-019-0212-5/tables/3)) | **Kiểm định chính** | 1–7 ổ/hộ; thu đến xuân, không hè; phủ chung chưa kiểm | [FULL TEXT READ] |
| ECO | 6 hộ; V, I, pha ở 1 Hz mỗi pha; ổ cắm chỉ P ([nguồn](https://vs.inf.ethz.ch/publ/papers/beckel-2014-nilm.pdf)) | 8 tháng ([nguồn](https://vs.inf.ethz.ch/publ/papers/beckel-2014-nilm.pdf)) | Phát triển | Dự án đã nhìn cả 6 hộ; H3 phủ thấp | [FULL TEXT READ, targeted] |
| UK-DALE 1/2/5 | 16 kHz V/I; 1 s P/S/V; nhãn 6 s ([nguồn](https://www.nature.com/articles/sdata20157/tables/2)) | Uptime 655/140/131 ngày ([nguồn](https://www.nature.com/articles/sdata20157/tables/2)) | Ngoài miền, thang waveform | Không có Q có dấu ở file 1 s; 3 hộ | [FULL TEXT READ, targeted] |
| FIRED | 1 hộ; 8 kHz, P/Q/S 50 và 1 Hz ([nguồn](https://github.com/voelkerb/FIRED_dataset_helper)) | 101 ngày ([nguồn](https://github.com/voelkerb/FIRED_dataset_helper)) | Cơ chế; đổi tủ lạnh thật | Không có giặt/rửa bát; đã dùng 6 ngày | [FULL TEXT READ] README |
| SustDataED2 | 1 hộ; 12,8 kHz; P/Q 50 và 1 Hz ([nguồn](https://www.nature.com/articles/s41597-022-01252-2)) | 96 ngày ([nguồn](https://www.nature.com/articles/s41597-022-01252-2/tables/2)) | Ngoài miền | Nhiều ổ dừng sớm | [FULL TEXT READ, targeted] |
| IDEAL | 39 hộ có nhãn; tổng 1 Hz là **S**, P 5 s ([nguồn](https://www.nature.com/articles/s41597-021-00921-y)) | Trung vị 74 ngày ([nguồn](https://www.nature.com/articles/s41597-021-00921-y)) | Đối chứng P/S | Không có Q | [FULL TEXT READ, targeted] |

Theo **khoảng lịch** ([bảng hộ](https://www.nature.com/articles/s41597-019-0212-5/tables/3)): 20 hộ ≥42, 17 hộ ≥56, 10 hộ ≥84 ngày. Đây **không phải độ phủ đã kiểm chứng**; riêng hộ 00 mất tháng đầu của tủ lạnh ([nguồn](https://www.nature.com/articles/s41597-019-0212-5)). Dung lượng 36,6 GB ([nguồn](https://doi.org/10.6084/m9.figshare.c.4502780.v1)). EMBED và REDD quá ngắn; iAWE, RAE, DEDDIAG chỉ là ca phụ.

Đề xuất: phát triển trên năm hộ <56 ngày (**02, 06, 11, 15, 18**) và khóa **17 hộ còn lại**. Đếm từ cùng bảng:

| | Tủ lạnh | Tủ kim chi | Nồi cơm | Máy giặt | TV | Có cả hai loại tủ |
|---|---:|---:|---:|---:|---:|---:|
| 5 hộ phát triển | 4 | 2 | 2 | 3 | 4 | 2 |
| 17 hộ kiểm định | 11 | 12 | 11 | 9 | 12 | 6 |

Hộ có cả hai loại tủ là phép thử tốt cho "một ID hay hai máy". Bốn lớp chính cho tối đa 43 cặp thiết bị–hộ khóa; TV phụ, không có điều hòa. P+Q nhiều hộ cũng thiếu rửa bát và nước nóng.

## Bốn khoảng trống, trong đó Q không phải điều đã biết

| Khoảng trống | Bằng chứng hiện có | Độ chắc chắn |
|---|---|---|
| Đường cong theo ngày, không nhãn | Gần nhất: RefQuery 7→1 ngày **có nhãn**, F1 0,682→0,657 (UK-DALE 1) ([nguồn](https://arxiv.org/abs/2603.04998)) [FULL TEXT READ] | Vừa; nhiều bài chưa đọc |
| Q thêm được gì khi tự phát hiện | Có giám sát: Huber thuật lại Valenti, +8% F1 ở hộ chưa gặp; tải điện trở ít lợi ([nguồn](https://doi.org/10.3390/en14092390)) ([PARTIAL]; Valenti [ABSTRACT/SNIPPET ONLY]) | **Chưa rõ**; không nguồn nào so các mức đo trên cùng hộ |
| ID ổn định nhiều tuần | Không thấy thước đo tách/gộp/trôi | Vừa |
| Chấm thiết bị chưa tên | Mỗi bài một cách: ánh xạ tốt nhất ([nguồn](http://hanj.cs.illinois.edu/pdf/sdm11_hkim.pdf)) [FULL TEXT READ]; điện năng + phần chưa gán ([nguồn](http://proceedings.mlr.press/v22/zico12/zico12.pdf)) [FULL TEXT READ] | Khá |

**Nơi đăng:** Applied Energy đã nhận hướng dùng nhãn người dùng. Todic 2023 dùng 5–15% kho truy vấn ([nguồn](https://strathprints.strath.ac.uk/85002/7/Todic_etal_AE_2023_An_active_learning_framework_for_the_low_frequency_Non_Intrusive_Load_Monitoring_problem.pdf)) ([FULL TEXT READ] theo 06, [PARTIAL] theo 04). Chưa được đọc, không dùng số: Pusceddu 2025 ([nguồn](https://doi.org/10.1016/j.apenergy.2025.125943)), E&B 2026 ([nguồn](https://doi.org/10.1016/j.enbuild.2026.117632)), Guo 2023 ([nguồn](https://ideas.repec.org/a/eee/appene/v343y2023ics0306261923005573.html)) (đều [ABSTRACT/SNIPPET ONLY]). Chưa tìm thấy bài kết hợp tự phát hiện, ID và đường cong; phải quét Scopus/IEEE trước khi tuyên bố mới.

## Kết quả cũ chỉ ra lỗi trước bước đặt tên

| Báo cáo dự án | Kết quả chính | Không lặp lại |
|---|---|---|
| Fleet v1 ([report](../../2026-11-30-nilm-fleet/report.md)) | Kettle ở H7: precision 0,077 tại ngưỡng 0,60; mô hình từ chối hết. Bộ dò bắt 28/168 lượt đun | Phân loại cạnh P 15 s bằng RF rồi chỉnh ngưỡng |
| Sense v2 ([report](../../2026-11-30-nilm-sense-v2/report.md)) | 0 lớp đạt; 167/185 cụm nguồn Unknown. Phủ bin ON trước đặt tên 5,4–14,7% | Huấn luyện bộ đặt tên khi ứng viên còn thiếu |
| Generalization v3 ([report](../../2026-11-30-nilm-generalization/report.md)) | Ghép cạnh chỉ phủ 4,4–18,6%; Plegma (ngưỡng chẩn đoán): tủ lạnh 1/4, giặt 0/2, rửa bát 2/3 hộ | Lặp RF+DBSCAN; DBSCAN nối gần 2.000 lượt thành cụm |
| Sequence ([report](../../2026-11-30-nilm-sequence/report.md)) | ECO: chỉ 1/4 hộ đủ điều kiện đạt; Energy F1 trung vị tủ lạnh 0,679 | Coi chỉnh ngưỡng là lời giải; bối cảnh dài vẫn là baseline tốt |
| Discovery ECO ([report](../../2026-11-30-nilm-discovery/report.md)) | Thêm pha: F1 tăng ở 2, giảm ở 4 trong 6 hộ | Mặc định thêm kênh là tốt hơn; P pha và VA pha bị trộn |
| FIRED ([report](../../2026-11-30-nilm-fired/report.md)) | Energy F1 tủ lạnh, hai ngày: P 15 s 0,926/0,821; P 1 s 0,929/0,860; PQS 1 s 0,932/0,859 | Suy ra lợi ích Q từ hai ngày, một hộ, có nhãn |
| Community ([report](../../2026-11-30-nilm-community/report.md)) | 178 tên gợi ý: 0 được ủng hộ, 1 bị phản bác, 177 thiếu bằng chứng; chu kỳ plug tách sẵn chỉ đúng 7/14 | Đặt tên/cộng đồng trước khi xác minh ID |

Bài học: **đo độ phủ ứng viên trước mô hình** và chấm đúng thời điểm, không chỉ tổng kWh. V2 cũ: ấm H19 1,73/1,74 kWh, nhưng 1/212 bin ON đúng ([report](../../2026-11-30-nilm-sense-v2/report.md)). Kết quả âm ở P 15 s chưa bác bỏ P+Q 1 Hz.

## Chọn một hướng: học cách nối lượt chạy, không học tên

**Câu hỏi:** với prior học một lần và không nhãn của hộ, sau 1/3/7/14/21 ngày, hệ thống tự phát hiện và theo dõi bao nhiêu điện năng của từng máy trong các tuần sau; Q và tần số đóng góp bao nhiêu *trên cùng hộ*?

**Phương pháp:**

1. Dò thay đổi P/Q; sinh cặp cạnh và chuỗi pha, cho phép chồng tải.
2. Prior chung học "hai lượt có cùng máy không", với cặp âm khó cùng công suất; không học tên.
3. Tại hộ, học mức, thời lượng, nhịp; gom thành track ID trực tuyến.
4. Chỉ công bố track khi nó dự báo **tín hiệu tổng tương lai** tốt hơn "tải lạ + phần dư" cùng độ phức tạp; nếu hòa thì từ chối.
5. Phân bổ điện năng, giữ phần chưa gán. Tên để bước sau.

Đóng góp dự kiến là bước 4, giao thức ID/đường cong và phép cắt Q; gom cụm từ 0 thì eNILM đã làm. Cấu hình chính là P+Q 1 Hz.

| Giả định | Bằng chứng | Nếu sai |
|---|---|---|
| **Rủi ro nhất: tổng 1 Hz P+Q cho thấy đủ lượt và nối được về đúng máy** | Độ phủ P 15 s cũ thấp; BLUED, pha có tải biến thiên: TPP 70,5% so với 98,5% ([nguồn](https://www.iss.uni-stuttgart.de/en/research/publications/barsim_upec2013.pdf)) [FULL TEXT READ] | Bỏ bài phương pháp, sang dự phòng |
| Prior nối lượt chuyển được hộ | Chưa có | Dùng luật nối không học |
| Tải ít dùng xuất hiện đủ trong 21 ngày | Castangia cần trung bình 40 lượt ([nguồn](https://doi.org/10.1186/s42162-022-00242-3)) | Báo theo **số lượt** và cho phép từ chối |

### Thí nghiệm rẻ nhất có thể loại hướng này (E0)

Tải 5 hộ phát triển (ước 8 GB), 3–5 ngày công, không GPU (ước tính). Ổ cắm chỉ để chấm. Tối đa **11 cặp thiết bị–hộ**: phép loại, không phải bằng chứng thống kê.

| Bước | Phép đo, trên cùng ngày và cùng hộ |
|---|---|
| Kiểm tra dữ liệu | Phủ chung ≥95% mỗi ngày, lệch đồng hồ, Q, số lượt |
| Trần dò | Tỷ lệ kWh thiết bị nằm trong các lượt dò từ tín hiệu tổng |
| Trần nối | Precision của cặp cùng máy tại recall 0,50, luật khoảng cách cố định; đối chứng xáo thời gian |
| Cắt tín hiệu | P 15 s; P 1 Hz; P+Q 1 Hz; P+Q 15 Hz, **cùng bộ dò và cùng ngân sách dò tham số** |

## Giao thức và ngưỡng phải khóa trước khi mở 17 hộ

| Thành phần | Quy định đề xuất |
|---|---|
| Chia hộ | Prior: 5 hộ phát triển (có thể thêm ECO). Khóa 17 hộ; loại hộ thiếu phủ **trước** khi chạy mô hình |
| Thời gian | Học ngày hợp lệ 1–21; chụp ở 1/3/7/14/21; mọi bản chụp chấm **cùng** ngày 22–42. Phần sau ngày 42 và nhánh trực tuyến báo riêng |
| Ghép ID–ổ | Một-một tối ưu trên dữ liệu đến ngày chụp, rồi khóa. **Cấm ghép lại** trên ngày 22+ |
| Phát hiện | Precision điện năng ≥0,80, recall ≥0,50 trên ngày 22–42; báo thêm event F1, Energy F1 |
| ID | % kWh ở ID đã khóa; tách; gộp; sau khoảng nghỉ |
| Phantom | Báo cận dưới/trên; track ngoài ổ là **không xác minh được** |
| Điện năng | Sai số kWh, MAE, matching ratio, phần chưa gán, theo hộ và lớp |
| Đối chứng không nhãn | Always-off, hằng trung bình; Hart P+Q; OPTICS/HDBSCAN; GSP; prior kiểu Parson |
| Đối chứng có giám sát | Seq2Point, TCN, NILMFormer, P và P+Q, cùng nguồn; FM4NILM nếu có trọng số |
| Thống kê | Bootstrap theo hộ, ≥3 seed; tổng thật, không cân bằng cửa sổ |

Không cộng ổ thành tổng: Seq2Point REFIT 2 rửa bát MAE 25,3 W trên tổng thật, nhưng 8,5 W trên tổng ghép ([nguồn](https://arxiv.org/abs/2008.10985)) [FULL TEXT READ].

**Mọi ngưỡng dưới đây là ĐỀ XUẤT**, không phải chuẩn tài liệu; khóa trước khi xem kết quả.

| Cổng | GO | NO-GO / hành động |
|---|---|---|
| G0: dữ liệu | ≥12/17 hộ có ≥42 ngày hợp lệ; ≥30/43 cặp | Thu hẹp câu hỏi trước khi chạy |
| **E0: tín hiệu** | ≥7/11 cặp: phủ ≥60% kWh **và** precision nối ≥0,80 tại recall 0,50 (P+Q 1 Hz) | ≤4/11: **dừng hướng chính**. 5–6: sửa bộ dò đúng một lần, rồi quyết |
| E0: Q | Trung vị phủ hoặc precision tăng ≥0,05 so với P 1 Hz; thước còn lại giảm ≤0,02 | Bỏ tuyên bố Q |
| G1: ngày 21 | ≥50% cặp được phát hiện **và** ≥3/4 lớp có ≥40% | Sang dự phòng |
| G2: ID | Trung vị ≥90% kWh đúng ID; ≤1,5 ID/máy; ≤10% track gộp | Không tuyên bố "ổn định" |
| G3: điện năng | Trung vị sai số kWh ≤25% trên **mọi** cặp; thiếu track = 0 | Không tuyên bố theo dõi năng lượng |
| G4: tự học | Phát hiện ngày 21 − ngày 3 ≥15 điểm %; CI 95% theo hộ >0; vượt đối chứng xáo lịch sử | Không tuyên bố "tự tốt lên" |
| G5: baseline | Thắng baseline không nhãn mạnh nhất ≥13/17 hộ (p một phía ≈0,025) và Energy F1 +0,05; ít hộ hơn thì tính lại trước | Không bán phương pháp mới |

### Phương án dự phòng: bài đo giới hạn

Nếu E0/G1/G5 thất bại, hỏi: *với số lượt, mức trùng tải và tín hiệu nào thì tự phát hiện khả thi?* Trên cùng hộ ENERTALK: 15 s P → 1 Hz P → 1 Hz P+Q → 15 Hz P+Q, với baseline hiện có. Vẫn khóa 17 hộ. UK-DALE, FIRED, SustDataED2 chỉ là ca nghiên cứu kHz. Không chắc đủ cho Q1.

Phân công: **A** dữ liệu và bộ chấm; **B** bộ dò, phương pháp; **C** đọc ba bài trả phí chính, baseline, tái chạy.

## Mâu thuẫn và giới hạn cần mang vào bài

| Vấn đề | Xử lý |
|---|---|
| WaveNILM: thứ tự cột **chưa kiểm**; trích xuất cho Q 91,1% > P+Q 87,5% ([nguồn](https://arxiv.org/abs/1902.08736)) [PARTIAL]; hai ghi chú mâu thuẫn cách chia dữ liệu | Không dùng làm bằng chứng |
| Product A: ghi chú nói lắp được 4 hộ nhưng tường thuật kết quả "qua 8 hộ" ([nguồn](https://pmc.ncbi.nlm.nih.gov/articles/PMC10575275/)) | Đọc lại trước khi nêu n; không gán cho Sense |
| eNILM DARCK: 05 ghi chưa kiểm, 02 ghi [FULL TEXT READ]; venue chưa xác nhận | Dùng 02. Hai hộ khác nhau, **không phải so mức đo** |
| "Cần kHz": Huchtkoetter trên BLUED chỉ xuống ~375 Hz ([nguồn](https://energyinformatics.springeropen.com/articles/10.1186/s42162-019-0096-9)) [FULL TEXT READ] các phần chính | Không ngoại suy xuống 1 Hz/15 s |
| Ba khảo sát dữ liệu chưa đọc; kho Trung Quốc, AI-Hub, IEEE DataPort chưa tìm kỹ | Viết "trong các tập đã rà" |
| ENERTALK: một nước, hộ liên quan hãng, không hè | Không suy ra Việt Nam |

## Kết luận

Điểm quyết định là **tín hiệu có cho nhìn thấy và nối đủ lượt chạy của một máy trước khi đặt tên hay không**. E0 trả lời rẻ và giữ kín 17 hộ. Đặt tên và cộng đồng để sau.
