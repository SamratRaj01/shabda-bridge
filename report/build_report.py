#!/usr/bin/env python3
"""Build the CS680 Project 2 report (.docx) on the assignment sheet's own styles, header, theme and numbering.

usage:  python report/build_report.py ~/Downloads/CS680_Project2.docx report/CS680_Project2_Report.docx

The assignment .docx is only read: its body is replaced by the report below; header text "Project 1" -> "Project 2".
All numbers come from PROGRESS.md (R11-R22) and from translate.py output (Table 4).
"""
import os
import re
import shutil
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

TEMPLATE, OUT = sys.argv[1], sys.argv[2]
CONTENT_W = 12240 - 2 * 720          # Letter width minus the template's 0.5" margins (DXA)

# ---------------------------------------------------------------- inline markup -> runs
TOKEN = re.compile(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|\^\{[^}]*\}|_\{[^}]*\}|`[^`]+`)")


def run(text, b=False, i=False, sz=None, sup=False, sub=False, mono=False, color=None, cs=None):
    p = []
    if mono:
        p.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>')
    if b:
        p.append("<w:b/><w:bCs/>")
    if i:
        p.append("<w:i/><w:iCs/>")
    if color:
        p.append(f'<w:color w:val="{color}"/>')
    # Devanagari is a complex script (sized by szCs); its fonts are tall, so set it ~15% smaller than the Latin text
    if sz:
        p.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{cs or round(sz * 0.85)}"/>')
    else:
        p.append('<w:szCs w:val="20"/>')
    if sup:
        p.append('<w:vertAlign w:val="superscript"/>')
    if sub:
        p.append('<w:vertAlign w:val="subscript"/>')
    rpr = f"<w:rPr>{''.join(p)}</w:rPr>" if p else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def runs(text, **base):
    out = []
    for piece in TOKEN.split(text):
        if not piece:
            continue
        kw = dict(base)
        if piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
            kw["b"] = True
            out.append(run(piece[2:-2], **kw))
        elif piece.startswith("^{"):
            kw["sup"] = True
            out.append(run(piece[2:-1], **kw))
        elif piece.startswith("_{"):
            kw["sub"] = True
            out.append(run(piece[2:-1], **kw))
        elif piece.startswith("`") and piece.endswith("`"):
            kw["mono"] = True
            kw["sz"] = base.get("sz") or 21
            out.append(run(piece[1:-1], **kw))
        elif piece.startswith("*") and piece.endswith("*") and len(piece) > 2:
            kw["i"] = True
            out.append(run(piece[1:-1], **kw))
        else:
            out.append(run(piece, **kw))
    return "".join(out)


DEVA = re.compile(r"[\u0900-\u097F]")
BODY_LINE = 293                      # 12 pt Calibri single spacing in twips (1.22 x 12 pt)


def para(inner, style=None, keep_next=False, num=False, border=False, shd=None, before=0, after=0,
         ind_left=None, ind_hanging=None, jc=None, line=None, deva_line=None):
    p = []
    if style:
        p.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        p.append("<w:keepNext/>")
    if num:
        p.append('<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>')
    if border:
        p.append('<w:pBdr><w:bottom w:val="single" w:sz="12" w:space="1" w:color="auto"/></w:pBdr>')
    if shd:
        p.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shd}"/>')
    # Devanagari fonts (Mangal, Kohinoor) have very tall line metrics; body text is pinned to normal single
    # spacing (exact = 1.22 x font size, what Calibri single spacing gives) so lines with Nepali words match the rest
    if deva_line:
        line = deva_line
    sp = f'w:before="{before}" w:after="{after}"'
    if line:
        sp += f' w:line="{line}" w:lineRule="exact"'
    if before or after or line:
        p.append(f"<w:spacing {sp}/>")
    if ind_left is not None or ind_hanging is not None:
        a = f'w:left="{ind_left or 0}"'
        if ind_hanging:
            a += f' w:hanging="{ind_hanging}"'
        p.append(f"<w:ind {a}/>")
    if jc:
        p.append(f'<w:jc w:val="{jc}"/>')
    ppr = f"<w:pPr>{''.join(p)}</w:pPr>" if p else ""
    return f"<w:p>{ppr}{inner}</w:p>"


BODY = []


def blank():
    BODY.append("<w:p/>")


def title(t):
    BODY.append(para(run(t, b=True, sz=32), jc="center"))


def centered(t, sz=None):
    BODY.append(para(runs(t, sz=sz), jc="center"))


def rule():
    BODY.append(para("", border=True))


def label(t):
    # the template's section labels: bold text ending in a colon, on its own line
    BODY.append(para(run(t, b=True), keep_next=True, after=40))


def text(t, after=80, keep_next=False):
    BODY.append(para(runs(t), after=after, keep_next=keep_next, deva_line=BODY_LINE))


def step(t):
    # the template's "1 – ..." lines, with a hanging indent so wrapped lines align
    BODY.append(para(runs(t), after=60, ind_left=360, ind_hanging=360, deva_line=BODY_LINE))


def bullet(t):
    # the template's own dash list (ListParagraph + numId 1)
    BODY.append(para(runs(t), style="ListParagraph", num=True, deva_line=BODY_LINE))


def caption(t):
    BODY.append(para(run(t, b=True, sz=21), keep_next=True, before=80, after=40))


def code(lines):
    for n, ln in enumerate(lines):
        BODY.append(para(run(ln, mono=True, sz=16), shd="F2F2F2", ind_left=180,
                         keep_next=n < len(lines) - 1, after=40 if n == len(lines) - 1 else 0))


def table(widths, header, rows, sz=19, bold_rows=()):
    assert sum(widths) == CONTENT_W, (sum(widths), CONTENT_W)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    borders = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
                      for s in ("top", "left", "bottom", "right", "insideH", "insideV"))

    def cell(t, w, head=False, bold=False):
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="D9D9D9"/>' if head else ""
        inner = runs(t, sz=sz, b=head or bold, cs=sz)
        return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}</w:tcPr>'
                f'{para(inner, keep_next=head, deva_line=round(sz * 12.2))}</w:tc>')

    trs = ['<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>'
           + "".join(cell(h, w, head=True) for h, w in zip(header, widths)) + "</w:tr>"]
    for r_i, r in enumerate(rows):
        trs.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>'
                   + "".join(cell(c, w, bold=r_i in bold_rows) for c, w in zip(r, widths)) + "</w:tr>")
    BODY.append(
        '<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
        f'<w:tblW w:w="{CONTENT_W}" w:type="dxa"/><w:tblBorders>{borders}</w:tblBorders>'
        '<w:tblLayout w:type="fixed"/>'
        '<w:tblCellMar><w:top w:w="15" w:type="dxa"/><w:left w:w="85" w:type="dxa"/>'
        '<w:bottom w:w="15" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar>'
        '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
        f"</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>")
    BODY.append(para("", after=40))


def ref(t):
    BODY.append(para(runs(t, sz=18), ind_left=360, ind_hanging=360))


# ================================================================ content
title("CS680 Advanced Algorithms")
title("Project 2: Nepali – English Word Translation from Word Embeddings")
centered("Samrat Raj Sharma  ·  November 2026")
rule()
blank()

label("Objective:")
text("To apply an algorithm to a real data set: translate single words between Nepali and English with the IEEE "
     "DataPort Nepali word embeddings. A linear map learned from a bilingual dictionary carries Nepali word vectors into "
     "the English word2vec space (and back); a word is translated by its nearest neighbours there.")
blank()

label("1 – Data set:")
text("**Main data set:** *300-Dimensional Word Embeddings for Nepali Language* (R. Lamsal, IEEE DataPort, "
     "DOI 10.21227/dz6s-my90), a word2vec model (CBOW, window 10, 15 negative samples, minimum count 2) trained on "
     "about 90 million words of Nepali news. The file is word2vec text (UTF-8, 1.8 GB): a header `515851 300`, then "
     "one line per word with its 300 numbers, most frequent first. **Supporting data:** English GoogleNews word2vec "
     "vectors and a Nepali–English dictionary, grown from a 1,053-pair seed to 5,074 pairs.",
     after=40)
caption("Table 1. Data used")
table([3300, 4300, 3200],
      ["Data", "Size", "Use"],
      [["Nepali word2vec (IEEE DataPort)", "515,851 words × 300 dimensions (top 100,000 used)", "Source space"],
       ["English GoogleNews word2vec", "Top 200,000 words × 300 dimensions", "Target space"],
       ["Dictionary (seed, verbs, expansion)", "5,074 pairs (1,051 + 114 + 3,909), 3,590 word groups",
        "Train 3,578 / dev 740 / test 756"]])
text("**Reading and organizing the data.** The code reads the first 200,000 lines of each file into a float32 NumPy "
     "array plus a word list and caches both in binary form (0.03 s to load instead of 2 s). Vectors are scaled to unit "
     "length, mean-centred and scaled again. Inspecting the data found three problems that shaped the design:",
     after=0, keep_next=True)
bullet("**The Nepali corpus was suffix-stripped and stopword-removed before training.** नेपाल (Nepal) is the 10th most "
       "frequent word but नेपालको (of Nepal) is word 336,531; र (and) and छ (is) have no vector. So Nepali input is "
       "reduced to its stem (case markers such as को, मा, ले and the plural हरू removed; spelling variants corrected).")
bullet("**Both vocabularies are noisy.** 434 of the top 100,000 Nepali tokens are damaged by legacy-font conversion; in "
       "GoogleNews, 23,658 of the top 100,000 are phrases (New_York), digits appear as #, and *a*, *of*, *and* are "
       "missing. Filters remove these from the possible answers, and typed English is case-folded (CHINA → China).")
bullet("**Leak-free split.** Pairs that share a Nepali or English word are linked into groups, and whole groups go to "
       "train / dev / test (70 / 15 / 15), so a word’s second translation never leaks into the test.")
blank()

label("2 – Hypothesis:")
text("Word2vec places a word by the contexts it appears in. If Nepali and English news use words in similar contexts, "
     "the two independently trained spaces should have a similar shape, so **one linear map learned from a few "
     "thousand known pairs should also translate words that were never in the dictionary.** Question: for held-out "
     "words, how often is the correct translation first (P@1) or among the first five (P@5), in both directions? "
     "We expected only 10–30% P@1, because the Nepali corpus is small (90 million words) and preprocessed. We "
     "also asked what limits accuracy: the map, the dictionary size or the embeddings.", after=0)
blank()

label("3 – Algorithm:")
step("1 – **Orthogonal Procrustes:** with the unit vectors of paired Nepali and English words as the rows of X "
     "and Y (d = 300), the rotation W minimizing ‖XW − Y‖_{F} with W^{T}W = I is "
     "W = UV^{T}, where UΣV^{T} is the SVD of X^{T}Y. A rotation keeps distances in the Nepali space unchanged.")
step("2 – **Refinement (3 rounds):** among the 15,000 most frequent words, pairs that are each other’s nearest "
     "neighbour across languages (about 5,000–6,000) are added to the dictionary and W is solved again.")
step("3 – **Least-squares maps:** on dictionary + induced pairs, ridge regression gives "
     "W_{f} = (X^{T}X + λI)^{−1}X^{T}Y (Nepali → English) and W_{b} = (Y^{T}Y + λI)^{−1}Y^{T}X "
     "(English → Nepali), λ = 1.")
step("4 – **CSLS retrieval:** CSLS(x, y) = 2·cos(W_{f}x, y) − r_{T}(W_{f}x) − r_{S}(y), where r is the "
     "mean cosine to the 10 nearest neighbours in the other language; it penalizes “hub” words near everything.")
step("5 – **Re-ranking:** logistic regression re-orders the top 20 candidates using 15 features (CSLS score, rank, "
     "reverse rank, word frequency, plural / capital patterns, sound-alike score for loanwords). It is trained only on "
     "cross-validated candidates, never on test words.")
step("6 – **Output:** forms of one word share a slot (vaccine / vaccines), so five different words are shown, with a "
     "confidence label (high / medium / low) from the top similarity.")
text("**Cost.** Procrustes and the ridge maps cost O(nd^{2} + d^{3}) for n pairs: under a second. Training (about 85 s) "
     "is dominated by nearest-neighbour searches: each refinement round is O(m^{2}d) for m = 15,000 "
     "(≈ 7 × 10^{10} multiply-adds per direction). Translating a word is a matrix–vector product over "
     "V = 200,000 candidates, O(Vd), plus a partial sort for the top k: milliseconds.", after=0)
blank()

label("4 – Code:")
text("Python 3.13 with NumPy and SciPy. `core/` holds the library (`cache_vectors.py` reads the data, `ne_normalize.py` "
     "and the two filters clean it, `nn_core.py` is the model, `rerank.py` the re-ranker); the commands are "
     "`build_dictionary.py`, `train.py`, `train_reranker.py`, `evaluate.py` and `translate.py`, plus a web demo "
     "(`web/server.py`). Core of the training step (`core/nn_core.py`, shortened):", after=40, keep_next=True)
code(["def procrustes(A, B):                                # W = U V^T,  U S V^T = svd(A^T B)",
      "    U, _, Vt = np.linalg.svd(A.T @ B)",
      "    return U @ Vt",
      "def fit(self, pairs, rounds=3, refine_vocab=15000):",
      "    fit1 = lambda p: procrustes(self.NE[[a for a, _ in p]], self.EN[[b for _, b in p]])",
      "    W = fit1(pairs)",
      "    for _ in range(rounds):                             # refinement: add mutual nearest neighbours",
      "        W = fit1(list(set(pairs) | set(mutual_nn(self.NE @ W, self.EN, refine_vocab, k=10))))",
      "    X, Y = ...                                          # dictionary + induced pairs",
      "    self.Wf = np.linalg.solve(X.T @ X + lam * np.eye(300), X.T @ Y)    # Nepali -> English",
      "    self.Wb = np.linalg.solve(Y.T @ Y + lam * np.eye(300), Y.T @ X)    # English -> Nepali"])
blank()

label("5 – Results:")
text("Settings were chosen on the dev split or by 5-fold cross-validation on train + dev. Final numbers come from the "
     "test split (752 usable pairs; 737 Nepali and 550 English queries, never used in training; 95% intervals about "
     "±3–4 points).", after=0, keep_next=True)
caption("Table 2. Held-out test results (%)")
table([4800, 1500, 1500, 1500, 1500],
      ["Model", "NE → EN P@1", "NE → EN P@5", "EN → NE P@1", "EN → NE P@5"],
      [["Rotation (Procrustes + refinement + CSLS)", "40.2", "65.4", "55.8", "73.3"],
       ["Least-squares maps + CSLS", "41.8", "68.4", "56.2", "74.9"],
       ["Least squares + re-ranker (final model)", "52.5", "75.7", "58.9", "79.3"],
       ["Final model as shown (word forms merged)", "56.4", "76.8", "59.3", "79.6"]],
      bold_rows=(3,))
caption("Table 3. What each design choice changed (P@1 points; cross-validation or dev)")
table([6600, 2100, 2100],
      ["Change", "NE → EN", "EN → NE"],
      [["3 refinement rounds instead of none (dev)", "+4.2", "+14.6"],
       ["Re-ranker added on top of the rotation", "+9.5", "+4.9"],
       ["Least-squares maps instead of the rotation (both re-ranked)", "+1.5", "+2.1"],
       ["Small neural network (MLP) correction instead of the rotation", "+1.4", "not tested"],
       ["4× more training pairs (856 → 3,445 per fold)", "+2.8", "not tested"],
       ["fastText Nepali vectors instead of the IEEE vectors", "−9.1", "−17.1"]])
caption("Table 4. Example output of translate.py (five answers, best first)")
table([2600, 6900, 1300],
      ["Input", "Answers", "Confidence"],
      [["घरमा “in the house” → घर", "house, home, farmhouse, apartment, bungalow", "high"],
       ["खोप “vaccine”", "vaccine, immunization, inoculation, preventive, measles", "medium"],
       ["पश्चिम “west”", "south, east, west, north, coast", "medium"],
       ["mother", "आमा (mother), छोरी (daughter), श्रीमान (husband), ससुरा (father-in-law), श्रीमान्", "high"]])
text("**What the errors show.**", after=0, keep_next=True)
bullet("**Neighbours of the right word:** the most common error is a word of the same kind (directions, numbers, "
       "family words; see पश्चिम and mother). Word2vec puts these together in both languages, so no map separates them.")
bullet("**The map is not the bottleneck:** a rotation fitted on the very words it is scored on reaches only 65% P@1 "
       "(39% on unseen words). **Rare words are harder:** P@5 is 84% for the 1,000 most frequent Nepali words, 63% "
       "beyond rank 10,000.")
bullet("**Strict scoring understates quality:** 36 of 100 sampled first-choice misses were acceptable synonyms "
       "(धन → money). With a *high* label the first answer is right about 70% of the time, with *low* about 30%.")
blank()

label("6 – Conclusions:")
bullet("**The hypothesis holds.** A linear map learned from about 4,300 pairs translates unseen words: the right word "
       "is among the five answers for 77% of Nepali and 80% of English words, and first for 56% / 59%, well above the "
       "10–30% we expected.")
bullet("**The steps around the map mattered more than the map:** refinement and the re-ranker added about 14 points "
       "(Nepali → English); least squares or an MLP 1–3, four times more pairs about 3.")
bullet("**The data sets the ceiling:** the corpus preprocessing dictated the input handling, and fastText Nepali "
       "vectors were 9–17 points worse than the IEEE vectors, more than any algorithm change.")
bullet("**Limits and caveats:** single words only; words without a vector (र, many names, rare words) cannot be "
       "translated; verbs work only as infinitives (खान, to eat). The ~4,000 pairs added to the seed were not checked by a "
       "second Nepali speaker; the test split was scored more than once (no setting was chosen on it); synonyms count "
       "as errors, so strict numbers are a lower bound.")
blank()

label("References:")
ref("[1] R. Lamsal, “300-Dimensional Word Embeddings for Nepali Language,” IEEE DataPort, doi:10.21227/dz6s-my90.  "
    "[2] T. Mikolov, Q. V. Le, I. Sutskever, “Exploiting Similarities among Languages for Machine Translation,” "
    "arXiv:1309.4168, 2013.  [3] P. H. Schönemann, “A Generalized Solution of the Orthogonal Procrustes "
    "Problem,” Psychometrika 31, 1966.  [4] C. Xing, D. Wang, C. Liu, Y. Lin, “Normalized Word Embedding and "
    "Orthogonal Transform for Bilingual Word Translation,” NAACL 2015.  [5] A. Conneau, G. Lample, M. Ranzato, "
    "L. Denoyer, H. Jégou, “Word Translation Without Parallel Data,” ICLR 2018.  [6] E. Grave, "
    "P. Bojanowski, P. Gupta, A. Joulin, T. Mikolov, “Learning Word Vectors for 157 Languages,” LREC 2018.")

# ================================================================ assemble
work = tempfile.mkdtemp()
d = os.path.join(work, "d")
if TEMPLATE.endswith(".docx"):
    with zipfile.ZipFile(TEMPLATE) as z:
        for name in z.namelist():                     # refuse absolute paths / parent references
            if name.startswith("/") or ".." in name.split("/"):
                sys.exit(f"unsafe path in template: {name}")
        z.extractall(d)
else:
    shutil.copytree(TEMPLATE, d)

doc_path = os.path.join(d, "word", "document.xml")
xml = open(doc_path, encoding="utf-8").read()
head = xml[: xml.index("<w:body>") + len("<w:body>")]
sect = re.search(r"<w:sectPr\b.*?</w:sectPr>", xml, re.S).group(0)
open(doc_path, "w", encoding="utf-8").write(head + "".join(BODY) + sect + "</w:body></w:document>")

hdr_path = os.path.join(d, "word", "header1.xml")
hdr = open(hdr_path, encoding="utf-8").read()
assert hdr.count('<w:t xml:space="preserve"> 1</w:t>') == 1
open(hdr_path, "w", encoding="utf-8").write(hdr.replace('<w:t xml:space="preserve"> 1</w:t>',
                                                        '<w:t xml:space="preserve"> 2</w:t>'))

core_path = os.path.join(d, "docProps", "core.xml")
core = open(core_path, encoding="utf-8").read()
core = core.replace("<dc:title></dc:title>", "<dc:title>CS680 Project 2: Nepali-English Word Translation</dc:title>")
core = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>Samrat Raj Sharma</dc:creator>", core)
core = re.sub(r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", "<cp:lastModifiedBy>Samrat Raj Sharma</cp:lastModifiedBy>", core)
core = re.sub(r"<cp:revision>\d+</cp:revision>", "<cp:revision>1</cp:revision>", core)
core = re.sub(r'(<dcterms:created xsi:type="dcterms:W3CDTF">).*?(</dcterms:created>)', r"\g<1>2026-11-15T00:00:00Z\2", core)
core = re.sub(r'(<dcterms:modified xsi:type="dcterms:W3CDTF">).*?(</dcterms:modified>)', r"\g<1>2026-11-15T00:00:00Z\2", core)
open(core_path, "w", encoding="utf-8").write(core)

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
if os.path.exists(OUT):
    os.remove(OUT)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    # [Content_Types].xml first, files only (no folder entries)
    names = []
    for root, _, files in os.walk(d):
        for f in files:
            full = os.path.join(root, f)
            names.append(os.path.relpath(full, d))
    names.sort(key=lambda n: (n != "[Content_Types].xml", n))
    for n in names:
        z.write(os.path.join(d, n), n)
shutil.rmtree(work)
print("wrote", OUT, "paragraph/table blocks:", len(BODY))
