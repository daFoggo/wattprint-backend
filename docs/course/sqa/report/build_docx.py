"""Dựng báo cáo ĐBCLPM từ 00..05 (và phu-luc-*.md nếu có) bằng mẫu PTIT, xuất .docx và .pdf. Chạy uv run build_docx.py trên Windows có Word."""

# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown-it-py==4.0.0", "python-docx==1.2.0", "pywin32>=308", "pillow", "pymupdf"]
# ///

import os
import shutil
import copy
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from table_fit import fit_widths  # noqa: E402

HERE = Path(__file__).resolve().parent
# optional argument: another folder of 00..05 .md (a parallel report); output goes there
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
TEMPLATE = HERE.parent.parent / "template" / "bao-cao-ptit.docx"
OUTPUT = SRC / "bao-cao-sqa-wattprint.docx"
PDF = OUTPUT.with_suffix(".pdf")
APPENDIX = SRC.parent / "phu-luc" / "phu-luc-ca-nhan-nguyen-truong-giang.docx"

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
    "01-tong-quan.md",
    "02-phan-tich.md",
    "03-ke-hoach.md",
    "04-kiem-thu.md",
    "05-danh-gia.md",
    "06-phan-cong.md",
)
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
    doc.styles["Chú thích bảng"].paragraph_format.keep_with_next = False
    doc.styles["Chú thích hình"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # bullets carry one idea each: tighter and left-aligned so long code tokens do not stretch lines
    doc.styles["Bảng nội dung"].font.size = Pt(11)
    bullets = doc.styles["List Bullet"].paragraph_format
    bullets.line_spacing = 1.15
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
    column_count = len(rows[0])
    texts = [
        [c.children[0].content.replace("`", "").replace("**", "") if c.children else "" for c in row]
        for row in rows
    ]
    size = 11  # the "Bảng nội dung" size set in fill_template
    widths = fit_widths(texts, 16.5, size)  # A4 21 cm minus 3 + 1.5 cm margins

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
            if index == 0:  # the header stays with the first row and repeats when a table breaks across pages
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
                caption = nodes[index + 1].children[0].content.replace("`", "")
            else:
                caption = None
            add_markdown_table(doc, node)
            if caption:  # the caption sits under its table, like a figure's
                for cell in doc.tables[-1].rows[-1].cells:
                    for para in cell.paragraphs:
                        para.paragraph_format.keep_with_next = True
                add_caption(doc, caption)
        elif node.type == "paragraph":
            inline = node.children[0]
            if (
                index
                and nodes[index - 1].type == "table"
                and re.match(r"Bảng \d+\.\d+", inline.content)
            ):
                continue
            image = inline.children[0] if inline.children else None
            if image is not None and image.type == "image":
                figure = doc.add_paragraph()
                figure.alignment = WD_ALIGN_PARAGRAPH.CENTER
                figure.paragraph_format.keep_with_next = True
                figure.add_run().add_picture(
                    str((path.parent / image.attrs["src"]).resolve()), height=Cm(13)
                )
                add_caption(doc, image.content)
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
            lines = node.content.splitlines()
            for number, line in enumerate(lines):
                # a long listing may break across a page, but not after its first or before its last lines
                code = doc.add_paragraph(line, "Mã nguồn")
                code.paragraph_format.keep_with_next = number < 2 or number >= len(lines) - 3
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
            doc.Repaginate()
            body_end = doc.Content.Information(3)  # wdActiveEndPageNumber: last page before the appendix
            end = doc.Content
            end.Collapse(0)  # wdCollapseEnd
            end.InsertBreak(7)  # wdPageBreak: the personal appendix starts on its own page
            end = doc.Content
            end.Collapse(0)
            # paste with the source formatting: both files share style names with different definitions,
            # so a plain InsertFile restyles the appendix with the report's indents and breaks its tables
            source = word.Documents.Open(str(APPENDIX), ReadOnly=True, AddToRecentFiles=False)
            try:
                source.Content.Copy()
            finally:
                source.Close(False)
            end.PasteAndFormat(16)  # wdFormatOriginalFormatting
            doc.Fields.Update()
            doc.TablesOfContents(1).Update()
            doc.Repaginate()
            doc.TablesOfContents(1).UpdatePageNumbers()
            doc.Save()
            doc.ExportAsFixedFormat(str(PDF), 17)  # wdExportFormatPDF
            total = doc.ComputeStatistics(2)  # wdStatisticPages
            # the brief excludes the cover, references and the personal appendix
            print(f"pages {total}; report {body_end} incl. cover, appendix {total - body_end}")
        finally:
            doc.Close(False)
    finally:
        word.Quit()


def keep_ids_whole(doc):
    """Word breaks a line after any hyphen: TC-HD-05 and the "-" marks use non-breaking hyphens instead."""
    for t in doc.element.body.iter(qn("w:t")):
        text = t.text or ""
        cuts = sorted({m.start() + i for m in re.finditer(r'TC-HD-\d+|"-"', text) for i, c in enumerate(m.group()) if c == "-"})
        if not cuts:
            continue
        parts, start = [], 0
        for cut in cuts:
            parts.append(text[start:cut])
            start = cut + 1
        parts.append(text[start:])
        t.text = parts[0]
        anchor = t
        for part in parts[1:]:
            hyphen = OxmlElement("w:noBreakHyphen")
            anchor.addnext(hyphen)
            piece = OxmlElement("w:t")
            piece.set(qn("xml:space"), "preserve")
            piece.text = part
            hyphen.addnext(piece)
            anchor = piece
        t.set(qn("xml:space"), "preserve")


def tighten_body(doc, first):
    """The brief counts every page but the cover: body text at 13pt, 1.15 lines keeps it within 10.
    Set on the paragraphs, not on Normal, so the cover keeps the template's layout."""
    for para in doc.paragraphs[first:]:
        if para.style.name in {"Normal", "List Bullet", "List Number"}:
            para.paragraph_format.line_spacing = 1.15
            after_table = para._p.getprevious() is not None and para._p.getprevious().tag == qn("w:tbl")
            para.paragraph_format.space_before = Pt(3 if after_table else 0)
            for run in para.runs:
                run.font.size = Pt(13)


def figure_beside_code(doc, first):
    """The flow graph is tall and narrow: set it beside the code it was drawn from, so lines map to nodes at a glance."""
    figure = next(p for p in doc.paragraphs[first:] if p._p.xpath(".//w:drawing"))
    caption = figure._p.getnext()
    code = [p._p for p in doc.paragraphs[first:] if p.style.name == "Mã nguồn"]
    anchor = code[0].getprevious()
    table = doc.add_table(rows=1, cols=2)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        line = OxmlElement(f"w:{edge}")
        line.set(qn("w:val"), "nil")
        borders.append(line)
    table._tbl.tblPr.append(borders)
    row = OxmlElement("w:trPr")
    row.append(OxmlElement("w:cantSplit"))
    table.rows[0]._tr.insert(0, row)
    code_cell, figure_cell = table.rows[0].cells
    code_cell.width, figure_cell.width = Cm(12.5), Cm(4)
    for cell, moved in ((code_cell, code), (figure_cell, [figure._p, caption])):
        cell._tc.remove(cell.paragraphs[0]._p)
        for element in moved:
            cell._tc.append(element)
    for element in code:
        Paragraph(element, code_cell).paragraph_format.keep_with_next = False
    anchor.addnext(table._tbl)


def main():
    doc = fill_template()
    # Vietnamese admin-document margins (Nghị định 30/2020): more room than the template's 2.54 cm
    for section in doc.sections[1:]:
        section.top_margin = section.bottom_margin = Cm(2)
        section.left_margin, section.right_margin = Cm(3), Cm(1.5)
    # the introduction sits in the front matter on its own page, after the contents
    body = doc.element.body
    first_new = len(body) - 1  # the last child is the body's sectPr
    add_section(doc, SRC / "00-mo-dau.md", new_page=True)
    front_end = body.xpath("./w:p[w:pPr/w:sectPr]")[1]
    for element in list(body)[first_new:-1]:
        front_end.addprevious(element)
    first = len(doc.paragraphs)
    for name in SECTIONS:
        add_section(doc, SRC / name)
    tighten_body(doc, first)
    keep_ids_whole(doc)
    # the hand-drawn graph is tall and narrow: on its own line it can be read when printed
    for path in sorted(SRC.glob("phu-luc-*.md")):
        add_section(doc, path, new_page=True)
    # Word keeps an empty paragraph after the last table: make it 1pt so it never starts a blank page
    last = doc.add_paragraph()  # python-docx leaves none; Word would add a full-size one
    last.paragraph_format.space_before = last.paragraph_format.space_after = Pt(0)
    last.paragraph_format.line_spacing = Pt(1)
    mark = OxmlElement("w:rPr")  # paragraph-mark run properties: the mark itself at 1pt
    size = OxmlElement("w:sz")
    size.set(qn("w:val"), "2")
    mark.append(size)
    last._p.get_or_add_pPr().append(mark)

    with TemporaryDirectory(dir=SRC) as temporary:
        path = Path(temporary) / OUTPUT.name
        doc.save(path)
        update_in_word(path)
        saved = Document(path)  # Word stamps its own user on save: set the authors after it
        saved.core_properties.author = "Pham Chung"
        saved.core_properties.last_modified_by = "Nguyễn Trường Giang"
        saved.save(path)
        try:
            os.replace(path, OUTPUT)
        except PermissionError:  # the user has it open in Word: never close their window, leave a copy instead
            fallback = Path(os.environ["TEMP"]) / OUTPUT.name
            shutil.copy(path, fallback)
            print(f"{OUTPUT.name} is open in Word; new version saved to {fallback}")
    pdf = fitz.open(PDF)
    pdf.set_metadata({**pdf.metadata, "author": "Pham Chung"})
    pdf.saveIncr()
    pdf.close()
    print(OUTPUT)


if __name__ == "__main__":
    main()
