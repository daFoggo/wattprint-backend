"""Builds index.html: a one-screen-per-step replay of a real demo.sh run (runs/stepN.ansi, from record.sh).

    bash docs/course/soa/demo-replay/record.sh     # record again on the local stack
    python docs/course/soa/demo-replay/build.py    # then rebuild the page

Each step shows its setup, an animated diagram (sims.js on the study site's stage.js) that drives the
recorded terminal output line by line, and the result in large type.
Tokens come from the study site's style.css (the Expo palette, mono, square corners).
"""

import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
RUNS = HERE / "runs"
STUDY_CSS = HERE.parent / "study" / "style.css"
STAGE_JS = HERE.parent / "study" / "stage.js"  # the lessons' diagram engine, reused as is

# What each step asks, why, what the script does, and what the result proves. Numbers are read off the
# recorded runs; build() asserts the key ones are there. A term gets its gloss in brackets the first time it appears.
STEPS = [
    {
        "title": "Dựng cả hệ thống",
        "q": "Một lệnh có dựng được cả hệ thống, và mọi phần đều chạy không?",
        "why": "Nếu phải dựng tay từng phần, chỉ cần thiếu một service là demo và chấm bài hỏng.",
        "do": ["<code>docker compose up -d --wait</code> dựng 22 service và chờ tất cả healthy (báo đang chạy tốt). Đã dựng trước buổi học; lần đầu mất khoảng 10 phút vì phải nạp dữ liệu mẫu.",
               "<code>scripts/smoke_up.sh</code> (kiểm nhanh sau khi dựng) xem health của 5 service, gọi cổng Envoy và text2sql.",
               "Lấy token khách cho nhà demo 2, rồi gọi một route thật: <code>/energy/overview</code>."],
        "result": [("PASS", "ok", "mọi mục kiểm đều qua, trong 8 s"), ("5/5", "ok", "5 service báo healthy"), ("200", "ok", "route thật trả dữ liệu qua cổng")],
        "verdict": "một lệnh dựng đủ hệ thống, và hệ thống trả lời đúng ngay sau đó.",
        "must": ["smoke: PASS"],
        "say": "Câu hỏi: một lệnh có dựng được cả hệ thống không? Chúng tôi chạy docker compose rồi smoke test. Kết quả PASS trong 8 s: cả 5 service chạy và trả dữ liệu qua cổng.",
    },
    {
        "title": "Luồng chính qua Envoy",
        "q": "Request có đi đúng đường không: qua cổng, được kiểm token và quyền, rồi tới đúng service?",
        "why": "Nếu cổng không kiểm, ai cũng gọi được API. Nếu service không giữ quy tắc, người chỉ được xem vẫn sửa được dữ liệu.",
        "do": ["Gọi qua Envoy (cổng chung đứng trước mọi service, <code>:21093</code>): <code>/health</code> công khai, rồi một route cần đăng nhập nhưng không kèm token (JWT: thẻ đăng nhập có chữ ký).",
               "Đăng nhập khách demo, vai trò viewer (chỉ được xem); Keycloak (máy chủ đăng nhập) ký token. Gọi 4 service; mỗi lần Envoy hỏi account về quyền qua ext_authz (kiểm quyền ngay tại cổng).",
               "Cố ý phạm quy tắc: viewer sửa thông tin nhà, khách tự xóa tài khoản."],
        "result": [("401", "warn", "không token: cổng chặn, không tới service"), ("200 ×4", "ok", "có token: tới đúng account, energy, notification, copilot"),
                   ("403", "warn", "viewer sửa nhà: service từ chối, code home_read_only"), ("403", "warn", "khách tự xóa: service từ chối, code guest_account")],
        "verdict": "cổng chặn request không có token; quy tắc nghiệp vụ do từng service giữ, trả mã lỗi rõ ràng.",
        "must": ["home_read_only", "guest_account", "invalid_credentials"],
        "say": "Câu hỏi: request có đi đúng đường không? Chúng tôi gọi không token, có token, rồi cố ý phạm quy tắc. Không token thì cổng trả 401; có token thì 4 service đều 200; phạm quy tắc thì service trả 403 kèm code cố định.",
    },
    {
        "title": "Tắt account: cổng fail-closed",
        "q": "Nếu dịch vụ kiểm quyền (account) chết, cổng có cho request lọt qua không?",
        "why": "Nếu lọt, người không có quyền vẫn đọc được dữ liệu.",
        "do": ["Gọi 5 route khi mọi thứ chạy: 2 route công khai, 3 route cần đăng nhập.",
               "Tắt container account (<code>docker stop</code>) rồi gọi lại 5 route.",
               "Bật lại account, chờ healthy, gọi lần nữa."],
        "result": [("503", "err", "route cần đăng nhập bị chặn sau khoảng 1 s, không lọt"), ("200", "ok", "/health, /homes/provinces: phần công khai vẫn chạy"), ("200", "ok", "bật lại là tự hồi phục, không cần làm gì thêm")],
        "verdict": "cổng fail-closed (không kiểm được quyền thì chặn hết): mất account thì không request nào lọt, phần công khai không bị kéo theo.",
        "must": ["503", "/homes/provinces", "1007 ms"],
        "say": "Câu hỏi: account chết thì cổng có cho lọt không? Chúng tôi tắt account giữa chừng và gọi 5 route. Route cần đăng nhập nhận 503 sau khoảng 1 s, route công khai vẫn 200, bật lại là về 200. Cổng chặn chứ không cho qua.",
    },
    {
        "title": "Treo energy: breaker, bulkhead",
        "q": "Khi một service treo, service đang gọi nó có bị kéo chậm theo không?",
        "why": "Nếu request nào cũng phải chờ service treo, mọi luồng xử lý bị giữ lại và cả hệ thống chậm theo.",
        "do": ["copilot gọi energy qua ServiceClient (bộ gọi dùng chung: mỗi lần thử chờ tối đa 2 s, GET được thử lại 2 lần). Giữa chừng, tạm dừng energy (<code>docker pause</code>).",
               "Gọi tiếp. Circuit breaker (ngắt mạch: hỏng 5 lần liên tiếp thì thôi gọi một lúc) mở; sau 10 s cho 1 request thử. Rồi so với khi tắt breaker.",
               "Gửi 10 request cùng lúc qua bulkhead (vách ngăn: giới hạn số lời gọi cùng lúc tới một service, mặc định 32, ở đây 4). Cuối cùng bỏ dừng energy."],
        "result": [("504", "warn", "request 1 và 2 chờ rồi báo hết giờ: 6,6 s và 4,2 s"), ("503", "err", "request 3–5 bị từ chối ngay, 0 ms: breaker đã mở"),
                   ("4 + 6", "warn", "bulkhead: 4 lời gọi chờ rồi 504, 6 lời gọi bị từ chối ngay"), ("200", "ok", "energy chạy lại thì breaker đóng, gọi bình thường")],
        "verdict": "service treo chỉ làm chậm vài request đầu, sau đó lỗi trả về ngay. Tắt breaker thì request nào cũng chờ 6,6 s.",
        "must": ["6612 ms", "4207 ms", "energy_unavailable", "6610 ms"],
        "say": "Câu hỏi: energy treo thì copilot có bị kéo chậm không? Chúng tôi tạm dừng energy và gọi liên tục. Hai request đầu chờ rồi 504; sau 5 lần hỏng breaker mở, các request sau nhận 503 ngay. Bulkhead chỉ cho 4 lời gọi cùng lúc. Lỗi không lan ra.",
    },
    {
        "title": "Tin hỏng vào DLQ",
        "q": "Một tin nhắn hỏng có làm kẹt hàng đợi sự kiện không?",
        "why": "Nếu tin hỏng bị giao lại mãi, các tin xếp sau nó không bao giờ được xử lý.",
        "do": ["Phát vào RabbitMQ (exchange <code>wattprint.events</code>) một tin mà consumer (bên nhận) không đọc được.",
               "Hàng đợi <code>core.energy.member</code> là quorum queue (loại hàng đợi đếm số lần giao), đặt <code>x-delivery-limit 5</code>: giao tối đa 6 lần.",
               "Chạy <code>replay_dlq</code> đưa tin từ DLQ (hàng đợi lỗi: nơi giữ tin hỏng để xem sau) về lại."],
        "result": [("6", "warn", "lần giao, rồi hàng đợi thôi giao tin này"), (".dlq = 1", "err", "tin hỏng nằm riêng ở hàng đợi lỗi, không chặn tin khác"), ("replay", "ok", "đưa về được; tin vẫn hỏng nên lại vào DLQ sau 6 lần")],
        "verdict": "tin hỏng bị tách ra sau 6 lần giao, hàng đợi chính chạy tiếp, và gửi lại được khi đã sửa.",
        "must": ["dead-lettered after 6", "replay_dlq moved 1"],
        "say": "Câu hỏi: một tin hỏng có làm kẹt hàng đợi không? Chúng tôi phát một tin không đọc được. Hàng đợi giao 6 lần rồi chuyển nó sang hàng đợi lỗi, các tin sau vẫn chạy. Sửa xong thì replay_dlq đưa tin về.",
    },
    {
        "title": "Bộ Postman qua cổng",
        "q": "Các API có trả đúng như mô tả khi được gọi qua cổng như một app thật không?",
        "why": "Thử từng service riêng sẽ bỏ sót lỗi ở cổng: token, kiểm quyền, định tuyến.",
        "do": ["Chạy newman (Postman chạy bằng dòng lệnh) với 4 collection (bộ request mẫu), mỗi service một bộ.",
               "Mọi request đi qua Envoy như app thật.",
               "Có request cố ý phạm quy tắc, để kiểm cả mã lỗi 4xx."],
        "result": [("64", "ok", "request gửi qua cổng"), ("96", "ok", "assertion (điều kiện kiểm trên phản hồi)"), ("0", "ok", "lỗi: mọi điều kiện đều đúng")],
        "verdict": "cả 4 service trả đúng mã và dữ liệu khi đi qua cổng, kể cả các ca cố ý sai.",
        "must": ["account", "notification", "64 request, 96 assertion, 0 lỗi"],
        "say": "Câu hỏi: API có đúng như mô tả khi đi qua cổng không? Chúng tôi chạy 4 bộ Postman, 64 request, có cả request cố ý sai. 96 assertion đều đúng, 0 lỗi. Ví dụ viewer sửa nhà nhận 403 home_read_only.",
    },
]

SGR = {"31": "c-err", "32": "c-ok", "33": "c-warn", "36": "c-info", "2": "c-dim", "1": "c-b"}


def ansi_html(text: str) -> list[str]:
    """Terminal lines as HTML, colors as classes; header, 'Nói' and 'Xong demo' lines are dropped (the page shows them)."""
    out = []
    for raw in text.splitlines():
        raw = re.sub(r" at \d\d:\d\d:\d\d", "", raw)  # fault_breaker prints UTC times, which read as wrong next to local time
        plain = re.sub(r"\x1b\[[0-9;]*m", "", raw)
        if plain.startswith(("━━━", "Thấy gì:", "» Nói:", "Xong demo")):
            continue
        if not out and not plain.strip():
            continue
        parts, cls = [], set()
        for chunk in re.split(r"(\x1b\[[0-9;]*m)", raw):
            m = re.fullmatch(r"\x1b\[([0-9;]*)m", chunk)
            if m:
                for code in (m.group(1) or "0").split(";"):
                    cls = set() if code == "0" else cls | {SGR.get(code, "")}
                continue
            if chunk:
                c = " ".join(sorted(x for x in cls if x))
                parts.append(f'<span class="{c}">{html.escape(chunk)}</span>' if c else html.escape(chunk))
        out.append("".join(parts))
    while out and not re.sub(r"<[^>]+>", "", out[-1]).strip():
        out.pop()
    return out


def build() -> None:
    data = []
    for i, step in enumerate(STEPS, 1):
        raw = (RUNS / f"step{i}.ansi").read_text(encoding="utf-8")
        for needle in step["must"]:
            assert needle in re.sub(r"\x1b\[[0-9;]*m", "", raw), f"step {i}: '{needle}' not in the recording, re-check the result text"
        seconds = float((RUNS / f"step{i}.seconds").read_text().strip())
        data.append({**step, "n": i, "lines": ansi_html(raw), "seconds": seconds})
    css = STUDY_CSS.read_text(encoding="utf-8")
    tokens = css[: css.index("*{box-sizing")]  # palette, roles and type scale only
    at = (RUNS / "recorded-at").read_text().strip()[:16].replace("T", " ")
    page = (HERE / "template.html").read_text(encoding="utf-8")
    sim_css = css[css.index("/* ─── simulator ─── */") : css.index("/* ─── quiz")]
    page = page.replace("/*TOKENS*/", tokens).replace("/*SIMCSS*/", sim_css)
    page = page.replace("/*STAGE*/", STAGE_JS.read_text(encoding="utf-8")).replace("/*SIMS*/", (HERE / "sims.js").read_text(encoding="utf-8"))
    page = page.replace("__RECORDED__", at)
    page = page.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (HERE / "index.html").write_text(page, encoding="utf-8")
    (STUDY_CSS.parent / "demo.html").write_text(page, encoding="utf-8")  # served beside the study site, linked from lesson 11
    print(f"index.html: {len(data)} steps, {sum(d['seconds'] for d in data):.0f} s recorded, at {at}")


if __name__ == "__main__":
    build()
