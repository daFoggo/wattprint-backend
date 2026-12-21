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
            "Ở môn này nhóm trình bày phần backend: năm service, bốn trong đó sau một API gateway. Web và ứng dụng Android "
            "dùng chung backend đó.\n"
            "Bài trình bày có ba đoạn: em nói bài toán và công nghệ; Hà nói kiến trúc và cách các service phối hợp; "
            "Trang trình bày sự kiện, kết quả thử nghiệm và demo.\n"
            "Chuyển: em bắt đầu từ bài toán."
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
            "Người nói: Giang. Khoảng 1 phút.\n"
            "Bài toán, đọc ba cột trên: hóa đơn và app EVN chỉ cho một con số tổng của cả nhà. Trong khi chỉ cần "
            "thấy số theo ngày, 45 nghìn hộ đã tự dùng ít điện hơn. Muốn biết từng thiết bị thì phải gắn ổ cắm đo "
            "cho từng máy, khoảng 10 điểm đo, 4 đến 10 triệu đồng.\n"
            "Giải pháp [chỉ thẻ xanh]: WattPrint chỉ cần công tơ tổng. Phần mềm làm bốn việc, mỗi ảnh là một màn "
            "thật của sản phẩm: tách điện theo thiết bị bằng NILM (non-intrusive load monitoring, tách tải không cần gắn thiết bị đo riêng); tính tiền theo bậc giá EVN và dự báo cuối kỳ; "
            "cảnh báo khi có gì bất thường; và trợ lý Wappi để hỏi bằng chữ hoặc giọng nói.\n"
            "Một nhà có nhiều người với quyền khác nhau (chủ nhà, thành viên, người xem); các quyền đó thành quy "
            "tắc nghiệp vụ ở slide 6.\n"
            "Chuyển: để làm bốn việc này, nhóm dùng những công nghệ nào.\n"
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
                "Chỉ cần công tơ tổng: phần mềm tách điện theo thiết bị (NILM) và chỉ cách tiết kiệm.",
                28,
                INK,
                font=SERIF,
            )
        ),
        inset=False,
    )
    shots = [
        ("thiet-bi", "Điện theo thiết bị", "NILM: tách tải từ một công tơ"),
        ("hoa-don", "Tiền điện", "bậc giá EVN, dự báo cuối kỳ"),
        ("canh-bao", "Cảnh báo", "khi thiết bị chạy lạ"),
        ("wappi", "Trợ lý Wappi", "trợ lý AI, hỏi bằng chữ, giọng nói"),
    ]
    sw = (RIGHT - M - 3 * 32) / 4
    for i, (f, t, s) in enumerate(shots):
        x = M + i * (sw + 32)
        d.text(x, 596, sw, 32, P(R(t, 20, INK, font=SEMI)), inset=False)
        body(d, x, 628, sw, 32, s, 16, MUTED)
        browser(d, IMG / f"h6-{f}-desktop.png", x, 672, sw, alt=f"Màn {t} của dashboard web")


# ============================================================ 3. Tech stack
STACK = [
    (
        "Service và API",
        [
            ("python", "Python", "3.14"),
            ("fastapi", "FastAPI", "0.162"),
            ("pydantic", "Pydantic", "2.14 · OpenAPI"),
            ("sqlalchemy", "SQLAlchemy", "2.1 + Alembic 1.20"),
            ("@httpx", "httpx", "0.28 · ServiceClient"),
            ("uv", "uv", "một lockfile"),
        ],
    ),
    (
        "Hạ tầng",
        [
            ("envoyproxy", "Envoy", "1.34.1 · API gateway"),
            ("keycloak", "Keycloak", "26.4.7 · phát JWT"),
            ("rabbitmq", "RabbitMQ", "4 · aio-pika 10.2"),
            ("docker", "Docker Compose", "22 container"),
            ("githubactions", "GitHub Actions", "CI ba job"),
            ("@postman", "Postman · Newman", "kiểm thử API"),
        ],
    ),
    (
        "Dữ liệu",
        [
            ("postgresql", "PostgreSQL", "18"),
            ("timescale", "TimescaleDB", "2.31 · số đo"),
            ("postgresql", "pgvector", "pg18 · Wappi"),
            ("qdrant", "Qdrant", "1.20.1 · text2sql"),
        ],
    ),
    (
        "AI",
        [
            ("pytorch", "PyTorch", "NILM trong energy"),
            ("langchain", "LangGraph", "1.2 · text2sql"),
            ("openrouter", "OpenRouter", "LLM, giọng nói"),
        ],
    ),
]


def s03_stack(d):
    frame(
        d,
        "Kỹ thuật",
        "Tech stack",
        "Phiên bản lấy từ uv.lock và docker-compose.yml của repo backend.",
        notes=(
            "Người nói: Giang. Khoảng 45 giây.\n"
            "Backend viết bằng Python 3.14, mỗi service là một app FastAPI riêng. Bốn cột từ trái sang phải:\n"
            "- Service và API: FastAPI, Pydantic để khai báo dữ liệu và sinh OpenAPI, SQLAlchemy với Alembic cho "
            "database và migration. httpx là nền của ServiceClient, lớp dùng chung để các service gọi nhau.\n"
            "- Hạ tầng: Envoy làm API gateway, Keycloak lo đăng nhập và phát JWT, RabbitMQ chuyển sự kiện. Cả hệ "
            "thống chạy bằng Docker Compose; GitHub Actions chạy kiểm thử.\n"
            "- Dữ liệu: mỗi service một database. Số đo điện dùng TimescaleDB, một bản PostgreSQL cho chuỗi thời "
            "gian.\n"
            "- AI: PyTorch cho NILM, LangGraph cho text2sql, OpenRouter để gọi LLM.\n"
            "Web Next.js và ứng dụng Android Expo dùng chung API này qua Envoy.\n"
            "Chuyển: các khối này ghép lại thành kiến trúc thế nào? Mời Hà."
        ),
    )
    cw = (RIGHT - M - 3 * 32) / 4
    for i, (title, rows) in enumerate(STACK):
        x = M + i * (cw + 32)
        head(d, x, 248, cw, title)
        d.shape(x, 284, cw, 2, fill=INK)
        for j, (lg, n, v) in enumerate(rows):
            y = 292 + j * 80
            if lg.startswith(
                "@"
            ):  # marks kept in this deck's img/tech, not in the shared asset set
                d.pic(str(IMG / "tech" / f"{lg[1:]}.png"), x, y + 20, 36, 36, alt=lg[1:])
            elif lg:
                tech(d, lg, x, y + 20, 36)
            d.text(x + 56, y + 8, cw - 56, 32, P(R(n, 19, INK, font=SEMI)), inset=False)
            d.text(x + 56, y + 40, cw - 56, 28, P(mono(v, 11)), inset=False)
            d.shape(x, y + 79, cw, 1, fill=RULE)
    card(d, M, 808, RIGHT - M, 128, fill=TINT2, line=None)
    focus_edge(d, M, 808, 128)
    head(d, M + 40, 832, 600, "Client")
    tech(d, "nextdotjs", M + 40, 868, 36)
    body(
        d,
        M + 96,
        870,
        RIGHT - M - 136,
        40,
        "Web Next.js 16.4 và ứng dụng Android Expo SDK 58 gọi cùng một bộ API REST qua Envoy.",
        20,
        INK,
    )


# ============================================================ 4. Kiến trúc tổng thể


def s04_architecture(d):
    frame(
        d,
        "Kiến trúc · 1/2",
        "Kiến trúc tổng thể",
        "API nhận request · PUB phát sự kiện · SUB nhận sự kiện · JOB chạy nền · CALL gọi service khác. Nét đứt: gọi nội bộ tới text2sql.",
        notes=(
            "Người nói: Hà. Khoảng 1 phút 15 giây.\n"
            "Đọc từ trên xuống. Web và Android chỉ gọi một cửa là Envoy; Keycloak lo đăng nhập và phát JWT.\n"
            "Năm service, mỗi service một việc và một database riêng [chỉ hàng giữa]; bốn service đi qua cổng. text2sql không có "
            "đường vào từ cổng: chỉ copilot và energy gọi nó trong mạng nội bộ [chỉ đường nét đứt].\n"
            "Các service báo tin cho nhau qua RabbitMQ thay vì gọi thẳng [chỉ thanh dưới].\n"
            "Vì sao tách [thẻ trái]: bản đầu là một API với một database. Nhóm tách theo dữ liệu và cách chịu tải:\n"
            "- account: request nào cũng hỏi quyền.\n"
            "- energy: một service, một database, bốn tiến trình [chỉ bốn ô trong khối energy]: api phục vụ REST, insight tính tiền "
            "điện và cảnh báo, nilm tách tải, replay phát số đo. Cả bốn cùng dùng chuỗi số đo (khoảng 10 nghìn số mỗi "
            "nhà mỗi ngày), nên tách ra thì phải chép dữ liệu đó sang nhiều database.\n"
            "- copilot: phụ thuộc LLM bên ngoài, chậm không được kéo trang chính.\n"
            "- notification: gửi thư ngoài giao dịch (bản cũ giữ khóa dòng tới 20 s).\n"
            "- text2sql: chạy câu SQL do AI sinh, trên bản đọc riêng với role chỉ đọc.\n"
            "Ranh giới [thẻ phải]: mỗi service có mã nguồn, Dockerfile, database riêng; CI chặn import và truy vấn "
            "chéo ở mỗi lần đẩy mã.\n"
            "Chuyển: mọi request đều qua Envoy, nên em đi vào cổng trước.\n"
            "Đề: yêu cầu 2 (nhóm 3 người cần 3 service nghiệp vụ, nhóm có 5)."
        ),
    )
    # drawn as one SVG (diagrams/kien-truc.py), exported at 2x; 1736 x 520 keeps its 8 px margin
    d.pic(str(IMG / "kien-truc.png"), M - 4, 228, 1736, 520, alt="Kiến trúc: Envoy, năm service với các khối bên trong, database, RabbitMQ")
    cw = (RIGHT - M - 32) / 2
    panel(
        d,
        M,
        768,
        cw,
        168,
        "Vì sao tách từ monolith",
        "Tách theo dữ liệu và tải: số đo rất lớn, LLM chậm, SQL do AI sinh cần cô lập, gửi email không được giữ giao dịch DB.",
        "focus",
        18,
    )
    panel(
        d,
        M + cw + 32,
        768,
        cw,
        168,
        "Ranh giới được kiểm bằng CI",
        "Mỗi service có mã nguồn, Dockerfile, database riêng. CI chặn import và truy vấn chéo giữa các service.",
        "plain",
        18,
    )


# ============================================================ 4. Gateway
def s05_gateway(d):
    frame(
        d,
        "Kiến trúc · 2/2",
        "API Gateway",
        "envoy/envoy.yaml. 2 000 req/s là trần chung của cả cổng; giới hạn theo người nằm trong service (slide 6). "
        "Khóa công khai của Keycloak được nhớ 1 giờ.",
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
            "Envoy ghi đè x-gateway-key nên client không giả được header danh tính; giới hạn 2 000 req/s là trần chung cho cả cổng, không theo người (web là BFF nên Envoy chỉ thấy IP máy chủ web); "
            "giới hạn theo người nằm ở service: copilot 20 câu/phút mỗi người, tạo tài khoản khách 5/phút mỗi người truy cập. "
            "X-Service-Key: khóa bí mật chung trong .env (INTERNAL_SERVICE_KEY), service gọi /internal của nhau phải gửi kèm, "
            "service so khớp, sai thì 403 service_key_invalid; text2sql dùng khóa riêng TEXT2SQL_SERVICE_KEY và trả 401. Đây là khóa thứ hai: khóa thứ nhất là Envoy trả 404 cho /internal từ bên ngoài. "
            "account từ chối: 403 inactive_user, 409 account_deleting. "
            "Nếu hỏi account có phải điểm lỗi đơn không: đúng, nhóm chọn fail-closed. account dừng thì route cần "
            "đăng nhập trả 503, route công khai vẫn chạy; đổi lại không request nào lọt qua khi chưa kiểm quyền."
        ),
    )
    sw, sg = 264, 24
    xs = [408 + i * (sw + sg) for i in range(4)]
    node(d, xs[1], 248, sw, 72, "Keycloak", "khóa công khai", "external", 17, logo="keycloak")
    node(d, xs[2], 248, sw, 72, "account", "/internal/authz", "service", 17, logo="fastapi")
    node(d, M, 408, 240, 96, "Web · Android", "Bearer <jwt>", "service", 18)
    boundary(d, 376, 360, 1192, 168, "Envoy", logo="envoyproxy")
    steps = [
        ("Giới hạn tải", "local_ratelimit", "service", "429", "> 2 000/s"),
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
    label(d, xs[1] + sw / 2 - 272, 322, 260, "lấy khóa, nhớ 1 giờ", 12, MUTED, "r")
    label(d, xs[2] + sw / 2 + 12, 322, 260, "hỏi mỗi request", 12, MUTED)
    cw = (RIGHT - M - 64) / 3
    cards = [
        (
            "Không chứa luật nghiệp vụ",
            "Cổng chỉ xác định bạn là ai, thuộc nhà nào, vai trò gì. Được sửa nhà hay không do service quyết định.",
            "focus",
        ),
        (
            "Fail-closed",
            "account không trả lời thì route cần đăng nhập trả 503. Không request nào đi qua khi chưa kiểm quyền.",
            "plain",
        ),
        (
            "Chặn route nội bộ",
            "Client gọi /internal hay /docs nhận 404 tại cổng. Service gọi /internal của nhau phải kèm X-Service-Key, khóa bí mật chỉ các service biết.",
            "plain",
        ),
    ]
    for i, (h, b, tone) in enumerate(cards):
        panel(d, M + i * (cw + 32), 656, cw, 264, h, b, tone, 19)


# ============================================================ 5. Quy tắc trong API
RULES = [  # number, rule, how WattPrint applies it
    ("Đường dẫn là danh từ, có phiên bản", "/api/v1/homes/current/members"),
    ("Phương thức là hành động", "GET đọc · POST tạo · PUT/PATCH sửa · DELETE xóa"),
    ("Mã thành công theo kết quả", "200 · 201 đã tạo · 202 chạy nền · 204 không thân"),
    ("Lỗi một dạng ở mọi nơi", '{"code": máy đọc, "detail": người đọc}'),
    ("Mã lỗi nói đúng nguyên nhân", "401 token · 403 quyền · 409 trạng thái · 422 dữ liệu"),
    ("OpenAPI sinh từ code là hợp đồng", "mỗi service một tệp; CI đỏ khi route đổi"),
]
RESPONSES = [  # caller, request, status line, body lines (empty: no body)
    ("thành viên", "GET /api/v1/homes/current/members", "200 OK",
     ['[{"user_id": "3f2c…", "name": "Hà", "email": null,', '  "role": "owner", "detail": "full"}, …]']),
    ("chủ nhà", "POST /api/v1/homes/current/invites", "201 Created",
     ['{"code": "K7M2PQ9XAB", "expires_at": "2026-12-29T09:00:00Z"}']),
    ("thành viên thường", "POST /api/v1/homes/current/invites", "403 Forbidden",
     ['{"code": "home_owner_required",', ' "detail": "Only the home\'s owner can change it"}']),
    ("chủ nhà", "DELETE /api/v1/homes/current/members/3f2c…", "204 No Content", []),
]


def s06_rules(d):
    frame(
        d,
        "Thiết kế API",
        "Thiết kế REST API",
        "Phải: response thật của tài nguyên thành viên trong account (schema MemberRead, Invite, AppError). "
        "85 = account 31, energy 31, copilot 15, notification 8.",
        notes=(
            "Người nói: Hà. Khoảng 1 phút 30.\n"
            "Bên trái là sáu quy ước cả năm service cùng theo. Đường dẫn là danh từ và có v1; phương thức là "
            "hành động; mã thành công nói kết quả: 201 là đã tạo, 202 là đã nhận nhưng còn chạy nền, 204 là xong "
            "và không có thân.\n"
            "Lỗi ở đâu cũng một dạng: code là chuỗi cố định để ứng dụng rẽ nhánh, detail là câu cho lập trình "
            "viên. Mã lỗi nói đúng nguyên nhân: 401 token sai, 403 không có quyền, 404 không có, 409 xung đột "
            "trạng thái, 422 dữ liệu sai dạng, 429 gọi quá nhiều; 503 và 504 khi phụ thuộc không trả lời.\n"
            "Bên phải là response thật của một tài nguyên: thành viên của nhà. GET trả 200 và thân là chính dữ "
            "liệu, ở đây là danh sách thành viên, không bọc thêm lớp data. POST tạo mã mời trả 201 và thân là cái "
            "vừa tạo. Cùng request đó do thành viên thường gửi thì bị 403: thân chỉ có code và detail; "
            "home_owner_required là quy tắc nghiệp vụ nằm trong service. DELETE xong trả 204, không có thân.\n"
            "Mỗi service sinh một tệp OpenAPI 3.1 từ code; test hợp đồng so tệp với route đang chạy nên CI đỏ "
            "khi ai đổi route mà quên xuất lại. Tổng 85 thao tác qua cổng, không tính /health; text2sql có tệp riêng nhưng không qua cổng. Vài hành động không phải CRUD dùng động từ con, ví dụ invites/accept, voice/speak.\n"
            "Chuyển: có quy tắc cần dữ liệu của service khác, nên các service phải gọi nhau.\n"
            "Đề: yêu cầu 1 (quy tắc) và 3 (REST, 4xx có nghĩa, OpenAPI). Câu hỏi về API: Trang trả lời."
        ),
    )
    lw = 760
    head(d, M, 248, lw, "Quy ước chung · năm service")
    d.shape(M, 280, lw, 2, fill=INK)
    for i, (rule, how) in enumerate(RULES):
        y = 282 + i * 104
        d.text(M, y + 18, 48, 30, P(R(f"{i + 1:02}", 16, BRAND_T, font=MONO_M)), inset=False)
        d.text(M + 56, y + 14, lw - 56, 34, P(R(rule, 20, INK)), inset=False)
        d.text(M + 56, y + 54, lw - 56, 30, P(R(how, 15, INK2, font=MONO)), inset=False)
        d.shape(M, y + 103, lw, 1, fill=RULE)
    x = M + lw + 80
    w = RIGHT - x
    head(d, x, 248, w, "Response thật: thành công và lỗi")
    y = 284
    for who, req, st, body in RESPONSES:
        bad = st[0] == "4"
        h = 32 + 30 + 34 + len(body) * 28
        d.shape(x, y, w, h, fill=PAPER2)
        d.shape(x, y, 4, h, fill=ERR if bad else BRAND)
        d.text(x + 28, y + 14, w - 56, 28, P(R(req, 14, INK, font=MONO), R("   # " + who, 14, MUTED, font=MONO)), inset=False)
        d.text(x + 28, y + 46, w - 56, 30, P(R("HTTP/1.1 " + st, 17, ERR if bad else BRAND_T, font=MONO_M)), inset=False)
        for j, ln in enumerate(body):
            d.text(x + 28, y + 80 + j * 28, w - 56, 28, P(R(ln, 14, INK, font=MONO)), inset=False)
        y += h + 16
    label(d, x, y, w, "Quy tắc nghiệp vụ khác, cùng dạng lỗi:", 13, MUTED)
    for j, ln in enumerate(("409 already_has_home   403 home_read_only", "409 home_has_members   429 copilot_rate_limited")):
        d.text(x, y + 30 + j * 26, w, 26, P(R(ln, 14, INK2, font=MONO)), inset=False)


# ============================================================ 7. Gọi giữa service, breaker, bulkhead
BREAKER = [  # call, what happened, seconds for the bar, value, status, colour, highlighted
    ("Request 1", "3 lần thử × 2 s · hỏng 0→3", 6.6, "6,6 s", "504", AMBER, False),
    ("Request 2", "2 lần thử · hỏng 3→5: breaker mở", 4.2, "4,2 s", "504", AMBER, False),
    ("Request 3 đến 5", "breaker mở: không gọi energy", 0, "0 ms", "503", BRAND, True),
    ("Hết 10 s mở: thử 1 lần", "thử hỏng → mở lại · thật 30 s", 2.0, "2,0 s", "504", AMBER, False),
    ("energy chạy lại, thử 1 lần", "thử thành công → breaker đóng", 0.009, "6–9 ms", "200", TINT3, False),
]


def s07_calls(d):
    frame(
        d,
        "Giao tiếp · 1/3",
        "Gọi giữa các service",
        "http.py. Đo 18/12/2026, fault_breaker.sh: docker pause energy; mở breaker 10 s thay 30 s; "
        "pha bulkhead: giới hạn 4, không thử lại, breaker tắt.",
        notes=(
            "Người nói: Hà. Khoảng 1 phút 30 giây.\n"
            "Khi một service cần dữ liệu của service khác, ví dụ account cần hồ sơ nhà ở energy, nó gọi qua "
            "ServiceClient [chỉ hàng trên], một lớp dùng chung nên không service nào tự viết cách gọi riêng. "
            "Địa chỉ đích lấy từ biến môi trường, ví dụ ENERGY_URL.\n"
            "Bốn cơ chế, mỗi cái trả lời một câu hỏi. Timeout: mỗi lần gửi chỉ chờ tối đa 2 s, quá thì bỏ. Thử lại: "
            "hỏng thì gửi lại, tối đa 3 lần thử, chỉ với GET hoặc request có Idempotency-Key. Circuit breaker: bộ nhớ "
            "chung cho mọi lời gọi tới một đích; 5 lần thử hỏng liên tiếp thì thôi gọi đích đó, trả 503 ngay, để người "
            "dùng không phải chờ và đích đang hỏng không bị dồn thêm. Bulkhead: trần số lời gọi đang chờ cùng lúc tới "
            "một đích, để một đích chậm không giữ hết kết nối của bên gọi.\n"
            "Ba kết cục [chỉ hàng thứ hai]: đích trả 4xx là câu trả lời nghiệp vụ, trả nguyên và không thử lại. "
            "Hết giờ thành 504. Không kết nối được, đích lỗi 5xx, hoặc breaker đang mở thành 503. Người gọi luôn "
            "biết lỗi ở nghiệp vụ hay hạ tầng.\n"
            "Số đo [chỉ các thanh]: em cho energy treo bằng docker pause, rồi copilot gửi lần lượt từng request; mỗi request "
            "ServiceClient thử tối đa 3 lần. Request 1 thử đủ 3 lần, mỗi lần 2 s, chờ 0,2 s và 0,4 s giữa các lần: 6,6 s, "
            "đã có 3 lần hỏng. Request 2 thử thêm 2 lần là đủ 5 lần hỏng, breaker mở và dừng luôn: 4,2 s. Từ request 3 [dòng xanh], không gọi energy "
            "nữa mà trả 503 ngay, 0 ms: người dùng không phải chờ, energy không bị dồn thêm request. Sau thời gian "
            "mở, breaker thử đúng một lần; khi energy chạy lại thì đóng.\n"
            "Bulkhead [thẻ phải]: 10 request cùng lúc, chỉ 4 được vào chờ, 6 bị từ chối ngay.\n"
            "Chuyển: đó là một lời gọi. Có việc phải đi qua bốn nơi, ví dụ xóa tài khoản.\n"
            "Đề: yêu cầu 5 và điểm cộng breaker, bulkhead. Nếu hỏi: copilot gọi công cụ energy đặt 30 s không thử "
            "lại, energy gọi text2sql 120 s (báo cáo Bảng 5.1); phép đo gọi từ copilot bằng ServiceClient mặc định. "
            "Nếu hỏi 6,6 s có vượt timeout của cổng không: mỗi route ở Envoy có timeout riêng, route xóa tài khoản "
            "/users/... 15 s, nên đủ chỗ cho ba lần thử; route nào ngắn hơn thì client nhận 504 của cổng."
        ),
    )
    node(d, M, 248, 224, 96, "Bên gọi", "vd. copilot", "service", 19, logo="fastapi")
    boundary(d, 368, 216, 1176, 160, "ServiceClient · dùng chung")
    parts = [
        ("Timeout", "2 s mỗi lần thử"),
        ("Thử lại", "3 lần thử · GET"),
        ("Circuit breaker", "mở sau 5 lần hỏng"),
        ("Bulkhead", "32 cùng lúc"),
    ]
    pw, pg = 268, 16
    for i, (n, s) in enumerate(parts):
        node(d, 392 + i * (pw + pg), 264, pw, 80, n, s, "focal" if i == 2 else "service", 18)
    node(d, 1600, 248, 224, 96, "energy", "ENERGY_URL", "service", 19, logo="fastapi")
    edge(d, [(M + 224, 296), (368, 296)], color=INK)
    edge(d, [(1544, 296), (1600, 296)], color=INK)
    outs = [
        ("4xx", "trả nguyên", BRAND_T),
        ("504", "hết giờ · energy_timeout", ERR),
        ("503", "không kết nối, 5xx hoặc breaker mở · energy_unavailable", ERR),
    ]
    ow = [380, 520, RIGHT - M - 900 - 64]
    x = M
    for (code, t, c), wdt in zip(outs, ow):
        card(d, x, 400, wdt, 72, fill=PAPER2, line=None)
        d.text(
            x + 24,
            400,
            wdt - 48,
            72,
            P(R(code + "  ", 24, c, font=MONO_M), R(t, 16, INK2)),
            inset=False,
            anchor="ctr",
        )
        x += wdt + 32
    head(d, M, 512, 1100, "Đo: energy treo; copilot gửi lần lượt từng request, không qua cổng")
    y0, rh = 552, 76
    scale = 380 / 6.6
    for i, (phase, sub, sec, val, status, color, hi) in enumerate(BREAKER):
        y = y0 + i * rh
        if hi:
            d.shape(M, y, 1240 - M, rh - 8, fill=TINT2)
            focus_edge(d, M, y, rh - 8)
        d.text(M + 24, y + 6, 400, 30, P(R(phase, 18, INK, font=SEMI)), inset=False)
        label(d, M + 24, y + 36, 420, sub, 13, MUTED)
        bx = M + 464
        bw = max(sec * scale, 6)
        d.shape(bx, y + 16, bw, 36, fill=color)
        d.text(
            bx + bw + 16,
            y + 12,
            320,
            44,
            P(
                R(val, 19, INK, font=MONO_M),
                R("   " + status, 17, BRAND_T if status == "200" else ERR, font=MONO_M),
            ),
            inset=False,
        )
    x, w = 1296, RIGHT - 1296
    card(d, x, 512, w, 424, fill=PAPER2, line=None)
    head(d, x + 32, 536, w - 64, "Bulkhead · trần 4 khi đo (thật 32)")
    body(d, x + 32, 572, w - 64, 40, "10 request cùng lúc, tắt breaker và thử lại:", 17, INK2)
    for j, (n, st, t) in enumerate(
        [("4", "504", "được vào, chờ 2,0 s"), ("6", "503", "bị từ chối ngay")]
    ):
        yy = 640 + j * 128
        d.text(x + 32, yy, 120, 80, P(R(n + "×", 48, INK, font=MONO_M)), inset=False)
        d.text(x + 160, yy + 8, w - 192, 36, P(R(st, 20, ERR, font=MONO_M)), inset=False)
        body(d, x + 160, yy + 44, w - 192, 40, t, 17)


# ============================================================ 8. Saga
SAGA = [
    ("Khóa tài khoản", "REQUESTED", "account"),
    ("Xóa số đo", "ENERGY_ERASED", "energy"),
    ("Xóa hội thoại", "COPILOT_ERASED", "copilot"),
    ("Xóa thông báo", "NOTIFICATION_ERASED", "notification"),
    ("Xóa danh tính", "IDENTITY_DELETED", "Keycloak"),
    ("Xong", "DONE", "204 · xong ≤ 8 s"),
]


def s08_saga(d):
    frame(
        d,
        "Giao tiếp · 2/3",
        "Saga xóa tài khoản",
        "services/account/account_service/services/account.py. Keycloak treo: bản gọi một lượt đo 02/12, saga đo 03/12 trên account đã tách (tách 02/12).",
        notes=(
            "Người nói: Hà. Khoảng 1 phút 30 giây.\n"
            "Dữ liệu của một người nằm ở bốn nơi: energy, copilot, notification và Keycloak. Không có giao dịch "
            "nào trải qua cả bốn database, nên account điều phối bằng saga kiểu orchestration và lưu bước hiện tại vào bảng "
            "tb_deletion_saga.\n"
            "Đọc hàng trên từ trái sang phải: khóa tài khoản trước (token cũ bị từ chối ngay), rồi lần lượt nhờ "
            "từng service xóa phần của mình, cuối cùng xóa danh tính trong Keycloak.\n"
            "Dải dưới chuỗi bước chia ba pha (cách gọi của Chris Richardson): bước khóa hoàn tác được; bước energy là điểm quyết định (pivot); từ copilot trở đi chỉ đi tiếp, thử lại đến khi xong. Vì vậy energy xếp đầu: nó là bước xóa đầu tiên, từ chối ở đây thì chưa mất gì. Keycloak xếp gần cuối để danh tính còn cho tới khi dữ liệu đã xóa.\n"
            "Ba thẻ thiết kế: chọn orchestration vì người dùng đang chờ và cần một nơi biết saga tới đâu; mỗi kết quả commit trước bước sau nên account chết giữa chừng vẫn làm tiếp được; hai nhánh lỗi:\n"
            "- energy từ chối rõ ràng (4xx) [thẻ thứ ba]: saga hoàn tác, mở lại tài khoản và trả 503. Chỉ bước này hoàn tác, "
            "vì đây là bước xóa đầu tiên, chưa có dữ liệu nào mất. Các bước sau gặp lỗi thì ghi lại và thử tiếp.\n"
            "- Không biết kết quả, ví dụ lỗi mạng hay timeout [cũng thẻ thứ ba]: saga giữ nguyên bước, trả 202 kèm saga_id, "
            "vòng quét mỗi 60 s nhận saga đứng yên quá 120 s và làm tiếp. Ba bước xóa dữ liệu gửi Idempotency-Key nên gọi lại không xóa hai lần; Keycloak gặp tài khoản đã xóa thì trả 404, saga coi là xong.\n"
            "Số đo [thẻ xanh]: khi Keycloak treo, cách cũ gọi đồng bộ một lượt trả 503 sau 10 s và để dữ liệu xóa dở; saga "
            "trả 202 sau 8 s rồi tự xong khoảng 2 phút sau.\n"
            "Chuyển: có việc không cần chờ trả lời, chỉ cần báo cho service khác biết.\n"
            "Đề: yêu cầu 6. Chuyển: mời Trang.\n"
            "Nếu hỏi vì sao energy từ chối mà trả 503, không phải 409: luật của người dùng (còn thành viên, 409 "
            "home_has_members) đã kiểm trước khi saga chạy. energy từ chối ở bước này là lỗi phía hệ thống, người dùng "
            "không sửa được, nên trả 503 account_delete_unavailable để thử lại sau. Nếu hỏi vì sao 202 sau 8 s: account "
            "chờ Keycloak trong giới hạn của request, hết giờ thì trả 202 kèm saga_id và vòng quét làm tiếp."
        ),
    )
    head(
        d,
        M,
        248,
        1600,
        "DELETE /api/v1/users/me · 6 bước, trạng thái lưu trong tb_deletion_saga của account",
    )
    gap = 32
    w = (RIGHT - M - gap * 5) / 6
    for i, (n, state, owner) in enumerate(SAGA):
        x = M + i * (w + gap)
        kind = "focal" if i == 0 else "store" if i == 5 else "service"
        node(d, x, 296, w, 104, n, state, kind, 19)
        label(d, x, 412, w, owner, 14, INK2, "ctr")
        if i:
            edge(d, [(x - gap, 348), (x, 348)], color=INK)
    # Three phases of the saga (Richardson: compensatable, pivot, retriable).
    for i0, i1, txt, col in [
        (0, 0, "hoàn tác được", BRAND_T),
        (1, 1, "pivot · quyết định", ERR),
        (2, 5, "chỉ đi tiếp, thử lại đến khi xong", INK2),
    ]:
        x = M + i0 * (w + gap)
        ww = (i1 - i0) * (w + gap) + w
        card(d, x, 452, ww, 4, fill=col, line=None, r=0)
        label(d, x, 462, ww, txt, 14, col, "ctr")
    cw = (RIGHT - M - 64) / 3
    for k, (t, txt, tone) in enumerate(
        [
            (
                "Orchestration · account điều phối",
                "Người dùng đang chờ, cần một nơi biết saga tới đâu. "
                "Thứ tự nằm trong account, không rải qua sự kiện.",
                "plain",
            ),
            (
                "Lưu từng bước · gọi lại an toàn",
                "Mỗi kết quả commit vào tb_deletion_saga trước bước sau. "
                "Idempotency-Key <saga_id>:<service>; Keycloak 404 là xong.",
                "plain",
            ),
            (
                "Lỗi · hoàn tác hay chờ",
                "energy 4xx: mở lại tài khoản, trả 503. Timeout, 5xx: giữ bước, "
                "trả 202 kèm saga_id; quét mỗi 60 s làm tiếp.",
                "error",
            ),
        ]
    ):
        panel(d, M + k * (cw + 32), 520, cw, 190, t, txt, tone, 17)
    card(d, M, 736, RIGHT - M, 200, fill=TINT2, line=None)
    focus_edge(d, M, 736, 200)
    head(d, M + 32, 760, 900, "Đo khi Keycloak treo lúc xóa tài khoản")
    half = (RIGHT - M - 96) / 2
    for j, (h, val, t) in enumerate(
        [
            (
                "Gọi đồng bộ một lượt, không saga",
                "503 sau 10 s",
                "Dữ liệu đã xóa một phần, người dùng phải gọi lại.",
            ),
            (
                "Saga",
                "202 sau 8 s",
                "Hết 8 s thì trả saga_id; tự xong 2 phút sau khi Keycloak chạy lại.",
            ),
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
        "Giao tiếp · 3/3",
        "Sự kiện qua RabbitMQ",
        "libs/wattprint_common/wattprint_common/events.py. Đo 18/12/2026 bằng fault_m7.sh; DLQ đo 22/12 bằng demo_dlq.py trên core.energy.member.",
        notes=(
            "Người nói: Trang. Khoảng 1 phút 15 giây.\n"
            "Có việc không cần chờ trả lời, chỉ cần báo. Ví dụ insight của energy mở một cảnh báo điện bất thường: "
            "energy không gọi thẳng notification mà phát sự kiện energy.alert.opened.\n"
            "[chỉ trái] energy ghi sự kiện vào bảng tb_outbox trong cùng giao dịch mở cảnh báo, rồi vòng relay đẩy lên "
            "RabbitMQ, có publisher confirm.\n"
            "[chỉ khung RabbitMQ] Exchange wattprint.events kiểu topic nhận tin và chia theo khóa. Mỗi service nhận tự "
            "khai báo queue riêng và đăng ký khóa nó quan tâm. Khóa energy.alert.opened có hai queue đăng ký: "
            "notification.alerts để gửi email và push, copilot.proactive để Wappi nhắn chủ động. energy không biết ai "
            "nghe; thêm bên nghe thì không sửa energy.\n"
            "[chỉ phải] Mỗi bên nhận ghi id sự kiện vào tb_processed_message cùng giao dịch xử lý; gặp lại id cũ thì "
            "bỏ qua.\n"
            "[chỉ ba thẻ] Ba đảm bảo và kết quả đo: tắt RabbitMQ không mất tin, tắt rồi bật notification không gửi "
            "trùng, tin hỏng sau 6 lần giao sang hàng lỗi và các tin sau vẫn chạy.\n"
            "Toàn hệ thống: 3 service phát (account, energy, copilot), 8 loại sự kiện, 10 queue.\n"
            "Chuyển: thiết kế là vậy, giờ em tắt thật từng phần để kiểm.\n"
            "Đề: điểm cộng hàng đợi, consumer idempotent, DLQ. Nếu hỏi: quorum queue, x-delivery-limit 5 (giao lần "
            "đầu cộng 5 lần giao lại), prefetch 1, replay_dlq.py phát lại tin từ DLQ."
        ),
    )
    head(
        d,
        M,
        232,
        1700,
        "Ví dụ: energy mở cảnh báo · cả hệ thống: 3 service phát, 8 loại sự kiện, 10 queue",
    )
    # publisher
    node(d, M, 330, 280, 104, "energy", "insight", "service", 19, logo="fastapi")
    label(d, M, 446, 280, "OUTBOX · tb_outbox", 14, BRAND_T, "ctr")
    # broker
    boundary(d, 440, 272, 1000, 360, "RabbitMQ · broker", logo="rabbitmq")
    node(d, 480, 330, 330, 104, "wattprint.events", "exchange · topic", "store", 19)
    qx, qw = 1000, 400
    node(d, qx, 296, qw, 88, "notification.alerts", "queue", "store", 18)
    node(d, qx, 412, qw, 88, "copilot.proactive", "queue", "store", 18)
    node(d, qx, 548, qw, 64, "<queue>.dlq", "hàng lỗi", "store", 16)
    edge(d, [(M + 280, 382), (480, 382)], color=INK)
    label(d, M + 296, 334, 160, "relay", 13, MUTED)
    edge(d, [(810, 382), (900, 382), (900, 340), (qx, 340)], color=INK)
    edge(d, [(900, 382), (900, 456), (qx, 456)], color=INK)
    label(d, 480, 446, 330, "khóa: energy.alert.opened", 14, BRAND_T, "ctr")
    head(d, 480, 508, 480, "8 khóa sự kiện · <service>.<việc>", MUTED)
    for j, ln in enumerate(
        [
            "account  member.changed, member.removed, guest.expired",
            "energy   alert.opened, plan.checkin, nilm.lagging",
            "copilot  proposal.ready, feedback.negative",
        ]
    ):
        label(d, 480, 538 + j * 28, 516, ln, 11, INK2)
    edge(d, [(qx + qw / 2, 500), (qx + qw / 2, 548)], color=ERR, dash="dash")
    label(d, qx + qw / 2 + 12, 508, 180, "sau 6 lần giao", 13, ERR)
    # consumers
    cx, cw = 1520, RIGHT - 1520
    node(d, cx, 296, cw, 88, "notification", "email, push FCM", "focal", 18, logo="fastapi")
    node(d, cx, 412, cw, 88, "copilot", "Wappi soạn đề xuất", "service", 18, logo="fastapi")
    edge(d, [(qx + qw, 340), (cx, 340)], color=INK)
    edge(d, [(qx + qw, 456), (cx, 456)], color=INK)
    label(d, cx, 512, cw, "INBOX · tb_processed_message", 12, BRAND_T, "ctr")
    cards = [
        (
            "Outbox · không mất tin",
            "Sự kiện ghi cùng giao dịch với dữ liệu; relay đẩy lên, chờ broker xác nhận rồi mới đánh dấu đã gửi.",
            "Tắt RabbitMQ: bật lại thì gửi tiếp",
        ),
        (
            "Inbox · không gửi trùng",
            "RabbitMQ giao ít nhất một lần. Bên nhận ghi id sự kiện cùng giao dịch xử lý; gặp lại id cũ thì bỏ qua.",
            "Tắt, bật notification: một thông báo",
        ),
        (
            "DLQ · không kẹt hàng",
            "Quorum queue: lỗi mãi thì sau 6 lần giao chuyển sang <queue>.dlq; replay_dlq.py phát lại khi đã sửa.",
            "Tin hỏng vào DLQ, tin sau vẫn chạy",
        ),
    ]
    w3 = (RIGHT - M - 64) / 3
    for i, (t, txt, res) in enumerate(cards):
        x = M + i * (w3 + 32)
        card(d, x, 672, w3, 264, fill=PAPER2, line=None)
        head(d, x + 32, 696, w3 - 64, t)
        body(d, x + 32, 732, w3 - 64, 110, txt, 17)
        label(d, x + 32, 868, w3 - 64, "ĐO · " + res, 14, BRAND_T)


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
            "- Tắt account: mọi route cần đăng nhập trả 503 (khoảng 5 ms khi account đã tắt hẳn; ngay lúc vừa tắt khoảng 1 s vì Envoy chờ connect_timeout 1 s), vì cổng không hỏi được quyền thì chặn "
            "(fail-closed). Route công khai vẫn 200.\n"
            "- Tắt energy hoặc DB của energy: chỉ route của energy lỗi. account, notification, copilot vẫn 200.\n"
            "- Tắt copilot-db: chỉ copilot lỗi.\n"
            "Kết luận trước [chỉ hai thẻ trên]: bản monolith ngày 02/12, tắt database là mọi route trả 500 văn bản thuần "
            "sau 3,9 s. Bản năm service giữ lỗi trong service gây ra nó, và trả mã có nghĩa.\n"
            "Chuyển: toàn bộ hệ thống này chạy bằng một lệnh, và đó là phần demo.\n"
            "Đề: yêu cầu 8 (thử ≥ 2 tình huống lỗi, có số liệu trước và sau). Nếu hỏi ô 504: route đó có timeout "
            "của cổng 2 s và 5 s, hết giờ trước khi energy kịp trả 503."
        ),
    )
    first = 480
    cw = (RIGHT - M - first) / 4
    for j, f in enumerate(FAULTS):
        d.text(M + first + j * cw, 464, cw, 28, P(mono(f, 12, INK), align="ctr"), inset=False)
    d.shape(M, 500, RIGHT - M, 2, fill=INK)
    for i, (route, owner, cells) in enumerate(ROUTES):
        top = 508 + i * 72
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
    label(
        d,
        M,
        872,
        RIGHT - M,
        "Xanh 200: chạy  ·  Đỏ 503: không dùng được  ·  Vàng 504: hết giờ  ·  /homes/provinces: danh mục tỉnh trong hồ sơ nhà của energy, công khai, cổng chờ tối đa 5 s",
        13,
        MUTED,
    )
    cw2 = (RIGHT - M - 96) / 2
    panel(
        d,
        M,
        248,
        cw2,
        176,
        "Trước · monolith · 02/12",
        "Tắt database: mọi route, kể cả /users/me, trả 500 văn bản thuần sau 3,9 s.",
        "error",
        20,
    )
    d.text(M + cw2, 304, 96, 60, P(R("→", 36, MUTED), align="ctr"), inset=False)
    panel(
        d,
        M + cw2 + 96,
        248,
        cw2,
        176,
        "Sau · năm service · 18/12",
        "Tắt DB của energy: chỉ route của energy lỗi, service khác vẫn 200. Tắt account: 503 có chủ ý (fail-closed).",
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
            "Cả hệ thống dựng bằng một lệnh docker compose up, 22 container: 5 service, 4 worker, 7 kho dữ liệu, Envoy, Keycloak, RabbitMQ, Mailpit và 2 job khởi tạo; không cần tạo tệp .env. Mỗi service "
            "có Dockerfile riêng, chạy migration rồi mới mở cổng; --wait chờ đến khi mọi service khỏe.\n"
            "Kiểm thử: bốn bộ Postman, 64 request, 96 kiểm tra, không lỗi; trong đó có các request cố ý vi phạm "
            "quy tắc để thấy 4xx. CI chạy khi đẩy lên main và mỗi PR: 2 036 test pass, 28 bỏ qua.\n"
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
            "# 5 service, 4 worker: insight, nilm, replay, text2sql-worker",
            "# Envoy, Keycloak, RabbitMQ, Mailpit, 7 kho dữ liệu, 2 job",
            "$ bash scripts/smoke_up.sh",
        ],
        size=17,
        title="Một lệnh dựng cả hệ thống",
    )
    stats = [
        ("22", "chạy bằng một lệnh, không cần .env", "container"),
        ("64", "Postman: 96 assertion, 0 lỗi", "request"),
        ("2036", "1 638 của bốn service, 398 của text2sql; CI chạy mỗi lần đẩy mã", "test"),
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
        "Gọi luồng chính qua Envoy :21093",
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
    head(d, M, 832, 400, "Phân công")
    for j, (n, t) in enumerate(
        [
            ("Giang", "energy, copilot, text2sql"),
            ("Hà", "account, gateway, saga"),
            ("Trang", "notification, API, kiểm thử"),
        ]
    ):
        d.text(M + j * 336, 864, 320, 64, P(R(n, 18, INK, font=SEMI)), inset=False)
        body(d, M + j * 336, 896, 320, 40, t, 16)
    browser(
        d, IMG / "h6-tong-quan-desktop.png", 1152, 248, 672, alt="Trang Tổng quan của dashboard web"
    )
    footer(d)


def build():
    d = Deck()
    for s in (
        s01_cover,
        s02_problem,
        s03_stack,
        s04_architecture,
        s05_gateway,
        s06_rules,
        s07_calls,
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
