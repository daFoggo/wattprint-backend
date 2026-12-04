# Intent: chuyển wattprint-agent vào wattprint-fastapi

Source: yêu cầu của chủ repo, 04/12/2026. Trạng thái: **đã duyệt 04/12/2026**.

## Vấn đề

Dịch vụ text2sql nằm ở repo và Compose project riêng. WattPrint gọi nó qua `host.docker.internal:11101`, nó kéo bản đọc ngược lại qua network ngoài `wattprint_default`. Hai bộ env, hai CI, hai bộ quy tắc cho agent.

## Kết quả cần có

Một repo, một lịch sử git (của fastapi), một Compose, một CI. text2sql là service thứ năm ở `services/text2sql/`, theo đúng quy ước chung như các service khác.

## Ràng buộc (chủ repo đã quyết)

- Sau khi chuyển, toàn bộ hệ thống chạy ổn định y như trước.
- Kiến trúc chuẩn, không chắp vá; mọi service đồng bộ hoàn toàn.
- Dọn sạch, không còn gì dư thừa.
- Dùng lại mã chung của fastapi ở mọi chỗ dùng được.
- Xóa git của agent, chỉ giữ git của fastapi. Không gộp lịch sử.
- Test kỹ, có số liệu trước và sau.
- Không khôi phục hay tạo lại tài liệu đã bị xóa.

## Quyết định (04/12/2026)

1. Không có dữ liệu agent cần giữ.
2. Bỏ `simulation/`, `data_lineage`, đồng bộ Superset, `own_knowledge`, `conversation`.
3. Không chạy bộ đánh giá LLM. Nghiệm thu bằng việc mọi server chạy được và luồng thật đi trọn.
4. Không xét tiêu chí môn học. Ưu tiên chuyển cho đúng.
5. Chủ repo tự xóa repo GitHub `daFoggo/wattprint-agent`.
