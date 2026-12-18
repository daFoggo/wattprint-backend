"""Fill the lecturer's personal appendix template (../mau-phu-luc-ca-nhan-sqa.docx)."""

import copy
import os
import sys

from docx import Document
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
doc = Document(os.path.join(HERE, "..", "mau-phu-luc-ca-nhan-sqa.docx"))
P = doc.paragraphs
by_text = {p.text.strip(): p for p in P if p.text.strip()}


def after(p, text, bold_label=None, style_from=None):
    """Insert a plain paragraph after p and return it."""
    new = copy.deepcopy((style_from or p)._p)
    for r in new.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r"):
        new.remove(r)
    p._p.addnext(new)
    from docx.text.paragraph import Paragraph

    para = Paragraph(new, p._parent)
    if bold_label:
        para.add_run(bold_label).bold = True
    para.add_run(text)
    return para


def plain(p):  # a paragraph without the template's list numbering
    pPr = p._p.pPr
    if pPr is not None and pPr.numPr is not None:
        pPr.remove(pPr.numPr)
    return p


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def grid(table, widths_cm, size=10):
    """Borders, fixed column widths and font size; the template's tables have none."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:color"), "000000")
        borders.append(b)
    tblPr.append(borders)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    table.autofit = False
    for row in table.rows:
        for cell, w in zip(row.cells, widths_cm, strict=True):
            cell.width = Cm(w)
            for para in cell.paragraphs:
                para.alignment = 0
                for run in para.runs:
                    run.font.size = Pt(size)


def fill(label, value):
    p = by_text[label]
    p.add_run(" " + value)


fill("Họ và tên:", "Nguyễn Trường Giang")
fill("Mã sinh viên:", "B23DCCC055")
fill("Lớp:", "INT1416-20261-01 (Đảm bảo chất lượng phần mềm)")
fill("Tên Project:", "WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình")
fill("Tên nhóm:", "Nhóm 03")
fill("Các thành viên trong nhóm:", "Nguyễn Trường Giang (B23DCCC055), làm một mình")
fill(
    "Chức năng/Mô-đun được phân công:",
    "toàn bộ Project (backend FastAPI, web Next.js, app Expo). Phần kiểm thử của báo cáo: chức năng gia nhập hộ gia đình bằng mã mời (dịch vụ Account).",
)

# 2. tasks table
tasks = doc.tables[0]
rows = [
    ("Xây dựng Project WattPrint",
     "Tự phân tích, thiết kế và lập trình backend FastAPI (các dịch vụ Account, Core, Copilot...), web Next.js và app Expo; viết tài liệu nghiệp vụ và hệ thống trong thư mục docs của từng repo.",
     "Hoàn thành"),
    ("Phân tích chức năng và rủi ro chất lượng",
     "Chọn chức năng gia nhập hộ bằng mã mời; rút 6 quy tắc R1-R6 từ tài liệu nghiệp vụ 01-NV-10, 02-NV-03, 02-NV-04 và mã nguồn; xác định 3 rủi ro chất lượng (mục 4.1).",
     "Hoàn thành"),
    ("Thiết kế kiểm thử hộp đen và hộp trắng",
     "Lập bảng quyết định 6 luật và Test Case hộp đen; phân tích hàm accept_invite, vẽ đồ thị dòng, tính V(G) = 9, lập 9 đường cơ sở; viết thêm 3 test cho các luồng chưa có test, chạy 12 test tự động của chức năng: 12/12 đạt.",
     "Hoàn thành"),
]
for row, values in zip(tasks.rows[1:], rows, strict=True):
    for cell, value in zip(row.cells[1:], values, strict=True):
        cell.paragraphs[0].text = value

grid(tasks, (1.1, 3.4, 9.6, 2.4))

# 3. contributions
contrib = {
    "Chức năng hoặc mô-đun đã tham gia thực hiện": "toàn bộ các chức năng của WattPrint; với môn này: gia nhập hộ bằng mã mời.",
    "File mã nguồn, lớp, hàm/phương thức có liên quan (nếu có)": "wattprint-fastapi/services/account/account_service/services/members.py, hàm accept_invite (dòng 57-112); route POST /api/v1/homes/invites/accept; test: services/account/tests/test_members.py, test_deletion_saga.py.",
    "Vai trò cụ thể trong quá trình thực hiện Project": "người duy nhất của nhóm: phân tích, thiết kế, lập trình, kiểm thử và viết tài liệu.",
    "Sản phẩm hoặc kết quả do cá nhân thực hiện": "ba repo wattprint-fastapi, wattprint-nextjs, wattprint-expo; tài liệu nghiệp vụ docs/business; báo cáo và phụ lục môn ĐBCLPM trong docs/course/sqa.",
    "Minh chứng có thể kiểm tra: mã nguồn, tài liệu, Test Case, hình ảnh, kết quả thực hiện hoặc nội dung liên quan": "lịch sử commit Git của ba repo; nhật ký chạy test docs/course/sqa/phu-luc/ket-qua-chay-test.txt (12/12 đạt, 18/12/2026); bộ test tự động chạy trên GitHub Actions; đồ thị dòng (CFG) và các bảng Test Case trong phụ lục này.",
}
for label, value in contrib.items():
    by_text[label].add_run(": " + value)
    by_text[label].alignment = 0

# 4.1 activities: tick and describe each
activities = {
    "Phân tích yêu cầu": "Đọc tài liệu nghiệp vụ và mã nguồn của chức năng mã mời, rút ra 6 quy tắc R1-R6 (khách demo, giới hạn 10 lần thử/15 phút, nhà đang xóa, mã sai/đã dùng/quá 7 ngày, đã có nhà, gia nhập hợp lệ).",
    "Xác định rủi ro chất lượng": "Xác định 3 rủi ro: (1) đoán mã thử-sai nhiều lần (ưu tiên Cao); (2) gia nhập trong lúc chủ nhà đang xóa tài khoản làm dữ liệu lệch (Cao); (3) gia nhập thất bại nhưng mã vẫn bị đánh dấu đã dùng (Trung bình).",
    "Xây dựng kế hoạch kiểm thử": "Lập kế hoạch: hộp đen bằng bảng quyết định trên API; hộp trắng bằng kiểm thử đường cơ sở trên hàm accept_invite; đối chiếu với các test tự động đã có.",
    "Thiết kế Test Case hộp đen": "Thiết kế bảng quyết định 5 điều kiện, 6 luật và các Test Case TC-HD (mục 4.2).",
    "Thực hiện kiểm thử hộp đen": "Mỗi Test Case TC-HD có một test tự động tương ứng gọi API thật trên cơ sở dữ liệu test; chạy ngày 18/12/2026: đều đạt (mục 4.2).",
    "Phân tích mã nguồn": "Phân tích tĩnh hàm accept_invite: 7 điểm quyết định, thứ tự kiểm tra và các lệnh SQL có ảnh hưởng đến kết quả.",
    "Xây dựng sơ đồ CFG": "Vẽ đồ thị dòng của accept_invite: 17 nút, 24 cung, 8 nút quyết định (mục 4.3, Hình 1, Bảng 1).",
    "Xác định CC (nếu phù hợp)": "V(G) = E - N + 2 = 24 - 17 + 2 = 9, khớp với V(G) = P + 1 = 8 + 1.",
    "Thiết kế Test Case hộp trắng": "Xác định 9 đường độc lập và dữ liệu kiểm thử cho từng đường (Bảng 2).",
    "Thực hiện kiểm thử hộp trắng": "Mỗi đường trong 9 đường cơ sở có ít nhất một test tự động đi qua; chạy ngày 18/12/2026: đều đạt (Bảng 2).",
    "Đánh giá kết quả kiểm thử": "So các Test Case với bộ test hiện có: thiếu test cho đường P3 (đã có lượt thử gần đây nhưng vẫn gia nhập được), P4 (lượt thử cũ quá 15 phút được bỏ) và TC-HD-03 (người đã có nhà gửi mã của nhà đang xóa); đã viết thêm 3 test này và siết test đoán mã sai (9 lần đầu phải là 404). Sau khi bổ sung: 12/12 test đạt, đủ 9/9 đường.",
    "Đề xuất cải tiến chất lượng phần mềm": "Chuyển bộ đếm lượt thử sang lưu trữ dùng chung (ví dụ Redis) khi chạy nhiều tiến trình; thêm test gửi cùng một mã đồng thời từ hai tài khoản.",
    "Hoạt động khác (ghi rõ)": "Viết và dựng báo cáo chung bằng script tạo tệp Word theo mẫu của trường.",
}
for label, value in activities.items():
    p = plain(by_text[label])
    p.paragraph_format.left_indent = Cm(0.6)
    p.alignment = 0
    for r in p.runs:
        r.text = ""
    p.runs[0].text = "☑ " + label + ": "
    p.runs[0].bold = True
    p.add_run(value)

# 4.2 black-box table
bb = doc.tables[1]
tcs = [
    ("TC-HD-01", "Gia nhập hộ bằng mã mời", "Bảng quyết định (luật 5, 6)",
     "Mã HOPLE (còn dùng được). Bước 1: tài khoản đã là thành viên nhà khác gửi mã. Bước 2: tài khoản chưa có nhà gửi cùng mã",
     "Bước 1: 409 already_has_home, mã chưa bị dùng. Bước 2: 200, thành member mức daily, mã đã dùng",
     "Đạt (test_a_member_of_a_home_cannot_take_an_invite_but_a_demo_viewer_can)"),
    ("TC-HD-02", "Gia nhập hộ bằng mã mời", "Bảng quyết định (luật 1)",
     "Tài khoản khách demo gửi mã HOPLE",
     "403 guest_cannot_join; mã chưa bị dùng",
     "Đạt (test_a_demo_guest_cannot_join_a_household)"),
    ("TC-HD-03", "Gia nhập hộ bằng mã mời", "Bảng quyết định (luật 3)",
     "Tài khoản đã có nhà gửi mã DANGXOA của nhà đang bị xóa dở",
     "409 home_closing (không phải 409 already_has_home: nhà đang xóa được xét trước)",
     "Đạt (test_a_closing_home_is_checked_before_the_joiners_own_home, viết thêm)"),
]
template_row = bb.rows[1]._tr
for i, values in enumerate(tcs):
    tr = template_row if i == 0 else copy.deepcopy(template_row)
    if i:
        bb._tbl.append(tr)
    row = bb.rows[i + 1]
    for cell, value in zip(row.cells, values, strict=True):
        cell.paragraphs[0].text = value
grid(bb, (1.6, 2.0, 2.3, 3.9, 3.6, 3.1), size=9.5)
reason = by_text["Nêu ngắn gọn lý do lựa chọn Test Case và rủi ro mà Test Case đó nhằm kiểm tra."]
r = after(reason, "TC-HD-01 kiểm rủi ro (3): cùng một mã, chỉ đổi điều kiện đã có nhà mà kết quả đổi từ 409 sang 200, và mã không bị mất khi lần đầu thất bại. TC-HD-02 kiểm khách demo bị chặn trước mọi điều kiện khác. TC-HD-03 kiểm rủi ro (2): nhà đang xóa phải được xét trước việc đã có nhà, nếu không người dùng nhận sai mã lỗi.", "Lý do chọn: ")

# 4.3 white-box
wb = {
    "Tên file mã nguồn, lớp (nếu có) và hàm/phương thức được phân tích": "wattprint-fastapi/services/account/account_service/services/members.py, hàm accept_invite(db, user, code), dòng 57-112 (không thuộc lớp).",
    "Nội dung phân tích mã nguồn và luồng điều khiển": "gộp các lệnh tuần tự thành một nút; điều kiện ghép của vòng while (tries khác rỗng và lượt cũ nhất quá 900 giây) tách thành hai nút quyết định 3 và 4. Bảng 1 ghi dòng lệnh của từng nút.",
    "Sơ đồ CFG đã thực hiện": "đồ thị dòng ở Hình 1 (nút tô màu là nút quyết định, cung ghi T là nhánh đúng, F là nhánh sai).",
    "Giá trị CC đã xác định (nếu phù hợp)": "V(G) = E - N + 2 = 24 - 17 + 2 = 9; V(G) = P + 1 = 8 + 1 = 9 (P là số nút quyết định).",
    "Kỹ thuật kiểm thử hộp trắng đã áp dụng": "kiểm thử đường thi hành cơ sở, 9 đường độc lập.",
    "Các Test Case đã thiết kế và mục tiêu kiểm tra": "9 đường ở Bảng 2. P1 là đường phổ biến nhất (gia nhập thành công); mỗi đường sau đổi cung ra của một nút quyết định so với P1 (P4, P5 đổi trên P3, vì nút 4 và 6 chỉ đổi được khi đã có lượt thử). Mục tiêu: mỗi đường đi qua ít nhất một cung mới.",
    "Kết quả thực tế nếu đã thực thi": "chạy ngày 18/12/2026 trên cơ sở dữ liệu test: 12/12 test đạt; cột cuối Bảng 2 ghi test đi qua từng đường.",
}
for label, value in wb.items():
    by_text[label].add_run(": " + value)
    by_text[label].alignment = 0

fig_anchor = by_text["Nếu chưa chạy được chương trình, phải ghi rõ nội dung đã thực hiện là phân tích tĩnh mã nguồn và thiết kế kiểm thử, không khai báo kết quả thực thi chưa có."]
pic = plain(after(fig_anchor, ""))
pic.alignment = 1
pic.add_run().add_picture(os.path.join(HERE, "cfg-accept-invite.png"), height=Cm(19))
pic.paragraph_format.keep_with_next = True
cap = plain(after(pic, "Hình 1. Đồ thị dòng của hàm accept_invite (T: đúng, F: sai)."))
cap.alignment = 1
cap.runs[0].italic = True


def table_after(anchor, caption, rows, widths, size):
    cp = plain(after(anchor, caption))
    cp.alignment = 1
    cp.runs[0].italic = True
    cp.paragraph_format.keep_with_next = True
    cp.paragraph_format.page_break_before = caption.startswith("Bảng 1")
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = doc.tables[1].style
    for row, values in zip(t.rows, rows, strict=True):
        for cell, value in zip(row.cells, values, strict=True):
            cell.text = value
            for run in cell.paragraphs[0].runs:
                run.bold = row is t.rows[0]
    grid(t, widths, size=size)
    for row in t.rows:
        row.cells[0].paragraphs[0].paragraph_format.keep_with_next = True
    cp._p.addnext(t._tbl)
    end = plain(after(cp, "", style_from=cp))
    t._tbl.addnext(end._p)
    end.alignment = 0
    end.paragraph_format.space_before = Pt(6)
    return end


nodes = [
    ("Nút", "Dòng lệnh trong accept_invite", "Loại"),
    ("1", "if user.email.endswith(GUEST_DOMAIN)", "Quyết định"),
    ("2", "raise GuestCannotJoinError (403 guest_cannot_join)", "Lệnh"),
    ("3", "while tries ... (danh sách lượt thử khác rỗng)", "Quyết định"),
    ("4", "... and now - tries[0] > 900 (lượt cũ nhất quá 15 phút)", "Quyết định"),
    ("5", "tries.popleft()", "Lệnh"),
    ("6", "if len(tries) >= 10", "Quyết định"),
    ("7", "raise InviteRateLimitedError (429 invite_rate_limited)", "Lệnh"),
    ("8", "tries.append(now); tìm nhà của mã; if invited_home", "Quyết định"),
    ("9", "khóa advisory theo nhà", "Lệnh"),
    ("10", "tìm saga xóa đang mở của nhà; if closing", "Quyết định"),
    ("11", "raise HomeClosingError (409 home_closing)", "Lệnh"),
    ("12", "UPDATE mã (đúng, chưa dùng, còn hạn); if home_id is None", "Quyết định"),
    ("13", "raise InviteInvalidError (404 invite_invalid)", "Lệnh"),
    ("14", "INSERT thành viên; if joined is None", "Quyết định"),
    ("15", "rollback; raise AlreadyHasHomeError (409 already_has_home)", "Lệnh"),
    ("16", "commit, trả 200", "Lệnh"),
    ("17", "kết thúc", "Lệnh"),
]
end1 = table_after(cap, "Bảng 1. Nút của đồ thị dòng và dòng lệnh tương ứng.", nodes, (1.2, 12.0, 2.6), 9.5)

paths = [
    ("Đường", "Đường chạy (nút)", "Input", "Expected output", "Test tự động (kết quả)"),
    ("P1", "1-3-6-8-9-10-12-14-16-17", "Chưa có nhà, chưa thử lần nào, mã HOPLE", "200, thành member daily", "test_an_invited_person_joins_seeing_days_only_and_the_code_works_once (đạt)"),
    ("P2", "1-2-17", "Khách demo, mã HOPLE", "403 guest_cannot_join", "test_a_demo_guest_cannot_join_a_household (đạt)"),
    ("P3", "1-3-4-6-8-9-10-12-14-16-17", "Vừa đoán sai 1 lần, rồi gửi mã HOPLE", "200, thành member daily", "test_a_wrong_code_then_the_right_one_joins, bước 2 (viết thêm, đạt)"),
    ("P4", "1-3-4-5-3-6-8-9-10-12-14-16-17", "10 lượt thử cũ hơn 15 phút, mã HOPLE", "200, lượt cũ bị bỏ", "test_tries_older_than_the_window_no_longer_count (viết thêm, đạt)"),
    ("P5", "1-3-4-6-7-17", "Đã có 10 lượt thử trong 15 phút", "429 invite_rate_limited", "test_an_expired_or_wrong_code_is_refused_and_guessing_stops, lần 10 (đạt)"),
    ("P6", "1-3-6-8-9-10-12-13-17", "Mã HOPLE đã quá 7 ngày", "404 invite_invalid", "test_an_expired_or_wrong_code_is_refused_and_guessing_stops, lần 1 (đạt)"),
    ("P7", "1-3-6-8-10-12-13-17", "Mã KHONGCO (không tồn tại)", "404 invite_invalid", "test_a_wrong_code_then_the_right_one_joins, bước 1 (viết thêm, đạt)"),
    ("P8", "1-3-6-8-9-10-11-17", "Mã DANGXOA của nhà đang xóa", "409 home_closing", "test_accepting_an_invite_during_the_deletion_is_409_home_closing (đạt)"),
    ("P9", "1-3-6-8-9-10-12-14-15-17", "Tài khoản đã có nhà, mã HOPLE", "409 already_has_home, mã chưa dùng", "test_a_member_of_a_home_cannot_take_an_invite_but_a_demo_viewer_can (đạt)"),
]
note = table_after(end1, "Bảng 2. Chín đường cơ sở và Test Case tương ứng.", paths, (1.5, 3.3, 3.3, 2.8, 4.9), 9)
note.add_run("Nhận xét: 9 đường đi qua cả 24 cung, mỗi nút quyết định được xét cả nhánh T và F. Chưa xét: hai tài khoản gửi cùng một mã đồng thời; mã nguồn xử lý bằng một câu UPDATE duy nhất nhưng chưa có test song song.")

# 5. real problem
problem = {
    "Vấn đề gặp phải": "người dùng có thể gia nhập một nhà đúng lúc chủ nhà duy nhất đang xóa tài khoản, khiến nhà bị xóa trong khi vừa có thành viên mới.",
    "Nguyên nhân": "xóa tài khoản chạy qua nhiều dịch vụ (saga), không xong trong một giao dịch; hai yêu cầu chạy song song nên mỗi bên không thấy thay đổi của bên kia.",
    "Cách xử lý hoặc hướng giải quyết": "dùng chung một khóa advisory theo nhà cho việc gia nhập và lúc bắt đầu saga; trong lúc saga chưa kết thúc, gia nhập trả 409 home_closing.",
    "Kết quả đạt được hoặc nội dung chưa giải quyết được": "đã có test test_a_join_and_the_owners_delete_never_both_succeed và test 409 home_closing, chạy đạt ngày 18/12/2026. Chưa giải quyết: bộ đếm lượt thử nằm trong bộ nhớ một tiến trình, chạy nhiều tiến trình thì giới hạn 10 lần bị chia nhỏ.",
}
for label, value in problem.items():
    by_text[label].add_run(": " + value)
    by_text[label].alignment = 0

# 6. self assessment
self_eval = by_text["Sinh viên tự đánh giá mức độ đóng góp của bản thân đối với Project và hoạt động đảm bảo chất lượng phần mềm."]
after(self_eval, "100% Project và 100% hoạt động đảm bảo chất lượng, vì nhóm chỉ có một thành viên. Đã thiết kế, bổ sung và chạy kiểm thử cho chức năng mã mời: 12/12 test đạt, đủ 6/6 luật và 9/9 đường cơ sở.", "Tự đánh giá: ")
for label in (
    "Các thông tin khai báo trong phụ lục là đúng với công việc thực tế đã thực hiện",
    "Không khai báo công việc, sản phẩm hoặc kết quả kiểm thử do người khác thực hiện như đóng góp của bản thân",
    "Có khả năng giải thích những nội dung đã khai báo khi giảng viên yêu cầu",
):
    p = by_text[label]
    p.runs[0].text = "☑ " + p.runs[0].text
name = by_text[next(k for k in by_text if k.startswith("Họ và tên sinh viên:"))]
for r in name.runs:
    r.text = ""
name.runs[0].text = "Họ và tên sinh viên: Nguyễn Trường Giang"
date = by_text[next(k for k in by_text if k.startswith("Ngày khai báo:"))]
for r in date.runs:
    r.text = ""
date.runs[0].text = "Ngày khai báo: 18/12/2026"

# One font everywhere: added runs would otherwise fall back to the document default.
from docx.oxml.ns import qn  # noqa: E402

def all_runs():
    for para in doc.paragraphs:
        yield from para.runs
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    yield from para.runs


for run in all_runs():
    run.font.name = "Times New Roman"
    run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Times New Roman")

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
