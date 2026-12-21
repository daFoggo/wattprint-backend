/* Bài 02: Phân rã service. Nguồn: report/ch02-kien-truc.md (Bảng 2.1 đến 2.3), docker-compose.yml,
 * services/account/account_service/services/clients.py, libs/wattprint_common/wattprint_common/identity.py. */
{
  WP.lesson({
    id: 'kien-truc', n: 2, group: 'Kiến trúc', nav: 'Phân rã service',
    title: 'Từ một khối thành năm service',
    slides: [3, 4],
    lead: 'Bản đầu của WattPrint là một API với một database. Nhóm tách nó thành năm service, mỗi service có mã, tiến trình và database riêng. Bài này giải thích tách theo tiêu chí nào, mỗi service giữ gì, và vì sao ranh giới đó được máy kiểm chứ không chỉ ghi trong tài liệu.',
    html: `
<h2><span class="h">#</span>Vì sao không để một khối</h2>
<p>Một ứng dụng chạy thành một tiến trình, một database, gọi là <b>monolith</b> (khối đơn). Nó đơn giản và nhanh lúc đầu. Nhưng mọi phần dùng chung tài nguyên: một phần chậm hoặc hỏng là cả khối chậm hoặc hỏng.</p>
<div class="analogy"><b>Ví dụ đời thường</b> Một quán có một bếp duy nhất nấu cho cả phở, cơm và nước. Bếp tắc thì quán đóng cửa. Khu ẩm thực nhiều quầy thì khác: quầy cơm cháy chỉ đóng quầy cơm. Đó là ý của <b>kiến trúc hướng dịch vụ</b> (SOA): mỗi quầy là một <b>service</b> có việc rõ ràng, bếp riêng, và nói chuyện với quầy khác qua một giao diện đã thỏa thuận.</div>
<p>Nhóm không tách theo bảng hay theo màn hình. Nhóm tách theo <b>dữ liệu</b> và theo <b>cách mỗi phần chịu tải</b>:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Service</th><th>Lý do tách</th></tr></thead>
<tbody>
<tr><td><code>account</code></td><td>Mọi request đều cần hỏi "người này là ai, thuộc nhà nào". Envoy hỏi một lần, các service khác không tự đọc bảng thành viên</td></tr>
<tr><td><code>energy</code></td><td>Giữ chung vì tiền điện, tách tải (NILM), dự báo và cảnh báo đều dùng <b>cùng một dữ liệu</b>: số đo công tơ, khoảng 10 nghìn số đo mỗi nhà mỗi ngày. Tách bốn việc này thành bốn service thì mỗi service phải có bản sao số đo trong database riêng. Nên energy là một service, một database, chạy bốn tiến trình (<code>api</code>, <code>insight</code>, <code>nilm</code>, <code>replay</code>)</td></tr>
<tr><td><code>copilot</code></td><td>Độ trễ phụ thuộc mô hình ngôn ngữ bên ngoài, có lượt chat dài hàng chục giây. Wappi chậm thì bảng điều khiển vẫn chạy</td></tr>
<tr><td><code>notification</code></td><td>Bản cũ gửi thư SMTP ngay trong giao dịch, giữ khóa dòng tới 20 giây. Nay chỉ ghi hàng gửi, gửi ở ngoài giao dịch</td></tr>
<tr><td><code>text2sql</code></td><td>Chạy câu SQL do AI sinh ra, nên chạy trên bản đọc riêng với role chỉ đọc, không làm nặng TimescaleDB của energy</td></tr>
</tbody></table></div>
<p class="src">báo cáo 2.3 · slide 4, thẻ "vì sao tách từ monolith"</p>

<h2><span class="h">#</span>Năm service, mỗi service một việc</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Service</th><th>Việc chính</th><th>Bảng sở hữu</th><th>Database</th><th>API</th></tr></thead>
<tbody>
<tr><td><b>account</b></td><td>Người dùng, đồng ý, thành viên, mã mời, khách demo, saga xóa tài khoản, trả lời <code>ext_authz</code> cho Envoy</td><td><code>tb_users</code>, <code>tb_consent</code>, <code>tb_home_member</code>, <code>tb_home_invite</code>, <code>tb_deletion_saga</code></td><td><code>account-db</code> PostgreSQL 18</td><td>31</td></tr>
<tr><td><b>energy</b> (mã ở <code>services/core</code>)</td><td>Hồ sơ nhà, nhận số đo, tách tải NILM, bảng điều khiển, tiền điện, dự báo, cảnh báo</td><td><code>tb_home</code>, <code>tb_meter</code>, <code>tb_reading</code>, <code>tb_bill</code>, <code>tb_alert</code>, <code>tb_watch</code></td><td><code>db</code> TimescaleDB</td><td>31</td></tr>
<tr><td><b>copilot</b></td><td>Hội thoại Wappi (SSE), gọi công cụ, thẻ hành động, giọng nói</td><td><code>ai_conversation</code>, <code>ai_message</code>, <code>ai_action</code>, <code>tb_chunk</code></td><td><code>copilot-db</code> + pgvector</td><td>15</td></tr>
<tr><td><b>notification</b></td><td>Tùy chọn nhận tin, hàng gửi email, FCM, Telegram</td><td><code>tb_preference</code>, <code>tb_notification</code>, <code>tb_device_token</code></td><td><code>notification-db</code></td><td>8</td></tr>
<tr><td><b>text2sql</b></td><td>Sinh và chạy SQL an toàn, giới hạn theo nhà</td><td>schema <code>analytics</code> (bản đọc), Qdrant</td><td><code>text2sql-db</code> + Qdrant</td><td>63, chỉ nội bộ</td></tr>
</tbody></table></div>
<p class="src">báo cáo Bảng 2.1</p>
<div class="callout"><span class="t">nhớ</span><p>Có 5 service nhưng Envoy chỉ chuyển 85 thao tác tới bốn service đầu (31 + 31 + 15 + 8). <code>text2sql</code> có 63 thao tác nhưng không có route nào ở cổng.</p></div>

<h2><span class="h">#</span>Bên trong một service: API, PUB, SUB, JOB, CALL</h2>
<p>Mỗi ô nhỏ trong khung service ở slide 4 là một <b>phần đang chạy</b> của service đó. Nhãn trước tên ô cho biết phần ấy làm việc với bên ngoài theo cách nào:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Nhãn</th><th>Là gì</th><th>Ai gọi, khi nào</th><th>Ví dụ trên slide</th></tr></thead>
<tbody>
<tr><td><b>API</b></td><td>Cửa nhận request HTTP (REST, SSE)</td><td>Client gọi qua Envoy và chờ trả lời: <b>đồng bộ</b></td><td>REST API của account, copilot, notification; <code>api</code> của energy</td></tr>
<tr><td><b>PUB</b></td><td>Phát sự kiện (publish): ghi vào bảng outbox cùng giao dịch, một vòng nền đẩy lên RabbitMQ</td><td>Tự chạy sau khi dữ liệu đổi, không ai chờ: <b>bất đồng bộ</b></td><td>account phát <code>account.member.*</code> và <code>account.guest.expired</code>; energy (<code>api</code> và <code>insight</code>, mỗi tiến trình tự đẩy outbox của mình) phát cảnh báo; copilot phát <code>copilot.*</code></td></tr>
<tr><td><b>SUB</b></td><td>Nhận sự kiện (subscribe): đọc queue riêng của mình, ghi inbox để bỏ bản trùng</td><td>RabbitMQ giao tin tới: <b>bất đồng bộ</b></td><td>notification nghe 5 queue; copilot nghe member, guest và alert</td></tr>
<tr><td><b>JOB</b></td><td>Việc chạy nền theo vòng lặp hoặc lịch, không do request nào gọi</td><td>Tự chạy theo giờ hoặc chu kỳ</td><td><code>insight</code>, <code>nilm</code>, <code>replay</code>; Saga sweeper; Sender; Weekly</td></tr>
<tr><td><b>CALL</b></td><td>Phần gọi sang service khác qua HTTP (ServiceClient hoặc admin API)</td><td>Service này là <b>bên gọi</b>, chờ trả lời</td><td>copilot gọi energy, text2sql; account gọi Keycloak admin và ba service trong saga xóa; energy hỏi account về thành viên; Sender và Weekly của notification hỏi account, energy; worker của text2sql kéo dữ liệu từ energy</td></tr>
</tbody></table></div>
<p>Đọc slide theo ba đường: <b>đồng bộ</b> (client → Envoy → API, hoặc CALL sang service khác), <b>bất đồng bộ</b> (PUB → RabbitMQ → SUB), <b>chạy nền</b> (JOB). Nhãn PUB, SUB tô xanh giống thanh RabbitMQ để thấy chúng nối với nhau.</p>

<h3>Mỗi ô có phải một container không?</h3>
<p><b>Không.</b> Phần lớn các ô chạy <b>chung một tiến trình</b> với API. Khi service khởi động, hàm <code>lifespan</code> trong <code>main.py</code> bật chúng thành tác vụ nền (asyncio) cạnh web server. Chỉ có hai service tách thành nhiều container:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Service</th><th>Container</th><th>Các ô chạy ở đâu</th></tr></thead>
<tbody>
<tr><td>account, copilot, notification</td><td>1</td><td>Một tiến trình uvicorn. Outbox, Consumer, Sweeper, Sender, Weekly là tác vụ nền trong <code>lifespan</code></td></tr>
<tr><td>energy</td><td>4: <code>api</code>, <code>insight</code>, <code>nilm</code>, <code>replay</code></td><td>Cùng mã <code>services/core</code>, mỗi container chạy một lệnh khác nhau. <code>nilm</code> dùng image riêng có torch</td></tr>
<tr><td>text2sql</td><td>2: <code>text2sql</code>, <code>text2sql-worker</code></td><td>Cùng image; worker kéo dữ liệu vào bản đọc, api trả lời câu hỏi</td></tr>
</tbody></table></div>

<h3>Vì sao energy và text2sql tách container, còn các service khác thì không</h3>
<p>Một việc được tách ra container riêng khi nó <b>nặng</b> hoặc <b>sống theo nhịp khác</b> với API:</p>
<ul>
<li><code>nilm</code> chạy mô hình torch trên CPU để tách tải. Để chung, một lượt tính sẽ làm API chậm. Nó cũng cần image nặng có torch mà API không cần.</li>
<li><code>insight</code> tính tiền điện, dự báo, cảnh báo theo chu kỳ cho mọi nhà. <code>replay</code> phát số đo giả lập mỗi 5 s. Đây là việc nền, không phải trả lời request.</li>
<li><code>text2sql-worker</code> chép dữ liệu sang bản đọc. Việc chép không được làm chậm câu trả lời.</li>
<li>Tách ra thì container đó chết hoặc khởi động lại mà <code>api</code> vẫn trả lời. Container nào cũng xem được log riêng và tăng số bản riêng.</li>
</ul>
<p>Các vòng nền của account, copilot, notification thì <b>nhẹ</b>: chủ yếu chờ I/O như đọc bảng outbox, chờ tin RabbitMQ, gửi email. Chạy chung tiến trình thì gọn hơn mà không tốn gì.</p>
<div class="callout"><span class="t">nhớ</span><p>Service là ranh giới <b>dữ liệu và nghiệp vụ</b>: một database, một nhóm API. Container là đơn vị <b>chạy</b>. Một service có thể chạy trong một hay nhiều container, nhưng các container ấy vẫn chung một database của service đó.</p></div>

<h2><span class="h">#</span>Mỗi service một database</h2>
<p>Tách tiến trình mà vẫn chung một database thì chưa tách gì: sửa bảng ở service này vẫn làm vỡ service kia. Vì vậy mẫu <b>database per service</b>: mỗi service sở hữu dữ liệu của mình, người khác muốn dữ liệu thì <b>hỏi qua API</b>, không đọc thẳng bảng. Mỗi vùng dữ liệu và nghiệp vụ như vậy gọi là một <b>bounded context</b> (ngữ cảnh có ranh giới): <code>account</code> hiểu "thành viên" là gì, <code>energy</code> hiểu "số đo" là gì, và hai bên không dùng chung mô hình.</p>
<p>Ranh giới được giữ bằng ba cơ chế, không chỉ bằng thỏa thuận:</p>
<ol class="steps">
<li><div><b>CI kiểm bằng máy</b><p>Script <code>check_ownership.py</code> quét khóa ngoại, câu SQL và lệnh import giữa các service. Kết quả hiện tại là 0 khóa ngoại chéo, 0 câu SQL chéo, 0 import chéo. CI chạy ở mỗi lần đẩy lên <code>main</code> và mỗi pull request.</p></div></li>
<li><div><b>Hai role database</b><p>Lúc khởi động, service chạy migration bằng role chủ sở hữu. Khi phục vụ request, nó dùng role <code>*_app</code> chỉ có quyền đọc ghi dòng. Tiến trình HTTP không sửa được cấu trúc bảng.</p></div></li>
<li><div><b>Không dùng khóa ngoại để dọn dữ liệu</b><p>Khi người dùng bị xóa hoặc rời nhà, dữ liệu ở service khác được dọn bằng saga hoặc sự kiện (bài 07, 08).</p></div></li>
</ol>
<p>Các service dùng chung gói <code>libs/wattprint_common</code> (ServiceClient, khung sự kiện, lớp lỗi), nhưng gói này không chứa quy tắc nghiệp vụ hay model của service nào.</p>
<div class="code" data-copy><div class="h"><span>services/account/account_service/services/clients.py · rút gọn</span></div><pre><span class="c"># account cần hồ sơ nhà của energy: gọi API nội bộ, kèm khóa dịch vụ</span>
<span class="k">def</span> energy() -&gt; ServiceClient:
    <span class="k">return</span> ServiceClient(<span class="s">"energy"</span>, settings.energy_url,
        headers={<span class="s">"X-Service-Key"</span>: settings.internal_service_key}, ...)

<span class="c"># libs/wattprint_common/identity.py: bên nhận kiểm khóa trước mọi route /internal</span>
<span class="k">def</span> _service_key(request):
    <span class="k">if</span> <span class="k">not</span> hmac.compare_digest(key, settings.internal_service_key):
        <span class="k">raise</span> ServiceKeyError          <span class="c"># 403 service_key_invalid</span></pre></div>

<h2><span class="h">▶</span>Mô phỏng: đi qua kiến trúc</h2>
<p>Chọn một kịch bản rồi bấm <b>Bước tiếp</b> để xem dữ liệu đi đâu. Chú ý đường nào có và đường nào cố ý không có.</p>
<div class="sim" data-sim="arch" data-title="Năm service, mỗi service một database"></div>

<h2><span class="h">#</span>Công nghệ dùng (slide 3)</h2>
<p>Phiên bản lấy từ <code>uv.lock</code> và <code>docker-compose.yml</code>. Mỗi công nghệ chỉ cần nhớ "dùng để làm gì".</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Nhóm</th><th>Công nghệ</th><th>Dùng để</th></tr></thead>
<tbody>
<tr><td>Service và API</td><td>Python 3.14</td><td>Ngôn ngữ chung cho cả năm service, dùng chung công cụ test và gói chung</td></tr>
<tr><td>Service và API</td><td>FastAPI 0.162</td><td>Viết API REST và SSE</td></tr>
<tr><td>Service và API</td><td>Pydantic 2.14</td><td>Kiểm đầu vào và sinh OpenAPI</td></tr>
<tr><td>Service và API</td><td>SQLAlchemy 2.1, Alembic 1.20</td><td>Truy cập database và migration riêng từng service</td></tr>
<tr><td>Service và API</td><td>httpx 0.28</td><td>Nền của ServiceClient</td></tr>
<tr><td>Hạ tầng</td><td>Envoy 1.34.1</td><td>API Gateway, cổng vào duy nhất</td></tr>
<tr><td>Hạ tầng</td><td>Keycloak 26.4.7</td><td>Đăng nhập và phát JWT</td></tr>
<tr><td>Hạ tầng</td><td>RabbitMQ 4 (aio-pika 10.2)</td><td>Chuyển sự kiện giữa các service</td></tr>
<tr><td>Hạ tầng</td><td>Docker Compose</td><td>Chạy 22 container bằng một lệnh</td></tr>
<tr><td>Hạ tầng</td><td>GitHub Actions, Newman</td><td>CI ba job và kiểm thử API</td></tr>
<tr><td>Dữ liệu</td><td>PostgreSQL 18</td><td>Database của account, notification, text2sql</td></tr>
<tr><td>Dữ liệu</td><td>TimescaleDB 2.31</td><td>Chuỗi thời gian số đo của energy</td></tr>
<tr><td>Dữ liệu</td><td>pgvector</td><td>Tìm kiếm vector cho Wappi</td></tr>
<tr><td>Dữ liệu</td><td>Qdrant 1.20.1</td><td>Kho vector của text2sql</td></tr>
<tr><td>AI</td><td>PyTorch</td><td>NILM tách tải, chạy trong energy</td></tr>
<tr><td>AI</td><td>LangGraph 1.2</td><td>Luồng sinh SQL của text2sql</td></tr>
<tr><td>AI</td><td>OpenRouter</td><td>Gọi mô hình ngôn ngữ và giọng nói</td></tr>
<tr><td>Client</td><td>Next.js 16, Expo SDK 58</td><td>Web và ứng dụng Android, cùng gọi một bộ API qua Envoy</td></tr>
</tbody></table></div>
<p class="src">slide 3 · báo cáo Bảng 2.3</p>

<h2><span class="h">#</span>Một lượt chat Wappi đi qua những đâu</h2>
<p>Câu hỏi gửi Wappi đi qua nhiều service nhất. Đây là phần Giang trả lời chính.</p>
<ol class="steps">
<li><div><b>App → Envoy → copilot</b><p><code>POST /copilot/chat</code>. copilot kiểm người dùng đã đồng ý cho AI dùng dữ liệu (chưa thì 403 <code>consent_required</code>), rồi mở luồng SSE.</p></div></li>
<li><div><b>copilot → mô hình ngôn ngữ</b><p>Gửi câu hỏi và danh sách công cụ: 19 công cụ ở energy (5 công cụ ghi, còn lại chỉ đọc), <code>query_data</code> hỏi text2sql, <code>search_documents</code> tra văn bản pháp luật. Một lượt tối đa 4 vòng gọi công cụ.</p></div></li>
<li><div><b>copilot → energy, text2sql</b><p>Gọi <code>/internal/tools/{name}</code> của energy qua ServiceClient, kèm nhà, mức chi tiết, quyền chỉ đọc. Với <code>query_data</code>, gửi text2sql một claim có chữ ký, hạn 5 phút; text2sql lọc dữ liệu theo claim đó.</p></div></li>
<li><div><b>Công cụ ghi cần người bấm</b><p>Không chạy ngay: copilot tạo thẻ đề xuất trong bảng <code>ai_action</code>, người dùng xác nhận mới chạy. Lời gọi ghi mang <code>Idempotency-Key</code>, bấm hai lần không tạo hai ngưỡng.</p></div></li>
</ol>
<div class="cols">
  <div class="card"><h4>text2sql an toàn thế nào</h4><p>SQL do AI sinh chạy trên <b>bản đọc riêng</b> của text2sql, role chỉ đọc <code>analytics_ro</code>, lọc theo nhà và mức chi tiết. <code>sqlglot</code> kiểm câu SQL, <code>Presidio</code> ẩn thông tin cá nhân. Không có route ở Envoy.</p></div>
  <div class="card"><h4>Khi một phần chết</h4><p>text2sql dừng: <code>query_data</code> báo lỗi, Wappi trả lời bằng công cụ khác. energy dừng: vẫn mở được danh sách hội thoại.</p></div>
</div>
<p class="src">báo cáo ch04 mục 4.6, ch02 mục 2.3</p>

<h2><span class="h">#</span>Bản đọc của text2sql là gì</h2>
<p><b>Bản đọc</b> là bản sao dữ liệu của <b>energy</b> (không phải của copilot). Nó nằm trong database riêng của text2sql (<code>text2sql-db</code>, schema <code>analytics</code>). SQL do AI sinh chỉ chạy trên bản sao này, không bao giờ chạm vào TimescaleDB của energy.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Lúc nào</th><th>Ai làm</th><th>Làm gì</th></tr></thead>
<tbody>
<tr><td>Mỗi 5 phút (nền)</td><td><code>text2sql-worker</code></td><td>Gọi <code>energy /internal/export</code> qua ServiceClient, có khóa <code>X-Service-Key</code>. Kéo các bảng nhà, thiết bị, hóa đơn, cảnh báo và số đo đã gộp theo giờ, ngày, rồi ghi vào schema <code>analytics</code></td></tr>
<tr><td>Khi người dùng hỏi</td><td>copilot</td><td>Gửi câu hỏi cùng một claim có chữ ký (nhà nào, mức chi tiết, hạn 5 phút) sang text2sql</td></tr>
<tr><td></td><td>text2sql</td><td>LLM sinh SQL, sqlglot kiểm câu lệnh, rồi chạy bằng role <code>analytics_ro</code> (chỉ đọc) trên bản đọc, lọc theo nhà trong claim</td></tr>
<tr><td></td><td>copilot</td><td>Nhận các dòng kết quả và để LLM viết câu trả lời qua SSE</td></tr>
</tbody></table></div>
<p>Vì sao cần bản sao, không cho text2sql đọc thẳng database của energy:</p>
<ul>
<li><b>Database per service</b>: text2sql không được truy vấn database của service khác. Nó lấy dữ liệu qua API của energy, như mọi service khác.</li>
<li><b>An toàn</b>: câu SQL do AI viết có thể sai hoặc nặng. Nó chỉ chạy được trên bản sao, bằng role không có quyền ghi.</li>
<li><b>Không làm chậm energy</b>: truy vấn phân tích nặng chạy trên database khác, nên energy vẫn nhận số đo và tính tiền bình thường.</li>
</ul>
<p>Cái giá: bản đọc có thể <b>trễ tối đa khoảng 5 phút</b> so với dữ liệu thật. Với câu hỏi phân tích kiểu "tháng này dùng bao nhiêu", độ trễ này chấp nhận được.</p>

<h2><span class="h">#</span>SOA và microservices</h2>
<p>Microservices là một cách làm SOA: service nhỏ, mỗi service một database, nói chuyện bằng HTTP và sự kiện nhẹ. SOA kiểu cũ thường dùng ESB (bus trung tâm chứa cả luật chuyển đổi) và SOAP.</p>
<div class="callout"><span class="t">nếu hỏi</span><p>WattPrint theo kiểu microservices: Envoy chỉ là cổng (xác thực, định tuyến, giới hạn tải), không phải ESB, không chứa luật nghiệp vụ. Luật nằm trong service sở hữu dữ liệu.</p></div>

<h2><span class="h">▶</span>Thuyết trình slide 3 và 4</h2>
<div class="say"><div class="h"><span>Slide 3 · Tech stack · khoảng 45 giây</span><span>người nói: Giang</span></div><div class="b">
<p><span class="cue">chỉ cột trái</span> Backend viết bằng Python 3.14, mỗi service là một app FastAPI riêng. Pydantic khai báo dữ liệu và sinh OpenAPI, SQLAlchemy với Alembic lo database và migration. httpx là nền của ServiceClient.</p>
<p><span class="cue">chỉ cột hạ tầng</span> Envoy làm API gateway, Keycloak đăng nhập và phát JWT, RabbitMQ chuyển sự kiện. Cả hệ thống chạy bằng Docker Compose, GitHub Actions chạy kiểm thử.</p>
<p><span class="cue">chỉ cột dữ liệu và AI</span> Mỗi service một database, số đo điện dùng TimescaleDB. PyTorch cho NILM, LangGraph cho text2sql, OpenRouter để gọi mô hình ngôn ngữ. Web Next.js và Android Expo dùng chung API qua Envoy.</p>
</div></div>
<div class="say"><div class="h"><span>Slide 4 · Kiến trúc tổng thể · khoảng 1 phút 15</span><span>người nói: Hà</span></div><div class="b">
<p><span class="cue">chỉ hàng trên</span> Web và Android chỉ gọi một cửa là Envoy. Keycloak lo đăng nhập và phát JWT.</p>
<p><span class="cue">chỉ hàng giữa</span> Sau cổng là năm service, mỗi service một việc và một database riêng. text2sql không có đường vào từ cổng: chỉ copilot và energy gọi nó trong mạng nội bộ <span class="cue">chỉ đường nét đứt</span>. Các service báo tin cho nhau qua RabbitMQ <span class="cue">chỉ thanh dưới</span> thay vì gọi thẳng.</p>
<p><span class="cue">chỉ thẻ trái</span> Vì sao tách: bản đầu là một API một database. Nhóm tách theo dữ liệu và cách chịu tải: account vì request nào cũng hỏi quyền; energy vì chuỗi số đo lớn; copilot vì phụ thuộc mô hình ngôn ngữ chậm; notification vì gửi thư không được giữ giao dịch; text2sql vì chạy SQL do AI sinh.</p>
<p><span class="cue">chỉ thẻ phải</span> Mỗi service có mã, Dockerfile, database riêng, và CI chặn import cùng truy vấn chéo ở mỗi lần đẩy mã.</p>
</div></div>
`,
    sims: { arch: mountArch },
    qa: [
      { q: 'Một câu hỏi Wappi đi qua những service nào?', who: 'Giang', a: '<p>Envoy → copilot (kiểm đồng ý, mở SSE) → mô hình ngôn ngữ chọn công cụ → copilot gọi energy <code>/internal/tools</code> qua ServiceClient, hoặc text2sql với claim có chữ ký hạn 5 phút. Tối đa 4 vòng công cụ, trả lời dần qua SSE.</p>' },
      { q: 'Wappi có tự sửa dữ liệu được không?', who: 'Giang', a: '<p>Không trực tiếp. Công cụ ghi tạo thẻ đề xuất trong <code>ai_action</code>, người dùng bấm xác nhận mới chạy, có thể hủy, một số hoàn tác được. Lời gọi mang <code>Idempotency-Key</code>.</p>' },
      { q: 'SQL do AI sinh có thể xóa dữ liệu hay đọc nhà khác không?', who: 'Giang', a: '<p>Không. Chạy trên bản đọc riêng của text2sql, role <code>analytics_ro</code> chỉ đọc, dữ liệu lọc theo nhà và mức chi tiết trong claim do copilot ký. sqlglot kiểm câu SQL trước khi chạy. text2sql không có route ở Envoy.</p>' },
      { q: 'Trong slide 4, mỗi ô nhỏ là một container à?', who: 'Giang', a: '<p>Không. Ô là phần đang chạy của service, nhãn cho biết vai trò: API nhận request, PUB phát sự kiện, SUB nhận sự kiện, JOB chạy nền, CALL gọi service khác. Chỉ energy (4 container) và text2sql (2) tách container, vì <code>nilm</code>, <code>insight</code>, worker là việc nặng hoặc chạy nền không được làm chậm API. Các ô khác là tác vụ nền trong cùng tiến trình.</p>' },
      { q: 'Đây là SOA hay microservices? Khác nhau chỗ nào?', who: 'Giang', a: '<p>Microservices là một cách làm SOA. Nhóm theo microservices: service nhỏ, database riêng, HTTP và RabbitMQ; Envoy chỉ là cổng, không phải ESB, không chứa luật nghiệp vụ.</p>' },
      { q: 'Nhóm dùng AI khi làm bài thế nào?', who: 'cả nhóm (thống nhất trước)', a: '<p>Gợi ý: AI hỗ trợ viết mã và tài liệu; mọi thay đổi qua review, test và CI; mỗi người giải thích được phần mình. Cả nhóm nên chốt một câu trả lời giống nhau trước buổi bảo vệ.</p>' },
      { q: 'Vì sao tách thành năm service mà không phải ba hay mười?', who: 'Hà', a: '<p>Nhóm tách theo ranh giới dữ liệu và cách chịu tải, không theo bảng hay màn hình. Mỗi service có lý do riêng: account (mọi request hỏi quyền), energy (chuỗi số đo lớn), copilot (phụ thuộc mô hình ngôn ngữ chậm), notification (gửi thư ngoài giao dịch), text2sql (chạy SQL do AI sinh). Nhóm cố ý không tách energy nhỏ hơn: tiền điện, dự báo, cảnh báo cùng đọc một chuỗi số đo, tách ra chỉ phải chép dữ liệu qua lại.</p>' },
      { q: 'Database per service nghĩa là gì và làm sao chứng minh nhóm tuân thủ?', who: 'Hà', a: '<p>Mỗi service có database riêng và không service nào đọc hoặc ghi database của service khác. Chứng minh bằng <code>check_ownership.py</code>: quét khóa ngoại, SQL và import chéo giữa các service, kết quả 0, 0, 0. CI chạy script này ở mỗi lần đẩy lên main và mỗi pull request. Thêm nữa, service phục vụ request bằng role <code>*_app</code> chỉ đọc ghi dòng.</p>' },
      { q: 'Account cần hồ sơ nhà ở energy thì làm sao khi không được đọc DB của energy?', who: 'Hà; Giang bổ sung phía energy', a: '<p>Account gọi API nội bộ của energy (<code>GET /api/v1/internal/homes/{id}</code>) qua ServiceClient, kèm header <code>X-Service-Key</code>. Energy kiểm khóa rồi tự đọc DB của mình và trả hồ sơ. Account không biết bảng <code>tb_home</code> nằm đâu hay có cột gì.</p>' },
      { q: 'Vì sao text2sql không có route nào ở Envoy?', who: 'Hà', a: '<p>Nó chạy câu SQL do AI sinh ra và có nhiều thao tác quản trị (63). Không có cluster nào tới text2sql trong <code>envoy.yaml</code>, nên client bên ngoài không có đường vào. Chỉ copilot và energy gọi nó trong mạng nội bộ, kèm khóa dịch vụ riêng. Trên máy lập trình API quản trị mở ở 127.0.0.1:21101, bản chạy thật bỏ cổng này.</p>' },
      { q: 'Dữ liệu cần ở nhiều service thì làm sao? Có trùng lặp không?', who: 'Hà', a: '<p>Có hai cách và nhóm dùng cả hai tùy chỗ: gọi API đồng bộ khi cần câu trả lời ngay (account hỏi energy hồ sơ nhà), hoặc phát sự kiện qua RabbitMQ khi chỉ cần báo một việc đã xảy ra (energy phát cảnh báo, notification gửi thư). Mỗi dữ liệu chỉ có một chủ. Service khác nhớ tạm kết quả hỏi (ví dụ energy nhớ thành viên 30 s) chứ không giữ bản chính.</p>' },
      { q: 'Dùng Python cho cả năm service có phải là điểm yếu của SOA không?', who: 'Giang', a: '<p>SOA không bắt buộc mỗi service một ngôn ngữ. Nhóm chọn một ngôn ngữ để dùng chung công cụ kiểm thử, định dạng mã và gói <code>wattprint_common</code>. Mô hình NILM và dự báo đã viết bằng Python từ trước. Hợp đồng giữa các service là HTTP và OpenAPI, nên nếu cần đổi ngôn ngữ một service thì không ảnh hưởng service khác.</p>' },
    ],
    quiz: [
      { q: 'Tiêu chí nhóm dùng để tách service là gì?', o: ['Mỗi bảng trong database một service', 'Mỗi màn hình của ứng dụng một service', 'Ranh giới dữ liệu và cách mỗi phần chịu tải', 'Mỗi thành viên nhóm phụ trách một service'], a: 2, why: 'Báo cáo mục 2.3: nhóm chia theo ranh giới dữ liệu và theo cách mỗi phần chịu tải, không chia theo từng bảng hay từng màn hình.' },
      { q: 'Account cần hồ sơ nhà đang nằm ở database của energy. Cách đúng trong dự án?', o: ['Account kết nối thẳng database của energy bằng role chỉ đọc', 'Account gọi API nội bộ của energy với X-Service-Key', 'Hai service dùng chung một database', 'Account giữ bản sao đầy đủ của bảng tb_home'], a: 1, why: 'Database per service: dữ liệu của energy chỉ do energy trả qua API. Truy vấn chéo bị <code>check_ownership.py</code> chặn trong CI.' },
      { q: '<code>check_ownership.py</code> kiểm những gì?', o: ['Tốc độ truy vấn của từng service', 'Khóa ngoại, câu SQL và lệnh import giữa các service', 'Chữ ký của JWT', 'Số lần thử lại của ServiceClient'], a: 1, why: 'Kết quả hiện tại: 0 khóa ngoại chéo, 0 câu SQL chéo, 0 import chéo.' },
      { q: 'Vì sao client bên ngoài không gọi được text2sql?', o: ['text2sql đòi JWT riêng mà client không có', 'Envoy không có cluster hay route nào tới text2sql', 'text2sql chạy ở cổng khác mà tường lửa chặn', 'Route của text2sql bị đổi tên'], a: 1, why: 'Trong <code>envoy.yaml</code> chỉ có các cluster api, account, copilot, notification và keycloak. Chỉ copilot và energy gọi text2sql, trong mạng nội bộ, kèm khóa dịch vụ.' },
      { q: 'Role <code>*_app</code> của mỗi service để làm gì?', o: ['Chạy migration lúc khởi động', 'Phục vụ request, chỉ có quyền đọc ghi dòng nên không sửa được cấu trúc bảng', 'Cho phép đọc database của service khác', 'Dành cho người quản trị Keycloak'], a: 1, why: 'Migration chạy bằng role chủ sở hữu; khi phục vụ HTTP service dùng role <code>*_app</code> với quyền đọc ghi dòng.' },
      { q: 'Có tổng cộng bao nhiêu thao tác API đi qua Envoy?', o: ['63', '85', '148', '31'], a: 1, why: 'account 31 + energy 31 + copilot 15 + notification 8 = 85. text2sql có 63 thao tác nhưng không qua cổng.' },
    ],
  });

  function mountArch(host) {
    const SV = [['a', 'account', 'dA'], ['e', 'energy', 'dE'], ['c', 'copilot', 'dC'], ['n', 'notification', 'dN']];
    const s = WP.sim(host, {
      w: 760, h: 430,
      zones: [{ x: 235, y: 6, w: 140, h: 418, label: 'năm service' }, { x: 625, y: 6, w: 130, h: 418, label: 'năm database' }],
      nodes: [
        { id: 'cl', x: 8, y: 165, w: 84, h: 50, label: 'Web / App', kind: 'client' },
        { id: 'env', x: 118, y: 165, w: 90, h: 50, label: 'Envoy', sub: 'cổng duy nhất', kind: 'gw' },
        { id: 'a', x: 250, y: 30, w: 110, h: 46, label: 'account', sub: 'thành viên, quyền' },
        { id: 'e', x: 250, y: 112, w: 110, h: 46, label: 'energy', sub: 'số đo, hồ sơ nhà' },
        { id: 'c', x: 250, y: 194, w: 110, h: 46, label: 'copilot', sub: 'Wappi' },
        { id: 'n', x: 250, y: 276, w: 110, h: 46, label: 'notification', sub: 'email, push' },
        { id: 't', x: 250, y: 358, w: 110, h: 46, label: 'text2sql', sub: 'câu hỏi → SQL' },
        { id: 'dA', x: 628, y: 30, w: 120, h: 46, label: 'account-db', sub: 'PostgreSQL', kind: 'db' },
        { id: 'dE', x: 628, y: 112, w: 120, h: 46, label: 'db', sub: 'TimescaleDB', kind: 'db' },
        { id: 'dC', x: 628, y: 194, w: 120, h: 46, label: 'copilot-db', sub: 'pgvector', kind: 'db' },
        { id: 'dN', x: 628, y: 276, w: 120, h: 46, label: 'notification-db', sub: 'PostgreSQL', kind: 'db' },
        { id: 'dT', x: 628, y: 358, w: 120, h: 46, label: 'text2sql-db', sub: 'PG + Qdrant', kind: 'db' },
        { id: 'rb', x: 440, y: 232, w: 140, h: 40, label: 'RabbitMQ', sub: 'sự kiện', kind: 'q' },
      ],
      edges: [
        { a: 'cl', b: 'env' },
        ...SV.map(([x]) => ({ a: 'env', b: x })),
        ...SV.map(([x, , d]) => ({ a: x, b: d, arrow: false })),
        { a: 't', b: 'dT', arrow: false },
        { a: 'c', b: 't', dash: true, via: [[236, 217], [236, 381]] },
        { a: 'e', b: 't', dash: true, via: [[228, 135], [228, 381]] },
        { a: 'e', b: 'rb', dash: true },
        { a: 'rb', b: 'n', dash: true },
      ],
      controls: [
        { label: 'Đọc tổng quan nhà', desc: 'Một request thường: client → Envoy → energy → database của energy.', run: overview },
        { label: 'account cần hồ sơ nhà', desc: 'Đi đúng đường (API nội bộ), thử đường tắt (bị chặn), thử thiếu khóa.', run: homeProfile },
        { label: 'Client gọi text2sql', desc: 'Vì sao bên ngoài không tới được text2sql.', run: toText2sql },
        { label: 'Một sự kiện', desc: 'Energy báo qua RabbitMQ thay vì gọi thẳng notification (chi tiết ở bài 08).', run: event },
      ],
      intro: 'Chọn một kịch bản ở trên rồi bấm Bước tiếp.',
      foot: 'Sơ đồ theo báo cáo Hình 2.1 và slide 4. Nét đứt: gọi nội bộ hoặc sự kiện.',
    });
    const clear = () => ['cl', 'env', 'a', 'e', 'c', 'n', 't', 'dA', 'dE', 'dC', 'dN', 'dT', 'rb'].forEach(i => s.state(i, ''));

    async function overview() {
      clear();
      s.say('Người dùng mở trang <b>Tổng quan nhà</b>. Ứng dụng gửi <b>GET /api/v1/energy/overview</b> kèm JWT tới <b>Envoy</b>, cổng duy nhất.');
      s.log('→ GET /api/v1/energy/overview  Authorization: Bearer <jwt>', 't');
      s.state('cl', 'active'); await s.send('cl', 'env', { label: 'GET', ms: 600 }); s.state('env', 'active');
      s.say('Envoy kiểm JWT, rồi hỏi <b>account</b> "người này thuộc nhà nào, vai trò gì" (ext_authz, chi tiết ở bài 03).');
      s.state('a', 'active'); await s.send('env', 'a', { color: 'info', label: 'ai đây?', ms: 600 });
      s.log('ext_authz → account: 200  x-account-id, x-home-id, x-home-role', 'ok');
      await s.send('a', 'env', { color: 'ok', label: 'nhà H1, owner', ms: 600 });
      s.state('a', '');
      s.say('Envoy gắn thêm header danh tính và <code>x-gateway-key</code>, rồi chuyển tới <b>energy</b>, service sở hữu số đo.');
      s.state('e', 'active'); await s.send('env', 'e', { label: '+ headers', ms: 650 });
      s.say('Energy đọc <b>database của chính nó</b> (TimescaleDB). Không service nào khác chạm vào database này.');
      s.state('dE', 'active'); await s.send('e', 'dE', { color: 'info', label: 'SELECT', ms: 600 }); await s.send('dE', 'e', { color: 'ok', label: 'số đo', ms: 600 });
      s.say('Câu trả lời đi ngược về client. Ứng dụng chỉ biết một địa chỉ (Envoy), không biết có năm service.');
      await s.send('e', 'env', { color: 'ok', label: '200', ms: 600 }); await s.send('env', 'cl', { color: 'ok', label: '200', ms: 600 });
      s.log('← 200 overview', 'ok'); clear();
    }

    async function homeProfile() {
      clear();
      s.say('<b>account</b> cần hồ sơ nhà (tên, địa chỉ) để trả cho người dùng. Hồ sơ này nằm ở database của <b>energy</b>.');
      s.state('a', 'active'); s.state('e', 'active');
      await s.wait(500);
      s.say('Cách đúng: account gọi <b>API nội bộ</b> của energy, kèm <code>X-Service-Key</code>. Energy kiểm khóa, tự đọc database của mình rồi trả hồ sơ.');
      s.log('account → energy: GET /api/v1/internal/homes/H1  X-Service-Key: ***', 't');
      await s.send('a', 'e', { label: 'GET + key', ms: 700, via: [[330, 94]] });
      s.state('dE', 'active'); await s.send('e', 'dE', { color: 'info', label: 'SELECT', ms: 500 }); await s.send('dE', 'e', { color: 'ok', ms: 500 });
      await s.send('e', 'a', { color: 'ok', label: '200 hồ sơ', ms: 600, via: [[330, 94]] });
      s.log('← 200 HomeRead', 'ok'); s.state('dE', '');
      s.say('Đường tắt: account thử <b>đọc thẳng bảng tb_home</b> của energy. Bị chặn ở hai tầng: role của account không có quyền trên database kia, và <code>check_ownership.py</code> trong CI sẽ đỏ vì có SQL chéo service.');
      s.state('a', 'err'); s.state('dE', 'err');
      await s.send('a', 'dE', { color: 'err', label: 'SELECT tb_home', ms: 800, via: [[600, 53], [600, 135]] });
      s.log('✗ SQL chéo: không có đường, CI đỏ (0 SQL chéo cho phép)', 'err');
      await s.wait(500); s.state('a', 'active'); s.state('dE', '');
      s.say('Còn nếu gọi đúng API nhưng <b>thiếu hoặc sai khóa</b>: route <code>/internal</code> trả <b>403 service_key_invalid</b>. Envoy cũng trả 404 cho mọi <code>/api/v1/internal</code> từ bên ngoài, nên đây là khóa thứ hai.');
      await s.send('a', 'e', { color: 'err', label: 'GET (thiếu key)', ms: 700, via: [[330, 94]] });
      s.state('e', 'err'); s.log('← 403 {"code":"service_key_invalid","detail":"Internal route"}', 'err');
      await s.send('e', 'a', { color: 'err', label: '403', ms: 600, via: [[330, 94]] });
      s.say('Kết luận: dữ liệu của energy chỉ đi ra bằng API của energy. Đổi cột trong <code>tb_home</code> chỉ ảnh hưởng một service.');
      s.state('e', ''); s.state('a', '');
    }

    async function toText2sql() {
      clear();
      s.say('Một client bên ngoài muốn gọi <b>text2sql</b>. Nó chỉ biết địa chỉ Envoy.');
      s.state('cl', 'active'); await s.send('cl', 'env', { label: 'GET /…', ms: 600 }); s.state('env', 'active');
      s.say('Trong <code>envoy.yaml</code> chỉ có các cluster <code>api</code> (energy), <code>account</code>, <code>copilot</code>, <code>notification</code> và <code>keycloak</code>. <b>Không có cluster nào tới text2sql</b>, nên không route nào dẫn tới đó.');
      s.log('envoy.yaml: cluster = api, account, notification, copilot, keycloak', 't');
      s.state('t', 'off'); s.state('dT', 'off');
      await s.wait(600);
      s.say('Con đường thật vào text2sql chỉ có hai: <b>copilot</b> (Wappi hỏi dữ liệu) và <b>energy</b>, gọi trong mạng nội bộ, kèm khóa dịch vụ riêng. Đó là hai đường nét đứt bên trái.');
      s.state('c', 'ok'); s.state('e', 'ok');
      await s.send('c', 't', { label: 'SSE + key', ms: 800 }); s.log('copilot → text2sql: X-Service-Key, timeout 120 s', 'ok');
      await s.send('e', 't', { label: '+ key', ms: 800 }); s.log('energy → text2sql: X-Service-Key, timeout 120 s', 'ok');
      s.say('Vì sao đóng kín? text2sql chạy câu SQL <b>do AI sinh ra</b> và có 63 thao tác, nhiều cái là quản trị agent. Không để lộ ra ngoài thì mặt tấn công nhỏ đi nhiều.');
      s.state('t', ''); s.state('dT', ''); await s.wait(300);
    }

    async function event() {
      clear();
      s.say('Một cảnh báo bất thường được tính xong ở <b>energy</b>. Cần gửi email cho chủ nhà, việc của <b>notification</b>.');
      s.state('e', 'active'); await s.wait(500);
      s.say('Energy <b>không gọi thẳng</b> notification. Nếu gọi, energy phải chờ SMTP, và notification chết thì energy cũng lỗi. Thay vào đó energy <b>phát sự kiện</b> vào RabbitMQ rồi đi làm việc khác.');
      await s.send('e', 'rb', { color: 'warn', label: 'energy.alert.opened', ms: 750 }); s.state('rb', 'active');
      s.log('energy → RabbitMQ: sự kiện alert (qua outbox)', 'warn');
      s.say('RabbitMQ giữ sự kiện cho tới khi notification nhận. Notification chết thì sự kiện chờ trong hàng đợi, không mất.');
      s.state('n', 'active'); await s.send('rb', 'n', { color: 'warn', label: 'giao tin', ms: 750 });
      s.say('Notification ghi vào hàng gửi của <b>database riêng</b> và gửi thư ngoài giao dịch. Cơ chế outbox, inbox, at-least-once và DLQ nằm ở <b>bài 08</b>.');
      s.state('dN', 'active'); await s.send('n', 'dN', { color: 'info', label: 'INSERT', ms: 600 });
      s.log('notification: ghi tb_notification, gửi email', 'ok'); clear();
    }
  }
}
