"""Tiny emitter for diagram-design style SVGs (same palette, fonts, markers as report/figures)."""
from xml.sax.saxutils import escape as esc
INK, MUTED, ACC, LINK = "#16392c", "#526b5e", "#155737", "#0f6b62"
SANS = "'Geist', system-ui, sans-serif"; MONO = "'Geist Mono', ui-monospace, monospace"

class Fig:
    def __init__(s, id, w, h, title, desc):
        s.id, s.w, s.h, s.title, s.desc, s.o = id, w, h, title, desc, []
    def txt(s, x, y, t, size=11, weight=400, fill=INK, anchor="start", mono=False, ls=None):
        f = MONO if mono else SANS
        l = f' letter-spacing="{ls}"' if ls else ""
        s.o.append(f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" font-family="{f}" text-anchor="{anchor}"{l}>{esc(t)}</text>')
    def zone(s, x, y, w, h, label):
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{INK}" stroke="{INK}" stroke-width="1" stroke-dasharray="4,4" fill-opacity="0.02" stroke-opacity="0.20"/>')
        lw = int(len(label) * 6.4 + 16)
        s.o.append(f'<rect x="{x+12}" y="{y-6}" width="{lw}" height="12" rx="2" fill="#ffffff"/>')
        s.txt(x + 18, y + 3, label, 8, 500, MUTED, mono=True, ls="0.18em")
    def box(s, x, y, w, h, title, sub=None, kind="n", mono_title=False, tsz=12, ssz=9):
        fill, stroke, op, sw = {"n": (MUTED, "#5b6b63", 0.10, 1), "f": (ACC, ACC, 0.08, 1.2), "p": ("#ffffff", INK, 1, 1)}[kind]
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" fill-opacity="{op}"/>')
        s.txt(x + w / 2, y + tsz + 6, title, tsz, 600, anchor="middle", mono=mono_title)
        for i, t in enumerate(([sub] if isinstance(sub, str) else sub or [])):
            s.txt(x + w / 2, y + tsz + 6 + ssz + 6 + (ssz + 4) * i, t, ssz, 400, MUTED, "middle", True)
    def group(s, x, y, w, title, rows, kind="p"):
        h = 28 + 28 * len(rows) + 4
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff"/>')
        fill, stroke, op, sw = {"p": ("#ffffff", INK, 1, 1), "f": (ACC, ACC, 0.08, 1.2)}[kind]
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" fill-opacity="{op}"/>')
        s.txt(x + 10, y + 18, title, 12, 600)
        for i, (a, b) in enumerate(rows):
            ry = y + 28 + 28 * i
            s.o.append(f'<rect x="{x+8}" y="{ry}" width="{w-16}" height="24" rx="4" fill="{INK}" stroke="{MUTED}" stroke-width="1" fill-opacity="0.05"/>')
            s.txt(x + 16, ry + 16, a, 11, 600); s.txt(x + w - 16, ry + 16, b, 9, 400, MUTED, "end", True)
        return h
    def arrow(s, pts, kind="n", dash=False):
        col, mk = {"n": (MUTED, "arrow"), "l": (LINK, "arrow-link"), "a": (ACC, "arrow-accent")}[kind]
        d = "M " + " L ".join(f"{x},{y}" for x, y in pts)
        da = ' stroke-dasharray="5,4"' if dash else ""
        s.o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.2"{da} marker-end="url(#{s.id}-{mk})"/>')
    def tag(s, x, y, t, kind="l", sz=8):
        col = {"n": "#5b6b63", "l": LINK, "a": ACC}[kind]
        w = int(len(t) * sz * 0.7 + 8)
        s.o.append(f'<rect x="{x - w/2}" y="{y-sz-1}" width="{w}" height="{sz+4}" rx="2" fill="#ffffff"/>')
        s.txt(x, y, t, sz, 400, col, "middle", True, "0.06em")
    def legend(s, y, items, sz=9):
        s.o.append(f'<line x1="40" y1="{y-14}" x2="{s.w-40}" y2="{y-14}" stroke="{INK}" stroke-width="0.8" stroke-opacity="0.10"/>')
        s.txt(40, y + 4, "CHÚ GIẢI", max(8, sz - 2), 400, MUTED, mono=True, ls="0.18em")
        x = 120
        for kind, label, dash in items:
            col, mk = {"n": (MUTED, "arrow"), "l": (LINK, "arrow-link"), "a": (ACC, "arrow-accent")}[kind]
            da = ' stroke-dasharray="5,4"' if dash else ""
            s.o.append(f'<line x1="{x}" y1="{y}" x2="{x+28}" y2="{y}" stroke="{col}" stroke-width="1.2"{da} marker-end="url(#{s.id}-{mk})"/>')
            s.txt(x + 36, y + 4, label, sz, 400, MUTED)
            x += 36 + int(len(label) * sz * 0.58) + 28
    def svg(s):
        i = s.id
        defs = "".join(f'<marker id="{i}-{n}" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{c}"/></marker>' for n, c in (("arrow", MUTED), ("arrow-accent", ACC), ("arrow-link", LINK)))
        head = (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg viewBox="0 0 {s.w} {s.h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{i}-title {i}-desc" id="{i}-root">\n'
                f'<title id="{i}-title">{esc(s.title)}</title>\n<desc id="{i}-desc">{esc(s.desc)}</desc>\n<defs>{defs}</defs>\n<rect width="100%" height="100%" fill="#ffffff"/>\n')
        return head + "\n".join(s.o) + "\n</svg>\n"
    def save(s, path):
        open(path, "w", encoding="utf-8").write(s.svg())
