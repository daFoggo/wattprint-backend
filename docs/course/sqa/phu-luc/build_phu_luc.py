"""Builds the personal appendix (phụ lục cá nhân) as a written document that answers every part of
the lecturer's template (mau-phu-luc-ca-nhan-sqa.docx), with the course report's table look.

Run: PYTHONIOENCODING=utf-8 uv run --with python-docx --with pywin32 python build_phu_luc.py --pdf
"""

import os
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "Times New Roman"
LEFT, CENTER, JUSTIFY = WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.JUSTIFY
TICK = "☑"

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Cm(21), Cm(29.7)
section.left_margin, section.right_margin = Cm(3), Cm(2)
section.top_margin, section.bottom_margin = Cm(2), Cm(2)

normal = doc.styles["Normal"]
normal.font.name, normal.font.size = FONT, Pt(13)
normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
normal.paragraph_format.line_spacing = 1.2
normal.paragraph_format.space_after = Pt(4)

footer = section.footer.paragraphs[0]
footer.alignment = CENTER
page = OxmlElement("w:fldSimple")
page.set(qn("w:instr"), "PAGE")
footer._p.append(page)


def para(text="", bold_lead="", align=JUSTIFY, size=None, bold=False, italic=False, indent=0.0):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.left_indent = Cm(indent)
    if bold_lead:
        p.add_run(bold_lead).bold = True
    if text:
        run = p.add_run(text)
        run.bold, run.italic = bold or None, italic or None
        if size:
            run.font.size = Pt(size)
    return p


def heading(text, level=1):
    p = para(text, align=LEFT, bold=True, size=13)
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.keep_with_next = True
    return p


def bullet(text, bold_lead=""):
    p = para(text, bold_lead, align=LEFT, indent=0.6)
    p.paragraph_format.first_line_indent = Cm(-0.4)
    p.runs[0].text = "- " + p.runs[0].text
    p.paragraph_format.space_after = Pt(2)
    return p


def caption(text, before_table=True):
    p = para(text, align=CENTER, bold=True, size=13)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = before_table
    return p


def table(rows, widths, size=12, center_cols=()):
    """The course report's table: centered, thin black borders, bold centered header that repeats
    on a new page, rows that never split."""
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = 1
    t.autofit = False
    tblPr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:color"), "000000")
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
    for column, w in zip(t.columns, widths, strict=True):
        column.width = Cm(w)
    for index, (row, values) in enumerate(zip(t.rows, rows, strict=True)):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if index == 0:
            trPr.append(OxmlElement("w:tblHeader"))
        for col, (cell, value, w) in enumerate(zip(row.cells, values, widths, strict=True)):
            cell.width = Cm(w)
            p = cell.paragraphs[0]
            f = p.paragraph_format
            f.space_before = f.space_after = Pt(2)
            f.line_spacing = 1.1
            f.keep_with_next = index == 0
            p.alignment = CENTER if index == 0 or col in center_cols else LEFT
            run = p.add_run(value.replace("_", "_\u200b"))  # let long test names wrap at _
            run.font.size = Pt(size)
            run.bold = index == 0 or None
    end = doc.add_paragraph()
    end.paragraph_format.space_after = Pt(0)
    return t


# ---------------------------------------------------------------- title
para("PHỤ LỤC CÁ NHÂN – PHIẾU KHAI BÁO CÔNG VIỆC VÀ ĐÓNG GÓP", align=CENTER, bold=True, size=14)
para("Môn Đảm bảo chất lượng phần mềm (INT1416-20261-01) – Project WattPrint", align=CENTER, italic=True)

# ---------------------------------------------------------------- 1
heading("1. THÔNG TIN SINH VIÊN VÀ PROJECT")
para("Nhóm 03 chỉ có một thành viên, nên toàn bộ Project và báo cáo do sinh viên dưới đây thực hiện. "
     "Bảng 1 tóm tắt thông tin khai báo.")
caption("Bảng 1. Thông tin sinh viên và Project.")
table([
    ("Mục", "Nội dung"),
    ("Họ và tên", "Nguyễn Trường Giang"),
    ("Mã sinh viên", "B23DCCC055"),
    ("Lớp", "INT1416-20261-01 (Đảm bảo chất lượng phần mềm)"),
    ("Tên Project", "WattPrint – Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình"),
    ("Tên nhóm", "Nhóm 03"),
    ("Thành viên trong nhóm", "Nguyễn Trường Giang (B23DCCC055), làm một mình"),
    ("Chức năng/Mô-đun được phân công", "Toàn bộ Project: backend FastAPI, web Next.js, app Expo. "
     "Chức năng chọn để kiểm thử: gia nhập hộ gia đình bằng mã mời (dịch vụ Account)."),
], (4.6, 11.4))

# ---------------------------------------------------------------- 2
heading("2. NHIỆM VỤ ĐƯỢC GIAO VÀ CÔNG VIỆC THỰC TẾ")
para("Ba nhiệm vụ chính đều do sinh viên trực tiếp thực hiện; Bảng 2 ghi công việc cụ thể của từng nhiệm vụ.")
caption("Bảng 2. Nhiệm vụ được giao và công việc thực tế.")
table([
    ("STT", "Nhiệm vụ được giao", "Công việc thực tế đã thực hiện", "Mức độ hoàn thành"),
    ("1", "Xây dựng Project WattPrint",
     "Phân tích, thiết kế và lập trình backend FastAPI (các dịch vụ Account, Core, Copilot...), web Next.js "
     "và app Expo; viết tài liệu nghiệp vụ và tài liệu hệ thống trong thư mục docs của từng repo.", "Hoàn thành"),
    ("2", "Phân tích chức năng và rủi ro chất lượng",
     "Chọn chức năng gia nhập hộ bằng mã mời; rút 6 quy tắc R1–R6 từ tài liệu nghiệp vụ 01-NV-10, 02-NV-03, "
     "02-NV-04 và mã nguồn; xác định 3 rủi ro chất lượng (mục 4.1).", "Hoàn thành"),
    ("3", "Thiết kế và thực hiện kiểm thử hộp đen, hộp trắng",
     "Lập bảng quyết định 6 luật và Test Case hộp đen; vẽ đồ thị dòng của hàm accept_invite, tính V(G) = 9, "
     "lập 9 đường cơ sở; viết thêm 3 test cho các luồng chưa có test; chạy 12 test tự động: 12/12 đạt.",
     "Hoàn thành"),
], (1.2, 3.6, 8.9, 2.3), center_cols=(0, 3))

# ---------------------------------------------------------------- 3
heading("3. ĐÓNG GÓP CÁ NHÂN VÀ MINH CHỨNG")
para("Bảng 3 khai báo phần đóng góp và nơi kiểm tra được từng nội dung.")
caption("Bảng 3. Đóng góp cá nhân và minh chứng.")
table([
    ("Nội dung", "Khai báo"),
    ("Chức năng hoặc mô-đun đã tham gia", "Toàn bộ các chức năng của WattPrint; trong môn này: gia nhập hộ bằng mã mời."),
    ("File mã nguồn, lớp, hàm liên quan",
     "wattprint-fastapi/services/account/account_service/services/members.py, hàm accept_invite (dòng 57–114); "
     "route POST /api/v1/homes/invites/accept; test trong services/account/tests/test_members.py và test_deletion_saga.py."),
    ("Vai trò trong Project", "Thành viên duy nhất: phân tích, thiết kế, lập trình, kiểm thử và viết tài liệu."),
    ("Sản phẩm, kết quả", "Ba repo wattprint-fastapi, wattprint-nextjs, wattprint-expo; tài liệu nghiệp vụ docs/business; "
     "báo cáo và phụ lục môn học trong docs/course/sqa."),
    ("Minh chứng kiểm tra được",
     "Lịch sử commit Git của ba repo; nhật ký chạy test docs/course/sqa/phu-luc/ket-qua-chay-test.txt "
     "(12/12 đạt, ngày 18/12/2026); bộ test tự động chạy trên GitHub Actions; Hình 1 và các Bảng 5–7 của phụ lục này."),
], (4.6, 11.4))

# ---------------------------------------------------------------- 4
heading("4. HOẠT ĐỘNG ĐẢM BẢO CHẤT LƯỢNG VÀ KIỂM THỬ")
heading("4.1. Các hoạt động đã tham gia", 2)
para("Sinh viên thực hiện cả 13 hoạt động trong mẫu. Bảng 4 đánh dấu và mô tả từng hoạt động.")
caption("Bảng 4. Các hoạt động đảm bảo chất lượng đã thực hiện.")
table([
    ("STT", "Hoạt động", "Đánh dấu", "Mô tả công việc thực tế"),
    ("1", "Phân tích yêu cầu", TICK, "Đọc tài liệu nghiệp vụ và mã nguồn, rút ra 6 quy tắc R1–R6 của chức năng mã mời (mục 4.2)."),
    ("2", "Xác định rủi ro chất lượng", TICK, "Ba rủi ro: (1) đoán mã thử-sai nhiều lần, ưu tiên Cao; (2) gia nhập đúng lúc chủ nhà xóa tài khoản làm dữ liệu lệch, Cao; (3) gia nhập thất bại nhưng mã vẫn bị đánh dấu đã dùng, Trung bình."),
    ("3", "Xây dựng kế hoạch kiểm thử", TICK, "Hộp đen bằng bảng quyết định trên API; hộp trắng bằng kiểm thử đường thi hành cơ sở trên hàm accept_invite; đối chiếu với bộ test tự động đã có."),
    ("4", "Thiết kế Test Case hộp đen", TICK, "Bảng quyết định 5 điều kiện, 6 luật (Bảng 5) và 3 Test Case TC-HD (Bảng 6)."),
    ("5", "Thực hiện kiểm thử hộp đen", TICK, "Mỗi TC-HD có một test tự động gọi API thật trên cơ sở dữ liệu test; chạy ngày 18/12/2026: đều đạt."),
    ("6", "Phân tích mã nguồn", TICK, "Phân tích tĩnh hàm accept_invite: thứ tự kiểm tra, vòng lặp bỏ lượt thử cũ, các lệnh SQL quyết định kết quả."),
    ("7", "Xây dựng sơ đồ CFG", TICK, "Vẽ đồ thị dòng: 18 nút, 25 cung, 8 nút quyết định (Hình 1, Bảng 7)."),
    ("8", "Xác định CC", TICK, "V(G) = E − N + 2 = 25 − 18 + 2 = 9, khớp V(G) = P + 1 = 8 + 1 = 9."),
    ("9", "Thiết kế Test Case hộp trắng", TICK, "Xác định 9 đường độc lập và dữ liệu kiểm thử cho từng đường (Bảng 8)."),
    ("10", "Thực hiện kiểm thử hộp trắng", TICK, "Mỗi đường có ít nhất một test tự động đi qua; chạy ngày 18/12/2026: đều đạt."),
    ("11", "Đánh giá kết quả kiểm thử", TICK, "Bộ test cũ thiếu đường P3, P4 và TC-HD-03; đã viết thêm 3 test và siết test đoán mã sai (9 lần đầu phải là 404). Sau bổ sung: 12/12 đạt, phủ 6/6 luật và 9/9 đường."),
    ("12", "Đề xuất cải tiến chất lượng", TICK, "Chuyển bộ đếm lượt thử sang bộ nhớ dùng chung (ví dụ Redis) khi chạy nhiều tiến trình; thêm test hai tài khoản gửi cùng một mã đồng thời."),
    ("13", "Hoạt động khác", TICK, "Viết báo cáo chung và dựng tệp Word bằng script để nội dung khớp mã nguồn."),
], (1.1, 3.6, 1.8, 9.5), size=11, center_cols=(0, 2))

heading("4.2. Đóng góp cá nhân trong kiểm thử hộp đen", 2)
para("Chức năng gia nhập hộ bằng mã mời: chủ nhà tạo mã 10 ký tự, dùng một lần, hết hạn sau 7 ngày; người được mời "
     "gửi mã qua POST /api/v1/homes/invites/accept. Hệ thống xét lần lượt các quy tắc:")
for code, text in (
    ("R1", "khách demo không được gia nhập: 403 guest_cannot_join."),
    ("R2", "mỗi tài khoản thử tối đa 10 lần trong 15 phút, lần thứ 11 trả 429 invite_rate_limited."),
    ("R3", "nhà đang bị xóa (chủ duy nhất đang xóa tài khoản): 409 home_closing."),
    ("R4", "mã sai, đã dùng hoặc quá 7 ngày: 404 invite_invalid."),
    ("R5", "tài khoản đã thuộc một nhà: 409 already_has_home, mã vẫn chưa bị dùng."),
    ("R6", "hợp lệ: thành member mức daily, mã bị đánh dấu đã dùng, trả 200."),
):
    bullet(text, f"{code}: ")
para("Kỹ thuật áp dụng là bảng quyết định. Năm điều kiện C1–C5 ứng với R1–R5 cho 2⁵ = 32 tổ hợp; vì hệ thống xét "
     "lần lượt, khi một điều kiện đã quyết định kết quả thì các điều kiện sau ghi “–”, rút gọn còn 6 luật (Bảng 5).")
caption("Bảng 5. Bảng quyết định của chức năng gia nhập bằng mã mời.")
table([
    ("Điều kiện và hành động", "L1", "L2", "L3", "L4", "L5", "L6"),
    ("C1. Tài khoản là khách demo", "Y", "N", "N", "N", "N", "N"),
    ("C2. Đã thử 10 lần trong 15 phút", "–", "Y", "N", "N", "N", "N"),
    ("C3. Nhà của mã đang bị xóa", "–", "–", "Y", "N", "N", "N"),
    ("C4. Mã đúng, chưa dùng, còn hạn", "–", "–", "–", "N", "Y", "Y"),
    ("C5. Đã thuộc một nhà", "–", "–", "–", "–", "Y", "N"),
    ("Hành động: trả về", "403", "429", "409", "404", "409", "200"),
], (6.4, 1.6, 1.6, 1.6, 1.6, 1.6, 1.6), center_cols=(1, 2, 3, 4, 5, 6))
para("Bảng 6 là ba Test Case tiêu biểu do sinh viên thiết kế và chạy. Mã HOPLE là mã còn dùng được, DANGXOA là mã "
     "của nhà đang xóa dở (tên gọi thay cho mã 10 ký tự thật).")
caption("Bảng 6. Test Case hộp đen tiêu biểu.")
table([
    ("ID Test Case", "Chức năng", "Kỹ thuật kiểm thử", "Dữ liệu đầu vào", "Kết quả mong đợi", "Kết quả thực tế"),
    ("TC-HD-01", "Gia nhập hộ bằng mã mời", "Bảng quyết định (L5, L6)",
     "Mã HOPLE. Bước 1: tài khoản đã là thành viên nhà khác gửi mã. Bước 2: tài khoản chưa có nhà gửi cùng mã.",
     "Bước 1: 409 already_has_home, mã chưa bị dùng. Bước 2: 200, thành member daily, mã đã dùng.",
     "Đạt (test_a_member_of_a_home_cannot_take_an_invite_but_a_demo_viewer_can)"),
    ("TC-HD-02", "Gia nhập hộ bằng mã mời", "Bảng quyết định (L1)", "Tài khoản khách demo gửi mã HOPLE.",
     "403 guest_cannot_join; mã chưa bị dùng.", "Đạt (test_a_demo_guest_cannot_join_a_household)"),
    ("TC-HD-03", "Gia nhập hộ bằng mã mời", "Bảng quyết định (L3)",
     "Tài khoản đã thuộc nhà khác gửi mã DANGXOA.",
     "409 home_closing, không phải 409 already_has_home.",
     "Đạt (test_a_closing_home_is_checked_before_the_joiners_own_home, viết thêm)"),
], (1.9, 2.1, 2.2, 3.6, 3.3, 2.9), size=11)
para("Lý do lựa chọn và rủi ro mà từng Test Case kiểm tra:", align=LEFT)
bullet("cùng một mã, chỉ đổi điều kiện C5 mà kết quả đổi từ 409 sang 200; kiểm rủi ro (3): mã không bị mất khi lần "
       "gia nhập đầu thất bại.", "TC-HD-01: ")
bullet("khách demo bị chặn trước mọi điều kiện khác, kể cả khi mã hợp lệ.", "TC-HD-02: ")
bullet("C3 và C5 cùng đúng; kiểm rủi ro (2): nhà đang xóa phải được xét trước, nếu không người dùng nhận sai mã lỗi "
       "và có thể gia nhập một nhà sắp bị xóa.", "TC-HD-03: ")

heading("4.3. Đóng góp cá nhân trong kiểm thử hộp trắng", 2)
para("wattprint-fastapi/services/account/account_service/services/members.py, hàm "
     "accept_invite(db, user, code), dòng 57–114 (hàm độc lập, không thuộc lớp). Kỹ thuật áp dụng: kiểm thử đường "
     "thi hành cơ sở.", "Mã nguồn phân tích: ", align=LEFT)
para("đồ thị dòng được dựng theo ba quy ước: các lệnh tuần tự gộp thành một nút; mỗi "
     "lệnh rẽ nhánh là một nút quyết định; điều kiện ghép của vòng while (danh sách lượt thử khác rỗng và lượt cũ "
     "nhất quá 900 giây) tách thành hai nút quyết định 4 và 5. Các lệnh khởi tạo trước vòng lặp là nút 3 riêng, vì "
     "cung quay lại của vòng lặp chỉ về nút 4. Bảng 7 ghi dòng lệnh của từng nút.", "Phân tích luồng điều khiển: ")
caption("Bảng 7. Nút của đồ thị dòng và dòng lệnh tương ứng.")
table([
    ("Nút", "Dòng lệnh trong accept_invite", "Loại"),
    ("1", "if user.email.endswith(GUEST_DOMAIN)", "Quyết định"),
    ("2", "raise GuestCannotJoinError (403)", "Lệnh"),
    ("3", "user_id = user.id; now = time.monotonic(); tries = _tries[user_id]", "Lệnh"),
    ("4", "while tries ... (danh sách lượt thử khác rỗng)", "Quyết định"),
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

pic = doc.add_paragraph()
pic.alignment = CENTER
pic.paragraph_format.keep_with_next = True
figure = os.path.join(HERE, "do-thi-dong-ve-tay.jpg")
if not os.path.exists(figure):
    figure = os.path.join(HERE, "cfg-accept-invite.png")
pic.add_run().add_picture(figure, height=Cm(17))
caption("Hình 1. Đồ thị dòng của hàm accept_invite (nút tô màu là nút quyết định; T: đúng, F: sai).", False)

para("đồ thị có N = 18 nút, E = 25 cung, P = 8 nút quyết định:", "Độ phức tạp chu trình: ")
bullet("V(G) = E − N + 2 = 25 − 18 + 2 = 9;")
bullet("V(G) = P + 1 = 8 + 1 = 9.")
para("Hai cách tính cho cùng kết quả, nên cần 9 đường thi hành tuyến tính độc lập. V(G) = 9 nhỏ hơn 10, hàm chưa "
     "cần tách nhỏ.")
para("đường cơ bản P1 là đường phổ biến nhất (gia nhập thành công). Mỗi đường sau "
     "đổi cung ra của một nút quyết định so với P1 và giữ lại tối đa phần còn lại; P4, P5 đổi trên P3, vì nút 5 và "
     "nút 7 chỉ đổi được khi đã có lượt thử. Mỗi đường đi qua ít nhất một cung mới, nên 9 đường độc lập (Bảng 8).", "Thiết kế Test Case hộp trắng: ")
caption("Bảng 8. Chín đường cơ sở và Test Case tương ứng.")
table([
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
para("chạy ngày 18/12/2026 trên cơ sở dữ liệu test (docker compose exec api pytest): 12/12 test "
     "của chức năng đạt, nhật ký ở ket-qua-chay-test.txt. Chín đường đi qua cả 25 cung, mỗi nút quyết định được xét "
     "cả nhánh T và F. Chưa xét: hai tài khoản gửi cùng một mã đồng thời; mã nguồn xử lý bằng một câu UPDATE duy "
     "nhất nhưng chưa có test song song.", "Kết quả thực thi: ")

# ---------------------------------------------------------------- 5
heading("5. VẤN ĐỀ THỰC TẾ VÀ CÁCH XỬ LÝ")
para("người dùng có thể gia nhập một nhà đúng lúc chủ nhà duy nhất đang xóa tài khoản, khiến nhà bị xóa trong khi "
     "vừa có thành viên mới.", "Vấn đề gặp phải: ")
para("xóa tài khoản chạy qua nhiều dịch vụ theo mô hình saga, không xong trong một giao dịch; hai yêu cầu chạy song "
     "song nên mỗi bên không thấy thay đổi của bên kia.", "Nguyên nhân: ")
para("việc gia nhập và lúc bắt đầu saga dùng chung một khóa advisory theo nhà; trong lúc saga chưa kết thúc, gia "
     "nhập trả 409 home_closing.", "Cách xử lý: ")
para("test test_a_join_and_the_owners_delete_never_both_succeed và các test 409 home_closing chạy đạt ngày "
     "18/12/2026. Chưa giải quyết: bộ đếm lượt thử nằm trong bộ nhớ của một tiến trình, nên khi chạy nhiều tiến "
     "trình, giới hạn 10 lần bị chia nhỏ.", "Kết quả: ")

# ---------------------------------------------------------------- 6
heading("6. TỰ ĐÁNH GIÁ VÀ CAM KẾT TRUNG THỰC")
para("sinh viên đóng góp 100% Project và 100% hoạt động đảm bảo chất lượng, vì nhóm chỉ có một thành viên. Với chức "
     "năng mã mời, sinh viên đã thiết kế, bổ sung và chạy kiểm thử: 12/12 test đạt, phủ 6/6 luật của bảng quyết "
     "định và 9/9 đường cơ sở.", "Tự đánh giá: ")
para("Cam kết:", align=LEFT)
for text in (
    "Các thông tin khai báo trong phụ lục là đúng với công việc thực tế đã thực hiện.",
    "Không khai báo công việc, sản phẩm hoặc kết quả kiểm thử do người khác thực hiện như đóng góp của bản thân.",
    "Có khả năng giải thích những nội dung đã khai báo khi giảng viên yêu cầu.",
):
    para(f"{TICK} {text}", align=LEFT, indent=0.6)
sign = [("Hà Nội, ngày 18 tháng 12 năm 2026", False, True), ("Sinh viên", True, False),
        ("(ký và ghi rõ họ tên)", False, True), ("", False, False), ("Nguyễn Trường Giang", True, False)]
for text, bold, italic in sign:
    p = para(text, align=CENTER, bold=bold, italic=italic)
    p.paragraph_format.left_indent = Cm(8)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True

for run in (r for p in doc.paragraphs for r in p.runs):
    run.font.name = FONT
    run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
for t in doc.tables:
    for cell in (c for row in t.rows for c in row.cells):
        for run in (r for p in cell.paragraphs for r in p.runs):
            run.font.name = FONT
            run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)

props = doc.core_properties
props.author = "Pham Chung"  # the lecturer's template author, kept on request
props.last_modified_by = "Nguyễn Trường Giang"
props.title = "Phụ lục cá nhân – Nguyễn Trường Giang"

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
