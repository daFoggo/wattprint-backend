"""Slide 4 architecture diagram: every service with the blocks inside it. Writes kien-truc.html."""
import base64
from html import escape as e
from pathlib import Path

TECH = Path(__file__).resolve().parents[6] / "wattprint-nextjs" / "docs" / "course" / "slides" / "assets" / "tech"


def logo(slug, x, y, size):
    """Tech mark from the shared slide assets, inlined so the file stays self-contained."""
    data = base64.b64encode((TECH / f"{slug}.png").read_bytes()).decode()
    return f'<image href="data:image/png;base64,{data}" x="{x}" y="{y}" width="{size}" height="{size}"/>'


INK, INK2, MUTED, RULE = "#0E2019", "#3A4641", "#656C68", "#E0E3E1"
PAPER, PAPER2, BRAND, TINT, BRAND_D = "#FFFFFF", "#F4F4F4", "#0A9B54", "#E2F7E8", "#0A502F"
W, H = 1728, 512
PITCH, SW, TOP, SH = 350, 328, 104, 244  # service column pitch, width, top, height
DBY, DBH, BUSY = 388, 52, 460

SERVICES = [  # name, role, container tag, runtime parts (tag, name, detail), database, db container
    ("account", "thành viên, quyền", "1 container", [
        ("API", "REST API", "+ /internal/authz"), ("PUB", "Outbox", "member.*, guest.*"),
        ("JOB", "Saga sweeper", "xóa dở → làm tiếp"), ("CALL", "Clients", "Keycloak, 3 service")],
     "PostgreSQL 18", "account-db", "postgresql"),
    ("energy", "số đo, tiền điện", "4 container", [
        ("API PUB SUB CALL", "api", "REST, SSE, tool"), ("JOB PUB", "insight", "tiền, cảnh báo"),
        ("JOB", "nilm", "tách tải 60 s"), ("JOB", "replay", "số đo 5 s")],
     "TimescaleDB", "db", "timescale"),
    ("copilot", "Wappi, LLM", "1 container", [
        ("API", "REST API", "chat SSE"), ("CALL", "Clients", "energy, text2sql"),
        ("PUB", "Outbox", "copilot.*"), ("SUB", "Consumer", "member, guest, alert")],
     "pgvector", "copilot-db", "postgresql"),
    ("notification", "email, push", "1 container", [
        ("API", "REST API", "thông báo"), ("SUB", "Consumer", "5 queue, inbox"),
        ("JOB CALL", "Sender", "SMTP, FCM"), ("JOB CALL", "Weekly", "thứ 2, 08:00")],
     "PostgreSQL 18", "notification-db", "postgresql"),
    ("text2sql", "câu hỏi → SQL", "2 container · nội bộ", [
        ("API", "api", "SQL, SSE"), ("JOB CALL", "worker", "kéo bản đọc")],
     "PG 18 + Qdrant", "text2sql-db", "qdrant"),
]


def t(x, y, s, size, color=INK, weight=400, mono=False, anchor="start"):
    fam = "var(--mono)" if mono else "var(--sans)"
    return (f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}">{e(s)}</text>')


cx = lambda i: i * PITCH + SW // 2  # noqa: E731
lines, boxes = [], []
# connectors first, so boxes sit on top
lines.append(f'<line x1="220" y1="32" x2="248" y2="32" stroke="{INK}" stroke-width="1.5" marker-end="url(#a)"/>')
lines.append(f'<line x1="1476" y1="32" x2="1508" y2="32" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="5,4"/>')
lines.append(f'<path d="M284 64 V76 Q284 84 276 84 H172 Q164 84 164 92 V100" fill="none" stroke="{INK}" '
             f'stroke-width="1.5" marker-end="url(#a)"/>')
for i in (1, 2, 3):
    lines.append(f'<line x1="{cx(i)}" y1="64" x2="{cx(i)}" y2="100" stroke="{INK}" stroke-width="1.5" marker-end="url(#a)"/>')
for i in range(5):
    lines.append(f'<line x1="{cx(i)}" y1="{TOP + SH}" x2="{cx(i)}" y2="{DBY}" stroke="{MUTED}" stroke-width="1.5"/>')
# internal calls to text2sql: energy and copilot, dashed, hopping over the copilot and notification DB lines
y, a, c, z = 368, cx(1) + 64, cx(2) + 64, cx(4) - 64
hop = lambda x: f"H{x - 6} A6 6 0 0 1 {x + 6} {y}"  # noqa: E731
lines.append(f'<path d="M{a} {TOP + SH} V{y} {hop(cx(2))} {hop(cx(3))} H{z} V{TOP + SH + 4}" fill="none" '
             f'stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="5,4" marker-end="url(#m)"/>')
lines.append(f'<line x1="{c}" y1="{TOP + SH}" x2="{c}" y2="{y}" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="5,4"/>')
lx = (cx(3) + z) // 2
lines.append(f'<rect x="{lx - 70}" y="{y - 10}" width="140" height="20" fill="{PAPER}"/>')
lines.append(t(lx, y + 4, "GỌI NỘI BỘ", 12, MUTED, 500, True, "middle"))

# row 1: client, gateway (the one focal box), identity provider
boxes.append(f'<rect x="0" y="0" width="220" height="64" rx="6" fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>')
boxes.append(t(110, 30, "Web · Android", 20, INK, 600, anchor="middle"))
boxes.append(t(110, 50, "CLIENT", 12, MUTED, 500, True, "middle"))
boxes.append(f'<rect x="252" y="0" width="1224" height="64" rx="6" fill="{BRAND}"/>')
boxes.append(logo("envoyproxy-w", 272, 14, 36))
boxes.append(t(320, 30, "Envoy · API gateway", 20, PAPER, 600))
boxes.append(t(320, 50, "MỘT CỔNG VÀO · JWT · EXT_AUTHZ · GIỚI HẠN TẢI · ĐỊNH TUYẾN", 12, TINT, 500, True))
boxes.append(f'<rect x="1508" y="0" width="220" height="64" rx="6" fill="{PAPER}" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="5,4"/>')
boxes.append(logo("keycloak", 1528, 14, 36))
boxes.append(t(1576, 30, "Keycloak", 20, INK, 600))
boxes.append(t(1576, 50, "PHÁT JWT", 12, MUTED, 500, True))

for i, (name, owns, tag, blocks, db, dbc, dblogo) in enumerate(SERVICES):
    x = i * PITCH
    boxes.append(f'<rect x="{x}" y="{TOP}" width="{SW}" height="{SH}" rx="6" fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>')
    boxes.append(logo("fastapi", x + 16, TOP + 14, 32))
    boxes.append(t(x + 56, TOP + 30, name, 20, INK, 600))
    boxes.append(t(x + SW - 16, TOP + 28, tag.upper(), 11, MUTED, 500, True, "end"))
    boxes.append(t(x + 56, TOP + 50, owns.upper(), 12, MUTED, 500, True))
    for j, (tag_, bn, bd) in enumerate(blocks):
        by = TOP + 64 + j * 44
        ev = "PUB" in tag_ or "SUB" in tag_  # event parts share the RabbitMQ bar's tint
        boxes.append(f'<rect x="{x + 12}" y="{by}" width="{SW - 24}" height="36" rx="4" fill="{PAPER2}" stroke="{RULE}"/>')
        tw = len(tag_) * 7 + 12
        boxes.append(f'<rect x="{x + 20}" y="{by + 8}" width="{tw}" height="20" rx="2" fill="{TINT if ev else PAPER}" '
                     f'stroke="{BRAND if ev else MUTED}"/>')
        boxes.append(t(x + 20 + tw / 2, by + 22, tag_, 11, BRAND_D if ev else INK2, 600, True, "middle"))
        boxes.append(t(x + 28 + tw, by + 23, bn, 15, INK2, 600, mono=x // PITCH in (1, 4)))
        boxes.append(t(x + SW - 24, by + 23, bd, 12, MUTED, 400, True, "end"))
    dx = x + 24
    boxes.append(f'<rect x="{dx}" y="{DBY}" width="{SW - 48}" height="{DBH}" rx="6" fill="{PAPER2}" stroke="{MUTED}" stroke-width="1.5"/>')
    boxes.append(logo(dblogo, dx + 16, DBY + 12, 28))
    boxes.append(t(dx + 56, DBY + 23, db, 16, INK, 600))
    boxes.append(t(dx + 56, DBY + 42, dbc.upper(), 11, MUTED, 500, True))

boxes.append(f'<rect x="0" y="{BUSY}" width="{W}" height="52" rx="6" fill="{PAPER2}" stroke="{MUTED}" stroke-width="1.5"/>')
boxes.append(logo("rabbitmq", 20, BUSY + 12, 28))
boxes.append(t(60, BUSY + 32, "RabbitMQ", 18, INK, 600))
boxes.append(t(176, BUSY + 32, "EXCHANGE WATTPRINT.EVENTS · PUB GHI OUTBOX RỒI ĐẨY LÊN · MỖI SUB CÓ QUEUE RIÊNG, DLQ SAU 6 LẦN GIAO",
               12, MUTED, 500, True))

svg = f'''<svg viewBox="-4 -4 {W + 8} {H + 8}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="kien-truc-title kien-truc-desc">
<title id="kien-truc-title">Kiến trúc WattPrint</title>
<desc id="kien-truc-desc">Client gọi Envoy; Envoy chuyển tới bốn service, text2sql chỉ được gọi nội bộ; mỗi service có các khối bên trong và database riêng; RabbitMQ chở sự kiện.</desc>
<defs>
<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{INK}"/></marker>
<marker id="m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{MUTED}"/></marker>
</defs>
{chr(10).join(lines)}
{chr(10).join(boxes)}
</svg>'''
html = f'''<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8"><title>Kiến trúc WattPrint</title>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>:root{{--sans:'Geist',system-ui,sans-serif;--mono:'Geist Mono',ui-monospace,monospace}}
*{{margin:0;padding:0}}body{{background:#fff}}.diagram-container{{overflow-x:auto}}svg{{display:block;width:{W + 8}px;min-width:{W + 8}px}}</style>
</head><body><div class="diagram-container">
{svg}
</div></body></html>'''
open(__file__.replace(".py", ".html"), "w", encoding="utf-8").write(html)
print("ok")
