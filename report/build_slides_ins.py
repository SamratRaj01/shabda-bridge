#!/usr/bin/env python3
"""Course slides on the "INS-Modern" template (its layouts, theme colours and fonts: MS PMincho + Mangal).
Run in report/ with python-pptx:  python3 build_slides_ins.py [out.pptx]      Speaker notes: slide_notes.json"""
import copy, json, math, os, re, sys
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_MARK
from pptx.enum.dml import MSO_THEME_COLOR as TC
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else "CS680_Project2_Slides_INS.pptx"
NOTES = json.load(open("slide_notes.json", encoding="utf8"))
WHITE, SOFT, PANEL, GREY = (TC.BACKGROUND_1, 0), (TC.BACKGROUND_2, 0), (TC.TEXT_2, 0), (TC.BACKGROUND_2, -0.5)
NE, EN = (TC.ACCENT_4, 0), (TC.ACCENT_3, 0.4)          # Nepali mint, English violet
HEAD = "+mj-lt"
XS, TW = (1.2, 5.08, 8.97), 3.21                        # the template's three panels
L, W = 1.2, 10.98
C, R, LEFT = PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.LEFT

prs = Presentation("INS-Modern .pptx")
ids = prs.slides._sldIdLst
for sid in list(ids):
    prs.part.drop_rel(sid.rId)
    ids.remove(sid)
ext = prs.part._element.find(qn("p:extLst"))            # section list of the removed slides
if ext is not None:
    prs.part._element.remove(ext)
LAYOUT = {l.name: l for l in prs.slide_layouts}
DEV = re.compile(r"[ऀ-ॿ]")


def paint(fmt, col):
    fmt.theme_color = col[0]
    if col[1]:
        fmt.brightness = col[1]


def style(run, size=None, color=WHITE, bold=None, font=None, base=None, italic=None):
    f = run.font
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    if font: f.name = font
    if color: paint(f.color, color)
    if base: run._r.get_or_add_rPr().set("baseline", str(base))
    if DEV.search(run.text):
        cs = run._r.get_or_add_rPr().makeelement(qn("a:cs"), {"typeface": "Mangal"})
        run._r.get_or_add_rPr().append(cs)


def runs(p, parts, **kw):
    """parts: text, or a list of text / (text, {style}); "_{x}" and "^{x}" make sub- and superscripts."""
    for part in [parts] if isinstance(parts, (str, tuple)) else parts:
        t, o = part if isinstance(part, tuple) else (part, {})
        for piece in re.split(r"(_\{[^}]+\}|\^\{[^}]+\})", t):
            if not piece:
                continue
            r, extra = p.add_run(), {}
            if piece[:2] in ("_{", "^{"):
                extra["base"] = -25000 if piece[0] == "_" else 30000
                piece = piece[2:-1]
            r.text = piece
            style(r, **{**kw, **o, **extra})


def tx(s, parts, x, y, w, h, size=16, align=LEFT, anchor=MSO_ANCHOR.MIDDLE, **kw):
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = b.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.paragraphs[0].alignment = align
    runs(tf.paragraphs[0], parts, size=size, **kw)
    return b


def shape(s, kind, x, y, w, h, fill=None, line=None, name=None, width=1.25):
    p = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill: p.fill.solid(); paint(p.fill.fore_color, fill)
    else: p.fill.background()
    if line: paint(p.line.color, line); p.line.width = Pt(width)
    else: p.line.fill.background()
    if name: p.name = name
    return p


def tile(s, x, y, w, h, fill=PANEL):
    return shape(s, MSO_SHAPE.RECTANGLE, x, y, w, h, fill, name="panel")


def arrow(s, x1, y1, x2, y2, col=WHITE, width=2.0, head=True):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    paint(c.line.color, col)
    c.line.width = Pt(width)
    if head:
        ln = c.line._get_or_add_ln()
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle"}))


def ph(s, idx):
    return next(p for p in s.placeholders if p.placeholder_format.idx == idx)


def fill_ph(s, idx, parts, size=None, align=None):
    tf = ph(s, idx).text_frame
    lines = parts if isinstance(parts, list) and parts and isinstance(parts[0], list) else [parts]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if align is not None: p.alignment = align
        runs(p, line, size=size, color=None)


def slide(layout, title, sub=None, sub_idx=23, keep=()):
    s = prs.slides.add_slide(LAYOUT[layout])
    n = len(prs.slides)
    s.shapes.title.text_frame.text = title
    if sub: fill_ph(s, sub_idx, sub, size=16)
    for p in list(s.placeholders):
        i = p.placeholder_format.idx
        if i and i not in keep and not (sub and i == sub_idx):
            p._element.getparent().remove(p._element)
    for src in LAYOUT[layout].placeholders:             # side label and page number: python-pptx does not copy them
        t = src.element.ph.get("type")
        if t not in ("ftr", "sldNum"): continue
        el = copy.deepcopy(src._element)
        sp = el.find(qn("p:spPr"))
        for c in list(sp): sp.remove(c)
        ls = el.txBody.find(qn("a:lstStyle"))
        if ls is not None:
            for c in list(ls): ls.remove(c)
        s.shapes._spTree.append(el)
        el.nvSpPr.cNvPr.set("id", str(900 + (t == "sldNum")))
        par = el.txBody.findall(qn("a:p"))
        for q in par[1:]: el.txBody.remove(q)
        for c in list(par[0]): par[0].remove(c)
        if t == "ftr":
            r = par[0].makeelement(qn("a:r"), {}); tt = r.makeelement(qn("a:t"), {}); tt.text = "Nepali – English translation"
        else:
            r = par[0].makeelement(qn("a:fld"), {"id": "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", "type": "slidenum"}); tt = r.makeelement(qn("a:t"), {}); tt.text = str(n)
        r.append(r.makeelement(qn("a:rPr"), {"lang": "en-US"})); r.append(tt); par[0].append(r)
    s.notes_slide.notes_text_frame.text = NOTES[str(n)]
    return s


def content(title, gloss, sub, keep=()):
    return slide("Comparison with Subtitle", title, [gloss + "   ·   " + sub] if sub else [gloss], keep=keep)


def foot(s, t):
    tx(s, t, L, 6.72, W, 0.3, size=12, color=SOFT)


CAP = (14, 18, 20)
def caption(s, i, parts):
    fill_ph(s, CAP[i], parts, size=18)
    p = ph(s, CAP[i])
    p.left, p.top, p.width, p.height = Inches(XS[i]), Inches(5.35), Inches(TW), Inches(0.9)


# ---- vector-space diagrams: schematic points, x and y inside the unit circle, y up (same as build_slides.js)
WORDS = [("नदी", "river", -.12, -.6), ("पानी", "water", .2, -.33), ("घर", "house", .38, .15),
         ("विद्यालय", "school", .12, .58), ("आमा", "mother", -.4, .27), ("छोरी", "daughter", -.33, -.15)]
SX, SY = 1.25, 0.8
def turn(x, y, deg=100):
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
def ring(s, cx, cy, rx, ry): shape(s, MSO_SHAPE.OVAL, cx - rx, cy - ry, 2 * rx, 2 * ry, PANEL, GREY, "space")
def dot(s, cx, cy, rx, ry, x, y, text, col, side):
    px, py, d, w = cx + x * rx, cy - y * ry, .14, 1.1
    shape(s, MSO_SHAPE.OVAL, px - d / 2, py - d / 2, d, d, col, name="point " + text)
    tx(s, text, px - d / 2 - .06 - w if side == "l" else px + d / 2 + .06, py - .18, w, .36, 14, R if side == "l" else LEFT, color=col)
def both(a="Nepali", b="English"): return [(a, {"color": NE}), " + ", (b, {"color": EN})]
def map_arrow(s, x1, x2, y, label, size=26):
    arrow(s, x1, y, x2, y, width=2.5)
    tx(s, label, x1 - .2, y - .65, x2 - x1 + .4, .5, size, C, font=HEAD)


# 1 Title
s = slide("Section Header", "Nepali", keep=(15, 16))
fill_ph(s, 15, "English")
fill_ph(s, 16, [["Word translation from word vectors"], ["Samrat Raj Sharma  ·  CS680 Project 2"]], size=18)

# 2 Objective
s = slide("Title, Subtitle, Picture, and Content", "Objective", ["उद्देश्य   ·   Both ways"], sub_idx=17, keep=(16, 14))
pic = ph(s, 16).insert_picture("assets/letters_1.png")
pic._element.nvPicPr.cNvPr.set("descr", "The letters अ and A")
t = s.shapes.title; t.left, t.top, t.width, t.height = Inches(7.09), Inches(1.4), Inches(5.3), Inches(1.4)
p = ph(s, 17); p.left, p.top, p.width, p.height = Inches(7.09), Inches(2.95), Inches(5.2), Inches(.5)
p = ph(s, 14); p.left, p.top, p.width, p.height = Inches(7.09), Inches(3.75), Inches(5.2), Inches(2.9)
fill_ph(s, 14, [["Translate single words"], ["Give five ranked answers"], ["Test on unseen words"]], size=22)

# 3 Data
s = content("Data set", "तथ्याङ्क", "word vectors and a dictionary", keep=CAP)
for i, (n, col, cap) in enumerate([("515,851", NE, "Nepali words"), ("200,000", EN, "English words"), ("5,074", WHITE, "Pairs, split 70 / 15 / 15")]):
    tile(s, XS[i], 2.14, TW, 3.01)
    tx(s, n, XS[i], 2.14, TW, 3.01, 44, C, font=HEAD, color=col)
    caption(s, i, cap)
tx(s, "Read  →  Trim  →  Cache  →  Scale", L, 6.2, W, .4, 18, color=SOFT)

# 4 Data problems
s = content("Inspecting the data", "जाँच", "three problems, three fixes", keep=CAP)
for i, (h, ex, fix) in enumerate([("Endings removed", [("नेपालको", {"color": NE})], "→  Reduce to the stem"),
        ("Noisy words", [("New_York  ##", {"color": EN})], "→  Filter the answers"),
        ("Leaky splits", [("घर", {"color": NE}), (" = house, home", {"color": EN})], "→  Split by word group")]):
    tile(s, XS[i], 2.14, TW, 3.01)
    tx(s, h, XS[i], 2.55, TW, .6, 24, C, font=HEAD)
    tx(s, ex, XS[i], 3.5, TW, .9, 24, C)
    caption(s, i, fix)

# 5 Hypothesis
s = content("Hypothesis", "परिकल्पना", "similar contexts, similar shapes")
pts = [("नदी", "river", .12, .22, .30, .12), ("खोला", "stream", .40, .12, .52, .24), ("पानी", "water", .18, .45, .2, .36),
       ("घर", "house", .55, .42, .5, .55), ("आमा", "mother", .30, .72, .12, .65), ("छोरी", "daughter", .55, .84, .23, .87)]
for px, lab, col, k in ((L, "Nepali", NE, 0), (5.08, "English", EN, 1)):
    tile(s, px, 2.14, 3.1, 4.2)
    tx(s, lab, px + .25, 2.3, 2, .4, 18, color=col, font=HEAD)
    for q in pts:
        dx, dy = px + .25 + q[2 + 2 * k] * 2.75, 2.95 + q[3 + 2 * k] * 3.2
        shape(s, MSO_SHAPE.OVAL, dx, dy, .14, .14, col, name="point")
        tx(s, q[k], dx + .22, dy - .11, 1.2, .36, 15)
map_arrow(s, 4.4, 4.98, 4.3, "W")
tx(s, "One map should translate words it has never seen", 8.75, 2.14, 3.5, 1.7, 26, anchor=MSO_ANCHOR.TOP, font=HEAD)
tx(s, "How accurate is it?", 8.75, 4.0, 3.5, .45, 18, color=SOFT)
tx(s, "What limits it?", 8.75, 4.5, 3.5, .45, 18, color=SOFT)
tx(s, "10–30%", 8.75, 5.2, 3.5, .7, 40, font=HEAD, color=NE)
tx(s, "my guess for first answer right", 8.75, 5.9, 3.5, .4, 15, color=SOFT)
foot(s, "Schematic positions")

# 6 Algorithm
s = content("Algorithm", "विधि", "learn the map once, then look up neighbours")
for r, (tag, col, items) in enumerate([("Train", NE, [("Rotate", "Procrustes"), ("Refine × 3", "Add mutual neighbours"), ("Stretch", "Least squares")]),
        ("Translate", EN, [("Search", "CSLS neighbours"), ("Re-rank", "Reorder the top 20"), ("Answer", "Five words, scored")])]):
    y = 2.14 + r * 2.3
    tx(s, tag, L, y, 3, .4, 18, color=col)
    for i, (h, b) in enumerate(items):
        tile(s, XS[i], y + .45, TW, 1.6)
        tx(s, str(r * 3 + i + 1), XS[i] + .2, y + .45, .6, 1.6, 44, font=HEAD, color=col)
        tx(s, h, XS[i] + .9, y + .65, 2.25, .55, 24, font=HEAD)
        tx(s, b, XS[i] + .9, y + 1.25, 2.25, .5, 14, color=SOFT)
        if i < 2: arrow(s, XS[i] + TW + .12, y + 1.25, XS[i + 1] - .12, y + 1.25, SOFT, 1.5)

# 7 Scaling: the real steps applied to made-up 2-D angles; raw lengths from scripts/diagram_numbers.py
s = content("Scaling the vectors", "नाप मिलाउने", "put both languages on the same scale", keep=CAP)
V = [("पानी", 43.9, 20, NE), ("आमा", 35.2, 75, NE), ("घर", 41.6, 150, NE), ("water", 2.6, 45, EN), ("mother", 2.6, 110, EN), ("house", 2.3, 175, EN)]
uv = lambda d: (math.cos(math.radians(d)), math.sin(math.radians(d)))
def centred(w):
    same = [uv(v[2]) for v in V if v[3] == w[3]]
    d = [uv(w[2])[k] - sum(v[k] for v in same) / len(same) for k in (0, 1)]
    return d[0] / math.hypot(*d), d[1] / math.hypot(*d)
for i, cap in enumerate(["Raw: very different lengths", "Unit length: direction only", "Centred: spread out"]):
    tile(s, XS[i], 2.14, TW, 3.01)
    cx, cy, rad = XS[i] + TW / 2, 3.65, .88
    if i: shape(s, MSO_SHAPE.OVAL, cx - rad, cy - rad, 2 * rad, 2 * rad, None, GREY, "unit circle")
    for w in V:
        r, d = (rad * 1.15 * w[1] / 43.9 if i == 0 else rad), (centred(w) if i == 2 else uv(w[2]))
        arrow(s, cx, cy, cx + r * d[0], cy - r * d[1], w[3], 2, not (i == 0 and w[3] == EN))
        if i == 0 and w[3] == EN: continue
        lx, ly = cx + (r + .08) * d[0], cy - (r + .2) * d[1]
        al = LEFT if d[0] > .4 else R if d[0] < -.4 else C
        tx(s, w[0], lx if al == LEFT else lx - .8 if al == R else lx - .4, ly - .18, .8, .36, 13, al, color=w[3])
    if i == 0: tx(s, "water, mother, house", cx - 1.5, cy + .12, 3, .36, 13, C, color=EN)
    caption(s, i, cap)
foot(s, "Schematic angles; raw lengths to scale")

# 8 Rotation
s = content("Rotating the space", "घुमाउने", "turn Nepali until the words line up")
cy, r = 4.45, 1.8
un = lambda w: (w[2] / SX, w[3] / SY)
tx(s, "Nepali", 1.2, 2.14, 3.6, .4, 18, C, color=NE)
ring(s, 3.0, cy, r, r)
for w in WORDS:
    q = turn(*un(w)); dot(s, 3.0, cy, r, r, *q, w[0], NE, "l" if q[0] > .5 else "r")
map_arrow(s, 4.95, 5.75, cy, "W")
tx(s, both(), 5.9, 2.14, 3.6, .4, 18, C)
ring(s, 7.7, cy, r, r)
for w in WORDS:
    o = -1 if w[2] < 0 else 1
    dot(s, 7.7, cy, r, r, *un(w), w[0], NE, "r" if o < 0 else "l")
    dot(s, 7.7, cy, r, r, w[2] + .04 * o, w[3], w[1], EN, "l" if o < 0 else "r")
tx(s, both("विद्यालय", "school"), 9.75, 3.0, 2.45, .5, 18, C)
tx(s, "−0.01", 9.75, 3.6, 2.45, .5, 24, C, color=SOFT, font=HEAD)
arrow(s, 10.97, 4.2, 10.97, 4.6, SOFT, 1.5)
tx(s, "0.62", 9.75, 4.7, 2.45, .8, 48, C, font=HEAD)
tx(s, "similarity", 9.75, 5.5, 2.45, .4, 16, C, color=SOFT)
foot(s, "Schematic positions; measured similarity. Diagram after Ruder (2019), Agirre & Artetxe [7]")

# 9 Stretch
s = content("Stretching the space", "तन्काउने", "least squares also stretches and shrinks")
cy = 4.2
for lab, cx, rx, ry in (("Nepali", 2.55, 1.35, 1.35), ("Turned and stretched", 6.45, 1.35 * SX, 1.35 * SY), (both(), 10.6, 1.55, 1.55)):
    tx(s, lab, cx - 1.8, 2.1, 3.6, .4, 18, C, color=WHITE if isinstance(lab, list) else NE)
    ring(s, cx, cy, rx, ry)
for w in WORDS:
    q, o = turn(*un(w)), -1 if w[2] < 0 else 1
    dot(s, 2.55, cy, 1.35, 1.35, *q, w[0], NE, "l" if q[0] > .5 else "r")
    dot(s, 6.45, cy, 1.35, 1.35, w[2], w[3], w[0], NE, "r" if o < 0 else "l")
    dot(s, 10.6, cy, 1.5, 1.5, w[2], w[3], w[0], NE, "r" if o < 0 else "l")
    dot(s, 10.6, cy, 1.5, 1.5, w[2] + .05 * o, w[3], w[1], EN, "l" if o < 0 else "r")
map_arrow(s, 4.0, 4.66, cy, "W_{f}")
map_arrow(s, 8.27, 8.93, cy, "rescale", 16)
tx(s, "Fitted from scratch", .75, 5.95, 3.6, .45, 18, C, color=SOFT)
tx(s, "Most directions shrink", 4.65, 5.95, 3.6, .45, 18, C, color=SOFT)
tx(s, ["विद्यालय + school  ", ("0.62 → 0.72", {"color": WHITE})], 8.6, 5.95, 4.0, .45, 18, C, color=SOFT)
foot(s, "Schematic positions; measured similarity")

# 10 Math
s = content("The math", "गणित", "closed-form solutions, one simple score")
for i, (h, f, ex) in enumerate([("Rotate", "W = UV^{T}   from   X^{T}Y = UΣV^{T}", "Keeps all distances"),
        ("Stretch", "W_{f} = (X^{T}X + λI)^{−1} X^{T}Y", "One map per direction"),
        ("Search", "2 cos(W_{f}x, y) − r_{T}(W_{f}x) − r_{S}(y)", "Demotes “hub” words")]):
    y = 2.14 + i * 1.5
    tile(s, L, y, W, 1.3)
    tx(s, h, L + .3, y, 1.7, 1.3, 24, font=HEAD, color=NE)
    tx(s, f, 3.2, y, 5.8, 1.3, 26, font=HEAD)
    tx(s, ex, 9.1, y, 2.95, 1.3, 16, color=SOFT)

# 11 Cost
s = content("Running time", "समय", "refinement dominates training", keep=CAP)
for i, (b, h, cap) in enumerate([("O(nd^{2} + d^{3})", "Fit the map", "Under 1 second"), ("O(m^{2}d)", "Each refinement", "Most of 85 seconds"), ("O(Vd)", "Translate a word", "Milliseconds")]):
    tile(s, XS[i], 2.14, TW, 3.01)
    tx(s, b, XS[i], 2.6, TW, 1.1, 32, C, font=HEAD, color=EN if i == 1 else NE)
    tx(s, h, XS[i], 3.9, TW, .6, 20, C)
    caption(s, i, cap)
foot(s, "n = pairs,  d = 300 dimensions,  m = 15,000 frequent words,  V = 200,000 candidates")

# 12 Code
s = content("Code", "कोड", "Python, NumPy and SciPy")
for i, (f, d) in enumerate([("core/", "Model and search"), ("train.py", "Fits the maps"), ("evaluate.py", "Scores unseen words"), ("translate.py", "Translates a word"), ("web/", "Browser demo")]):
    tx(s, f, L, 2.14 + i * .88, 3.2, .45, 22, font=HEAD)
    tx(s, d, L, 2.56 + i * .88, 3.2, .36, 15, color=SOFT)
tile(s, 4.75, 2.14, 7.43, 4.3)
for i, (c, cm, ind) in enumerate([("W = procrustes(pairs)", "rotate", 0), ("for _ in range(3):", "refine", 0), ("pairs += mutual_neighbours(W)", "", 1),
        ("W = procrustes(pairs)", "", 1), ("Wf = solve(X^{T}X + λI, X^{T}Y)", "stretch", 0), ("Wb = solve(Y^{T}Y + λI, Y^{T}X)", "", 0)]):
    tx(s, c.replace("_{", "_{"), 5.1 + ind * .6, 2.4 + i * .63, 5.6, .55, 22, font=HEAD)
    if cm: tx(s, cm, 10.4, 2.4 + i * .63, 1.5, .55, 16, R, color=NE)
foot(s, "Simplified from core/nn_core.py")


# 13 Results
def base_chart(ch, size=14):
    ch.font.size = Pt(size); paint(ch.font.color, WHITE)
    ch.value_axis.visible = False
    ch.value_axis.has_major_gridlines = False
    ca = ch.category_axis
    ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.has_major_gridlines = False
    paint(ca.format.line.color, GREY)
def bar_fill(x, col):
    x.format.fill.solid(); paint(x.format.fill.fore_color, col)

s = content("Results", "नतिजा", "right word in the top five: 77% and 80%")
for i, (t, a, b) in enumerate([("First answer right (%)", (40.2, 41.8, 52.5, 56.4), (55.8, 56.2, 58.9, 59.3)), ("In the top five (%)", (65.4, 68.4, 75.7, 76.8), (73.3, 74.9, 79.3, 79.6))]):
    x = L + i * 5.6
    tx(s, t, x, 2.14, 5.38, .5, 22, font=HEAD)
    cd = CategoryChartData(); cd.categories = ["Rotation", "Least sq.", "Re-ranker", "As shown*"]
    cd.add_series("Nepali → English", a); cd.add_series("English → Nepali", b)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(2.65), Inches(5.38), Inches(3.95), cd)
    gf.name = t
    ch = gf.chart; base_chart(ch)
    ch.value_axis.minimum_scale, ch.value_axis.maximum_scale = 0, 90
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
    pl = ch.plots[0]; pl.gap_width, pl.overlap, pl.has_data_labels = 60, 0, True
    pl.data_labels.number_format, pl.data_labels.number_format_is_linked = "0", False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    bar_fill(pl.series[0], NE); bar_fill(pl.series[1], EN)
foot(s, "752 unseen pairs, ±3–4 points     *word forms merged")

# 14 Design choices
s = content("What made the difference", "फरक", "the steps around the map, and the data")
# drawn as shapes: LibreOffice showed the negative bar of a native chart as positive
eff = [("Re-ranker", 9.5, NE), ("Refinement", 4.2, NE), ("4× more pairs", 2.8, SOFT), ("Least squares", 1.5, SOFT), ("Neural network", 1.4, SOFT), ("fastText vectors", -9.1, EN)]
X0, PT = 5.75, 0.21                                     # zero line, inches per point
for i, (lab, v, col) in enumerate(eff):
    y, w = 2.2 + i * .72, abs(v) * PT
    tx(s, lab, L, y, 2.1, .5, 16)
    shape(s, MSO_SHAPE.RECTANGLE, X0 if v > 0 else X0 - w, y, w, .5, col, name=f"bar {lab} {v:+.1f}")
    val = f"{v:+.1f}".replace("-", "−")
    tx(s, val, X0 + w + .1 if v > 0 else X0 - w - .8, y, .7, .5, 16, LEFT if v > 0 else R)
arrow(s, X0, 2.1, X0, 6.4, GREY, 1.25, head=False)
for i, (col, h, b) in enumerate([(NE, "Around the map", "Big gains"), (SOFT, "Map, more pairs", "Small gains"), (EN, "Other vectors", "Big loss")]):
    y = 2.5 + i * 1.35
    shape(s, MSO_SHAPE.OVAL, 9.1, y + .17, .2, .2, col, name="key")
    tx(s, h, 9.5, y, 2.8, .5, 22, font=HEAD)
    tx(s, b, 9.5, y + .52, 2.8, .4, 16, color=SOFT)
foot(s, "Points of first-answer accuracy, Nepali → English; not measured on the test split")

# 15 Examples
s = content("Examples", "उदाहरण", "usually right, otherwise close")
rows = [(["Input"], ["Top three answers"], ["Confidence"]),
    ([("पानी", {"color": NE}), "   water"], [("water", {"color": EN, "bold": True}), ", rainwater, seawater"], ["high"]),
    ([("खोप", {"color": NE}), "   vaccine"], [("vaccine", {"color": EN, "bold": True}), ", immunization, inoculation"], ["medium"]),
    ([("पश्चिम", {"color": NE}), "   west"], ["south, east, ", ("west", {"color": EN, "bold": True})], ["medium"]),
    ([("river", {"color": EN})], [("नदी", {"color": NE, "bold": True}), ", खोला, कालीगण्डकी"], ["high"]),
    ([("mother", {"color": EN})], [("आमा", {"color": NE, "bold": True}), ", छोरी, श्रीमान"], ["high"])]
gt = s.shapes.add_table(6, 3, Inches(L), Inches(2.14), Inches(W), Inches(4.2))
gt.name = "Example table"
tb = gt.table
tb._tbl.tblPr.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # no style, no grid
tb.horz_banding = False
for j, w in enumerate((3.3, 5.48, 2.2)): tb.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    tb.rows[i].height = Inches(.7)
    for j, parts in enumerate(row):
        c = tb.cell(i, j); c.vertical_anchor = MSO_ANCHOR.MIDDLE; c.margin_left = Inches(.25)
        if i % 2: c.fill.solid(); paint(c.fill.fore_color, PANEL)
        else: c.fill.background()
        runs(c.text_frame.paragraphs[0], parts, size=22 if i == 0 else 18, color=WHITE if i == 0 else SOFT, font=HEAD if i == 0 else None)
foot(s, "Coloured: the dictionary translation")

# 16 Errors
s = content("What the errors show", "त्रुटि", "most misses are near misses")
for i, (b, t, col) in enumerate([([("पश्चिम", {"font": None}), " → south"], "Related words get mixed up", NE), ("65%", "Best case for a rotation", EN),
        ("62% → 38%", "Common words vs rare words", NE), ("36 of 100", "Misses were good synonyms", EN)]):
    x, y = L + (i % 2) * 5.6, 2.14 + (i // 2) * 2.25
    tile(s, x, y, 5.38, 2.05)
    tx(s, b, x, y + .25, 5.38, .95, 40, C, font=HEAD, color=col)
    tx(s, t, x, y + 1.25, 5.38, .5, 18, C, color=SOFT)
foot(s, "Percentages: first answer right")

# 17 Limits
s = slide("Title, Picture, and Content", "Limits", keep=(16, 14))
pic = ph(s, 16).insert_picture("assets/letters_2.png")
pic._element.nvPicPr.cNvPr.set("descr", "The letters G and ख")
t = s.shapes.title; t.left, t.top, t.width, t.height = Inches(7.09), Inches(.97), Inches(5.3), Inches(1.0)
p = ph(s, 14); p.left, p.top, p.width, p.height = Inches(7.09), Inches(2.5), Inches(5.2), Inches(4.1)
fill_ph(s, 14, [["Single words only"], ["No vector, no translation"], ["Verbs: infinitives only"], ["Dictionary needs a second check"], ["Test set scored more than once"], ["Synonyms count as errors"]], size=20)

# 18 Conclusions
s = slide("Title", "Conclu\vsions", keep=(15, 14))
t = s.shapes.title; t.left, t.top, t.width, t.height = Inches(1.2), Inches(1.96), Inches(4.6), Inches(3.2)
for r_ in t.text_frame.paragraphs[0].runs: r_.font.size = Pt(66)
fill_ph(s, 15, [["निष्कर्ष   ·   Top five: 77% and 80%"], ["First answer: 56% and 59%"]], size=20)
p = ph(s, 14); p.left, p.top, p.width, p.height = Inches(6.02), Inches(3.3), Inches(6.2), Inches(2.0)
fill_ph(s, 14, [["One map translates unseen words"], ["Refining and re-ranking help most"], ["The vectors matter more than the map"]], size=22)

# 19 Live demo
s = content("Try it live", "प्रयास", "guess first, then let the model answer")
for r, ws in enumerate([("हिमाल", "सपना", "विद्यालयमा"), ("friend", "tiger", "mountain")]):
    for i, w in enumerate(ws):
        tile(s, XS[i], 2.14 + r * 1.85, TW, 1.6)
        tx(s, w, XS[i], 2.14 + r * 1.85, TW, 1.6, 34, C, color=EN if r else NE, font=HEAD if r else None)
b = tx(s, ["Your word?   "], L, 5.95, W, .6, 22)
rr = b.text_frame.paragraphs[0].add_run(); rr.text = "127.0.0.1:8000"; rr.font.size = Pt(22); rr.hyperlink.address = "http://127.0.0.1:8000"

# 20 References
s = content("References", "सन्दर्भ", None)
for i, (t, r) in enumerate([("Data set", "Lamsal, 300-Dimensional Word Embeddings for Nepali Language, IEEE DataPort"),
        ("Linear map", "Mikolov et al., Exploiting Similarities among Languages for Machine Translation, 2013"),
        ("Procrustes", "Schönemann, A Generalized Solution of the Orthogonal Procrustes Problem, 1966"),
        ("Orthogonal map", "Xing et al., Normalized Word Embedding and Orthogonal Transform, NAACL 2015"),
        ("CSLS", "Conneau et al., Word Translation Without Parallel Data, ICLR 2018"),
        ("fastText", "Grave et al., Learning Word Vectors for 157 Languages, LREC 2018"),
        ("Diagrams", "Ruder, Unsupervised Cross-lingual Representation Learning, ruder.io, 2019")]):
    y = 2.14 + i * .63
    tx(s, [(f"{i + 1}   ", {"color": SOFT}), t], L, y, 2.4, .5, 16, font=HEAD, color=NE)
    tx(s, r, 3.75, y, 8.45, .5, 14)

prs.core_properties.title = "CS680 Project 2: Nepali-English Word Translation"
prs.core_properties.author = "Samrat Raj Sharma"
prs.core_properties.subject = prs.core_properties.keywords = prs.core_properties.comments = ""
prs.save(OUT)
print("wrote", OUT, len(prs.slides), "slides")
