"""Sinh HTML sơ đồ slide (slide-16x9, 1280x720, bảng cỡ chữ presentation) cho slide SOA.
Chạy: python make_figures.py   -> ghi 4 tệp *.html cạnh script. PNG: xem README.md.
Nguồn thật của hình là các tệp HTML được sinh ra; sửa nội dung ở đây rồi sinh lại."""
import os, html
HERE = os.path.dirname(os.path.abspath(__file__))
PAPER, INK, MUTED, SOFT, ACC, LINK = "#ffffff", "#16392c", "#526b5e", "#5b6b63", "#155737", "#0f6b62"
SANS = "'Geist', system-ui, sans-serif"
MONO = "'Geist Mono', ui-monospace, monospace"
STROKE = {"muted": (MUTED, ""), "accent": (ACC, "-accent"), "link": (LINK, "-link")}


class Fig:
    def __init__(self, slug, title, desc, tag):
        self.slug, self.title, self.desc, self.tag = slug, title, desc, tag
        self.zones, self.arrows, self.labels, self.nodes = [], [], [], []

    def zone(self, x, y, w, h, label):
        lw = len(label) * 7.0 + 16
        self.zones.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{INK}" fill-opacity="0.02" stroke="{INK}" stroke-opacity="0.10" stroke-width="0.8"/>'
            f'<rect x="{x + 12}" y="{y + 6}" width="{lw:.0f}" height="14" rx="2" fill="{PAPER}"/>'
            f'<text x="{x + 12 + lw / 2:.0f}" y="{y + 16}" fill="{SOFT}" font-size="8" font-family="{MONO}" text-anchor="middle" letter-spacing="0.14em">{label}</text>')

    def arrow(self, d, kind="muted", dashed=False):
        col, suf = STROKE[kind]
        da = ' stroke-dasharray="5,4"' if dashed else ""
        sw = 1 if dashed else (1.4 if kind == "accent" else 1.2)
        self.arrows.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}"{da} marker-end="url(#{self.slug}-arrow{suf})"/>')

    def label(self, cx, y, text, kind="muted", anchor="middle"):
        """y = top của mask (cao 18). anchor: middle | start | end (cx là mép tương ứng)."""
        w = len(text) * 8.16 + 12
        x = {"middle": cx - w / 2, "start": cx, "end": cx - w}[anchor]
        col = SOFT if kind == "muted" else STROKE[kind][0]
        self.labels.append(
            f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="18" rx="2" fill="{PAPER}"/>'
            f'<text x="{x + w / 2:.0f}" y="{y + 13}" fill="{col}" font-size="12" font-family="{MONO}" text-anchor="middle" letter-spacing="0.06em">{text}</text>')

    def node(self, x, y, w, h, name, subs=(), kind="backend"):
        fill, fo, stroke, so, sw, dash = {
            "focal": (ACC, 0.08, ACC, 1, 1.2, ""),
            "backend": (PAPER, 1, INK, 1, 1, ""),
            "store": (INK, 0.05, MUTED, 1, 1, ""),
            "external": (INK, 0.03, INK, 0.30, 1, ""),
            "input": (MUTED, 0.10, SOFT, 1, 1, ""),
            "optional": (INK, 0.02, INK, 0.20, 1, ' stroke-dasharray="4,3"'),
        }[kind]
        cx = x + w / 2
        block = 20 + 16 * len(subs)
        top = y + (h - block) / 2
        t = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{PAPER}"/>'
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" fill-opacity="{fo}" stroke="{stroke}" stroke-opacity="{so}" stroke-width="{sw}"{dash}/>'
             f'<text x="{cx}" y="{top + 15:.1f}" fill="{INK}" font-size="16" font-weight="600" font-family="{SANS}" text-anchor="middle">{html.escape(name)}</text>')
        for i, s in enumerate(subs):
            t += f'<text x="{cx}" y="{top + 31 + 16 * i:.1f}" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="middle">{html.escape(s)}</text>'
        self.nodes.append(t)

    def legend(self, items):
        t = f'<line x1="40" y1="664" x2="1240" y2="664" stroke="{INK}" stroke-opacity="0.10" stroke-width="0.8"/>'
        t += f'<text x="40" y="692" fill="{MUTED}" font-size="8" font-family="{MONO}" letter-spacing="0.18em">CHÚ GIẢI</text>'
        x = 130
        for kind, text, _ in items:
            if kind == "focal":
                t += f'<rect x="{x}" y="682" width="16" height="12" rx="2" fill="{ACC}" fill-opacity="0.08" stroke="{ACC}" stroke-width="1.2"/>'; adv = 24
            elif kind == "store":
                t += f'<rect x="{x}" y="682" width="16" height="12" rx="2" fill="{INK}" fill-opacity="0.05" stroke="{MUTED}" stroke-width="1"/>'; adv = 24
            else:
                col, suf = STROKE[kind.split("-")[0]]
                da = ' stroke-dasharray="5,4"' if kind.endswith("dash") else ""
                t += f'<line x1="{x}" y1="688" x2="{x + 28}" y2="688" stroke="{col}" stroke-width="1.2"{da} marker-end="url(#{self.slug}-arrow{suf})"/>'; adv = 36
            t += f'<text x="{x + adv}" y="692" fill="{MUTED}" font-size="11" font-family="{SANS}">{text}</text>'
            x += adv + len(text) * 6.0 + 36
        self.leg = t

    def write(self):
        s = self.slug
        mk = "".join(
            f'<marker id="{s}-arrow{suf}" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{c}"/></marker>'
            for c, suf in STROKE.values())
        svg = (f'<svg viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{s}-title {s}-desc">\n'
               f'<title id="{s}-title">{self.title}</title>\n<desc id="{s}-desc">{self.desc}</desc>\n<defs>{mk}</defs>\n'
               f'<rect width="100%" height="100%" fill="{PAPER}"/>\n'
               + "\n".join(self.zones) + "\n" + "\n".join(self.arrows) + "\n" + "\n".join(self.labels) + "\n" + "\n".join(self.nodes) + "\n"
               f'<text x="40" y="44" fill="{ACC}" font-size="8" font-weight="500" font-family="{MONO}" letter-spacing="0.18em">{self.tag}</text>\n'
               + self.leg + "\n</svg>")
        page = f'''<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{self.title}</title>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
:root {{ --color-paper: #ffffff; --color-ink: #16392c; --color-muted: #526b5e; --color-accent: #155737; --font-sans: 'Geist', system-ui, sans-serif; --font-mono: 'Geist Mono', ui-monospace, monospace; }}
body {{ font-family: var(--font-sans); background: var(--color-paper); color: var(--color-ink); min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 2rem; }}
.frame {{ max-width: 1280px; width: 100%; }}
.diagram-container {{ width: 100%; overflow-x: auto; }}
svg {{ width: 100%; min-width: 1280px; display: block; }}
@media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
</style>
</head>
<body>
<div class="frame">
<div class="diagram-container">
{svg}
</div>
</div>
</body>
</html>
'''
        with open(os.path.join(HERE, s + ".html"), "w", encoding="utf-8") as f:
            f.write(page)


def fig_current():
    f = Fig("slide-current", "Kiến trúc WattPrint đang chạy",
            "Web và app Expo đăng nhập qua Keycloak rồi gọi api; api và ba worker dùng chung TimescaleDB; api gọi agent Text2SQL bằng token phạm vi và agent chỉ đọc view.", "ĐANG CHẠY")
    f.arrow("M170,268 V120 Q170,112 178,112 H480", "link")
    f.arrow("M300,308 H480")
    f.arrow("M630,260 V152", "link")
    f.arrow("M780,308 H960")
    f.arrow("M630,356 V484", "accent")
    f.arrow("M300,532 H480")
    f.arrow("M1100,356 V524 Q1100,532 1092,532 H780", "link")
    f.label(330, 86, "ĐĂNG NHẬP", "link")
    f.label(390, 282, "REST, SSE")
    f.label(640, 197, "JWKS", "link", "start")
    f.label(870, 282, "TOKEN PHẠM VI")
    f.label(640, 411, "GHI, ĐỌC", "accent", "start")
    f.label(390, 506, "GHI, ĐỌC")
    f.label(936, 506, "SQL CHỈ ĐỌC", "link")
    f.node(480, 72, 300, 80, "Keycloak", ["realm wattprint · :11095"], "external")
    f.node(40, 268, 260, 80, "Web và app Expo", ["Next.js · Expo"], "input")
    f.node(480, 260, 300, 96, "api (FastAPI)", [":11093 · /api/v1", "57 route"], "focal")
    f.node(960, 260, 280, 96, "Text2SQL (agent)", [":11101 · repo riêng", "Postgres 17 · Qdrant"], "external")
    f.node(40, 484, 260, 96, "Worker ×3", ["replay · insight · nilm", "cùng ảnh Docker với api"], "backend")
    f.node(480, 484, 300, 96, "TimescaleDB", [":11096 · Postgres 18", "54 bảng · dùng chung"], "focal")
    f.legend([("focal", "api và database", 40), ("muted", "HTTP", 40), ("accent", "ghi, đọc dữ liệu", 40), ("link", "đăng nhập, xác thực, SQL chỉ đọc", 0)])
    f.write()


def fig_target():
    f = Fig("slide-target", "Kiến trúc mục tiêu: Envoy và ba service",
            "Dashboard vào Envoy; Envoy định tuyến theo tiền tố tới account, energy, copilot; mỗi service dùng role riêng và chỉ ghi vào schema riêng trong một TimescaleDB.", "ĐỀ XUẤT · CHƯA TRIỂN KHAI")
    f.zone(980, 32, 260, 608, "MỘT INSTANCE")
    f.arrow("M220,336 H320")
    for y in (112, 336, 560):
        f.arrow(f"M460,{y} H620")
    for y in (112, 336, 560):
        f.arrow(f"M860,{y} H1000", "link")
    f.label(270, 310, "HTTPS")
    f.label(540, 86, "/USERS")
    f.label(540, 310, "/ENERGY")
    f.label(540, 534, "/COPILOT")
    f.label(930, 86, "ROLE ACCOUNT", "link")
    f.label(930, 310, "ROLE APP", "link")
    f.label(930, 534, "ROLE COPILOT", "link")
    f.node(40, 300, 180, 72, "Dashboard", ["Next.js"], "input")
    f.node(320, 64, 140, 544, "Envoy", ["cổng 11093", "jwt_authn", "ext_authz", "local_ratelimit"], "focal")
    for y, n, sub in ((64, "account", ["đăng nhập, thành viên", "khách demo"]), (288, "energy", ["số đo, hóa đơn", "NILM, insight"]), (512, "copilot", ["Wappi, hội thoại", "gọi Text2SQL"])):
        f.node(620, y, 240, 96, n, sub, "backend")
    for y, n, sub in ((64, "schema account", ["role wattprint_account"]), (288, "schema public", ["role wattprint_app"]), (512, "schema copilot", ["role wattprint_copilot"])):
        f.node(1000, y, 220, 96, n, sub, "store")
    f.legend([("focal", "điểm vào duy nhất", 40), ("muted", "định tuyến theo tiền tố", 40), ("link", "SQL, mỗi role một schema", 40), ("store", "schema", 0)])
    f.write()


def fig_gateway():
    f = Fig("slide-gateway", "Đường đi của một yêu cầu qua Envoy",
            "Envoy kiểm JWT bằng JWKS của Keycloak, hỏi account qua ext_authz để lấy quyền theo nhà, gắn tiêu đề X-Home và chuyển tới service đích; token sai bị từ chối ngay tại Envoy.", "ĐỀ XUẤT · CHƯA TRIỂN KHAI")
    f.arrow("M240,340 H400", "accent")
    f.arrow("M400,380 H240", "muted", True)
    f.arrow("M540,296 V144", "link")
    f.arrow("M470,424 V544")
    f.arrow("M610,544 V424", "muted", True)
    f.arrow("M680,360 H900", "accent")
    f.label(320, 314, "BEARER JWT", "accent")
    f.label(320, 388, "401, 403")
    f.label(550, 211, "JWKS", "link", "start")
    f.label(460, 475, "EXT_AUTHZ", "muted", "end")
    f.label(620, 475, "X-HOME-*", "muted", "start")
    f.label(790, 334, "ĐỊNH TUYẾN", "accent")
    f.node(40, 312, 200, 96, "Dashboard", ["Next.js"], "input")
    f.node(400, 296, 280, 128, "Envoy", ["cổng 11093", "jwt_authn, ext_authz", "x-request-id"], "focal")
    f.node(400, 64, 280, 80, "Keycloak", ["khóa công khai JWKS"], "external")
    f.node(400, 544, 280, 80, "account", ["GET /internal/authz"], "backend")
    f.node(900, 312, 340, 96, "Service đích", ["energy, copilot hoặc account", "đọc quyền từ X-Home-*"], "backend")
    f.legend([("accent", "yêu cầu của người dùng", 40), ("link", "lấy khóa", 40), ("muted", "ext_authz", 40), ("muted-dash", "từ chối, trả quyền", 0)])
    f.write()


def fig_saga():
    f = Fig("slide-saga", "Saga xóa tài khoản qua RabbitMQ",
            "Account điều phối: gửi lệnh xóa qua RabbitMQ tới energy và copilot, nhận kết quả, rồi xóa người dùng ở Keycloak; tin lỗi quá năm lần giao chuyển sang hàng đợi DLQ.", "ĐỀ XUẤT · CHƯA TRIỂN KHAI")
    f.arrow("M320,312 H480", "accent")
    f.arrow("M480,360 H320", "muted", True)
    f.arrow("M720,312 H840 Q848,312 848,304 V160 Q848,152 856,152 H960")
    f.arrow("M720,360 H840 Q848,360 848,368 V512 Q848,520 856,520 H960")
    f.arrow("M180,392 V544")
    f.arrow("M600,392 V544", "muted", True)
    f.label(400, 286, "1 LỆNH XÓA", "accent")
    f.label(400, 368, "XONG, LỖI")
    f.label(838, 223, "2 XÓA ENERGY", "muted", "end")
    f.label(838, 431, "3 XÓA COPILOT", "muted", "end")
    f.label(190, 459, "4 XÓA USER", "muted", "start")
    f.label(610, 459, "QUÁ 5 LẦN", "muted", "start")
    f.node(40, 280, 280, 112, "account", ["điều phối saga", "outbox"], "focal")
    f.node(480, 280, 240, 112, "RabbitMQ", ["quorum · giao lại 5 lần", "idempotent theo event_id"], "focal")
    f.node(960, 104, 280, 96, "energy", ["xóa số đo, watch", "kế hoạch tiết kiệm"], "backend")
    f.node(960, 472, 280, 96, "copilot", ["xóa hội thoại", "và lần gọi công cụ"], "backend")
    f.node(40, 544, 280, 80, "Keycloak", ["DELETE /users/{sub}"], "external")
    f.node(480, 544, 240, 80, "DLQ", ["báo người vận hành"], "optional")
    f.legend([("focal", "điều phối và hàng đợi", 40), ("accent", "lệnh của saga", 40), ("muted", "bước tiếp theo", 40), ("muted-dash", "kết quả, tin lỗi", 0)])
    f.write()


if __name__ == "__main__":
    fig_current(); fig_target(); fig_gateway(); fig_saga()
