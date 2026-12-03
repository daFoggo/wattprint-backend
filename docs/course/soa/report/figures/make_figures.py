"""Sinh deployment.svg, service-data.svg, deletion-saga.svg (các hình khác là HTML/SVG viết tay theo skill diagram-design). Chạy: python make_figures.py"""
from pathlib import Path
from fig_lib import *
F = str(Path(__file__).parent) + "/"

# ---- deployment
f = Fig("deployment", 940, 520, "Nơi các thành phần chạy",
 "Compose project wattprint chạy Envoy, bốn service backend cùng database riêng, RabbitMQ, Keycloak và mailpit. Compose project wattprint-agent chạy text2sql với Postgres và Qdrant. Dashboard chạy ngoài compose.")
f.zone(230, 40, 470, 450, "COMPOSE · WATTPRINT")
f.zone(736, 150, 184, 230, "COMPOSE · WATTPRINT-AGENT")
f.box(30, 60, 150, 56, "Dashboard", ["Next.js :11092", "ngoài compose"])
f.box(30, 330, 150, 82, "Dịch vụ ngoài", ["OpenRouter", "OpenWeather", "SMTP, Telegram"])
f.group(244, 60, 210, "envoy", [("envoy", "1.34 :11093")], "f")
f.group(244, 134, 210, "account", [("account", "python 3.14"), ("account-db", "postgres 18")])
f.group(244, 238, 210, "notification", [("notification", "python 3.14"), ("notification-db", "postgres 18"), ("mailpit", "SMTP thử")])
f.group(244, 370, 210, "hạ tầng", [("rabbitmq", "4 :11100 UI"), ("keycloak", "26.2 :11095"), ("keycloak-db", "postgres 18")][:2])
f.group(474, 60, 210, "energy (services/core)", [("api", ":11093 trong mạng"), ("replay", "mỗi 5 giây"), ("insight", "tác vụ nền"), ("nilm", "torch CPU"), ("db", "timescaledb :11096")], "f")
f.group(474, 252, 210, "copilot", [("copilot", "python 3.14"), ("copilot-db", "pgvector pg18")])
f.group(746, 164, 164, "text2sql", [("backend", ":11101"), ("ingestion-worker", ""), ("postgres", "17"), ("qdrant", "1.20.1")])
f.arrow([(180, 88), (244, 88)], "l"); f.tag(212, 80, "HTTP", "l")
f.arrow([(684, 296), (716, 296), (716, 220), (746, 220)], "l"); f.tag(716, 258, "11101", "l")
f.arrow([(746, 248), (724, 248), (724, 108), (684, 108)], "l"); f.tag(724, 175, "EXPORT", "l")
f.legend(506, [("l", "qua ranh giới compose", False)])
f.save(F + "deployment.svg")

# ---- service-data
g = Fig("service-data", 940, 470, "Dữ liệu của từng service",
 "Bốn database tách biệt: account-db, db của energy, copilot-db, notification-db. Các bảng nhắc tới home_id và user_id bằng giá trị UUID, không có khóa ngoại giữa các database. Bên phát sự kiện có tb_outbox, bên nhận có tb_processed_message.")
cols = [
 (30, "account-db", "6 bảng", ["tb_users", "tb_home_member", "tb_home_invite", "tb_consent", "tb_deletion_saga", "tb_guest_provision", "tb_outbox, tb_processed_message"]),
 (250, "db (energy)", "TimescaleDB", ["tb_home, tb_meter, tb_device", "tb_reading  (hypertable)", "reading_1m, 1h, 1d  (aggregate)", "tb_device_estimate, tb_inference_run", "tb_bill, tb_tariff_*", "tb_alert, tb_watch, tb_savings_plan", "tb_outbox, tb_processed_message"]),
 (470, "copilot-db", "pgvector", ["ai_conversation", "ai_message", "ai_tool_call", "ai_speech", "tb_document", "tb_chunk  (vector 1024)", "tb_outbox, tb_processed_message"]),
 (690, "notification-db", "postgres 18", ["tb_notification  (hàng gửi, nhật ký)", "tb_preference", "tb_processed_message"]),
]
for x, name, sub, rows in cols:
    h = 56 + 26 * len(rows) + 8
    g.o.append(f'<rect x="{x}" y="60" width="200" height="{h}" rx="6" fill="#ffffff"/><rect x="{x}" y="60" width="200" height="{h}" rx="6" fill="{ACC if name.startswith("db") else "#ffffff"}" stroke="{ACC if name.startswith("db") else INK}" stroke-width="1.1" fill-opacity="0.08"/>')
    g.txt(x + 10, 80, name, 12, 600); g.txt(x + 190, 80, sub, 9, 400, MUTED, "end", True)
    for i, r in enumerate(rows):
        y = 94 + 26 * i
        g.o.append(f'<rect x="{x+8}" y="{y}" width="184" height="22" rx="4" fill="{INK}" stroke="{MUTED}" stroke-width="1" fill-opacity="0.05"/>')
        g.txt(x + 14, y + 15, r, 9 if len(r) > 24 else 10, 500, mono=True)
g.arrow([(130, 36), (130, 56)], "n") if False else None
g.txt(470, 38, "home_id, user_id là giá trị UUID: không có khóa ngoại giữa bốn database (check_ownership.py: 0 khóa ngoại, 0 SQL, 0 import chéo)", 10, 500, LINK, "middle")
g.arrow([(130, 330), (130, 360)], "n") if False else None
g.txt(470, 380, "Text2sql giữ bản đọc riêng (schema analytics, view copilot_ro) trong Postgres 17 của repo wattprint-agent.", 10, 400, MUTED, "middle")
g.txt(470, 398, "Bản cũ của bảng account, copilot, notification còn trong db của energy; chưa xóa (docs/debt.md).", 10, 400, MUTED, "middle")
g.save(F + "service-data.svg")
print("ok")
g = Fig("deletion-saga", 940, 400, "Saga xóa tài khoản",
 "Sáu trạng thái từ REQUESTED đến DONE. Mỗi bước gọi một service xóa: energy, copilot, notification, rồi Keycloak, rồi dòng người dùng. Energy từ chối bằng 4xx thì COMPENSATED và tài khoản mở lại. Lỗi hoặc không trả lời thì ở lại trạng thái và quét lại.")
st = [("REQUESTED", "tài khoản bị khóa", "gọi energy erase"), ("ENERGY_ERASED", "dữ liệu energy đã xóa", "gọi copilot erase"), ("COPILOT_ERASED", "hội thoại đã xóa", "gọi notification erase"),
      ("NOTIFICATION_ERASED", "hàng gửi đã xóa", "xóa user Keycloak"), ("IDENTITY_DELETED", "danh tính đã xóa", "xóa dòng người dùng"), ("DONE", "kết thúc", "204 hoặc 202")]
W, GAP, X0, Y = 132, 24, 30, 70
for i, (n, a, b) in enumerate(st):
    x = X0 + i * (W + GAP)
    kind = "f" if i in (0, 5) else "n"
    g.box(x, Y, W, 74, n, [a, "→ " + b if i < 5 else b], kind)
    if i < 5: g.arrow([(x + W, Y + 37), (x + W + GAP, Y + 37)], "a")
g.zone(X0 + (W + GAP) - 8, Y - 34, 5 * (W + GAP) - GAP - 8 + 16 - (W + GAP) + 8, 160, "") if False else None
g.txt(X0, 40, "ĐƯỜNG THÀNH CÔNG", 8, 500, MUTED, mono=True, ls="0.18em")
# compensated
xr = X0
g.box(xr, 230, W + 40, 60, "COMPENSATED", ["tài khoản mở lại", "is_active = true"], "p")
g.arrow([(xr + 40, Y + 74), (xr + 40, 230)], "l"); g.tag(xr + 100, 190, "energy trả 4xx", "l")
# wait notes
g.txt(X0 + 1 * (W + GAP), 232, "Lỗi, hết giờ hoặc 202 (còn đang xóa):", 10, 600)
g.txt(X0 + 1 * (W + GAP), 248, "saga ở lại trạng thái cũ. Vòng quét mỗi 60 giây gọi lại.", 10, 400, MUTED)
g.txt(X0 + 1 * (W + GAP), 264, "Mỗi lời gọi mang Idempotency-Key = saga_id:service,", 10, 400, MUTED)
g.txt(X0 + 1 * (W + GAP), 280, "nên gọi lại không xóa hai lần.", 10, 400, MUTED)
g.txt(X0 + 3 * (W + GAP), 316, "Keycloak lỗi: thử lại sau 1 phút, 5 phút, 15 phút, 1 giờ.", 10, 400, MUTED)
g.arrow([(X0 + 3 * (W + GAP) + 60, Y + 74), (X0 + 3 * (W + GAP) + 60, 302)], "n", True)
g.txt(X0 + 1 * (W + GAP), 352, "Sau ENERGY_ERASED dữ liệu đã mất thật, nên saga chỉ đi tới, không hoàn tác.", 11, 500, ACC)
g.legend(386, [("a", "đường thành công", False), ("l", "bị từ chối, hoàn tác", False), ("n", "chờ và thử lại", True)])
g.save(F + "deletion-saga.svg")
