"""Dựng báo cáo SOA từ ch01..ch08 bằng mẫu PTIT, xuất .docx và .pdf. Chạy uv run build_docx.py trên Windows có Word."""

# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown-it-py==4.0.0", "python-docx==1.2.0", "pillow>=11", "pywin32>=308"]
# ///

import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import win32com.client
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode
from PIL import Image

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent.parent / "template" / "bao-cao-ptit.docx"
OUTPUT = HERE / "bao-cao-soa-wattprint.docx"
PDF = OUTPUT.with_suffix(".pdf")

COVER = {
    "MÔN: [TÊN MÔN HỌC]": "MÔN: PHÁT TRIỂN PHẦN MỀM HƯỚNG DỊCH VỤ",
    "ĐỀ TÀI: [TÊN ĐỀ TÀI]": (
        "ĐỀ TÀI: WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và "
        "Trợ lý năng lượng cá nhân hóa cho gia đình"
    ),
    "[Học hàm, họ tên giảng viên]": "Nguyễn Việt Dũng",
    "[Mã lớp học phần]": "INT1448-20261-01",
}
ABSTRACT = (
    "WattPrint theo dõi điện năng theo từng thiết bị trong nhà và có trợ lý Wappi trả lời câu hỏi về "
    "tiền điện. Báo cáo trình bày backend của WattPrint theo kiến trúc hướng dịch vụ, gồm năm service "
    "account, energy, copilot, notification và text2sql. Mỗi service có mã nguồn, cơ sở dữ liệu và "
    "OpenAPI riêng, đứng sau một cổng Envoy duy nhất.",
    "Các service gọi nhau qua một lớp HTTP dùng chung có timeout, thử lại, circuit breaker và bulkhead, "
    "và báo cho nhau qua RabbitMQ với outbox, inbox và hàng đợi lỗi. Xóa tài khoản chạy bằng saga qua "
    "bốn bên. Khi tắt từng cơ sở dữ liệu hay service, chỉ các route cần đến thành phần đó trả lỗi 503 "
    "hoặc 504 có mã rõ ràng. Cả hệ thống 22 container chạy bằng một lệnh Docker Compose, qua 64 yêu cầu "
    "Postman và hơn 2 000 test tự động.",
)
AI_USE = (
    "Nhóm dùng các trợ lý AI Claude, Gemini và Codex để tra cứu tài liệu, gợi ý mã, rà soát mã và "
    "soạn nháp một phần tài liệu. Nhóm đọc lại, chạy thử và kiểm chứng mọi nội dung trước khi đưa vào "
    "sản phẩm và báo cáo, và chịu trách nhiệm về toàn bộ nội dung.",
)
REFERENCES = (
    "C. Richardson, Pattern: API Gateway. https://microservices.io/patterns/apigateway.html",
    "C. Richardson, Pattern: Database per service. "
    "https://microservices.io/patterns/data/database-per-service.html",
    "Envoy, JWT Authentication filter. "
    "https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/jwt_authn_filter",
    "Envoy, External Authorization filter. "
    "https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter",
    "IETF, RFC 9110: HTTP Semantics. https://www.rfc-editor.org/rfc/rfc9110",
    "IETF, The Idempotency-Key HTTP Header Field (draft). "
    "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/",
    "RabbitMQ, Quorum Queues. https://www.rabbitmq.com/docs/quorum-queues",
    "RabbitMQ, Dead Letter Exchanges. https://www.rabbitmq.com/docs/dlx",
    "C. Richardson, Pattern: Transactional outbox. "
    "https://microservices.io/patterns/data/transactional-outbox.html",
    "RabbitMQ, Consumer Acknowledgements and Publisher Confirms. https://www.rabbitmq.com/docs/confirms",
    "C. Richardson, Pattern: Saga. https://microservices.io/patterns/data/saga.html",
    "M. Fowler, CircuitBreaker. https://martinfowler.com/bliki/CircuitBreaker.html",
    "Microsoft, Bulkhead pattern. https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead",
    "Envoy, Circuit breaking. "
    "https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking",
)
FIG_WIDTHS = {
    "ch02-luong-chinh.png": 16,
    "ch03-kien-truc-tong-the.png": 11.5,  # turned clockwise to fill a portrait page
    "h4-1-request-path.png": 14,
    "h5-2-events.png": 15,
    "h5-3-saga.png": 16,
    "h5-4-wappi.png": 15,
    "breaker-states.png": 16,
    "web-tong-quan.png": 16,
    "web-thiet-bi.png": 16,
    "app-tong-quan.png": 16,
    "app-hoa-don.png": 16,
    "web-wappi.png": 16,
}
ROTATE = {"ch03-kien-truc-tong-the.png"}
TABLE_WIDTHS = {
    ("Vai trò", 4): (2.9, 2.0, 5.9, 5.1),
    ("#", 4): (0.8, 7.0, 2.6, 5.5),
    ("Thành viên (MSV)", 4): (4.4, 3.4, 3.4, 4.7),
    ("Service", 5): (2.9, 4.4, 4.3, 2.4, 1.9),
    ("Container", 4): (3.1, 2.6, 5.3, 4.9),
    ("Lớp", 3): (2.6, 6.8, 6.5),
    ("Service", 4): (2.9, 5.5, 2.5, 5.0),
    ("Mã", 3): (1.4, 6.6, 7.9),
    ("Route", 2): (7.9, 8.0),
    ("Yêu cầu", 2): (8.4, 7.5),
    ("Kiểu", 3): (3.6, 5.4, 6.9),
    ("Thông số", 3): (4.2, 4.4, 7.3),
    ("Khóa định tuyến", 4): (4.6, 2.5, 4.3, 4.5),
    ("Đường gọi", 4): (5.0, 3.6, 3.2, 4.1),
    ("Route", 6): (4.3, 2.3, 2.6, 2.3, 2.2, 2.2),
    ("Kịch bản", 3): (3.4, 6.2, 6.3),
    ("Pha", 3): (6.4, 4.4, 5.1),
    ("Nhóm", 2): (4.4, 11.5),
    ("Nhóm biến", 3): (3.2, 7.4, 5.3),
    ("Job", 2): (2.4, 13.5),
    ("Collection", 4): (3.4, 3.4, 3.4, 5.7),
    ("Service", 3): (2.9, 8.0, 5.0),
    ("Yêu cầu", 3): (5.6, 6.6, 3.7),
    ("Phần mở rộng", 3): (4.4, 7.6, 3.9),
    ("Hạn chế", 3): (5.0, 5.4, 5.5),
}
PARSER = MarkdownIt("commonmark").enable("table")


def field(paragraph, instruction):
    element = OxmlElement("w:fldSimple")
    element.set(qn("w:instr"), instruction)
    paragraph._p.append(element)


def fill_template():
    doc = Document(TEMPLATE)
    body = doc.element.body
    dividers = [p._p for p in doc.paragraphs if p._p.xpath("./w:pPr/w:sectPr")]
    cover_end, front_end = dividers
    cover_end_at = body.index(cover_end)
    for element in list(body)[cover_end_at + 1 : -1]:
        if element is not front_end:
            body.remove(element)

    for element in body.xpath(".//w:p"):
        para = Paragraph(element, doc)
        if para.text in COVER:
            runs = [run for run in para.runs if run.text]
            existing = para.text
            label, _, _ = existing.partition(" [")
            if len(runs) > 1 and runs[0].text.strip() == label.strip():
                runs[1].text = COVER[existing][len(runs[0].text) :]
                for run in runs[2:]:
                    run.text = ""
            else:
                runs[0].text = COVER[existing]
                for run in runs[1:]:
                    run.text = ""
        for run in para.runs:
            if run.style.name == "Điền vào":
                run.style = None
            run.font.highlight_color = None

    # the template indents the member rows further than the rows above them
    cover = doc.tables[0]
    for row in cover.rows[1:]:
        for top, cell in zip(cover.rows[0].cells, row.cells, strict=True):
            cell.paragraphs[0].paragraph_format.left_indent = top.paragraphs[0].paragraph_format.left_indent
    for section in doc.sections:  # the page number sits in a content control, out of .paragraphs
        for element in section.footer._element.xpath(".//w:p"):
            Paragraph(element, section.footer).alignment = WD_ALIGN_PARAGRAPH.CENTER

    for name in ("Chú thích bảng", "Chú thích hình"):
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH).base_style = doc.styles["Caption"]
    doc.styles["Chú thích bảng"].paragraph_format.keep_with_next = True
    doc.styles["Chú thích hình"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def front_paragraph(text="", style=None):
        para = doc.add_paragraph(text, style)
        front_end.addprevious(para._p)
        return para

    front_paragraph("Tóm tắt", "Front Heading")
    for text in ABSTRACT:
        front_paragraph(text)
    front_paragraph("Khai báo sử dụng AI", "Front Heading")
    for text in AI_USE:
        front_paragraph(text)
    front_paragraph("Mục lục", "TOC Heading")
    field(front_paragraph(), r'TOC \o "1-3" \h \z \u')
    for label, category in (("hình", "Figure"), ("bảng", "Table")):
        front_paragraph(f"Danh mục {label}", "Front Heading")
        field(front_paragraph(), rf'TOC \h \z \c "{category}"')
    return doc


def add_caption(doc, text, category):
    label, _, separator = re.match(r"^(Hình|Bảng) (\d+\.\d+)(\.? )", text).groups()
    caption = doc.add_paragraph(style=f"Chú thích {label.lower()}")
    caption.add_run(f"{label} ")
    field(caption, r"STYLEREF 1 \s")
    caption.add_run(".")
    field(caption, rf"SEQ {category} \s 1")
    caption.add_run(separator + re.sub(r"^(Hình|Bảng) \d+\.\d+\.? ", "", text))


def add_inline(paragraph, nodes, bold=False, italic=False):
    for node in nodes:
        if node.type in {"text", "code_inline"}:
            run = paragraph.add_run(node.content)
            run.bold = bold or None
            run.italic = italic or None
            if node.type == "code_inline":
                run.font.name = "Consolas"
                run.font.size = Pt(10)
        elif node.type in {"softbreak", "hardbreak"}:
            paragraph.add_run(" ")
        elif node.type in {"strong", "em", "link", "inline"}:
            add_inline(paragraph, node.children, bold or node.type == "strong", italic or node.type == "em")
        else:
            raise ValueError(f"Inline Markdown không hỗ trợ: {node.type}")


def add_markdown_table(doc, node):
    rows = [row.children for group in node.children for row in group.children]
    header = rows[0][0].children[0].content
    column_count = len(rows[0])
    widths = TABLE_WIDTHS.get((header, column_count), (15.9 / column_count,) * column_count)
    assert len(widths) == column_count, (header, column_count)

    table = doc.add_table(rows=len(rows), cols=column_count)
    table.style = "Bảng báo cáo"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for column, width in zip(table.columns, widths, strict=True):
        column.width = Cm(width)
    for index, (row, contents) in enumerate(zip(table.rows, rows, strict=True)):
        properties = row._tr.get_or_add_trPr()
        properties.append(OxmlElement("w:cantSplit"))
        if index == 0:
            properties.append(OxmlElement("w:tblHeader"))
        for cell, markdown, width in zip(row.cells, contents, widths, strict=True):
            cell.width = Cm(width)
            para = cell.paragraphs[0]
            para.style = "Bảng tiêu đề cột" if index == 0 else "Bảng nội dung"
            add_inline(para, markdown.children)
            # a short table stays on one page; a long one keeps at least its header with the first row
            if index == 0 or (len(rows) <= 8 and index < len(rows) - 1):
                para.paragraph_format.keep_with_next = True


def new_list_number(doc):
    """A fresh numbering for one ordered list, so each list starts at 1 instead of running on."""
    numbering = doc.part.numbering_part.element
    style_num = doc.styles["List Number"].element.pPr.numPr.numId.val
    abstract = numbering.xpath(f'./w:num[@w:numId="{style_num}"]/w:abstractNumId')[0].get(qn("w:val"))
    num_id = max(int(n.get(qn("w:numId"))) for n in numbering.xpath("./w:num")) + 1
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(num_id))
    ref = OxmlElement("w:abstractNumId")
    ref.set(qn("w:val"), abstract)
    override = OxmlElement("w:lvlOverride")
    override.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:startOverride")
    start.set(qn("w:val"), "1")
    override.append(start)
    num.extend([ref, override])
    numbering.append(num)
    return num_id


def set_number(para, num_id):
    numbering = para._p.get_or_add_pPr().get_or_add_numPr()
    numbering.get_or_add_ilvl().val = 0
    numbering.get_or_add_numId().val = num_id


def add_chapter(doc, path):
    nodes = SyntaxTreeNode(PARSER.parse(path.read_text(encoding="utf-8"))).children
    for index, node in enumerate(nodes):
        if node.type == "heading":
            level = int(node.tag[1])
            text = re.sub(r"^(?:Chương )?\d+(?:\.\d+)*\.?\s+", "", node.children[0].content)
            heading = doc.add_heading(text.upper() if level == 1 else text, level)
            if level == 1:
                heading.paragraph_format.page_break_before = True
                heading.paragraph_format.space_before = Pt(18)
        elif node.type == "table":
            if index + 1 < len(nodes) and re.match(r"Bảng \d+\.\d+", nodes[index + 1].children[0].content):
                caption = nodes[index + 1].children[0].content.replace("`", "")
                add_caption(doc, caption, "Table")
            add_markdown_table(doc, node)
        elif node.type == "paragraph":
            inline = node.children[0]
            if index and nodes[index - 1].type == "table" and re.match(r"Bảng \d+\.\d+", inline.content):
                continue
            if len(inline.children) == 1 and inline.children[0].type == "image":
                image = inline.children[0]
                source = HERE / image.attrGet("src")
                para = doc.add_paragraph(style="Hình")
                para.paragraph_format.keep_with_next = True
                if source.name in ROTATE:
                    rotated = Path(TEMP.name) / source.name
                    Image.open(source).rotate(-90, expand=True).save(rotated)  # clockwise
                    source = rotated
                picture = para.add_run().add_picture(str(source), width=Cm(FIG_WIDTHS[source.name]))
                picture._inline.docPr.set("descr", image.content)
                add_caption(doc, image.content, "Figure")
            else:
                paragraph = doc.add_paragraph()
                if index + 1 < len(nodes) and nodes[index + 1].type in {"fence", "bullet_list", "ordered_list"}:
                    paragraph.paragraph_format.keep_with_next = True  # the sentence that introduces a block
                add_inline(paragraph, node.children)
        elif node.type in {"bullet_list", "ordered_list"}:
            style = "List Bullet" if node.type == "bullet_list" else "List Number"
            num_id = new_list_number(doc) if node.type == "ordered_list" else None
            for item in node.children:
                for para in item.children:
                    paragraph = doc.add_paragraph(style=style)
                    if num_id:
                        set_number(paragraph, num_id)
                    add_inline(paragraph, para.children)
        elif node.type == "fence":
            for line in node.content.splitlines():
                doc.add_paragraph(line, "Mã nguồn")
        elif node.type == "blockquote":
            for para in node.children:
                add_inline(doc.add_paragraph(style="Ghi chú"), para.children)
        elif node.type != "hr":
            raise ValueError(f"Markdown không hỗ trợ trong {path.name}: {node.type}")


def update_in_word(path):
    word = win32com.client.DispatchEx("Word.Application")
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(str(path), AddToRecentFiles=False)
        try:
            doc.Fields.Update()
            assert doc.TablesOfContents.Count == 1 and doc.TablesOfFigures.Count == 2
            doc.TablesOfContents(1).Update()
            for figures in doc.TablesOfFigures:
                figures.Update()
            doc.Repaginate()
            doc.TablesOfContents(1).UpdatePageNumbers()
            for figures in doc.TablesOfFigures:
                figures.UpdatePageNumbers()
            doc.Save()
            doc.ExportAsFixedFormat(str(PDF), 17)  # wdExportFormatPDF
            print("pages", doc.ComputeStatistics(2))  # wdStatisticPages
        finally:
            doc.Close(False)
    finally:
        word.Quit()


def main():
    global TEMP
    TEMP = TemporaryDirectory()
    doc = fill_template()
    chapters = sorted(HERE.glob("ch[0-9][0-9]-*.md"))
    assert len(chapters) == 8, chapters
    for chapter in chapters:
        add_chapter(doc, chapter)
    heading = doc.add_paragraph("TÀI LIỆU THAM KHẢO", "Heading Unnumbered")
    heading.paragraph_format.page_break_before = True
    for source in REFERENCES:
        doc.add_paragraph(f"{source} (truy cập 18/12/2026).", "Tài liệu tham khảo")

    with TemporaryDirectory(dir=HERE) as temporary:
        path = Path(temporary) / OUTPUT.name
        doc.save(path)
        update_in_word(path)
        os.replace(path, OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
