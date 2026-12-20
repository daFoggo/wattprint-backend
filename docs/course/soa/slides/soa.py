"""Deck bảo vệ môn Phát triển phần mềm hướng dịch vụ: WattPrint kể như pitch kỹ thuật của một hệ thống.

Mười slide (đề giới hạn 10), mỗi slide một hình: bìa, nghiệp vụ, phân rã service, API, gateway, giao tiếp tin cậy,
saga, sự kiện, thử nghiệm lỗi, triển khai và kiểm thử. Số liệu lấy từ báo cáo ../report (đo 18/12/2026).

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


def ptit(d, x=1774):
    d.pic("logo-ptit.png", x, 56, 35, 45.78, alt="PTIT")


ds.logos = ptit  # frame() draws the logo through ds.logos; this course shows only the PTIT mark


def label(d, x, y, w, text, size=13, color=MUTED, align="l", font=MONO):
    """Lower-case mono text: codes, routes and table names keep their real spelling."""
    d.text(x, y, w, size * 2 + 8, P(R(text, size, color, font=font), align=align), inset=False)


def term(d, x, y, w, lines, size=16, title=""):
    """Light terminal block: '$' command in ink, '#' comment muted, (text, colour) for anything else."""
    lh = size * 2 * 1.5
    h = len(lines) * lh + 56 + (36 if title else 0)
    card(d, x, y, w, h, fill=PAPER2, line=None)
    top = y + 28
    if title:
        d.text(x + 32, top, w - 64, 24, P(mono(title, 11, BRAND_T)), inset=False)
        top += 36
    for i, ln in enumerate(lines):
        text, color = ln if isinstance(ln, tuple) else (ln, MUTED if ln.startswith("#") else INK)
        d.text(
            x + 32,
            top + i * lh,
            w - 64,
            lh,
            P(R(text, size, color, font=MONO_M if text.startswith("$") else MONO)),
            inset=False,
        )
    return h


def note_card(d, x, y, w, h, head, body, focus=False, size=18):
    card(d, x, y, w, h, fill=TINT2 if focus else PAPER2, line=None)
    if focus:
        focus_edge(d, x, y, h)
    d.text(x + 32, y + 24, w - 64, 24, P(mono(head, 11, BRAND_T if focus else MUTED)), inset=False)
    d.text(
        x + 32,
        y + 60,
        w - 64,
        h - 72,
        P(R(body, size, INK if focus else INK2), line=size * 1.45),
        inset=False,
    )


# ============================================================ 1. Bìa
def s01_cover(d):
    d.slide(
        notes=(
            "Người nói: Giang.\n"
            "- WattPrint cho hộ gia đình biết điện đi vào thiết bị nào, tốn bao nhiêu tiền và nên làm gì.\n"
            "- Môn này nhóm trình bày phần backend: bốn service sau API gateway, text2sql chạy nội bộ; web và Android dùng chung.\n"
            "- Thứ tự: nghiệp vụ, phân rã service, API, gateway, giao tiếp tin cậy, saga, sự kiện, thử nghiệm lỗi, "
            "triển khai và kiểm thử, rồi demo."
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


# ============================================================ 2. Nghiệp vụ
RULES = [
    ("Một tài khoản chỉ thuộc một nhà", "account", "409 already_has_home"),
    ("Chỉ chủ nhà mời, sửa nhà, xóa lịch sử đo", "account, energy", "403 home_owner_required"),
    ("Người xem chỉ đọc, không đổi trạng thái nhà", "account, energy", "403 home_read_only"),
    ("Thành viên mức daily không xem số theo giờ", "energy", "403 detail_restricted"),
    ("Chủ nhà không xóa tài khoản khi nhà còn người", "account", "409 home_has_members"),
    ("Gửi dữ liệu nhà cho AI cần sự đồng ý", "copilot", "403 consent_required"),
    ("Mỗi người hỏi Wappi tối đa 20 câu mỗi phút", "copilot", "429 copilot_rate_limited"),
    ("Email thử chỉ gửi khi đã đồng ý nhận email", "notification", "409 no_email_consent"),
]


def s02_business(d):
    frame(
        d,
        "Yêu cầu 1 · Nghiệp vụ",
        "Bài toán và quy tắc nghiệp vụ",
        "Báo cáo Bảng 1.2 liệt kê đủ 15 quy tắc. Thân lỗi có dạng {code, detail}.",
        notes=(
            "Người nói: Hà.\n"
            "- Bài toán: công tơ chỉ cho biết tổng điện; WattPrint tách theo thiết bị bằng NILM, tính tiền theo "
            "bậc giá EVN, cảnh báo bất thường, có trợ lý Wappi.\n"
            "- Người dùng: quyền trong nhà có hai thuộc tính, vai trò (ghi gì) và mức chi tiết (xem mịn đến đâu), "
            "lưu ở tb_home_member của account. Khách demo là người dùng Keycloak thật, sống 24 giờ.\n"
            "- Bảng phải: 8 trong 15 quy tắc. Mỗi quy tắc có mã HTTP và code riêng, client rẽ nhánh theo code.\n"
            "- Nếu hỏi về tranh chấp: nhận mã mời và xóa tài khoản cùng lấy pg_advisory_xact_lock theo nhà, "
            "nên không ai lọt vào nhà đang bị xóa (409 home_closing)."
        ),
    )
    d.text(M, 248, 560, 24, P(mono("Bài toán", 11, BRAND_T)), inset=False)
    d.text(
        M,
        284,
        560,
        190,
        P(
            R(
                "Công tơ chỉ cho biết tổng điện của cả nhà. WattPrint tách điện theo thiết bị, "
                "tính tiền theo bậc giá EVN, cảnh báo bất thường và trả lời câu hỏi qua trợ lý Wappi.",
                20,
                INK,
            ),
            line=30,
        ),
        inset=False,
    )
    d.text(M, 512, 560, 24, P(mono("Người dùng trong một nhà", 11, BRAND_T)), inset=False)
    roles = [
        ("Chủ nhà", "owner · full"),
        ("Thành viên", "member · full"),
        ("Thành viên xem theo ngày", "member · daily"),
        ("Khách xem nhà mẫu", "viewer · 24 giờ"),
    ]
    for i, (name, code) in enumerate(roles):
        y = 552 + i * 72
        d.shape(M, y + 70, 560, 1, fill=RULE)
        d.text(M, y + 18, 340, 36, P(R(name, 19, INK, font=MED)), inset=False)
        label(d, M + 340, y + 22, 220, code, 14, MUTED, "r")
    # rule ledger: rule, owning service, response
    x0, cols = 736, [520, 184, 384]
    head = ["Quy tắc", "Service", "Khi vi phạm"]
    for i, t in enumerate(head):
        d.text(x0 + sum(cols[:i]) + 16, 248, cols[i] - 32, 28, P(mono(t, 11)), inset=False)
    d.shape(x0, 284, sum(cols), 2, fill=INK)
    for r, (rule, svc, resp) in enumerate(RULES):
        top = 286 + r * 80
        d.text(
            x0 + 16, top, cols[0] - 32, 80, P(R(rule, 16, INK), line=22), inset=False, anchor="ctr"
        )
        d.text(
            x0 + cols[0] + 16,
            top,
            cols[1] - 24,
            80,
            P(R(svc, 13, INK2, font=MONO), line=20),
            inset=False,
            anchor="ctr",
        )
        status, code = resp.split(" ", 1)
        d.text(
            x0 + cols[0] + cols[1] + 16,
            top,
            cols[2] - 24,
            80,
            P(R(status + " ", 14, ERR, font=MONO_M), R(code, 13, INK, font=MONO)),
            inset=False,
            anchor="ctr",
        )
        d.shape(x0, top + 79, sum(cols), 1, fill=RULE)


# ============================================================ 3. Phân rã service
SERVICES = [  # name, why it is its own service, database, logo of the database
    ("account", "danh tính · quyền", "account-db", "PostgreSQL 18", "postgresql"),
    ("energy", "số đo · hóa đơn", "db", "TimescaleDB", "timescale"),
    ("copilot", "Wappi · LLM", "copilot-db", "pgvector", "postgresql"),
    ("text2sql", "SQL chỉ đọc", "text2sql-db", "PG 18 + Qdrant", "qdrant"),
    ("notification", "email · FCM", "notification-db", "PostgreSQL 18", "postgresql"),
]


def s03_services(d):
    frame(
        d,
        "Yêu cầu 2 · Phân rã service",
        "Phân rã service và dữ liệu",
        "Nét liền: lời gọi HTTP chính. Nét đứt: sự kiện RabbitMQ. check_ownership.py trong CI: "
        "0 khóa ngoại, 0 câu SQL, 0 import chéo giữa service.",
        notes=(
            "Người nói: Giang.\n"
            "- Năm service, mỗi service một thư mục, một Dockerfile, một database (database per service).\n"
            "- Chia theo ranh giới dữ liệu và cách chịu tải, không chia theo bảng hay màn hình:\n"
            "  account: danh tính và quyền mà mọi service cần hỏi, Envoy hỏi một lần qua ext_authz.\n"
            "  energy giữ 4 tiến trình (api, insight, nilm, replay) vì cùng đọc chuỗi số đo; tách ra sẽ phải "
            "chép khoảng 10 nghìn số đo mỗi nhà mỗi ngày qua lại.\n"
            "  copilot: độ trễ theo LLM bên ngoài, chậm hay dừng không kéo dashboard theo.\n"
            "  notification: gửi thư ngoài giao dịch tính cảnh báo (bản cũ giữ khóa dòng tới 20 s).\n"
            "  text2sql: chạy SQL do AI sinh trên bản đọc riêng, role chỉ đọc; không có route qua Envoy.\n"
            "- Ranh giới được kiểm bằng script trong CI, và mỗi service phục vụ bằng role *_app chỉ đọc ghi dòng."
        ),
    )
    node(
        d,
        M,
        248,
        560,
        88,
        "Web Next.js · Android Expo",
        "BFF gọi từ server · app gọi trực tiếp",
        "service",
        18,
        logo="nextdotjs",
    )
    node(d, 1504, 248, 320, 88, "Keycloak 26", "OIDC · JWKS", "external", 18, logo="keycloak")
    node(
        d,
        M,
        400,
        RIGHT - M,
        88,
        "Envoy 1.34 · API gateway",
        "điểm vào duy nhất :21093 · jwt_authn · ext_authz · định tuyến",
        "focal",
        20,
        logo="envoyproxy",
    )
    edge(d, [(M + 280, 336), (M + 280, 400)], color=INK)
    edge(d, [(1664, 400), (1664, 336)], dash="dash", label="JWKS")
    w, gap = 288, 72
    for i, (name, sub, db, engine, logo) in enumerate(SERVICES):
        x = M + i * (w + gap)
        node(d, x, 560, w, 104, name, sub, "service", 19, logo="fastapi")
        node(d, x, 728, 216, 80, db, engine, "store", 16)
        edge(d, [(x + 108, 664), (x + 108, 728)])
        if name != "text2sql":
            edge(d, [(x + 144, 488), (x + 144, 560)], color=INK)
            edge(d, [(x + 256, 664), (x + 256, 872)], dash="dash", arrow=False)
    xs = [M + i * (w + gap) for i in range(5)]
    edge(d, [(xs[0] + w, 612), (xs[1], 612)])  # account erases energy data in the saga
    edge(d, [(xs[2], 612), (xs[1] + w, 612)])  # copilot calls energy tools
    edge(d, [(xs[2] + w, 612), (xs[3], 612)])  # copilot asks text2sql
    label(d, xs[3], 520, w, "không có route qua Envoy", 13, MUTED, "ctr")
    node(
        d,
        M,
        872,
        RIGHT - M,
        64,
        "RabbitMQ 4",
        "exchange wattprint.events · outbox · inbox · DLQ",
        "store",
        17,
        logo="rabbitmq",
    )


# ============================================================ 4. API
def s04_api(d):
    frame(
        d,
        "Yêu cầu 3 · API REST và OpenAPI",
        "Thiết kế API REST",
        "Đếm từ năm tệp OpenAPI 3.1 trong docs/course/soa/api, không tính /health.",
        notes=(
            "Người nói: Trang.\n"
            "- Quy ước chung: /api/v1/<tài nguyên>, phương thức là hành động; 201 tạo mới, 202 nhận việc chưa xong, "
            "204 không có thân. Ba luồng dùng SSE: /energy/stream, /copilot/chat, kết quả hành động.\n"
            "- Số thao tác: account 31, energy 31, copilot 15, notification 8; Envoy chuyển 85 thao tác. "
            "text2sql có 63 thao tác nội bộ, khóa dịch vụ riêng.\n"
            "- Ví dụ: chủ nhà xóa tài khoản khi nhà còn thành viên, nhận 409 home_has_members.\n"
            "- Mã HTTP: 401 chưa biết người gọi, 403 biết nhưng không có quyền, 404 không có hoặc không được lộ, "
            "409 xung đột trạng thái, 429 quá tần suất.\n"
            "- OpenAPI sinh từ code FastAPI; test_openapi_contract.py làm CI đỏ khi đổi route mà quên xuất lại."
        ),
    )
    stats = [
        ("31", "thao tác · account"),
        ("31", "thao tác · energy"),
        ("15", "thao tác · copilot"),
        ("8", "thao tác · notification"),
        ("63", "thao tác nội bộ · text2sql"),
    ]
    for i, (v, lab) in enumerate(stats):
        stat(d, M + i * 352, 216, 320, v, lab, size=64, color=MUTED if i == 4 else BRAND_T)
    d.shape(M, 488, RIGHT - M, 1, fill=RULE)
    term(
        d,
        M,
        528,
        1000,
        [
            ("DELETE /api/v1/users/me", INK),
            ("Authorization: Bearer <jwt>", MUTED),
            ("HTTP/1.1 409 Conflict", ERR),
            ('{"code": "home_has_members",', INK),
            (' "detail": "Other people belong to this home…"}', INK),
        ],
        size=16,
        title="Lỗi nghiệp vụ trả 4xx có code",
    )
    rail(
        d,
        1160,
        512,
        664,
        [
            (
                "Một dạng lỗi",
                "Service và Envoy cùng trả {code, detail}. Client rẽ nhánh theo code.",
            ),
            (
                "Mã HTTP theo ngữ nghĩa",
                "401 chưa xác thực, 403 không có quyền, 409 xung đột trạng thái, 429 quá tần suất.",
            ),
            ("Hợp đồng trong CI", "OpenAPI sinh từ code. CI so với tệp đã lưu ở mỗi lần đẩy mã."),
        ],
    )


# ============================================================ 5. Gateway
def s05_gateway(d):
    frame(
        d,
        "Yêu cầu 4 · Điểm cộng JWT",
        "API Gateway và xác thực JWT",
        "envoy/envoy.yaml: bốn cluster nghiệp vụ api, account, copilot, notification; không có cluster tới text2sql.",
        notes=(
            "Người nói: Hà.\n"
            "- Envoy là điểm vào duy nhất; bốn service chỉ expose trong mạng Docker.\n"
            "- Mỗi request qua bốn bộ lọc theo thứ tự: local_ratelimit (trần 2 000 req/s cho cả cổng, web là BFF nên "
            "không giới hạn theo IP), jwt_authn (chữ ký, iss, aud; JWKS nhớ 3 600 s), ext_authz (hỏi account, 2 s, "
            "trả header x-account-id, x-home-id, x-home-role, x-home-detail), router (timeout, thử lại theo route).\n"
            "- Đánh đổi fail-closed: failure_mode_allow false. account dừng thì route cần đăng nhập trả 503, "
            "để người bị khóa hoặc đang xóa tài khoản không lọt qua. Route công khai vẫn 200.\n"
            "- Envoy ghi đè x-gateway-key; service chỉ tin header danh tính khi khóa đúng.\n"
            "- Không có luật nghiệp vụ trong gateway: câu hỏi 'được sửa nhà không' do service sở hữu dữ liệu trả lời."
        ),
    )
    widths = [200, 264, 264, 264, 264, 216]
    gap = (RIGHT - M - sum(widths)) / 5
    xs = [M + sum(widths[:i]) + i * gap for i in range(6)]
    steps = [
        ("Ứng dụng", "Bearer <jwt>", "service"),
        ("local_ratelimit", "2 000 req/s", "service"),
        ("jwt_authn", "chữ ký · iss · aud", "focal"),
        ("ext_authz", "hỏi account · 2 s", "focal"),
        ("router", "timeout · thử lại", "service"),
        ("service đích", "nhận danh tính", "service"),
    ]
    y = 456
    for i, (n, s, k) in enumerate(steps):
        node(d, xs[i], y, widths[i], 104, n, s, k, 16)
        if i:
            edge(d, [(xs[i - 1] + widths[i - 1], y + 52), (xs[i], y + 52)], color=INK)
    # the two upstreams the filters ask, above them
    node(d, xs[2], 264, 264, 80, "Keycloak", "khóa công khai", "external", 16, logo="keycloak")
    edge(
        d, [(xs[2] + 132, 344), (xs[2] + 132, 456)], dash="dash", arrow=False, label="JWKS · 3600 s"
    )
    node(d, xs[3], 264, 264, 80, "account", "/internal/authz", "service", 16, logo="fastapi")
    edge(d, [(xs[3] + 132, 456), (xs[3] + 132, 344)], label="ext_authz")
    fails = [
        None,
        ("429", "gateway_busy"),
        ("401", "invalid_credentials"),
        ("503", "gateway_unavailable"),
        ("504", "gateway_timeout"),
        None,
    ]
    for i, f in enumerate(fails):
        if f:
            cx = xs[i] + widths[i] / 2
            d.text(
                cx - 150, 584, 300, 32, P(R(f[0], 18, ERR, font=MONO_M), align="ctr"), inset=False
            )
            label(d, cx - 150, 620, 300, f[1], 16, INK2, "ctr")
    cw = (RIGHT - M - 2 * 32) / 3
    cards = [
        (
            "Fail-closed",
            "account không trả lời thì route cần đăng nhập trả 503, không request nào đi qua "
            "mà thiếu kiểm tra quyền.",
            True,
        ),
        (
            "Không chứa luật nghiệp vụ",
            "Envoy chỉ xác thực, định tuyến, giới hạn tải, timeout và thử lại.",
            False,
        ),
        (
            "Chặn route nội bộ",
            "/api/v1/internal, /docs trả 404 tại cổng. Envoy ghi đè x-gateway-key.",
            False,
        ),
    ]
    for i, (h, b, f) in enumerate(cards):
        note_card(d, M + i * (cw + 32), 712, cw, 224, h, b, f)


# ============================================================ 6. Giao tiếp tin cậy
AMBER = "F2BE6B"  # light amber: bars stay light, no dark blocks
BREAKER = [  # phase, detail, seconds for the bar, value, status, colour, highlighted
    ("energy khỏe", "5 lời gọi", 0.037, "7–37 ms", "200", TINT3, False),
    ("Treo, lời gọi 1", "3 lần thử", 6.6, "6,6 s", "504 energy_timeout", AMBER, False),
    ("Lời gọi 2", "breaker mở giữa chừng", 4.2, "4,2 s", "504 energy_timeout", AMBER, False),
    ("Lời gọi 3 đến 5", "breaker đang mở", 0, "0 ms", "503 energy_unavailable", BRAND, True),
    ("Nửa mở sau 10 s", "thử đúng một lần", 2.0, "2,0 s", "504 breaker mở lại", AMBER, False),
    ("Sau docker unpause", "breaker đóng", 0.009, "6–9 ms", "200", TINT3, False),
]


def s06_reliability(d):
    frame(
        d,
        "Yêu cầu 5 · Điểm cộng breaker, bulkhead",
        "Giao tiếp liên service tin cậy",
        "fault_breaker.sh, đo 18/12/2026: docker pause energy, gọi từ copilot. "
        "Script đặt thời gian mở 10 s thay cho 30 s để rút ngắn phép đo.",
        notes=(
            "Người nói: Trang.\n"
            "- Mọi lời gọi HTTP giữa service đi qua ServiceClient dùng chung (libs/wattprint_common/http.py), "
            "trừ luồng SSE copilot tới text2sql.\n"
            "- Mỗi đường gọi đặt lại thông số theo việc: copilot gọi công cụ energy 30 s không thử lại, "
            "energy gọi text2sql 120 s. Báo cáo Bảng 5.1 liệt kê đủ.\n"
            "- Phân loại lỗi: 4xx là câu trả lời nghiệp vụ, trả nguyên và breaker đếm lại từ 0. "
            "Hết giờ thành 504 <tên>_timeout; từ chối kết nối, 5xx hoặc breaker mở thành 503 <tên>_unavailable kèm Retry-After.\n"
            "- Đọc biểu đồ: không có breaker, mỗi lời gọi tới energy đang treo mất 6,6 s. Breaker mở thì lỗi ngay trong 0 ms. "
            "Nửa mở chỉ thử một lần (đã sửa từ 3 lần, 6,6 s xuống 2,0 s).\n"
            "- Bulkhead: phép đo đặt giới hạn 4, 10 lời gọi cùng lúc cho 4 lần 504 và 6 lần 503 ngay.\n"
            "- Lỗi: 4xx giữ nguyên, 503 <tên>_unavailable, 504 <tên>_timeout.\n"
            "- Địa chỉ service từ biến môi trường; /api/v1/health chạy SELECT 1, Docker Compose dùng làm healthcheck."
        ),
    )
    d.text(M, 248, 640, 24, P(mono("ServiceClient · mặc định", 11, BRAND_T)), inset=False)
    ledger(
        d,
        M,
        288,
        [240, 480],
        ["Cơ chế", "Giá trị"],
        [
            ["Timeout", "nối 0,5 s, tổng 2 s"],
            ["Thử lại", "2 lần cho GET hoặc có Idempotency-Key"],
            ["Circuit breaker", "mở 30 s sau 5 lần thử hỏng liên tiếp"],
            ["Bulkhead", "tối đa 32 lời gọi cùng lúc mỗi đích"],
        ],
        row_h=104,
        size=17,
    )
    x0 = 900
    d.text(
        x0, 248, 984, 24, P(mono("Đo circuit breaker khi energy bị treo", 11, BRAND_T)), inset=False
    )
    scale = 330 / 6.6
    for i, (phase, sub, sec, val, status, color, hi) in enumerate(BREAKER):
        y = 296 + i * 100
        if hi:
            d.shape(x0, y, RIGHT - x0, 88, fill=TINT2)
            focus_edge(d, x0, y, 88)
        d.text(x0 + 24, y + 12, 300, 32, P(R(phase, 18, INK, font=SEMI)), inset=False)
        label(d, x0 + 24, y + 48, 300, sub, 15, MUTED)
        bx = x0 + 340
        d.shape(bx, y + 28, max(sec * scale, 6), 32, fill=color)
        vx = bx + max(sec * scale, 6) + 16
        code, _, rest = status.partition(" ")
        d.text(
            vx,
            y + 10,
            400,
            36,
            P(
                R(val, 20, INK, font=MONO_M),
                R("  " + code, 16, ERR if code != "200" else BRAND_T, font=MONO_M),
            ),
            inset=False,
        )
        if rest:
            label(d, vx, y + 50, 400, rest, 15, INK2)


# ============================================================ 7. Saga
SAGA = [
    ("REQUESTED", "account tắt tài khoản, token cũ nhận 409"),
    ("ENERGY_ERASED", "energy xóa dữ liệu của người dùng"),
    ("COPILOT_ERASED", "copilot xóa hội thoại"),
    ("NOTIFICATION_ERASED", "notification xóa tùy chọn và thông báo"),
    ("IDENTITY_DELETED", "account xóa người dùng trong Keycloak"),
    ("DONE", "trả 204 nếu xong trong 8 s"),
]


def s07_saga(d):
    frame(
        d,
        "Yêu cầu 6 · Luồng nhiều bước",
        "Saga xóa tài khoản",
        "account/services/account.py, bảng tb_deletion_saga. Số đo Keycloak treo: 02/12 và 03/12/2026.",
        notes=(
            "Người nói: Hà.\n"
            "- Dữ liệu một người nằm ở bốn nơi: energy, copilot, notification, Keycloak. Không có giao dịch nào trải qua "
            "cả bốn, nên account điều phối bằng saga lưu trạng thái trong tb_deletion_saga.\n"
            "- Cùng giao dịch tạo saga, account tắt tài khoản; ext_authz từ chối token cũ với 409 account_deleting. "
            "Chỉ mục duy nhất chặn hai yêu cầu xóa song song.\n"
            "- Mỗi bước gọi route xóa nội bộ kèm Idempotency-Key <saga_id>:<service>, gọi lại không xóa thêm.\n"
            "- Hoàn tác: energy từ chối thì saga sang COMPENSATED, bật lại tài khoản, trả 503.\n"
            "- Trạng thái chờ: lỗi mạng, timeout, 5xx thì giữ trạng thái; sau 8 s trả 202 kèm saga_id; "
            "vòng quét 60 s làm tiếp saga đứng yên quá 120 s.\n"
            "- Luồng thứ hai cùng kiểu: tạo khách demo ghi PROVISIONING trước khi gọi Keycloak, lỗi thì xóa ngược, "
            "không xóa được thì ORPHAN để vòng quét dọn."
        ),
    )
    d.text(
        M,
        248,
        900,
        24,
        P(mono("DELETE /api/v1/users/me · trạng thái lưu trong tb_deletion_saga", 11, BRAND_T)),
        inset=False,
    )
    for i, (state, act) in enumerate(SAGA):
        y = 288 + i * 104
        kind = "focal" if i == 0 else "store" if i == 5 else "service"
        fill, line, ink, _ = NODE[kind]
        d.shape(M, y, 400, 72, fill=fill, line=line, geom="roundRect", adj=radius(400, 72))
        d.text(
            M, y, 400, 72, P(R(state, 17, ink, font=MONO_M), align="ctr"), inset=False, anchor="ctr"
        )
        d.text(M + 440, y, 520, 72, P(R(act, 18, INK2)), inset=False, anchor="ctr")
        if i:
            edge(d, [(M + 200, y - 32), (M + 200, y)], color=INK)
    x, w = 1088, RIGHT - 1088
    card(d, x, 288, w, 200, fill=ERR_T, line=None)
    d.text(x + 32, 312, w - 64, 24, P(mono("Hoàn tác", 11, ERR)), inset=False)
    label(d, x + 32, 348, w - 64, "REQUESTED  →  COMPENSATED", 16, INK, font=MONO_M)
    d.text(
        x + 32,
        396,
        w - 64,
        80,
        P(R("energy từ chối thì account bật lại tài khoản và trả 503.", 18, INK2), line=26),
        inset=False,
    )
    note_card(
        d,
        x,
        512,
        w,
        200,
        "Chờ và làm tiếp",
        "Lỗi mạng, timeout hoặc 5xx thì giữ trạng thái, trả 202 kèm saga_id. Vòng quét mỗi 60 s làm tiếp.",
    )
    card(d, x, 736, w, 200, fill=TINT2, line=None)
    focus_edge(d, x, 736, 200)
    d.text(
        x + 32,
        760,
        w - 64,
        24,
        P(mono("Keycloak treo khi xóa tài khoản", 11, BRAND_T)),
        inset=False,
    )
    half = (w - 96) / 2
    for j, (head, val, body) in enumerate(
        [
            ("Một API", "503 · 10 s", "dữ liệu xóa dở, phải gọi lại"),
            ("Saga", "202 · 8 s", "tự xong khoảng 2 phút sau"),
        ]
    ):
        cx = x + 32 + j * (half + 32)
        label(d, cx, 800, half, head, 13, MUTED)
        d.text(
            cx, 832, half, 40, P(R(val, 24, ERR if j == 0 else BRAND_T, font=MONO_M)), inset=False
        )
        d.text(cx, 880, half, 40, P(R(body, 16, INK2)), inset=False)


# ============================================================ 8. Sự kiện
def s08_events(d):
    frame(
        d,
        "Điểm cộng · RabbitMQ, DLQ",
        "Sự kiện qua RabbitMQ",
        "Đo 18/12/2026 bằng fault_m7.sh và demo_dlq.py. 10 quorum queue, mỗi queue có <queue>.dlq qua wattprint.dlx.",
        notes=(
            "Người nói: Giang.\n"
            "- Dùng sự kiện khi bên phát chỉ báo một việc đã xảy ra: cảnh báo mới, thành viên rời nhà, khách hết hạn.\n"
            "- Outbox: emit() ghi sự kiện vào tb_outbox trong cùng giao dịch với thay đổi nghiệp vụ; vòng nền đẩy lên "
            "RabbitMQ với publisher confirm. RabbitMQ dừng thì dòng ở lại bảng. Có ở account, energy, copilot.\n"
            "- Inbox: outbox cho at-least-once nên bên nhận có thể nhận trùng; consumer ghi event_id vào "
            "tb_processed_message cùng giao dịch xử lý, đã có thì bỏ qua. Có ở energy, copilot, notification.\n"
            "- DLQ: quorum queue, x-delivery-limit 5. Tin lỗi được giao 6 lần rồi sang <queue>.dlq, "
            "tin sau không bị chặn. replay_dlq.py phát lại.\n"
            "- Kết quả đo ở khung bên phải: không mất, không trùng."
        ),
    )
    y = 264
    nodes = [
        (M, 320, "energy", "bên phát · outbox", "service", "fastapi"),
        (560, 320, "wattprint.events", "exchange topic", "store", "rabbitmq"),
        (1024, 360, "notification.alerts", "quorum · prefetch 1", "store", "rabbitmq"),
        (1528, 296, "notification", "bên nhận · inbox", "focal", "fastapi"),
    ]
    for x, w, n, s, k, logo in nodes:
        node(d, x, y, w, 112, n, s, k, 18, logo=logo)
    for (x1, w1, *_), (x2, *_), num in zip(nodes, nodes[1:], (1, 2, 3)):
        edge(d, [(x1 + w1, y + 56), (x2, y + 56)], color=INK)
        disc(d, (x1 + w1 + x2) / 2, y + 56, num, PAPER, INK, 20)
    qx = 1024 + 180
    node(d, 1024, 472, 360, 80, "notification.alerts.dlq", "hàng đợi lỗi", "store", 17)
    edge(d, [(qx, y + 112), (qx, 472)], color=ERR, dash="dash")
    label(d, qx + 16, 408, 240, "sau 6 lần giao", 13, ERR)
    steps = [
        ("Outbox", "Ghi vào tb_outbox cùng giao dịch mở cảnh báo, đẩy lên với publisher confirm."),
        (
            "Định tuyến",
            "Routing key energy.alert.opened đưa tin tới queue của notification và copilot.",
        ),
        ("Inbox", "Ghi event_id vào tb_processed_message cùng giao dịch, gặp lại thì bỏ qua."),
    ]
    for i, (h, b) in enumerate(steps):
        yy = 608 + i * 112
        disc(d, M + 20, yy + 20, i + 1, PAPER, INK, 20)
        d.text(M + 64, yy + 6, 800, 28, P(mono(h, 11, BRAND_T)), inset=False)
        d.text(M + 64, yy + 36, 920, 64, P(R(b, 17, INK2), line=24), inset=False)
    x, w = 1088, RIGHT - 1088
    card(d, x, 616, w, 320, fill=TINT2, line=None)
    focus_edge(d, x, 616, 320)
    d.text(x + 32, 640, w - 64, 24, P(mono("Kết quả đo", 11, BRAND_T)), inset=False)
    res = [
        ("Tắt RabbitMQ", "Sự kiện chờ trong outbox. Bật lại, notification nhận đúng 1 lần."),
        ("Tắt notification", "Queue giữ 1 tin. Bật lại, đúng 1 dòng, không trùng."),
        ("Tin luôn lỗi", "Giao 6 lần rồi vào .dlq, các tin sau vẫn chạy."),
    ]
    for i, (h, b) in enumerate(res):
        yy = 680 + i * 84
        d.text(x + 32, yy, 240, 64, P(R(h, 17, INK, font=SEMI), line=24), inset=False)
        d.text(x + 272, yy, w - 304, 64, P(R(b, 17, INK2), line=24), inset=False)


# ============================================================ 9. Thử nghiệm lỗi
FAULTS = ["Tắt account", "Tắt db energy", "Tắt energy", "Tắt copilot-db", "Tắt text2sql"]
ROUTES = [  # route, public, results per fault
    (
        "GET /health",
        "công khai · energy",
        ["200 · 9 ms", "504 · 2,0 s", "503 · 5 ms", "200 · 9 ms", "200 · 10 ms"],
    ),
    (
        "GET /homes/provinces",
        "công khai · energy",
        ["200 · 11 ms", "504 · 5,0 s", "503 · 5 ms", "200 · 10 ms", "200 · 11 ms"],
    ),
    (
        "GET /energy/overview",
        "energy",
        ["503 · 5 ms", "503 · 3,9 s", "503 · 19 ms", "200 · 51 ms", "200 · 59 ms"],
    ),
    (
        "GET /users/me",
        "account",
        ["503 · 5 ms", "200 · 21 ms", "200 · 22 ms", "200 · 21 ms", "200 · 22 ms"],
    ),
    (
        "GET /notifications",
        "notification",
        ["503 · 5 ms", "200 · 23 ms", "200 · 23 ms", "200 · 22 ms", "200 · 22 ms"],
    ),
    (
        "GET /copilot/conversations",
        "copilot",
        ["503 · 5 ms", "200 · 422 ms", "200 · 276 ms", "503 · 3,9 s", "200 · 32 ms"],
    ),
]
TONE = {"200": (TINT, BRAND_D), "503": (ERR_T, ERR), "504": (WARN_T, WARN)}


def s09_faults(d):
    frame(
        d,
        "Yêu cầu 8 · Thử nghiệm lỗi",
        "Thử nghiệm lỗi khi tắt từng thành phần",
        "fault_m7.sh, 18/12/2026: mỗi ô 10 lần gọi qua Envoy, mã và trung vị. Ô provinces khi tắt db: 6×504, 4×503.",
        notes=(
            "Người nói: Trang (chạy live trong demo).\n"
            "- Cách đo: dừng một container, gọi sáu route qua Envoy, mỗi route 10 lần, rồi bật lại và gọi tiếp.\n"
            "- Đọc theo cột: tắt account thì mọi route cần đăng nhập 503 trong 5 ms vì ext_authz fail-closed, "
            "route công khai vẫn 200. Tắt db của energy thì chỉ route energy lỗi; route 2 s và 5 s hết giờ trước nên "
            "Envoy trả 504 gateway_timeout. Tắt copilot-db chỉ copilot 503. Tắt text2sql không route nào qua Envoy lỗi.\n"
            "- Trước và sau: bản một API ngày 02/12, tắt TimescaleDB làm mọi route 500 văn bản thuần sau 3,9 s và các "
            "tiến trình nền thoát. Bản năm service khoanh lỗi trong service gây ra nó, có code rõ.\n"
            "- Lúc đo, 504 còn là văn bản thuần của Envoy; code gateway_timeout thêm và kiểm lại cùng ngày (báo cáo mục 5.2).\n"
            "- Sau khi bật lại, cả sáu route trả 200."
        ),
    )
    x0, first = M, 400
    cw = (RIGHT - M - first) / 5
    for j, f in enumerate(FAULTS):
        d.text(x0 + first + j * cw, 248, cw, 28, P(mono(f, 11), align="ctr"), inset=False)
    d.shape(x0, 284, RIGHT - M, 2, fill=INK)
    for i, (route, owner, cells) in enumerate(ROUTES):
        top = 292 + i * 68
        d.text(x0, top, first - 16, 36, P(R(route, 16, INK, font=MONO_M)), inset=False)
        label(d, x0, top + 32, first - 16, owner, 15, MUTED)
        for j, c in enumerate(cells):
            fill, ink = TONE[c[:3]]
            cx = x0 + first + j * cw
            d.shape(
                cx + 4, top + 2, cw - 8, 60, fill=fill, geom="roundRect", adj=radius(cw - 8, 60, 6)
            )
            d.text(
                cx + 4,
                top + 2,
                cw - 8,
                60,
                P(R(c[:3], 18, ink, font=MONO_M), R(c[3:], 15, INK2, font=MONO), align="ctr"),
                inset=False,
                anchor="ctr",
            )
    cw2 = (RIGHT - M - 96) / 2
    note_card(
        d,
        M,
        728,
        cw2,
        208,
        "Bản một API · tắt TimescaleDB · 02/12",
        "Mọi route, kể cả /users/me, trả 500 văn bản thuần sau 3,9 s. replay, insight, nilm thoát.",
    )
    d.text(M + cw2, 800, 96, 60, P(R("→", 32, MUTED), align="ctr"), inset=False)
    note_card(
        d,
        M + cw2 + 96,
        728,
        cw2,
        208,
        "Năm service · tắt db của energy · 18/12",
        "Chỉ route của energy trả 503 hoặc 504 có code. account, notification, copilot vẫn 200.",
        focus=True,
    )


# ============================================================ 10. Triển khai và kiểm thử
def s10_deploy(d):
    frame(
        d,
        "Yêu cầu 7, 8 · Điểm cộng CI",
        "Triển khai và kiểm thử",
        "Newman chạy bốn collection ngày 18/12/2026. CI: GitHub Actions run 50215371867.",
        notes=(
            "Người nói: Trang, rồi Giang mở demo.\n"
            "- Năm Dockerfile cùng khuôn: python:3.14-slim, uv sync --locked, chạy bằng user không root, "
            "alembic upgrade head rồi mới bật uvicorn.\n"
            "- docker compose up -d --wait dựng 22 container, không cần .env; --wait chờ service khỏe, container khởi tạo chạy xong. "
            "Production thêm docker-compose.prod.yml, bắt buộc khai bí mật.\n"
            "- Postman: bốn collection, mỗi bộ tự tạo khách demo và đăng xuất ở cuối; 35 yêu cầu kiểm mã 4xx.\n"
            "- CI ba job: lint (ruff, check_boundaries, check_ownership), test (pytest bốn service với TimescaleDB, "
            "RabbitMQ), text2sql (PostgreSQL 18, Qdrant).\n"
            "- Demo: dashboard production và Android, rồi tắt một service bằng fault_m7.sh, breaker bằng "
            "fault_breaker.sh, DLQ bằng demo_dlq.py."
        ),
    )
    stats = [
        ("22", "chạy bằng một lệnh, không cần .env", "container"),
        ("64", "Postman: 96 kiểm tra, 0 lỗi", "yêu cầu"),
        ("2036", "CI: 1 638 của bốn service, 398 của text2sql", "test"),
    ]
    for i, (v, lab, unit) in enumerate(stats):
        stat(d, M + i * 592, 216, 520, v, lab, unit, size=64)
    d.shape(M, 488, RIGHT - M, 1, fill=RULE)
    term(
        d,
        M,
        528,
        1040,
        [
            "$ docker compose up -d --wait",
            "# 5 service, Envoy, Keycloak, RabbitMQ và các database",
            "$ bash scripts/smoke_up.sh",
            "# health từng service, khách demo đăng nhập, overview 200",
            "$ bash docs/course/soa/api/fault_m7.sh account",
            "# tắt một container, đo 10 lần mỗi route, bật lại",
        ],
        size=16,
        title="Chạy và kiểm trên một máy",
    )
    rail(
        d,
        1232,
        512,
        592,
        [
            ("CI · lint", "ruff, check_boundaries.py, check_ownership.py ở mỗi lần đẩy mã."),
            ("CI · test", "pytest của bốn service trên TimescaleDB và RabbitMQ."),
            ("CI · text2sql", "pytest của text2sql trên PostgreSQL 18 và Qdrant."),
        ],
    )


def build():
    d = Deck()
    for s in (
        s01_cover,
        s02_business,
        s03_services,
        s04_api,
        s05_gateway,
        s06_reliability,
        s07_saga,
        s08_events,
        s09_faults,
        s10_deploy,
    ):
        s(d)
    assert len(d.prs.slides) <= 10, "the brief caps the deck at 10 slides"
    d.save(OUT)
    print(OUT, len(d.prs.slides), "slides")


if __name__ == "__main__":
    build()
