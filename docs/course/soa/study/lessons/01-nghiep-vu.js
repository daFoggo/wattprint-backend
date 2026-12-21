/* Bài 01: problem, users and roles, the business rules the API enforces. */
WP.lesson({
  id: 'nghiep-vu', n: 1, group: 'Nền tảng', nav: 'Bài toán và nghiệp vụ', slides: [2, 6], req: 'Yêu cầu 1',
  title: 'Bài toán, người dùng và quy tắc nghiệp vụ',
  lead: 'Đề yêu cầu một bài toán thật, người dùng rõ ràng và ít nhất 5 quy tắc nghiệp vụ. Bài này chốt ba thứ đó, vì mọi phần kiến trúc phía sau đều để bảo vệ các quy tắc này.',
  html: `
<h2>Bài toán trong một câu</h2>
<p>Hóa đơn EVN chỉ cho <b>tổng</b> kWh của cả nhà. WattPrint chỉ cần công tơ tổng, dùng phần mềm tách điện ra từng thiết bị (<b>NILM</b>, non-intrusive load monitoring), tính tiền theo bậc giá và cảnh báo khi có gì bất thường.</p>
<div class="facts">
  <div><b>45.000</b><span>hộ được xem số theo ngày đã tự giảm điện (nguồn [1] trên slide 2)</span></div>
  <div><b>4–10 tr</b><span>chi phí gắn khoảng 10 ổ cắm đo, cách làm mà NILM thay thế</span></div>
  <div><b>4</b><span>việc phần mềm làm: tách thiết bị, tiền điện, cảnh báo, trợ lý Wappi</span></div>
</div>

<h2>Ai dùng và được làm gì</h2>
<p>Một nhà có nhiều người. Vai trò quyết định ai được sửa, ai chỉ xem. Phần lớn quy tắc nghiệp vụ xoay quanh ba vai trò này.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Vai trò</th><th>Được làm</th><th>Không được làm</th></tr></thead>
<tbody>
<tr><td><b>owner</b> chủ nhà</td><td>Mọi thứ: sửa hồ sơ nhà, mời và xóa thành viên</td><td>Xóa tài khoản khi nhà còn thành viên</td></tr>
<tr><td><b>member</b> thành viên</td><td>Xem và dùng; mức xem <code>full</code> hoặc <code>daily</code></td><td>Sửa nhà, mời người; mức <code>daily</code> không xem dữ liệu mịn hơn một ngày</td></tr>
<tr><td><b>viewer</b> người xem</td><td>Chỉ đọc. Khách demo vào bằng vai trò này trong 24 giờ</td><td>Mọi thao tác ghi</td></tr>
</tbody></table></div>

<h2>Dữ liệu đi thế nào</h2>
<ol class="steps">
<li><div><b>Thu thập và tách tải</b><p><code>replay</code> kiểm mỗi 5 s và ghi số đo theo nhịp của bộ dữ liệu vào <code>tb_reading</code> (TimescaleDB). Mỗi 60 s, <code>nilm</code> chạy mô hình PyTorch, ghi ước tính theo thiết bị.</p></div></li>
<li><div><b>Tính toán trong energy</b><p><code>api</code> phục vụ REST và SSE (máy chủ đẩy dữ liệu liên tục qua một kết nối HTTP) mỗi 3 s, tính tiền theo bậc giá EVN. <code>insight</code> kiểm bất thường mỗi 5 phút, kiểm ngưỡng mỗi phút, dự báo hằng ngày.</p></div></li>
<li><div><b>Tới người dùng</b><p>Dashboard đọc qua REST/SSE. Cảnh báo mới thành sự kiện <code>energy.alert.opened</code> qua RabbitMQ, <code>notification</code> gửi email hoặc FCM (thông báo đẩy của Google). Hỏi Wappi thì <code>copilot</code> gọi công cụ của <code>energy</code> và <code>text2sql</code>.</p></div></li>
</ol>

<h2>Quy tắc nào, mã lỗi gì</h2>
<p>Mỗi quy tắc gắn một mã HTTP và một <code>code</code> cố định trong thân lỗi. Ứng dụng đọc <code>code</code> để hiện đúng câu, không đoán từ chữ.</p>
<div class="cols">
  <div class="card"><h4><span class="tag c4">403</span>không có quyền</h4><p>Biết bạn là ai nhưng vai trò không đủ.</p></div>
  <div class="card"><h4><span class="tag c4">409</span>xung đột</h4><p>Yêu cầu hợp lệ nhưng trái với trạng thái hiện tại.</p></div>
  <div class="card"><h4><span class="tag c4">429</span>quá nhiều</h4><p>Gọi vượt giới hạn đếm theo người dùng hoặc địa chỉ.</p></div>
</div>
<p>Slide 6 chọn 5 trong 15 quy tắc. Đủ 15 quy tắc kèm mã lỗi ở <a href="#api">bài 05</a>.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>#</th><th>Quy tắc</th><th>Service</th><th>Phản hồi</th></tr></thead>
<tbody>
<tr><td>1</td><td>Một tài khoản chỉ thuộc một nhà</td><td><code>account</code></td><td><span class="tag c4">409</span> <code>already_has_home</code></td></tr>
<tr><td>5</td><td>Chỉ chủ nhà mời, xóa thành viên, sửa nhà, xóa lịch sử đo</td><td><code>account, energy</code></td><td><span class="tag c4">403</span> <code>home_owner_required</code></td></tr>
<tr><td>6</td><td>Người xem chỉ đọc</td><td><code>account, energy</code></td><td><span class="tag c4">403</span> <code>home_read_only</code></td></tr>
<tr><td>8</td><td>Chủ nhà không xóa tài khoản khi nhà còn thành viên</td><td><code>account</code></td><td><span class="tag c4">409</span> <code>home_has_members</code></td></tr>
<tr><td>14</td><td>Hỏi Wappi tối đa 20 câu mỗi phút</td><td><code>copilot</code></td><td><span class="tag c4">429</span> <code>copilot_rate_limited</code></td></tr>
</tbody></table></div>
<p class="src">báo cáo ch01, Bảng 1.2, dòng 1, 5, 6, 8, 14</p>
<p>Mời người (1, 2) và bắt đầu xóa tài khoản (8) cùng lấy một khóa PostgreSQL theo nhà, nên thành viên mới không lọt vào đúng lúc chủ nhà đang xóa tài khoản; lời mời khi đó nhận <span class="tag c4">409</span> <code>home_closing</code>.</p>
<p>Lời nói cho slide 2 ở <a href="#thuyet-trinh/3">bài 12</a>.</p>
<div class="callout"><span class="t">Ý cần nói</span><p>Quy tắc nằm trong service sở hữu dữ liệu, không nằm ở gateway. Gateway chỉ biết bạn là ai, thuộc nhà nào, vai trò gì (bài 03).</p></div>
`,
  qa: [
    { q: 'Quy tắc nghiệp vụ của nhóm là gì? Nêu 5 cái.', a: '<p>Mỗi tài khoản một nhà (409 <code>already_has_home</code>), chỉ chủ nhà sửa nhà (403 <code>home_owner_required</code>), người xem chỉ đọc (403 <code>home_read_only</code>), chủ nhà không xóa tài khoản khi còn thành viên (409 <code>home_has_members</code>), Wappi 20 câu mỗi phút (429 <code>copilot_rate_limited</code>). Báo cáo có 15 quy tắc (Bảng 1.2).</p>', who: 'Giang' },
    { q: 'Vì sao trả 409 mà không phải 400 khi chủ nhà xóa tài khoản lúc nhà còn người?', a: '<p>Request đúng cú pháp, nên không phải 400. Nó trái với trạng thái hiện tại của nhà (còn thành viên), đó đúng nghĩa của 409 Conflict. Xóa hết thành viên rồi gọi lại thì được.</p>', who: 'Hà' },
    { q: '403 khác 401 thế nào?', a: '<p>401: không biết bạn là ai (thiếu hoặc sai token), Envoy trả. 403: biết bạn là ai nhưng không đủ quyền, service nghiệp vụ trả. Ngoại lệ: tài khoản bị khóa thì account trả 403 <code>inactive_user</code> qua ext_authz ngay tại cổng.</p>', who: 'Hà' },
    { q: 'NILM là gì, nằm ở service nào?', a: '<p>Tách điện của từng thiết bị từ số đo của một công tơ tổng. Chạy trong <code>energy</code> (tiến trình <code>nilm</code>, PyTorch), mỗi 60 s.</p>', who: 'Giang' },
  ],
  quiz: [
    { q: 'Người xem (viewer) gửi PATCH sửa hồ sơ nhà. Ai trả lỗi, mã gì?', o: ['Envoy, 401', 'Envoy, 403', 'energy hoặc account, 403 <code>home_read_only</code>', 'account, 409'], a: 2, why: 'Token hợp lệ nên Envoy cho qua. Quyền ghi là luật nghiệp vụ, service sở hữu dữ liệu trả <b>403 home_read_only</b>.' },
    { q: 'Mã nào nghĩa là "yêu cầu hợp lệ nhưng trái trạng thái hiện tại"?', o: ['400', '403', '409', '422'], a: 2, why: '<b>409 Conflict</b>, ví dụ <code>already_has_home</code> hay <code>home_has_members</code>.' },
  ],
});
