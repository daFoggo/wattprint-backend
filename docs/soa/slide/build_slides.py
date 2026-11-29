"""Dựng slide SOA WattPrint (9 trang, 1920x1080 px = 20x11.25 in). Chạy: python build_slides.py out.pptx"""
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
A = lambda n: os.path.join(HERE, "assets", n)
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


TOTAL = 9


def base(n, title, kicker=None):  # kicker = dòng mô tả dưới tiêu đề
    s = prs.slides.add_slide(BLANK)
    text(s, 86, 36, 300, 34, "WattPrint", 28, INK, SEMI)
    text(s, 1100, 42, 560, 30, "SOA · Nhóm 6", 22, MUTED, REG, "r")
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


s = prs.slides.add_slide(BLANK)
rect(s, 1150, 0, 770, 1080, PALE)
text(s, 86, 64, 1000, 35, "BÀI TẬP LỚN · PHÁT TRIỂN PHẦN MỀM HƯỚNG DỊCH VỤ", 24, GREEN, SEMI)
img(s, "logo-ptit.png", 1748, 40, 100, 64)
text(s, 80, 254, 1050, 175, "WattPrint", 162, INK, SEMI, lh=1.0)
text(s, 86, 460, 985, 112, "Kiến trúc hiện tại và đối chiếu đề xuất SOA", 43, INK, REG)
rect(s, 86, 615, 124, 6, GREEN)
text(s, 86, 681, 935, 195, [
    "Nhóm 6 · Lớp INT1448-20261-01",
    "Giảng viên Nguyễn Việt Dũng",
    "Nguyễn Trường Giang · Lê Thị Hà · Nguyễn Thị Quỳnh Trang",
], 28, INK, REG, lh=1.28, after=12)
text(s, 86, 1000, 700, 36, "Đối chiếu mã nguồn ngày 30/11/2026", 22, MUTED)
text(s, 1230, 249, 560, 50, "Cấu trúc triển khai", 37, INK, SEMI)
for y, label in [(347, "Một backend nghiệp vụ"), (492, "Các worker xử lý nền"), (637, "Agent Text2SQL độc lập")]:
    chip(s, 1230, y, 578, 100, label, SAGE, size=34)

s = base(2, "Kiến trúc triển khai hiện tại", "API và worker nghiệp vụ dùng chung TimescaleDB. Text2SQL có stack riêng.")
rect(s, 630, 290, 635, 643, PALE, HAIR, r=18)
text(s, 665, 312, 560, 50, "Backend WattPrint", 33, INK, SEMI)
rect(s, 1425, 290, 405, 643, TEAL_BG, HAIR, r=18)
text(s, 1450, 312, 355, 52, "WattPrint Agent", 32, INK, SEMI)
chip(s, 87, 389, 390, 104, "Next.js và Expo", SAGE, size=32)
chip(s, 87, 691, 390, 104, "Keycloak · DB riêng", SAGE, size=31)
chip(s, 675, 389, 545, 104, "FastAPI · /api/v1", WHITE, size=34, line=HAIR)
chip(s, 675, 557, 545, 104, "Replay · NILM · Insight", WHITE, size=32, line=HAIR)
chip(s, 675, 741, 545, 104, "TimescaleDB nghiệp vụ", WHITE, size=32, line=HAIR)
chip(s, 1468, 389, 320, 104, "API Text2SQL", WHITE, size=29, line=HAIR)
chip(s, 1468, 557, 320, 104, "Worker nạp chỉ mục", WHITE, size=26, line=HAIR)
chip(s, 1468, 741, 320, 104, "Postgres · Qdrant", WHITE, size=27, line=HAIR)
arrow(s, 477, 441, 675, 441)
text(s, 480, 402, 190, 28, "HTTP / SSE web", 21, MUTED, REG, "c")
arrow(s, 282, 493, 282, 691)
text(s, 299, 563, 133, 31, "OIDC", 22, MUTED)
arrow(s, 675, 458, 514, 458, end=False)
arrow(s, 514, 458, 514, 723, end=False)
arrow(s, 514, 723, 477, 723)
text(s, 526, 536, 95, 28, "JWKS", 19, MUTED)
arrow(s, 1220, 441, 1468, 441)
text(s, 1260, 399, 167, 29, "HTTP", 22, MUTED, REG, "c")
arrow(s, 675, 481, 653, 481, end=False)
arrow(s, 653, 481, 653, 791, end=False)
arrow(s, 653, 791, 675, 791)
arrow(s, 850, 661, 850, 741)
arrow(s, 1468, 472, 1220, 793, TEAL)
text(s, 1333, 707, 140, 36, "Đọc nguồn", 20, MUTED, REG, "c")
arrow(s, 1628, 661, 1628, 741, TEAL)
arrow(s, 1788, 470, 1811, 470, TEAL, end=False)
arrow(s, 1811, 470, 1811, 775, TEAL, end=False)
arrow(s, 1811, 775, 1788, 775, TEAL)

s = base(3, "Từ số đo tổng đến thống kê thiết bị", "Số đo, ước tính công suất và dữ liệu tổng hợp có nhịp cập nhật khác nhau.")
for x, title, detail in [
    (86, "1. Phát lại", ["CSV nhà demo.", "Replay gọi ingest_readings và ghi số đo tổng."]),
    (676, "2. Tách tải", ["Worker NILM dùng model theo nhà.", "Ghi ước tính và điểm tiếp tục trong cùng giao dịch."]),
    (1266, "3. Đọc và phân tích", ["API đọc tổng hợp theo màn hình.", "Insight chạy hóa đơn, dự báo và cảnh báo theo lịch."]),
]:
    step(s, x, 568, title, detail)
summary(s, "TimescaleDB lưu số đo và ước tính. Ước tính thiết bị có thể cập nhật sau số đo tổng.")

s = base(4, "Wappi hỏi đáp số liệu qua Text2SQL", "Dashboard nhận phản hồi chat qua SSE. Wappi gọi Text2SQL khi câu hỏi cần truy vấn dữ liệu.")
for x, title, detail in [
    (86, "1. Kiểm quyền", ["Dashboard gọi FastAPI.", "Backend kiểm thành viên và tạo phạm vi truy vấn."]),
    (676, "2. Biên dịch", ["Wappi gửi token phạm vi. Xác thực bằng khóa dịch vụ cần TEXT2SQL_SERVICE_KEY giống nhau ở hai phía.", "Agent dùng catalog và Qdrant để lập kế hoạch SQL."]),
    (1266, "3. Đọc có giới hạn", ["Executor nguồn dùng giao dịch chỉ đọc và timeout.", "Kết quả quay về Wappi để giải thích hoặc hiển thị."]),
]:
    step(s, x, 568, title, detail)
summary(s, "WattPrint lưu hội thoại Wappi. PostgreSQL của agent lưu metadata và dữ liệu của ứng dụng agent.")

s = base(5, "Hợp đồng giao tiếp đã có", "FastAPI xuất OpenAPI. Các tuyến dưới đây tồn tại trong mã tại ngày đối chiếu.")
items = [
    ("GET", "/api/v1/energy/overview", "Tổng quan của nhà."),
    ("GET", "/api/v1/energy/devices", "Số liệu theo thiết bị."),
    ("POST", "/api/v1/insights/plans", "Tạo kế hoạch tiết kiệm."),
    ("POST", "/api/v1/copilot/chat", "Chat Wappi qua SSE."),
    ("POST", "/api/v1/text2sql/chat", "API của agent Text2SQL."),
]
for i, (method, route, purpose) in enumerate(items):
    y = 277 + i * 123
    rect(s, 86, y, 1748, 101, PALE, HAIR, r=12)
    chip(s, 112, y + 19, 170, 64, method, SAGE, size=27, font=MONO)
    text(s, 313, y + 29, 875, 42, route, 29, INK, MONO)
    text(s, 1208, y + 28, 585, 48, purpose, 29, MUTED)

s = base(6, "Quyền riêng tư theo từng điểm truy cập", "Quyền thành viên theo nhà, quyền đọc nguồn và quy tắc lưu dữ liệu có vai trò khác nhau.")
for x, title, detail in [
    (86, "API người dùng", ["Keycloak cấp danh tính.", "FastAPI kiểm quyền theo nhà tại các tuyến nghiệp vụ."]),
    (676, "Truy vấn nguồn", ["Role đọc giới hạn.", "Token phạm vi được đặt trong giao dịch.", "Timeout và giới hạn bản ghi."]),
    (1266, "Dữ liệu sinh hoạt", ["Compose mặc định tắt CONSENT_ENFORCED và RETENTION_TIERS.", "Minh chứng quyền riêng tư ghi kết quả ở môi trường đã bật."]),
]:
    step(s, x, 568, title, detail)
summary(s, "Xem docs/evidence/privacy.md để đối chiếu các ca đã kiểm và các giới hạn còn mở.")

s = base(7, "Vận hành và kiểm chứng", "Bằng chứng trong repo gồm cấu hình, entrypoint, migration, boundary check và ca kiểm thử.")
panel(s, 86, 286, 840, 480, "Cơ chế đã thấy trong mã", [
    "Replay lấy khóa PostgreSQL để tránh chạy trùng.",
    "NILM tiếp tục theo điểm xử lý của từng nhà.",
    "Insight có lịch và cơ chế khóa theo công việc.",
], SAGE, 32)
panel(s, 966, 286, 868, 480, "Các phép đo cần làm trên stack", [
    "Dừng và khởi động lại replay hoặc NILM.",
    "Gây timeout tại Text2SQL và quan sát hai nhóm API.",
    "Ghi độ trễ, backlog và thời gian khôi phục.",
], PALE, 32)
summary(s, "Bản tài liệu này đối chiếu mã và cấu hình. Số đo diễn tập lỗi cần bằng chứng chạy riêng.")

s = base(8, "Từ đề xuất môn học tới bản hiện tại", "Các mục trong cột trái là thiết kế học phần. Cột phải dựa trên mã và Compose.")
text(s, 116, 264, 740, 54, "Phương án môn học", 39, INK, SEMI)
text(s, 965, 264, 820, 54, "Kiến trúc hiện tại", 39, INK, SEMI)
for i, (proposal, actual) in enumerate([
    ("Envoy và năm API nghiệp vụ", "Một FastAPI nghiệp vụ và một agent Text2SQL riêng."),
    ("Kho dữ liệu cho từng service", "TimescaleDB nghiệp vụ dùng chung."),
    ("RabbitMQ, outbox, inbox và DLQ", "Các worker xử lý nền qua kho nghiệp vụ."),
    ("Saga cho kế hoạch tiết kiệm", "Tuyến và tầng nghiệp vụ của mô-đun insight."),
    ("Số đo chịu lỗi trước và sau", "Chưa có diễn tập tương ứng trong đợt đối chiếu."),
]):
    y = 337 + i * 115
    rect(s, 86, y, 1748, 95, PALE, HAIR, r=12)
    text(s, 115, y + 22, 785, 61, proposal, 31, INK)
    text(s, 965, y + 22, 831, 61, actual, 29, MUTED)

s = base(9, "Ranh giới nào đáng tách tiếp", "Đo tải, lỗi và chi phí vận hành trước khi thay đổi cấu trúc triển khai.")
panel(s, 86, 289, 840, 463, "Giữ ranh giới đang phục vụ nhu cầu thật", [
    "NILM và insight có nhịp xử lý riêng.",
    "Text2SQL có API, metadata và vòng đời triển khai riêng.",
    "Giữ giao diện ổn định để truy vết lỗi ở từng điểm gọi.",
], SAGE, 31)
panel(s, 966, 289, 868, 463, "Dùng bằng chứng để quyết định tách", [
    "Đo ảnh hưởng của NILM đến TimescaleDB và API.",
    "Theo dõi timeout, backlog và thời gian phục hồi.",
    "Định nghĩa quyền sở hữu dữ liệu trước khi tách kho.",
], PALE, 31)
summary(s, "Nguồn đối chiếu gồm Compose, mã nguồn và minh chứng của backend, agent, Next.js và Expo.")

prs.core_properties.title = "WattPrint — Kiến trúc hiện tại và đối chiếu đề xuất SOA"
prs.core_properties.author = "Nhóm WattPrint"
prs.save(sys.argv[1])
