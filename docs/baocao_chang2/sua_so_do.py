# Sửa ba sơ đồ của nhóm cho khớp với mã (xem kiem-tra-so-do.md), sửa cả .drawio và .svg rồi dựng lại .png.
#   python3 sua_so_do.py
# Bản gốc nằm ở so-do-nhom/goc/ và trên nhánh main của wattprint-backend (commit 9f4da28).
import html
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE / "so-do-nhom"
CHROME = Path.home() / ".cache/ms-playwright/chromium-1248/chrome-linux64/chrome"
GREY_FILL, GREY_TEXT, DASH = "#f2f2f2", "#7f7f7f", "8 5"


def cell_span(svg, cid):
    start = svg.index(f'<g data-cell-id="{cid}">')
    depth, i = 0, start
    for m in re.finditer(r"<g[ >]|</g>", svg[start:]):
        depth += 1 if m.group(0) != "</g>" else -1
        if depth == 0:
            return start, start + m.end()
    raise ValueError(cid)


def svg_edit(svg, cid, fn):
    a, b = cell_span(svg, cid)
    return svg[:a] + fn(svg[a:b]) + svg[b:]


def dashed_box(seg):
    seg = re.sub(r'(<(?:rect|path)[^>]*?stroke="(?!none)[^"]+")', rf'\1 stroke-dasharray="{DASH}"', seg)
    return re.sub(r'fill="#(?:ffffff|FFFFFF|dae8fc|DAE8FC)"', f'fill="{GREY_FILL}"', seg)


def dashed_edge(seg):
    return re.sub(r'(<path[^>]*?fill="none"[^>]*?stroke="(?!none)[^"]+")', rf'\1 stroke-dasharray="{DASH}"', seg)


def grey_text(seg):
    return re.sub(r"color: (?:var\(--ge-adaptive-fg, #000000\)|#000000)", f"color: {GREY_TEXT}", seg)


def relabel(new_html):
    def fn(seg):
        seg = re.sub(r'(<div style="display: inline-block;[^>]*>).*?(</div>)', lambda m: m.group(1) + new_html + m.group(2), seg, count=1, flags=re.S)
        return re.sub(r"<image [^>]*?/>", "", seg)  # the fallback picture still shows the old words
    return fn


def drawio_edit(xml, cid, page=None, value=None, style_add=""):
    pages = list(re.finditer(r"<diagram [^>]*>.*?</diagram>", xml, re.S))
    a, b = (pages[page].start(), pages[page].end()) if page is not None else (0, len(xml))
    part = xml[a:b]
    m = re.search(rf'<mxCell [^>]*?\bid="{cid}"[^>]*>', part)
    tag = m.group(0)
    if value is not None:
        tag = re.sub(r'value="[^"]*"', 'value="' + html.escape(value, quote=True) + '"', tag)
    if style_add:
        tag = re.sub(r'style="([^"]*)"', lambda s: f'style="{s.group(1)}{style_add}"', tag)
    part = part[: m.start()] + tag + part[m.end():]
    return xml[:a] + part + xml[b:]


def svg_origin(svg, xml, cid):
    """Offset between drawio coordinates and svg coordinates, read from one top-level text cell."""
    g = re.search(rf'<mxCell [^>]*?\bid="{cid}".*?<mxGeometry [^>]*?x="([\d.]+)" y="([\d.]+)"', xml, re.S)
    a, b = cell_span(svg, cid)
    r = re.search(r'<rect x="([\d.]+)" y="([\d.]+)"', svg[a:b])
    return float(r.group(1)) - float(g.group(1)), float(r.group(2)) - float(g.group(2))


def add_legend(svg, xml, ref, box, text, label, ids):
    dx, dy = svg_origin(svg, xml, ref)
    bx, by, bw, bh = box
    tx, ty, tw, th = text
    svg_new = (f'<g><rect x="{bx + dx}" y="{by + dy}" width="{bw}" height="{bh}" rx="4" fill="#ffffff" '
               f'stroke="#000000" stroke-width="1.2" stroke-dasharray="{DASH}"/>'
               f'<text x="{tx + dx}" y="{ty + dy + th / 2 + 6}" font-family="Arial" font-size="17" fill="#000000">{label}</text></g>')
    svg = svg.replace("</g></svg>", svg_new + "</g></svg>", 1) if "</g></svg>" in svg else svg.replace("</svg>", svg_new + "</svg>")
    cells = (f'<mxCell id="{ids[0]}" value="" style="rounded=1;arcSize=10;html=1;fillColor=#FFFFFF;strokeColor=#000000;'
             f'dashed=1;dashPattern={DASH};" vertex="1" parent="1"><mxGeometry x="{bx}" y="{by}" width="{bw}" height="{bh}" as="geometry"/></mxCell>'
             f'<mxCell id="{ids[1]}" value="{html.escape(label)}" style="text;html=1;align=left;verticalAlign=middle;fontSize=17;fontFamily=Arial;" '
             f'vertex="1" parent="1"><mxGeometry x="{tx}" y="{ty}" width="{tw}" height="{th}" as="geometry"/></mxCell>')
    xml = xml.replace("</root>", cells + "</root>", 1)
    return svg, xml


def render(svg_path, png_path):
    w, h = (int(float(v)) for v in re.search(r'width="([\d.]+)px" height="([\d.]+)px"', svg_path.read_text()).groups())
    subprocess.run([str(CHROME), "--headless=new", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=1.5",
                    f"--window-size={w},{h}", f"--screenshot={png_path}", svg_path.as_uri()],
                   check=True, capture_output=True)


def main():
    (D / "goc").mkdir(exist_ok=True)
    for name in ("01-bfd", "02-dfd-context", "03-dfd-level0-6", "03-dfd-level0"):
        for ext in (".svg", ".png", ".drawio"):
            src = D / f"{name}{ext}"
            if src.exists() and not (D / "goc" / src.name).exists():
                shutil.copy2(src, D / "goc" / src.name)

    # BFD: chức năng chỉ có thiết kế thì viền nét đứt, nền xám; nhãn sai thì sửa theo mã.
    svg = (D / "goc/01-bfd.svg").read_text()
    xml = (D / "goc/01-bfd.drawio").read_text()
    designed = {"c20": "c21", "c29": "c30", "c140": "c141", "c146": "c147", "c149": "c150",
                "c155": "c156", "c158": "c159", "c161": "c162"}  # 1.5, 2.2, 7.7, 8.1, 8.2, 8.4, 8.5, 8.6
    for box, label in designed.items():
        svg = svg_edit(svg, box, dashed_box)
        svg = svg_edit(svg, label, grey_text)
        xml = drawio_edit(xml, box, style_add=f"dashed=1;dashPattern={DASH};fillColor={GREY_FILL};swimlaneFillColor={GREY_FILL};")
        xml = drawio_edit(xml, label, style_add=f"fontColor={GREY_TEXT};")
    for cid, text in {"c51": "Kiểm tra số đo trùng, số đo trước mốc đã xóa",
                      "c57": "Xóa số đo hết hạn theo bậc",
                      "c123": "Xem thời hạn lưu đang áp dụng",
                      "c153": "Công bố danh mục bên nhận dữ liệu"}.items():
        svg = svg_edit(svg, cid, relabel(text))
        xml = drawio_edit(xml, cid, value=text)
    svg, xml = add_legend(svg, xml, "c167", (550, 1866, 72, 46), (642, 1871, 700, 36),
                          "Chức năng thuộc lộ trình tiếp theo", ("fix1", "fix2"))
    (D / "01-bfd.svg").write_text(svg)
    (D / "01-bfd.drawio").write_text(xml)

    # DFD ngữ cảnh: bỏ luồng quản trị chưa có; luồng với TN06, TN15 là quy trình thủ công; thêm cảnh báo vận hành.
    svg = (D / "goc/02-dfd-context.svg").read_text()
    xml = (D / "goc/02-dfd-context.drawio").read_text()
    for cid, text in {"c28": "Cấu hình hệ thống", "c29": "Danh sách tài khoản",
                      "c38": "Đánh giá câu trả lời,<br/>cảnh báo vận hành"}.items():
        svg = svg_edit(svg, cid, relabel(text))
        xml = drawio_edit(xml, cid, value=text.replace("<br/>", "<br>"))
    for box in ("c15", "c16"):
        svg = svg_edit(svg, box, dashed_box)
        xml = drawio_edit(xml, box, style_add=f"dashed=1;dashPattern={DASH};fillColor={GREY_FILL};")
    for edge in ("c30", "c31", "c32", "c33"):
        svg = svg_edit(svg, edge, dashed_edge)
        xml = drawio_edit(xml, edge, style_add=f"dashed=1;dashPattern={DASH};")
    svg, xml = add_legend(svg, xml, "c52", (760, 2002, 48, 40), (820, 2008, 640, 28),
                          "Quy trình do con người thực hiện", ("fix1", "fix2"))
    (D / "02-dfd-context.svg").write_text(svg)
    (D / "02-dfd-context.drawio").write_text(xml)

    # DFD mức 0, trang 6: công cụ điện chờ đọc số theo phút ban đêm khi nhà để mức theo giờ.
    text = "Số liệu theo giờ, theo ngày, điện nền ban đêm"
    svg = svg_edit((D / "goc/03-dfd-level0-6.svg").read_text(), "c34", relabel(text))
    (D / "03-dfd-level0-6.svg").write_text(svg)
    xml = drawio_edit((D / "goc/03-dfd-level0.drawio").read_text(), "c34", page=5, value=text)
    (D / "03-dfd-level0.drawio").write_text(xml)

    for name in ("01-bfd", "02-dfd-context", "03-dfd-level0-6"):
        render(D / f"{name}.svg", D / f"{name}.png")
        print("đã dựng", name)


if __name__ == "__main__":
    main()
