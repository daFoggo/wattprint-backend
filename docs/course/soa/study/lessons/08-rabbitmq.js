/* Bài 08: RabbitMQ, outbox, inbox, DLQ. The simulator follows libs/wattprint_common/wattprint_common/events.py:
 * emit() writes tb_outbox in the caller's transaction; drain_outbox() publishes with confirms and sets published_at;
 * the exchange wattprint.events (topic) copies a message to every queue whose binding matches; consume() uses
 * prefetch 1 and handle_message() writes (consumer, event_id) into tb_processed_message with the handler's effect;
 * an exception means reject(requeue=True), and x-delivery-limit 5 dead-letters the message on the 6th failure. */
{
  WP.lesson({
    id: 'rabbitmq', n: 8, group: 'Giao tiếp', nav: 'RabbitMQ và sự kiện',
    title: 'Sự kiện qua RabbitMQ: outbox, inbox, hàng đợi lỗi',
    slides: [9], req: 'Cộng 0,5 · RabbitMQ, idempotent, DLQ',
    lead: 'Có những việc service chỉ cần báo "đã xảy ra" rồi đi tiếp, không chờ bên kia làm xong. Với việc đó, WattPrint gửi tin qua RabbitMQ. Bài này giải thích RabbitMQ từ đầu và vì sao tin không mất, không làm hai lần.',
    html: `
<h2><span class="h">#</span>Đồng bộ và bất đồng bộ</h2>
<p>Cách thứ nhất là <b>đồng bộ</b> (synchronous): service A gọi HTTP tới service B và <i>chờ</i> câu trả lời. Dùng khi A cần kết quả ngay, ví dụ <code>copilot</code> hỏi số đo của <code>energy</code>. Bên nhận chết thì bên gọi lỗi theo.</p>
<p>Cách thứ hai là <b>bất đồng bộ</b> (asynchronous): A gửi một <b>tin nhắn</b> (message) rồi đi tiếp, không chờ. Ai cần thì nhận sau. Khi <code>energy</code> phát hiện điện bất thường, nó không cần chờ email gửi xong mới báo cho người dùng.</p>
<div class="analogy"><b>Ví dụ đời thường</b> Gọi điện thoại là đồng bộ: người kia không bắt máy thì bạn không nói được. Bỏ thư vào hòm thư là bất đồng bộ: bạn bỏ xong là đi, người nhận lấy khi rảnh, và thư không mất kể cả khi họ đi vắng. <b>Bưu điện</b> ở giữa chính là <b>broker</b>.</div>

<h2><span class="h">#</span>Từ vựng của RabbitMQ</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Thuật ngữ</th><th>Là gì</th><th>Ví dụ bưu điện</th></tr></thead>
<tbody>
<tr><td><b>Producer</b></td><td>Bên gửi tin</td><td>Người viết thư</td></tr>
<tr><td><b>Broker</b></td><td>Máy chủ trung gian (RabbitMQ)</td><td>Bưu điện</td></tr>
<tr><td><b>Exchange</b></td><td>Chỉ <b>định tuyến</b>: nhận tin và quyết định chuyển vào queue nào. <b>Không lưu tin</b></td><td>Quầy phân loại thư</td></tr>
<tr><td><b>Routing key</b></td><td>Nhãn gắn trên tin, ví dụ <code>energy.alert.opened</code></td><td>Địa chỉ ghi ngoài phong bì</td></tr>
<tr><td><b>Binding</b></td><td>Luật nối exchange với queue: "key nào thì vào queue này"</td><td>Bảng "thư địa chỉ X vào ngăn Y"</td></tr>
<tr><td><b>Queue</b></td><td>Hàng đợi, <b>giữ tin</b> cho tới khi consumer nhận</td><td>Ngăn thư của từng người</td></tr>
<tr><td><b>Consumer</b></td><td>Bên nhận và xử lý tin</td><td>Người nhận thư</td></tr>
<tr><td><b>Ack / reject</b></td><td>Consumer báo "xong, bỏ tin đi" (ack) hoặc "chưa xử lý được, trả lại" (reject)</td><td>Ký nhận hoặc trả thư</td></tr>
</tbody></table></div>
<p>Exchange kiểu <b>topic</b> khớp key theo mẫu: <code>*</code> thay đúng một từ, <code>#</code> thay nhiều từ. Ví dụ <code>energy.#</code> nhận mọi tin của energy. Một tin có thể vào <b>nhiều queue</b> nếu nhiều binding cùng khớp.</p>

<h2><span class="h">#</span>RabbitMQ trong WattPrint</h2>
<p>Exchange <code>wattprint.events</code> kiểu topic. Routing key dạng <code>&lt;service&gt;.&lt;đối tượng&gt;.&lt;việc&gt;</code>. Mỗi consumer khai queue của mình và tự gắn binding (<code>declare_queue()</code> trong <code>events.py</code>). Có <b>10 quorum queue</b> (loại queue sao lưu bền vững), mỗi queue có hàng đợi lỗi <code>&lt;queue&gt;.dlq</code> qua exchange <code>wattprint.dlx</code>.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Routing key</th><th>Queue đăng ký khóa này</th><th>Bên nghe làm gì</th></tr></thead>
<tbody>
<tr><td><code>account.member.changed</code>, <code>account.member.removed</code></td><td><code>core.energy.member</code>, <code>core.copilot.member</code></td><td>energy xóa theo dõi chi tiết của người đó; copilot xóa hội thoại của họ ở nhà đó</td></tr>
<tr><td><code>account.guest.expired</code></td><td><code>core.energy.guest</code>, <code>core.copilot.guest</code>, <code>notification.guest</code></td><td>ba service cùng xóa dữ liệu của khách demo</td></tr>
<tr><td><code>energy.alert.opened</code></td><td><code>copilot.proactive</code>, <code>notification.alerts</code></td><td>notification gửi email cảnh báo; copilot soạn đề xuất tiết kiệm nếu là cảnh báo về tiền</td></tr>
<tr><td><code>energy.plan.checkin</code></td><td><code>notification.plans</code></td><td>push nhắc kế hoạch tiết kiệm đã qua nửa chặng</td></tr>
<tr><td><code>energy.nilm.lagging</code>, <code>copilot.feedback.negative</code></td><td><code>notification.ops</code></td><td>email cho admin: NILM chậm, người dùng chấm Wappi xấu</td></tr>
<tr><td><code>copilot.proposal.ready</code></td><td><code>notification.wappi</code></td><td>push "Wappi có đề xuất cho bạn"</td></tr>
</tbody></table></div>
<p><b>Vì sao một tin vào được hai queue?</b> Queue không tự nhận tin. Khi khởi động, mỗi bên nghe khai báo queue của mình và <b>đăng ký</b> (binding) những khóa nó quan tâm. Exchange nhận tin rồi chép vào <b>mọi</b> queue đã đăng ký đúng khóa đó. Tên queue bắt đầu bằng tên service sở hữu nó: <code>notification.alerts</code> của notification, <code>copilot.proactive</code> của copilot. Riêng <code>core.energy.*</code> là của energy (mã nguồn energy nằm ở <code>services/core</code>), còn <code>core.copilot.*</code> là của copilot: tên cũ được giữ, vì đổi tên sẽ bỏ lại queue cũ cùng các tin đang nằm trong đó.</p>
<p class="src">báo cáo Bảng 4.3 · consumers.py của core, copilot, notification</p>

<h2><span class="h">#</span>Vòng relay là gì</h2>
<p><b>Relay</b> (người chuyển tin) là một vòng lặp chạy nền, nằm ngay trong tiến trình của service phát (energy api, insight, account, copilot). Việc duy nhất của nó: đọc bảng <code>tb_outbox</code> và đẩy các dòng chưa gửi lên RabbitMQ.</p>
<pre><code>lặp mãi:
  mở giao dịch
  lấy ≤ 100 dòng có published_at IS NULL
    (ORDER BY created_at, FOR UPDATE SKIP LOCKED)
  với từng dòng:
    publish lên wattprint.events, chờ broker xác nhận (confirm)
    đặt published_at = now()
  commit
  lượt này không gửi gì → ngủ 1 s; có gửi → chạy lượt tiếp ngay
  mỗi giờ: xóa dòng đã gửi quá 7 ngày</code></pre>
<div class="scroll"><table class="stack">
<thead><tr><th>Chi tiết</th><th>Để làm gì</th></tr></thead>
<tbody>
<tr><td>Code nghiệp vụ chỉ <b>ghi bảng</b>, không gọi RabbitMQ</td><td>Ghi sự kiện cùng giao dịch với dữ liệu: cả hai cùng thành công hoặc cùng mất. RabbitMQ chết lúc đó cũng không làm hỏng request của người dùng.</td></tr>
<tr><td><b>Publisher confirm</b></td><td>Chỉ đánh dấu đã gửi khi broker nói "đã nhận và ghi đĩa". Broker lỗi thì dừng lượt, dòng còn nguyên, lượt sau thử lại.</td></tr>
<tr><td><code>FOR UPDATE SKIP LOCKED</code></td><td>Chạy nhiều bản service cùng lúc thì mỗi bản lấy các dòng khác nhau, không gửi đôi.</td></tr>
<tr><td>Đánh dấu sau khi gửi</td><td>Gửi xong mà chết trước khi commit thì dòng bị gửi lại lần nữa. Vì vậy cam kết là <b>ít nhất một lần</b>, và bên nhận cần inbox để bỏ bản trùng.</td></tr>
<tr><td><code>message_id</code> = id dòng = <code>event_id</code></td><td>Bản gửi lại mang cùng id, nên inbox nhận ra là trùng.</td></tr>
</tbody></table></div>
<p>Đổi lại: tin đến chậm tối đa khoảng 1 s so với lúc commit. Với email cảnh báo hay dọn dữ liệu, chậm 1 s không sao.</p>
<p class="src">libs/wattprint_common/wattprint_common/events.py: emit, drain_outbox, run_outbox, outbox_running</p>

<h2><span class="h">#</span>Một tin đi từ đầu tới cuối</h2>
<p>Theo một cảnh báo điện bất thường, từ lúc energy phát hiện tới lúc người dùng nhận thông báo. Mỗi bước ghi rõ ai làm, làm gì, và hỏng ở đó thì sao.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>#</th><th>Ai làm</th><th>Làm gì</th><th>Hỏng ở đây thì sao</th></tr></thead>
<tbody>
<tr><td>1</td><td>insight của energy</td><td>Mở cảnh báo và gọi <code>emit()</code>: ghi một dòng vào <code>tb_outbox</code> (id sự kiện, khóa <code>energy.alert.opened</code>, nội dung JSON) <b>trong cùng giao dịch</b>, rồi commit một lần.</td><td>Giao dịch hỏng thì cả cảnh báo lẫn sự kiện cùng mất. Không có chuyện cảnh báo có mà tin không có.</td></tr>
<tr><td>2</td><td>vòng relay (<code>drain_outbox</code>, chạy nền trong energy)</td><td>Lấy tối đa 100 dòng chưa gửi mỗi lượt (lượt trống thì nghỉ 1 s) (<code>FOR UPDATE SKIP LOCKED</code>), gửi lên exchange kèm <b>publisher confirm</b>, broker xác nhận thì đánh dấu <code>published_at</code>.</td><td>RabbitMQ chết: dòng vẫn chưa gửi, lần sau gửi tiếp. Gửi được mà chưa kịp đánh dấu: dòng bị gửi lại, bước 5 bỏ bản trùng.</td></tr>
<tr><td>3</td><td>exchange <code>wattprint.events</code> (topic)</td><td>Nhìn khóa, chép tin vào <b>mọi queue đã đăng ký khóa đó</b>: <code>notification.alerts</code> và <code>copilot.proactive</code>. Exchange không giữ tin.</td><td>Không queue nào đăng ký thì tin bị bỏ (code ghi <code>shortcut</code>). Các queue được khai báo khi consumer khởi động, trước tin đầu tiên.</td></tr>
<tr><td>4</td><td>queue (quorum, bền)</td><td>Giữ tin trên đĩa cho tới khi bên nhận ack. Mỗi bên nhận giữ một tin một lúc (<code>prefetch 1</code>).</td><td>Bên nhận đang tắt: tin nằm chờ trong queue, bật lại thì nhận tiếp.</td></tr>
<tr><td>5</td><td>consumer của notification</td><td>Mở giao dịch, ghi <code>(consumer, event_id)</code> vào <code>tb_processed_message</code>, chạy handler (tạo dòng thông báo), commit, rồi <b>ack</b>.</td><td>Id đã có: bỏ qua và ack, nên không gửi trùng. Handler lỗi: rollback cả hai, <code>reject(requeue=True)</code>, broker tăng bộ đếm và giao lại.</td></tr>
<tr><td>6</td><td>broker</td><td>Giao tới lần thứ 6 vẫn lỗi thì chuyển tin qua <code>wattprint.dlx</code> vào <code>notification.alerts.dlq</code>.</td><td>Tin hỏng không chặn các tin sau. Sửa lỗi xong chạy <code>replay_dlq.py</code> để đưa tin về queue chính.</td></tr>
<tr><td>7</td><td>Sender của notification</td><td>Vòng nền riêng đọc dòng thông báo rồi gửi email hoặc push FCM.</td><td>Tách khỏi consumer: email chậm không giữ tin trong queue.</td></tr>
</tbody></table></div>
<p>Cùng lúc ở nhánh kia, copilot làm bước 4 và 5 với queue của nó. Hai bên không biết nhau, energy cũng không biết hai bên. Ba câu tóm lại: <b>outbox để không mất tin, inbox để không trùng tin, DLQ để không kẹt hàng.</b></p>
<p class="src">libs/wattprint_common/wattprint_common/events.py: emit, drain_outbox, declare_queue, handle_message, consume</p>

<h2><span class="h">#</span>Gửi đáng tin: outbox và inbox</h2>
<p>Hai lỗi kinh điển. Ghi database xong mới gửi tin: chết giữa hai việc thì tin mất. Gửi tin trước rồi mới ghi: bên nhận xử lý một việc chưa từng xảy ra.</p>
<ul>
<li><b>Outbox.</b> <code>emit()</code> ghi tin vào bảng <code>tb_outbox</code> <i>cùng giao dịch</i> với thay đổi nghiệp vụ. Hai việc cùng thành hoặc cùng hủy. Một vòng nền (<code>drain_outbox</code>) lấy các dòng chưa gửi bằng <code>SELECT … FOR UPDATE SKIP LOCKED</code>, gửi lên broker với <b>publisher confirm</b> (broker xác nhận đã nhận) và tin <b>persistent</b> (ghi đĩa), rồi đặt <code>published_at</code>. Dòng đã gửi bị dọn sau 7 ngày.</li>
<li><b>At-least-once.</b> Nếu gửi xong mà đánh dấu lỗi, dòng được gửi lại. Nghĩa là tin có thể đến <b>trùng</b>, nhưng <b>không mất</b>.</li>
<li><b>Inbox.</b> Consumer ghi <code>(consumer, event_id)</code> vào <code>tb_processed_message</code> <i>trong cùng giao dịch</i> với việc xử lý. Gặp lại <code>event_id</code> thì bỏ qua. Kết quả: tin đến hai lần, tác dụng chỉ một lần (<b>effect once</b>).</li>
<li><b>Chống trùng ở mức nghiệp vụ.</b> Riêng cảnh báo, notification còn đặt <code>ref</code> = nhà + <code>dedup_key</code> + ngày, và bảng thông báo có ràng buộc duy nhất trên <code>ref</code>. Cùng một nguyên nhân chỉ ra một thư mỗi ngày, dù tin đến bao nhiêu lần.</li>
</ul>

<h2><span class="h">▶</span>Mô phỏng: đường đi của một cảnh báo</h2>
<p>Chọn kịch bản, bấm <b>Bước tiếp</b>. Các ô số bên dưới hình cho biết tin đang nằm ở đâu.</p>
<div class="sim" data-sim="mq" data-title="energy → outbox → RabbitMQ → consumer + inbox"></div>

<h2><span class="h">#</span>Hàng đợi lỗi và mã nguồn</h2>
<p>Consumer xử lý lỗi thì gọi <code>reject(requeue=True)</code>: tin quay lại queue và broker <b>tăng bộ đếm số lần giao</b>. <code>x-delivery-limit</code> là 5, nghĩa là giao tối đa <b>6 lần</b> (lần đầu và 5 lần giao lại), rồi tin sang <code>&lt;queue&gt;.dlq</code>. Nhóm đo trên RabbitMQ 4.4.1: <code>nack(requeue=True)</code> <b>không</b> tăng bộ đếm (tin lặp mãi), chỉ <code>reject</code> mới tăng. <code>prefetch_count=1</code>: mỗi consumer giữ một tin một lúc. Muốn phát lại tin từ DLQ thì chạy <code>replay_dlq.py &lt;queue&gt;</code>.</p>
<div class="code" data-copy><div class="h"><span>libs/wattprint_common/wattprint_common/events.py · rút gọn</span></div><pre>DELIVERY_LIMIT = <span class="s">5</span>                       <span class="c"># 6 lần giao rồi sang DLQ</span>
arguments={<span class="s">"x-queue-type"</span>: <span class="s">"quorum"</span>, <span class="s">"x-delivery-limit"</span>: DELIVERY_LIMIT,
           <span class="s">"x-dead-letter-exchange"</span>: DLX, <span class="s">"x-dead-letter-routing-key"</span>: name}
...
inserted = <span class="k">await</span> s.scalar(text(<span class="s">"INSERT INTO tb_processed_message (consumer, event_id) VALUES (:c, :e) ON CONFLICT DO NOTHING RETURNING 1"</span>), ...)
<span class="k">if not</span> inserted: <span class="k">return</span> <span class="s">"duplicate"</span>          <span class="c"># inbox: đã xử lý, bỏ qua</span>
<span class="k">await</span> handler(s, body); <span class="k">await</span> s.commit()       <span class="c"># cùng giao dịch với inbox</span>
...
<span class="k">except</span> Exception: <span class="k">await</span> message.reject(requeue=<span class="k">True</span>)   <span class="c"># chỉ reject mới tăng bộ đếm</span></pre></div>
<div class="callout info"><span class="t">kết quả đo 18/12</span><p>Tắt RabbitMQ rồi mở một cảnh báo: sự kiện nằm ở <code>tb_outbox</code>, bật lại thì notification có đúng 1 dòng. Tắt notification: queue <code>notification.alerts</code> giữ 1 tin, bật lại có đúng 1 dòng, các DLQ đều 0. Tin hỏng: giao 6 lần rồi sang <code>.dlq</code>, tin sau vẫn chạy (<code>demo_dlq.py</code>).</p></div>

<h2><span class="h">▶</span>Thuyết trình slide 9</h2>
<div class="say"><div class="h"><span>Slide 9 · RabbitMQ · khoảng 1 phút 15</span><span>người nói: Trang</span></div><div class="b">
<p><span class="cue">chỉ dòng chữ xanh trên cùng</span> Việc chỉ cần báo, không cần chờ trả lời, thì đi qua RabbitMQ. Ví dụ: energy phát hiện điện bất thường. Mời thầy nhìn theo số 1 đến 4.</p>
<p><span class="cue">số 1</span> energy ghi sự kiện vào bảng tb_outbox cùng giao dịch mở cảnh báo, rồi vòng relay đẩy lên.</p>
<p><span class="cue">số 2</span> Exchange chia tin theo khóa energy.alert.opened. energy không biết ai nghe.</p>
<p><span class="cue">số 3</span> Mỗi bên nghe có queue riêng: notification gửi email và push, copilot để Wappi soạn đề xuất tiết kiệm. Tin lỗi 6 lần thì sang hàng lỗi.</p>
<p><span class="cue">số 4</span> Bên nhận ghi id sự kiện, gặp lại id cũ thì bỏ.</p>
<p><span class="cue">ba thẻ xám</span> Ba đảm bảo: outbox không mất tin, inbox không trùng, DLQ không kẹt. Mỗi cái nhóm đã tắt thật để đo.</p>
<p><span class="cue">thẻ xanh</span> Cùng cách này còn dùng để dọn dữ liệu khi xóa thành viên hay khách hết hạn, nhắc kế hoạch tiết kiệm, báo đề xuất Wappi và báo admin.</p>
</div></div>

<h3>copilot.proactive làm gì: từ cảnh báo tới thông báo trên điện thoại</h3>
<p>Người dùng đặt <b>theo dõi tiền điện</b>, ví dụ "báo khi tiền kỳ này vượt 500 nghìn". Khi chạm ngưỡng, chuyện xảy ra theo thứ tự:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>#</th><th>Ở đâu</th><th>Việc</th></tr></thead>
<tbody>
<tr><td>1</td><td>energy</td><td>Mở cảnh báo loại <code>watch_hit</code>, phát <code>energy.alert.opened</code> qua outbox.</td></tr>
<tr><td>2</td><td>RabbitMQ</td><td>Chép tin vào <code>notification.alerts</code> và <code>copilot.proactive</code>. Nhánh notification gửi email cảnh báo như mọi cảnh báo khác.</td></tr>
<tr><td>3</td><td>copilot (consumer chạy nền)</td><td>Lấy tin khỏi <code>copilot.proactive</code>. Chỉ làm tiếp khi là theo dõi <b>về tiền</b> (<code>bill_vnd</code>, <code>forecast_vnd</code>); cảnh báo khác thì ack và bỏ qua.</td></tr>
<tr><td>4</td><td>copilot → account</td><td>Hỏi vai trò và sự đồng ý dùng Wappi. Người chỉ xem, hoặc chưa đồng ý: dừng. Đang có một thẻ chờ xác nhận rồi: dừng, không tạo thẻ thứ hai.</td></tr>
<tr><td>5</td><td>copilot → energy</td><td>Hỏi có kế hoạch tiết kiệm đang chạy không. <b>Chưa có</b>: lấy 3 gợi ý tiết kiệm nhiều tiền nhất, soạn đề xuất "bắt đầu kế hoạch". <b>Đã có</b>: soạn đề xuất "bật báo trước khi lên bậc giá".</td></tr>
<tr><td>6</td><td>copilot (DB của nó)</td><td>Tạo một hội thoại mới tên Wappi, một tin nhắn câu cố định và <b>một thẻ đề xuất</b> có hạn dùng. Không gọi LLM, nên không có chữ nào do AI viết.</td></tr>
<tr><td>7</td><td>copilot → RabbitMQ</td><td>Cùng giao dịch đó, ghi outbox <code>copilot.proposal.ready</code>. Commit, rồi ack tin cũ.</td></tr>
<tr><td>8</td><td>notification</td><td>Nhận qua <code>notification.wappi</code>, gửi push "Wappi có đề xuất cho bạn".</td></tr>
<tr><td>9</td><td>người dùng</td><td>Mở app, thấy thẻ. Bấm xác nhận thì mới chạy, và lúc đó hệ thống kiểm lại quyền và sự đồng ý.</td></tr>
</tbody></table></div>
<p>Nếu energy không trả lời ở bước 5, copilot ném lỗi, giao dịch rollback và tin được giao lại sau. Lỗi mãi thì sau 6 lần, tin vào <code>copilot.proactive.dlq</code>. Một cảnh báo vì thế dẫn tới <b>hai sự kiện</b>: energy báo "có cảnh báo", copilot báo "đã soạn xong đề xuất", và notification là bên gửi cả hai.</p>
<p class="src">services/copilot/copilot_service/services/proactive.py: on_alert, _draft · consumers.py</p>
`,
    sims: { mq: mountMqSim },
    qa: [
      { q: 'Exchange khác queue chỗ nào?', who: 'Giang', a: '<p>Exchange chỉ <b>định tuyến</b>: nhận tin, nhìn routing key rồi chuyển vào các queue có binding khớp, và <b>không lưu tin</b>. Queue mới là nơi <b>giữ tin</b> cho tới khi consumer ack. Nếu không có queue nào khớp, tin bị broker bỏ (code ghi chú <code>shortcut</code> này).</p>' },
      { q: 'At-least-once nghĩa là gì? Có mất tin không?', who: 'Giang; Trang bổ sung phía consumer', a: '<p>Ít nhất một lần: tin có thể đến <b>trùng</b> nhưng không mất. Trùng xảy ra khi consumer xử lý xong mà ack bị mất, hoặc relay gửi xong mà chưa kịp đánh dấu <code>published_at</code>. Inbox <code>tb_processed_message</code> bỏ bản trùng nên tác dụng chỉ một lần.</p>' },
      { q: 'Outbox giải quyết vấn đề gì?', who: 'Giang', a: '<p>Việc ghi database và gửi tin là hai hệ thống, không cùng giao dịch. Outbox biến việc "gửi tin" thành một dòng ghi trong cùng giao dịch database, sau đó vòng nền mới gửi. Nhờ vậy không có chuyện đã ghi mà mất tin, hay đã gửi mà việc không xảy ra. RabbitMQ chết thì tin ở lại bảng.</p>' },
      { q: 'DLQ dùng để làm gì và tin vào đó sau mấy lần?', who: 'Giang', a: '<p>Tin hỏng mãi sẽ chặn queue nếu cứ giao lại. <code>x-delivery-limit=5</code> nghĩa là 6 lần giao (đầu + 5 lần lại), sau đó RabbitMQ chuyển tin sang <code>&lt;queue&gt;.dlq</code>. Tin sau vẫn chạy. Người vận hành xem DLQ và phát lại bằng <code>replay_dlq.py</code>.</p>' },
      { q: 'Vì sao dùng reject mà không dùng nack?', who: 'Giang', a: '<p>Nhóm đo trên RabbitMQ 4.4.1: <code>basic.nack(requeue=True)</code> không tăng bộ đếm giao nên tin hỏng lặp vô hạn. Chỉ <code>basic.reject(requeue=True)</code> mới tăng, nên mới dẫn tới DLQ.</p>' },
      { q: 'Vì sao prefetch bằng 1?', who: 'Giang', a: '<p>Mỗi consumer chỉ giữ một tin chưa ack. Tin hỏng bị giao lại đúng vị trí, không để nhiều tin cùng nằm trong tay một consumer. Đổi lại xử lý tuần tự; code ghi <code>shortcut</code>: thêm đồng thời khi handler chậm.</p>' },
      { q: 'Một cảnh báo có tới được cả copilot và notification không? Bằng cách nào?', who: 'Trang', a: '<p>Có. Key <code>energy.alert.opened</code> có hai binding: <code>copilot.proactive</code> và <code>notification.alerts</code>. Exchange sao tin vào cả hai queue. Mỗi consumer có inbox riêng (khóa là <code>(consumer, event_id)</code>).</p>' },
    ],
    quiz: [
      { q: 'Exchange trong RabbitMQ làm gì?', o: ['Lưu tin cho tới khi consumer nhận', 'Chỉ định tuyến tin vào queue theo routing key và binding, không lưu tin', 'Chạy handler của consumer', 'Dọn tin cũ sau 7 ngày'], a: 1, why: 'Queue mới giữ tin. Exchange chỉ nhìn routing key và chuyển vào các queue có binding khớp.' },
      { q: 'RabbitMQ chết trong lúc energy mở cảnh báo. Điều gì xảy ra với sự kiện?', o: ['Mất vì không gửi được', 'Nằm ở tb_outbox (chưa có published_at), broker sống lại thì được gửi lại (ít nhất một lần; inbox bỏ bản trùng nên chỉ có tác dụng một lần)', 'Energy trả 503 cho người dùng', 'Được gửi qua HTTP thay thế'], a: 1, why: 'emit() ghi outbox cùng giao dịch. Broker lỗi thì vòng nền dừng và giữ dòng lại.' },
      { q: 'Tin được giao hai lần cho notification (mất ack). Kết quả?', o: ['Người dùng nhận hai thông báo', 'Lần hai gặp event_id đã có trong tb_processed_message, trả "duplicate" và ack', 'Tin sang DLQ', 'Notification dừng'], a: 1, why: 'INSERT … ON CONFLICT DO NOTHING không chèn được dòng, handler không chạy lại.' },
      { q: 'x-delivery-limit là 5. Tin hỏng được giao bao nhiêu lần trước khi sang DLQ?', o: ['5', '6', '1', 'Vô hạn'], a: 1, why: 'Một lần đầu cộng 5 lần giao lại là 6 lần giao.' },
      { q: 'Vì sao consumer dùng reject(requeue=True) chứ không nack(requeue=True)?', o: ['Nhanh hơn', 'Chỉ reject tăng bộ đếm số lần giao; nack thì tin lặp mãi', 'nack không tồn tại', 'reject xóa tin'], a: 1, why: 'Đo trên RabbitMQ 4.4.1: nack(requeue=True) không tính vào delivery limit.' },
      { q: 'Tin energy.alert.opened đi tới những queue nào?', o: ['Chỉ notification.alerts', 'copilot.proactive và notification.alerts', 'notification.ops', 'Mọi queue'], a: 1, why: 'Hai binding khớp key energy.alert.opened. notification.ops chỉ gắn với energy.nilm.lagging và copilot.feedback.negative.' },
    ],
  });

  function mountMqSim(host) {
    const st = { outbox: [], qn: 0, qc: 0, dlq: 0, inN: 0, inC: 0, effN: 0, effC: 0, down: false, nDown: false, ev: 0, deliv: 0 };
    let panel, s;
    const evId = () => `ev-${st.ev}`;

    s = WP.sim(host, {
      w: 760, h: 320,
      zones: [{ x: 238, y: 8, w: 350, h: 304, label: 'RabbitMQ · broker' }],
      nodes: [
        { id: 'e', x: 10, y: 95, w: 100, h: 56, label: 'energy', sub: 'producer' },
        { id: 'db', x: 10, y: 205, w: 100, h: 66, label: 'energy-db', sub: 'tb_alert + tb_outbox', kind: 'db' },
        { id: 'r', x: 134, y: 140, w: 84, h: 56, label: 'relay', sub: 'drain_outbox' },
        { id: 'x', x: 250, y: 134, w: 118, h: 56, label: 'exchange', sub: 'wattprint.events', kind: 'gw' },
        { id: 'q1', x: 420, y: 34, w: 156, h: 54, label: 'notification.alerts', sub: 'quorum queue', kind: 'q' },
        { id: 'q2', x: 420, y: 132, w: 156, h: 54, label: 'copilot.proactive', sub: 'quorum queue', kind: 'q' },
        { id: 'dl', x: 420, y: 232, w: 156, h: 54, label: 'notification.alerts.dlq', sub: 'hàng đợi lỗi', kind: 'q' },
        { id: 'n', x: 618, y: 34, w: 126, h: 54, label: 'notification', sub: 'consumer + inbox' },
        { id: 'c', x: 618, y: 132, w: 126, h: 54, label: 'copilot', sub: 'consumer + inbox' },
      ],
      edges: [
        { a: 'e', b: 'db', label: '1 giao dịch', lx: 34 },
        { a: 'db', b: 'r', dash: true }, { a: 'r', b: 'x' },
        { a: 'x', b: 'q1' }, { a: 'x', b: 'q2' },
        { a: 'q1', b: 'n' }, { a: 'q2', b: 'c' },
        { a: 'q1', b: 'dl', dash: true, label: 'sau 6 lần', lx: 34, ly: 14 },
      ],
      controls: [
        { label: 'Đi trọn đường', desc: 'Một cảnh báo đi từ energy tới hai queue (nhân bản theo routing key) rồi tới hai consumer.', run: happy },
        { label: 'RabbitMQ rồi notification chết', desc: 'Broker chết: tin chờ ở outbox. Rồi notification chết: tin chờ ở queue.', run: outage },
        { label: 'Tin giao trùng', desc: 'Ack bị mất nên tin giao lần hai. Inbox thấy event_id đã có và bỏ qua.', run: dup },
        { label: 'Tin hỏng → DLQ', desc: 'Handler luôn lỗi: giao 6 lần rồi sang .dlq, tin sau vẫn chạy.', run: poison },
      ],
      onReset: () => { Object.assign(st, { outbox: [], qn: 0, qc: 0, dlq: 0, inN: 0, inC: 0, effN: 0, effC: 0, down: false, nDown: false, ev: 0, deliv: 0 }); paint(); },
      intro: 'Chọn một kịch bản ở trên. Các ô dưới hình đếm tin ở từng nơi.',
      foot: 'Mô phỏng theo events.py. DELIVERY_LIMIT=5, prefetch 1, reject(requeue=True), outbox dọn sau 7 ngày.',
    });

    panel = document.createElement('div');
    host.querySelector('.stage').after(panel);
    function paint() {
      if (!panel) return;
      const unsent = st.outbox.filter(r => !r.pub).length;
      const cell = (l, v, col) => `<div style="background:var(--panel);padding:10px 12px"><div class="mono" style="color:var(--muted);font-size:11.5px">${l}</div><div class="mono" style="font-size:18px;font-weight:700;margin-top:3px;color:${col || 'var(--ink)'}">${v}</div></div>`;
      const rows = st.outbox.map(r => `<span class="mono" style="font-size:12px;margin-right:10px">${r.id} · published_at=${r.pub ? 'now()' : 'NULL'}</span>`).join('') || '<span class="mono" style="color:var(--muted);font-size:12px">tb_outbox: trống</span>';
      panel.innerHTML = `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:1px;background:var(--line);border-top:1px solid var(--line);border-bottom:1px solid var(--line)">
        ${cell('outbox chưa gửi', unsent, unsent ? 'var(--warn)' : '')}
        ${cell('notification.alerts', st.qn, st.qn ? 'var(--info)' : '')}
        ${cell('copilot.proactive', st.qc, st.qc ? 'var(--info)' : '')}
        ${cell('.dlq', st.dlq, st.dlq ? 'var(--err)' : '')}
        ${cell('inbox notification', st.inN)}
        ${cell('inbox copilot', st.inC)}
        ${cell('thông báo đã xếp', st.effN, st.effN > 1 ? 'var(--err)' : st.effN ? 'var(--ok)' : '')}
      </div><div style="padding:10px 14px">${rows}</div>`;
      s.state('x', st.down ? 'off' : ''); s.state('q1', st.down ? 'off' : st.qn ? 'info' : ''); s.state('q2', st.down ? 'off' : st.qc ? 'info' : ''); s.state('dl', st.dlq ? 'err' : '');
      s.state('n', st.nDown ? 'off' : ''); s.badge('q1', st.qn ? `${st.qn} tin` : '', 'info'); s.badge('q2', st.qc ? `${st.qc} tin` : '', 'info'); s.badge('dl', st.dlq ? `${st.dlq} tin` : '', 'err');
      s.badge('e', st.down ? 'chưa gửi được' : '', 'warn');
    }

    async function emit(first) {
      st.ev++;
      s.say(`<b>${first ? 'energy' : 'energy'}</b> phát hiện điện bất thường. Nó ghi <b>cảnh báo và dòng outbox trong cùng một giao dịch</b>: hai việc cùng thành hoặc cùng hủy.`);
      s.log(`BEGIN; INSERT tb_alert; INSERT tb_outbox (routing_key=energy.alert.opened, id=${evId()}); COMMIT`, 'info');
      s.state('e', 'active');
      await s.send('e', 'db', { label: 'INSERT ×2', ms: 520 });
      st.outbox.push({ id: evId(), pub: false }); paint();
      s.state('e', 'ok');
    }
    // tries to publish every unsent row; returns true when it went out
    async function relay() {
      s.say('<b>relay</b> (vòng <code>drain_outbox</code>, chạy mỗi giây) lấy các dòng chưa gửi bằng <code>SELECT … FOR UPDATE SKIP LOCKED</code>.');
      s.log('SELECT … FROM tb_outbox WHERE published_at IS NULL FOR UPDATE SKIP LOCKED', 't');
      s.state('r', 'active');
      await s.send('db', 'r', { label: 'SELECT', ms: 480 });
      if (st.down) {
        await s.send('r', 'x', { color: 'err', label: 'publish', ms: 520 });
        s.log('outbox publish failed (broker không phản hồi): dòng ở lại tb_outbox', 'warn');
        s.say('<b>RabbitMQ không trả lời.</b> Vòng nền ghi cảnh báo và dừng lượt này. Dòng vẫn ở <code>tb_outbox</code> với <code>published_at</code> rỗng. Người dùng vẫn thấy cảnh báo trong ứng dụng.');
        s.state('r', 'warn');
        return false;
      }
      s.say('Relay <b>publish</b> lên exchange với <b>publisher confirm</b>: broker trả "đã nhận và ghi đĩa" thì relay mới đặt <code>published_at</code>.');
      await s.send('r', 'x', { label: 'publish', ms: 520 });
      s.log('publish wattprint.events  key=energy.alert.opened  persistent  → confirm', 'ok');
      st.outbox.forEach(r => (r.pub = true)); paint();
      s.state('r', 'ok');
      return true;
    }
    async function route() {
      s.say('<b>Exchange</b> nhìn routing key <code>energy.alert.opened</code>. Hai binding khớp, nên tin được <b>nhân bản vào cả hai queue</b>. Exchange không giữ tin; queue giữ.');
      s.log('route energy.alert.opened → notification.alerts, copilot.proactive', 'info');
      s.state('x', 'active');
      await Promise.all([
        s.send('x', 'q1', { label: evId(), ms: 520 }).then(() => { st.qn++; paint(); }),
        s.send('x', 'q2', { label: evId(), ms: 520 }).then(() => { st.qc++; paint(); }),
      ]);
      s.state('x', '');
    }
    async function takeC() {
      s.say('<b>copilot</b> nhận tin (prefetch 1), ghi inbox và soạn đề xuất trong cùng giao dịch, rồi ack.');
      s.state('c', 'active');
      await s.send('q2', 'c', { label: evId(), ms: 480 });
      st.qc--; st.inC++; paint();
      s.log(`copilot: INSERT tb_processed_message (copilot.proactive, ${evId()}) + handler → COMMIT → ack`, 'ok');
      s.state('c', 'ok');
    }
    async function takeN() {
      s.say('<b>notification</b> nhận tin. Trong <b>một giao dịch</b>: ghi inbox <code>(consumer, event_id)</code> rồi xếp thông báo. Commit xong mới ack.');
      s.state('n', 'active');
      await s.send('q1', 'n', { label: evId(), ms: 480 });
      st.qn--; st.inN++; st.effN++; paint();
      s.log(`notification: INSERT tb_processed_message (notification.alerts, ${evId()}) + xếp thông báo → COMMIT`, 'ok');
    }

    async function happy() {
      await emit();
      await relay();
      await route();
      await takeN();
      s.say('<b>notification</b> ack. <code>energy</code> không phải chờ bước nào ở sau. Mỗi consumer có inbox riêng, nên <b>copilot</b> cũng xử lý bản sao của mình.');
      await s.send('n', 'q1', { color: 'ok', label: 'ack', ms: 380 });
      s.state('n', 'ok'); await takeC();
      await s.send('c', 'q2', { color: 'ok', label: 'ack', ms: 380 });
    }

    async function outage() {
      st.down = true; paint();
      s.say('Giả sử <b>RabbitMQ đã chết</b> (docker stop). Nhìn exchange và hai queue chuyển xám.');
      await s.wait(500);
      await emit();
      await relay();
      s.say('Một lúc sau RabbitMQ <b>chạy lại</b>. Lượt relay kế tiếp gửi được dòng còn nằm trong outbox: được gửi lại (ít nhất một lần), không mất. Inbox bỏ bản trùng nên tác dụng chỉ một lần.');
      await s.wait(700);
      st.down = false; s.state('r', ''); paint();
      await relay();
      await route();
      s.say('Tiếp theo <b>notification chết</b> (docker stop). Tin vẫn vào queue và <b>nằm chờ</b>; queue giữ tin, không cần consumer sống.');
      st.nDown = true; paint(); s.log('notification dừng: queue notification.alerts giữ 1 tin', 'warn');
      await takeC();
      await s.send('c', 'q2', { color: 'ok', label: 'ack', ms: 380 });
      await s.wait(900);
      s.say('<b>notification chạy lại</b>, kết nối lại queue và nhận tin đang chờ. Kết quả đúng 1 thông báo.');
      st.nDown = false; paint();
      await takeN();
      await s.send('n', 'q1', { color: 'ok', label: 'ack', ms: 380 });
    }

    async function dup() {
      await emit();
      await relay();
      await route();
      await takeC();
      await s.send('c', 'q2', { color: 'ok', label: 'ack', ms: 380 });
      await takeN();
      s.say('Notification đã xử lý và commit, nhưng <b>gói ack bị mất</b> trên đường về (mạng chập chờn). Broker không biết tin đã xong.');
      await s.send('n', 'q1', { color: 'err', label: 'ack mất', ms: 420 });
      s.log('ack không tới broker → tin được giao lại (at-least-once)', 'warn');
      st.qn++; st.deliv = 2; paint();
      s.say('Broker <b>giao lại</b> tin lần 2. Đây là lý do at-least-once nghĩa là có thể <b>trùng</b>, không phải mất.');
      await s.send('q1', 'n', { label: `${evId()} (lần 2)`, ms: 520 });
      s.say('Inbox: <code>INSERT … ON CONFLICT DO NOTHING</code> không chèn được vì <code>(consumer, event_id)</code> đã có. Handler <b>không chạy lại</b>, trả "duplicate" và ack.');
      s.log(`notification: ${evId()} duplicate → ack, không xếp thêm thông báo`, 'info');
      st.qn--; paint();
      await s.send('n', 'q1', { color: 'ok', label: 'ack', ms: 380 });
      s.say(`Kết quả: tin đến <b>hai lần</b>, thông báo chỉ xếp <b>${st.effN}</b> lần. Đó là <b>effect once</b>.`);
    }

    async function poison() {
      st.ev++;
      s.say('Một tin <b>hỏng</b> (ví dụ dữ liệu sai làm handler luôn lỗi) vào queue <code>notification.alerts</code>. Bỏ qua outbox, chỉ nhìn consumer.');
      st.qn = 1; paint();
      for (let k = 1; k <= 6; k++) {
        s.state('n', 'active'); s.badge('n', `lần giao ${k}/6`, k === 6 ? 'err' : 'warn');
        if (k === 1) s.say('Lần giao 1: handler lỗi, giao dịch bị hủy nên <b>inbox cũng không có dòng</b>. Consumer gọi <code>reject(requeue=True)</code>: tin quay lại queue, bộ đếm tăng.');
        else if (k === 3) s.say('Cứ thế lặp: bộ đếm tăng sau mỗi <code>reject</code>. Hiện là lần giao 3.');
        else if (k === 6) s.say('Lần giao <b>6</b> cũng lỗi. Quá <code>x-delivery-limit=5</code>, RabbitMQ không giao nữa mà chuyển tin sang <b><code>.dlq</code></b>.');
        await s.send('q1', 'n', { color: 'warn', label: `giao ${k}`, ms: 360 });
        s.state('n', 'err'); s.log(`giao lần ${k}: handler lỗi → reject(requeue=True)`, 'err');
        if (k < 6) await s.send('n', 'q1', { color: 'err', label: 'reject', ms: 320 });
      }
      await s.send('q1', 'dl', { color: 'err', label: 'dead-letter', ms: 520 });
      st.qn = 0; st.dlq = 1; paint(); s.state('n', ''); s.badge('n', '');
      s.log('→ notification.alerts.dlq (x-dead-letter-exchange wattprint.dlx)', 'warn');
      s.say('Tin hỏng nằm ở DLQ cho người vận hành xem và phát lại bằng <code>replay_dlq.py</code>. Giờ một <b>tin tốt</b> tới sau.');
      await s.wait(500);
      await emit(); await relay(); await route();
      await takeN();
      await s.send('n', 'q1', { color: 'ok', label: 'ack', ms: 380 });
      s.say('Tin tốt được xử lý bình thường: tin hỏng <b>không chặn</b> những tin sau.');
    }
  }
}
