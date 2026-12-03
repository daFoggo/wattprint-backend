"""Dựng slide SOA WattPrint (10 trang, 1920x1080 px = 20x11.25 in). Chạy: python build_slides.py out.pptx"""
import sys, os
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda n: os.path.join(HERE, "assets", n) if os.path.exists(os.path.join(HERE, "assets", n)) else os.path.join(HERE, "figures", n)
INK, GREEN, SAGE, PALE, MUTED, HAIR, LIME = "16392C", "278453", "DFECDD", "F1F7EF", "526B5E", "CBDACE", "C9EB88"
AMBER_BG, TEAL_BG, TEAL, WHITE = "FDEBD6", "D6F5EC", "0F7B73", "FFFFFF"
REG, SEMI, BOLD, MONO = "Geist", "Geist SemiBold", "Geist", "Geist Mono"
SLIDE_W, SLIDE_H = 1920, 1080

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(SLIDE_W * 9525), Emu(SLIDE_H * 9525)
BLANK = prs.slide_layouts[6]
px = lambda v: Emu(int(round(v * 9525)))
rgb = lambda h: RGBColor.from_string(h)


def rect(s, x, y, w, h, fill=None, line=None, r=0, lw=2, dash=False, shape=None):
    shp = s.shapes.add_shape(shape or (MSO_SHAPE.ROUNDED_RECTANGLE if r else MSO_SHAPE.RECTANGLE), px(x), px(y), px(w), px(h))
    if r and shape is None:
        shp.adjustments[0] = min(0.5, r / min(w, h))
    if fill: shp.fill.solid(); shp.fill.fore_color.rgb = rgb(fill)
    else: shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line); shp.line.width = Pt(lw * .75)
        if dash: shp.line.dash_style = 4
    else: shp.line.fill.background()
    shp.shadow.inherit = False
    shp.text_frame.text = ""
    return shp


def text(s, x, y, w, h, paras, size=26, color=INK, font=REG, align="l", anchor="t", lh=1.2, after=0):
    """paras: str | list of paragraphs; paragraph = str | list of runs; run = str | (str, {size,color,font})"""
    tb = s.shapes.add_textbox(px(x), px(y), px(w), px(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str): paras = [paras]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        para.line_spacing = lh; para.space_after = Pt(after * .75)
        for r in ([p] if isinstance(p, (str, tuple)) else p):
            t, o = (r, {}) if isinstance(r, str) else r
            run = para.add_run(); run.text = t
            f = run.font; f.size = Pt(o.get("size", size) * .75); f.name = o.get("font", font)
            f.color.rgb = rgb(o.get("color", color)); f.bold = False
    return tb


def arrow(s, x1, y1, x2, y2, color=GREEN, dash=False, lw=3, both=False, end=True):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y1), px(x2), px(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(lw * .75)
    ln = c.line._get_or_add_ln()
    if dash: ln.append(etree.SubElement(ln, qn("a:prstDash"), val="dash"))
    for tag in ((["a:tailEnd"] if end else []) + (["a:headEnd"] if both else [])):
        ln.append(etree.SubElement(ln, qn(tag), type="triangle", w="med", len="med"))
    return c


def img(s, name, x, y, w, h):
    iw, ih = Image.open(A(name)).size
    k = min(w / iw, h / ih); w2, h2 = iw * k, ih * k
    s.shapes.add_picture(A(name), px(x + (w - w2) / 2), px(y + (h - h2) / 2), px(w2), px(h2))


TOTAL = 10


def base(n, title, kicker=None):  # kicker = dòng mô tả dưới tiêu đề
    s = prs.slides.add_slide(BLANK)
    text(s, 86, 36, 300, 34, "WattPrint", 28, INK, SEMI)
    text(s, 1100, 42, 560, 30, "Bài tập lớn SOA", 22, MUTED, REG, "r")
    img(s, "logo-ptit.png", 1752, 24, 90, 58)
    text(s, 1834 - 80, 1030, 80, 26, f"{n}/{TOTAL}", 20, MUTED, REG, "r")
    text(s, 86, 98, 1748, 70, title, 56, INK, SEMI, lh=1.1)
    if kicker: text(s, 86, 176, 1748, 40, kicker, 27, MUTED, REG)
    return s


def chip(s, x, y, w, h, label, fill=SAGE, color=INK, size=24, font=SEMI, line=None, r=14):
    rect(s, x, y, w, h, fill, line, r)
    text(s, x, y, w, h, label, size, color, font, "c", "m")


def panel(slide, x, y, width, height, name, detail, fill=PALE, size=29):
    rect(slide, x, y, width, height, fill, HAIR, r=18)
    text(slide, x + 26, y + 23, width - 52, 82, name, 34, INK, SEMI, lh=1.05)
    text(slide, x + 26, y + 108, width - 52, height - 123, detail, size, MUTED, lh=1.27, after=11)


def step(slide, x, width, title, detail):
    panel(slide, x, 319, width, 425, title, detail)


def summary(slide, message):
    rect(slide, 86, 835, 1748, 120, SAGE, None, r=16)
    text(slide, 114, 861, 1680, 66, message, 32, INK, SEMI, lh=1.16)



RUN, PROP = "ĐANG CHẠY", "ĐỀ XUẤT"


def badge(s, x, y, kind, w=None):
    run = kind == RUN
    w = w or (196 if run else 160)
    chip(s, x, y, w, 46, kind, SAGE if run else AMBER_BG, INK, 22, SEMI, None, 10)


def stat(s, x, y, w, big, label, fill=PALE):
    """Ô số liệu cao tự tính theo số dòng (khoảng 27 ký tự mỗi dòng ở cỡ 22). Trả về chiều cao."""
    lines = -(-len(label) // 27)
    h = 20 + 50 + lines * 28 + 16
    rect(s, x, y, w, h, fill, HAIR, r=16)
    text(s, x + 24, y + 16, w - 48, 50, big, 42, GREEN, SEMI, lh=1.0)
    text(s, x + 24, y + 70, w - 48, lines * 28 + 4, label, 22, INK, REG, lh=1.2)
    return h


def fig_slide(n, title, kicker, png, kind, stats, note=None):
    s = base(n, title, kicker)
    img(s, png, 40, 222, 1380, 776)
    if kind: badge(s, 1450, 230, kind)
    y = 296 if kind else 240
    for big, label in stats:
        y += stat(s, 1450, y, 384, big, label, PALE if kind in (RUN, None) else "FEF6EA") + 16
    if note:
        text(s, 1450, y + 4, 384, 140, note, 22, MUTED, lh=1.25)
    return s


# 1. Mở đầu
s = prs.slides.add_slide(BLANK)
rect(s, 1150, 0, 770, 1080, PALE)
text(s, 86, 64, 1000, 35, "BÀI TẬP LỚN · KIẾN TRÚC HƯỚNG DỊCH VỤ (SOA)", 24, GREEN, SEMI)
img(s, "logo-ptit.png", 1748, 40, 100, 64)
text(s, 80, 254, 1050, 175, "WattPrint", 162, INK, SEMI, lh=1.0)
text(s, 86, 460, 985, 112, "Backend năm service sau một gateway Envoy", 43, INK, REG)
rect(s, 86, 615, 124, 6, GREEN)
text(s, 86, 681, 935, 230, [
    "[Điền: nhóm, lớp]",
    "[Điền: giảng viên]",
    "[Điền: họ tên, MSSV] × 3 thành viên",
], 28, INK, REG, lh=1.28, after=12)
text(s, 86, 1000, 1000, 36, "Đối chiếu mã nguồn ngày 04/12/2026, số đo ngày 02/12 và 03/12/2026", 22, MUTED)
text(s, 1230, 249, 560, 50, "Hệ thống đang chạy", 37, INK, SEMI)
text(s, 1230, 330, 578, 200, [
    "account, energy, copilot, notification và text2sql.",
    "Mỗi service có mã, Dockerfile và database riêng.",
], 28, INK, REG, lh=1.25, after=14)
text(s, 1230, 560, 560, 50, "Hai đường liên lạc", 37, INK, SEMI)
text(s, 1230, 641, 578, 240, [
    "HTTP có timeout, thử lại và breaker khi cần câu trả lời ngay.",
    "RabbitMQ với outbox và inbox khi chỉ cần báo một việc đã xảy ra.",
], 28, INK, REG, lh=1.25, after=14)

# 2. M1
s = base(2, "Bài toán, người dùng và quy tắc nghiệp vụ", "Gia đình xem điện năng theo thời gian thực, theo thiết bị, quy ra tiền theo bậc thang EVN.")
for i, (name, detail) in enumerate([
    ("Chủ nhà", "Sửa nhà, mời thành viên, xóa lịch sử."),
    ("Thành viên", "Mức đầy đủ hoặc daily, người xem chỉ đọc."),
    ("Khách demo", "Xem nhà mẫu 24 giờ, không vào nhà thật."),
]):
    y = 270 + i * 160
    rect(s, 86, y, 560, 140, PALE, HAIR, r=16)
    text(s, 112, y + 18, 510, 44, name, 32, INK, SEMI)
    text(s, 112, y + 68, 510, 62, detail, 24, MUTED, lh=1.2)
rules = [
    ("Mỗi người chỉ có một nhà", "409 already_has_home"),
    ("Người xem không ghi vào nhà", "403 home_read_only"),
    ("Mức daily không xem số mịn", "403 detail_restricted"),
    ("Chỉ chủ nhà sửa, mời, xóa lịch sử", "403 home_owner_required"),
    ("Mã mời sống 7 ngày, sai tối đa 10 lần", "404 invite_invalid"),
    ("Chủ nhà còn thành viên thì không xóa tài khoản", "409 home_has_members"),
    ("Khách demo sống 24 giờ, tối đa 500 khách", "503 demo_full"),
    ("Tài khoản thật không xem nhà demo", "409 demo_not_for_members"),
    ("Đồng ý trước khi gửi dữ liệu ra AI", "403 consent_required"),
]
text(s, 690, 238, 700, 40, "9 quy tắc, mỗi quy tắc một mã lỗi", 30, INK, SEMI)
for i, (rule, code) in enumerate(rules):
    y = 296 + i * 57
    rect(s, 690, y, 1144, 49, PALE if i % 2 == 0 else WHITE, HAIR, r=10)
    text(s, 712, y + 8, 720, 34, rule, 24, INK, REG, anchor="m")
    text(s, 1440, y + 8, 380, 34, code, 22, GREEN, MONO, anchor="m")
summary(s, "M1: có. Mã lỗi nằm trong code. Quy tắc cuối chỉ bật khi CONSENT_ENFORCED=true, mặc định tắt.")

# 3. M2
fig_slide(3, "Năm service, mỗi service một database",
          "Envoy là cổng duy nhất. Service gọi nhau bằng HTTP và RabbitMQ, không dùng chung bảng.", "slide-architecture.png", None, [
              ("5 service", "account, energy (4 process), copilot, notification, text2sql ở repo riêng."),
              ("0", "khóa ngoại, câu SQL và import chéo giữa các service (check_ownership.py)."),
          ], "M2: có. Còn dùng chung thư viện wattprint_common. Bản cũ của bảng account, copilot còn trong db của energy (docs/debt.md).")

# 4. M3
s = base(4, "REST và OpenAPI", "FastAPI xuất OpenAPI. Bốn service khai 4xx với thân ErrorBody; text2sql chưa.")
rect(s, 86, 250, 1000, 566, PALE, HAIR, r=18)
text(s, 112, 270, 950, 44, "Route công khai, không kể /health", 30, INK, SEMI)
for i, (big, label) in enumerate([("15", "account"), ("30", "energy"), ("9", "copilot"), ("4", "notification")]):
    x = 112 + i * 240
    text(s, x, 326, 220, 90, big, 76, GREEN, SEMI, lh=1.0)
    text(s, x, 420, 220, 40, label, 24, MUTED)
text(s, 112, 490, 950, 40, "4xx theo quy tắc, đã chạy qua Postman", 27, INK, SEMI)
for i, (method, route, code) in enumerate([
    ("POST", "/homes/invites/accept", "409 already_has_home"),
    ("DELETE", "/users/me", "409 home_has_members"),
    ("POST", "/demo/homes/{key}/guest", "403 demo_forbidden"),
    ("POST", "/copilot/chat", "403 consent_required"),
]):
    y = 540 + i * 56
    chip(s, 112, y, 130, 42, method, SAGE, INK, 20, MONO, None, 8)
    text(s, 262, y + 4, 400, 36, route, 22, INK, MONO, anchor="m")
    text(s, 680, y + 4, 390, 36, code, 22, GREEN, MONO, anchor="m")
panel(s, 1126, 250, 708, 330, "Còn thiếu ở text2sql", [
    "97 route trong openapi-wattprint-agent.json, chỉ khai 200, 201, 204 và 422.",
    "Đóng khoảng cách của M3: khai 4xx ở agent.",
], "FEF6EA", 27)
rect(s, 1126, 600, 708, 216, WHITE, HAIR, r=12)
text(s, 1152, 616, 660, 28, "Thân lỗi của service", 20, MUTED, SEMI)
text(s, 1152, 652, 660, 70, ['{"detail": "...",', ' "code": "home_read_only"}'], 24, INK, MONO, lh=1.3)
text(s, 1152, 740, 660, 60, "Lỗi do Envoy sinh dùng thân {code, message}.", 22, MUTED, lh=1.2)
summary(s, "M3: một phần. Bốn tệp OpenAPI khai 4xx nghiệp vụ; tệp của text2sql chưa.")

# 5. M4 + B2
fig_slide(5, "Gateway Envoy: điểm vào duy nhất",
          "Kiểm JWT, hỏi account về quyền, định tuyến và đặt timeout. Không chứa luật nghiệp vụ.", "slide-gateway.png", None, [
              ("4 bộ lọc", "local_ratelimit, jwt_authn, ext_authz, router."),
              ("404", "cho /api/v1/internal/*. Service chỉ tin tiêu đề danh tính khi có x-gateway-key."),
          ], "M4 và B2: có. Account chết thì mọi route đăng nhập trả 503 (chi phí của ext_authz).")

# 6. M5 + B3
s = base(6, "Giao tiếp tin cậy", "Timeout, thử lại, phân biệt 4xx với 503 và 504, breaker, bulkhead, kiểm sức khỏe.")
rect(s, 86, 250, 900, 566, PALE, HAIR, r=18)
rows = [
    ("Service tới service", "2 s"),
    ("LLM (OpenRouter)", "20 s"),
    ("Text2sql, đo được", "120,016 s"),
    ("Keycloak, khách demo, saga", "10 s"),
    ("SMTP", "20 s"),
]
text(s, 112, 270, 800, 38, "Timeout của từng lời gọi", 28, INK, SEMI)
for i, (k, v) in enumerate(rows):
    y = 322 + i * 50
    text(s, 112, y, 600, 40, k, 25, INK, REG, anchor="m")
    text(s, 700, y, 260, 40, v, 25, GREEN, MONO, "r", "m")
text(s, 112, 590, 850, 220, [
    "Mỗi service có GET /api/v1/health chạy SELECT 1.",
    "Mất database trả 503 database_unavailable kèm Retry-After.",
    "Lỗi LLM hoặc text2sql sau khi luồng mở: 200 kèm sự kiện error.",
], 23, MUTED, lh=1.22, after=8)
panel(s, 1026, 250, 808, 566, "ServiceClient và Envoy", [
    "GET thử lại 2 lần. POST chỉ khi có Idempotency-Key.",
    "Không nối được: 503 <tên>_unavailable kèm Retry-After. Quá giờ: 504 <tên>_timeout. 4xx giữ nguyên.",
    "Breaker: 5 lỗi liên tiếp, mở 30 s. Bulkhead: 32 lời gọi đồng thời mỗi đích.",
    "Envoy: mỗi cluster tối đa 256 yêu cầu đang chạy, 128 chờ.",
], PALE, 28)
summary(s, "M5: có. B3: có (breaker, bulkhead). Lời gọi tới LLM, text2sql, Keycloak không qua ServiceClient.")

# 7. M6 + B1
fig_slide(7, "Luồng nhiều bước: xóa tài khoản",
          "Qua account, energy, copilot, notification và Keycloak. Có trạng thái chờ, bù trừ và chạy tiếp sau lỗi.", "slide-saga.png", None, [
              ("6 trạng thái", "REQUESTED đến DONE, thêm COMPENSATED khi energy từ chối."),
              ("202 hoặc 204", "DELETE chờ saga 8 s; chưa xong thì 202 kèm saga_id."),
          ], "M6: có. B1: có. RabbitMQ dùng outbox, inbox theo event_id, hàng chết sau 5 lần giao. Tắt RabbitMQ: sự kiện nằm ở outbox, bật lại đúng 1 thông báo, không trùng.")

# 8. M7 + B4
s = base(8, "Docker và CI", "Mỗi service một Dockerfile. Một lệnh dựng backend, text2sql chạy bằng compose thứ hai.")
step(s, 86, 560, "Đóng gói", [
    "16 container, tất cả restart unless-stopped.",
    "Chỉ Envoy công bố cổng 11093.",
    "22 điều kiện service_healthy xếp thứ tự khởi động.",
])
step(s, 680, 560, "Chạy", [
    "docker compose up --build -d dựng backend, mỗi service tự chạy Alembic của mình.",
    "Text2sql: compose riêng của repo wattprint-agent, nối mạng wattprint_default.",
])
step(s, 1274, 560, "CI và test", [
    "CI: lint, check_ownership, pytest với TimescaleDB và RabbitMQ.",
    "Lần chạy pytest đầy đủ 03/12: 1270 passed, 7 skipped.",
    "CI trên main lần gần nhất đã kiểm đỏ (3 test contract). Newman ngoài CI.",
])
summary(s, "M7: một phần, vì cần hai lệnh compose. B4: có, hẹp: chưa có log tập trung.")

# 9. M8
s = base(9, "Kiểm thử và thử lỗi, số trước và sau", "Đo ngày 02/12 (K1 đến K6, một API) và 03/12/2026 (năm service). Số thô ở api/fault-results.md.")
for i, (big, label) in enumerate([
    ("60/60", "request Postman đạt, bốn bộ"),
    ("88", "assertion, 0 thất bại"),
    ("1270", "pytest passed, 03/12"),
    ("9", "kịch bản lỗi sau khi tách"),
]):
    x = 86 + i * 440
    text(s, x, 222, 200, 70, big, 56, GREEN, SEMI, lh=1.0)
    text(s, x + 205, 232, 215, 60, label, 22, INK, REG, lh=1.15)
cols = [(86, 330, "Phép thử"), (416, 470, "Trước"), (886, 560, "Trong lỗi"), (1446, 388, "Sau hồi phục")]
y0 = 316
rect(s, 86, y0, 1748, 46, SAGE, None, r=10)
for x, w, h in cols:
    text(s, x + 16, y0 + 5, w - 24, 36, h, 22, INK, SEMI, anchor="m")
data = [
    ("Tắt db của energy", "K6: health 500 · 3,93 s, mọi route", "health 504 · 2,0 s; /users/me 200 · 0,012 s", "mọi route 200"),
    ("Tắt account", "mọi route 200", "route đăng nhập 503 · 0,003 s", "mọi route 200"),
    ("Keycloak treo khi xóa", "K4: 503 sau 10,0 s, dữ liệu đã mất", "202 kèm saga_id sau 8,0 s; token cũ 409", "saga DONE sau khoảng 2 phút"),
    ("Tắt RabbitMQ", "chưa có (bản một API)", "outbox giữ 1 dòng", "1 thông báo, không trùng"),
    ("Text2sql treo", "K2: chat 200 · 7,10 s", "công cụ cắt ở 120,016 s, chat 200", "agent 200 ngay"),
    ("Energy dừng, hỏi text2sql", "200 · 29,0 s, 5 thiết bị", "200 · 34,7 s, 5 thiết bị", "200 · 21,2 s"),
    ("LLM từ chối khóa", "K5: chat 200 · 12,07 s", "200 · 0,13 s, sự kiện error", "sau 65 s vẫn error"),
]
for r, row in enumerate(data):
    y = y0 + 54 + r * 62
    rect(s, 86, y, 1748, 56, PALE if r % 2 == 0 else WHITE, HAIR, r=10)
    for c, ((x, w, _), val) in enumerate(zip(cols, row)):
        text(s, x + 16, y + 4, w - 24, 48, val, 21, INK if c == 0 else MUTED, SEMI if c == 0 else REG, anchor="m", lh=1.1)
text(s, 86, 812, 1748, 150, [
    "Chưa đo: DEAD của hàng gửi (cần hơn một giờ, có test phủ); SSE khi db dừng sau khi tách; nguyên nhân vài 503 của copilot khi energy dừng.",
    "K5: không lượt nào trả 503. Lúc đo K1, K2 text2sql chưa đăng ký kết nối, nên hai phép thử đó chưa có câu trả lời query_data thành công.",
], 22, MUTED, lh=1.25, after=8)

# 10. Tổng hợp
s = base(10, "Đối chiếu yêu cầu và điểm cộng", "Trạng thái theo requirement-map.md, từng ô đã kiểm với mã ngày 04/12/2026.")
STAT = {"Có": (SAGE, INK), "Một phần": (AMBER_BG, INK), "Chưa": ("F4D9D2", INK)}


def row(x, y, w, code, name, status, ref):
    rect(s, x, y, w, 56, PALE, HAIR, r=10)
    text(s, x + 14, y + 6, 70, 44, code, 24, GREEN, MONO, anchor="m")
    text(s, x + 90, y + 6, w - 90 - 150 - 130, 44, name, 23, INK, REG, anchor="m")
    chip(s, x + w - 150 - 130, y + 8, 120, 40, status, STAT[status][0], INK, 20, SEMI, None, 8)
    text(s, x + w - 150, y + 6, 140, 44, ref, 21, MUTED, REG, anchor="m")


M = [
    ("M1", "Nghiệp vụ, 9 quy tắc", "Có", "chương 1"),
    ("M2", "Từ 3 service, dữ liệu riêng", "Có", "chương 2"),
    ("M3", "REST, OpenAPI, 4xx", "Một phần", "chương 3"),
    ("M4", "API Gateway", "Có", "chương 7"),
    ("M5", "Timeout, thử lại, /health", "Có", "chương 4"),
    ("M6", "Luồng nhiều bước", "Có", "chương 8"),
    ("M7", "Docker, một lệnh", "Một phần", "chương 5"),
    ("M8", "Postman, thử lỗi", "Có", "chương 5"),
]
B = [
    ("B1", "RabbitMQ, DLQ", "Có", "chương 8"),
    ("B2", "JWT ở gateway", "Có", "chương 7"),
    ("B3", "Breaker, bulkhead", "Có", "chương 4"),
    ("B4", "CI chạy test", "Có", "hẹp"),
]
text(s, 86, 238, 400, 36, "Bắt buộc", 28, INK, SEMI)
for i, r_ in enumerate(M):
    row(86, 282 + i * 64, 1000, *r_)
text(s, 1126, 238, 400, 36, "Điểm cộng (tối đa +1,0)", 28, INK, SEMI)
for i, r_ in enumerate(B):
    row(1126, 282 + i * 64, 708, *r_)
panel(s, 1126, 548, 708, 262, "Chưa kiểm được", [
    "Web xử lý phản hồi 202 khi xóa tài khoản.",
    "SSE khi db dừng, sau khi tách.",
    "Vì sao copilot có vài 503 khi energy dừng.",
], "FEF6EA", 24)
summary(s, "Bắt buộc: 6 Có, 2 Một phần. Cả 4 điểm cộng có làm; CI còn đỏ ở lần chạy gần nhất đã kiểm.")

prs.core_properties.title = "WattPrint: backend năm service sau một gateway"
prs.core_properties.author = "Nhóm WattPrint"
prs.save(sys.argv[1])
