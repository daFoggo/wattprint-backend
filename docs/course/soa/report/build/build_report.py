"""Build BaoCao-SOA-WattPrint.docx from report/*.md (stdlib only).

Usage: python build_report.py   (then finalize.ps1 updates fields and exports the PDF; build.ps1 runs both)
Base: docs/course/soa/template/ref_style.docx (styles, footers, section/page-border layout are reused).
"""
import re, sys, zipfile, subprocess, shutil, struct, io
from pathlib import Path
from xml.sax.saxutils import escape

BUILD = Path(__file__).resolve().parent
REPORT = BUILD.parent
SOA = REPORT.parent
FIG = REPORT / "figures"
PNG = BUILD / "png"
TEMPLATE = SOA / "template" / "ref_style.docx"
OUT = SOA / "BaoCao-SOA-WattPrint.docx"
CHROME = next(p for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] if Path(p).exists())
FILES = ["01-bai-toan", "02-kien-truc", "03-api", "04-do-tin-cay", "05-trien-khai-kiem-thu",
         "06-danh-gia-han-che", "07-gateway-envoy", "08-kien-truc-muc-tieu", "99-phu-luc"]
TEXT_W = 9071            # twips between margins, portrait
# every figure gets its own landscape page (A4 landscape, 1 cm side margins) so the 8-9 unit labels stay >= ~6.5 pt
LAND_W_CM, LAND_H_CM = 27.7, 15.2   # figure box on a landscape page (page minus margins, heading and caption)

# ---------- figures: SVG -> PNG with headless Chrome ----------
PAD = 10   # units of margin kept around the trimmed content

def _chrome(*args):
    return subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", *args],
                          check=True, capture_output=True, timeout=120, text=True, encoding="utf-8")

def render_svg(svg: Path) -> tuple[Path, float, float]:
    """Return (png, height/width, width in svg units) of the content with the empty margin trimmed. PNG is ~2400 px wide."""
    src = svg.read_text(encoding="utf-8")
    inner = re.sub(r"<\?xml[^>]*\?>", "", src)
    PNG.mkdir(exist_ok=True)
    out, meta, html = PNG / (svg.stem + ".png"), PNG / (svg.stem + ".json"), PNG / (svg.stem + ".html")
    if not out.exists() or out.stat().st_mtime < svg.stat().st_mtime or not meta.exists():
        # pass 1: bounding box of everything except the full-canvas background rect
        html.write_text('<html><body style="margin:0">' + inner + '<pre id="o"></pre><script>'
            'const s=document.querySelector("svg");const bg=s.querySelector(\'rect[width="100%"]\');if(bg)bg.remove();'
            'const b=s.getBBox();document.getElementById("o").textContent="BOX "+[b.x,b.y,b.width,b.height].join(" ");</script></body></html>', encoding="utf-8")
        mm = re.search(r"BOX ([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)", _chrome("--dump-dom", html.as_uri()).stdout)
        x, y, w, h = (float(v) for v in mm.groups())
        x, y, w, h = x - PAD, y - PAD, w + 2 * PAD, h + 2 * PAD
        # pass 2: screenshot of the cropped viewBox on the figure's own background colour
        crop = re.sub(r'viewBox="[^"]*"', f'viewBox="{x:g} {y:g} {w:g} {h:g}" width="{w:g}" height="{h:g}"', inner, count=1)
        html.write_text('<html><body style="margin:0;background:#f5f5f5">' + crop + '</body></html>', encoding="utf-8")
        _chrome(f"--force-device-scale-factor={2400 / w:.4f}", f"--window-size={int(w) + 1},{int(h) + 1}", f"--screenshot={out}", html.as_uri())
        meta.write_text(f"{w:g} {h:g}")
    w, h = (float(v) for v in meta.read_text().split())
    return out, h / w, w

# ---------- inline markdown -> runs ----------
INLINE = re.compile(r"(\x60[^\x60]+\x60)|(\*\*.+?\*\*)|(\[[^\]]+\]\([^)]+\))|(\*[^*\s][^*]*?\*)")

def run(text, b=False, i=False, code=False, hl=False, sz=None):
    if not text:
        return ""
    rpr = ""
    if code:
        rpr += '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
    if b: rpr += "<w:b/><w:bCs/>"
    if i: rpr += "<w:i/><w:iCs/>"
    if sz: rpr += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    if hl: rpr += '<w:highlight w:val="yellow"/>'
    return f'<w:r>{"<w:rPr>"+rpr+"</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'

def inline(text, sz=None, b=False, i=False, placeholders=False):
    """Convert one line of markdown inline syntax to runs. sz is half-points for the base text."""
    def plain(t):
        if not placeholders:
            return run(t, b=b, i=i, sz=sz)
        out, pos = "", 0
        for m in re.finditer(r"\[([^\]]+)\]", t):
            out += run(t[pos:m.start()], b=b, i=i, sz=sz)
            body = m.group(1)
            body = re.sub(r"^Ví dụ: ", "phần chịu trách nhiệm, ví dụ: ", body)
            if not body.startswith("Điền:"):
                body = "Điền: " + body
            out += run("[" + body + "]", b=b, i=i, sz=sz, hl=True)
            pos = m.end()
        return out + run(t[pos:], b=b, i=i, sz=sz)
    out, pos = "", 0
    for m in INLINE.finditer(text):
        out += plain(text[pos:m.start()])
        tok = m.group(0)
        if tok.startswith("\x60"):
            out += run(tok[1:-1], b=b, i=i, code=True, sz=(sz - 2 if sz else 20))
        elif tok.startswith("**"):
            out += inline(tok[2:-2], sz=sz, b=True, i=i, placeholders=placeholders)
        elif tok.startswith("["):
            out += plain(re.match(r"\[([^\]]+)\]", tok).group(1))   # link: keep the label only
        else:
            out += inline(tok[1:-1], sz=sz, b=b, i=True, placeholders=placeholders)
        pos = m.end()
    return out + plain(text[pos:])

def plain_text(s):
    return re.sub(r"\*\*|\x60", "", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)).strip("*")

# ---------- markdown blocks ----------
def parse_blocks(md):
    L, i, blocks = md.split("\n"), 0, []
    while i < len(L):
        l = L[i]
        if not l.strip():
            i += 1
        elif l.startswith("\x60\x60\x60"):
            j = i + 1
            while not L[j].startswith("\x60\x60\x60"): j += 1
            blocks.append(("code", L[i + 1:j])); i = j + 1
        elif re.match(r"^#{1,3} ", l):
            n = len(l.split(" ")[0]); blocks.append(("h", n, l[n + 1:].strip())); i += 1
        elif l.startswith("|"):
            j = i
            while j < len(L) and L[j].startswith("|"): j += 1
            rows = [[c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", r.strip())[1:-1]]
                    for k, r in enumerate(L[i:j]) if k != 1]
            blocks.append(("table", rows)); i = j
        elif l.startswith("!["):
            m = re.match(r"!\[(.*)\]\((.+)\)", l); blocks.append(("img", m.group(1), m.group(2))); i += 1
        else:
            j = i
            while j < len(L) and L[j].strip() and not re.match(r"^(#{1,3} |\||!\[|\x60\x60\x60)", L[j]): j += 1
            blocks.append(("p", " ".join(x.strip() for x in L[i:j]))); i = j
    return blocks

# ---------- OOXML pieces ----------
def para(content, ppr="", style=None):
    st = f'<w:pStyle w:val="{style}"/>' if style else ""
    return f"<w:p><w:pPr>{st}{ppr}</w:pPr>{content}</w:p>"

BODY_PPR = '<w:spacing w:after="120" w:line="312" w:lineRule="auto"/><w:ind w:firstLine="567"/><w:jc w:val="both"/>'
BORDER = '<w:top w:val="single" w:sz="4" w:space="0" w:color="808080"/><w:left w:val="single" w:sz="4" w:space="0" w:color="808080"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="808080"/><w:right w:val="single" w:sz="4" w:space="0" w:color="808080"/>'

def table_xml(rows, placeholders=False, width=TEXT_W, header_fill="D9D9D9"):
    n = len(rows[0])
    sz = 20 if n <= 4 else 18
    wts = []
    for c in range(n):
        lens = [len(plain_text(r[c])) if c < len(r) else 0 for r in rows]
        avg, mx = sum(lens) / len(lens), max(lens)
        wts.append(min(max(0.5 * avg + 0.5 * min(mx, 60), 5), 55))
    tot = sum(wts)
    # floor: longest word of the column (header included) so words are not split mid-word
    floors = []
    for c in range(n):
        words = [len(w) for r in rows if c < len(r) for w in re.sub(r"[\x60*]", "", r[c]).split()] or [4]
        floors.append(min(max(words) * (115 if sz == 20 else 100) + 200, 2200))
    ws = [max(int(width * w / tot), floors[c]) for c, w in enumerate(wts)]
    over = sum(ws) - width      # take the excess back from the widest column
    ws[ws.index(max(ws))] -= over
    x = (f'<w:tbl><w:tblPr><w:tblW w:w="{width}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{BORDER}'
         '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="808080"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
         '</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/>'
         '<w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar>'
         '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr><w:tblGrid>'
         + "".join(f'<w:gridCol w:w="{w}"/>' for w in ws) + "</w:tblGrid>")
    for ri, r in enumerate(rows):
        r = r + [""] * (n - len(r))
        hdr = ri == 0
        x += "<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if hdr else "") + "</w:trPr>"
        for c in range(n):
            shade = f'<w:shd w:val="clear" w:color="auto" w:fill="{header_fill}"/>' if hdr else ""
            jc = '<w:jc w:val="center"/>' if hdr else ""
            x += (f'<w:tc><w:tcPr><w:tcW w:w="{ws[c]}" w:type="dxa"/>{shade}<w:vAlign w:val="center"/></w:tcPr>'
                  f'<w:p><w:pPr><w:spacing w:line="264" w:lineRule="auto"/>{jc}</w:pPr>'
                  f'{inline(r[c], sz=sz, b=hdr, placeholders=placeholders)}</w:p></w:tc>')
        x += "</w:tr>"
    return x + "</w:tbl>" + '<w:p><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>'

def code_xml(lines):
    out = ""
    for k, l in enumerate(lines):
        out += para(run(l, code=True, sz=18),
                    '<w:keepLines/>' + ('<w:keepNext/>' if k < len(lines) - 1 else '') +
                    '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/><w:spacing w:after="0"/><w:ind w:left="284"/>')
    return out + '<w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>'

_img_id = [0]
UNITS = [0.0]
IMAGES = []   # (rId, png path)
def image_xml(png, ratio, alt, cm_per_unit):
    _img_id[0] += 1
    rid = f"rIdImg{_img_id[0]}"
    IMAGES.append((rid, png))
    cx = int(UNITS[0] * cm_per_unit * 360000)
    cy = int(cx * ratio)
    return para(
        f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{_img_id[0]}" name="Hình {_img_id[0]}" descr="{escape(alt, {chr(34): "&quot;"})}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{_img_id[0]}" name="{png.name}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
        '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>',
        '<w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/>')

def toc_field(instr, label):
    return (para(run(label, b=True, sz=32), '<w:pageBreakBefore/><w:spacing w:after="240"/><w:jc w:val="center"/>') +
            f'<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {instr} </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Cập nhật trường (F9) để sinh mục.</w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')

PG = '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1701" w:header="708" w:footer="708" w:gutter="0"/>'
def sect(kind):
    if kind == "cover":
        return ('<w:sectPr>' + PG + '<w:pgBorders><w:top w:val="thinThickSmallGap" w:sz="18" w:space="10" w:color="000000"/>'
                '<w:left w:val="thinThickSmallGap" w:sz="18" w:space="10" w:color="000000"/><w:bottom w:val="thinThickSmallGap" w:sz="18" w:space="10" w:color="000000"/>'
                '<w:right w:val="thinThickSmallGap" w:sz="18" w:space="10" w:color="000000"/></w:pgBorders><w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>')
    if kind == "front":
        return ('<w:sectPr><w:footerReference w:type="default" r:id="rId7"/>' + PG + '<w:pgNumType w:fmt="lowerRoman" w:start="1"/><w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>')
    start = '<w:pgNumType w:start="1"/>' if kind == "body1" else ""
    if kind == "land":
        return ('<w:sectPr><w:footerReference w:type="default" r:id="rId24"/><w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/>'
                '<w:pgMar w:top="850" w:right="567" w:bottom="1000" w:left="567" w:header="400" w:footer="450" w:gutter="0"/><w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>')
    return '<w:sectPr><w:footerReference w:type="default" r:id="rId24"/>' + PG + start + '<w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>'
def sect_para(kind):
    return f'<w:p><w:pPr><w:spacing w:after="0"/>{sect(kind)}</w:pPr></w:p>'

# ---------- heading text per the reference (CHƯƠNG n. TITLE / n.m. Title) ----------
def heading_text(level, t):
    t = plain_text(t)
    if level == 1:
        m = re.match(r"Chương (\d+)\. (.*)", t)
        return f"CHƯƠNG {m.group(1)}. {m.group(2).upper()}" if m else t.upper()
    m = re.match(r"^([\dA-Z][\d.]*?)\.? (.*)", t)
    if m and not re.match(r"^[A-Z]\d+\.", t):
        return f"{m.group(1)}. {m.group(2)}"
    return t

def label_of(level, raw, cur):
    """Chapter number or appendix letter used in caption numbers."""
    t = plain_text(raw)
    if level == 1:
        m = re.match(r"Chương (\d+)", t)
        return m.group(1) if m else "PL"
    if cur == "PL":
        m = re.match(r"([A-Z])\.", t)
        return m.group(1) if m else cur
    return cur

# ---------- assemble ----------
def build():
    front = parse_blocks((REPORT / "00-front.md").read_text(encoding="utf-8"))
    cover, front_pages, mode = [], [], "cover"
    title = None
    cov_rows = None
    school = ""
    for b in front:
        if b[0] == "h" and b[1] == 1:
            title = plain_text(b[2]); continue
        if b[0] == "h" and b[1] == 2:
            sec = plain_text(b[2]).lower()
            mode = "skip" if sec in ("mục lục", "danh mục hình", "danh mục bảng") else "page"
            if mode == "page":
                front_pages.append(para(run(b[2].upper(), b=True, sz=32), '<w:keepNext/><w:pageBreakBefore/><w:spacing w:before="240" w:after="160"/><w:jc w:val="center"/>', None))
            continue
        if mode == "skip":
            continue
        if mode == "cover":
            if b[0] == "p": cover.append(b[1])
            elif b[0] == "table": cov_rows = b[1]
        elif b[0] == "p":
            front_pages.append(para(inline(b[1], placeholders=True), BODY_PPR))
        elif b[0] == "table":
            front_pages.append(table_xml(b[1], placeholders=True))
    # cover
    rows = [r for r in cov_rows if r[0] != "Trường, khoa"]
    school = [r[1] for r in cov_rows if r[0] == "Trường, khoa"][0]
    cx = para(inline(school, b=True, placeholders=True), '<w:spacing w:before="120" w:line="276" w:lineRule="auto"/><w:jc w:val="center"/>')
    cx += para(run(title, b=True, sz=36), '<w:spacing w:before="1000" w:after="240" w:line="276" w:lineRule="auto"/><w:jc w:val="center"/>')
    for p in cover:
        cx += para(inline(p.replace("**Học phần:**", "HỌC PHẦN:").replace("**Đề tài:**", "ĐỀ TÀI:"), sz=28), '<w:spacing w:after="240"/><w:jc w:val="center"/>')
    cx += para("", '<w:spacing w:after="360"/>')
    cx += table_xml(rows, placeholders=True, width=8200, header_fill="D9D9D9")
    cx += sect_para("cover")
    # front matter
    fx = "".join(front_pages)
    summ_i = fx.find("TÓM TẮT")
    # order: declarations/summary as written, then generated lists
    fx += toc_field('TOC \\h \\z \\t "Heading1,1,Heading2,2,Heading3,3"', "MỤC LỤC")
    fx += toc_field('TOC \\h \\z \\t "HinhCaption,1"', "DANH MỤC HÌNH")
    fx += toc_field('TOC \\h \\z \\t "BangCaption,1"', "DANH MỤC BẢNG")
    fx += sect_para("front")
    # chapters
    body, label, tcount, fcount = "", "", {}, {}
    first_h1 = True
    for f in FILES:
        blocks = parse_blocks((REPORT / (f + ".md")).read_text(encoding="utf-8"))
        used_titles, cur_head, head_broke = set(), "", False
        for k, b in enumerate(blocks):
            kind = b[0]
            if kind == "h":
                level = b[1]
                label = label_of(level, b[2], label)
                ht = heading_text(level, b[2])
                if level > 1: cur_head = re.sub(r"^[\dA-Z][\d.]*?\. ", "", ht)
                style = f"Heading{level}"
                if level == 1:
                    if not first_h1: body += ""
                    first_h1 = False
                    body += para(run(ht), '<w:pageBreakBefore/>', style)
                else:
                    if k + 1 < len(blocks) and blocks[k + 1][0] == "img":   # heading joins its figure's landscape page
                        body += port_break(); head_broke = True
                    body += para(run(ht), "", style)
            elif kind == "p":
                m = re.match(r"^\*(Hình \d+\.\d+\..*)\*$", b[1])
                if m:   # figure caption
                    body += para(inline(m.group(1)), "", "HinhCaption")
                    if LAND_PENDING[0]:
                        body += sect_para("land"); LAND_PENDING[0] = False
                else:
                    body += para(inline(b[1]), BODY_PPR)
            elif kind == "code":
                body += code_xml(b[1])
            elif kind == "img":
                png, ratio, units = render_svg(FIG / b[2].split("/")[-1])
                if not head_broke:
                    body += port_break()
                head_broke = False
                UNITS[0] = units
                cpu = min(LAND_W_CM / units, LAND_H_CM / (units * ratio))
                FIGLOG.append((png.stem, round(8 * cpu / 2.54 * 72, 1), round(9 * cpu / 2.54 * 72, 1)))
                LAND_PENDING[0] = True
                body += image_xml(png, ratio, b[1], cpu)
            elif kind == "table":
                rows = b[1]
                tcount[label] = tcount.get(label, 0) + 1
                n_here = sum(1 for bb in blocks if bb[0] == "table")
                hdrs = " / ".join(plain_text(c) for c in rows[0][:3])
                cap = cur_head if cur_head not in used_titles else f"{cur_head}: {hdrs}"
                used_titles.add(cur_head)
                body += para(run(f"Bảng {label}.{tcount[label]}. {cap}"), "", "BangCaption")
                body += table_xml(rows)
    return cx, fx, body

LAND_PENDING = [False]
FIGLOG = []   # (figure, pt of 8-unit labels, pt of 9-unit labels)
BODY_STARTED = [False]
def port_break():
    """End the running portrait section; the first one in the body restarts page numbering at 1."""
    kind = "body" if BODY_STARTED[0] else "body1"
    BODY_STARTED[0] = True
    return sect_para(kind)

def main():
    cx, fx, body = build()
    zin = zipfile.ZipFile(TEMPLATE)
    doc = zin.read("word/document.xml").decode("utf-8")
    head = doc[:doc.index("<w:body>") + 8]
    head = head.replace("<w:document ", '<w:document xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" ', 1) if "xmlns:wp=" not in head else head
    final = sect("body")
    newdoc = head + cx + fx + body + final + "</w:body></w:document>"
    rels = zin.read("word/_rels/document.xml.rels").decode("utf-8")
    rels = re.sub(r'<Relationship [^>]*relationships/image"[^>]*/>', "", rels)
    rels = rels.replace("</Relationships>", "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{p.name}"/>' for rid, p in IMAGES) + "</Relationships>")
    styles = zin.read("word/styles.xml").decode("utf-8")
    if 'w:styleId="Mucluc3"' not in styles:
        styles = styles.replace("</w:styles>", '<w:style w:type="paragraph" w:styleId="Mucluc3"><w:name w:val="toc 3"/><w:basedOn w:val="Binhthng"/><w:next w:val="Binhthng"/><w:autoRedefine/><w:uiPriority w:val="39"/><w:unhideWhenUsed/><w:pPr><w:spacing w:after="100"/><w:ind w:left="520"/></w:pPr></w:style></w:styles>')
    ct = zin.read("[Content_Types].xml").decode("utf-8")
    if 'Extension="png"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
    core = zin.read("docProps/core.xml").decode("utf-8")
    core = re.sub(r"<dc:title>.*?</dc:title>|<dc:title/>", "", core)
    core = re.sub(r"<dc:creator>.*?</dc:creator>|<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", "", core)
    core = core.replace("</cp:coreProperties>", "<dc:title>Báo cáo bài tập lớn SOA - WattPrint</dc:title></cp:coreProperties>")
    tmp = OUT.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            if it.filename.startswith("word/media/"): continue
            data = zin.read(it.filename)
            if it.filename == "word/document.xml": data = newdoc.encode("utf-8")
            elif it.filename == "word/_rels/document.xml.rels": data = rels.encode("utf-8")
            elif it.filename == "word/styles.xml": data = styles.encode("utf-8")
            elif it.filename == "[Content_Types].xml": data = ct.encode("utf-8")
            elif it.filename == "docProps/core.xml": data = core.encode("utf-8")
            zo.writestr(it, data)
        for rid, p in IMAGES:
            zo.write(p, f"word/media/{p.name}")
    shutil.move(tmp, OUT)
    print("wrote", OUT, len(IMAGES), "images")
    for n, p8, p9 in FIGLOG: print(f"  {n}: 8-unit labels {p8} pt, 9-unit {p9} pt")

if __name__ == "__main__":
    main()
