# Thêm 02 slide cải tiến chặng 2 vào deck pitching, chép đúng hệ thiết kế của deck (Geist, thẻ F1F7EF, thẻ nhấn 278453).
#   uv run --with python-pptx --with cairosvg python them_slide_chang2.py <deck gốc> <deck ra>
import copy
import io
import re
import sys
from pathlib import Path

import cairosvg
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
LUCIDE = Path("/home/cuongpd/ptit_udu_s4u/wattprint-web/node_modules/.pnpm/"
              "lucide-react@1.70.0_@types+react@19.3.0_react@19.3.0/node_modules/lucide-react/dist/esm/icons")
INK, MUTED, GREEN, CARD, CHIP, LIME, WHITE = "16392C", "526B5E", "278453", "F1F7EF", "DFECDD", "C9EB88", "FFFFFF"
INSERT_AFTER = 4  # sau slide "Người dùng xem, hỏi và thử tiết kiệm"


def icon_png(name):
    src = (LUCIDE / f"{name}.mjs").read_text()
    alias = re.search(r"export \{ default \} from '\./([\w-]+)\.mjs'", src)
    if alias:  # tên cũ như trash-2 chỉ trỏ sang tên mới
        return icon_png(alias.group(1))
    body = ""
    for tag, attrs in re.findall(r'\[\s*"(\w+)",\s*\{(.*?)\}\s*\]', src, re.S):
        kv = {k: v for k, v in re.findall(r'(\w+):\s*"([^"]*)"', attrs) if k != "key"}
        body += f"<{tag} " + " ".join(f'{k}="{v}"' for k, v in kv.items()) + "/>"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 24 24" fill="none" '
           f'stroke="#{GREEN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')
    return io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=256, output_height=256))


def text(slide, x, y, w, h, s, size, color=INK, semibold=False, spacing=1.18, align="l"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    body = tf._txBody.find(qn("a:bodyPr"))
    for k in ("lIns", "tIns", "rIns", "bIns"):
        body.set(k, "0")
    face = "Geist SemiBold" if semibold else "Geist"
    for i, line in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set("algn", align)
        ln = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPts")).set("val", str(int(size * spacing * 100)))
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.color.rgb = __import__("pptx").dml.color.RGBColor.from_string(color)
        rPr = r._r.get_or_add_rPr()
        for tag, cs in (("a:latin", "0"), ("a:ea", "-122"), ("a:cs", "-120")):
            el = etree.SubElement(rPr, qn(tag))
            el.set("typeface", face)
            el.set("pitchFamily", "34")
            el.set("charset", cs)
    return box


def rrect(slide, x, y, w, h, fill, adj=6936):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = adj / 100000
    sh.fill.solid()
    sh.fill.fore_color.rgb = __import__("pptx").dml.color.RGBColor.from_string(fill)
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def chip(slide, x, y, icon, size=0.58):
    rrect(slide, x, y, size, size, CHIP, adj=50000)
    pad = size * 0.23
    slide.shapes.add_picture(icon_png(icon), Inches(x + pad), Inches(y + pad), Inches(size - 2 * pad), Inches(size - 2 * pad))


def frame(prs, src_slide, title, subtitle, footnote):
    s = prs.slides.add_slide(prs.slide_layouts[0])
    bg = src_slide._element.find(qn("p:cSld")).find(qn("p:bg"))
    if bg is not None:
        s._element.find(qn("p:cSld")).insert(0, copy.deepcopy(bg))
    text(s, 0.9, 0.4, 3.19, 0.34, "WattPrint", 21, semibold=True)
    for sh in src_slide.shapes:  # logo ở góc phải trên
        if sh.shape_type == 13 and Emu(sh.top).inches < 1:
            s.shapes.add_picture(io.BytesIO(sh.image.blob), sh.left, sh.top, sh.width, sh.height)
    text(s, 0.9, 1.17, 18.59, 1.38, title, 42, semibold=True)
    text(s, 0.9, 2.73, 18.57, 0.59, subtitle, 18, MUTED)
    text(s, 0.9, 10.4, 18.57, 0.22, footnote, 14.25, MUTED, spacing=1.1)
    return s


def slide_giai_phap(prs, src):
    s = frame(prs, src,
              "Dữ liệu điện theo giờ có thể lộ nếp sinh hoạt,\nnên WattPrint lưu ít, chia sẻ ít và cho người dùng tự xóa",
              "Cải tiến chặng 2 theo yêu cầu bảo vệ dữ liệu nếp sinh hoạt. Nhóm đối chiếu Luật Bảo vệ dữ liệu cá nhân [1] "
              "và Nghị định 356 [2] khi thiết kế.",
              "[1] Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15. [2] Nghị định 356/2025/NĐ-CP. [3] Murray et al., REFIT, "
              "Scientific Data, 2017. Số liệu đo trên WattPrint ngày 28/11/2026.")
    # thẻ nhấn: vì sao cần
    rrect(s, 0.9, 3.55, 5.5, 6.55, GREEN, adj=5000)
    chip(s, 1.19, 3.8, "eye", 0.62)
    text(s, 2.04, 3.9, 4.2, 0.39, "Vì sao cần", 24, WHITE, semibold=True)
    text(s, 1.19, 4.65, 4.9, 1.2, "03/04", 72, LIME, semibold=True)
    text(s, 1.19, 5.95, 4.9, 0.9, "nhà REFIT vẫn bị đoán giờ thức dậy\ntừ số điện theo giờ [3]", 18, WHITE)
    rrect(s, 1.19, 7.05, 4.9, 0.012, LIME, adj=0)
    text(s, 1.19, 7.25, 4.9, 1.0, "Số theo ngày không cho ra giờ thức, giờ ngủ, nhưng vẫn lộ ngày vắng nhà. "
         "Vì vậy cần cả giới hạn quyền xem và lệnh xóa.", 16.5, WHITE)
    text(s, 1.19, 8.6, 4.9, 0.27, "Nguyên tắc", 15, LIME, semibold=True)
    text(s, 1.19, 8.95, 4.9, 0.9, "Chi tiết chỉ cho chính nhà đó và chỉ giữ ngắn. Bên khác chỉ nhận số đã gộp.", 16.5, WHITE)
    cards = [
        ("database", "Giảm độ chi tiết lưu, chia sẻ", "30 ngày", "giữ số đo thô, thay vì 400 ngày",
         "Theo phút 90 ngày, theo giờ 400, theo ngày 800. AI mặc định chỉ thấy số theo ngày."),
        ("lock", "Giới hạn quyền truy cập", "02 mức xem", "đầy đủ hoặc chỉ theo ngày, mặc định theo ngày",
         "Người thân vào nhà bằng mã mời dùng một lần. Quản trị viên không đọc được dữ liệu điện của nhà nào."),
        ("trash-2", "Cho phép xóa lịch sử", "Mọi tầng", "số đo, tổng hợp, cảnh báo, dự báo",
         "Chủ nhà xóa số liệu trước một ngày hoặc xóa hết. Công tơ gửi lại lô cũ cũng bị từ chối."),
        ("globe", "Nêu rõ khi gọi dịch vụ ngoài", "03 mục đích", "đồng ý riêng cho Wappi, giọng nói và email",
         "Mọi lời gọi ra ngoài đi qua một cửa chung và được ghi nhật ký. Người dùng xem lại 30 ngày gần nhất."),
    ]
    for i, (icon, title, big, caption, body) in enumerate(cards):
        cx, cy = 6.65 + (i % 2) * 6.35, 3.55 + (i // 2) * 3.4
        rrect(s, cx, cy, 6.1, 3.15, CARD)
        chip(s, cx + 0.27, cy + 0.25, icon)
        text(s, cx + 1.06, cy + 0.36, 4.85, 0.37, title, 22.5, semibold=True)
        text(s, cx + 0.27, cy + 1.0, 5.6, 0.69, big, 42, GREEN, semibold=True)
        text(s, cx + 0.27, cy + 1.72, 5.6, 0.3, caption, 16.5, MUTED)
        text(s, cx + 0.27, cy + 2.15, 5.6, 0.9, body, 18)
    return s


def slide_minh_chung(prs, src):
    s = frame(prs, src,
              "Minh chứng: sơ đồ luồng dữ liệu, màn hình quyền riêng tư\nvà thử phân quyền trên hệ thống đang chạy",
              "Mọi giới hạn nằm ở máy chủ và database, nên nhóm thử được bằng API thật thay vì chỉ nhìn giao diện.",
              "[1] OWASP API Security Top 10, 2023. [2] OWASP Top 10 for LLM Applications, 2025. [3] Deng et al., "
              "LINDDUN, 2011.")
    xs, w, top, h = (0.9, 7.03, 13.16), 5.93, 3.55, 4.9
    # sơ đồ
    rrect(s, xs[0], top, w, h, CARD)
    chip(s, xs[0] + 0.27, top + 0.25, "workflow")
    text(s, xs[0] + 1.06, top + 0.36, 4.6, 0.37, "Sơ đồ luồng dữ liệu", 22.5, semibold=True)
    img = REPORT / "so-do-nhom/03-dfd-level0-6.png"
    pic = s.shapes.add_picture(str(img), Inches(xs[0] + 0.27), Inches(top + 1.05), width=Inches(w - 0.54))
    text(s, xs[0] + 0.27, top + 1.05 + Emu(pic.height).inches + 0.25, w - 0.54, 1.6,
         "BFD, DFD ngữ cảnh, 08 DFD mức 0 và 45 DFD mức 1. Khung đỏ đánh dấu bên xử lý ở nước ngoài, "
         "nơi dữ liệu rời WattPrint.", 18)
    # màn hình
    rrect(s, xs[1], top, w, h, CARD)
    chip(s, xs[1] + 0.27, top + 0.25, "layout-dashboard")
    text(s, xs[1] + 1.06, top + 0.36, 4.6, 0.37, "Màn hình quyền riêng tư", 22.5, semibold=True)
    pic = s.shapes.add_picture(str(REPORT / "hinh/ui-ai-xem-duoc.png"), Inches(xs[1] + 0.27), Inches(top + 1.05),
                               width=Inches(w - 0.54))
    text(s, xs[1] + 0.27, top + 1.05 + Emu(pic.height).inches + 0.25, w - 0.54, 1.6,
         "05 khối trên một trang: đang giữ gì, ai xem được, gửi ra ngoài, xóa, AI dùng dữ liệu thế nào. "
         "Hộp đồng ý hiện trước lần gửi đầu tiên.", 18)
    # thử phân quyền
    rrect(s, xs[2], top, w, h, CARD)
    chip(s, xs[2] + 0.27, top + 0.25, "shield-check")
    text(s, xs[2] + 1.06, top + 0.36, 4.6, 0.37, "Thử phân quyền", 22.5, semibold=True)
    text(s, xs[2] + 0.27, top + 1.0, w - 0.54, 0.69, "57 thao tác", 42, GREEN, semibold=True)
    text(s, xs[2] + 0.27, top + 1.72, w - 0.54, 0.3, "API thử với 07 loại người dùng, khớp mọi ô", 16.5, MUTED)
    text(s, xs[2] + 0.27, top + 2.25, w - 0.54, 0.69, "06 ca", 42, GREEN, semibold=True)
    text(s, xs[2] + 0.27, top + 2.97, w - 0.54, 0.3, "ở mức database đều đạt", 16.5, MUTED)
    text(s, xs[2] + 0.27, top + 3.55, w - 0.54, 1.0,
         "Thêm thao tác API mới mà chưa ghi mã mong đợi thì test báo đỏ.", 18)
    # thẻ nhấn: tấn công thử
    rrect(s, 0.9, 8.7, 18.19, 1.45, GREEN, adj=12000)
    chip(s, 1.19, 8.95, "shield-alert", 0.62)
    text(s, 2.04, 8.98, 8.6, 0.39, "Tấn công thử theo OWASP và LINDDUN", 24, WHITE, semibold=True)
    text(s, 2.04, 9.45, 8.6, 0.55, "Không kịch bản nào đọc được dữ liệu của nhà khác\nhay vượt mức xem đã cấp [1][2][3]",
         16.5, LIME, semibold=True)
    stats = [("34", "kịch bản đã thử"), ("04", "lỗ hổng tìm ra, đã vá"), ("0", "kịch bản đọc được dữ liệu nhà khác")]
    for i, (num, label) in enumerate(stats):
        x = 10.6 + i * 2.85
        if i:
            rrect(s, x - 0.2, 8.98, 0.012, 0.95, LIME, adj=0)
        text(s, x, 8.88, 2.65, 0.62, num, 36, WHITE, semibold=True)
        text(s, x, 9.55, 2.65, 0.5, label, 15, LIME)
    return s


def main():
    src_path, out_path = sys.argv[1], sys.argv[2]
    prs = Presentation(src_path)
    ref = prs.slides[6]  # slide có thẻ, logo, chân trang chuẩn
    a = slide_giai_phap(prs, ref)
    b = slide_minh_chung(prs, ref)
    ids = prs.slides._sldIdLst
    new = [ids[-2], ids[-1]]
    for el in new:
        ids.remove(el)
    for k, el in enumerate(new):
        ids.insert(INSERT_AFTER + k, el)
    prs.save(out_path)
    print("đã ghi", out_path, "số slide", len(prs.slides))


if __name__ == "__main__":
    main()
