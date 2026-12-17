# Phase 2 backend: kế hoạch tiết kiệm và phản hồi cảnh báo

Lane L (core, copilot, notification và contract chung). Base của review: `a1e881c`.

## Đã làm

| Phần | Thay đổi |
|---|---|
| Core tools | `start_plan` (T2: server dựng lại action từ `device_forecasts`, `start_on` = hôm nay, model chỉ đưa id), `plan_progress` (T0, widget `plan_progress` mang `id` để mở `plan.record`), `stop_plan` (chỉ dừng plan mà thẻ đã nêu qua `plan_id`), `alert_feedback` (ghi `not_anomaly`), `alerts` trả thêm `alert_id`. Cờ `discard` chỉ có ở `ToolIn`, model không đặt được |
| Insight | `progress(plan, today)` dùng chung cho tool và tổng kết tuần: cộng các ngày đã đóng băng, dải 2σ√n, kết luận `saving`/`more`/`early` như trang plan web, VND theo giá mà action đã được định |
| Copilot | Draft cho `start_plan`, `stop_plan`, `alert_feedback`. Undo `start_plan` trong 10 phút gọi `stop_plan` với `discard`. Sau khi `start_plan` thành công, kết quả kèm `follow_up` là một đề xuất mới. Thêm luật prompt cho luồng "lập kế hoạch tiết kiệm", câu "giữ hoá đơn dưới 800k" và phản hồi cảnh báo |
| Contract | `ActionResult.follow_up: Action \| None`, snapshot `contract.schema.json` đã sinh lại |
| Notification | Tổng kết tuần gọi `weekly-summary?user_id=`; core thêm khối `plan` khi người đó có plan đang chạy; `weekly_summary_text` thêm một dòng tiến độ |

## Quyết định

- **Ngân sách sau khi bắt đầu plan dùng `bill_vnd`, không dùng `forecast_vnd`.** Lý do: dự báo cuối kỳ chưa tính plan, nên lúc bắt đầu nó luôn cao hơn "dự báo trừ phần tiết kiệm". Một watch `forecast_vnd gt (dự báo − tiết kiệm)` lặp lại sẽ báo ngay ở lần kiểm đầu tiên. Watch `bill_vnd gt (dự báo − tiết kiệm)` chỉ báo khi tiền điện thật của kỳ vượt mức plan nhắm tới, và `ends_on` là ngày plan kết thúc. Câu người dùng tự đặt ngân sách ("giữ hoá đơn dưới 800k") vẫn là `forecast_vnd gt 800000`, theo research.md 2.4. Nếu sai: chủ project đổi một dòng trong `actions._budget`.
- **`follow_up` là trường có kiểu trong `ActionResult`**, không nhét vào `result`. Đề xuất mới được lưu cùng câu trả lời, nên lịch sử hiện nó và confirm/cancel theo id như mọi đề xuất. Một lần confirm chỉ ghi một thứ (spec D7).
- **Undo `start_plan` cũng huỷ đề xuất ngân sách còn đang chờ**, vì đặt ngân sách cho một plan đã bị xoá thì không còn nghĩa.
- **Feedback cảnh báo chỉ ghi `not_anomaly`.** Thẻ nói rõ "cả nhà" và "không hoàn tác được", đúng như research.md yêu cầu. Verdict `useful` không làm thay đổi độ nhạy nên không cần đi qua Wappi.
- **Dòng plan trong tổng kết tuần là theo từng người**: plan thuộc về một người, nên notification gửi `user_id` và core chỉ thêm khối `plan` cho đúng người đó.

## Kiểm live trên dev stack (2026-12-18)

Qua Envoy với token thật của tài khoản demo đã seed `refit.house2@wattprint.local` (owner), model thật qua OpenRouter. Script: `wappi_plan_e2e.py` (tạm, ngoài repo).

| Bước | Kết quả |
|---|---|
| "Lập kế hoạch tiết kiệm… bắt đầu luôn" | các bước `device_forecast → propose_plan → start_plan`; thẻ "Đến 31/12, tiết kiệm khoảng 5,62 kWh ≈ 20.975 đ" |
| Confirm | `succeeded`, target `plan.record{id}`, resources `["plan"]`, undo đến +10 phút; `follow_up` = `create_watch bill_vnd gt 1.236.000 đ`, `ends_on` 31/12, tiêu đề "Đặt ngân sách"; `GET /insights/plans/current` 200 |
| "Kế hoạch… đang thế nào?" | bước `plan_progress`, widget `plan_progress`, câu trả lời "mới bắt đầu… còn 14 ngày" |
| Undo | `undone`, `discarded: true`, plan current 404, dòng plan đã bị xoá; confirm đề xuất ngân sách sau đó trả 409 |
| Bắt đầu lại rồi "Dừng kế hoạch" | thẻ `stop_plan` "Đang chạy đến 31/12 → Đã dừng", ghi chú "Không hoàn tác được."; câu nói "ừ dừng đi" qua classify-reply trả `needs_tap`; bấm confirm `succeeded` và `undo: null`; gọi undo trả 409 |

Dọn dẹp: đã xoá plan đã dừng, 4 khoá `tb_idempotency` của các action này và 3 hội thoại. Không có watch nào được tạo, dữ liệu seed không bị đổi. Bản ghi outbound tới OpenRouter được giữ lại vì là sổ kiểm toán.

## Kiểm tự động

- Core: `test_tools_plan.py` (mới), `test_tools_internal.py`, `test_internal_routes.py`.
- Copilot: `test_copilot_actions.py`, phần Phase 2.
- Notification: `test_templates.py`, `test_sending.py`.
- Contract: `tests/contract`, gồm cả việc copilot đọc đúng câu "không tìm thấy" của energy.
- Kết quả: 471 passed. Lỗi duy nhất là `test_schema_snapshot_is_current`: container api không mount `docs/`, nên snapshot được so bằng tay và khớp (`cmp`).

## Review

Ngân sách: R1 đầy đủ, thêm tối đa 2 vòng scoped nếu còn finding Must hoặc Should.

| Vòng | Model | Package | Kết quả |
|---|---|---|---|
| R1 full | Opus (`sdlc:reviewer`) | `review-package.mjs a1e881c`, Snapshot `f8dd90ba48fc076200bffabf2973f029c8a75b33` | ship; must 0, should 0, minor 2 |

R1 không có Must hay Should nên không cần R2. Hai Minor đã sửa trong một lượt, test viết trước:

1. `stop_plan_tool` từng gọi `stop_plan(session, user, home)` sau khi khoá row. Hàm đó tìm lại plan đang chạy, nên nếu trong lúc đó người dùng dừng plan trên web rồi bắt đầu plan mới, plan mới sẽ bị dừng. Giờ tool dừng chính row đã khoá, và trả "không có plan" khi row đó không còn active. Test `test_stop_acts_on_the_row_it_locked_never_a_newer_plan` fail trước khi sửa, pass sau khi sửa.
2. Hai nhánh copilot chưa có test:
   - Undo một plan đã bị dừng ở nơi khác thì kết thúc `undone`.
   - Đề xuất ngân sách bị energy từ chối thì plan vẫn chạy và không có `follow_up`.

   Đã thêm hai test, cả hai pass.

Các điểm R1 không xét: ngân sách dùng `bill_vnd` là quyết định đã ghi ở trên. Đề xuất ngân sách gắn luôn vào kết quả confirm, không phải chip bấm thêm một lần; client hiện nó thành thẻ thứ hai. Watch ngân sách đã confirm vẫn chạy nếu sau đó plan bị undo, vì đó là một ghi riêng đã được xác nhận.
