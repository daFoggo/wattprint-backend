"""Sinh sơ đồ slide: SVG (slide-*.svg) và PNG @2 (slide-*.png) bằng Chrome.
Chạy từ thư mục này: python make_figures.py   (cần Chrome hoặc Edge; phông Geist lấy từ ../assets/fonts)"""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import fig_lib  # noqa: E402  (bộ vẽ SVG cùng bảng màu với report/figures)
from fig_lib import Fig, INK, MUTED, ACC, LINK  # noqa: E402

CHROME = next(p for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] if Path(p).exists())
T, S, G = 20, 15, 14

def architecture():
    f = Fig("slide-architecture", 1280, 640, "Năm service sau một gateway",
            "Web và app gọi Envoy. Envoy kiểm JWT, hỏi account về quyền và định tuyến tới account, energy, notification, copilot. Copilot gọi text2sql. RabbitMQ chở sự kiện giữa các service. Mỗi service có database riêng.")
    f.box(40, 14, 220, 70, "Web, app", ["Dashboard, Expo"], "n", tsz=T, ssz=S)
    f.box(1030, 14, 220, 70, "Keycloak", ["đăng nhập, JWKS"], "n", tsz=T, ssz=S)
    f.box(40, 120, 1210, 66, "Envoy :11093", ["jwt_authn · ext_authz · timeout · trần tải"], "f", tsz=T, ssz=S)
    f.arrow([(150, 84), (150, 120)], "l"); f.arrow([(1140, 84), (1140, 120)], "l")
    xs = [40, 290, 540, 790]
    names = [("account", ["account-db", "15 route"]), ("energy", ["db (TimescaleDB)", "30 route"]),
             ("notification", ["notification-db", "4 route"]), ("copilot", ["copilot-db", "9 route"])]
    for x, (n, sub) in zip(xs, names):
        f.box(x, 260, 210, 120, n, sub, "p", tsz=T, ssz=S)
        f.arrow([(x + 70, 186), (x + 70, 260)], "n")
    f.tag(110, 226, "ROUTE", "n", G)
    f.arrow([(180, 260), (180, 186)], "l", True); f.tag(218, 226, "AUTHZ", "l", G)
    f.box(1040, 260, 210, 120, "text2sql", ["Postgres, Qdrant", "repo wattprint-agent"], "p", tsz=T, ssz=S)
    f.arrow([(1000, 320), (1040, 320)], "l")
    f.box(40, 470, 960, 70, "RabbitMQ · wattprint.events", ["outbox ở bên phát · inbox ở bên nhận · hàng chết sau 5 lần giao"], "f", tsz=T, ssz=S)
    for x in (40, 290, 790): f.arrow([(x + 60, 380), (x + 60, 470)], "a", True)
    for x in (290, 540, 790): f.arrow([(x + 150, 470), (x + 150, 380)], "a", True)
    f.tag(180, 430, "PHÁT", "a", G); f.tag(490, 430, "NHẬN", "a", G)
    f.legend(610, [("n", "Envoy định tuyến", False), ("l", "kiểm quyền, gọi HTTP", False), ("a", "sự kiện RabbitMQ", True)], 14)
    return f

def gateway():
    g = Fig("slide-gateway", 1280, 640, "Chuỗi xử lý của Envoy",
            "Bốn bộ lọc theo thứ tự: local_ratelimit, jwt_authn, ext_authz tới account, router. Router chọn account, energy, copilot hoặc notification với timeout theo route.")
    g.box(40, 14, 220, 60, "Yêu cầu", ["Bearer JWT"], "n", tsz=T, ssz=S)
    fl = [("local_ratelimit", ["2000 yêu cầu/giây", "cho cả gateway"]), ("jwt_authn", ["JWKS nhớ 1 giờ", "kiểm iss, aud"]),
          ("ext_authz", ["account /internal/authz", "2 giây, lỗi thì 503"]), ("router", ["chọn service", "gắn x-gateway-key"])]
    for i, (n, sub) in enumerate(fl):
        x = 40 + i * 310
        g.box(x, 130, 270, 130, n, sub, "f" if n == "ext_authz" else "p", tsz=T, ssz=S, mono_title=True)
        if i < 3: g.arrow([(x + 270, 195), (x + 310, 195)], "a")
    g.arrow([(150, 74), (150, 130)], "l")
    svc = [("account", "15 s"), ("energy", "15 s · SSE nhàn rỗi 300 s"), ("copilot", "30 s · chat nhàn rỗi 150 s"), ("notification", "5 s")]
    g.arrow([(1105, 260), (1105, 340)], "n")
    for i, (n, t) in enumerate(svc):
        x = 40 + i * 310
        g.box(x, 400, 270, 90, n, [t], "p", tsz=T, ssz=S)
        g.arrow([(x + 135, 340), (x + 135, 400)], "n")
    g.o.append(f'<line x1="175" y1="340" x2="1105" y2="340" stroke="{MUTED}" stroke-width="1.2"/>')
    g.txt(40, 548, "Công khai, không JWT: /health, GET /homes/provinces, GET /demo/homes, POST /demo/homes/{key}/guest.", 16, 500, INK)
    g.txt(40, 574, "/api/v1/internal/* trả 404. Lỗi do gateway sinh có thân {code, message}.", 16, 400, MUTED)
    return g

def saga():
    h = Fig("slide-saga", 1280, 560, "Saga xóa tài khoản",
            "Sáu trạng thái từ REQUESTED đến DONE: xóa ở energy, copilot, notification, rồi Keycloak, rồi dòng người dùng. Energy từ chối thì COMPENSATED. Lỗi hoặc 202 thì ở lại trạng thái và quét lại mỗi 60 giây.")
    st = [("REQUESTED", "khóa tài khoản"), ("ENERGY_ERASED", "xóa copilot"), ("COPILOT_ERASED", "xóa notification"),
          ("NOTIFICATION_ERASED", "xóa Keycloak"), ("IDENTITY_DELETED", "xóa dòng user"), ("DONE", "204 hoặc 202")]
    W, GAP = 186, 24
    for i, (n, a) in enumerate(st):
        x = 40 + i * (W + GAP)
        h.box(x, 80, W, 90, n, [a], "f" if i in (0, 5) else "n", tsz=15, ssz=15, mono_title=True)
        if i < 5: h.arrow([(x + W, 125), (x + W + GAP, 125)], "a")
    h.txt(40, 56, "ĐƯỜNG THÀNH CÔNG", 14, 500, MUTED, mono=True, ls="0.14em")
    h.box(40, 290, 300, 90, "COMPENSATED", ["energy trả 4xx", "tài khoản mở lại"], "p", tsz=20, ssz=15, mono_title=True)
    h.arrow([(100, 170), (100, 290)], "l"); h.tag(210, 240, "energy từ chối", "l", 14)
    h.txt(400, 316, "Lỗi, hết giờ hoặc 202: ở lại trạng thái, quét lại mỗi 60 giây.", 18, 600)
    h.txt(400, 344, "Idempotency-Key = saga_id:service, nên gọi lại không xóa hai lần.", 18, 400, MUTED)
    h.txt(400, 372, "Keycloak lỗi: thử lại sau 1, 5, 15 phút, 1 giờ.", 18, 400, MUTED)
    h.txt(40, 456, "Từ ENERGY_ERASED dữ liệu đã mất thật: saga chỉ đi tới, không hoàn tác.", 20, 600, ACC)
    h.legend(530, [("a", "đường thành công", False), ("l", "bị từ chối, hoàn tác", False)], 14)
    return h

def png(svg_path: Path, w: int, h: int):
    fonts = HERE.parent / "assets" / "fonts"
    css = "".join(f"@font-face{{font-family:'{fam}';font-weight:{wt};src:url('{(fonts / fn).as_uri()}')}}"
                  for fam, wt, fn in [("Geist", 400, "Geist-Regular.ttf"), ("Geist", 500, "Geist-SemiBold.ttf"), ("Geist", 600, "Geist-SemiBold.ttf"), ("Geist Mono", 400, "GeistMono-Regular.ttf"), ("Geist Mono", 500, "GeistMono-Regular.ttf"), ("Geist Mono", 600, "GeistMono-Regular.ttf")])
    src = re.sub(r"<\?xml[^>]*\?>", "", svg_path.read_text(encoding="utf-8"))
    src = re.sub(r'viewBox="([^"]*)"', rf'viewBox="\1" width="{w}" height="{h}"', src, count=1)
    html = svg_path.with_suffix(".render.html")
    html.write_text(f"<html><head><style>{css}body{{margin:0;background:#fff}}</style></head><body>{src}</body></html>", encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                    "--force-device-scale-factor=2", f"--window-size={w},{h}", f"--screenshot={svg_path.with_suffix('.png')}", html.as_uri()],
                   check=True, capture_output=True, timeout=120)
    html.unlink()

if __name__ == "__main__":
    for name, fn, w, h in [("slide-architecture", architecture, 1280, 640), ("slide-gateway", gateway, 1280, 640), ("slide-saga", saga, 1280, 560)]:
        p = HERE / f"{name}.svg"
        fn().save(p)
        png(p, w, h)
        print("wrote", p.name)
