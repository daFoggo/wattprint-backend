"""Dựng báo cáo ĐBCLPM từ 00..05 (và phu-luc-*.md nếu có) bằng mẫu PTIT, xuất .docx và .pdf. Chạy uv run build_docx.py trên Windows có Word."""

# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown-it-py==4.0.0", "python-docx==1.2.0", "pywin32>=308"]
# ///

import os
import copy
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import win32com.client
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, Twips
from docx.text.paragraph import Paragraph
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

HERE = Path(__file__).resolve().parent
# optional argument: another folder of 00..05 .md (a parallel report); output goes there
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
TEMPLATE = HERE.parent.parent / "template" / "bao-cao-ptit.docx"
OUTPUT = SRC / "bao-cao-sqa-wattprint.docx"
PDF = OUTPUT.with_suffix(".pdf")

COVER = {
    "MÔN: [TÊN MÔN HỌC]": "MÔN: ĐẢM BẢO CHẤT LƯỢNG PHẦN MỀM",
    "ĐỀ TÀI: [TÊN ĐỀ TÀI]": (
        "ĐỀ TÀI: WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và "
        "Trợ lý năng lượng cá nhân hóa cho gia đình"
    ),
    "[Học hàm, họ tên giảng viên]": "Phạm Đình Chung",
    "[Mã lớp học phần]": "INT1416-20261-01",
}
MEMBERS = {"Nguyễn Trường Giang"}  # cover rows kept; the template lists the whole team
SECTIONS = (
    "01-chuc-nang.md",
    "02-ly-thuyet.md",
    "03-hop-den.md",
    "04-hop-trang.md",
    "05-nhan-xet.md",
)
TABLE_WIDTHS = {
    ("Mục", 2): (4.4, 11.5),
    ("Mục", 3): (3.0, 6.45, 6.45),
    ("Ý", 3): (2.7, 6.6, 6.6),
    ("Mục", 4): (3.1, 4.27, 4.27, 4.26),
    ("Điều kiện và hành động", 7): (6.3, 1.6, 1.6, 1.6, 1.6, 1.6, 1.6),
    ("Mã", 2): (1.2, 14.7),
    ("Test Case ID và Test Objective", 5): (3.0, 4.9, 1.8, 1.3, 4.9),
    ("Test Case", 6): (2.3, 3.0, 2.0, 2.9, 2.6, 3.1),
}
PARSER = MarkdownIt("commonmark").enable("table")


def fill_template():
    doc = Document(TEMPLATE)
    body = doc.element.body
    cover_end, front_end = [p._p for p in doc.paragraphs if p._p.xpath("./w:pPr/w:sectPr")]
    # front matter keeps only the table of contents; the template's samples go
    for element in list(body)[body.index(cover_end) + 1 : -1]:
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

    cover = doc.tables[0]
    for row in list(cover.rows[3:]):
        if row.cells[0].text not in MEMBERS:
            row._tr.getparent().remove(row._tr)
    # one member: "Họ và tên : <name>" and "MSV : <id>" rows replace the name/MSV list
    header, member = cover.rows[2], cover.rows[3]
    name, student_id = member.cells[0].text.strip(), member.cells[2].text.strip()
    for old in (header, member):  # the "Mã lớp" row has the wide value cell, so names do not wrap
        old._tr.addprevious(copy.deepcopy(cover.rows[1]._tr))
        old._tr.getparent().remove(old._tr)
    for row, (label, value) in zip(cover.rows[2:4], [("Họ và tên", name), ("MSV", student_id)], strict=True):
        for cell, text in ((row.cells[0], label), (row.cells[2], value)):
            runs = [run for run in cell.paragraphs[0].runs if run.text]
            runs[0].text = text
            for run in runs[1:]:
                run.text = ""
    # widen the value column so the member name stays on one line
    cover._tbl.tblGrid.findall(qn("w:gridCol"))[2].set(qn("w:w"), "3800")
    for row in cover.rows:
        row.cells[2].width = Twips(3800)
    for row in cover.rows[
        1:
    ]:  # the template indents the member rows further than the rows above them
        for top, cell in zip(cover.rows[0].cells, row.cells, strict=True):
            cell.paragraphs[0].paragraph_format.left_indent = top.paragraphs[
                0
            ].paragraph_format.left_indent
    for section in doc.sections:  # the page number sits in a content control, out of .paragraphs
        for element in section.footer._element.xpath(".//w:p"):
            Paragraph(element, section.footer).alignment = WD_ALIGN_PARAGRAPH.CENTER

    for name in ("Chú thích bảng", "Chú thích hình"):
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH).base_style = doc.styles["Caption"]
    doc.styles["Chú thích bảng"].paragraph_format.keep_with_next = True
    doc.styles["Chú thích hình"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # bullets carry one idea each: tighter and left-aligned so long code tokens do not stretch lines
    bullets = doc.styles["List Bullet"].paragraph_format
    bullets.line_spacing = 1.2
    bullets.space_after = Pt(3)
    bullets.alignment = WD_ALIGN_PARAGRAPH.LEFT

    title = doc.add_paragraph("Mục lục", "TOC Heading")
    toc = doc.add_paragraph()
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), r'TOC \o "1-3" \h \z \u')
    toc._p.append(field)
    front_end.addprevious(title._p)
    front_end.addprevious(toc._p)
    return doc


def add_caption(doc, text):
    # numbers come from the Markdown: with no chapter heading, STYLEREF 1 has nothing to read
    doc.add_paragraph(text, f"Chú thích {text.split()[0].lower()}")


def add_heading(doc, text, level):
    """Plain section heading "1." / "1.1." as written in the Markdown, without the chapter numbering."""
    heading = doc.add_paragraph(text, f"Heading {level + 1}")
    numbering = heading._p.get_or_add_pPr().get_or_add_numPr()
    numbering.get_or_add_ilvl().val = 0
    numbering.get_or_add_numId().val = 0  # 0 switches off the style's list numbering
    heading.paragraph_format.left_indent = Cm(0)
    heading.paragraph_format.first_line_indent = Cm(0)
    return heading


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
            add_inline(
                paragraph, node.children, bold or node.type == "strong", italic or node.type == "em"
            )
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
            if index == 0 or (len(rows) <= 8 and index < len(rows) - 1):
                para.paragraph_format.keep_with_next = True


def new_list_number(doc):
    """A fresh numbering for one ordered list, so each list starts at 1 instead of running on."""
    numbering = doc.part.numbering_part.element
    style_num = doc.styles["List Number"].element.pPr.numPr.numId.val
    abstract = numbering.xpath(f'./w:num[@w:numId="{style_num}"]/w:abstractNumId')[0].get(
        qn("w:val")
    )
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


def add_section(doc, path, new_page=False):
    nodes = SyntaxTreeNode(PARSER.parse(path.read_text(encoding="utf-8"))).children
    for index, node in enumerate(nodes):
        if node.type == "heading":
            level = int(node.tag[1])
            heading = add_heading(doc, node.children[0].content, level)
            # sections run on to fit the page cap; the introduction and appendices start a new page
            heading.paragraph_format.page_break_before = new_page and level == 1
        elif node.type == "table":
            if index + 1 < len(nodes) and re.match(
                r"Bảng \d+\.\d+", nodes[index + 1].children[0].content
            ):
                add_caption(doc, nodes[index + 1].children[0].content.replace("`", ""))
            add_markdown_table(doc, node)
        elif node.type == "paragraph":
            inline = node.children[0]
            if (
                index
                and nodes[index - 1].type == "table"
                and re.match(r"Bảng \d+\.\d+", inline.content)
            ):
                continue
            paragraph = doc.add_paragraph()
            if index + 1 < len(nodes) and nodes[index + 1].type in {
                "fence",
                "bullet_list",
                "ordered_list",
            }:
                paragraph.paragraph_format.keep_with_next = True
            add_inline(paragraph, node.children)
        elif node.type in {"bullet_list", "ordered_list"}:
            style = "List Bullet" if node.type == "bullet_list" else "List Number"
            num_id = new_list_number(doc) if node.type == "ordered_list" else None
            for item in node.children:
                for para in item.children:
                    paragraph = doc.add_paragraph(style=style)
                    if num_id:
                        numbering = paragraph._p.get_or_add_pPr().get_or_add_numPr()
                        numbering.get_or_add_ilvl().val = 0
                        numbering.get_or_add_numId().val = num_id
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
            doc.TablesOfContents(1).Update()
            doc.Repaginate()
            doc.TablesOfContents(1).UpdatePageNumbers()
            doc.Save()
            doc.ExportAsFixedFormat(str(PDF), 17)  # wdExportFormatPDF
            total = doc.ComputeStatistics(2)  # wdStatisticPages
            # absolute page numbers (wdActiveEndPageNumber); body = first heading to the appendix
            starts = [
                p.Range.Information(3)
                for p in doc.Paragraphs
                if p.OutlineLevel == 2  # wdOutlineLevel2; style names are localised in Word
                and p.Range.Text.startswith(("1. ", "Phụ lục"))
            ]
            body_pages = (starts[1] if len(starts) > 1 else total + 1) - starts[0]
            print(
                f"pages {total}; report body {body_pages} (cap 5: 4 shared + 1 personal, merged here; cover, contents, intro excluded)"
            )
        finally:
            doc.Close(False)
    finally:
        word.Quit()


def main():
    doc = fill_template()
    # the introduction sits in the front matter on its own page, outside the 4-page body
    body = doc.element.body
    first_new = len(body) - 1  # the last child is the body's sectPr
    add_section(doc, SRC / "00-mo-dau.md", new_page=True)
    front_end = body.xpath("./w:p[w:pPr/w:sectPr]")[1]
    for element in list(body)[first_new:-1]:
        front_end.addprevious(element)
    for name in SECTIONS:
        add_section(doc, SRC / name)
    for path in sorted(SRC.glob("phu-luc-*.md")):
        add_section(doc, path, new_page=True)

    with TemporaryDirectory(dir=SRC) as temporary:
        path = Path(temporary) / OUTPUT.name
        doc.save(path)
        update_in_word(path)
        os.replace(path, OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
