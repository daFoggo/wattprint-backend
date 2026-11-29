# Dựng lại docx và pdf từ BaoCao_Chang2_WattPrint.md:
#   uv run --with python-docx --with pypandoc_binary python build.py
# Chỉ cần khi sửa file .md; sửa thẳng file .docx thì xuất PDF bằng Word/LibreOffice.
import subprocess
import tempfile
from pathlib import Path

import pypandoc
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
NAME = "BaoCao_Chang2_WattPrint"
FONT = "Times New Roman"
CENTER, RIGHT, JUSTIFY, LEFT = (WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT,
                                WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.LEFT)


def set_fonts(rpr, name=FONT):
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in list(rf.attrib):  # theme fonts would override the explicit name
        del rf.attrib[a]
    for a in ("ascii", "hAnsi", "eastAsia", "cs"):
        rf.set(qn(f"w:{a}"), name)


def style(doc, name, size=13, bold=None, italic=None, align=None, before=None, after=None,
          line=None, indent=None, keep=None, font=FONT):
    try:
        s = doc.styles[name]
    except KeyError:
        s = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = doc.styles["Normal"]
    set_fonts(s.element.get_or_add_rPr(), font)
    s.font.size = Pt(size)
    s.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        s.font.bold = bold
    if italic is not None:
        s.font.italic = italic
    if s.type == WD_STYLE_TYPE.PARAGRAPH:
        pf = s.paragraph_format
        if align is not None:
            pf.alignment = align
        if before is not None:
            pf.space_before = Pt(before)
        if after is not None:
            pf.space_after = Pt(after)
        if line is not None:
            pf.line_spacing = line
        if indent is not None:
            pf.left_indent = Cm(indent)
        if keep is not None:
            pf.keep_with_next = keep


def page_field(paragraph):
    run = paragraph.add_run()
    for tag, attr in (("w:fldChar", "begin"), ("w:instrText", None), ("w:fldChar", "end")):
        el = OxmlElement(tag)
        if attr:
            el.set(qn("w:fldCharType"), attr)
        else:
            el.set(qn("xml:space"), "preserve")
            el.text = "PAGE"
        run._r.append(el)


def make_reference(path):
    path.write_bytes(subprocess.run(
        [pypandoc.get_pandoc_path(), "--print-default-data-file", "reference.docx"],
        check=True, capture_output=True).stdout)
    doc = Document(path)
    style(doc, "Normal")
    for name in ("Body Text", "First Paragraph"):
        style(doc, name, align=JUSTIFY, before=0, after=6, line=1.15)
    style(doc, "Compact", before=0, after=3, line=1.15)
    style(doc, "Block Text", indent=0.8, before=0, after=4, line=1.15, italic=False)
    style(doc, "Heading 1", size=15, bold=True, before=16, after=6, keep=True)
    style(doc, "Heading 2", size=13.5, bold=True, before=10, after=4, keep=True)
    style(doc, "Image Caption", size=12, italic=True, align=CENTER, before=2, after=10)
    style(doc, "Table Caption", size=12, italic=True, align=CENTER, before=8, after=4, keep=True)
    for name in ("Figure", "Captioned Figure"):
        style(doc, name, align=CENTER, before=6, after=0, keep=True)
    style(doc, "Bia Lon", size=18, bold=True, align=CENTER, before=0, after=8)
    style(doc, "Bia Vua", size=13, bold=True, align=CENTER, before=0, after=6)
    style(doc, "Bia Ten", size=14, bold=True, align=CENTER, before=14, after=6)
    style(doc, "Ky Ten", align=CENTER, before=0, after=0, indent=8.5, keep=True)
    doc.styles["Verbatim Char"].font.size = Pt(11.5)
    set_fonts(doc.styles["Verbatim Char"].element.get_or_add_rPr(), "Courier New")

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.different_first_page_header_footer = True  # no page number on the cover
    footer = sec.footer.paragraphs[0]
    footer.alignment = CENTER
    page_field(footer)
    doc.save(path)


def borders(table):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "000000")
        b.append(el)
    tblPr.append(b)


def shade(cell, fill="E7E6E6"):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def polish(path):
    doc = Document(path)
    text_width = doc.sections[0].page_width - doc.sections[0].left_margin - doc.sections[0].right_margin
    for i, table in enumerate(doc.tables):
        cols = table._tbl.tblGrid.gridCol_lst  # pandoc leaves the grid narrower than the page
        total = sum(c.w for c in cols)
        for c in cols:
            c.w = int(c.w * text_width / total)
        if table._tbl.xpath(".//w:drawing"):  # side-by-side pictures: no grid lines
            for cell in table._cells:
                for p in cell.paragraphs:
                    p.alignment = CENTER
            continue
        borders(table)
        for r, row in enumerate(table.rows):
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.alignment = LEFT
                    p.paragraph_format.space_after = Pt(0)
                    for run in p.runs:
                        run.font.size = Pt(11)
                        if r == 0:
                            run.font.bold = True
                if r == 0:
                    shade(cell)
        if i == 0:  # cover: "cả đội" rows span the three member columns
            for row in table.rows:
                cells = row.cells
                if not cells[2].text.strip() and not cells[3].text.strip():
                    cells[1].merge(cells[3])
            for row in table.rows:
                for run in row.cells[0].paragraphs[0].runs:
                    run.font.bold = True
    for p in doc.paragraphs:  # an image without caption sits in a body paragraph
        if p._p.xpath(".//w:drawing") and not p.text.strip():
            p.alignment = CENTER
    doc.save(path)


def main():
    work = Path(tempfile.mkdtemp())
    ref = work / "reference.docx"
    make_reference(ref)
    docx = HERE / f"{NAME}.docx"
    pypandoc.convert_file(str(HERE / f"{NAME}.md"), "docx", outputfile=str(docx),
                          extra_args=[f"--reference-doc={ref}", f"--resource-path={HERE}"])
    polish(docx)
    subprocess.run(["soffice", f"-env:UserInstallation=file://{work}/lo", "--headless",
                    "--convert-to", "pdf", "--outdir", str(HERE), str(docx)],
                   check=True, capture_output=True)
    print(docx, HERE / f"{NAME}.pdf", sep="\n")


if __name__ == "__main__":
    main()
