"""Fills the lecturer's personal-appendix template (mau-phu-luc-ca-nhan-sqa.docx) in place: its headings,
labels and bullets stay; the template's own instructions go; only the tables take the course report's look.

Run: PYTHONIOENCODING=utf-8 uv run --with python-docx --with pywin32 python build_phu_luc.py --pdf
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
        p.add_run(lead).bold = True
    if text:
        p.add_run(text)
    return p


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
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 or j in center_cols else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.bold = i == 0 or None


def wrap(value):
    return value.replace("_", "_\u200b")  # long test names wrap at _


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
fill("Các thành viên trong nhóm:", "Nguyễn Trường Giang (nhóm có một thành viên)")
fill("Chức năng/Mô-đun được phân công:",
     "toàn bộ Project (backend FastAPI, web Next.js, app Expo). Chức năng chọn để kiểm thử là gia nhập hộ gia "
     "đình bằng mã mời, thuộc dịch vụ Account.")

# ---------------------------------------------------------------- 2
tasks = doc.tables[0]
set_rows(tasks, [
    ("1", "Xây dựng Project WattPrint",
     "Phân tích, thiết kế và lập trình backend FastAPI (các dịch vụ Account, Core, Copilot...), web Next.js và "
     "app Expo; viết tài liệu nghiệp vụ và tài liệu hệ thống của từng repo.", "Hoàn thành"),
    ("2", "Phân tích chức năng và rủi ro chất lượng",
     "Chọn chức năng gia nhập hộ bằng mã mời; rút 6 quy tắc R1–R6 từ tài liệu nghiệp vụ 01-NV-10, 02-NV-03, "
     "02-NV-04 và mã nguồn; xác định 3 rủi ro chất lượng.", "Hoàn thành"),
    ("3", "Thiết kế và thực hiện kiểm thử hộp đen, hộp trắng",
     "Lập bảng quyết định 6 luật và Test Case hộp đen; vẽ đồ thị dòng hàm accept_invite, tính V(G) = 9, lập "
     "9 đường cơ sở; viết thêm 3 test cho các luồng chưa có test; chạy 12 test tự động: 12/12 đạt.", "Hoàn thành"),
])
style_table(tasks, (1.2, 3.6, 9.0, 2.2), center_cols=(0, 3))
caption(find("2. NHIỆM VỤ")._p, "Bảng 1. Nhiệm vụ được giao và công việc thực tế.")

# ---------------------------------------------------------------- 3
fill("Chức năng hoặc mô-đun đã tham gia",
     "toàn bộ các chức năng của WattPrint; trong môn này là chức năng gia nhập hộ bằng mã mời.")
fill("File mã nguồn, lớp, hàm",
     "services/account/account_service/services/members.py, hàm accept_invite (dòng 57–114), gọi qua route "
     "POST /api/v1/homes/invites/accept; test trong services/account/tests/test_members.py và test_deletion_saga.py.")
fill("Vai trò cụ thể", "thành viên duy nhất của nhóm: phân tích, thiết kế, lập trình, kiểm thử và viết tài liệu.")
fill("Sản phẩm hoặc kết quả",
     "ba repo wattprint-fastapi, wattprint-nextjs, wattprint-expo; tài liệu nghiệp vụ trong docs/business; báo "
     "cáo và phụ lục của môn học trong docs/course/sqa.")
fill("Minh chứng có thể kiểm tra",
     "lịch sử commit Git của ba repo; nhật ký chạy test docs/course/sqa/phu-luc/ket-qua-chay-test.txt (12/12 "
     "đạt, ngày 18/12/2026); bộ test tự động chạy trên GitHub Actions; đồ thị dòng và các bảng trong phụ lục này.")

# ---------------------------------------------------------------- 4.1
for prefix, text in (
    ("Phân tích yêu cầu", "đọc tài liệu nghiệp vụ và mã nguồn, rút ra 6 quy tắc của chức năng mã mời: khách demo "
     "không được gia nhập (R1); tối đa 10 lần thử trong 15 phút (R2); nhà đang xóa thì từ chối (R3); mã sai, đã "
     "dùng hoặc quá 7 ngày bị từ chối (R4); người đã có nhà bị từ chối (R5); còn lại gia nhập thành công (R6)."),
    ("Xác định rủi ro", "đoán mã thử-sai nhiều lần (ưu tiên Cao); gia nhập đúng lúc chủ nhà xóa tài khoản làm dữ "
     "liệu lệch (Cao); gia nhập thất bại nhưng mã vẫn bị đánh dấu đã dùng (Trung bình)."),
    ("Xây dựng kế hoạch", "kiểm thử hộp đen bằng bảng quyết định trên API, kiểm thử hộp trắng bằng đường thi hành "
     "cơ sở trên hàm accept_invite, đối chiếu với bộ test tự động đã có."),
    ("Thiết kế Test Case hộp đen", "bảng quyết định 5 điều kiện, 6 luật và 3 Test Case tiêu biểu (mục 4.2)."),
    ("Thực hiện kiểm thử hộp đen", "mỗi Test Case có một test tự động gọi API thật trên cơ sở dữ liệu test; chạy "
     "ngày 18/12/2026, tất cả đạt."),
    ("Phân tích mã nguồn", "phân tích tĩnh hàm accept_invite: thứ tự kiểm tra, vòng lặp bỏ lượt thử cũ và các lệnh "
     "SQL quyết định kết quả."),
    ("Xây dựng sơ đồ CFG", "vẽ đồ thị dòng 18 nút, 25 cung, 8 nút quyết định (Hình 1)."),
    ("Xác định CC", "V(G) = E − N + 2 = 25 − 18 + 2 = 9, khớp với V(G) = P + 1 = 8 + 1."),
    ("Thiết kế Test Case hộp trắng", "xác định 9 đường độc lập và dữ liệu kiểm thử cho từng đường (Bảng 4)."),
    ("Thực hiện kiểm thử hộp trắng", "mỗi đường có ít nhất một test tự động đi qua; chạy ngày 18/12/2026, tất cả đạt."),
    ("Đánh giá kết quả kiểm thử", "bộ test cũ chưa có test cho đường P3, P4 và Test Case TC-HD-03; đã viết thêm 3 "
     "test này và siết test đoán mã sai. Sau khi bổ sung: 12/12 test đạt, phủ 6/6 luật và 9/9 đường."),
    ("Đề xuất cải tiến", "chuyển bộ đếm lượt thử sang bộ nhớ dùng chung (ví dụ Redis) khi chạy nhiều tiến trình; "
     "thêm test hai tài khoản gửi cùng một mã đồng thời."),
    ("Hoạt động khác", "viết báo cáo chung và dựng tệp Word bằng script để nội dung khớp với mã nguồn."),
):
    fill(prefix, text)

# ---------------------------------------------------------------- 4.2
bb = doc.tables[1]
set_rows(bb, [
    ("TC-HD-01", "Gia nhập hộ bằng mã mời", "Bảng quyết định (luật 5, 6)",
     "Mã HOPLE còn dùng được. Bước 1: tài khoản đã là thành viên nhà khác gửi mã. Bước 2: tài khoản chưa có "
     "nhà gửi cùng mã.",
     "Bước 1: 409 already_has_home, mã chưa bị dùng. Bước 2: 200, thành member mức daily, mã đã dùng.", "Đạt"),
    ("TC-HD-02", "Gia nhập hộ bằng mã mời", "Bảng quyết định (luật 1)", "Tài khoản khách demo gửi mã HOPLE.",
     "403 guest_cannot_join; mã chưa bị dùng.", "Đạt"),
    ("TC-HD-03", "Gia nhập hộ bằng mã mời", "Bảng quyết định (luật 3)",
     "Tài khoản đã thuộc nhà khác gửi mã DANGXOA của nhà đang bị xóa dở.",
     "409 home_closing, không phải 409 already_has_home.", "Đạt"),
])
style_table(bb, (1.9, 2.1, 2.3, 3.8, 3.8, 2.1), size=11, center_cols=(5,))
caption(find("4.2. Đóng góp")._p, "Bảng 2. Test Case hộp đen tiêu biểu.")

after = new_after(bb._tbl, "HOPLE và DANGXOA là tên gọi thay cho mã thật 10 ký tự. Kết quả thực tế lấy từ lần chạy "
                  "test ngày 18/12/2026.")
after = new_after(after._p, "Lý do lựa chọn và rủi ro mà mỗi Test Case kiểm tra:")
for lead, text in (
    ("TC-HD-01: ", "cùng một mã, chỉ đổi điều kiện “đã thuộc một nhà” mà kết quả đổi từ 409 sang 200; kiểm rủi ro "
     "mã bị mất khi lần gia nhập đầu thất bại."),
    ("TC-HD-02: ", "khách demo phải bị chặn trước mọi điều kiện khác, kể cả khi mã hợp lệ."),
    ("TC-HD-03: ", "hai điều kiện “nhà đang xóa” và “đã thuộc một nhà” cùng đúng; kiểm rủi ro gia nhập vào nhà "
     "sắp bị xóa, vì nhà đang xóa phải được xét trước."),
):
    after = new_after(after._p, text, BULLET, lead)

# ---------------------------------------------------------------- 4.3
fill("Tên file mã nguồn", "services/account/account_service/services/members.py, hàm accept_invite(db, user, "
     "code), dòng 57–114 (hàm độc lập, không thuộc lớp).")
flow = fill("Nội dung phân tích mã nguồn", "các lệnh tuần tự được gộp thành một nút, mỗi lệnh rẽ nhánh là một nút "
            "quyết định. Điều kiện ghép của vòng while (còn lượt thử và lượt cũ nhất quá 900 giây) tách thành hai "
            "nút 4 và 5; lệnh khởi tạo trước vòng lặp là nút 3 riêng vì cung quay lại của vòng lặp chỉ về nút 4. "
            "Bảng 3 ghi dòng lệnh của từng nút.")
cap = caption(flow._p, "Bảng 3. Nút của đồ thị dòng và dòng lệnh tương ứng.")
table_after(cap._p, [
    ("Nút", "Dòng lệnh trong accept_invite", "Loại"),
    ("1", "if user.email.endswith(GUEST_DOMAIN)", "Quyết định"),
    ("2", "raise GuestCannotJoinError (403)", "Lệnh"),
    ("3", "user_id = user.id; now = time.monotonic(); tries = _tries[user_id]", "Lệnh"),
    ("4", "while tries ... (còn lượt thử)", "Quyết định"),
    ("5", "... and now − tries[0] > 900 (lượt cũ nhất quá 15 phút)", "Quyết định"),
    ("6", "tries.popleft()", "Lệnh"),
    ("7", "if len(tries) >= 10", "Quyết định"),
    ("8", "raise InviteRateLimitedError (429)", "Lệnh"),
    ("9", "tries.append(now); tìm nhà của mã; if invited_home", "Quyết định"),
    ("10", "khóa advisory theo nhà", "Lệnh"),
    ("11", "tìm saga xóa đang mở của nhà; if closing", "Quyết định"),
    ("12", "raise HomeClosingError (409 home_closing)", "Lệnh"),
    ("13", "UPDATE mã (đúng, chưa dùng, còn hạn); if home_id is None", "Quyết định"),
    ("14", "raise InviteInvalidError (404)", "Lệnh"),
    ("15", "INSERT thành viên; if joined is None", "Quyết định"),
    ("16", "rollback; raise AlreadyHasHomeError (409 already_has_home)", "Lệnh"),
    ("17", "commit; trả về thành viên (200)", "Lệnh"),
    ("18", "kết thúc", "Lệnh"),
], (1.2, 12.2, 2.6), center_cols=(0, 2))

cfg = fill("Sơ đồ CFG đã thực hiện", "đồ thị dòng ở Hình 1, gồm 18 nút, 25 cung, 8 nút quyết định (tô màu).")
pic = new_after(cfg._p)
pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
pic.paragraph_format.keep_with_next = True
pic.paragraph_format.line_spacing = 1.0
pic.paragraph_format.first_line_indent = Cm(0)
figure = os.path.join(HERE, "do-thi-dong-ve-tay.jpg")
if not os.path.exists(figure):
    figure = os.path.join(HERE, "cfg-accept-invite.png")
pic.add_run().add_picture(figure, height=Cm(15.5))
caption(pic._p, "Hình 1. Đồ thị dòng của hàm accept_invite (T: đúng, F: sai).", above=False)

fill("Giá trị CC", "V(G) = E − N + 2 = 25 − 18 + 2 = 9 và V(G) = P + 1 = 8 + 1 = 9. Hai cách tính cho cùng kết "
     "quả, nên cần 9 đường độc lập.")
fill("Kỹ thuật kiểm thử hộp trắng", "kiểm thử đường thi hành cơ sở. Đường P1 là đường phổ biến nhất (gia nhập "
     "thành công); mỗi đường sau đổi cung ra của một nút quyết định so với P1. P4, P5 đổi trên P3, vì nút 5 và "
     "nút 7 chỉ đổi được khi đã có lượt thử.")
tcs = fill("Các Test Case đã thiết kế", "9 Test Case ứng với 9 đường cơ sở (Bảng 4); mục tiêu là đi qua mọi cung "
           "và xét cả nhánh T, F của từng nút quyết định.")
cap = caption(tcs._p, "Bảng 4. Chín đường cơ sở và Test Case tương ứng.")
table_after(cap._p, [
    ("Đường", "Đường chạy (nút)", "Input", "Expected output", "Test tự động, kết quả"),
    ("P1", "1-3-4-7-9-10-11-13-15-17-18", "Chưa có nhà, chưa thử lần nào, mã HOPLE", "200, thành member daily",
     "test_an_invited_person_joins_seeing_days_only_and_the_code_works_once: đạt"),
    ("P2", "1-2-18", "Khách demo, mã HOPLE", "403 guest_cannot_join", "test_a_demo_guest_cannot_join_a_household: đạt"),
    ("P3", "1-3-4-5-7-9-10-11-13-15-17-18", "Vừa đoán sai 1 lần, rồi gửi mã HOPLE", "200, thành member daily",
     "test_a_wrong_code_then_the_right_one_joins, bước 2 (viết thêm): đạt"),
    ("P4", "1-3-4-5-6-4-7-9-10-11-13-15-17-18", "10 lượt thử cũ hơn 15 phút, mã HOPLE", "200, lượt cũ bị bỏ",
     "test_tries_older_than_the_window_no_longer_count (viết thêm): đạt"),
    ("P5", "1-3-4-5-7-8-18", "Đã có 10 lượt thử trong 15 phút", "429 invite_rate_limited",
     "test_an_expired_or_wrong_code_is_refused_and_guessing_stops, lần 10: đạt"),
    ("P6", "1-3-4-7-9-10-11-13-14-18", "Mã HOPLE đã quá 7 ngày", "404 invite_invalid",
     "test_an_expired_or_wrong_code_is_refused_and_guessing_stops, lần 1: đạt"),
    ("P7", "1-3-4-7-9-11-13-14-18", "Mã KHONGCO (không tồn tại)", "404 invite_invalid",
     "test_a_wrong_code_then_the_right_one_joins, bước 1 (viết thêm): đạt"),
    ("P8", "1-3-4-7-9-10-11-12-18", "Mã DANGXOA của nhà đang xóa", "409 home_closing",
     "test_accepting_an_invite_during_the_deletion_is_409_home_closing: đạt"),
    ("P9", "1-3-4-7-9-10-11-13-15-16-18", "Tài khoản đã có nhà, mã HOPLE", "409 already_has_home, mã chưa dùng",
     "test_a_member_of_a_home_cannot_take_an_invite_but_a_demo_viewer_can: đạt"),
], (1.7, 3.5, 3.2, 2.9, 4.7), size=11, center_cols=(0,))
fill("Kết quả thực tế", "chạy ngày 18/12/2026 trên cơ sở dữ liệu test (docker compose exec api pytest): 12/12 test "
     "của chức năng đạt, nhật ký ở ket-qua-chay-test.txt. Chưa xét trường hợp hai tài khoản gửi cùng một mã đồng "
     "thời.")

# ---------------------------------------------------------------- 5
fill("Vấn đề gặp phải", "người dùng có thể gia nhập một nhà đúng lúc chủ nhà duy nhất đang xóa tài khoản, khiến "
     "nhà bị xóa trong khi vừa có thành viên mới.")
fill("Nguyên nhân", "xóa tài khoản chạy qua nhiều dịch vụ theo mô hình saga, không xong trong một giao dịch; hai yêu "
     "cầu chạy song song nên bên này không thấy thay đổi của bên kia.")
fill("Cách xử lý", "việc gia nhập và lúc bắt đầu saga dùng chung một khóa advisory theo nhà; khi saga chưa kết "
     "thúc, gia nhập trả 409 home_closing.")
fill("Kết quả đạt được", "các test test_a_join_and_the_owners_delete_never_both_succeed và 409 home_closing chạy "
     "đạt ngày 18/12/2026. Chưa giải quyết: bộ đếm lượt thử nằm trong bộ nhớ một tiến trình, nên khi chạy nhiều "
     "tiến trình thì giới hạn 10 lần bị chia nhỏ.")

# ---------------------------------------------------------------- 6
self_eval = find("Sinh viên tự đánh giá")
for r in self_eval.runs[1:]:
    r._r.getparent().remove(r._r)
self_eval.runs[0].text = ("Em đóng góp 100% Project và 100% hoạt động đảm bảo chất lượng, vì nhóm chỉ có một "
                          "thành viên. Với chức năng mã mời, em đã thiết kế, bổ sung và chạy kiểm thử: 12/12 test "
                          "đạt, phủ 6/6 luật của bảng quyết định và 9/9 đường cơ sở.")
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
for run in (r for p in doc.paragraphs for r in p.runs):
    run.font.name = "Times New Roman"
    run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Times New Roman")
for t in doc.tables:
    for run in (r for row in t.rows for c in row.cells for p in c.paragraphs for r in p.runs):
        run.font.name = "Times New Roman"

leftover = [p.text for p in doc.paragraphs if "...." in p.text]
assert not leftover, leftover

doc.core_properties.last_modified_by = "Nguyễn Trường Giang"  # author stays the lecturer's (Pham Chung)
out = os.path.join(HERE, "phu-luc-ca-nhan-nguyen-truong-giang.docx")
doc.save(out)
print(out)
if "--pdf" in sys.argv:
    import win32com.client

    word = win32com.client.Dispatch("Word.Application")
    try:
        d = word.Documents.Open(out)
        d.ExportAsFixedFormat(out.replace(".docx", ".pdf"), 17)
        print("pages", d.ComputeStatistics(2))
        d.Close(False)
    finally:
        word.Quit()
