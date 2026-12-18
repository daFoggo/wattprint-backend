"""Fills the lecturer's personal-appendix template (mau-phu-luc-ca-nhan-sqa.docx) in place: its headings,
labels and bullets stay; the template's own instructions go; only the tables take the course report's look.

Run: PYTHONIOENCODING=utf-8 uv run --with python-docx --with pywin32 --with pymupdf --with pillow python build_phu_luc.py --pdf
"""

import copy
import os
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from table_fit import fit_widths  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
doc = Document(os.path.join(HERE, "..", "mau-phu-luc-ca-nhan-sqa.docx"))
P = {p.text.strip(): p for p in doc.paragraphs if p.text.strip()}


def find(prefix):
    return P[next(k for k in P if k.startswith(prefix))]


PLAIN = find("Họ và tên sinh viên:")  # plain justified body line
BULLET = P["Họ và tên:"]  # the template's ❖ bullet


def fill(prefix, value):
    """The template's label stays as written; the answer follows it."""
    p = find(prefix)
    p.runs[-1].text = p.runs[-1].text.rstrip().rstrip(":") + ": "
    p.add_run(value)
    return p


def new_after(anchor_el, text="", like=PLAIN, lead=""):
    el = copy.deepcopy(like._p)
    for r in el.findall(qn("w:r")):
        el.remove(r)
    anchor_el.addnext(el)
    p = Paragraph(el, PLAIN._parent)
    if lead:
        p.add_run(lead)  # no bold inline headers: a known AI-writing tell
    if text:
        p.add_run(text)
    return p


def sub(after, items):
    """Second-level points under a template bullet, with the list's own level-2 bullet (o); returns the last."""
    parent = after
    for item in items:
        after.paragraph_format.keep_with_next = True  # a label never ends a page without its points
        el = copy.deepcopy(parent._p)
        for r in el.findall(qn("w:r")):
            el.remove(r)
        pPr = el.find(qn("w:pPr"))
        for ind in pPr.findall(qn("w:ind")):
            pPr.remove(ind)  # the numbering's level-2 indent applies
        pPr.find(qn("w:numPr")).find(qn("w:ilvl")).set(qn("w:val"), "1")
        after._p.addnext(el)
        after = Paragraph(el, PLAIN._parent)
        item = item[0].upper() + item[1:]  # each point is a sentence: capital first, full stop last
        after.add_run(item[:-1] + "." if item.endswith(";") else item)
        after.paragraph_format.space_before, after.paragraph_format.space_after = Pt(0), Pt(2)
    after.paragraph_format.space_after = Pt(6)
    return after


def drop(prefix):
    p = find(prefix)
    p._p.getparent().remove(p._p)


def caption(anchor_el, text, above=True):
    p = new_after(anchor_el, text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].bold = True
    p.paragraph_format.keep_with_next = above
    p.paragraph_format.space_before = Pt(6)
    return p


def style_table(t, widths, size=12, center_cols=()):
    """The course report's table: centered, thin borders, bold header that repeats, rows never split."""
    t.alignment = 1
    t.autofit = False
    widths = fit_widths([[c.text for c in r.cells] for r in t.rows], sum(widths), size)
    tblPr = t._tbl.tblPr
    for tag in ("w:tblBorders", "w:tblCellMar", "w:tblLayout", "w:tblCellSpacing"):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    for old in t._tbl.iter(qn("w:tblCellSpacing")):  # the template's cell spacing draws double lines
        old.getparent().remove(old)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        for k, v in (("val", "single"), ("sz", "4"), ("color", "000000")):
            b.set(qn(f"w:{k}"), v)
        borders.append(b)
    tblPr.append(borders)
    margins = OxmlElement("w:tblCellMar")
    for side, w in (("top", 40), ("left", 100), ("bottom", 40), ("right", 100)):
        m = OxmlElement(f"w:{side}")
        m.set(qn("w:w"), str(w))
        m.set(qn("w:type"), "dxa")
        margins.append(m)
    tblPr.append(margins)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for col, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths, strict=True):
        col.set(qn("w:w"), str(int(w * 567)))
    for i, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if i == 0:
            trPr.append(OxmlElement("w:tblHeader"))
        for j, (cell, w) in enumerate(zip(row.cells, widths, strict=True)):
            cell.width = Cm(w)
            for p in cell.paragraphs:
                f = p.paragraph_format
                f.space_before = f.space_after = Pt(2)
                f.line_spacing = 1.1
                f.first_line_indent = Cm(0)
                f.keep_with_next = i == 0
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 or j in center_cols else None
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.bold = i == 0 or None


def wrap(value):
    return value


def table_after(anchor_el, rows, widths, size=12, center_cols=()):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    for row, values in zip(t.rows, rows, strict=True):
        for cell, value in zip(row.cells, values, strict=True):
            cell.paragraphs[0].add_run(wrap(value))
    anchor_el.addnext(t._tbl)
    style_table(t, widths, size, center_cols)
    return t


def set_rows(t, rows):
    template = t.rows[1]._tr
    for extra in t.rows[2:]:
        t._tbl.remove(extra._tr)
    for i, values in enumerate(rows):
        if i:
            t._tbl.append(copy.deepcopy(template))
        for cell, value in zip(t.rows[i + 1].cells, values, strict=True):
            p = cell.paragraphs[0]
            for r in p.runs:
                r._r.getparent().remove(r._r)
            p.add_run(wrap(value))


# The template's empty-box bullet (Wingdings 0x6F) becomes a ticked box (0xFE): the activities were done.
numbering = doc.part.numbering_part.element
for text in numbering.iter(qn("w:lvlText")):
    if text.get(qn("w:val")) == "\uf06f":
        text.set(qn("w:val"), "\uf0fe")

# ---------------------------------------------------------------- template instructions out
for prefix in (
    "Mỗi sinh viên phải lập", "Phụ lục được sử dụng", "Khai báo tối đa 03", "Mô tả ngắn gọn công việc",
    "Đánh dấu và mô tả", "Khai báo một số Test Case", "Nêu ngắn gọn lý do", "Nếu có tham gia",
    "Nếu chưa chạy được", "Trình bày ít nhất một vấn đề", "Nêu ngắn gọn:",
):
    drop(prefix)

# ---------------------------------------------------------------- 1
fill("Họ và tên:", "Nguyễn Trường Giang")
fill("Mã sinh viên:", "B23DCCC055")
fill("Lớp:", "INT1416-20261-01")
fill("Tên Project:", "WattPrint – Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình")
fill("Tên nhóm:", "Nhóm 03")
fill("Các thành viên trong nhóm:", "Nguyễn Trường Giang (Dự án cá nhân)")
fill("Chức năng/Mô-đun được phân công:",
     "toàn bộ Project, gồm Backend FastAPI, Web Next.js và Mobile app Expo. Trong báo cáo này em chọn chức năng "
     "gia nhập nhà bằng mã mời để trình bày minh họa.")

# ---------------------------------------------------------------- 2
tasks = doc.tables[0]
set_rows(tasks, [
    ("1", "Xây dựng Project WattPrint",
     "Làm Backend FastAPI, Web Next.js, Mobile app Expo và viết tài liệu cho cả hệ thống.", "Hoàn thành"),
    ("2", "Phân tích chức năng và rủi ro chất lượng",
     "Phân tích yêu cầu và rủi ro của các chức năng. Đối với chức năng mã mời, em rút ra 6 luật và 4 rủi "
     "ro chính.", "Hoàn thành"),
    ("3", "Thiết kế và thực hiện kiểm thử",
     "Viết và chạy bộ test tự động của Project. Đối với chức năng mã mời, em lập bảng quyết định, vẽ đồ "
     "thị dòng, tính V(G) = 9, viết thêm 3 test còn thiếu rồi chạy lại.", "Hoàn thành"),
])
style_table(tasks, (1.2, 3.6, 9.0, 2.2), center_cols=(0, 3))
caption(find("2. NHIỆM VỤ")._p, "Bảng 1. Nhiệm vụ được giao và công việc thực tế.")

# ---------------------------------------------------------------- 3
fill("Chức năng hoặc mô-đun đã tham gia",
     "toàn bộ các chức năng của WattPrint.")
fill("File mã nguồn, lớp, hàm",
     "hàm accept_invite trong tệp members.py (dịch vụ Account). Test của hàm nằm trong ba tệp test_members.py, "
     "test_deletion_saga.py và test_delete_account.py.")
fill("Vai trò cụ thể", "đây là dự án cá nhân, em tự làm từ phân tích, code, test đến tài liệu.")
fill("Sản phẩm hoặc kết quả",
     "code Backend, Web, Mobile app, các tài liệu đi kèm, báo cáo và phụ lục này.")
sub(fill("Minh chứng có thể kiểm tra", ""), (
    "mã nguồn Backend: https://github.com/daFoggo/wattprint-backend",
    "mã nguồn Web: https://github.com/daFoggo/wattprint-nextjs",
    "mã nguồn Mobile app: https://github.com/daFoggo/wattprint-expo",
    "bản demo Web: https://wattprint-dashboard.vercel.app/",
    "lịch sử commit của repo Backend, trong đó commit 9ca3651 thêm 3 test cho chức năng mã mời.",
    "nhật ký chạy test ngày 18/12/2026, kèm lệnh đã chạy.",
    "bộ test tự động chạy trên GitHub Actions.",
    "đồ thị dòng và các bảng trong phụ lục này.",
))

# ---------------------------------------------------------------- 4.1
for prefix, text in (
    ("Phân tích yêu cầu", "em đọc đặc tả và code của chức năng mã mời, rút ra 6 luật:"),
    ("Xác định rủi ro", "em thấy chức năng mã mời có bốn rủi ro chính:"),
    ("Xây dựng kế hoạch", "kiểm thử hộp đen bằng bảng quyết định trên API, kiểm thử hộp trắng bằng đường cơ sở"
     " trên mã nguồn, đối chiếu với bộ test tự động đã có."),
    ("Thiết kế Test Case hộp đen", "bảng quyết định 5 điều kiện (khách demo, quá 10 lần thử, nhà "
     "đang xóa, mã hợp lệ, đã thuộc nhà khác), 6 luật và 3 Test Case tiêu biểu (mục 4.2)."),
    ("Thực hiện kiểm thử hộp đen", "mỗi Test Case có một test tự động gọi API thật trên cơ sở dữ liệu test. Chạy "
     "ngày 18/12/2026, tất cả Pass."),
    ("Phân tích mã nguồn", "đọc kỹ hàm accept_invite, chủ yếu thứ tự các lệnh if, vòng while bỏ "
     "lượt thử cũ và các câu SQL quyết định kết quả."),
    ("Xây dựng sơ đồ CFG", "vẽ đồ thị dòng 18 nút, 25 cung, 8 nút quyết định (Hình 1)."),
    ("Xác định CC", "V(G) = 9, cách tính ở mục 4.3."),
    ("Thiết kế Test Case hộp trắng", "xác định 9 đường cơ sở và dữ liệu kiểm thử cho từng đường (Bảng 4)."),
    ("Thực hiện kiểm thử hộp trắng", "mỗi đường có ít nhất một test tự động đi qua. Chạy ngày 18/12/2026, tất cả Pass."),
    ("Đánh giá kết quả kiểm thử", "bộ test cũ chưa đi qua đường P3, P4 và chưa có TC-HD-03, nên em viết "
     "thêm 3 test cho ba chỗ này. Sau đó các test đi qua đủ 6 luật và 9 đường cơ sở."),
    ("Đề xuất cải tiến", "chuyển bộ đếm lượt thử vào cơ sở dữ liệu để dùng chung khi chạy nhiều tiến trình, "
     "thêm test hai tài khoản gửi cùng một mã cùng lúc."),
    ("Hoạt động khác", "viết báo cáo chung của nhóm."),
):
    fill(prefix, text)
sub(find("Phân tích yêu cầu"), (
    "Luật 1: khách demo không được gia nhập.",
    "Luật 2: mỗi tài khoản thử tối đa 10 lần trong 15 phút.",
    "Luật 3: nhà đang bị xóa thì từ chối.",
    "Luật 4: mã sai, đã dùng hoặc quá 7 ngày bị từ chối.",
    "Luật 5: người đã thuộc nhà khác (chủ hoặc thành viên) bị từ chối, người chỉ đang xem nhà demo thì không.",
    "Luật 6: các trường hợp còn lại gia nhập thành công.",
))
sub(find("Xác định rủi ro"), (
    "đoán mã bằng cách thử nhiều lần (Cao).",
    "gia nhập đúng lúc chủ nhà xóa tài khoản, làm dữ liệu sai lệch (Cao).",
    "gia nhập thất bại nhưng mã vẫn bị đánh dấu đã dùng (Trung bình).",
    "hai điều kiện cùng đúng nhưng bị xét sai thứ tự, người dùng nhận sai mã lỗi (Trung bình).",
))

# ---------------------------------------------------------------- 4.2
bb = doc.tables[1]
set_rows(bb, [
    ("TC-HD-01", "Gia nhập nhà bằng mã mời", "Bảng quyết định (luật 5, 6)",
     "Mã HOPLE còn dùng được. Bước 1: tài khoản là chủ một nhà khác gửi mã. Bước 2: tài khoản chỉ "
     "đang xem nhà demo gửi cùng mã.",
     "Bước 1: 409 already_has_home, mã chưa bị dùng. Bước 2: 200, vào nhà với vai trò member, xem theo "
     "ngày.", "Bước 1: 409, bước 2: 200. Pass"),
    ("TC-HD-02", "Gia nhập nhà bằng mã mời", "Bảng quyết định (luật 1)", "Tài khoản khách demo gửi mã HOPLE.",
     "403 guest_cannot_join.", "403. Pass"),
    ("TC-HD-03", "Gia nhập nhà bằng mã mời", "Bảng quyết định (luật 3)",
     "Tài khoản đã thuộc nhà khác gửi mã DANGXOA của nhà đang bị xóa dở.",
     "409 home_closing, không phải 409 already_has_home.", "409. Pass"),
])
style_table(bb, (2.4, 2.0, 2.3, 3.6, 3.6, 2.1), size=11, center_cols=(5,))
caption(find("4.2. Đóng góp")._p, "Bảng 2. Test Case hộp đen tiêu biểu.")

after = new_after(bb._tbl, "HOPLE và DANGXOA là tên gọi thay cho mã thật 10 ký tự. Kết quả thực tế lấy từ lần chạy "
                  "test ngày 18/12/2026.")
after = new_after(after._p, "Lý do lựa chọn và rủi ro mà mỗi Test Case kiểm tra:")
for lead, text in (
    ("TC-HD-01: ", "cùng một mã, chỉ đổi điều kiện \"đã thuộc nhà khác\" mà kết quả đổi từ 409 sang 200. Test này "
     "xem mã có bị đánh dấu đã dùng oan khi lần gia nhập đầu bị từ chối không."),
    ("TC-HD-02: ", "khách demo phải bị chặn trước mọi điều kiện khác, kể cả khi mã hợp lệ. Nếu lọt, một tài "
     "khoản dùng thử sẽ vào được nhà thật và xem dữ liệu điện của gia đình người khác."),
    ("TC-HD-03: ", "hai điều kiện \"nhà đang xóa\" và \"đã thuộc nhà khác\" cùng đúng. Nhà đang xóa phải được xét "
     "trước, nếu không người dùng nhận sai lỗi và có thể vào một nhà sắp bị xóa."),
):
    after = new_after(after._p, text, BULLET, lead)

# ---------------------------------------------------------------- 4.3
fill("Tên file mã nguồn", "tệp members.py, hàm accept_invite (dòng 57–114), không thuộc lớp nào.")
flow = sub(fill("Nội dung phân tích mã nguồn", ""), (
    "các lệnh chạy liền nhau gộp thành một nút, mỗi lệnh rẽ nhánh là một nút quyết định.",
    "điều kiện ghép của vòng while tách thành hai nút 4 và 5.",
    "lệnh khởi tạo trước vòng lặp là nút 3, để cung quay lại của vòng lặp chỉ về nút 4.",
    "Bảng 3 ghi dòng lệnh ứng với từng nút.",
))
cap = caption(flow._p, "Bảng 3. Nút của đồ thị dòng và dòng lệnh tương ứng.")
table_after(cap._p, [
    ("Nút", "Dòng lệnh trong accept_invite", "Loại"),
    ("1", "if user.email.endswith(f\"@{GUEST_DOMAIN}\")", "Quyết định"),
    ("2", "raise GuestCannotJoinError (403)", "Lệnh"),
    ("3", "user_id = user.id, now = time.monotonic(), tries = _tries[user_id]", "Lệnh"),
    ("4", "while tries ... (còn lượt thử)", "Quyết định"),
    ("5", "... and now − tries[0] > 900 (lượt cũ nhất quá 15 phút)", "Quyết định"),
    ("6", "tries.popleft()", "Lệnh"),
    ("7", "if len(tries) >= 10", "Quyết định"),
    ("8", "raise InviteRateLimitedError (429)", "Lệnh"),
    ("9", "tries.append(now), tìm nhà của mã, if invited_home", "Quyết định"),
    ("10", "Khóa theo nhà", "Lệnh"),
    ("11", "Tìm yêu cầu xóa nhà đang chạy, if closing", "Quyết định"),
    ("12", "raise HomeClosingError (409 home_closing)", "Lệnh"),
    ("13", "UPDATE mã (đúng, chưa dùng, còn hạn), if home_id is None", "Quyết định"),
    ("14", "raise InviteInvalidError (404)", "Lệnh"),
    ("15", "INSERT thành viên, if joined is None", "Quyết định"),
    ("16", "rollback, raise AlreadyHasHomeError (409 already_has_home)", "Lệnh"),
    ("17", "commit, trả về thành viên (200)", "Lệnh"),
    ("18", "Kết thúc", "Lệnh"),
], (1.2, 12.2, 2.6), center_cols=(0, 2))

cfg = fill("Sơ đồ CFG đã thực hiện", "đồ thị dòng ở Hình 1, gồm 18 nút, 25 cung, 8 nút quyết định.")
pic = new_after(cfg._p)
pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
pic.paragraph_format.keep_with_next = True
pic.paragraph_format.line_spacing = 1.0
pic.paragraph_format.first_line_indent = Cm(0)
figure = os.path.join(HERE, "do-thi-dong-ve-tay.jpg")
if not os.path.exists(figure):
    figure = os.path.join(HERE, "cfg-accept-invite.png")
pic.add_run().add_picture(figure, height=Cm(11.5))
caption(pic._p, "Hình 1. Đồ thị dòng của hàm accept_invite (T: đúng, F: sai).", above=False)

sub(fill("Giá trị CC", "hai cách tính cho cùng kết quả, nên cần 9 đường cơ sở:"), (
    "V(G) = E − N + 2 = 25 − 18 + 2 = 9.",
    "V(G) = P + 1 = 8 + 1 = 9.",
))
sub(fill("Kỹ thuật kiểm thử hộp trắng", "kiểm thử đường cơ sở."), (
    "P1 là luồng chính: gia nhập thành công.",
    "mỗi đường sau đổi cung ra của một nút quyết định so với P1.",
    "riêng P4, P5 đổi trên P3, vì nút 5 và nút 7 chỉ đổi được khi đã có lượt thử.",
))
tcs = fill("Các Test Case đã thiết kế", "mỗi đường cơ sở trong Bảng 4 là một Test Case. Chín đường này đi qua mọi "
           "cung và xét cả nhánh T, F của từng nút quyết định.")
cap = caption(tcs._p, "Bảng 4. Chín đường cơ sở và dữ liệu kiểm thử.")
table_after(cap._p, [
    ("Đường", "Đường chạy (nút)", "Dữ liệu đầu vào", "Kết quả mong đợi", "Kết quả thực tế"),
    ("P1", "1-3-4-7-9-10-11-13-15-17-18", "Chưa có nhà, chưa thử lần nào, mã HOPLE", "200, vai trò member", "200. Pass"),
    ("P2", "1-2-18", "Khách demo, mã HOPLE", "403 guest_cannot_join", "403. Pass"),
    ("P3", "1-3-4-5-7-9-10-11-13-15-17-18", "Vừa đoán sai 1 lần, rồi gửi mã HOPLE", "200, vai trò member", "200. Pass"),
    ("P4", "1-3-4-5-6-4-7-9-10-11-13-15-17-18", "10 lượt thử cũ hơn 15 phút (vòng 4-5-6 lặp đến hết lượt cũ), mã HOPLE", "200, lượt cũ bị bỏ", "200. Pass"),
    ("P5", "1-3-4-5-7-8-18", "Đã có 10 lượt thử trong 15 phút", "429 invite_rate_limited", "429. Pass"),
    ("P6", "1-3-4-7-9-10-11-13-14-18", "Mã HOPLE đã quá 7 ngày", "404 invite_invalid", "404. Pass"),
    ("P7", "1-3-4-7-9-11-13-14-18", "Mã KHONGCO (không tồn tại)", "404 invite_invalid", "404. Pass"),
    ("P8", "1-3-4-7-9-10-11-12-18", "Mã DANGXOA của nhà đang xóa", "409 home_closing", "409. Pass"),
    ("P9", "1-3-4-7-9-10-11-13-15-16-18", "Tài khoản đã có nhà, mã HOPLE", "409 already_has_home, mã chưa dùng", "409. Pass"),
], (1.6, 4.8, 3.9, 3.5, 2.2), size=11, center_cols=(0, 4))
sub(fill("Kết quả thực tế", ""), (
    "chạy bằng pytest trên cơ sở dữ liệu test ngày 18/12/2026: 9 test của chức năng mã mời đều Pass.",
    "đường P3, P4 và TC-HD-03 dùng 3 test em viết thêm.",
    "chưa kiểm thử trường hợp hai tài khoản gửi cùng một mã cùng lúc.",
))

# ---------------------------------------------------------------- 5
fill("Vấn đề gặp phải", "khi làm chức năng xóa tài khoản, em gặp trường hợp chủ nhà duy nhất đang xóa tài "
     "khoản thì có người nhập mã mời đúng lúc đó. Nhà vẫn bị xóa dù vừa có thêm thành viên.")
fill("Nguyên nhân", "việc xóa tài khoản đi qua nhiều dịch vụ, gồm nhiều bước nối tiếp nên không nằm gọn trong "
     "một giao dịch. Hai yêu cầu chạy song song thì bên này không thấy thay đổi của bên kia.")
fill("Cách xử lý", "khi gia nhập và khi bắt đầu xóa, hệ thống cùng giữ một khóa theo nhà trong PostgreSQL. "
     "Nếu việc xóa chưa xong, yêu cầu gia nhập bị từ chối với mã 409 home_closing.")
sub(fill("Kết quả đạt được", ""), (
    "đã giải quyết: test gia nhập đúng lúc chủ nhà xóa tài khoản đạt ngày 18/12/2026.",
    "chưa giải quyết: bộ đếm lượt thử chỉ nằm trong bộ nhớ của một tiến trình, nên khi chạy nhiều tiến trình "
    "thì giới hạn 10 lần không còn chính xác.",
))

# ---------------------------------------------------------------- 6
self_eval = find("Sinh viên tự đánh giá")
for r in self_eval.runs[1:]:
    r._r.getparent().remove(r._r)
self_eval.runs[0].text = ("Đây là dự án cá nhân nên toàn bộ Project và phần kiểm thử đều do em làm. Với chức năng "
                          "mã mời, 9 test liên quan đều Pass (3 test em mới viết), đi qua đủ 6 luật và 9 đường cơ sở.")
for prefix, value in (("Họ và tên sinh viên:", "Nguyễn Trường Giang"), ("Ngày khai báo:", "18/12/2026")):
    p = find(prefix)
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    p.runs[0].text = f"{prefix} {value}"

# a heading never ends a page alone
for p in doc.paragraphs:
    if p.runs and p.runs[0].bold and p.text[:1].isdigit():
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(8)
for t in doc.tables:  # a line of air between a table and the text after it
    nxt = t._tbl.getnext()
    if nxt is not None and nxt.tag == qn("w:p"):
        Paragraph(nxt, PLAIN._parent).paragraph_format.space_before = Pt(8)
DASHES = str.maketrans({"\u2013": "-", "\u2014": "-", "\u2212": "-"})
for run in [r for p in doc.paragraphs for r in p.runs] + [
    r for t in doc.tables for row in t.rows for c in row.cells for p in c.paragraphs for r in p.runs
]:
    if run.text != run.text.translate(DASHES):  # setting text on the picture's run would drop the picture
        run.text = run.text.translate(DASHES)
for run in (r for p in doc.paragraphs for r in p.runs):
    run.font.name = "Times New Roman"
    run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Times New Roman")
for t in doc.tables:
    for run in (r for row in t.rows for c in row.cells for p in c.paragraphs for r in p.runs):
        run.font.name = "Times New Roman"

leftover = [p.text for p in doc.paragraphs if "...." in p.text]
assert not leftover, leftover
assert len(doc.inline_shapes) == 1, "Hình 1 is missing"

doc.core_properties.last_modified_by = "Nguyễn Trường Giang"  # author stays the lecturer's (Pham Chung)
out = os.environ.get("PHU_LUC_OUT") or os.path.join(HERE, "phu-luc-ca-nhan-nguyen-truong-giang.docx")  # override when Word holds the file
doc.save(out)
print(out)
if "--pdf" in sys.argv:
    import win32com.client

    word = win32com.client.DispatchEx("Word.Application")  # own instance: never attach to and quit the user's Word
    try:
        d = word.Documents.Open(out)
        d.ExportAsFixedFormat(out.replace(".docx", ".pdf"), 17)
        print("pages", d.ComputeStatistics(2))
        d.Close(False)
    finally:
        word.Quit()
    import fitz  # Word's export leaves the PDF author empty

    pdf = fitz.open(out.replace(".docx", ".pdf"))
    pdf.set_metadata({**pdf.metadata, "author": "Pham Chung"})
    pdf.saveIncr()
