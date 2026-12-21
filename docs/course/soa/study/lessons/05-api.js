/* Bài 05: Thiết kế REST API. Every status, code and message in the simulator was read from the code:
 * services/account/account_service/utils/exceptions.py, services/account/account_service/services/members.py,
 * services/core/app/modules/home/{dependencies.py,utils/exceptions.py,services/home.py},
 * services/copilot/copilot_service/utils/exceptions.py, libs/wattprint_common/wattprint_common/{exceptions.py,outbound.py},
 * services/notification/notification_service/{routes,services}/notification.py. */
{
  WP.lesson({
    id: 'api', n: 5, group: 'Giao tiếp', nav: 'Thiết kế REST API',
    title: 'Thiết kế REST API: đường dẫn, mã HTTP, lỗi {code, detail}',
    slides: [6], req: 'Yêu cầu 3',
    lead: 'API là hợp đồng giữa ứng dụng khách và service. Một hợp đồng tốt thì đoán được: đường dẫn nhìn là biết tài nguyên, mã HTTP nói đúng chuyện gì xảy ra, và lỗi có một mã cố định để ứng dụng rẽ nhánh mà không phải đọc câu chữ.',
    html: `
<h2><span class="h">#</span>Quy ước chung của năm service</h2>
<p><b>REST</b> là cách đặt tên API quanh <b>tài nguyên</b> (danh từ) và dùng phương thức HTTP làm động từ. Ví dụ đời thường: nhà hàng có "thực đơn" (tài nguyên), bạn <i>xem</i> (GET), <i>gọi món</i> (POST), <i>đổi món</i> (PATCH), <i>hủy món</i> (DELETE).</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Quy ước</th><th>Trong WattPrint</th></tr></thead>
<tbody>
<tr><td>Đường dẫn</td><td><code>/api/v1/&lt;tài nguyên&gt;</code>, ví dụ <code>/api/v1/homes/current/members</code></td></tr>
<tr><td>Phương thức</td><td><code>GET</code> đọc · <code>POST</code> tạo hoặc khởi động · <code>PUT</code> thay thế · <code>PATCH</code> sửa một phần · <code>DELETE</code> xóa</td></tr>
<tr><td>Mã thành công</td><td><span class="tag ok">200</span> đọc, sửa xong · <span class="tag ok">201</span> tạo mới · <span class="tag ok">202</span> đã nhận, chưa xong · <span class="tag ok">204</span> xong, không có thân</td></tr>
<tr><td>Thân</td><td>JSON. Ba luồng dùng SSE: <code>/energy/stream</code>, <code>/copilot/chat</code>, <code>/copilot/actions/{id}/events</code></td></tr>
<tr><td>Tài liệu</td><td>Mỗi service sinh một tệp <b>OpenAPI 3.1</b> từ chính mã FastAPI. <code>test_openapi_contract.py</code> so tệp đã lưu với mã đang chạy, nên CI đỏ khi ai đổi route mà quên xuất lại</td></tr>
</tbody></table></div>
<p>Số thao tác qua cổng Envoy, đếm từ OpenAPI và không tính <code>/health</code>: <b>account 31, energy 31, copilot 15, notification 8</b>, tổng <b>85</b>. <code>text2sql</code> có <b>63</b> thao tác nhưng chỉ gọi nội bộ, không qua cổng.</p>

<h2><span class="h">#</span>Hình dạng response: thành công và lỗi</h2>
<p>Response thật của tài nguyên <b>thành viên của nhà</b> (account). Dòng xám là người gửi.</p>
<div class="duo">
<div class="code"><div class="h"><span>thành viên · <b class="ok">200 OK</b></span></div><pre>GET /api/v1/homes/current/members

[{<span class="s">"user_id"</span>: <span class="s">"3f2c…"</span>, <span class="s">"name"</span>: <span class="s">"Hà"</span>, <span class="s">"email"</span>: null,
  <span class="s">"role"</span>: <span class="s">"owner"</span>, <span class="s">"detail"</span>: <span class="s">"full"</span>}, …]</pre></div>
<div class="code"><div class="h"><span>chủ nhà · <b class="ok">201 Created</b></span></div><pre>POST /api/v1/homes/current/invites

{<span class="s">"code"</span>: <span class="s">"K7M2PQ9XAB"</span>,
 <span class="s">"expires_at"</span>: <span class="s">"2026-12-29T09:00:00Z"</span>}</pre></div>
<div class="code"><div class="h"><span>thành viên thường · <b class="bad">403 Forbidden</b></span></div><pre>POST /api/v1/homes/current/invites

{<span class="s">"code"</span>: <span class="s">"home_owner_required"</span>,
 <span class="s">"detail"</span>: <span class="s">"Only the home's owner can change it"</span>}</pre></div>
<div class="code"><div class="h"><span>chủ nhà · <b class="ok">204 No Content</b></span></div><pre>DELETE /api/v1/homes/current/members/3f2c…

(không có thân)</pre></div>
</div>
<ul>
<li><b>Thành công:</b> mã 2xx theo hành động, thân là <b>chính tài nguyên</b> (danh sách thành viên, mã mời vừa tạo), không bọc thêm lớp <code>{"data": …}</code>. <code>DELETE</code> trả 204 không có thân.</li>
<li><b>Lỗi:</b> mã 4xx/5xx, thân <b>luôn</b> có hai trường. Lỗi do cổng Envoy trả (429, 401, 503, 504) cũng cùng dạng này.</li>
</ul>
<p><code>code</code> ổn định để ứng dụng rẽ nhánh và hiện đúng thông báo. <code>detail</code> chỉ là câu giải thích cho lập trình viên. Trong code, lớp <code>AppError</code> mang mã HTTP, <code>code</code> và câu giải thích; mỗi quy tắc nghiệp vụ là một lớp con (<code>HomeHasMembersError</code>). Ý nghĩa mã HTTP thống nhất ở cả năm service:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Mã</th><th>Nghĩa</th><th>Ví dụ</th></tr></thead>
<tbody>
<tr><td><span class="tag c4">400</span></td><td>Giá trị sai dù dạng đúng</td><td><code>code_invalid</code>, <code>invalid_grant</code></td></tr>
<tr><td><span class="tag c4">401</span></td><td>Không biết bạn là ai</td><td>token thiếu, hết hạn, sai chữ ký</td></tr>
<tr><td><span class="tag c4">403</span></td><td>Biết bạn là ai nhưng <b>không có quyền</b></td><td><code>home_owner_required</code>, <code>home_read_only</code></td></tr>
<tr><td><span class="tag c4">404</span></td><td>Không có, hoặc không được để lộ là có</td><td><code>invite_invalid</code>, <code>member_not_found</code></td></tr>
<tr><td><span class="tag c4">409</span></td><td><b>Xung đột</b> với trạng thái hiện tại</td><td><code>already_has_home</code>, <code>home_has_members</code></td></tr>
<tr><td><span class="tag c4">413</span></td><td>Tệp gửi lên quá lớn</td><td><code>audio_too_large</code></td></tr>
<tr><td><span class="tag c4">422</span></td><td>Dữ liệu sai dạng</td><td>thiếu trường, sai kiểu; <code>code: validation_error</code></td></tr>
<tr><td><span class="tag c4">429</span></td><td>Gọi quá nhiều, kèm <code>Retry-After</code></td><td><code>invite_rate_limited</code>, <code>copilot_rate_limited</code></td></tr>
<tr><td><span class="tag c503">503</span></td><td>Phụ thuộc không trả lời, gọi lại sau</td><td><code>account_unavailable</code>, <code>database_unavailable</code></td></tr>
<tr><td><span class="tag c504">504</span></td><td>Phụ thuộc trả lời quá hạn</td><td><code>energy_timeout</code></td></tr>
</tbody></table></div>
<p class="src">báo cáo Bảng 3.3</p>
<div class="callout info"><span class="t">vì sao mã mời sai là 404</span><p>Mã sai, đã dùng và hết hạn đều trả <b>404 <code>invite_invalid</code></b>, không phải 403. Người đoán mã không phân biệt được "chưa từng có" với "đã hết hạn", nên không dò ra mã nào từng tồn tại.</p></div>

<h2><span class="h">#</span>15 quy tắc nghiệp vụ và vai trò</h2>
<p>Mỗi người thuộc tối đa một nhà. Vai trò <code>role</code> quyết định được <b>ghi</b> gì; mức <code>detail</code> quyết định được <b>xem</b> mịn đến đâu.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Vai trò</th><th>detail</th><th>Được</th><th>Không được</th></tr></thead>
<tbody>
<tr><td><code>owner</code></td><td>full</td><td>Xem hết, sửa nhà, mời và xóa thành viên</td><td>Xóa tài khoản khi còn thành viên</td></tr>
<tr><td><code>member</code></td><td>full</td><td>Xem theo giờ, đặt ngưỡng, hỏi Wappi</td><td>Sửa nhà, mời người</td></tr>
<tr><td><code>member</code></td><td>daily</td><td>Chỉ xem tổng theo ngày</td><td>Xem công suất theo giờ</td></tr>
<tr><td><code>viewer</code> (khách nhà mẫu)</td><td>full</td><td>Xem nhà mẫu</td><td>Ghi vào nhà, vào nhà thật</td></tr>
</tbody></table></div>
<div class="scroll"><table class="stack">
<thead><tr><th>#</th><th>Quy tắc</th><th>Service</th><th>Lỗi</th></tr></thead>
<tbody>
<tr><td>1</td><td>Một tài khoản chỉ thuộc một nhà</td><td>account</td><td>409 <code>already_has_home</code></td></tr>
<tr><td>2</td><td>Mã mời 10 ký tự, 7 ngày, dùng một lần</td><td>account</td><td>404 <code>invite_invalid</code></td></tr>
<tr><td>3</td><td>Thử mã mời tối đa 10 lần trong 15 phút</td><td>account</td><td>429 <code>invite_rate_limited</code></td></tr>
<tr><td>4</td><td>Khách không vào được nhà thật</td><td>account</td><td>403 <code>guest_cannot_join</code></td></tr>
<tr><td>5</td><td>Chỉ chủ nhà mời, xóa thành viên, sửa nhà, xóa lịch sử đo</td><td>account, energy</td><td>403 <code>home_owner_required</code></td></tr>
<tr><td>6</td><td>Người xem chỉ đọc</td><td>account, energy</td><td>403 <code>home_read_only</code></td></tr>
<tr><td>7</td><td>Thành viên <code>daily</code> không xem dữ liệu mịn hơn ngày</td><td>energy</td><td>403 <code>detail_restricted</code></td></tr>
<tr><td>8</td><td>Chủ nhà không xóa tài khoản khi còn thành viên</td><td>account</td><td>409 <code>home_has_members</code></td></tr>
<tr><td>9</td><td>Xóa tài khoản cần đăng nhập lại trong 300 s hoặc mã xác minh</td><td>account</td><td>403 <code>step_up_required</code></td></tr>
<tr><td>10</td><td>Tối đa 500 khách cùng lúc (100 Android); 20 khách mỗi phút cả hệ thống, 5 mỗi địa chỉ</td><td>account</td><td>503 <code>demo_full</code>, 429 <code>demo_rate_limited</code></td></tr>
<tr><td>11</td><td>Tối đa 10 ngưỡng theo dõi, không trùng, không đặt ngưỡng đã vượt</td><td>energy</td><td>409 <code>too_many</code>, <code>duplicate_watch</code>, <code>already_crossed</code></td></tr>
<tr><td>12</td><td>Mỗi người một kế hoạch tiết kiệm đang chạy</td><td>energy</td><td>409 <code>plan_exists</code></td></tr>
<tr><td>13</td><td>Gửi dữ liệu nhà cho AI ngoài phải được đồng ý</td><td>copilot</td><td>403 <code>consent_required</code></td></tr>
<tr><td>14</td><td>Hỏi Wappi tối đa 20 câu mỗi phút</td><td>copilot</td><td>429 <code>copilot_rate_limited</code></td></tr>
<tr><td>15</td><td>Thư thử chỉ gửi khi đồng ý nhận email</td><td>notification</td><td>409 <code>no_email_consent</code></td></tr>
</tbody></table></div>
<p class="src">báo cáo Bảng 1.1, 1.2 · slide 6 chọn năm quy tắc: 1, 5, 6, 8, 14</p>

<h2><span class="h">#</span>Gửi trùng: Idempotency-Key</h2>
<p>Mạng chập chờn, người dùng bấm hai lần, hoặc ServiceClient thử lại: cùng một <code>POST</code> có thể đến hai lần. Nếu mỗi lần tạo một thư thì người dùng nhận hai thư. <b>Idempotent</b> nghĩa là làm một lần hay nhiều lần cho cùng kết quả. <code>GET</code> tự nhiên idempotent; <code>POST</code> thì không, nên client gửi kèm header <code>Idempotency-Key</code> (một chuỗi riêng cho lần thao tác đó).</p>
<p>Service lưu khóa vào bảng <code>tb_idempotency</code> của chính nó. Gặp lại khóa cũ thì <b>trả lại kết quả lần trước, không làm lại</b>. Ba nơi dùng: <code>POST /notifications/test</code> (bắt buộc có khóa), các route xóa nội bộ mà saga gọi (khóa dạng <code>&lt;saga_id&gt;:&lt;service&gt;</code>), và các công cụ ghi mà copilot gọi ở energy.</p>

<h2><span class="h">▶</span>Mô phỏng: máy gửi request</h2>
<p>Chạy một trong ba kịch bản để xem request, response và mã lỗi. Muốn thử tình huống khác, chọn tab <b>Tự chọn tình huống</b>, chọn trong danh sách rồi bấm <b>Bắt đầu</b>.</p>
<div class="sim" data-sim="api" data-title="Request → Envoy → service: mã HTTP và {code, detail}"></div>

<h2><span class="h">▶</span>Thuyết trình slide 6</h2>
<div class="say"><div class="h"><span>Slide 6 · Thiết kế REST API · khoảng 1 phút 30</span><span>người nói: Hà (câu hỏi API: Trang)</span></div><div class="b">
<p><span class="cue">chỉ cột trái, 01 đến 03</span> Cả năm service theo cùng sáu quy ước. Đường dẫn là danh từ và có <code>v1</code>; phương thức là hành động; mã thành công nói kết quả: 201 là đã tạo, 202 là đã nhận nhưng còn chạy nền, 204 là xong và không có thân.</p>
<p><span class="cue">chỉ 04, 05</span> Lỗi ở đâu cũng một dạng: <code>code</code> để ứng dụng rẽ nhánh, <code>detail</code> cho lập trình viên, kể cả lỗi do cổng Envoy trả. Mã lỗi nói đúng nguyên nhân: 401 token sai, 403 không có quyền, 409 xung đột trạng thái, 422 dữ liệu sai dạng.</p>
<p><span class="cue">chỉ các khối bên phải, từ trên xuống</span> Đây là response thật của tài nguyên thành viên. GET trả 200, thân là chính danh sách, không bọc lớp <code>data</code>. Chủ nhà tạo mã mời: 201, thân là cái vừa tạo. Cùng request đó do thành viên thường gửi: 403 <code>home_owner_required</code>, quy tắc nghiệp vụ nằm trong service. DELETE xong trả 204, không có thân. Các quy tắc khác bên dưới cũng trả đúng dạng lỗi này.</p>
<p><span class="cue">chỉ 06</span> Mỗi service sinh một tệp OpenAPI 3.1 từ code; test hợp đồng so tệp với route đang chạy nên CI đỏ khi ai đổi route mà quên xuất lại. Tổng 85 thao tác qua cổng.</p>
</div></div>
`,
    sims: { api: mountApi },
    qa: [
      { q: 'Vì sao mã mời sai trả 404 chứ không phải 403 hay 400?', who: 'Trang', a: '<p>Mã sai, đã dùng và hết hạn đều trả cùng 404 <code>invite_invalid</code>. Người thử mã không phân biệt được "chưa từng tồn tại" với "đã hết hạn", nên không dò được mã nào từng có. Thêm nữa mỗi tài khoản chỉ thử tối đa 10 lần trong 15 phút (429 <code>invite_rate_limited</code>).</p>' },
      { q: 'Khác nhau giữa 403 và 409 trong dự án?', who: 'Trang', a: '<p>403: người gọi được nhận diện nhưng không có quyền, ví dụ thành viên mời người (<code>home_owner_required</code>). 409: bản thân thao tác hợp lệ nhưng xung đột với trạng thái hiện tại, ví dụ người đã có nhà lại nhận mã (<code>already_has_home</code>), hay chủ nhà xóa tài khoản khi còn thành viên (<code>home_has_members</code>). Gọi lại y hệt vẫn nhận lỗi đó cho tới khi trạng thái đổi.</p>' },
      { q: 'Vì sao viewer ghi vào nhà nhận home_read_only còn thành viên thường nhận home_owner_required?', who: 'Trang', a: '<p>Route sửa nhà dùng dependency <code>WritableMembership</code> chạy trước: viewer bị chặn ở đó với <code>home_read_only</code>. Qua được bước đó, service mới kiểm <code>role != "owner"</code> và trả <code>home_owner_required</code> cho member. Thứ tự này nằm trong code, không phải ngẫu nhiên.</p>' },
      { q: 'Idempotency-Key giải quyết vấn đề gì và lưu ở đâu?', who: 'Trang', a: '<p>Chống làm hai lần khi cùng một POST đến lặp (mạng chập chờn, bấm đúp, thử lại). Service lưu khóa vào bảng <code>tb_idempotency</code> của chính nó; gặp lại khóa thì trả kết quả lần trước. <code>POST /notifications/test</code> bắt buộc có khóa, thiếu thì 422. ServiceClient chỉ tự thử lại POST khi có khóa.</p>' },
      { q: 'Làm sao biết tài liệu API không lệch với code?', who: 'Trang', a: '<p>Mỗi service sinh OpenAPI 3.1 từ chính code FastAPI. <code>export_openapi.py</code> ghi các tệp vào <code>docs/course/soa/api</code>, và <code>tests/contract/test_openapi_contract.py</code> so tệp đã lưu với code đang chạy: đổi route mà quên xuất lại thì CI đỏ. Số 85 thao tác đếm từ các tệp này.</p>' },
      { q: 'Lỗi do Envoy sinh ra có cùng dạng với lỗi của service không?', who: 'Hà', a: '<p>Có. <code>local_reply_config</code> trong <code>envoy.yaml</code> đổi thân của 401, 503, 504, 429 thành <code>{code, detail}</code> với các code <code>invalid_credentials</code>, <code>gateway_unavailable</code>, <code>gateway_timeout</code>, <code>gateway_busy</code>. Ứng dụng khách chỉ xử lý một dạng lỗi.</p>' },
      { q: 'text2sql có 63 thao tác, sao không tính vào 85?', who: 'Hà', a: '<p>85 là số thao tác Envoy chuyển tới bốn service: 31 + 31 + 15 + 8. text2sql không có route nào ở Envoy, chỉ copilot và energy gọi nó nội bộ với khóa dịch vụ, nên 63 thao tác của nó (nhiều vì gồm cả phần quản trị agent) không tính vào API công khai.</p>' },
    ],
    quiz: [
      { q: 'Người đã là thành viên một nhà gửi <code>POST /homes/invites/accept</code> với mã đúng. Kết quả?', o: ['200, được chuyển sang nhà mới', '404 invite_invalid', '409 already_has_home', '403 home_owner_required'], a: 2, why: 'Mỗi tài khoản chỉ thuộc một nhà. Mã đúng nhưng trạng thái hiện tại xung đột nên là 409; transaction được rollback nên mã vẫn chưa dùng.' },
      { q: 'Vì sao mã mời hết hạn và mã chưa từng tồn tại cùng trả 404 <code>invite_invalid</code>?', o: ['Do lười viết hai lỗi', 'Để người thử mã không dò được mã nào từng tồn tại', 'Vì 404 nhanh hơn 403', 'Vì OpenAPI chỉ cho phép 404'], a: 1, why: 'Một lỗi chung không để lộ thông tin. Việc thử mã còn bị giới hạn 10 lần trong 15 phút.' },
      { q: 'Viewer của nhà mẫu gửi <code>PATCH /homes/current</code>. Kết quả?', o: ['403 home_read_only', '403 home_owner_required', '401 invalid_credentials', '409 home_closing'], a: 0, why: 'Dependency <code>WritableMembership</code> chặn viewer trước khi service kiểm chủ nhà. Member thường mới nhận <code>home_owner_required</code>.' },
      { q: 'Gửi lại <code>POST /notifications/test</code> với đúng <code>Idempotency-Key</code> cũ. Chuyện gì xảy ra?', o: ['Xếp thêm một thư nữa', 'Trả lại kết quả lần trước, không xếp thêm thư', '409 vì trùng khóa', '422 vì khóa đã dùng'], a: 1, why: 'Service tra khóa (bảng <code>tb_idempotency</code>) và trả thân đã lưu. Thiếu hẳn header mới là 422.' },
      { q: 'Thân lỗi chuẩn của API là gì?', o: ['{"error": "...", "message": "..."}', '{"code": "...", "detail": "..."}', '{"status": 409, "title": "..."}', 'Chuỗi văn bản thuần'], a: 1, why: '<code>code</code> ổn định cho ứng dụng rẽ nhánh, <code>detail</code> là câu giải thích. Lỗi của Envoy cũng được đổi về dạng này.' },
      { q: 'Số thao tác REST qua cổng Envoy của bốn service?', o: ['63', '85', '148', '31'], a: 1, why: '31 (account) + 31 (energy) + 15 (copilot) + 8 (notification) = 85. 63 là của text2sql, chỉ nội bộ.' },
    ],
  });

  function mountApi(host) {
    const GRID = { a: 'account', e: 'energy', c: 'copilot', n: 'notification' };
    const J = (code, detail) => JSON.stringify({ code, detail });
    // sit: who, svc, method, path, req (body or header text), status, res (body text), hdr, why
    const SIT = {
      read: { label: 'Chủ nhà xem tổng quan', who: 'owner full', svc: 'e', method: 'GET', path: '/api/v1/energy/overview', status: 200, res: '{ …Overview… }', why: 'Chủ nhà có quyền xem. Energy đọc database của nó và trả 200.' },
      patch_ok: { label: 'Chủ nhà đổi tên nhà', who: 'owner', svc: 'e', method: 'PATCH', path: '/api/v1/homes/current', req: '{"name":"Nhà mới"}', status: 200, res: '{"id":"…","name":"Nhà mới",…}', why: 'Chủ nhà được sửa nhà. PATCH chỉ gửi trường cần đổi; energy lưu rồi trả <b>200</b> kèm hồ sơ nhà mới.' },
      chat_ok: { label: 'Hỏi Wappi khi đã đồng ý', who: 'member đã đồng ý wappi', svc: 'c', method: 'POST', path: '/api/v1/copilot/chat', req: '{"message":"Tháng này tốn bao nhiêu?"}', status: 200, res: 'text/event-stream: từng đoạn câu trả lời', why: 'Đủ đồng ý, chưa quá 20 câu/phút. Copilot trả <b>200</b> rồi giữ kết nối, đẩy câu trả lời theo từng đoạn (SSE).' },
      del_ok: { label: 'Chủ nhà ở một mình xóa tài khoản', who: 'owner (đã xác minh lại)', svc: 'a', method: 'DELETE', path: '/api/v1/users/me', req: 'X-Step-Up: …', status: 204, res: '(không có thân)', why: 'Không còn thành viên khác, saga xóa chạy xong ngay nên trả <b>204</b>. Nếu còn bước chạy nền thì trả <b>202</b> kèm <code>saga_id</code> (bài 07).' },
      inv_owner: { label: 'Chủ nhà mời thành viên', who: 'owner', svc: 'a', method: 'POST', path: '/api/v1/homes/current/invites', status: 201, res: '{"code":"K7M2PQ9XAB","expires_at":"…sau 7 ngày"}', why: 'Chủ nhà qua kiểm <code>role == owner</code>. Tạo mới mã mời (10 ký tự, 7 ngày, dùng một lần) nên trả <b>201</b>.' },
      inv_member: { label: 'Thành viên thường cố mời', who: 'member', svc: 'a', method: 'POST', path: '/api/v1/homes/current/invites', status: 403, code: 'home_owner_required', detail: "Only the home's owner can change it", why: 'Account biết người này là member nhưng chỉ chủ nhà được mời: <b>403</b> (có danh tính, không có quyền).' },
      acc_ok: { label: 'Người mới nhận mã đúng', who: 'chưa có nhà', svc: 'a', method: 'POST', path: '/api/v1/homes/invites/accept', req: '{"code":"K7M2PQ9XAB"}', status: 200, res: '{ "role":"member", "detail":"daily", … }  (HomeRead)', why: 'Mã còn hạn và chưa dùng, người này chưa có nhà: vào nhà với vai trò <code>member</code>, mức <code>daily</code>.' },
      acc_has: { label: 'Đã có nhà mà nhận mã', who: 'member của nhà khác', svc: 'a', method: 'POST', path: '/api/v1/homes/invites/accept', req: '{"code":"K7M2PQ9XAB"}', status: 409, code: 'already_has_home', detail: 'This account already belongs to a home', why: 'Mã đúng nhưng trạng thái hiện tại không cho (mỗi người một nhà): <b>409</b>. Transaction rollback nên mã chưa bị tiêu.' },
      acc_bad: { label: 'Nhận mã sai hoặc đã dùng', who: 'bất kỳ', svc: 'a', method: 'POST', path: '/api/v1/homes/invites/accept', req: '{"code":"ZZZZZZZZZZ"}', status: 404, code: 'invite_invalid', detail: 'This code is wrong, used or out of date', why: 'Sai, đã dùng, hết hạn đều trả cùng <b>404</b>: người dò mã không biết mã nào từng có.' },
      acc_guest: { label: 'Khách demo cố vào nhà thật', who: 'khách (@guest.wattprint.local)', svc: 'a', method: 'POST', path: '/api/v1/homes/invites/accept', req: '{"code":"K7M2PQ9XAB"}', status: 403, code: 'guest_cannot_join', detail: 'A demo guest account is temporary: sign in with your own to join a home', why: 'Kiểm đầu tiên trong <code>accept_invite</code> (C1): khách bị chặn <b>403</b> trước cả khi xét mã.' },
      acc_rate: { label: 'Thử mã lần thứ 11 trong 15 phút', who: 'bất kỳ', svc: 'a', method: 'POST', path: '/api/v1/homes/invites/accept', req: '{"code":"…"}', status: 429, code: 'invite_rate_limited', detail: 'Too many tries, wait a quarter of an hour', hdr: 'Retry-After: 900', why: 'Mỗi tài khoản 10 lần mỗi 15 phút. Lần thứ 11 nhận <b>429</b> kèm <code>Retry-After: 900</code>.' },
      viewer: { label: 'Viewer sửa nhà', who: 'viewer', svc: 'e', method: 'PATCH', path: '/api/v1/homes/current', req: '{"name":"Nhà mới"}', status: 403, code: 'home_read_only', detail: 'This demo home is read-only', why: 'Dependency <code>WritableMembership</code> chạy trước và chặn viewer: <b>403 home_read_only</b>.' },
      member_patch: { label: 'Member thường sửa nhà', who: 'member full', svc: 'e', method: 'PATCH', path: '/api/v1/homes/current', req: '{"name":"Nhà mới"}', status: 403, code: 'home_owner_required', detail: "Only the home's owner can change it", why: 'Member qua dependency (không phải viewer) nhưng <code>update_home</code> kiểm <code>role != "owner"</code>: <b>403 home_owner_required</b>.' },
      daily: { label: 'Member daily xem theo giờ', who: 'member daily', svc: 'e', method: 'GET', path: '/api/v1/energy/activity', status: 403, code: 'detail_restricted', detail: "The home's owner lets you see days only", why: 'Dependency <code>DetailedMembership</code> chặn mức <code>daily</code>: <b>403 detail_restricted</b>.' },
      del_members: { label: 'Chủ nhà xóa tài khoản khi còn thành viên', who: 'owner (đã xác minh lại)', svc: 'a', method: 'DELETE', path: '/api/v1/users/me', req: 'X-Step-Up: …', status: 409, code: 'home_has_members', detail: 'Other people belong to this home; their data is not yours to erase', why: 'Đã qua step-up. Account đếm thành viên khác trong nhà (dưới khóa advisory), thấy còn người: <b>409</b>, chưa xóa gì.' },
      del_nostep: { label: 'Xóa tài khoản không xác minh lại', who: 'owner', svc: 'a', method: 'DELETE', path: '/api/v1/users/me', status: 403, code: 'step_up_required', detail: 'Fresh identity verification is required', why: 'Cần đăng nhập lại trong 300 s hoặc mã <code>X-Step-Up</code>: <b>403</b> trước mọi kiểm tra khác.' },
      wappi_rate: { label: 'Hỏi Wappi câu thứ 21 trong phút', who: 'member', svc: 'c', method: 'POST', path: '/api/v1/copilot/chat', req: '{"message":"…"}', status: 429, code: 'copilot_rate_limited', detail: 'Too many questions in a minute; try again shortly', hdr: 'Retry-After: 60', why: 'Copilot đếm theo người dùng, 20 câu mỗi phút. Đây là 429 của <b>service</b>, khác 429 <code>gateway_busy</code> của Envoy.' },
      consent: { label: 'Hỏi Wappi khi chưa đồng ý', who: 'member chưa đồng ý', svc: 'c', method: 'POST', path: '/api/v1/copilot/chat', req: '{"message":"…"}', status: 403, code: 'consent_required', detail: 'This needs your consent first', why: 'Dữ liệu nhà chỉ gửi cho mô hình AI ngoài khi người dùng đã đồng ý: <b>403</b>.' },
      idem_none: { label: 'Gửi thư thử, thiếu Idempotency-Key', who: 'member', svc: 'n', method: 'POST', path: '/api/v1/notifications/test', status: 422, res: '{"code":"validation_error","detail":[{"loc":["header","idempotency-key"],"msg":"Field required"}]}', why: 'Header bắt buộc. FastAPI báo <b>422</b>; <code>code</code> là <code>validation_error</code> và <code>detail</code> là danh sách lỗi.' },
      idem_1: { label: 'Gửi thư thử, lần đầu có khóa', who: 'member', svc: 'n', method: 'POST', path: '/api/v1/notifications/test', req: 'Idempotency-Key: k-001', status: 202, res: '{"id":"N-1","status":"PENDING"}', why: 'Chưa thấy khóa: xếp một thư vào hàng gửi, lưu khóa, trả <b>202</b> (đã nhận, chưa gửi xong).' },
      idem_2: { label: 'Gửi lặp, cùng Idempotency-Key', who: 'member', svc: 'n', method: 'POST', path: '/api/v1/notifications/test', req: 'Idempotency-Key: k-001', status: 202, res: '{"id":"N-1","status":"PENDING"}  (giống lần trước)', why: 'Khóa <code>k-001</code> đã có trong <code>tb_idempotency</code>: trả lại đúng kết quả cũ, <b>không xếp thêm thư</b>.' },
      noemail: { label: 'Gửi thư thử khi chưa đồng ý email', who: 'member', svc: 'n', method: 'POST', path: '/api/v1/notifications/test', req: 'Idempotency-Key: k-002', status: 409, code: 'no_email_consent', detail: 'Email consent is needed first', why: 'Người dùng chưa đồng ý nhận email: <b>409 no_email_consent</b>.' },
    };
    const OPTS = Object.keys(SIT).map(k => [k, SIT[k].label]);
    let panel, step = 0;
    const s = WP.sim(host, {
      w: 760, h: 250,
      nodes: [
        { id: 'cl', x: 10, y: 98, w: 100, h: 56, label: 'Ứng dụng', sub: 'Web / Android', kind: 'client' },
        { id: 'env', x: 170, y: 98, w: 100, h: 56, label: 'Envoy', sub: 'cổng', kind: 'gw' },
        { id: 'a', x: 400, y: 8, w: 130, h: 46, label: 'account', sub: '31 thao tác' },
        { id: 'e', x: 400, y: 68, w: 130, h: 46, label: 'energy', sub: '31 thao tác' },
        { id: 'c', x: 400, y: 128, w: 130, h: 46, label: 'copilot', sub: '15 thao tác' },
        { id: 'n', x: 400, y: 188, w: 130, h: 46, label: 'notification', sub: '8 thao tác' },
      ],
      edges: [{ a: 'cl', b: 'env' }, ...['a', 'e', 'c', 'n'].map(x => ({ a: 'env', b: x }))],
      toggles: [{ id: 'sit', label: 'tình huống', value: 'read', options: OPTS }],
      controls: [
        { label: 'Luồng bình thường', desc: 'Đúng quy tắc thì nhận mã 2xx: đọc 200, đổi tên nhà 200, mời 201, nhận mã 200, hỏi Wappi 200 (SSE), xóa tài khoản 204.', run: () => seq(['read', 'patch_ok', 'inv_owner', 'acc_ok', 'chat_ok', 'del_ok']) },
        { label: 'Mời và nhận mã', desc: 'Thành viên mời (403), chủ nhà mời (201), người đã có nhà nhận (409), mã sai (404).', run: () => seq(['inv_member', 'inv_owner', 'acc_has', 'acc_bad']) },
        { label: 'Viewer, khách, daily', desc: 'Ba kiểu 403 khác nhau và vì sao mỗi cái có code riêng.', run: () => seq(['viewer', 'acc_guest', 'daily']) },
        { label: 'Gửi lặp Idempotency-Key', desc: 'Thiếu khóa (422), có khóa (202), gửi lại cùng khóa (202, không thư thứ hai).', run: () => seq(['idem_none', 'idem_1', 'idem_2']) },
        { label: 'Tự chọn tình huống', adv: true, desc: 'Gửi đúng tình huống đang chọn ở mục Tự thử.', run: () => seq([s.opt('sit')]) },
      ],
      onReset: () => { step = 0; if (panel) paint(); },
      intro: 'Chọn một kịch bản, rồi bấm Bước tiếp để xem request đi và response về.',
      foot: 'Mã, code và detail lấy từ lớp lỗi trong code (utils/exceptions.py) của từng service.',
    });
    panel = document.createElement('div');
    host.querySelector('.stage').after(panel);
    const rows = [];
    function paint() {
      if (!step) rows.length = 0;
      panel.innerHTML = `<div style="border-top:1px solid var(--line);padding:10px 14px;display:grid;gap:10px">${rows.length ? rows.join('') : '<div class="mono" style="color:var(--muted);font-size:12px">request và response sẽ hiện ở đây</div>'}</div>`;
    }
    function entry(t, o) {
      const cls = o.status < 300 ? 'ok' : o.status < 500 ? 'c4' : 'c503';
      const body = o.res || J(o.code, o.detail);
      return `<div class="mono" style="font-size:12.5px;border:1px solid var(--line2);overflow:hidden">
        <div style="padding:6px 10px;background:var(--sunk)"><b>${o.method}</b> ${o.path}${o.req ? ` <span style="color:var(--muted)">· ${o.req.replace(/</g, '&lt;')}</span>` : ''} <span style="color:var(--muted)">· ${o.who}</span></div>
        <div style="padding:6px 10px"><span class="tag ${cls}">${o.status}</span>${o.hdr ? ` <span style="color:var(--muted)">${o.hdr}</span>` : ''} <span style="word-break:break-all">${body.replace(/</g, '&lt;')}</span></div></div>`;
    }

    async function one(k) {
      const o = SIT[k], n = ++step;
      ['cl', 'env', 'a', 'e', 'c', 'n'].forEach(i => s.state(i, ''));
      s.state('cl', 'active');
      s.say(`<b>${o.label}.</b> Người gửi: ${o.who}. Request: <code>${o.method} ${o.path}</code>${o.req ? ` (${o.req.replace(/</g, '&lt;')})` : ''}.`);
      s.log(`→ ${o.method} ${o.path}${o.req ? '  ' + o.req : ''}`, 't');
      await s.send('cl', 'env', { ms: 520 });
      s.state('env', 'ok');
      await s.send('env', o.svc, { ms: 560, label: GRID[o.svc] });
      s.state(o.svc, o.status < 300 ? 'ok' : o.status < 500 ? 'warn' : 'err');
      s.say(o.why);
      s.log(`${GRID[o.svc]}: ${o.status}${o.code ? ' ' + o.code : ''}`, o.status < 300 ? 'ok' : 'warn');
      await s.wait(350);
      const col = o.status < 300 ? 'ok' : 'err';
      await s.send(o.svc, 'env', { color: col, label: String(o.status), ms: 520 });
      await s.send('env', 'cl', { color: col, label: String(o.status), ms: 520 });
      s.log(`← ${o.status} ${o.res || J(o.code, o.detail)}`, o.status < 300 ? 'ok' : 'err');
      rows.push(entry(n, o)); paint();
    }
    async function seq(list) { step = 0; rows.length = 0; for (const k of list) await one(k); s.say('Xong. Nhìn khung bên dưới: mỗi lỗi có <code>code</code> cố định để ứng dụng rẽ nhánh, còn <code>detail</code> chỉ là câu giải thích.'); }
    paint();
  }
}
