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

# Setup and result of each step. Numbers are read off the recorded runs; build() asserts the key ones are there.
STEPS = [
    {
        "title": "Dựng cả hệ thống",
        "setup": ["Dựng sẵn trước buổi học: <code>docker compose up -d --wait</code>, 22 service (lần đầu mất khoảng 10 phút vì seed nạp một năm số đo)",
                  "<code>scripts/smoke_up.sh</code>: kiểm health 5 service, cổng, token khách, một route thật"],
        "result": [("PASS", "ok", "smoke test"), ("5/5", "ok", "service healthy"), ("200", "ok", "qua Envoy")],
        "must": ["smoke: PASS"],
        "say": "Một lệnh docker compose dựng cả hệ thống. --wait chờ mọi service healthy rồi mới trả lệnh.",
    },
    {
        "title": "Luồng chính qua Envoy",
        "setup": ["Gọi qua cổng <code>:21093</code> như client thật", "Không token, rồi token khách demo (vai trò viewer, Keycloak ký)"],
        "result": [("401", "warn", "thiếu token: lọc JWT"), ("200 ×4", "ok", "account, energy, notification, copilot"),
                   ("403", "warn", "home_read_only: viewer sửa nhà"), ("403", "warn", "guest_account: khách tự xóa")],
        "must": ["home_read_only", "guest_account", "invalid_credentials"],
        "say": "Envoy kiểm token, hỏi account về quyền, rồi chuyển tới đúng service. Quy tắc nghiệp vụ nằm trong service, trả 4xx kèm code cố định.",
    },
    {
        "title": "Tắt account: cổng fail-closed",
        "setup": ["<code>docker stop btl-wattprint-account</code>", "Gọi 5 route trước, trong và sau khi tắt"],
        "result": [("503", "err", "route cần đăng nhập, ≤ 1 s"), ("200", "ok", "route công khai vẫn chạy"), ("200", "ok", "bật lại là hồi phục")],
        "must": ["503", "/homes/provinces"],
        "say": "Envoy không hỏi được account về quyền thì chặn luôn (fail-closed), không request nào lọt qua mà chưa kiểm. Route công khai không bị ảnh hưởng.",
    },
    {
        "title": "Treo energy: breaker, bulkhead",
        "setup": ["<code>docker pause</code> energy giữa chừng", "copilot gọi energy qua ServiceClient: 2 s mỗi lần thử, GET thử lại 2 lần, breaker mở sau 5 lần hỏng"],
        "result": [("504", "warn", "request 1: 6,6 s · request 2: 4,2 s"), ("503", "err", "request 3–5: 0 ms, breaker mở"),
                   ("4 + 6", "warn", "bulkhead: 4 × 504, 6 × 503 ngay"), ("200", "ok", "unpause là breaker đóng")],
        "must": ["6612 ms", "4207 ms", "energy_unavailable"],
        "say": "Mỗi lần thử chờ tối đa 2 s, GET được thử lại 2 lần. 5 lần thử hỏng liên tiếp thì breaker mở và trả 503 ngay. Bulkhead giới hạn số lời gọi cùng lúc tới một đích (32; ở đây đặt 4 để thấy rõ).",
    },
    {
        "title": "Tin hỏng vào DLQ",
        "setup": ["Phát một tin consumer không đọc được vào <code>wattprint.events</code>", "Quorum queue <code>x-delivery-limit 5</code>"],
        "result": [("6", "warn", "lần giao rồi bỏ cuộc"), (".dlq = 1", "err", "tin sang hàng đợi lỗi"), ("replay", "ok", "replay_dlq đưa tin về lại")],
        "must": ["dead-lettered after 6", "replay_dlq moved 1"],
        "say": "Quorum queue giao tối đa 6 lần rồi chuyển tin sang hàng đợi lỗi, các tin sau vẫn chạy. Sửa xong thì replay_dlq đưa tin về.",
    },
    {
        "title": "Bộ Postman qua cổng",
        "setup": ["<code>newman run</code> 4 bộ collection qua Envoy", "Có request cố ý sai quy tắc để thấy 4xx"],
        "result": [("64", "ok", "request"), ("96", "ok", "assertion"), ("0", "ok", "lỗi")],
        "must": ["account", "notification"],
        "say": "Postman gọi qua Envoy như client thật, nên kiểm cả JWT, ext_authz, định tuyến và mã lỗi.",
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
