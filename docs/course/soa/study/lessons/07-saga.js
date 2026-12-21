/* Bài 07: saga xóa tài khoản. The simulator follows services/account/account_service/services/account.py:
 * start() writes the saga and disables the user in one commit; run() advances one step at a time and
 * stops after saga_wait_s = 8 s; _erase() keeps the state on timeout/5xx and compensates only a 4xx from
 * energy; _identity() backs off on a Keycloak failure; sweep() resumes sagas idle for 120 s (every 60 s). */
{
  const STATES = ['REQUESTED', 'ENERGY_ERASED', 'COPILOT_ERASED', 'NOTIFICATION_ERASED', 'IDENTITY_DELETED', 'DONE'];
  const ID = '7f3a';

  WP.lesson({
    id: 'saga', n: 7, group: 'Giao tiếp', nav: 'Saga xóa tài khoản',
    title: 'Saga: xóa tài khoản qua bốn nơi khi không có giao dịch chung',
    slides: [8], req: 'Yêu cầu 6 · luồng nhiều bước',
    lead: 'Dữ liệu của một người nằm ở nhiều service, mỗi service có database riêng. Không database nào làm được "xóa hết hoặc không xóa gì" cho cả bốn nơi. Saga là cách làm việc đó bằng nhiều bước nhỏ, mỗi bước được ghi lại để làm tiếp hoặc hoàn tác.',
    html: `
<h2><span class="h">#</span>Vấn đề: không có giao dịch xuyên database</h2>
<p>Trong một database, <b>giao dịch</b> (transaction) cho bạn "tất cả hoặc không gì cả": xóa ba bảng, lỗi giữa chừng thì cả ba trở lại như cũ. Khi xóa tài khoản, dữ liệu nằm ở bốn nơi: <code>energy</code> (số đo), <code>copilot</code> (hội thoại), <code>notification</code> (thông báo) và Keycloak (danh tính). Mỗi nơi một database riêng, không giao dịch nào bao được cả bốn.</p>
<div class="analogy"><b>Ví dụ đời thường</b> Bạn trả phòng khách sạn: trả thẻ phòng, thanh toán, lấy đồ gửi, hủy xe đưa đón. Bốn quầy khác nhau, không quầy nào có nút "hủy cả bốn cùng lúc". Nếu bạn đã trả thẻ phòng rồi mà quầy thanh toán đang bận, bạn không thể "quay lại như chưa trả thẻ". Bạn phải đợi rồi làm tiếp.</div>
<p>Có cách <b>commit hai pha</b> (two-phase commit, 2PC): một bên điều phối hỏi cả bốn "sẵn sàng chưa?", rồi ra lệnh "chốt". Cách này cần mọi bên giữ khóa trong lúc chờ, và một bên treo là tất cả cùng treo. Nó cũng không dùng được với Keycloak, vì Keycloak là hệ thống ngoài, chỉ có API xóa người dùng. Vì vậy WattPrint không dùng 2PC.</p>

<h2><span class="h">#</span>Saga: nhiều bước nhỏ, mỗi bước có đường lui</h2>
<p><b>Saga</b> chia việc lớn thành một chuỗi bước. Mỗi bước tự commit trong database của nó. Có hai cách tổ chức:</p>
<div class="cols">
  <div class="card"><h4>Orchestration</h4><p>Một bên điều phối biết cả chuỗi, gọi từng service theo thứ tự và ghi lại đang ở bước nào. Dễ đọc, dễ biết saga đang kẹt ở đâu. <b>WattPrint dùng cách này</b>: <code>account</code> điều phối.</p></div>
  <div class="card"><h4>Choreography</h4><p>Không ai điều phối. Mỗi service phát một sự kiện khi xong việc, service kế tiếp nghe sự kiện đó mà làm. Lỏng lẻo hơn nhưng khó thấy toàn cảnh.</p></div>
</div>
<p><b>Hoàn tác bù trừ</b> (compensation) là bước làm ngược lại một bước đã xong, ví dụ hủy đơn đã đặt. Có việc không hoàn tác được: dữ liệu đã xóa thì không khôi phục. Vì thế saga của WattPrint thiết kế khác: bước nào cũng <b>làm lại được an toàn</b> (idempotent) và chỉ đi tới, không lùi. Hoàn tác chỉ có ở một chỗ duy nhất, nói ở phần sau.</p>

<h2><span class="h">#</span>Saga trong WattPrint</h2>
<p><code>account</code> lưu saga trong bảng <code>tb_deletion_saga</code> (model <code>DeletionSaga</code>). Mỗi lần xong một bước, nó cập nhật <code>state</code> rồi commit trước khi gọi bước kế. Tiến trình chết giữa chừng thì trạng thái vẫn còn trong bảng.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Trạng thái</th><th>Nghĩa</th><th>Bước kế tiếp</th></tr></thead>
<tbody>
<tr><td><code>REQUESTED</code></td><td>Tài khoản đã khóa, saga đã ghi</td><td>gọi <code>energy</code> xóa số đo</td></tr>
<tr><td><code>ENERGY_ERASED</code></td><td>energy xong</td><td>gọi <code>copilot</code></td></tr>
<tr><td><code>COPILOT_ERASED</code></td><td>copilot xong</td><td>gọi <code>notification</code></td></tr>
<tr><td><code>NOTIFICATION_ERASED</code></td><td>notification xong</td><td>xóa người dùng trong Keycloak</td></tr>
<tr><td><code>IDENTITY_DELETED</code></td><td>Keycloak xong</td><td>xóa dòng người dùng ở <code>account</code></td></tr>
<tr><td><code>DONE</code> / <code>COMPENSATED</code></td><td>Kết thúc, xong hoặc đã hoàn tác</td><td>không còn bước</td></tr>
</tbody></table></div>
<p class="src">services/account/account_service/models/model_deletion_saga.py, services/account.py</p>

<h2><span class="h">#</span>Thiết kế: ba pha và thứ tự các bước</h2>
<p>Chris Richardson chia bước của một saga thành ba loại. Cách chia này giải thích vì sao các bước xếp theo đúng thứ tự trên slide 8.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Pha</th><th>Bước trong WattPrint</th><th>Gặp lỗi thì</th></tr></thead>
<tbody>
<tr><td><b>Hoàn tác được</b> (compensatable)</td><td>Khóa tài khoản: <code>is_active=false</code>, ghi <code>REQUESTED</code></td><td>Bật lại tài khoản. Chưa có gì mất.</td></tr>
<tr><td><b>Điểm quyết định</b> (pivot)</td><td>energy xóa số đo</td><td>energy trả 4xx rõ ràng: hoàn tác bước khóa, <code>COMPENSATED</code>, trả 503. Qua được bước này thì saga chắc chắn đi tới cuối.</td></tr>
<tr><td><b>Chỉ đi tiếp</b> (retriable)</td><td>copilot, notification, Keycloak, xóa dòng ở account</td><td>Không hoàn tác, vì dữ liệu đã mất. Thử lại đến khi xong.</td></tr>
</tbody></table></div>
<div class="callout warn"><span class="t">saga không bắt buộc bước nào cũng lùi được</span><p>Ví dụ sách hay dùng là đặt tour: đã đặt phòng thì hủy phòng được, nên bước nào cũng có bước ngược. Nhưng <b>xóa thì không có bước ngược</b>: số đo đã xóa không tạo lại được. Vì vậy saga có hai cách xử lý lỗi. Trước pivot thì <b>lùi lại</b> (backward recovery). Sau pivot thì <b>đi tiếp</b> (forward recovery): các bước còn lại chỉ có thể hỏng vì lỗi tạm thời, nên thử lại đến khi xong. energy là pivot vì nó là <b>bước đầu tiên không đảo ngược được</b>.</p></div>
<p>Từ ba pha đó ra thứ tự:</p>
<ul>
<li><b>Khóa trước tiên:</b> token cũ bị từ chối ngay (403), người dùng không ghi thêm dữ liệu trong lúc đang xóa.</li>
<li><b>energy là bước xóa đầu tiên:</b> nó giữ phần dữ liệu lớn nhất và là bên duy nhất có thể từ chối có lý do. Từ chối ở đây thì chưa mất gì, nên còn lùi được.</li>
<li><b>Keycloak gần cuối:</b> danh tính còn cho tới khi dữ liệu ở ba service đã xóa xong. Xóa danh tính sớm thì một saga hỏng giữa chừng sẽ để lại dữ liệu không còn chủ.</li>
<li><b>Xóa dòng ở account sau cùng:</b> bảng saga còn tham chiếu tới người dùng cho tới khi mọi bước đã xong.</li>
</ul>
<div class="callout info"><span class="t">vì sao orchestration</span><p>Người dùng đang chờ câu trả lời 204 hoặc 202, nên cần <b>một nơi</b> biết saga đang ở bước nào. Với choreography, mỗi service nghe sự kiện rồi tự làm, và không ai biết toàn cảnh. Ở đây <code>account</code> giữ thứ tự và trạng thái.</p></div>

<h2><span class="h">▶</span>Mô phỏng: chạy saga từng bước</h2>
<p>Chọn một kịch bản, bấm <b>Bước tiếp</b> để đi từng nhịp. Nhìn bảng <code>tb_deletion_saga</code> bên dưới hình: dòng dữ liệu đổi sau mỗi bước.</p>
<div class="sim" data-sim="saga" data-title="account điều phối saga xóa tài khoản"></div>

<h2><span class="h">#</span>Các quy tắc giữ saga an toàn</h2>
<ul>
<li><b>Khóa ngay.</b> Cùng giao dịch ghi saga, <code>account</code> đặt <code>is_active=false</code>. Từ đó <code>ext_authz</code> trả <span class="tag c4">409</span> <code>account_deleting</code> cho mọi token cũ của người này.</li>
<li><b>Chặn xóa hai lần.</b> Chỉ mục duy nhất <code>ux_tb_deletion_saga_open</code> trên <code>user_id</code> (chỉ với saga chưa kết thúc) làm yêu cầu thứ hai bị từ chối.</li>
<li><b>Gọi lại an toàn.</b> Ba bước xóa dữ liệu gửi <code>Idempotency-Key: &lt;saga_id&gt;:&lt;service&gt;</code>. Bên nhận đã xóa rồi thì trả kết quả cũ, không xóa thêm. Bước Keycloak không cần khóa: gặp tài khoản đã xóa thì Keycloak trả 404, saga coi là xong.</li>
<li><b>Chờ tối đa 8 s</b> (<code>saga_wait_s</code>). Xong thì <span class="tag ok">204</span>. Chưa xong thì <span class="tag">202</span> kèm <code>saga_id</code>.</li>
<li><b>Vòng quét</b> (sweeper) chạy mỗi 60 s, nối lại saga đứng yên quá 120 s (<code>saga_stale_s</code>).</li>
<li><b>Lỗi mạng, timeout, 5xx</b> thì giữ nguyên trạng thái, hỏi lại sau. Chỉ <b>4xx rõ ràng ở bước energy</b> (bước đầu, chưa mất dữ liệu nào) mới thành <code>COMPENSATED</code>: bật lại tài khoản, trả <span class="tag c503">503</span> <code>account_delete_unavailable</code>.</li>
<li><b>Cả hai lựa chọn của đề.</b> Nhóm dùng cả hai: 4xx ở bước energy thì hoàn tác (<code>COMPENSATED</code>); không biết kết quả thì giữ bước, trả 202 kèm <code>saga_id</code> (tương đương trạng thái chờ, <code>PENDING</code>), vòng quét làm tiếp.</li>
<li><b>Nhà dùng chung.</b> Chủ nhà duy nhất xóa tài khoản và người khác nhập mã mời cùng lấy <code>pg_advisory_xact_lock</code> theo nhà. Người vào sau nhận <span class="tag c4">409</span> <code>home_closing</code>.</li>
</ul>

<h2><span class="h">#</span>Số đo và mã nguồn</h2>
<p>Đo khi Keycloak bị <code>docker pause</code> lúc xóa tài khoản:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Cách làm</th><th>Kết quả</th></tr></thead>
<tbody>
<tr><td>Monolith, gọi một lượt (đo 02/12)</td><td><span class="tag c503">503</span> sau 10,0 s. Dữ liệu đã xóa một phần, tài khoản Keycloak còn, người dùng phải tự gọi lại</td></tr>
<tr><td>Saga (đo 03/12)</td><td><span class="tag">202</span> kèm <code>saga_id</code> sau 8,0 s. Token cũ nhận 409. Xong khoảng 2 phút sau khi Keycloak chạy lại</td></tr>
</tbody></table></div>
<p class="src">báo cáo Bảng 5.3 · docs/course/soa/api/fault-results.md</p>

<div class="code" data-copy><div class="h"><span>services/account/account_service/services/account.py · rút gọn</span></div><pre>STEPS = {
    <span class="s">"REQUESTED"</span>: (<span class="s">"energy"</span>, <span class="s">"ENERGY_ERASED"</span>),
    <span class="s">"ENERGY_ERASED"</span>: (<span class="s">"copilot"</span>, <span class="s">"COPILOT_ERASED"</span>),
    <span class="s">"COPILOT_ERASED"</span>: (<span class="s">"notification"</span>, <span class="s">"NOTIFICATION_ERASED"</span>),
}
...
<span class="k">except</span> clients.UNAVAILABLE:          <span class="c"># lỗi mạng, timeout, 5xx: giữ nguyên state</span>
    <span class="k">await</span> _touch(db, saga, error=type(e).__name__); <span class="k">return</span> WAIT
<span class="k">if</span> service == <span class="s">"energy"</span> <span class="k">and</span> r.status_code &lt; <span class="s">500</span>:   <span class="c"># 4xx ở bước đầu: hoàn tác</span>
    user.is_active = <span class="k">True</span>
    <span class="k">await</span> _touch(db, saga, state=<span class="s">"COMPENSATED"</span>, error=f<span class="s">"energy {r.status_code}"</span>)
...
<span class="k">async with</span> asyncio.timeout(wait_s):    <span class="c"># saga_wait_s = 8.0: cắt giữa chừng vẫn an toàn</span></pre></div>

<h2><span class="h">▶</span>Thuyết trình slide 8</h2>
<div class="say"><div class="h"><span>Slide 8 · Saga xóa tài khoản · khoảng 1 phút 30</span><span>người nói: Hà</span></div><div class="b">
<p><span class="cue">chỉ hàng trên</span> Dữ liệu của một người nằm ở bốn nơi: energy, copilot, notification và Keycloak. Không giao dịch nào trải qua cả bốn database, nên account điều phối bằng saga kiểu orchestration và lưu bước hiện tại vào bảng tb_deletion_saga.</p>
<p>Đọc từ trái sang phải: khóa tài khoản trước, token cũ bị từ chối ngay. Rồi lần lượt nhờ từng service xóa phần của mình, cuối cùng xóa danh tính ở Keycloak.</p>
<p><span class="cue">chỉ dải dưới chuỗi bước</span> Dải này chia ba pha. Bước khóa hoàn tác được. Bước energy là điểm quyết định: từ chối ở đây thì lùi lại, qua rồi thì chắc chắn đi tới cuối. Từ copilot trở đi chỉ đi tiếp, thử lại đến khi xong. Vì vậy energy xếp đầu, Keycloak xếp gần cuối.</p>
<p><span class="cue">chỉ thẻ trái và giữa</span> Chọn orchestration vì người dùng đang chờ, cần một nơi biết saga đang ở bước nào. Mỗi kết quả được commit trước bước sau, nên account chết giữa chừng vẫn làm tiếp được. Idempotency-Key giúp gọi lại mà không xóa hai lần.</p>
<p><span class="cue">chỉ thẻ đỏ</span> energy từ chối rõ ràng bằng 4xx: saga hoàn tác, mở lại tài khoản, trả 503. Chỉ bước này hoàn tác vì chưa có dữ liệu nào mất.</p>
<p>Không biết kết quả, ví dụ lỗi mạng hay timeout: giữ nguyên bước, trả 202 kèm saga_id, vòng quét mỗi 60 s nhận saga đứng yên quá 120 s và làm tiếp. Idempotency-Key giúp gọi lại không xóa hai lần.</p>
<p><span class="cue">chỉ thẻ xanh</span> Keycloak treo: cách cũ trả 503 sau 10 s và để dữ liệu xóa dở. Saga trả 202 sau 8 s rồi tự xong khoảng 2 phút sau.</p>
</div></div>
`,
    sims: { saga: mountSagaSim },
    qa: [
      { q: 'Vì sao không dùng giao dịch phân tán (2PC)?', who: 'Hà', a: '<p>2PC bắt mọi bên giữ khóa trong lúc chờ, một bên treo là cả hệ thống treo. Keycloak lại là hệ thống ngoài, chỉ có API xóa người dùng, không tham gia được giao dịch. Saga chia việc thành bước nhỏ, mỗi bước tự commit và làm lại được.</p>' },
      { q: 'Saga của nhóm là orchestration hay choreography? Khác nhau chỗ nào?', who: 'Hà', a: '<p>Orchestration: <code>account</code> biết cả chuỗi, gọi từng service và ghi trạng thái vào <code>tb_deletion_saga</code>. Choreography thì không ai điều phối, mỗi service nghe sự kiện của service trước. Nhóm chọn orchestration vì cần biết saga kẹt ở đâu và cần trả 204/202 cho người dùng.</p>' },
      { q: 'Saga phải lùi được ở mọi bước chứ? Sao copilot lỗi lại không hoàn tác?', who: 'Hà', a: '<p>Chỉ bước nào có hành động ngược mới hoàn tác được. Xóa dữ liệu không có hành động ngược. Theo Chris Richardson, saga chia ba loại bước: hoàn tác được, pivot và chỉ thử lại. energy là pivot, tức bước đầu tiên không đảo ngược được. Trước nó thì lùi lại (mở khóa tài khoản). Sau nó thì đi tiếp: copilot, notification, Keycloak chỉ có thể hỏng tạm thời, nên saga thử lại đến khi xong. Muốn bước nào cũng lùi được thì phải xóa mềm (đánh dấu, xóa thật sau), nhưng như vậy dữ liệu cá nhân vẫn còn sau khi người dùng đã yêu cầu xóa.</p>' },
      { q: 'Compensation ở đâu? Sao chỉ có ở bước energy?', who: 'Hà', a: '<p>Hoàn tác chỉ có ở bước đầu: <code>energy</code> trả 4xx rõ ràng thì chưa có dữ liệu nào bị xóa, nên chỉ cần bật lại tài khoản (<code>COMPENSATED</code>, 503 <code>account_delete_unavailable</code>). Từ bước copilot trở đi dữ liệu đã xóa, không khôi phục được nên saga chỉ đi tới.</p>' },
      { q: 'Timeout mà không biết bên kia đã xóa hay chưa thì sao?', who: 'Hà', a: '<p>Saga giữ nguyên trạng thái và gọi lại với cùng <code>Idempotency-Key</code> (<code>&lt;saga_id&gt;:&lt;service&gt;</code>). Nếu bên nhận đã xóa, nó trả kết quả cũ, không xóa thêm. Gọi một lần hay nhiều lần cho cùng một kết quả.</p>' },
      { q: 'Người dùng bấm xóa hai lần liên tiếp thì sao?', who: 'Hà', a: '<p>Chỉ mục duy nhất trên <code>user_id</code> cho saga chưa kết thúc làm lần thứ hai thất bại, trả 409 <code>account_deleting</code>. Token cũ của người này cũng nhận 409 đó vì tài khoản đã bị khóa.</p>' },
      { q: 'Sao DELETE chờ 8 giây rồi mới trả 202?', who: 'Hà', a: '<p>Đa số lần xóa xong nhanh, người dùng nhận 204 ngay. Chỉ khi chậm (ví dụ Keycloak treo) mới trả 202 kèm <code>saga_id</code>, và vòng quét 60 s làm nốt. Đo thực tế: Keycloak treo thì 202 sau 8,0 s, xong khoảng 2 phút sau khi Keycloak chạy lại.</p>' },
      { q: 'Chủ nhà xóa tài khoản đúng lúc có người nhập mã mời vào nhà đó thì sao?', who: 'Hà', a: '<p>Hai việc cùng lấy <code>pg_advisory_xact_lock</code> theo nhà. Hoặc việc đếm thành viên thấy người mới, hoặc việc nhập mã thấy saga đang mở và trả 409 <code>home_closing</code>. Không có trường hợp không bên nào thấy bên kia.</p>' },
    ],
    quiz: [
      { q: 'Vì sao xóa tài khoản không dùng một giao dịch database duy nhất?', o: ['Postgres không hỗ trợ giao dịch', 'Dữ liệu nằm ở nhiều database của nhiều service và Keycloak, không giao dịch nào bao được tất cả', 'Giao dịch quá chậm với một dòng dữ liệu', 'Envoy không cho phép'], a: 1, why: 'Mỗi service có database riêng, Keycloak là hệ thống ngoài. Không có giao dịch chung nên dùng saga.' },
      { q: 'energy trả 403 ở bước đầu của saga. Chuyện gì xảy ra?', o: ['Thử lại 3 lần', 'Saga thành COMPENSATED, tài khoản bật lại, người dùng nhận 503 account_delete_unavailable', 'Saga đi tiếp sang copilot', 'Xóa luôn tài khoản trong Keycloak'], a: 1, why: '4xx rõ ràng ở bước energy, khi chưa có dữ liệu nào mất, là chỗ duy nhất có hoàn tác.' },
      { q: 'notification timeout giữa saga. Saga làm gì?', o: ['Hoàn tác energy và copilot', 'Giữ nguyên trạng thái COPILOT_ERASED, hỏi lại sau với cùng Idempotency-Key', 'Bỏ qua notification', 'Xóa saga'], a: 1, why: 'Lỗi mạng, timeout, 5xx giữ nguyên trạng thái. Bên kia có thể đã xóa xong, nên gọi lại phải cùng khóa để không xóa hai lần.' },
      { q: 'Sau khi bấm xóa, token cũ của người dùng gọi API nhận gì?', o: ['200 như cũ cho tới khi hết hạn', '401', '409 account_deleting, vì tài khoản bị khóa cùng giao dịch ghi saga', '403 consent_required'], a: 2, why: 'start() đặt is_active=false trong cùng commit với saga; ext_authz thấy saga đang mở nên trả 409 account_deleting.' },
      { q: 'Vòng quét (sweeper) nối lại saga nào?', o: ['Mọi saga mỗi giây', 'Saga chưa kết thúc, đến hạn thử lại và đứng yên quá 120 s; vòng quét chạy mỗi 60 s', 'Chỉ saga COMPENSATED', 'Saga của người đang đăng nhập'], a: 1, why: 'saga_sweep_s=60 và saga_stale_s=120. Nhờ vậy saga bị cắt ở 8 s hoặc do tiến trình chết đều được nối lại.' },
      { q: 'Keycloak treo khi xóa tài khoản. So với monolith, saga khác thế nào?', o: ['Cũng 503 sau 10 s', '202 kèm saga_id sau 8 s, dữ liệu không xóa dở vô chủ, tự xong sau khi Keycloak chạy lại', '204 ngay lập tức', 'Dữ liệu bị mất vĩnh viễn'], a: 1, why: 'Monolith 503 sau 10 s và xóa dở. Saga lưu trạng thái, trả 202 sau 8 s và hoàn tất khoảng 2 phút sau khi Keycloak chạy lại.' },
    ],
  });

  function mountSagaSim(host) {
    const st = { state: null, att: 0, err: '—', active: true, row: false, note: '', gone: false };
    let panel, s;
    const chip = (name, cur, done) => `<span style="font:600 11.5px var(--mono);padding:4px 7px;border:1.5px solid ${cur ? 'var(--brand)' : done ? 'var(--ok)' : 'var(--line2)'};background:${cur ? 'var(--brand-bg)' : 'transparent'};color:${cur ? 'var(--ink)' : done ? 'var(--ok)' : 'var(--muted)'}">${name}</span>`;

    s = WP.sim(host, {
      w: 760, h: 270,
      nodes: [
        { id: 'app', x: 14, y: 105, w: 96, h: 60, label: 'app', sub: 'người dùng' },
        { id: 'a', x: 180, y: 90, w: 140, h: 90, label: 'account', sub: 'điều phối' },
        { id: 'e', x: 420, y: 10, w: 130, h: 50, label: 'energy', sub: 'số đo' },
        { id: 'c', x: 420, y: 74, w: 130, h: 50, label: 'copilot', sub: 'hội thoại' },
        { id: 'n', x: 420, y: 138, w: 130, h: 50, label: 'notification', sub: 'thông báo' },
        { id: 'k', x: 420, y: 202, w: 130, h: 50, label: 'Keycloak', sub: 'danh tính', kind: 'ext' },
        { id: 'sd', x: 600, y: 105, w: 140, h: 60, label: 'tb_deletion_saga', sub: 'account-db', kind: 'db' },
      ],
      edges: [
        { a: 'app', b: 'a' }, { a: 'a', b: 'e' }, { a: 'a', b: 'c' }, { a: 'a', b: 'n' }, { a: 'a', b: 'k' }, { a: 'a', b: 'sd', dash: true },
      ],
      controls: [
        { label: 'Thành công: 204', desc: 'Cả bốn nơi trả lời nhanh. Saga đi hết các trạng thái trong dưới 8 s.', run: success },
        { label: 'Keycloak treo: 202', desc: 'Keycloak không trả lời. Saga trả 202, vòng quét làm nốt. So với monolith.', run: kcHang },
        { label: 'energy từ chối: hoàn tác', desc: 'energy trả 4xx ở bước đầu. Chỗ duy nhất có COMPENSATED.', run: compensate },
        { label: 'notification timeout', desc: 'Không biết notification đã xóa chưa: giữ trạng thái, gọi lại cùng Idempotency-Key.', run: notifTimeout },
      ],
      onReset: () => { Object.assign(st, { state: null, att: 0, err: '—', active: true, row: false, note: '', gone: false }); paint(); },
      intro: 'Chọn một kịch bản ở trên. Bảng tb_deletion_saga dưới hình cập nhật sau mỗi bước.',
      foot: 'Mô phỏng theo services/account.py. Thời gian rút gọn; 8 s, 2 s và 120 s là giá trị thật.',
    });

    panel = document.createElement('div');
    panel.innerHTML = `
      <div class="ribbon" style="padding:12px 14px 4px;display:flex;flex-wrap:wrap;gap:6px;align-items:center"></div>
      <div class="scroll" style="padding:4px 14px 12px"><table class="stack" style="font:12.5px var(--mono)"><thead><tr><th>id</th><th>state</th><th>attempts</th><th>last_error</th><th>tb_users.is_active</th></tr></thead><tbody class="tb"></tbody></table></div>
      <div class="note mono" style="padding:0 16px 12px;color:var(--muted);font-size:12.5px"></div>`;
    host.querySelector('.stage').after(panel);

    function paint() {
      if (!panel) return;
      const i = STATES.indexOf(st.state);
      const comp = st.state === 'COMPENSATED';
      panel.querySelector('.ribbon').innerHTML = STATES.map((n, k) => chip(n, k === i, k < i)).join('<span style="color:var(--muted)">›</span>') +
        (comp ? '<span style="color:var(--muted)">/</span>' + chip('COMPENSATED', true, false) : '');
      panel.querySelector('.tb').innerHTML = st.row
        ? `<tr><td data-l="id">${ID}…</td><td data-l="state"><b>${st.state}</b></td><td data-l="attempts">${st.att}</td><td data-l="last_error">${st.err}</td><td data-l="is_active">${st.gone ? '(dòng đã xóa)' : st.active}</td></tr>`
        : '<tr><td colspan="5" style="color:var(--muted)">chưa có dòng nào</td></tr>';
      panel.querySelector('.note').textContent = st.note;
    }
    async function save(label) { await s.send('a', 'sd', { color: 'info', ms: 380, label }); paint(); }

    async function begin() {
      s.say('Người dùng bấm xóa tài khoản: <b>DELETE /users/me</b>. <code>account</code> kiểm điều kiện, rồi trong <b>một commit</b> ghi dòng saga và khóa tài khoản.');
      s.log('DELETE /api/v1/users/me', 't');
      await s.send('app', 'a', { label: 'DELETE', ms: 450 });
      st.state = 'REQUESTED'; st.row = true; st.active = false;
      s.state('a', 'active');
      await save('INSERT saga + is_active=false');
      s.log(`INSERT tb_deletion_saga (id=${ID}…, state=REQUESTED); tb_users.is_active=false`, 'info');
    }
    // one erase call: returns 'ok' | 'fail'. outcome: ok | 4xx | timeout
    async function erase(svc, next, outcome) {
      const key = `${ID}:${{ e: 'energy', c: 'copilot', n: 'notification' }[svc]}`;
      s.say(`<code>account</code> gọi <b>${{ e: 'energy', c: 'copilot', n: 'notification' }[svc]}</b> xóa phần của nó, kèm <code>Idempotency-Key: ${key}</code>.`);
      s.log(`→ POST /internal/.../erase  Idempotency-Key: ${key}`, 't');
      s.state(svc, 'active');
      await s.send('a', svc, { label: 'erase', ms: 520 });
      if (outcome === 'ok') {
        await s.send(svc, 'a', { color: 'ok', label: '200', ms: 480 });
        s.state(svc, 'ok');
        st.state = next; await save(`state=${next}`);
        s.log(`← 200 · state=${next}`, 'ok');
        return 'ok';
      }
      if (outcome === '4xx') {
        await s.send(svc, 'a', { color: 'err', label: '403', ms: 480 });
        s.state(svc, 'err'); s.log('← 403 (từ chối rõ ràng)', 'err');
        return 'fail';
      }
      s.state(svc, 'warn');
      await s.wait(900);
      s.log('timeout 2 s: không biết bên kia đã xóa hay chưa', 'warn');
      return 'fail';
    }
    async function finish() {
      s.say('Xóa danh tính trong <b>Keycloak</b>. Bước này dùng tài khoản quản trị của account; 404 nghĩa là đã xóa rồi, vẫn tính là xong.');
      s.log('→ DELETE Keycloak user', 't'); s.state('k', 'active');
      await s.send('a', 'k', { label: 'delete', ms: 520 });
      await s.send('k', 'a', { color: 'ok', label: '204', ms: 480 });
      s.state('k', 'ok'); st.state = 'IDENTITY_DELETED'; await save('state=IDENTITY_DELETED');
      s.log('← 204 · state=IDENTITY_DELETED', 'ok');
      s.say('Cuối cùng <code>account</code> xóa dòng người dùng (kèm thành viên nhà và đồng ý, theo cascade) và ghi <b>DONE</b>.');
      st.state = 'DONE'; st.gone = true; await save('DELETE user, state=DONE');
      s.log('state=DONE · tb_users: đã xóa', 'ok');
    }
    async function front() {
      if (await erase('e', 'ENERGY_ERASED', 'ok') !== 'ok') return false;
      if (await erase('c', 'COPILOT_ERASED', 'ok') !== 'ok') return false;
      return true;
    }
    const reply = async (code, color, why) => { await s.send('a', 'app', { color, label: String(code), ms: 480 }); s.log(`← ${code} ${why}`, color === 'ok' ? 'ok' : color); };

    async function success() {
      await begin();
      await front();
      await erase('n', 'NOTIFICATION_ERASED', 'ok');
      await finish();
      s.say('Cả chuỗi xong trong thời gian chờ 8 s, nên <code>account</code> trả <b>204</b>. Người dùng không biết đã có saga phía sau.');
      await reply(204, 'ok', 'No Content · xong trong ≤ 8 s');
    }

    async function kcHang() {
      await begin();
      await front();
      await erase('n', 'NOTIFICATION_ERASED', 'ok');
      s.say('Giờ Keycloak <b>bị treo</b> (docker pause): nhận kết nối mà không trả lời.');
      s.log('→ DELETE Keycloak user (Keycloak treo)', 't'); s.state('k', 'warn');
      await s.send('a', 'k', { label: 'delete', ms: 520 });
      await s.wait(1500);
      s.clock('t = 8 s');
      s.say('Hết <b>8 giây</b> chờ (<code>saga_wait_s</code>). <code>account</code> cắt cuộc chờ. Saga vẫn ở <code>NOTIFICATION_ERASED</code>, dữ liệu không mất đường quay lại.');
      st.note = 'Dữ liệu ở energy, copilot, notification đã xóa; saga nhớ đang ở bước Keycloak.'; paint();
      await reply(202, 'warn', '{"saga_id":"7f3a…"} · chưa xong, đang xử lý nền');
      s.say('Trong lúc chờ, token cũ của người này gọi API: tài khoản đã bị khóa nên <code>ext_authz</code> trả <b>409 account_deleting</b>.');
      await s.send('app', 'a', { label: 'token cũ', ms: 450 });
      await reply(409, 'err', 'account_deleting');
      s.clock('t = 2 phút');
      s.say('Vòng quét 60 s thấy saga đứng yên quá <b>120 s</b>, gọi lại <code>run()</code>. Keycloak đã chạy lại (<code>unpause</code>).');
      s.log('sweeper: nối lại saga 7f3a… (idle > 120 s)', 'info'); s.state('k', 'active');
      st.note = '';
      await s.send('a', 'k', { label: 'delete', ms: 520 });
      await s.send('k', 'a', { color: 'ok', label: '204', ms: 480 });
      s.state('k', 'ok'); st.state = 'IDENTITY_DELETED'; await save('state=IDENTITY_DELETED');
      st.state = 'DONE'; st.gone = true; await save('DELETE user, state=DONE');
      s.log('state=DONE · khoảng 2 phút sau khi Keycloak chạy lại', 'ok');
      s.say('So với <b>monolith</b> (đo 02/12): gọi một lượt, Keycloak treo thì trả <b>503 sau 10 s</b>, dữ liệu đã xóa dở, người dùng phải tự gọi lại. Saga: <b>202 sau 8 s</b> và tự xong.');
      st.note = 'Monolith: 503 sau 10,0 s, xóa dở, người dùng gọi lại.   Saga: 202 sau 8,0 s, tự xong ~2 phút sau.'; paint();
    }

    async function compensate() {
      await begin();
      s.log('(energy sẽ từ chối)', 't');
      const r = await erase('e', 'ENERGY_ERASED', '4xx');
      if (r === 'fail') {
        s.say('<code>energy</code> từ chối rõ ràng bằng <b>4xx</b>. Đây là bước đầu, <b>chưa có dữ liệu nào bị xóa</b>, nên hoàn tác được: bật lại tài khoản.');
        st.active = true; st.state = 'COMPENSATED'; st.err = 'energy 403';
        await save('is_active=true, state=COMPENSATED');
        s.log('log: account delete 7f3a…: energy refused (403); compensated', 'warn');
        s.say('Người dùng nhận <b>503 account_delete_unavailable</b> và thử lại sau. Lỗi này là của hệ thống, người dùng không tự sửa được, nên không phải 409.');
        await reply(503, 'err', 'account_delete_unavailable');
      }
    }

    async function notifTimeout() {
      await begin();
      await front();
      s.say('Bước <code>notification</code> bị <b>timeout</b>. Có thể notification chưa nhận được, có thể đã xóa xong nhưng câu trả lời bị mất. Saga không phân biệt được.');
      await erase('n', 'NOTIFICATION_ERASED', 'timeout');
      st.att = 1; st.err = 'GatewayTimeoutError'; paint();
      await save('attempts=1, last_error');
      s.say('Vì thế saga <b>giữ nguyên</b> <code>COPILOT_ERASED</code>, không hoàn tác, và hỏi lại sau 0,5 s với <b>đúng cùng</b> <code>Idempotency-Key</code>.');
      s.log(`→ POST erase  Idempotency-Key: ${ID}:notification (lần 2, cùng khóa)`, 't');
      s.state('n', 'active');
      await s.send('a', 'n', { label: 'erase (lại)', ms: 520 });
      s.say('<code>notification</code> tra bảng <code>tb_idempotency</code>: khóa này đã xử lý rồi, nên <b>trả lại kết quả cũ, không xóa thêm</b>.');
      s.log('notification: Idempotency-Key đã có → trả kết quả cũ, xóa 0 dòng thêm', 'info');
      await s.send('n', 'a', { color: 'ok', label: '200', ms: 480 });
      s.state('n', 'ok'); st.state = 'NOTIFICATION_ERASED'; await save('state=NOTIFICATION_ERASED');
      await finish();
      await reply(204, 'ok', 'No Content');
    }
  }
}
