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
    badge(s, 1450, 230, kind)
    y = 296
    for big, label in stats:
        y += stat(s, 1450, y, 384, big, label, PALE if kind == RUN else "FEF6EA") + 16
    if note:
        text(s, 1450, y + 4, 384, 140, note, 22, MUTED, lh=1.25)
    return s


# 1. Mở đầu
s = prs.slides.add_slide(BLANK)
rect(s, 1150, 0, 770, 1080, PALE)
text(s, 86, 64, 1000, 35, "BÀI TẬP LỚN · KIẾN TRÚC HƯỚNG DỊCH VỤ (SOA)", 24, GREEN, SEMI)
img(s, "logo-ptit.png", 1748, 40, 100, 64)
text(s, 80, 254, 1050, 175, "WattPrint", 162, INK, SEMI, lh=1.0)
text(s, 86, 460, 985, 112, "Hệ thống đang chạy và đề xuất kiến trúc SOA", 43, INK, REG)
rect(s, 86, 615, 124, 6, GREEN)
text(s, 86, 681, 935, 230, [
    "[Điền: nhóm, lớp]",
    "[Điền: giảng viên]",
    "[Điền: họ tên, MSSV] × 3 thành viên",
], 28, INK, REG, lh=1.28, after=12)
text(s, 86, 1000, 800, 36, "Đối chiếu mã nguồn và số đo ngày 02/12/2026", 22, MUTED)
text(s, 1230, 249, 560, 50, "Mỗi slide ghi rõ hai lớp", 37, INK, SEMI)
badge(s, 1230, 347, RUN, 220)
text(s, 1230, 412, 578, 120, "Backend FastAPI, ba worker và agent Text2SQL. Đã chạy và đã đo.", 28, INK, REG, lh=1.25)
badge(s, 1230, 600, PROP, 190)
text(s, 1230, 665, 578, 150, "Ba service, Envoy, RabbitMQ và saga. Thiết kế ở chương 8, chưa có dòng mã.", 28, INK, REG, lh=1.25)

# 2. M1
s = base(2, "Bài toán, người dùng và quy tắc nghiệp vụ", "Gia đình xem điện năng theo thời gian thực, theo thiết bị, quy ra tiền theo bậc thang EVN.")
badge(s, 86, 250, RUN)
for i, (name, detail) in enumerate([
    ("Chủ nhà", "Sửa nhà, mời thành viên, xóa lịch sử."),
    ("Thành viên", "Mức đầy đủ hoặc daily, người xem chỉ đọc."),
    ("Khách demo", "Xem nhà mẫu 24 giờ, không vào nhà thật."),
]):
    y = 318 + i * 150
    rect(s, 86, y, 560, 130, PALE, HAIR, r=16)
    text(s, 112, y + 16, 510, 44, name, 32, INK, SEMI)
    text(s, 112, y + 62, 510, 62, detail, 24, MUTED, lh=1.2)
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
text(s, 690, 258, 700, 40, "9 quy tắc, mỗi quy tắc một mã lỗi", 30, INK, SEMI)
for i, (rule, code) in enumerate(rules):
    y = 316 + i * 57
    rect(s, 690, y, 1144, 49, PALE if i % 2 == 0 else WHITE, HAIR, r=10)
    text(s, 712, y + 8, 720, 34, rule, 24, INK, REG, anchor="m")
    text(s, 1440, y + 8, 380, 34, code, 22, GREEN, MONO, anchor="m")
summary(s, "Mã lỗi nằm trong code. Quy tắc cuối chỉ bật khi CONSENT_ENFORCED=true, mặc định tắt.")

# 3. M2 + M7 đang chạy
fig_slide(3, "Đang chạy: một backend, ba worker, một agent",
          "Phân rã service và container. Chỉ Text2SQL tách hẳn mã và dữ liệu.", "slide-current.png", RUN, [
              ("8 service", "trong compose: db, keycloak-db, keycloak, mailpit, api, replay, insight, nilm.", ),
              ("1 Dockerfile", "dùng chung cho api và ba worker. Agent có compose riêng."),
              ("2 lệnh up", "để chạy cả hệ thống. M2, M7: một phần."),
          ])

# 4. M2 đề xuất
fig_slide(4, "Đề xuất: ba service sau một điểm vào",
          "account, energy, copilot. Mỗi service một ảnh Docker, một role, một schema.", "slide-target.png", PROP, [
              ("3 service", "account: danh tính, quyền riêng tư. energy: số đo, bốn tiến trình. copilot: Wappi."),
              ("1 instance", "TimescaleDB, ba schema, ba role. Mười khóa ngoại chéo bị bỏ."),
          ], "Chương 8, bước 10 và 11. Chưa có dòng mã, compose hay cấu hình nào.")

# 5. M3
s = base(5, "REST và OpenAPI", "FastAPI xuất OpenAPI. Hợp đồng hiện chỉ khai 200, 201, 204 và 422.")
badge(s, 86, 250, RUN)
rect(s, 86, 316, 1000, 500, PALE, HAIR, r=18)
text(s, 112, 336, 950, 44, "Đếm từ /openapi.json đang chạy", 30, INK, SEMI)
for i, (big, label) in enumerate([("57", "route ở API\n(48 đường dẫn)"), ("97", "route ở agent\n(71 đường dẫn)"), ("2", "tệp OpenAPI\nđã xuất")]):
    x = 112 + i * 316
    text(s, x, 392, 290, 90, big, 76, GREEN, SEMI, lh=1.0)
    text(s, x, 486, 290, 70, label.split("\n"), 24, MUTED, lh=1.2)
text(s, 112, 590, 950, 40, "4xx theo quy tắc đã chạy qua Postman", 27, INK, SEMI)
for i, (method, route, code) in enumerate([
    ("PATCH", "/homes/current", "403 home_read_only"),
    ("POST", "/homes/invites/accept", "403 guest_cannot_join"),
    ("DELETE", "/homes/current/history", "403 demo_forbidden"),
]):
    y = 640 + i * 54
    chip(s, 112, y, 130, 42, method, SAGE, INK, 20, MONO, None, 8)
    text(s, 262, y + 4, 420, 36, route, 22, INK, MONO, anchor="m")
    text(s, 700, y + 4, 370, 36, code, 22, GREEN, MONO, anchor="m")
badge(s, 1126, 250, PROP)
panel(s, 1126, 316, 708, 500, "Mỗi service một tệp OpenAPI", [
    "openapi-account.json, -energy.json, -copilot.json.",
    "Route ném AppError khai thêm responses 4xx với ErrorBody.",
    "Đóng khoảng cách của yêu cầu M3. Bước 12, cỡ S.",
], "FEF6EA", 27)
rect(s, 1152, 640, 656, 150, WHITE, HAIR, r=12)
text(s, 1174, 654, 612, 28, "Thân lỗi hiện tại", 20, MUTED, SEMI)
text(s, 1174, 690, 612, 90, ['{"detail": "...",', ' "code": "home_read_only"}'], 24, INK, MONO, lh=1.3)
summary(s, "M3: một phần. Có 4xx nghiệp vụ thật, nhưng OpenAPI chưa khai chúng.")

# 6. M4 + B2
fig_slide(6, "Gateway: chưa có, đề xuất Envoy",
          "Điểm vào duy nhất, kiểm JWT ở gateway, không chứa luật nghiệp vụ.", "slide-gateway.png", PROP, [
              ("12 route", "theo tiền tố /api/v1. /internal/ trả 404 ở Envoy."),
              ("ext_authz", "hỏi account lấy quyền theo nhà, gắn X-Home-*. Tiêu đề client tự gửi bị thay."),
          ], "Đang chạy: không có gateway. Dashboard gọi thẳng FastAPI, JWT kiểm ở FastAPI. M4 và B2: chưa. Đề xuất: bước 3 và 4.")

# 7. M5 + B1 + B3
s = base(7, "Giao tiếp tin cậy", "Timeout, thử lại, phân biệt 4xx với 503 và 504, kiểm sức khỏe.")
badge(s, 86, 250, RUN)
rect(s, 86, 316, 900, 500, PALE, HAIR, r=18)
rows = [
    ("LLM (OpenRouter)", "20 s"),
    ("Text2SQL, đo được", "120,016 s"),
    ("Keycloak JWKS", "5 s"),
    ("Keycloak, xóa tài khoản", "10 s"),
    ("Thời tiết", "5 s"),
]
text(s, 112, 332, 600, 38, "Timeout ở mọi lời gọi ra ngoài", 28, INK, SEMI)
for i, (k, v) in enumerate(rows):
    y = 384 + i * 50
    text(s, 112, y, 560, 40, k, 25, INK, REG, anchor="m")
    text(s, 690, y, 270, 40, v, 25, GREEN, MONO, "r", "m")
text(s, 112, 650, 850, 160, [
    "Không có vòng thử lại. Có 503, không bao giờ 504.",
    "Chỉ API có /api/v1/health. Mất database trả 500.",
    "Provider LLM lỗi cứng nghỉ 60 s (một phần breaker).",
], 23, MUTED, lh=1.22, after=6)
badge(s, 1026, 250, PROP)
panel(s, 1026, 316, 808, 500, "Một mô-đun HTTP chung và RabbitMQ", [
    "GET thử lại 2 lần. POST không, trừ khi có Idempotency-Key.",
    "Lỗi kết nối 503 kèm Retry-After. Quá thời gian 504.",
    "Breaker: 5 lỗi liên tiếp, mở 30 s. Bulkhead bằng semaphore.",
    "RabbitMQ: outbox, consumer idempotent theo event_id, DLQ sau 5 lần giao.",
], "FEF6EA", 28)
summary(s, "M5 một phần. B1 chưa, B3 một phần. Đề xuất ở bước 5 và 6, chưa làm.")

# 8. M6
fig_slide(8, "Luồng nhiều bước: xóa tài khoản",
          "Đi qua api, dữ liệu năng lượng, hội thoại và Keycloak. Có trạng thái chờ và hoàn tác.", "slide-saga.png", PROP, [
              ("4 trạng thái", "REQUESTED, ENERGY_ERASED, IDENTITY_DELETING, DONE. Chỉ hoàn tác từ REQUESTED."),
              ("202 hoặc 204", "DELETE chờ saga 8 s. Chưa xong thì trả 202 kèm saga_id."),
          ], "Đang chạy: xóa dữ liệu trước, Keycloak sau. Keycloak lỗi thì 503 và gọi lại được (K4: 503 sau 10,019 s, gọi lại 204). Tạo khách demo lỗi thì xóa tài khoản vừa tạo.")

# 9. M8
s = base(9, "Kiểm thử và thử lỗi, số trước và sau", "Đo ngày 02/12/2026 trên stack đang chạy. Số thô ở api/fault-results.md.")
badge(s, 1640, 112, RUN)
for i, (big, label) in enumerate([
    ("14/14", "request Postman đạt"),
    ("28", "assertion, 0 thất bại"),
    ("1073", "ca pytest được thu thập"),
    ("6", "phép thử lỗi K1 đến K6"),
]):
    x = 86 + i * 440
    text(s, x, 236, 200, 70, big, 56, GREEN, SEMI, lh=1.0)
    text(s, x + 205, 246, 215, 60, label, 22, INK, REG, lh=1.15)
cols = [(86, 340, "Phép thử"), (426, 430, "Trước"), (856, 560, "Trong lỗi"), (1416, 418, "Sau hồi phục")]
y0 = 330
rect(s, 86, y0, 1748, 46, SAGE, None, r=10)
for x, w, h in cols:
    text(s, x + 16, y0 + 5, w - 24, 36, h, 22, INK, SEMI, anchor="m")
data = [
    ("K1 Agent dừng", "chat 200 · 7,10 s", "chat 200 · 10,29 s, công cụ báo lỗi", "chat 200 · 8,06 s"),
    ("K2 Agent treo", "chat 200 · 7,10 s", "công cụ cắt ở 120,016 s, chat 200", "agent 200 ngay sau unpause"),
    ("K3 Keycloak dừng", "tạo khách 200 · 0,149 s", "tạo khách 503 · 3,880 s", "tạo khách 200 · 0,167 s"),
    ("K4 Keycloak treo", "xóa 204 · 0,165 s", "xóa 503 · 10,019 s", "gọi lại 204 · 0,073 s"),
    ("K5 LLM từ chối", "chat 200 · 12,07 s", "200 · 0,13 s, sự kiện error", "sau 65 s: vẫn error"),
    ("K6 Database dừng 50 s", "health 200 · 0,005 s", "health 500 · 3,93 s", "health 200 · 0,005 s"),
]
for r, row in enumerate(data):
    y = y0 + 54 + r * 72
    rect(s, 86, y, 1748, 64, PALE if r % 2 == 0 else WHITE, HAIR, r=10)
    for c, ((x, w, _), val) in enumerate(zip(cols, row)):
        text(s, x + 16, y + 6, w - 24, 52, val, 22, INK if c == 0 else MUTED, SEMI if c == 0 else REG, anchor="m", lh=1.1)
badge(s, 86, 826, PROP, 160)
text(s, 270, 832, 1400, 40, "Số đo sau Envoy và saga: chưa đo.", 24, MUTED)
text(s, 86, 884, 1748, 80, [
    "K5 không có lượt nào trả 503. K6 đã sửa thành 503 database_unavailable trong code, chưa đo lại. Postman: 6 thành công, 1 lỗi xác thực, 5 lỗi nghiệp vụ, 2 lỗi đầu vào.",
], 23, MUTED, lh=1.25)

# 10. Điểm cộng và tổng hợp
s = base(10, "Đối chiếu yêu cầu và điểm cộng", "Cột trạng thái là hệ thống đang chạy. Cột bước là đề xuất ở chương 8, chưa làm.")
STAT = {"Có": (SAGE, INK), "Một phần": (AMBER_BG, INK), "Chưa": ("F4D9D2", INK)}


def row(x, y, w, code, name, status, step):
    rect(s, x, y, w, 56, PALE, HAIR, r=10)
    text(s, x + 14, y + 6, 70, 44, code, 24, GREEN, MONO, anchor="m")
    text(s, x + 90, y + 6, w - 90 - 250 - 130, 44, name, 23, INK, REG, anchor="m")
    chip(s, x + w - 250 - 130, y + 8, 120, 40, status, STAT[status][0], INK, 20, SEMI, None, 8)
    text(s, x + w - 250, y + 6, 240, 44, step, 21, MUTED, REG, anchor="m")


M = [
    ("M1", "Nghiệp vụ, 9 quy tắc", "Có", ""),
    ("M2", "Từ 3 service, dữ liệu riêng", "Một phần", "bước 10, 11"),
    ("M3", "REST, OpenAPI, 4xx", "Một phần", "bước 12"),
    ("M4", "API Gateway", "Chưa", "bước 3, 4"),
    ("M5", "Timeout, thử lại, /health", "Một phần", "bước 5"),
    ("M6", "Luồng nhiều bước", "Có", "bước 7 (saga)"),
    ("M7", "Docker, một lệnh", "Một phần", "bước 11"),
    ("M8", "Postman, thử lỗi", "Có", ""),
]
B = [
    ("B1", "RabbitMQ, DLQ", "Chưa", "bước 6"),
    ("B2", "JWT ở gateway", "Chưa", "bước 3, 4"),
    ("B3", "Breaker, bulkhead", "Một phần", "bước 5"),
    ("B4", "CI chạy test", "Một phần", "bước 13"),
]
text(s, 86, 238, 400, 36, "Bắt buộc", 28, INK, SEMI)
for i, r_ in enumerate(M):
    row(86, 282 + i * 64, 1000, *r_)
text(s, 1126, 238, 400, 36, "Điểm cộng (tối đa +1,0)", 28, INK, SEMI)
for i, r_ in enumerate(B):
    row(1126, 282 + i * 64, 708, *r_)
panel(s, 1126, 548, 708, 262, "Chưa kiểm được", [
    "Dashboard xử lý 202 thế nào.",
    "p99 thật để chọn timeout ở Envoy.",
    "Hai phép thử DLQ và idempotent.",
], "FEF6EA", 24)
summary(s, "Đang chạy: 3 Có, 6 Một phần, 3 Chưa. Phần đề xuất chưa triển khai nên không được tính.")

prs.core_properties.title = "WattPrint: hệ thống đang chạy và đề xuất kiến trúc SOA"
prs.core_properties.author = "Nhóm WattPrint"
prs.save(sys.argv[1])
