"""Deck bảo vệ môn Phát triển phần mềm hướng dịch vụ, kể theo một mạch: bài toán, đường đi của một request,
lúc có sự cố, rồi bằng chứng.

Mười hai slide (bìa, mười slide nội dung, cảm ơn), mỗi slide một ý và một hình. Kịch bản và phân vai:
docs/work/2026-12-20-soa-slides-v2/kich-ban.md. Số liệu lấy từ báo cáo ../report và tệp đo trong ../api.

Chạy: uv run soa.py, rồi .\\embed-fonts.ps1 <đường dẫn tuyệt đối tới slide-soa-wattprint.pptx> trong
wattprint-nextjs/docs/course/slides. Bộ vẽ (lib.py, ds.py) nằm ở repo wattprint-nextjs, cạnh repo này.
Ảnh: img/ chép từ docs/screenshots của web và Expo, khung thiết bị dựng bằng frames.py của bộ slide.
"""
# /// script
# requires-python = ">=3.12"
# dependencies = ["python-pptx==1.0.2", "pillow"]
# ///

import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[4] / "wattprint-nextjs" / "docs" / "course" / "slides"))

import ds  # noqa: E402
from ds import *  # noqa: E402, F403
from lib import Deck, P, R  # noqa: E402

IMG = HERE / "img"
OUT = HERE / "slide-soa-wattprint.pptx"
ds.COURSE = "Phát triển phần mềm hướng dịch vụ · INT1448-20261-01"
AMBER = "F2BE6B"  # light amber for slow bars: no dark blocks on these slides


def ptit(d, x=1774):
    d.pic("logo-ptit.png", x, 56, 35, 45.78, alt="PTIT")


ds.logos = ptit  # frame() draws the logo through ds.logos; this course shows only the PTIT mark


def label(d, x, y, w, text, size=13, color=MUTED, align="l", font=MONO):
    """Mono text that keeps its real spelling: codes, routes, table names."""
    d.text(x, y, w, size * 2 + 8, P(R(text, size, color, font=font), align=align), inset=False)


def body(d, x, y, w, h, text, size=18, color=INK2):
    d.text(x, y, w, h, P(R(text, size, color), line=size * 1.5), inset=False)


def head(d, x, y, w, text, color=BRAND_T):
    d.text(x, y, w, 24, P(mono(text, 11, color)), inset=False)


def panel(d, x, y, w, h, title, text, tone="plain", size=18):
    """Note card: plain grey, focus (tinted, emerald edge) or error (light red)."""
    fill, hc, ink = {
        "plain": (PAPER2, MUTED, INK2),
        "focus": (TINT2, BRAND_T, INK),
        "error": (ERR_T, ERR, INK),
    }[tone]
    card(d, x, y, w, h, fill=fill, line=None)
    if tone == "focus":
        focus_edge(d, x, y, h)
    head(d, x + 32, y + 24, w - 64, title, hc)
    body(d, x + 32, y + 60, w - 64, h - 72, text, size, ink)


def term(d, x, y, w, lines, size=16, title=""):
    """Light terminal block: '$' command in ink, '#' comment muted, (text, colour) for anything else."""
    lh = size * 2 * 1.5
    h = len(lines) * lh + 56 + (36 if title else 0)
    card(d, x, y, w, h, fill=PAPER2, line=None)
    top = y + 28
    if title:
        head(d, x + 32, top, w - 64, title)
        top += 36
    for i, ln in enumerate(lines):
        text, color = ln if isinstance(ln, tuple) else (ln, MUTED if ln.startswith("#") else INK)
        font = MONO_M if text.startswith("$") else MONO
        d.text(x + 32, top + i * lh, w - 64, lh, P(R(text, size, color, font=font)), inset=False)
    return h


# ============================================================ 1. Bìa
def s01_cover(d):
    d.slide(
        notes=(
            "Người nói: Giang. Khoảng 30 giây.\n"
            "Em chào thầy và các bạn. Nhóm em làm WattPrint: hệ thống giúp một gia đình biết điện trong nhà đi vào "
            "thiết bị nào, tốn bao nhiêu tiền và nên làm gì.\n"
            "Ở môn này nhóm trình bày phần backend: năm service sau một API gateway. Web và ứng dụng Android "
            "dùng chung backend đó.\n"
            "Bài trình bày có ba đoạn: Hà nói bài toán và kiến trúc, em nói cách các service gọi nhau và chịu lỗi, "
            "Trang trình bày kết quả thử nghiệm và demo.\n"
            "Chuyển: mời Hà bắt đầu từ bài toán."
        )
    )
    ptit(d, M)
    d.text(
        M,
        216,
        820,
        28,
        P(mono("Bài tập lớn · Phát triển phần mềm hướng dịch vụ", 14, BRAND_T)),
        inset=False,
    )
    d.text(M - 6, 256, 860, 170, P(R("WattPrint", 128, INK, font=SEMI, spacing=-6)), inset=False)
    d.text(
        M,
        436,
        840,
        100,
        P(
            R(
                "Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình",
                30,
                BRAND_T,
                font=SERIF,
            ),
            line=40,
        ),
        inset=False,
    )
    d.text(M, 712 + 6, 200, 28, P(mono("Giảng viên")), inset=False)
    d.text(M + 216, 712, 600, 36, P(R("Nguyễn Việt Dũng", 20, INK)), inset=False)
    people = [
        ("Nguyễn Trường Giang", "B23DCCC055"),
        ("Lê Thị Hà", "B23DCCC056"),
        ("Nguyễn Thị Quỳnh Trang", "B23DCCC160"),
    ]
    d.text(M, 776 + 6, 200, 28, P(mono("Thành viên")), inset=False)
    for i, (n, sid) in enumerate(people):
        y = 776 + i * 40
        d.text(M + 216, y, 480, 36, P(R(n, 20, INK)), inset=False)
        d.text(M + 560, y + 6, 240, 28, P(mono(sid, 12, MUTED)), inset=False)
    d.text(M, 1020, 860, 24, P(mono("INT1448-20261-01 · Học kỳ 1 · 2026–2027")), inset=False)
    browser(
        d, IMG / "h6-tong-quan-desktop.png", 976, 208, 820, alt="Trang Tổng quan của dashboard web"
    )
    phone(d, IMG / "h6-home-375.png", 1588, 400, 248, alt="Màn Hôm nay của ứng dụng Android")


# ============================================================ 2. Bài toán
def s02_problem(d):
    frame(
        d,
        "Bài toán",
        "Bài toán và giải pháp",
        "[1] Ta, IGC, 2025: thí điểm hóa đơn ước tính theo ngày với 45.000 hộ. [2] Tuya.vn, ổ cắm TC1; "
        "Home Assistant Green. Ảnh: dashboard web của WattPrint.",
        notes=(
            "Người nói: Hà. Khoảng 1 phút.\n"
            "Bài toán, đọc ba cột trên: hóa đơn và app EVN chỉ cho một con số tổng của cả nhà. Trong khi chỉ cần "
            "thấy số theo ngày, 45 nghìn hộ đã tự dùng ít điện hơn. Muốn biết từng thiết bị thì phải gắn ổ cắm đo "
            "cho từng máy, khoảng 10 điểm đo, 4 đến 10 triệu đồng.\n"
            "Giải pháp [chỉ thẻ xanh]: WattPrint chỉ cần công tơ tổng. Phần mềm làm bốn việc, mỗi ảnh là một màn "
            "thật của sản phẩm: tách điện theo thiết bị bằng NILM; tính tiền theo bậc giá EVN và dự báo cuối kỳ; "
            "cảnh báo khi có gì bất thường; và trợ lý Wappi để hỏi bằng chữ hoặc giọng nói.\n"
            "Một nhà có nhiều người với quyền khác nhau (chủ nhà, thành viên, người xem); các quyền đó thành quy "
            "tắc nghiệp vụ ở slide 5.\n"
            "Chuyển: bốn khả năng này cần dữ liệu và tải rất khác nhau, nên nhóm chia thành các service.\n"
            "Đề: yêu cầu 1 (bài toán, người dùng)."
        ),
    )
    cw = (RIGHT - M - 2 * 64) / 3
    cols = [
        (
            "1 · Hiện trạng",
            "Chỉ thấy tổng của cả nhà",
            "Hóa đơn và app EVN chỉ cho tổng kWh, không biết máy nào tốn.",
        ),
        (
            "2 · Bằng chứng",
            "Thấy số liệu thì dùng ít đi",
            "45.000 hộ được xem số theo ngày đã tự giảm điện [1].",
        ),
        (
            "3 · Rào cản",
            "Đo từng thiết bị thì đắt",
            "Khoảng 10 ổ cắm đo mỗi nhà, 4–10 triệu đồng [2].",
        ),
    ]
    for i, (k, t, b) in enumerate(cols):
        x = M + i * (cw + 64)
        head(d, x, 248, cw, k)
        d.text(x, 284, cw, 40, P(R(t, 26, INK, font=SEMI)), inset=False)
        d.shape(x, 340, cw, 1, fill=RULE)
        body(d, x, 360, cw, 64, b, 19)
    card(d, M, 472, RIGHT - M, 96, fill=TINT2, line=None)
    focus_edge(d, M, 472, 96)
    head(d, M + 40, 486, 300, "Giải pháp")
    d.text(
        M + 40,
        512,
        RIGHT - M - 80,
        48,
        P(
            R(
                "Chỉ cần công tơ tổng: phần mềm tách điện theo thiết bị và chỉ cách tiết kiệm.",
                28,
                INK,
                font=SERIF,
            )
        ),
        inset=False,
    )
    shots = [
        ("thiet-bi", "Điện theo thiết bị", "NILM, từ một công tơ"),
        ("hoa-don", "Tiền điện", "bậc giá EVN, dự báo cuối kỳ"),
        ("canh-bao", "Cảnh báo", "khi thiết bị chạy lạ"),
        ("wappi", "Trợ lý Wappi", "hỏi bằng chữ hoặc giọng nói"),
    ]
    sw = (RIGHT - M - 3 * 32) / 4
    for i, (f, t, s) in enumerate(shots):
        x = M + i * (sw + 32)
        d.text(x, 596, sw, 32, P(R(t, 20, INK, font=SEMI)), inset=False)
        body(d, x, 628, sw, 32, s, 16, MUTED)
        browser(d, IMG / f"h6-{f}-desktop.png", x, 672, sw, alt=f"Màn {t} của dashboard web")


# ============================================================ 3. Chia service
SERVICES = [  # name, why it stands alone, database, engine
    ("account", "Danh tính và quyền. Request nào cũng cần hỏi.", "account-db", "PostgreSQL 18"),
    ("energy", "Chuỗi số đo lớn, bốn tiến trình cùng đọc.", "db", "TimescaleDB"),
    (
        "copilot",
        "Phụ thuộc LLM bên ngoài. LLM chậm không làm chậm trang chính.",
        "copilot-db",
        "pgvector",
    ),
    (
        "notification",
        "Gửi email, FCM ngoài giao dịch tính cảnh báo.",
        "notification-db",
        "PostgreSQL 18",
    ),
    ("text2sql", "Chạy SQL do AI sinh. Tách riêng, chỉ đọc.", "text2sql-db", "PG 18 + Qdrant"),
]


def s03_services(d):
    frame(
        d,
        "Kiến trúc · 1/3",
        "Chia service theo nghiệp vụ",
        notes=(
            "Người nói: Hà. Khoảng 1 phút.\n"
            "Nhóm chia theo dữ liệu và theo cách chịu tải, không chia theo màn hình. Mỗi cột là một service, "
            "dòng giữa là lý do nó đứng riêng:\n"
            "- account giữ danh tính và quyền; request nào cũng phải hỏi nó.\n"
            "- energy giữ chuỗi số đo; bốn tiến trình (api, insight, nilm, replay) cùng đọc chuỗi này, tách ra sẽ "
            "phải chép khoảng 10 nghìn số đo mỗi nhà mỗi ngày qua lại.\n"
            "- copilot phụ thuộc LLM bên ngoài; LLM chậm hay dừng thì trang chính vẫn chạy.\n"
            "- notification gửi thư ngoài giao dịch tính cảnh báo (bản cũ giữ khóa dòng tới 20 s).\n"
            "- text2sql chạy câu SQL do AI sinh, trên bản đọc riêng với role chỉ đọc, không có đường vào từ cổng; copilot và energy gọi nó trong mạng nội bộ.\n"
            "Mỗi service có mã nguồn, Dockerfile và database riêng. CI kiểm ranh giới đó ở mỗi lần đẩy mã.\n"
            "Chuyển: client không gọi thẳng năm service; mọi request vào qua một cửa.\n"
            "Đề: yêu cầu 2 (nhóm 3 người cần 3 service nghiệp vụ, nhóm có 5)."
        ),
    )
    node(
        d,
        M,
        248,
        RIGHT - M,
        80,
        "Envoy · API gateway",
        "điểm vào duy nhất · :21093",
        "focal",
        20,
        logo="envoyproxy",
    )
    w, gap = 304, 52
    xs = [M + i * (w + gap) for i in range(5)]
    for x, (name, why, db, engine) in zip(xs, SERVICES):
        internal = name == "text2sql"
        node(
            d,
            x,
            424,
            w,
            96,
            name,
            "không qua cổng" if internal else "",
            "service",
            22,
            logo="fastapi",
        )
        if not internal:
            edge(d, [(x + w / 2, 328), (x + w / 2, 424)], color=INK)
        body(d, x + 8, 536, w - 16, 112, why, 17)
        node(d, x + 24, 672, w - 48, 80, db, engine, "store", 17)
    panel(
        d,
        M,
        792,
        RIGHT - M,
        144,
        "Ranh giới được kiểm bằng CI",
        "Mỗi service có mã nguồn, Dockerfile và database riêng. Mỗi lần đẩy mã, CI chặn khóa ngoại, truy vấn "
        "và import chéo giữa các service.",
        "focus",
        20,
    )


# ============================================================ 4. Gateway
def s04_gateway(d):
    frame(
        d,
        "Kiến trúc · 2/3",
        "API Gateway",
        "envoy/envoy.yaml. Khóa công khai của Keycloak được nhớ 1 giờ.",
        notes=(
            "Người nói: Hà. Khoảng 1 phút.\n"
            "Web và Android chỉ biết một địa chỉ: Envoy. Bốn service nghiệp vụ không mở cổng ra ngoài.\n"
            "Đọc từ trái sang phải, mỗi request qua bốn bước. Bước nào không qua thì trả lỗi ngay, mã lỗi ở dưới:\n"
            "giới hạn tải trả 429; kiểm JWT (chữ ký, issuer, audience bằng khóa công khai của Keycloak) trả 401; "
            "hỏi account người này có trong nhà nào, vai trò gì, account không trả lời thì 503; "
            "định tuyến tới service, quá giờ thì 504.\n"
            "Ý quan trọng [chỉ thẻ xanh]: gateway chỉ trả lời 'bạn là ai, có vào được không'. Còn 'được sửa nhà "
            "không' là quy tắc nghiệp vụ, account trả lời.\n"
            "Fail-closed: account dừng thì route cần đăng nhập trả 503, đổi lại không request nào lọt qua khi chưa "
            "kiểm quyền. Route công khai vẫn chạy.\n"
            "Chuyển: qua cổng rồi, service áp quy tắc nghiệp vụ thế nào?\n"
            "Đề: yêu cầu 4 và điểm cộng JWT. Nếu hỏi: ext_authz trả header x-account-id, x-home-id, x-home-role; "
            "Envoy ghi đè x-gateway-key nên client không giả được header danh tính; giới hạn 2 000 req/s cho cả cổng."
        ),
    )
    sw, sg = 264, 24
    xs = [408 + i * (sw + sg) for i in range(4)]
    node(d, xs[1], 248, sw, 72, "Keycloak", "khóa công khai", "external", 17, logo="keycloak")
    node(d, xs[2], 248, sw, 72, "account", "/internal/authz", "service", 17, logo="fastapi")
    node(d, M, 408, 240, 96, "Web · Android", "Bearer <jwt>", "service", 18)
    boundary(d, 376, 360, 1192, 168, "Envoy", logo="envoyproxy")
    steps = [
        ("Giới hạn tải", "local_ratelimit", "service", "429", "quá tải"),
        ("Kiểm JWT", "jwt_authn", "focal", "401", "token sai"),
        ("Hỏi quyền", "ext_authz", "focal", "503", "account dừng"),
        ("Định tuyến", "router · timeout", "service", "504", "quá giờ"),
    ]
    for i, (n, s, k, c, why) in enumerate(steps):
        node(d, xs[i], 408, sw, 96, n, s, k, 19)
        if i:
            edge(d, [(xs[i - 1] + sw, 456), (xs[i], 456)], color=INK)
        d.text(
            xs[i],
            552,
            sw,
            36,
            P(R(c, 20, ERR, font=MONO_M), R("  " + why, 16, INK2), align="ctr"),
            inset=False,
        )
    edge(d, [(M + 240, 456), (xs[0], 456)], color=INK)
    node(d, 1608, 408, 216, 96, "service", "nghiệp vụ", "service", 18, logo="fastapi")
    edge(d, [(xs[3] + sw, 456), (1608, 456)], color=INK)
    edge(d, [(xs[1] + sw / 2, 320), (xs[1] + sw / 2, 408)], dash="dash", arrow=False)
    edge(d, [(xs[2] + sw / 2, 408), (xs[2] + sw / 2, 320)])
    cw = (RIGHT - M - 64) / 3
    cards = [
        (
            "Không chứa luật nghiệp vụ",
            "Gateway chỉ trả lời: bạn là ai, có vào được không. Được sửa nhà hay không là việc của account.",
            "focus",
        ),
        (
            "Fail-closed",
            "account không trả lời thì route cần đăng nhập trả 503. Không request nào đi qua khi chưa kiểm quyền.",
            "plain",
        ),
        (
            "Chặn route nội bộ",
            "/internal và /docs trả 404 tại cổng. text2sql không có đường vào từ ngoài.",
            "plain",
        ),
    ]
    for i, (h, b, tone) in enumerate(cards):
        panel(d, M + i * (cw + 32), 656, cw, 264, h, b, tone, 19)


# ============================================================ 5. Quy tắc trong API
RULES = [
    ("Mỗi tài khoản chỉ thuộc một nhà", "409", "already_has_home"),
    ("Chỉ chủ nhà được mời người, sửa nhà", "403", "home_owner_required"),
    ("Người xem chỉ đọc, không ghi", "403", "home_read_only"),
    ("Chủ nhà không xóa tài khoản khi còn thành viên", "409", "home_has_members"),
    ("Hỏi Wappi tối đa 20 câu/phút", "429", "copilot_rate_limited"),
]


def s05_rules(d):
    frame(
        d,
        "Kiến trúc · 3/3",
        "Quy tắc nghiệp vụ trong API",
        "Báo cáo liệt kê 15 quy tắc. Số thao tác đếm từ các tệp OpenAPI 3.1, không tính /health.",
        notes=(
            "Người nói: Hà. Khoảng 1 phút.\n"
            "Bên trái là năm quy tắc nghiệp vụ, mỗi quy tắc gắn với một mã HTTP và một code cố định.\n"
            "Mã HTTP theo nghĩa: 403 là biết bạn là ai nhưng không có quyền, 409 là xung đột với trạng thái hiện "
            "tại, 429 là gọi quá nhiều.\n"
            "Ví dụ bên phải: chủ nhà xóa tài khoản trong khi nhà còn người khác, API trả 409 với code "
            "home_has_members. Ứng dụng đọc code để hiện đúng thông báo, không phải đoán từ câu chữ.\n"
            "API theo REST: đường dẫn /api/v1/<tài nguyên>, phương thức là hành động, 201 khi tạo, 204 khi không có "
            "thân. Bốn service qua cổng có 85 thao tác; mỗi service có một tệp OpenAPI sinh từ code, CI báo đỏ khi "
            "route đổi mà tệp chưa cập nhật.\n"
            "Chuyển: có quy tắc cần dữ liệu của service khác, nên các service phải gọi nhau. Mời Giang.\n"
            "Đề: yêu cầu 1 (quy tắc) và 3 (REST, 4xx có nghĩa, OpenAPI). Câu hỏi về API: Trang trả lời."
        ),
    )
    head(d, M, 248, 800, "Quy tắc  →  mã lỗi")
    d.shape(M, 284, 960, 2, fill=INK)
    for i, (rule, status, code) in enumerate(RULES):
        y = 286 + i * 112
        if code == "home_has_members":
            d.shape(M, y, 960, 112, fill=TINT2)
        d.text(M + 16, y, 520, 112, P(R(rule, 19, INK), line=26), inset=False, anchor="ctr")
        d.text(
            M + 560,
            y,
            400,
            112,
            P(R(status + "  ", 20, ERR, font=MONO_M), R(code, 16, INK, font=MONO)),
            inset=False,
            anchor="ctr",
        )
        d.shape(M, y + 111, 960, 1, fill=RULE)
    x, w = 1120, RIGHT - 1120
    term(
        d,
        x,
        248,
        w,
        [
            ("DELETE /api/v1/users/me", INK),
            ("HTTP/1.1 409 Conflict", ERR),
            ('{"code": "home_has_members",', INK),
            (' "detail": "Other people belong…"}', INK),
        ],
        size=16,
        title="Ví dụ",
    )
    stat(
        d,
        x,
        560,
        w,
        "85",
        "account 31, energy 31, copilot 15, notification 8. Mỗi service một tệp OpenAPI.",
        "thao tác REST qua cổng",
        size=64,
    )


# ============================================================ 6. Gọi giữa service
def s06_calls(d):
    frame(
        d,
        "Giao tiếp · 1/4",
        "Gọi giữa các service",
        "libs/wattprint_common/http.py. Thông số mặc định; mỗi đường gọi có thể đặt lại theo việc.",
        notes=(
            "Người nói: Giang. Khoảng 1 phút.\n"
            "Ví dụ: account cần hồ sơ nhà nằm ở energy, nên account gọi energy. Mọi lời gọi giữa service đi qua một lớp "
            "dùng chung tên ServiceClient [chỉ khung giữa], nên không service nào tự viết cách gọi riêng.\n"
            "ServiceClient làm bốn việc: timeout (nối 0,5 s, tổng 2 s); thử lại 2 lần, chỉ với GET hoặc request có "
            "Idempotency-Key để không ghi hai lần; circuit breaker và bulkhead em nói ở slide sau.\n"
            "Quan trọng nhất là ba kết cục ở dưới: energy trả 4xx là câu trả lời nghiệp vụ, trả nguyên cho account, "
            "không thử lại và breaker không tính là lỗi. Hết giờ thành 504 energy_timeout. Không kết nối được hoặc energy lỗi 5xx thành "
            "503 energy_unavailable. Người gọi luôn biết lỗi ở nghiệp vụ hay ở hạ tầng.\n"
            "Địa chỉ energy lấy từ biến môi trường ENERGY_URL. Mỗi service có GET /api/v1/health, Docker Compose "
            "dùng làm healthcheck.\n"
            "Chuyển: nhưng nếu energy treo hẳn, mỗi lời gọi vẫn chờ hết timeout và thử lại, mất 6,6 s.\n"
            "Đề: yêu cầu 5 (nhớ nói: địa chỉ lấy từ biến môi trường). Nếu hỏi: mỗi đường gọi đặt lại thông số theo việc, "
            "ví dụ copilot gọi công cụ energy 30 s không thử lại, energy gọi text2sql 120 s; báo cáo Bảng 5.1."
        ),
    )
    node(d, M, 272, 240, 112, "account", "cần hồ sơ nhà", "service", 20, logo="fastapi")
    boundary(d, 392, 240, 1136, 176, "ServiceClient · dùng chung")
    parts = [
        ("Timeout", "tổng 2 s"),
        ("Thử lại", "2 lần · GET"),
        ("Circuit breaker", "slide sau"),
        ("Bulkhead", "slide sau"),
    ]
    pw, pg = 254, 24
    for i, (n, s) in enumerate(parts):
        node(d, 416 + i * (pw + pg), 288, pw, 96, n, s, "focal" if i < 2 else "muted", 19)
    node(d, 1584, 272, 240, 112, "energy", "ENERGY_URL · /health", "service", 20, logo="fastapi")
    edge(d, [(M + 240, 328), (392, 328)], color=INK)
    edge(d, [(1528, 328), (1584, 328)], color=INK)
    head(d, M, 480, 800, "energy trả lời thế nào, account nhận gì")
    outs = [
        (
            "energy trả 4xx",
            "4xx",
            "giữ nguyên",
            "Lỗi nghiệp vụ. Trả về cho service gọi, không thử lại, không tính vào breaker.",
            True,
        ),
        ("Hết giờ", "504", "energy_timeout", "Lỗi hạ tầng. energy không trả lời kịp.", False),
        (
            "Không kết nối được, hoặc 5xx",
            "503",
            "energy_unavailable",
            "Lỗi hạ tầng. Kèm Retry-After để client biết khi nào thử lại.",
            False,
        ),
    ]
    cw = (RIGHT - M - 64) / 3
    for i, (h, st, c, t, focus) in enumerate(outs):
        x = M + i * (cw + 32)
        card(d, x, 520, cw, 296, fill=TINT2 if focus else PAPER2, line=None)
        if focus:
            focus_edge(d, x, 520, 296)
        head(d, x + 32, 544, cw - 64, h, BRAND_T if focus else MUTED)
        d.text(
            x + 32,
            588,
            cw - 64,
            64,
            P(R(st, 40, BRAND_T if focus else ERR, font=MONO_M), R("  " + c, 17, INK, font=MONO)),
            inset=False,
        )
        body(d, x + 32, 680, cw - 64, 120, t, 19, INK2)


# ============================================================ 7. Breaker, bulkhead
BREAKER = [  # phase, detail, seconds for the bar, value, status, colour, highlighted
    ("energy khỏe", "breaker đóng", 0.037, "7–37 ms", "200", TINT3, False),
    ("Treo, lời gọi 1", "chờ hết 3 lần thử", 6.6, "6,6 s", "504", AMBER, False),
    ("Lời gọi 2", "breaker mở giữa chừng", 4.2, "4,2 s", "504", AMBER, False),
    ("Lời gọi 3 đến 5", "breaker mở: trả lỗi ngay", 0, "0 ms", "503", BRAND, True),
    ("Sau 10 s, nửa mở", "thử đúng một lần", 2.0, "2,0 s", "504", AMBER, False),
    ("energy sống lại", "breaker đóng", 0.009, "6–9 ms", "200", TINT3, False),
]


def s07_breaker(d):
    frame(
        d,
        "Giao tiếp · 2/4",
        "Circuit breaker và bulkhead",
        "fault_breaker.sh, 18/12/2026: docker pause energy, gọi từ copilot. Phép đo đặt thời gian mở 10 s "
        "thay cho 30 s mặc định.",
        notes=(
            "Người nói: Giang. Khoảng 1 phút.\n"
            "Đây là số đo thật: em dùng docker pause cho energy treo, rồi gọi từ copilot. Mỗi dòng là một lời gọi, "
            "thanh càng dài càng phải chờ lâu.\n"
            "Lời gọi 1 chờ đủ ba lần thử, 6,6 s. Sau 5 lần thử hỏng liên tiếp, breaker mở. Từ lời gọi 3 [chỉ dòng "
            "xanh], copilot không gọi energy nữa mà trả 503 ngay trong 0 ms: người dùng nhận lỗi rõ ràng thay vì "
            "chờ, và energy không bị dồn thêm request.\n"
            "Hết thời gian mở, breaker nửa mở và thử đúng một lời gọi; energy vẫn treo nên mở lại. Khi energy sống "
            "lại, lời gọi kế tiếp thành công và breaker đóng.\n"
            "Bulkhead [chỉ thẻ phải] giới hạn số lời gọi cùng lúc tới một đích: energy chậm thì chỉ chiếm một số chỗ "
            "cố định, không ăn hết tài nguyên của copilot.\n"
            "Chuyển: đó là một lời gọi. Có việc phải đi qua bốn nơi, ví dụ xóa tài khoản.\n"
            "Đề: điểm cộng breaker, bulkhead. Nếu hỏi: breaker đếm lần thử, không đếm lời gọi; nửa mở trước đây "
            "thử 3 lần (6,6 s), đã sửa còn 1 lần (2,0 s)."
        ),
    )
    states = [
        ("Đóng", PAPER2, INK),
        ("Mở", BRAND, PAPER),
        ("Nửa mở", PAPER2, INK),
        ("Đóng", PAPER2, INK),
    ]
    reasons = [
        "5 lần thử hỏng",
        "hết thời gian mở",
        "thử thành công",
    ]  # a failed trial goes back to Mở
    x = M
    for i, (s, fill, ink) in enumerate(states):
        d.shape(
            x,
            240,
            160,
            48,
            fill=fill,
            geom="roundRect",
            adj=[("adj", 50000)],
            anchor="ctr",
            paras=[P(R(s, 17, ink, font=SEMI), align="ctr")],
            inset=False,
        )
        if i < 3:
            d.text(
                x + 160,
                240,
                240,
                48,
                P(R("→ " + reasons[i], 15, MUTED), align="ctr"),
                inset=False,
                anchor="ctr",
            )
        x += 400
    label(d, M + 800, 292, 360, "thử hỏng → về Mở", 14, ERR, "ctr")
    y0, rh = 336, 96
    scale = 440 / 6.6
    for i, (phase, sub, sec, val, status, color, hi) in enumerate(BREAKER):
        y = y0 + i * rh
        if hi:
            d.shape(M, y, 1240 - M, rh - 8, fill=TINT2)
            focus_edge(d, M, y, rh - 8)
        d.text(M + 24, y + 12, 320, 32, P(R(phase, 19, INK, font=SEMI)), inset=False)
        label(d, M + 24, y + 48, 320, sub, 14, MUTED)
        bx = M + 360
        bw = max(sec * scale, 6)
        d.shape(bx, y + 24, bw, 40, fill=color)
        code = {"200": "", "503": "energy_unavailable", "504": "energy_timeout"}[status]
        d.text(
            bx + bw + 16,
            y + 22,
            520,
            44,
            P(
                R(val, 20, INK, font=MONO_M),
                R("   " + status, 17, BRAND_T if status == "200" else ERR, font=MONO_M),
                R(" " + code if status == "503" else "", 14, INK2, font=MONO),
            ),
            inset=False,
        )
    x, w = 1296, RIGHT - 1296
    card(d, x, 336, w, 568, fill=PAPER2, line=None)
    head(d, x + 32, 360, w - 64, "Bulkhead · tối đa 4")
    body(d, x + 32, 400, w - 64, 64, "10 lời gọi cùng lúc tới energy đang treo:", 18, INK2)
    for j, (n, st, t) in enumerate(
        [("4", "504", "được vào, chờ 2,0 s"), ("6", "503", "bị từ chối ngay, 0 ms")]
    ):
        yy = 488 + j * 160
        d.text(x + 32, yy, 120, 80, P(R(n + "×", 48, INK, font=MONO_M)), inset=False)
        d.text(x + 160, yy + 8, w - 192, 36, P(R(st, 20, ERR, font=MONO_M)), inset=False)
        body(d, x + 160, yy + 44, w - 192, 60, t, 17)
    body(
        d,
        x + 32,
        800,
        w - 64,
        96,
        "Mặc định 32 lời gọi mỗi đích. Phép đo hạ xuống 4 để thấy rõ.",
        16,
        MUTED,
    )


# ============================================================ 8. Saga
SAGA = [
    ("Khóa tài khoản", "REQUESTED", "account"),
    ("Xóa số đo", "ENERGY_ERASED", "energy"),
    ("Xóa hội thoại", "COPILOT_ERASED", "copilot"),
    ("Xóa thông báo", "NOTIFICATION_ERASED", "notification"),
    ("Xóa danh tính", "IDENTITY_DELETED", "Keycloak"),
    ("Xong", "DONE", "trả 204"),
]


def s08_saga(d):
    frame(
        d,
        "Giao tiếp · 3/4",
        "Saga xóa tài khoản",
        "account/services/account.py, bảng tb_deletion_saga. Số đo Keycloak treo: 02/12 và 03/12/2026.",
        notes=(
            "Người nói: Giang. Khoảng 1 phút 15 giây.\n"
            "Dữ liệu của một người nằm ở bốn nơi: energy, copilot, notification và Keycloak. Không có giao dịch "
            "nào trải qua cả bốn database, nên account điều phối bằng saga và lưu bước hiện tại vào bảng "
            "tb_deletion_saga.\n"
            "Đọc hàng trên từ trái sang phải: khóa tài khoản trước (token cũ bị từ chối ngay), rồi lần lượt nhờ "
            "từng service xóa phần của mình, cuối cùng xóa danh tính trong Keycloak.\n"
            "Hai nhánh lỗi ở dưới:\n"
            "- energy từ chối rõ ràng (4xx) [thẻ đỏ]: saga hoàn tác, mở lại tài khoản và trả 503. Chỉ bước này hoàn tác, "
            "vì đây là bước xóa đầu tiên, chưa có dữ liệu nào mất. Các bước sau gặp lỗi thì ghi lại và thử tiếp.\n"
            "- Không biết kết quả, ví dụ lỗi mạng hay timeout [thẻ xám]: saga giữ nguyên bước, trả 202 kèm saga_id, "
            "vòng quét 60 s làm tiếp. Mỗi bước gửi Idempotency-Key nên gọi lại không xóa hai lần.\n"
            "Số đo [thẻ xanh]: khi Keycloak treo, cách cũ gọi một lèo trả 503 sau 10 s và để dữ liệu xóa dở; saga "
            "trả 202 sau 8 s rồi tự xong khoảng 2 phút sau.\n"
            "Chuyển: có việc không cần chờ trả lời, chỉ cần báo cho service khác biết.\n"
            "Đề: yêu cầu 6. Câu hỏi về saga: Hà trả lời (account)."
        ),
    )
    head(d, M, 248, 1400, "DELETE /api/v1/users/me · mỗi bước lưu vào tb_deletion_saga")
    gap = 32
    w = (RIGHT - M - gap * 5) / 6
    for i, (n, state, owner) in enumerate(SAGA):
        x = M + i * (w + gap)
        kind = "focal" if i == 0 else "store" if i == 5 else "service"
        node(d, x, 296, w, 104, n, state, kind, 19)
        label(d, x, 412, w, owner, 14, INK2, "ctr")
        if i:
            edge(d, [(x - gap, 348), (x, 348)], color=INK)
    x1 = M + (w + gap)
    cw = (RIGHT - M - 32) / 2
    edge(d, [(x1 + w / 2, 448), (x1 + w / 2, 504)], color=ERR, dash="dash")
    panel(
        d,
        M,
        504,
        cw,
        200,
        "energy từ chối · hoàn tác",
        "Saga chuyển sang COMPENSATED: account mở lại tài khoản, trả 503. Không có dữ liệu bị xóa dở.",
        "error",
        19,
    )
    panel(
        d,
        M + cw + 32,
        504,
        cw,
        200,
        "Không biết kết quả · chờ và làm tiếp",
        "Lỗi mạng hoặc timeout: giữ nguyên bước, trả 202 kèm saga_id. Vòng quét 60 s làm tiếp, "
        "Idempotency-Key giúp gọi lại không xóa hai lần.",
        "plain",
        19,
    )
    card(d, M, 736, RIGHT - M, 200, fill=TINT2, line=None)
    focus_edge(d, M, 736, 200)
    head(d, M + 32, 760, 900, "Đo khi Keycloak treo lúc xóa tài khoản")
    half = (RIGHT - M - 96) / 2
    for j, (h, val, t) in enumerate(
        [
            (
                "Gọi một lèo, không saga",
                "503 sau 10 s",
                "Dữ liệu đã xóa một phần, người dùng phải gọi lại.",
            ),
            ("Saga", "202 sau 8 s", "Tự làm tiếp, xong khoảng 2 phút sau khi Keycloak chạy lại."),
        ]
    ):
        cx = M + 32 + j * (half + 32)
        label(d, cx, 800, half, h, 14, MUTED)
        d.text(
            cx, 832, half, 44, P(R(val, 26, ERR if j == 0 else BRAND_T, font=MONO_M)), inset=False
        )
        body(d, cx, 880, half, 40, t, 17)


# ============================================================ 9. Sự kiện
def s09_events(d):
    frame(
        d,
        "Giao tiếp · 4/4",
        "Sự kiện qua RabbitMQ",
        "Đo 18/12/2026 bằng fault_m7.sh và demo_dlq.py. Mỗi queue có một hàng đợi lỗi <queue>.dlq.",
        notes=(
            "Người nói: Giang. Khoảng 1 phút.\n"
            "Khi energy phát hiện điện bất thường, nó không gọi thẳng notification mà phát một sự kiện. energy không "
            "cần chờ email gửi xong.\n"
            "Đọc từ trái sang phải. Outbox: energy ghi sự kiện vào bảng tb_outbox trong cùng giao dịch mở cảnh báo, "
            "rồi một vòng nền đẩy lên RabbitMQ. RabbitMQ dừng thì sự kiện nằm chờ trong bảng, không mất.\n"
            "RabbitMQ đưa tin tới queue của notification. Inbox: notification ghi id của sự kiện vào "
            "tb_processed_message cùng giao dịch xử lý; gặp lại id cũ thì bỏ qua, nên nhận trùng cũng chỉ gửi một "
            "lần.\n"
            "Tin lỗi mãi được giao lại 6 lần rồi chuyển sang hàng đợi lỗi DLQ, các tin sau vẫn chạy bình thường.\n"
            "Ba kết quả đo ở dưới. Chuyển: thiết kế là vậy, giờ Trang sẽ tắt thật từng phần để kiểm.\n"
            "Đề: điểm cộng hàng đợi, consumer idempotent, DLQ. Nếu hỏi: quorum queue, x-delivery-limit 5, "
            "replay_dlq.py phát lại tin từ DLQ."
        ),
    )
    y = 280
    nodes = [
        (M, 320, "energy", "phát sự kiện", "service", "fastapi"),
        (560, 320, "wattprint.events", "exchange", "store", "rabbitmq"),
        (1024, 360, "notification.alerts", "queue", "store", "rabbitmq"),
        (1528, 296, "notification", "nhận, gửi email", "focal", "fastapi"),
    ]
    for x, w, n, s, k, logo in nodes:
        node(d, x, y, w, 112, n, s, k, 19, logo=logo)
    for (x1, w1, *_), (x2, *_) in zip(nodes, nodes[1:]):
        edge(d, [(x1 + w1, y + 56), (x2, y + 56)], color=INK)
    for x, w, h, t in [
        (M, 320, "Outbox", "Ghi sự kiện cùng giao dịch mở cảnh báo."),
        (1528, 296, "Inbox", "Gặp lại id cũ thì bỏ qua."),
    ]:
        head(d, x, 416, w, h)
        body(d, x, 448, w, 64, t, 17)
    qx = 1024 + 180
    node(d, 1024, 512, 360, 80, "notification.alerts.dlq", "hàng đợi lỗi", "store", 17)
    edge(d, [(qx, y + 112), (qx, 512)], color=ERR, dash="dash")
    label(d, qx + 16, 432, 280, "sau 6 lần giao", 14, ERR)
    head(d, M, 648, 800, "Kết quả đo")
    res = [
        ("Tắt RabbitMQ", "Nhận đúng 1 lần", "Sự kiện chờ trong outbox, bật lại thì gửi tiếp."),
        ("Tắt notification", "Không trùng", "Queue giữ tin, bật lại xử lý đúng 1 lần."),
        ("Gửi tin hỏng", "Vào DLQ", "Giao 6 lần rồi sang .dlq, các tin sau vẫn chạy."),
    ]
    cw = (RIGHT - M - 64) / 3
    for i, (h, big, t) in enumerate(res):
        x = M + i * (cw + 32)
        card(d, x, 688, cw, 248, fill=TINT2, line=None)
        head(d, x + 32, 712, cw - 64, h, MUTED)
        d.text(x + 32, 752, cw - 64, 56, P(R(big, 30, BRAND_T, font=SEMI)), inset=False)
        body(d, x + 32, 824, cw - 64, 96, t, 18)


# ============================================================ 10. Thử nghiệm lỗi
FAULTS = ["Tắt account", "Tắt energy", "Tắt DB của energy", "Tắt copilot-db"]
ROUTES = [  # route, owner, results per fault (median of 10 calls through Envoy)
    (
        "/homes/provinces",
        "energy · công khai",
        ["200 · 11 ms", "503 · 5 ms", "504 · 5,0 s", "200 · 10 ms"],
    ),
    ("/energy/overview", "energy", ["503 · 5 ms", "503 · 19 ms", "503 · 3,9 s", "200 · 51 ms"]),
    ("/users/me", "account", ["503 · 5 ms", "200 · 22 ms", "200 · 21 ms", "200 · 21 ms"]),
    ("/notifications", "notification", ["503 · 5 ms", "200 · 23 ms", "200 · 23 ms", "200 · 22 ms"]),
    (
        "/copilot/conversations",
        "copilot",
        ["503 · 5 ms", "200 · 276 ms", "200 · 422 ms", "503 · 3,9 s"],
    ),
]
TONE = {"200": (TINT, BRAND_D), "503": (ERR_T, ERR), "504": (WARN_T, WARN)}


def s10_faults(d):
    frame(
        d,
        "Kiểm chứng · 1/2",
        "Thử nghiệm lỗi",
        "fault_m7.sh, 18/12/2026: mỗi ô là mã và trung vị của 10 lần gọi qua Envoy. "
        "Ô provinces khi tắt DB: 6 lần 504, 4 lần 503. Tắt text2sql: không route nào qua cổng bị lỗi.",
        notes=(
            "Người nói: Trang. Khoảng 1 phút 15 giây.\n"
            "Cách đo: dừng một container, gọi các route qua cổng, mỗi route 10 lần, rồi bật lại. Slide chọn năm route. "
            "Mỗi cột là một thành phần bị tắt, mỗi dòng là một route. Xanh là chạy, đỏ là 503, vàng là 504 hết giờ.\n"
            "Đọc theo cột:\n"
            "- Tắt account: mọi route cần đăng nhập trả 503 trong 5 ms, vì cổng không hỏi được quyền thì chặn "
            "(fail-closed). Route công khai vẫn 200.\n"
            "- Tắt energy hoặc DB của energy: chỉ route của energy lỗi. account, notification, copilot vẫn 200.\n"
            "- Tắt copilot-db: chỉ copilot lỗi.\n"
            "Trước và sau [chỉ hai thẻ]: bản một API ngày 02/12, tắt database là mọi route trả 500 văn bản thuần "
            "sau 3,9 s. Bản năm service giữ lỗi trong service gây ra nó, và trả mã có nghĩa.\n"
            "Chuyển: toàn bộ hệ thống này chạy bằng một lệnh, và đó là phần demo.\n"
            "Đề: yêu cầu 8 (thử ≥ 2 tình huống lỗi, có số liệu trước và sau). Nếu hỏi ô 504: route đó có timeout "
            "của cổng 2 s và 5 s, hết giờ trước khi energy kịp trả 503."
        ),
    )
    first = 480
    cw = (RIGHT - M - first) / 4
    for j, f in enumerate(FAULTS):
        d.text(M + first + j * cw, 248, cw, 28, P(mono(f, 12, INK), align="ctr"), inset=False)
    d.shape(M, 284, RIGHT - M, 2, fill=INK)
    for i, (route, owner, cells) in enumerate(ROUTES):
        top = 296 + i * 72
        d.text(M, top + 2, first - 16, 36, P(R(route, 17, INK, font=MONO_M)), inset=False)
        label(d, M, top + 34, first - 16, owner, 14, MUTED)
        for j, c in enumerate(cells):
            fill, ink = TONE[c[:3]]
            cx = M + first + j * cw
            d.shape(
                cx + 6, top, cw - 12, 64, fill=fill, geom="roundRect", adj=radius(cw - 12, 64, 6)
            )
            d.text(
                cx + 6,
                top,
                cw - 12,
                64,
                P(R(c[:3], 20, ink, font=MONO_M), R(c[3:], 15, INK2, font=MONO), align="ctr"),
                inset=False,
                anchor="ctr",
            )
    cw2 = (RIGHT - M - 96) / 2
    panel(
        d,
        M,
        688,
        cw2,
        240,
        "Trước · một API · 02/12",
        "Tắt database: mọi route, kể cả /users/me, trả 500 văn bản thuần sau 3,9 s.",
        "error",
        20,
    )
    d.text(M + cw2, 768, 96, 60, P(R("→", 36, MUTED), align="ctr"), inset=False)
    panel(
        d,
        M + cw2 + 96,
        688,
        cw2,
        240,
        "Sau · năm service · 18/12",
        "Tắt DB của energy: chỉ route của energy lỗi, có mã 503 hoặc 504. Các service khác vẫn 200.",
        "focus",
        20,
    )


# ============================================================ 11. Triển khai, kiểm thử, demo
def s11_run(d):
    frame(
        d,
        "Kiểm chứng · 2/2",
        "Triển khai, kiểm thử và demo",
        "Newman chạy bốn collection ngày 18/12/2026. CI: GitHub Actions, ba job lint, test, text2sql.",
        notes=(
            "Người nói: Trang. Khoảng 45 giây, rồi vào demo.\n"
            "Cả hệ thống dựng bằng một lệnh docker compose up, 22 container, không cần tạo tệp .env. Mỗi service "
            "có Dockerfile riêng, chạy migration rồi mới mở cổng; --wait chờ đến khi mọi service khỏe.\n"
            "Kiểm thử: bốn bộ Postman, 64 request, 96 kiểm tra, không lỗi; trong đó có các request cố ý vi phạm "
            "quy tắc để thấy 4xx. CI chạy 2 036 test mỗi lần đẩy mã.\n"
            "Demo theo sáu bước bên phải [đọc lần lượt]: dựng stack trên máy, gọi luồng chính qua cổng cục bộ, rồi ba "
            "kịch bản lỗi. Web và Android trên production chỉ là phần xem thêm nếu còn giờ. Lệnh: demo-runbook.md.\n"
            "Đề: yêu cầu 7 (container, một lệnh), 8 (Postman ≥ 10 request) và điểm cộng CI. Nếu hỏi CI: lint "
            "(ruff, kiểm ranh giới service), test bốn service trên TimescaleDB và RabbitMQ, text2sql trên "
            "PostgreSQL 18 và Qdrant."
        ),
    )
    term(
        d,
        M,
        248,
        1024,
        [
            "$ docker compose up -d --wait",
            "# 5 service, Envoy, Keycloak, RabbitMQ và các database",
            "$ bash scripts/smoke_up.sh",
            "# service khỏe, khách demo đăng nhập được",
        ],
        size=17,
        title="Một lệnh dựng cả hệ thống",
    )
    stats = [
        ("22", "chạy bằng một lệnh, không cần .env", "container"),
        ("64", "Postman: 96 kiểm tra, 0 lỗi", "request"),
        ("2036", "CI chạy ở mỗi lần đẩy mã", "test"),
    ]
    sw = (1024 - 64) / 3
    for i, (v, lab, unit) in enumerate(stats):
        stat(d, M + i * (sw + 32), 576, sw, v, lab, unit, size=56)
    x, w = 1184, RIGHT - 1184
    card(d, x, 248, w, 688, fill=TINT2, line=None)
    focus_edge(d, x, 248, 688)
    head(d, x + 40, 280, w - 80, "Demo · sáu bước")
    steps = [
        "Dựng stack, smoke_up.sh xanh",
        "Gọi luồng chính qua localhost:21093",
        "Tắt account: cổng trả 503",
        "Treo energy: breaker trả 503 ngay",
        "Gửi tin hỏng: vào DLQ sau 6 lần giao",
        "Chạy bộ Postman",
    ]
    for i, t in enumerate(steps):
        yy = 336 + i * 96
        disc(d, x + 64, yy + 24, i + 1, PAPER, INK, 22)
        body(d, x + 112, yy + 4, w - 152, 80, t, 20, INK)


# ============================================================ 12. Cảm ơn
def s12_thanks(d):
    d.slide(
        notes=(
            "Người nói: Trang.\n"
            "Phần trình bày của nhóm em đến đây là hết. Em cảm ơn thầy và các bạn đã lắng nghe, nhóm em sẵn sàng "
            "nhận câu hỏi.\n"
            "Người trả lời theo service phụ trách: Giang (energy, copilot, text2sql, ServiceClient, sự kiện), "
            "Hà (account, gateway, saga), Trang (notification, API, thử nghiệm lỗi, triển khai). "
            "Danh sách câu hỏi dự kiến: demo-runbook.md mục 7."
        )
    )
    ptit(d, M)
    d.text(M, 280, 1000, 100, P(R("Cảm ơn thầy và các bạn.", 60, INK, font=SERIF)), inset=False)
    d.text(M, 400, 1000, 48, P(R("Nhóm sẵn sàng nhận câu hỏi.", 28, BRAND_T)), inset=False)
    card(d, M, 560, 232, 232, fill=PAPER, line=RULE)
    d.pic(
        str(IMG / "qr-demo.png"),
        M + 16,
        576,
        200,
        200,
        alt="Mã QR tới wattprint-dashboard.vercel.app",
    )
    for j, (h, b) in enumerate(
        [
            ("Demo", "wattprint-dashboard.vercel.app"),
            ("Backend", "github.com/daFoggo/wattprint-backend"),
        ]
    ):
        y = 584 + j * 96
        head(d, M + 280, y, 700, h)
        d.text(M + 280, y + 28, 720, 40, P(R(b, 19, INK, font=MONO_M)), inset=False)
    browser(
        d, IMG / "h6-tong-quan-desktop.png", 1152, 248, 672, alt="Trang Tổng quan của dashboard web"
    )
    footer(d)


def build():
    d = Deck()
    for s in (
        s01_cover,
        s02_problem,
        s03_services,
        s04_gateway,
        s05_rules,
        s06_calls,
        s07_breaker,
        s08_saga,
        s09_events,
        s10_faults,
        s11_run,
        s12_thanks,
    ):
        s(d)
    assert len(d.prs.slides) <= 12, "at most 12 slides: cover, ten content slides, thanks"
    d.save(OUT)
    print(OUT, len(d.prs.slides), "slides")


if __name__ == "__main__":
    build()
