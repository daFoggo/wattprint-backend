/* Bài 06: ServiceClient. The simulator follows libs/wattprint_common/wattprint_common/http.py:
 * timeout 2 s per attempt, 3 attempts for GET or a write with Idempotency-Key, backoff 0.2 s * 2^n,
 * breaker opens after 5 failed attempts in a row (refused, timeout, 5xx), half-open lets one call
 * through, a 4xx or a success resets the counter, bulkhead refuses when max_concurrent are in flight. */
{
  const SCALE = 380; // real ms per simulated second at 1x
  const TRACK = 7; // seconds shown by a timeline row

  WP.lesson({
    id: 'service-client', n: 6, group: 'Giao tiếp', nav: 'ServiceClient',
    title: 'Gọi giữa các service: timeout, thử lại, circuit breaker, bulkhead',
    slides: [7], req: 'Yêu cầu 5 · cộng breaker, bulkhead',
    lead: 'Khi một service cần dữ liệu của service khác, nó gọi qua mạng, và mạng thì có lúc chậm hoặc đứt. ServiceClient là lớp dùng chung để mọi lời gọi đều có giới hạn thời gian, biết thử lại đúng lúc, và biết ngừng gọi một service đang hỏng.',
    html: `
<h2><span class="h">#</span>Vấn đề cần giải quyết</h2>
<p>Wappi (service <code>copilot</code>) trả lời câu "hôm nay nhà tôi dùng bao nhiêu điện" bằng cách hỏi service <code>energy</code>. Nếu <code>energy</code> treo, không trả lời mà cũng không báo lỗi, thì <code>copilot</code> sẽ chờ mãi. Người dùng nhìn màn hình quay vòng. Tệ hơn, mỗi người hỏi thêm lại tạo thêm một lời gọi đang chờ, cho tới khi chính <code>copilot</code> cạn tài nguyên. Một service hỏng kéo sập service khác: hiện tượng này gọi là <b>lỗi dây chuyền</b> (cascading failure).</p>
<div class="analogy"><b>Ví dụ đời thường</b> Bạn gọi điện cho tổng đài. Không ai nhấc máy thì bạn không cầm máy cả ngày: chờ một lúc thì cúp (<b>timeout</b>), gọi lại một hai lần (<b>thử lại</b>). Gọi mãi không được thì thôi, lát nữa mới gọi (<b>circuit breaker</b>). Công ty có 32 đường dây; hết đường thì người thứ 33 nghe báo bận ngay chứ không phải xếp hàng (<b>bulkhead</b>).</div>

<h2><span class="h">#</span>Từ đầu: bốn câu hỏi của một lời gọi</h2>
<p>Ba từ dùng suốt bài:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Từ</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td><b>Lời gọi</b></td><td>Một lần copilot cần dữ liệu của energy. Nhìn từ người dùng, đó là một việc.</td></tr>
<tr><td><b>Lần thử</b></td><td>Một lần gửi request thật trên mạng. Một lời gọi có thể gồm nhiều lần thử.</td></tr>
<tr><td><b>Treo</b></td><td>energy nhận kết nối nhưng không trả lời. Khác <b>chết hẳn</b>: từ chối kết nối ngay, nên bên gọi biết liền.</td></tr>
</tbody></table></div>
<p>Khi một service A gọi service B, <code>ServiceClient</code> phải trả lời bốn câu hỏi. Mỗi cơ chế là câu trả lời cho một câu. Các con số dưới đây là <b>mặc định</b> của <code>ServiceClient</code>, cũng là thông số của phép đo slide 7; đường gọi nào làm việc nặng thì đặt lại (mục "Mỗi đường gọi có thông số riêng").</p>
<ol class="steps">
<li><div><b>Timeout · chờ một lần thử bao lâu thì bỏ?</b><p>Gửi đi xong là bấm đồng hồ. Quá <b>2 s</b> chưa có trả lời thì cắt lần thử đó và tính là hỏng. "Mỗi lần thử tối đa 2 s" nghĩa là vậy: mỗi lần gửi chỉ chờ 2 s, không phải cả lời gọi chỉ được 2 s. Riêng bước mở kết nối chỉ chờ 0,5 s.</p><p class="meta">không có timeout: B treo thì A chờ mãi, người dùng nhìn vòng quay mãi</p></div></li>
<li><div><b>Thử lại · một lần thử hỏng thì làm gì?</b><p>Có khi chỉ là mạng chập một chút, nên gửi lại. Tối đa <b>3 lần thử</b>, nghỉ 0,2 s rồi 0,4 s giữa các lần để đích kịp hồi. Chỉ làm với <code>GET</code> hoặc request có <code>Idempotency-Key</code> (xem mục dưới). Khi B treo, một lời gọi tốn lâu nhất:</p>
<div class="tl"><span class="t" style="flex:2">thử 1 · 2 s</span><span class="w" style="flex:.2"></span><span class="t" style="flex:2">thử 2 · 2 s</span><span class="w" style="flex:.4"></span><span class="t" style="flex:2">thử 3 · 2 s</span></div>
<p class="meta">2 + 0,2 + 2 + 0,4 + 2 = 6,6 s, rồi trả 504</p></div></li>
<li><div><b>Circuit breaker · đích hỏng mãi thì sao?</b><p>Timeout và thử lại chỉ lo cho <b>một</b> lời gọi. Nếu B treo 5 phút, mỗi lời gọi mới vẫn mất 6,6 s để rồi nhận 504. 100 người dùng là 100 lần chờ vô ích, và B đang hỏng còn bị dồn thêm request.</p><p>Breaker là <b>bộ nhớ chung</b> cho mọi lời gọi từ A tới B. Nó đếm số lần thử hỏng liên tiếp. Đủ <b>5</b> thì ngắt: trong 30 s sau đó A không gửi gì tới B nữa, trả <span class="tag c503">503</span> ngay, trong 0 ms. Người dùng nhận thông báo lỗi ngay thay vì phải chờ. Hết 30 s, breaker cho một lời gọi đi thử.</p></div></li>
<li><div><b>Bulkhead · bao nhiêu lời gọi được chờ cùng lúc?</b><p>A phục vụ nhiều người một lúc, và mỗi lời gọi đang chờ B giữ một kết nối và bộ nhớ của A. Breaker không cứu được hai lúc: vài giây đầu trước khi đủ 5 lần hỏng, và khi B chỉ chậm (1,5 s, vẫn kịp trong 2 s nên không tính là hỏng). Lúc đó hàng trăm lời gọi có thể cùng chờ, A cạn tài nguyên, và cả việc không cần B cũng chậm theo.</p><p>Bulkhead đặt trần: tối đa <b>32</b> lời gọi tới B đang chờ cùng lúc; lời gọi thứ 33 nhận <span class="tag c503">503</span> ngay. Mỗi đích có trần riêng, nên B chậm không chiếm phần dành cho các đích khác.</p></div></li>
</ol>
<div class="callout info"><span class="t">nhớ một câu</span><p>Timeout và thử lại lo cho <b>một</b> lời gọi. Breaker lo cho <b>chuỗi</b> lời gọi theo thời gian. Bulkhead lo cho <b>số</b> lời gọi cùng lúc.</p></div>

<h2><span class="h">#</span>Bốn lớp bảo vệ trong một lớp dùng chung</h2>
<p>Mọi lời gọi HTTP giữa service đi qua <code>ServiceClient</code> trong <code>libs/wattprint_common/wattprint_common/http.py</code>. Không service nào tự viết cách gọi riêng, nên cách xử lý lỗi giống nhau ở mọi nơi. Địa chỉ đích lấy từ biến môi trường như <code>ENERGY_URL</code>, không viết cứng trong mã. Thứ tự trong mã: kiểm breaker trước, rồi bulkhead, rồi mới vào vòng thử, trong đó mỗi lần thử có timeout và hỏng thì chờ rồi thử lại.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Cơ chế</th><th>Mặc định</th><th>Chống chuyện gì</th></tr></thead>
<tbody>
<tr><td><b>Timeout</b></td><td>Chờ tối đa 2 s cho mỗi lần thử, riêng bước kết nối 0,5 s</td><td>Chờ vô hạn. Hết giờ thì trả <span class="tag c504">504</span> <code>energy_timeout</code></td></tr>
<tr><td><b>Thử lại</b></td><td>2 lần, tức tối đa 3 lần thử; chờ 0,2 s rồi 0,4 s giữa các lần</td><td>Lỗi thoáng qua (mạng chập chờn một giây). Chỉ áp cho <code>GET</code> hoặc request có <code>Idempotency-Key</code></td></tr>
<tr><td><b>Circuit breaker</b></td><td>Mở sau 5 lần thử hỏng liên tiếp, giữ 30 s</td><td>Tiếp tục dồn request vào một service đang hỏng. Lúc mở trả <span class="tag c503">503</span> ngay</td></tr>
<tr><td><b>Bulkhead</b></td><td>32 lời gọi cùng lúc tới một đích</td><td>Một đích treo giữ hết tài nguyên của bên gọi. Lời gọi thứ 33 nhận <span class="tag c503">503</span> ngay</td></tr>
</tbody></table></div>

<h3>Ba kết cục, người gọi luôn biết lỗi ở đâu</h3>
<div class="cols">
  <div class="card"><h4><span class="tag c4">4xx</span> trả nguyên</h4><p>Đích trả lời "không được" vì luật nghiệp vụ, ví dụ <code>403 home_read_only</code>. Hỏi lại y hệt vẫn nhận câu đó, nên không thử lại, và không tính là đích hỏng: bộ đếm của breaker về 0.</p></div>
  <div class="card"><h4><span class="tag c504">504</span> hết giờ</h4><p>Đích không trả lời trong thời gian cho phép, sau khi đã thử hết lượt. Mã lỗi <code>energy_timeout</code>.</p></div>
  <div class="card"><h4><span class="tag c503">503</span> không dùng được</h4><p>Đích từ chối kết nối, trả 5xx, breaker đang mở, hoặc bulkhead đã đầy. Mã lỗi <code>energy_unavailable</code>, kèm header <code>Retry-After</code> báo bao lâu nữa nên thử lại.</p></div>
</div>

<h2><span class="h">#</span>Vì sao chỉ thử lại GET</h2>
<p>Giả sử <code>copilot</code> gửi <code>POST</code> "tạo ngưỡng theo dõi" và bị timeout. Có hai khả năng: <code>energy</code> chưa nhận được, hoặc <code>energy</code> đã tạo xong nhưng câu trả lời bị mất trên đường về. Bên gọi không phân biệt được. Gửi lại thì trường hợp thứ hai sẽ tạo <b>hai</b> ngưỡng.</p>
<ul>
<li><code>GET</code> chỉ đọc, gửi lại bao nhiêu lần dữ liệu cũng không đổi. Tính chất này gọi là <b>idempotent</b>: làm một lần hay nhiều lần cho cùng một kết quả.</li>
<li>Request ghi mang <code>Idempotency-Key</code> thì cũng an toàn. Bên nhận lưu khóa vào bảng <code>tb_idempotency</code>; gặp lại khóa cũ thì trả kết quả lần trước, không làm lại. Saga xóa tài khoản dùng khóa dạng <code>&lt;saga_id&gt;:&lt;service&gt;</code>.</li>
<li>Request ghi không có khóa thì không bao giờ được tự thử lại.</li>
</ul>

<h2><span class="h">#</span>Circuit breaker: ba trạng thái</h2>
<div class="analogy"><b>Cầu dao điện trong nhà</b> Chập điện nhiều lần thì cầu dao nhảy, ngắt hẳn để dây không cháy. Một lúc sau bạn bật thử. Hết chập thì dùng tiếp, còn chập thì cầu dao nhảy lại.</div>
<ol class="steps">
<li><div><b>Đóng</b><p>Lời gọi đi bình thường. Mỗi lần thử hỏng (timeout, từ chối kết nối, 5xx) cộng 1 vào bộ đếm. Một lần thành công hoặc một 4xx đưa bộ đếm về 0. Breaker đếm <b>lần thử</b>, không đếm request: một request thử 3 lần mà hỏng cả 3 thì cộng 3.</p></div></li>
<li><div><b>Mở</b><p>Bộ đếm chạm 5 thì breaker mở trong 30 s. Mọi lời gọi trả <code>503 energy_unavailable</code> ngay, trong 0 ms, không gửi gì tới <code>energy</code>. Nếu breaker mở giữa một request đang thử lại, request đó dừng luôn, không thử nốt.</p></div></li>
<li><div><b>Nửa mở</b><p>Breaker <b>không tự đóng</b> khi hết giờ, vì chưa biết đích đã khỏe chưa. Hết 30 s, nó chuyển sang nửa mở: như hé cửa, cho đúng một request đi thử để dò. Request thử không phải do breaker tự gửi: đó là <b>request thật đầu tiên</b> tới sau khi hết giờ, ví dụ câu hỏi tiếp theo của một người dùng Wappi. Nếu không ai gọi energy thì breaker cứ nằm chờ. Thành công thì breaker đóng. Hỏng thì mở thêm 30 s. Trong lúc lời gọi thử đang chạy, các lời gọi khác nhận 503 với <code>Retry-After: 1</code>.</p></div></li>
</ol>

<h2><span class="h">▶</span>Mô phỏng: tự tay làm energy hỏng</h2>
<p>Chọn kịch bản, bấm <b>Bắt đầu</b> rồi <b>Bước tiếp</b>. Dưới sơ đồ là dòng thời gian: mỗi dòng một request, khối màu là một lần thử. Muốn tự gây lỗi thì mở <b>Tự thử</b> ở cuối khung.</p>
<div class="sim" data-sim="sc" data-title="copilot → ServiceClient → energy"></div>

<h2><span class="h">#</span>Đọc số đo trên slide 7</h2>
<p>Phép đo dùng <code>fault_breaker.sh</code>: <code>docker pause</code> làm <code>energy</code> treo (container còn đó, giữ kết nối nhưng không trả lời), rồi gửi request từ trong container <code>copilot</code>, gọi thẳng chứ không qua cổng Envoy. Để đo cho nhanh, script đặt thời gian mở breaker là 10 s thay vì 30 s. Script tự dựng một <code>ServiceClient</code> mặc định (2 s, thử lại 2 lần) trong container <code>copilot</code> để đo. Đường thật từ copilot tới energy dùng timeout 30 s và không thử lại (xem bảng ở mục mã nguồn).</p>
<div class="callout info"><span class="t">"hỏng" là gì</span><p>Một <b>lần thử hỏng</b> là một lần gửi mà energy không trả lời được: hết 2 s không có phản hồi (timeout), từ chối kết nối, hoặc trả mã 5xx. Còn 4xx là energy đã trả lời, chỉ là "không cho phép", nên không tính là hỏng và đưa bộ đếm về 0. Trong phép đo, energy bị pause nên mọi lần thử đều hỏng vì timeout. Bộ đếm là chung cho mọi request từ copilot tới energy, không đếm lại từ 0 khi sang request mới.</p></div>
<div class="scroll"><table class="stack">
<thead><tr><th>Dòng trên slide</th><th>Chuyện gì xảy ra</th><th>Bộ đếm</th><th>Kết quả</th></tr></thead>
<tbody>
<tr><td>Request 1</td><td>Thử 2 s, chờ 0,2 s, thử 2 s, chờ 0,4 s, thử 2 s. Cộng lại 6,6 s</td><td>3</td><td><span class="tag c504">504</span> 6,6 s</td></tr>
<tr><td>Request 2</td><td>Thử 2 s (đếm 4), chờ 0,2 s, thử 2 s (đếm 5): breaker mở, dừng luôn. 4,2 s</td><td>5</td><td><span class="tag c504">504</span> 4,2 s</td></tr>
<tr><td>Request 3 đến 5</td><td>Breaker mở, không gửi gì tới energy</td><td>5</td><td><span class="tag c503">503</span> 0 ms</td></tr>
<tr><td>Hết 10 s mở: thử 1 lần</td><td>Hết thời gian mở, breaker sang nửa mở, cho đúng một request đi dò (lúc đo đặt 10 s, thật 30 s). energy vẫn treo nên hỏng, breaker mở lại</td><td>5</td><td><span class="tag c504">504</span> 2,0 s</td></tr>
<tr><td>energy chạy lại</td><td>Lần thử thành công, breaker đóng</td><td>0</td><td><span class="tag ok">200</span> 6–9 ms</td></tr>
</tbody></table></div>
<p class="src">báo cáo Bảng 5.5 · docs/course/soa/api/fault-results.md · fault_breaker.py</p>
<div class="callout"><span class="t">ý chính</span><p>Không có breaker, request nào tới <code>energy</code> đang treo cũng mất 6,6 s (phép đo "tắt breaker": 3 request, mỗi request 6,6 s). Có breaker, từ request thứ 3 người dùng nhận lỗi ngay trong 0 ms, và <code>energy</code> không bị dồn thêm request trong lúc đang yếu.</p></div>
<div class="callout info"><span class="t">bài học</span><p>Lần đo đầu (09/12) phát hiện lời gọi thử ở trạng thái nửa mở vẫn thử lại đủ 3 lần, mất 6,6 s. Nhóm sửa để lời gọi thử chỉ chạy một lần, nên nay còn 2,0 s. Đây là ví dụ tốt cho câu "đo thay vì đoán" ở chương 8.</p></div>

<h2><span class="h">#</span>Bulkhead khác rate limit thế nào</h2>
<div class="analogy"><b>Vách ngăn trong thân tàu</b> Thủng một khoang thì nước chỉ ngập khoang đó, tàu vẫn nổi.</div>
<div class="cols">
  <div class="card"><h4>Bulkhead · ServiceClient</h4><p>Đếm số lời gọi <b>đang chờ cùng lúc</b> từ một service tới một service đích. Mặc định 32 (một <code>asyncio.Semaphore</code>). Đầy thì trả <span class="tag c503">503</span> ngay, không xếp hàng.</p><p class="meta">đo với giới hạn 4: 10 request cùng lúc → 4 lần 504 sau 2,0 s, 6 lần 503 ngay</p></div>
  <div class="card"><h4>Rate limit · Envoy</h4><p>Đếm số request <b>mỗi giây</b> đi vào cổng, 2 000 req/s cho cả cổng (<code>local_ratelimit</code>). Vượt thì trả <span class="tag c4">429</span> <code>gateway_busy</code>.</p><p class="meta">bảo vệ cả hệ thống trước lượng request từ bên ngoài</p></div>
</div>

<h2><span class="h">#</span>Trong mã nguồn và cấu hình</h2>
<div class="code" data-copy><div class="h"><span>libs/wattprint_common/wattprint_common/http.py · rút gọn</span></div><pre><span class="k">def</span> __init__(self, name, base_url, *, connect_s=<span class="s">0.5</span>, total_s=<span class="s">2.0</span>, retries=<span class="s">2</span>,
             backoff_s=<span class="s">0.2</span>, breaker_failures=<span class="s">5</span>, breaker_open_s=<span class="s">30.0</span>, max_concurrent=<span class="s">32</span>)

repeatable = method.upper() == <span class="s">"GET"</span> <span class="k">or</span> bool(idempotency_key)
attempts = <span class="s">1</span> + (self.retries <span class="k">if</span> repeatable <span class="k">else</span> <span class="s">0</span>)
...
<span class="k">if</span> r.status_code &lt; <span class="s">500</span>:          <span class="c"># 2xx hoặc 4xx: câu trả lời thật</span>
    self._failures, self._open_until, self._trial = <span class="s">0</span>, <span class="s">0.0</span>, <span class="k">False</span>
    <span class="k">return</span> r                      <span class="c"># a 4xx is the callee's answer, not a failure</span>
self._failed()                     <span class="c"># 5xx, timeout, từ chối kết nối: cộng 1</span>
<span class="k">if</span> last <span class="k">or</span> self._open_until &gt; time.monotonic():   <span class="c"># hết lượt, hoặc breaker vừa mở</span>
    <span class="k">raise</span> _unavailable(...)        <span class="c"># 503, hoặc GatewayTimeoutError 504 khi là timeout</span>
<span class="k">await</span> asyncio.sleep(self.backoff_s * <span class="s">2</span>**attempt)   <span class="c"># 0,2 s rồi 0,4 s</span></pre></div>

<h3>Mỗi đường gọi có thông số riêng</h3>
<p>Thông số mặc định không hợp với mọi việc. Lời gọi nào làm việc nặng thì đặt lại:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Đường gọi</th><th>Timeout</th><th>Thử lại</th><th>Lý do</th></tr></thead>
<tbody>
<tr><td><code>account</code> → <code>energy</code>, <code>copilot</code></td><td>2 s</td><td>2 lần</td><td>Mặc định</td></tr>
<tr><td><code>account</code> → <code>notification</code></td><td>2 s</td><td>1 lần</td><td>Bước saga, có <code>Idempotency-Key</code></td></tr>
<tr><td><code>copilot</code> → <code>account</code>, <code>notification</code></td><td>10 s</td><td>2 lần</td><td>Hỏi quyền và gửi thông báo, dùng cách thử lại mặc định</td></tr>
<tr><td><code>notification</code> → <code>account</code>, <code>energy</code></td><td>2 s</td><td>2 lần</td><td>Mặc định</td></tr>
<tr><td><code>energy</code> → <code>account</code></td><td>2 s</td><td>2 lần</td><td>Hỏi thành viên của nhà, nhớ kết quả 30 s</td></tr>
<tr><td><code>copilot</code> → công cụ ở <code>energy</code></td><td>30 s, công cụ ghi 130 s</td><td>Không</td><td>Một công cụ có thể quét nhiều tháng số đo</td></tr>
<tr><td><code>text2sql</code> → <code>energy</code> (kéo dữ liệu)</td><td>30 s</td><td>Không</td><td>Lần kéo hỏng thì bỏ cả lượt, lần sau kéo lại</td></tr>
<tr><td><code>energy</code> → <code>text2sql</code></td><td>120 s</td><td>Không</td><td>Mỗi lần gọi mô hình ngôn ngữ tốn tiền và không lặp lại được kết quả</td></tr>
<tr><td><code>copilot</code> → <code>text2sql</code> (luồng SSE)</td><td>120 s</td><td>Không</td><td>Gọi bằng <code>httpx</code> trực tiếp, chưa qua ServiceClient: một hạn chế đã ghi trong báo cáo</td></tr>
</tbody></table></div>
<p class="src">báo cáo Bảng 4.2, Bảng 5.1</p>

<h3>Vì sao 2 s không ngắn</h3>
<p>2 s chỉ dùng cho các lời gọi <b>tra cứu nhỏ</b> giữa service: hỏi hồ sơ nhà, danh sách người nhận thông báo, trạng thái cảnh báo. Các lời gọi này chạy trong cùng mạng Docker, đọc vài dòng trong database.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Lúc</th><th>Thời gian</th></tr></thead>
<tbody>
<tr><td>energy khỏe, một lời gọi tra cứu (đo ở slide 7)</td><td><b>6–9 ms</b></td></tr>
<tr><td>Timeout mặc định</td><td><b>2 000 ms</b>, gấp khoảng 200 lần bình thường</td></tr>
</tbody></table></div>
<p>Một lời gọi chậm hơn 2 s thì gần như chắc chắn đích đang có vấn đề, chờ thêm cũng không giúp gì. Ngoài ra, mỗi lời gọi nội bộ nằm <b>bên trong</b> một request của người dùng, và request đó đã có hạn ở Envoy. Hạn bên trong phải ngắn hơn hạn bên ngoài, để bên gọi còn kịp trả lỗi rõ ràng thay vì để Envoy cắt ngang.</p>
<div class="analogy"><b>Ví dụ thật: hỏi quyền cho route copilot</b> Envoy cho <code>ext_authz</code> tối đa <b>2 s</b>. Trong 2 s đó, account cần hỏi energy cài đặt AI của nhà: account tự giới hạn việc này <b>1 s</b>, và lời gọi tới energy chỉ <b>0,8 s</b>. energy chậm thì account dùng giá trị an toàn <code>daily</code> và vẫn trả lời Envoy kịp.</div>
<p>Việc nặng thì không dùng 2 s. Ví dụ copilot gọi công cụ ở energy đặt 30 s (công cụ ghi 130 s), energy gọi text2sql 120 s, và đều không thử lại.</p>



<h2><span class="h">▶</span>Thuyết trình slide 7</h2>
<p>Đọc to theo kịch bản. Chữ xanh là chỗ trỏ vào slide.</p>
<div class="say"><div class="h"><span>Slide 7 · ServiceClient · khoảng 1 phút 30</span><span>người nói: Hà</span></div><div class="b">
<p><span class="cue">chỉ hàng trên</span> Khi một service cần dữ liệu của service khác, ví dụ copilot cần số liệu ở energy, nó gọi qua ServiceClient, một lớp dùng chung. Địa chỉ đích lấy từ biến môi trường, ví dụ <code>ENERGY_URL</code>.</p>
<p>Bốn cơ chế: mỗi lần gửi chỉ chờ tối đa 2 s, quá thì bỏ; thử lại tối đa 3 lần thử, chỉ với GET hoặc request có Idempotency-Key; breaker nhớ lỗi chung cho mọi lời gọi, sau 5 lần thử hỏng liên tiếp thì thôi gọi đích đó và trả 503 ngay; bulkhead giới hạn 32 lời gọi cùng lúc tới một đích.</p>
<p><span class="cue">chỉ hàng thứ hai</span> Ba kết cục: 4xx là câu trả lời nghiệp vụ, trả nguyên, không thử lại. Hết giờ là 504. Không kết nối được, 5xx hoặc breaker mở là 503. Người gọi luôn biết lỗi ở nghiệp vụ hay ở hạ tầng.</p>
<p><span class="cue">chỉ các thanh</span> Nhóm cho energy treo bằng docker pause, rồi copilot gửi lần lượt từng request. Request 1 thử đủ 3 lần, 6,6 s. Request 2 thử thêm 2 lần là đủ 5 lần hỏng, breaker mở và dừng luôn, 4,2 s. Từ request 3, không gọi energy nữa, trả 503 trong 0 ms. Sau thời gian mở, breaker cho đúng một lần thử; energy chạy lại thì breaker đóng.</p>
<p><span class="cue">thẻ phải</span> Bulkhead: 10 request cùng lúc, giới hạn 4, thì 4 được vào và chờ, 6 bị từ chối ngay.</p>
</div></div>
`,
    sims: { sc: mountBreakerSim },
    qa: [
      { q: 'Vì sao breaker đếm lần thử mà không đếm request?', who: 'Giang', a: '<p>Một request thử lại 2 lần là 3 lần thử. Nếu energy đã chết, đếm theo lần thử giúp breaker mở sớm hơn: request thứ hai đã mở breaker, thay vì phải chờ 5 request (tới 33 s). Code: <code>_failed()</code> được gọi sau mỗi lần thử hỏng.</p>' },
      { q: '6,6 s của một request có vượt timeout của cổng Envoy không?', who: 'Hà', a: '<p>Mỗi route ở Envoy có timeout riêng. Route thường chờ 15 s, các route của account gọi Keycloak 10–20 s, nên đủ chỗ cho ba lần thử. Route nào ngắn hơn, ví dụ route công khai 5 s, thì client nhận 504 <code>gateway_timeout</code> của cổng trước. Riêng phép đo slide 7 gọi thẳng từ copilot, không qua cổng.</p>' },
      { q: 'Vì sao 4xx không làm breaker mở?', who: 'Giang', a: '<p>4xx nghĩa là energy vẫn sống và trả lời đúng, chỉ là luật nghiệp vụ không cho. Nếu tính 4xx là hỏng, năm người dùng không có quyền bấm liên tiếp sẽ làm breaker mở và chặn cả người có quyền. Vì vậy 4xx đưa bộ đếm về 0, giống thành công.</p>' },
      { q: 'Breaker mở rồi thì khi nào nó đóng lại?', who: 'Giang', a: '<p>Hết 30 s, breaker sang nửa mở và cho đúng một request đi thử. Request đó thành công thì breaker đóng. Hỏng thì mở thêm 30 s. Đo thật: sau <code>docker unpause</code>, request đầu tiên ở trạng thái nửa mở trả 200 trong 6–9 ms và breaker đóng ngay.</p>' },
      { q: 'Bulkhead khác rate limit chỗ nào?', who: 'Giang', a: '<p>Bulkhead ở ServiceClient, đếm số lời gọi đang chờ cùng lúc từ một service tới một đích, đầy thì 503. Rate limit ở Envoy, đếm số request mỗi giây vào cổng, 2 000 req/s, vượt thì 429. Một cái bảo vệ bên gọi khỏi đích chậm, cái kia bảo vệ hệ thống khỏi lượng request từ ngoài.</p>' },
      { q: 'Envoy cũng có circuit breaker, vì sao còn viết trong ServiceClient?', who: 'Giang', a: '<p>Envoy đặt <code>circuit_breakers</code> cho mỗi cluster (256 kết nối, 128 yêu cầu chờ, 256 yêu cầu đang xử lý), nhưng đó là đường từ client vào service. Lời gọi giữa service đi thẳng trong mạng Docker, không qua Envoy, nên cần breaker ở phía bên gọi. Nhóm không bật <code>outlier_detection</code> của Envoy vì mỗi cluster chỉ có một máy chủ.</p>' },
      { q: 'Đường copilot gọi text2sql có breaker không?', who: 'Giang', a: '<p>Chưa. Luồng SSE này gọi bằng httpx trực tiếp, timeout 120 s, không thử lại. Báo cáo ghi đây là hạn chế (Bảng 7.3): lỗi hiện ra dưới dạng kết quả công cụ báo lỗi, Wappi trả lời bằng các công cụ còn lại. Hướng sửa là bọc luồng SSE bằng một breaker riêng.</p>' },
    ],
    quiz: [
      { q: 'Vì sao Request 2 trên slide 7 chỉ mất 4,2 s chứ không phải 6,6 s?', o: ['Request 2 là POST nên không thử lại', 'Thử thêm 2 lần là đủ 5 lần hỏng, breaker mở và request dừng luôn', 'energy đã bắt đầu chạy lại', 'Bulkhead từ chối một lần thử'], a: 1, why: 'Request 1 để lại 3 lần hỏng. Request 2 thử 2 s (đếm 4), chờ 0,2 s, thử 2 s (đếm 5): breaker mở, code kiểm <code>self._open_until &gt; now</code> nên ném lỗi ngay. 2 + 0,2 + 2 = 4,2 s.' },
      { q: 'copilot gọi energy và nhận <code>403 home_read_only</code>. ServiceClient làm gì?', o: ['Thử lại 2 lần vì có thể do mạng', 'Tính là một lần hỏng và trả 503', 'Trả nguyên 403, không thử lại, bộ đếm breaker về 0', 'Đổi thành 504'], a: 2, why: '4xx là câu trả lời nghiệp vụ. Code: <code>if r.status_code &lt; 500</code> thì đặt <code>_failures = 0</code> rồi trả về nguyên response.' },
      { q: 'Breaker đã mở được 30 s. Request tiếp theo thì sao?', o: ['Breaker tự đóng, mọi request đi qua', 'Nửa mở: đúng một request được thử, thành công thì đóng, hỏng thì mở lại', 'Vẫn mở tới khi có người khởi động lại', 'Mọi request đều được thử lại 3 lần'], a: 1, why: 'Trạng thái nửa mở cho một lời gọi thử. Trong lúc nó chạy, các lời gọi khác nhận 503 với <code>Retry-After: 1</code>.' },
      { q: 'copilot gửi <code>POST</code> không có <code>Idempotency-Key</code> tới energy đang treo. Mất bao lâu và trả gì?', o: ['6,6 s, 504', '2 s, 504: chỉ thử một lần vì ghi không có khóa không được thử lại', '0 ms, 503', '2 s, 503'], a: 1, why: '<code>repeatable</code> sai nên <code>attempts = 1</code>. Một lần thử hết 2 s thì ném <code>GatewayTimeoutError</code>, tức 504.' },
      { q: 'Điểm khác giữa bulkhead và rate limit của Envoy?', o: ['Giống nhau, chỉ khác chỗ đặt', 'Bulkhead đếm lời gọi đang chờ cùng lúc tới một đích (503); rate limit đếm request mỗi giây vào cổng (429)', 'Bulkhead đếm request mỗi giây của mỗi người dùng; rate limit đếm kết nối', 'Bulkhead tách database theo service'], a: 1, why: 'Bulkhead 32 lời gọi cùng lúc ở ServiceClient. Rate limit 2 000 req/s cho cả cổng ở Envoy.' },
      { q: 'energy từ chối kết nối (container đã dừng hẳn). Request GET trả gì?', o: ['504 energy_timeout', '503 energy_unavailable', '500', '200 từ cache'], a: 1, why: 'Từ chối kết nối là <code>httpx.TransportError</code>, nhánh này trả <code>_unavailable</code>, tức 503. Chỉ timeout mới thành 504.' },
    ],
  });

  function mountBreakerSim(host) {
    const st = { failures: 0, openUntil: 0, trial: false, now: 0, rows: 0, busy: false };
    let panel, s;
    const BF = 5;
    const openS = () => +(s.opt('open') || 10);
    const mode = () => s.opt('mode') || 'hang';
    const fmt = x => (x < 1 ? `${Math.round(x * 1000)} ms` : `${x.toFixed(1).replace('.', ',')} s`);

    s = WP.sim(host, {
      w: 760, h: 230,
      zones: [{ x: 150, y: 40, w: 460, h: 150, label: 'ServiceClient · dùng chung' }],
      nodes: [
        { id: 'c', x: 14, y: 85, w: 116, h: 60, label: 'copilot', sub: 'bên gọi' },
        { id: 'to', x: 386, y: 92, w: 100, h: 46, label: 'Timeout', sub: '2 s/lần thử', kind: 'gw' },
        { id: 're', x: 496, y: 92, w: 100, h: 46, label: 'Thử lại', sub: '≤3 lần thử', kind: 'gw' },
        { id: 'br', x: 166, y: 92, w: 100, h: 46, label: 'Breaker', sub: 'mở sau 5', kind: 'gw' },
        { id: 'bh', x: 276, y: 92, w: 100, h: 46, label: 'Bulkhead', sub: '32 cùng lúc', kind: 'gw' },
        { id: 'e', x: 630, y: 85, w: 116, h: 60, label: 'energy', sub: 'ENERGY_URL' },
      ],
      edges: [{ a: 'c', b: 'e', arrow: false, via: [[640, 115]] }],
      toggles: [
        { id: 'mode', label: 'energy đang', value: 'hang', options: [['ok', 'khỏe'], ['hang', 'treo (pause)'], ['down', 'dừng hẳn'], ['e5xx', 'trả 500'], ['e4xx', 'trả 403']], onChange: () => paint() },
        { id: 'open', label: 'breaker mở', value: '10', options: [['10', '10 s (như phép đo)'], ['30', '30 s (thật)']] },
      ],
      controls: [
        { label: 'Phép đo slide 7', desc: 'Phát lại đúng phép đo ngày 18/12: energy treo, copilot gửi lần lượt 7 request (request 1, 2, 3 đến 5, lần nửa mở, lần sau khi energy chạy lại). Xem vì sao có các con số 6,6 s, 4,2 s và 0 ms.', run: replay },
        { label: 'Bulkhead', desc: 'Gửi 10 request cùng lúc tới energy đang treo, giới hạn 4 lời gọi cùng lúc. Xem request nào được vào, request nào bị từ chối.', run: bulkhead },
      ],
      onReset: () => { Object.assign(st, { failures: 0, openUntil: 0, trial: false, now: 0, rows: 0, busy: false }); panel && (panel.querySelector('.rows').innerHTML = ''); paint(); },
      foot: 'Mô phỏng theo http.py. Thời gian hiển thị là thời gian thật của phép đo; hình chạy nhanh hơn thực tế.',
    });

    panel = document.createElement('div');
    const acts = document.createElement('span');
    acts.style.display = 'contents';
    acts.innerHTML = `<span class="lbl">gửi một request</span>
        <button type="button" class="btn" data-a="get">GET</button>
        <button type="button" class="btn" data-a="post">POST không khóa</button>
        <button type="button" class="btn" data-a="postk">POST có Idempotency-Key</button>
        <button type="button" class="btn" data-a="skip">Chờ hết thời gian mở</button>
        <button type="button" class="btn" data-a="reset">Làm lại</button>`;
    host.querySelector('.ctl').appendChild(acts);
    panel.innerHTML = `
      <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line);border-top:1px solid var(--line);border-bottom:1px solid var(--line)">
        <div style="background:var(--panel);padding:12px 16px"><div class="mono" style="color:var(--muted);font-size:12px">trạng thái breaker</div><div class="brs mono" style="font-size:17px;font-weight:700;margin-top:4px"></div></div>
        <div style="background:var(--panel);padding:12px 16px"><div class="mono" style="color:var(--muted);font-size:12px">lần thử hỏng liên tiếp</div><div class="cnt" style="display:flex;gap:6px;margin-top:8px"></div></div>
        <div style="background:var(--panel);padding:12px 16px"><div class="mono" style="color:var(--muted);font-size:12px">đồng hồ mô phỏng</div><div class="clk mono" style="font-size:17px;font-weight:700;margin-top:4px">0 ms</div></div>
      </div>
      <div class="mono" style="padding:10px 14px 0;color:var(--muted);font-size:12px">dòng thời gian · mỗi dòng một request · khối màu = một lần thử · vạch xám = chờ trước khi thử lại · thang 0–7 s</div>
      <div class="rows" style="padding:8px 14px 12px;display:grid;gap:6px"></div>`;
    host.querySelector('.stage').after(panel);
    const rowsBox = panel.querySelector('.rows');

    function paint() {
      if (!panel) return;
      const b = panel.querySelector('.brs');
      let txt, col;
      if (st.trial) { txt = 'Nửa mở · đang thử 1 request'; col = 'var(--warn)'; }
      else if (st.openUntil > st.now) { txt = `Mở · còn ${Math.ceil(st.openUntil - st.now)} s`; col = 'var(--err)'; }
      else if (st.openUntil) { txt = 'Hết giờ mở · request sau là lần thử'; col = 'var(--warn)'; }
      else { txt = 'Đóng · gọi bình thường'; col = 'var(--ok)'; }
      b.textContent = txt; b.style.color = col;
      panel.querySelector('.cnt').innerHTML = Array.from({ length: BF }, (_, i) => `<span style="width:22px;height:22px;border:1.5px solid ${i < st.failures ? 'var(--err)' : 'var(--line2)'};background:${i < st.failures ? 'var(--err)' : 'transparent'}"></span>`).join('');
      panel.querySelector('.clk').textContent = fmt(st.now).replace(' ms', ' ms');
      s.state('br', st.trial ? 'warn' : st.openUntil > st.now ? 'err' : st.openUntil ? 'warn' : '');
      s.badge('br', st.trial ? 'NỬA MỞ' : st.openUntil > st.now ? 'MỞ' : st.openUntil ? 'CHỜ THỬ' : 'ĐÓNG', st.openUntil || st.trial ? (st.trial || st.openUntil <= st.now ? 'warn' : 'err') : 'ok');
      s.state('e', { ok: 'ok', hang: 'warn', down: 'off', e5xx: 'err', e4xx: 'info' }[mode()]);
    }

    function addRow(label) {
      st.rows++;
      const r = document.createElement('div');
      r.style.cssText = 'display:grid;grid-template-columns:110px minmax(0,1fr) 92px;gap:10px;align-items:center;font:12.5px var(--mono)';
      r.innerHTML = `<span style="color:var(--ink2)">${label}</span><span class="tr" style="position:relative;height:22px;background:var(--sunk);overflow:hidden"></span><span class="res" style="text-align:right;color:var(--muted)">…</span>`;
      rowsBox.appendChild(r);
      while (rowsBox.children.length > 10) rowsBox.firstChild.remove();
      return r;
    }
    function seg(r, t0, color, thin) {
      const d = document.createElement('i');
      d.style.cssText = `position:absolute;left:${(100 * t0) / TRACK}%;top:${thin ? 9 : 2}px;height:${thin ? 4 : 18}px;width:0;background:${color}`;
      r.querySelector('.tr').appendChild(d);
      return w => (d.style.width = `${Math.max(0.4, (100 * w) / TRACK)}%`);
    }
    // advance the simulated clock by sec, growing a segment while it runs
    async function tick(sec, grow) {
      const steps = Math.max(1, Math.round(sec * 10));
      for (let i = 1; i <= steps; i++) {
        await s.wait((sec * SCALE) / steps);
        st.now += sec / steps;
        grow?.((sec * i) / steps);
        paint();
      }
    }
    function done(r, code, dt, why) {
      const cls = code === 200 ? 'ok' : code === 504 ? 'c504' : code === 503 ? 'c503' : 'c4';
      r.querySelector('.res').innerHTML = `<span class="tag ${cls}">${code}</span> ${fmt(dt)}`;
      s.log(`← ${code} ${why} · ${fmt(dt)}`, code === 200 ? 'ok' : code === 504 ? 'warn' : code === 503 ? 'err' : 'info');
    }

    async function request(method, key, narrate = true) {
      const say = h => narrate && s.say(h);
      const n = st.rows + 1;
      const r = addRow(`#${n} ${method}${key ? '+key' : ''}`);
      const t0 = st.now;
      s.log(`→ request #${n}: ${method} /internal/tools/...${key ? ' (Idempotency-Key)' : ''}`, 't');
      // breaker check (_check_breaker)
      if (st.openUntil > st.now) {
        s.state('br', 'err'); await s.send('c', 'br', { color: 'err', ms: 380 });
        say(`Breaker đang <b>mở</b>: trả <b>503</b> ngay trong 0 ms, không gửi gì tới energy.`);
        done(r, 503, 0, 'energy_unavailable (breaker mở, không gọi energy)'); return;
      }
      let trial = false;
      if (st.openUntil) { st.trial = true; trial = true; st.failures = BF - 1; paint(); say('Hết thời gian mở: breaker sang <b>nửa mở</b>, cho đúng request này đi thử.'); s.log('breaker: nửa mở, request này là lần thử', 'warn'); }
      const repeatable = method === 'GET' || key;
      const attempts = 1 + (repeatable ? 2 : 0);
      try {
        for (let a = 0; a < attempts; a++) {
          const last = a === attempts - 1;
          s.state('to', 'active'); s.state('re', a ? 'active' : ''); s.state('bh', 'active');
          s.log(`  lần thử ${a + 1}/${attempts}`, 't');
          const m = mode();
          const grow = seg(r, st.now - t0, m === 'hang' ? 'var(--warn)' : m === 'ok' || m === 'e4xx' ? 'var(--ok)' : 'var(--err)');
          await s.send('c', 'e', { color: 'brand', ms: 420, label: `thử ${a + 1}` });
          if (m === 'ok' || m === 'e4xx') {
            await tick(0.008, grow);
            await s.send('e', 'c', { color: m === 'ok' ? 'ok' : 'info', ms: 420, label: m === 'ok' ? '200' : '403' });
            Object.assign(st, { failures: 0, openUntil: 0, trial: false }); paint();
            say(m === 'ok' ? 'energy trả lời. Bộ đếm về 0, breaker <b>đóng</b>.' : 'energy trả <b>403</b>: câu trả lời nghiệp vụ. ServiceClient trả nguyên, không thử lại, bộ đếm về 0.');
            done(r, m === 'ok' ? 200 : 403, st.now - t0, m === 'ok' ? 'OK' : 'home_read_only (trả nguyên)'); return;
          }
          const kind = m === 'hang' ? 'timeout' : m === 'down' ? 'refused' : '500';
          if (m === 'hang') { say(`Lần thử ${a + 1}: energy giữ kết nối mà không trả lời. Chờ đủ <b>2 s</b> thì cắt (timeout).`); await tick(2, grow); }
          else { await tick(m === 'down' ? 0.005 : 0.02, grow); }
          st.failures++; st.trial = false;
          if (st.failures >= BF) { st.openUntil = st.now + openS(); s.log(`breaker: ${BF} lần hỏng liên tiếp → MỞ ${openS()} s`, 'err'); }
          paint();
          s.log(`  hỏng (${kind}) · bộ đếm ${st.failures}/${BF}`, 'err');
          const opened = st.openUntil > st.now;
          if (last || opened) {
            const code = kind === 'timeout' ? 504 : 503;
            say(opened && !last ? `Bộ đếm chạm <b>${BF}</b>: breaker mở giữa chừng, request dừng luôn, không thử nốt. Trả <b>${code}</b>.` : `Hết lượt thử. Trả <b>${code}</b>${code === 504 ? ' (hết giờ)' : ' (không dùng được)'}.`);
            done(r, code, st.now - t0, code === 504 ? 'energy_timeout' : 'energy_unavailable'); return;
          }
          const back = 0.2 * 2 ** a;
          say(`Thử lại được vì là ${method === 'GET' ? 'GET' : 'request có Idempotency-Key'}. Chờ <b>${String(back).replace('.', ',')} s</b> rồi thử lần ${a + 2}.`);
          await tick(back, seg(r, st.now - t0, 'var(--muted)', true));
        }
      } finally {
        if (trial) st.trial = false;
        ['to', 're', 'bh'].forEach(x => s.state(x, ''));
        paint();
      }
    }

    async function guard(f) {
      if (st.busy) return;
      st.busy = true;
      acts.querySelectorAll('button').forEach(b => (b.disabled = b.dataset.a !== 'reset'));
      try { await f(); } catch (e) { if (e !== WP.CANCEL) { console.error(e); s.log('lỗi mô phỏng: ' + e.message, 'err'); } }
      st.busy = false;
      acts.querySelectorAll('button').forEach(b => (b.disabled = false));
    }
    async function skip() {
      if (st.openUntil <= st.now) { s.say('Breaker không mở, không có gì để chờ.'); return; }
      s.say(`Chờ <b>${Math.ceil(st.openUntil - st.now)} s</b> cho hết thời gian mở…`);
      await tick(st.openUntil - st.now + 0.05);
      s.say('Hết thời gian mở. Request kế tiếp sẽ là lần thử của trạng thái <b>nửa mở</b>.');
    }
    acts.addEventListener('click', e => {
      const a = e.target.closest('button')?.dataset.a; if (!a) return;
      if (a === 'reset') { s.reset(); s.say('Đã đặt lại. Bộ đếm 0, breaker đóng.'); return; }
      guard(() => (a === 'skip' ? skip() : request(a === 'get' ? 'GET' : 'POST', a === 'postk')));
    });

    const setMode = v => { host.querySelector(`[data-tg="mode"] [data-v="${v}"]`).click(); };
    async function replay() {
      setMode('hang');
      host.querySelector('[data-tg="open"] [data-v="10"]').click();
      st.busy = true;
      try {
        s.say('Nhóm cho energy <b>treo</b> bằng <code>docker pause</code>: container còn sống nhưng không trả lời. copilot gửi lần lượt từng request GET. Bấm <b>Bước tiếp</b>.');
        await s.wait(300);
        s.say('<b>Request 1</b>: thử 2 s, hỏng; chờ 0,2 s; thử 2 s, hỏng; chờ 0,4 s; thử 2 s, hỏng. Tổng <b>6,6 s</b>, trả 504. Bộ đếm lên 3.');
        await request('GET', false, false);
        s.say('<b>Request 2</b>: thử thêm 2 lần là bộ đếm chạm <b>5</b>. Breaker mở giữa chừng nên request dừng luôn, không thử lần 3. Tổng <b>4,2 s</b>, trả 504.');
        await request('GET', false, false);
        s.say('<b>Request 3 đến 5</b>: breaker đang mở. ServiceClient trả <b>503 ngay, 0 ms</b>, không gửi gì tới energy. Người dùng khỏi chờ, energy khỏi bị dồn.');
        for (let i = 0; i < 3; i++) await request('GET', false, false);
        s.say('Chờ hết thời gian mở (phép đo đặt <b>10 s</b>, giá trị thật 30 s).');
        await skip();
        s.say('<b>Nửa mở</b>: cho đúng <b>một</b> lần thử. energy vẫn treo nên lần thử hỏng sau 2,0 s, breaker mở lại.');
        await request('GET', false, false);
        s.say('Giờ cho energy chạy lại bằng <code>docker unpause</code>, rồi chờ hết thời gian mở.');
        setMode('ok');
        await skip();
        s.say('Lần thử nửa mở <b>thành công</b> trong vài ms: breaker <b>đóng</b>, bộ đếm về 0. Năm dòng vừa chạy chính là năm dòng trên slide 7.');
        await request('GET', false, false);
      } finally { st.busy = false; }
    }
    async function bulkhead() {
      setMode('hang');
      s.say('Đo riêng bulkhead: giới hạn <b>4</b> (thật là 32), không thử lại, tắt breaker. Gửi <b>10 request cùng lúc</b> tới energy đang treo.');
      s.log('bulkhead max_concurrent=4, retries=0, breaker tắt', 't');
      await s.wait(300);
      s.say('4 request đầu được vào và chờ energy. Request thứ 5 tới 10 thấy đã đủ 4 chỗ nên nhận <b>503 ngay</b>.');
      const rows = Array.from({ length: 10 }, (_, i) => addRow(`#${i + 1} GET`));
      s.state('bh', 'active');
      await Promise.all(rows.map(async (r, i) => {
        if (i >= 4) {
          await s.send('c', 'bh', { color: 'err', ms: 300 + i * 40 });
          done(r, 503, 0, `#${i + 1} bị từ chối ngay (đã có 4 lời gọi đang chờ)`); return;
        }
        const grow = seg(r, 0, 'var(--warn)');
        await s.send('c', 'e', { color: 'brand', ms: 420 + i * 60 });
        for (let k = 1; k <= 20; k++) { await s.wait((2 * SCALE) / 20); grow((2 * k) / 20); }
        done(r, 504, 2, `#${i + 1} được vào, chờ hết 2 s`);
      }));
      s.state('bh', '');
      await s.wait(10);
      s.say('Kết quả giống phép đo: <b>4 × 504</b> sau 2,0 s (được vào và chờ), <b>6 × 503</b> ngay (không còn chỗ). copilot không bao giờ có hơn 4 lời gọi kẹt ở energy.');
    }
  }
}
