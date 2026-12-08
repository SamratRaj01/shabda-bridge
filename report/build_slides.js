// Builds the CS680 Project 2 slide deck (Nepali <-> English word translation).
//   NODE_PATH=<folder with pptxgenjs, react, react-dom, react-icons, sharp> node build_slides.js out.pptx
// Numbers come from PROGRESS.md / the course paper (report/CS680_Project2_Report.docx);
// translate.py examples were run on models/current.
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const Lu = require("react-icons/lu");

const SKILL = process.env.PPTX_SKILL_DIR ||
  "/Users/samratrajsharma/.claude/skills/synced/18fddcda-dc4c-4a2a-bf25-c5df4b42e88d_e95d5ec8-1069-49e1-954e-2e95dba4b4c3/pptx";
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));
const OUT = process.argv[2] || "CS680_Project2_Slides.pptx";

// Calm palette: misty background, slate-teal text; terracotta = Nepali words, teal = English words
// Inter (headings, numbers) and Lato (text) are in report/fonts; install them on the computer that shows the deck.
const THEME = {
  name: "Two Languages",
  headFontFace: "Inter",
  bodyFontFace: "Lato",
  colors: {
    dk1: "3A4B55", lt1: "FFFFFF", dk2: "24424E", lt2: "F1F5F4",
    accent1: "B0583F", accent2: "2B7880", accent3: "9AABB2", accent4: "E0B27A",
    accent5: "7FA08A", accent6: "5A6C76", hlink: "2B7880", folHlink: "6B6285",
    line: "DCE6E4",
  },
};
const H = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "CS680 Project 2: Nepali-English Word Translation";
pres.author = "Samrat Raj Sharma";
pres.subject = "Cross-lingual word-embedding alignment";
const C = pres.SchemeColor;
const NE = C.accent1, EN = C.accent2; // Nepali words crimson, English words blue
const L = 0.6, W = 12.13;             // left margin, content width

// ---------------------------------------------------------------- helpers
// rich("a **bold** W_{f} X^{T}") -> text runs; "\n" starts a new line
function rich(str, base = {}, boldOpts = {}) {
  const runs = [];
  const lines = str.split("\n");
  lines.forEach((line, li) => {
    const parts = line.split(/(\*\*[^*]+\*\*|_\{[^}]+\}|\^\{[^}]+\})/).filter((s) => s !== "");
    if (!parts.length) parts.push(" ");
    parts.forEach((p, pi) => {
      let o = Object.assign({}, base), t = p;
      if (p.startsWith("**")) { t = p.slice(2, -2); Object.assign(o, { bold: true }, boldOpts); }
      else if (p.startsWith("_{")) { t = p.slice(2, -1); o.subscript = true; }
      else if (p.startsWith("^{")) { t = p.slice(2, -1); o.superscript = true; }
      if (pi === parts.length - 1 && li < lines.length - 1) o.breakLine = true;
      runs.push({ text: t, options: o });
    });
  });
  return runs;
}
function T(slide, text, o) {
  const opts = Object.assign({ isTextBox: true, margin: 0, valign: "top", fontSize: 14, color: C.text1 }, o);
  slide.addText(typeof text === "string" ? rich(text, {}, o && o.boldOpts ? o.boldOpts : {}) : text, opts);
}
function box(slide, x, y, w, h, fill, name, extra = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, Object.assign({ x, y, w, h, rectRadius: 0.1, fill: { color: fill }, line: { type: "none" }, objectName: name }, extra));
}
const ICONS = {};
async function loadIcons(names) {
  for (const n of names) {
    const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Lu[n], { size: 256, color: "#FFFFFF" }));
    const buf = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
    ICONS[n] = "image/png;base64," + buf.toString("base64");
  }
}
function iconCircle(slide, name, x, y, d, color) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color }, line: { type: "none" }, objectName: "icon circle " + name });
  const p = d * 0.24;
  slide.addImage({ data: ICONS[name], x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, altText: name.replace(/^Lu/, "") + " icon" });
}
function numCircle(slide, n, x, y, d, color, fontSize = 16) {
  slide.addText(String(n), { shape: pres.shapes.OVAL, x, y, w: d, h: d, fill: { color }, line: { type: "none" }, color: C.background1, bold: true, fontSize, align: "center", valign: "middle", margin: 0, objectName: "step " + n });
}
// ---- vector-space diagrams (slides 7-9): schematic 2-D points, x and y inside the unit circle, y up
// (x, y) is the English word; the Nepali word before stretching is unstretched(w), so a rotation alone leaves small gaps.
const DIAG_WORDS = [
  { ne: "नदी", en: "river", x: -0.12, y: -0.6 }, { ne: "पानी", en: "water", x: 0.2, y: -0.33 },
  { ne: "घर", en: "house", x: 0.38, y: 0.15 }, { ne: "विद्यालय", en: "school", x: 0.12, y: 0.58 },
  { ne: "आमा", en: "mother", x: -0.4, y: 0.27 }, { ne: "छोरी", en: "daughter", x: -0.33, y: -0.15 },
];
const SX = 1.25, SY = 0.8;
const unstretched = (w) => stretch([w.x, w.y], 1 / SX, 1 / SY);
function rot([x, y], deg) {
  const a = deg * Math.PI / 180;
  return [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)];
}
function stretch([x, y], sx, sy) { return [x * sx, y * sy]; }
function spacePanel(slide, { cx, cy, rx, ry, label, color }) {
  slide.addShape(pres.shapes.OVAL, { x: cx - rx, y: cy - ry, w: 2 * rx, h: 2 * ry, fill: { color: C.background1 }, line: { color: C.accent3, width: 1.5 }, objectName: "space" });
  const top = cy - Math.max(ry, 1.5) - 0.42;
  T(slide, typeof label === "string" ? [{ text: label }] : label, { x: cx - 2, y: top, w: 4, h: 0.32, fontSize: 14, bold: true, color, align: "center", valign: "middle" });
  return { cx, cy, rx, ry };
}
function plotWord(slide, p, [x, y], text, color, side) {
  const d = 0.14, px = p.cx + x * p.rx, py = p.cy - y * p.ry;
  slide.addShape(pres.shapes.OVAL, { x: px - d / 2, y: py - d / 2, w: d, h: d, fill: { color }, line: { type: "none" }, objectName: "point " + text });
  const w = 0.95;
  T(slide, text, { x: side === "l" ? px - d / 2 - 0.05 - w : px + d / 2 + 0.05, y: py - 0.16, w, h: 0.32, fontSize: 14, color, align: side === "l" ? "right" : "left", valign: "middle" });
}
function mapArrow(slide, x, cy, w, label, fontSize = 22) {
  slide.addShape(pres.shapes.RIGHT_ARROW, { x, y: cy - 0.18, w, h: 0.36, fill: { color: C.text2 }, line: { type: "none" }, objectName: "map arrow" });
  T(slide, rich(label, { bold: true }), { x: x - 0.15, y: cy - 0.68, w: w + 0.3, h: 0.45, fontSize, color: C.text2, fontFace: "+mj-lt", align: "center", valign: "middle" });
}
function arrow(slide, x1, y1, x2, y2, color, plain) {
  slide.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1,
    line: Object.assign({ color, width: 2.25 }, plain ? {} : { endArrowType: "triangle" }), objectName: "vector" });
}
// ---------------------------------------------------------------- slides
const NOTES = require(path.join(__dirname, "slide_notes.json"));
// Nepali heading above each English title
const GLOSS = { "Objective": "उद्देश्य", "Data set": "तथ्याङ्क", "Inspecting the data": "तथ्याङ्क जाँच", "Hypothesis": "परिकल्पना", "Algorithm": "विधि",
  "Scaling the vectors": "नाप मिलाउने", "Rotating the space": "घुमाउने", "Stretching the space": "तन्काउने", "The math": "गणित", "Running time": "समय",
  "Code": "कोड", "Results": "नतिजा", "What made the difference": "फरक", "Examples": "उदाहरण", "What the errors show": "त्रुटि",
  "Limits": "सीमा", "Conclusions": "निष्कर्ष", "Try it live": "प्रयास", "References": "सन्दर्भ" };
let slideNo = 0;
function addSlide(master, title, kicker) {
  const s = pres.addSlide({ masterName: master });
  s.addText(GLOSS[title], { placeholder: "gloss" });
  s.addText(title, { placeholder: "title" });
  if (kicker) s.addText(kicker, { placeholder: "kicker" });
  slideNo++;
  s.addNotes(NOTES[slideNo]);
  return s;
}
function card(s, x, y, w, h, name) { box(s, x, y, w, h, C.background1, name, { line: { color: H.line, width: 1 } }); }
function bubble(s, x, y, w, h, fill, name, flip) {
  s.addShape("wedgeRoundRectCallout", { x, y, w, h, fill: { color: fill }, line: { type: "none" }, flipH: !!flip, objectName: name });
}
function rightArrow(s, x, y, d = 0.25) { s.addShape(pres.shapes.RIGHT_ARROW, { x, y, w: d, h: d, fill: { color: C.accent3 }, line: { type: "none" }, objectName: "arrow" }); }
const HEAD = { fontFace: "+mj-lt", bold: true, color: C.text2 };
function foot(s, t) { T(s, t, { x: L, y: 6.55, w: W, h: 0.3, fontSize: 12, color: C.accent6 }); }

// faint letters of both scripts behind the content
async function letters(bg, ne, en, marks) {
  const t = marks.map(([ch, x, y, size, op]) => {
    const dev = /[ऀ-ॿ]/.test(ch);
    return `<text x="${x}" y="${y}" font-size="${size}" font-weight="700" font-family="${dev ? "Devanagari Sangam MN, Kohinoor Devanagari" : "Helvetica Neue, Arial"}" fill="${dev ? ne : en}" fill-opacity="${op}">${ch}</text>`;
  }).join("");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900"><rect width="1600" height="900" fill="${bg}"/>${t}</svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
async function masters() {
  const light = await letters("#" + H.lt2, "#" + H.accent1, "#" + H.accent2, [
    ["अ", 1290, 185, 190, 0.09], ["A", 1465, 150, 130, 0.09], ["क", 1150, 120, 90, 0.07], ["b", 1070, 190, 70, 0.07],
    ["ज्ञ", -20, 885, 120, 0.07], ["G", 1530, 890, 110, 0.07], ["ख", 1400, 900, 80, 0.07], ["e", 780, 890, 70, 0.06], ["म", 900, 905, 80, 0.06]]);
  const dark = await letters("#" + H.dk2, "#" + H.accent4, "#8FC1BE", [
    ["अ", 1180, 270, 320, 0.13], ["A", 1420, 800, 300, 0.13], ["क", 860, 130, 150, 0.1], ["b", 1010, 860, 170, 0.1],
    ["ज्ञ", 1440, 480, 170, 0.1], ["ख", 780, 860, 120, 0.08], ["e", 1060, 200, 110, 0.08], ["म", 30, 880, 110, 0.07], ["R", 560, 110, 90, 0.07], ["न", 1260, 900, 130, 0.08]]);
  pres.defineSlideMaster({
    title: "Title Dark", background: { data: dark },
    objects: [
      { rect: { x: L, y: 1.45, w: 1.1, h: 0.05, fill: { color: C.accent4 } } },
      { placeholder: { options: { name: "gloss", type: "body", x: L, y: 1.5, w: 7, h: 0.5, fontSize: 22, bold: true, color: C.accent4, margin: 0, valign: "top" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: L, y: 2.15, w: 7.2, h: 1.9, fontSize: 48, bold: true, color: C.background1, margin: 0, valign: "top", align: "left" }, text: "" } },
      { placeholder: { options: { name: "subtitle", type: "body", x: L, y: 4.2, w: 7, h: 0.5, fontSize: 20, color: C.background2, margin: 0, valign: "top" }, text: "" } },
      { placeholder: { options: { name: "byline", type: "body", x: L, y: 6.2, w: 7.3, h: 0.5, fontSize: 16, color: C.background2, margin: 0, valign: "top" }, text: "" } },
    ],
  });
  [["Content", false], ["Content Dark", true]].forEach(([name, dk]) => pres.defineSlideMaster({
    title: name, background: { data: dk ? dark : light },
    objects: [
      { rect: { x: L, y: 0.36, w: 0.8, h: 0.04, fill: { color: dk ? C.accent4 : C.accent1 } } }, // the bar Devanagari letters hang from
      { placeholder: { options: { name: "gloss", type: "body", x: L, y: 0.4, w: 5, h: 0.34, fontSize: 15, bold: true, color: dk ? C.accent4 : C.accent1, margin: 0, valign: "top" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: L, y: 0.74, w: 10, h: 0.62, fontSize: 32, bold: true, color: dk ? C.background1 : C.text2, margin: 0, valign: "middle", align: "left" }, text: "" } },
      { placeholder: { options: { name: "kicker", type: "body", x: L, y: 1.36, w: 10, h: 0.36, fontSize: 17, color: dk ? C.background2 : C.accent6, margin: 0, valign: "top" }, text: "" } },
    ],
    slideNumber: { x: 12.23, y: 7.0, w: 0.5, h: 0.3, fontSize: 11, color: dk ? C.background2 : C.accent6, align: "right" },
  }));
}

async function build() {
  await loadIcons(["LuDatabase", "LuArrowLeftRight", "LuListOrdered", "LuTarget", "LuScissors", "LuFilter", "LuSplit",
    "LuSigma", "LuSearch", "LuTimer", "LuTriangleAlert", "LuScale"]);
  await masters();

  // 1 Title
  let s = pres.addSlide({ masterName: "Title Dark" });
  slideNo = 1; s.addNotes(NOTES[1]);
  s.addText("नेपाली ⇄ अङ्ग्रेजी", { placeholder: "gloss" });
  s.addText("Nepali ⇄ English Word Translation", { placeholder: "title" });
  s.addText("One map between two languages", { placeholder: "subtitle" });
  s.addText("Samrat Raj Sharma  ·  CS680 Project 2  ·  November 2026", { placeholder: "byline" });
  bubble(s, 8.5, 2.0, 2.6, 1.3, C.background1, "Nepali bubble");
  T(s, "पानी", { x: 8.5, y: 2.0, w: 2.6, h: 1.3, fontSize: 40, bold: true, color: NE, align: "center", valign: "middle" });
  bubble(s, 9.9, 4.0, 2.6, 1.3, C.accent4, "English bubble", true);
  T(s, "water", { x: 9.9, y: 4.0, w: 2.6, h: 1.3, fontSize: 36, bold: true, color: C.text2, align: "center", valign: "middle" });

  // 2 Objective
  s = addSlide("Content", "Objective", "Translate single words, both ways");
  [["LuDatabase", "Real data", "Nepali and English word vectors"], ["LuArrowLeftRight", "Both directions", "The script picks the direction"],
    ["LuListOrdered", "Ranked answers", "Five candidates with scores"], ["LuTarget", "Fair test", "Scored on unseen words"]].forEach(([ic, h, b], i) => {
    const y = 2.2 + i * 1.15;
    iconCircle(s, ic, L, y, 0.75, i % 2 ? EN : NE);
    T(s, h, { x: L + 1, y: y - 0.02, w: 4.6, h: 0.4, fontSize: 19, ...HEAD });
    T(s, b, { x: L + 1, y: y + 0.4, w: 4.6, h: 0.35, fontSize: 16, color: C.accent6 });
  });
  [["पानी", NE, EN, [["water", "0.77"], ["rainwater", "0.56"], ["seawater", "0.55"]]],
    ["river", EN, NE, [["नदी", "0.77"], ["खोला", "0.68"], ["कालीगण्डकी", "0.69"]]]].forEach(([q, qc, ac, ans], i) => {
    const y = 2.05 + i * 2.4;
    bubble(s, 6.7, y + 0.35, 1.9, 1.0, qc, "query " + q);
    T(s, q, { x: 6.7, y: y + 0.35, w: 1.9, h: 1.0, fontSize: 26, bold: true, color: C.background1, align: "center", valign: "middle" });
    rightArrow(s, 8.78, y + 0.73);
    card(s, 9.2, y, 3.53, 2.0, "answers " + q);
    ans.forEach(([w, sc], j) => {
      T(s, w, { x: 9.5, y: y + 0.15 + j * 0.57, w: 2.1, h: 0.55, fontSize: j ? 17 : 20, bold: !j, color: j ? C.accent6 : ac, valign: "middle" });
      T(s, sc, { x: 11.5, y: y + 0.15 + j * 0.57, w: 0.95, h: 0.55, fontSize: 16, color: C.accent6, align: "right", valign: "middle" });
    });
  });

  // 3 Data set
  s = addSlide("Content", "Data set", "Two sets of word vectors and a dictionary");
  [["515,851", NE, "Nepali words"], ["200,000", EN, "English words"], ["5,074", C.text2, "dictionary pairs"], ["70/15/15", C.text2, "train / dev / test"]].forEach(([n, col, lab], i) => {
    const x = L + i * (2.84 + 0.257);
    card(s, x, 2.1, 2.84, 1.9, "stat " + (i + 1));
    T(s, n, { x, y: 2.35, w: 2.84, h: 0.75, fontSize: 32, bold: true, color: col, fontFace: "+mj-lt", align: "center", valign: "middle" });
    T(s, lab, { x, y: 3.15, w: 2.84, h: 0.4, fontSize: 17, color: C.accent6, align: "center" });
  });
  ["Read the text file", "Keep top words", "Cache as binary", "Scale the vectors"].forEach((t, i) => {
    const x = L + i * (2.84 + 0.257);
    numCircle(s, i + 1, x + 1.17, 4.75, 0.5, C.accent2);
    T(s, t, { x, y: 5.4, w: 2.84, h: 0.4, fontSize: 17, color: C.text1, align: "center" });
    if (i < 3) rightArrow(s, x + 2.84, 4.88);
  });

  // 4 Data problems
  s = addSlide("Content", "Inspecting the data", "Three problems, three fixes");
  [["LuScissors", "Endings removed", [{ text: "नेपालको", options: { color: C.accent3, strike: "sngStrike" } }, { text: "  नेपाल", options: { color: NE, bold: true } }], "Reduce to the stem"],
    ["LuFilter", "Noisy words", [{ text: "New_York  ##  </s>", options: { color: EN } }], "Filter the answers"],
    ["LuSplit", "Leaky splits", [{ text: "घर", options: { color: NE, bold: true } }, { text: " = house, home", options: { color: EN } }], "Split by word group"]].forEach(([ic, h, exm, fix], i) => {
    const x = L + i * (3.9 + 0.215);
    card(s, x, 2.1, 3.9, 4.1, "problem " + (i + 1));
    iconCircle(s, ic, x + 1.55, 2.45, 0.8, NE);
    T(s, h, { x, y: 3.45, w: 3.9, h: 0.45, fontSize: 21, align: "center", ...HEAD });
    T(s, exm, { x, y: 4.05, w: 3.9, h: 0.6, fontSize: 20, align: "center", valign: "middle" });
    box(s, x + 0.4, 5.1, 3.1, 0.7, C.background2, "fix " + (i + 1));
    T(s, "✓  " + fix, { x: x + 0.4, y: 5.1, w: 3.1, h: 0.7, fontSize: 17, bold: true, color: EN, align: "center", valign: "middle" });
  });

  // 5 Hypothesis
  s = addSlide("Content", "Hypothesis", "Similar contexts, similar shapes");
  const pts = [["नदी", "river", 0.12, 0.22, 0.36, 0.12], ["खोला", "stream", 0.40, 0.12, 0.64, 0.22], ["पानी", "water", 0.18, 0.45, 0.26, 0.33],
    ["घर", "house", 0.55, 0.42, 0.56, 0.55], ["आमा", "mother", 0.30, 0.72, 0.18, 0.62], ["छोरी", "daughter", 0.55, 0.84, 0.29, 0.87]];
  [[L, "Nepali", NE, 0], [4.4, "English", EN, 1]].forEach(([px, lab, col, side]) => {
    const py = 2.1, pw = 3.0, ph = 4.1;
    card(s, px, py, pw, ph, lab + " space");
    T(s, lab, { x: px + 0.25, y: py + 0.15, w: 2, h: 0.35, fontSize: 16, ...HEAD, color: col });
    pts.forEach((p) => {
      const dx = px + 0.2 + (side ? p[4] : p[2]) * (pw - 0.3), dy = py + 0.65 + (side ? p[5] : p[3]) * (ph - 1.0);
      s.addShape(pres.shapes.OVAL, { x: dx, y: dy, w: 0.14, h: 0.14, fill: { color: col }, line: { type: "none" }, objectName: "point" });
      T(s, p[side], { x: dx + 0.2, y: dy - 0.1, w: 0.95, h: 0.32, fontSize: 15, valign: "middle" });
    });
  });
  mapArrow(s, 3.75, 4.15, 0.5, "W");
  T(s, "One map should translate words it has never seen.", { x: 8.1, y: 2.1, w: 4.6, h: 1.5, fontSize: 26, ...HEAD, valign: "top" });
  [["Q1", "How accurate is it?"], ["Q2", "What limits it?"]].forEach(([q, t], i) => {
    numCircle(s, q, 8.1, 3.85 + i * 0.75, 0.55, EN, 14);
    T(s, t, { x: 8.85, y: 3.85 + i * 0.75, w: 3.8, h: 0.55, fontSize: 18, valign: "middle" });
  });
  T(s, "10–30%", { x: 8.1, y: 5.4, w: 2.4, h: 0.8, fontSize: 36, ...HEAD, color: NE, valign: "middle" });
  T(s, "my guess for first answer right", { x: 10.55, y: 5.4, w: 2.2, h: 0.8, fontSize: 16, color: C.accent6, valign: "middle" });
  foot(s, "Schematic positions");

  // 6 Algorithm
  s = addSlide("Content", "Algorithm", "Learn the map once, then look up neighbours");
  [["TRAIN", NE, [["Rotate", "Procrustes"], ["Refine × 3", "Add mutual neighbours"], ["Stretch", "Least squares"]]],
    ["TRANSLATE", EN, [["Search", "CSLS neighbours"], ["Re-rank", "Reorder the top 20"], ["Answer", "Five words + confidence"]]]].forEach(([tag, col, items], r) => {
    const y = 2.1 + r * 2.25;
    T(s, tag, { x: L, y, w: 1.8, h: 1.9, fontSize: 16, bold: true, fontFace: "+mj-lt", color: col, valign: "middle", charSpacing: 1 });
    items.forEach(([h, b], i) => {
      const x = 2.6 + i * 3.48;
      card(s, x, y, 3.13, 1.9, "step " + (r * 3 + i + 1));
      numCircle(s, r * 3 + i + 1, x + 0.3, y + 0.35, 0.55, col);
      T(s, h, { x: x + 1.05, y: y + 0.35, w: 2, h: 0.55, fontSize: 20, ...HEAD, valign: "middle" });
      T(s, b, { x: x + 0.3, y: y + 1.15, w: 2.7, h: 0.4, fontSize: 16, color: C.accent6 });
      if (i < 2) rightArrow(s, x + 3.18, y + 0.83);
    });
  });

  // 7 Scaling: real steps (unit length, subtract each language's mean, unit length) applied to made-up 2-D angles
  s = addSlide("Content", "Scaling the vectors", "Put both languages on the same scale");
  const SW = [["पानी", 43.9, 20, NE], ["आमा", 35.2, 75, NE], ["घर", 41.6, 150, NE],
    ["water", 2.6, 45, EN], ["mother", 2.6, 110, EN], ["house", 2.3, 175, EN]]; // raw lengths: scripts/diagram_numbers.py
  const uv = (deg) => [Math.cos(deg * Math.PI / 180), Math.sin(deg * Math.PI / 180)];
  const centred = SW.map(([, , deg, col]) => {
    const same = SW.filter((w) => w[3] === col).map((w) => uv(w[2]));
    const m = [0, 1].map((k) => same.reduce((a, v) => a + v[k], 0) / same.length);
    const d = uv(deg).map((v, k) => v - m[k]), n = Math.hypot(d[0], d[1]);
    return d.map((v) => v / n);
  });
  const SR = 1.2, SCY = 4.1;
  [["Raw", "Very different lengths"], ["Unit length", "Only direction counts"], ["Centred", "Spread around the middle"]].forEach(([h, cap], i) => {
    const px = L + i * 4.165, cx = px + 1.9;
    card(s, px, 2.0, 3.8, 4.4, "panel " + (i + 1));
    numCircle(s, i + 1, px + 0.2, 2.15, 0.4, C.accent2, 14);
    T(s, h, { x: px + 0.72, y: 2.15, w: 2.5, h: 0.4, fontSize: 17, ...HEAD, valign: "middle" });
    if (i) s.addShape(pres.shapes.OVAL, { x: cx - SR, y: SCY - SR, w: 2 * SR, h: 2 * SR, fill: { color: C.background2 }, line: { color: C.accent3, width: 1.25 }, objectName: "unit circle" });
    SW.forEach(([w, len, deg, col], j) => {
      const r = i === 0 ? SR * 1.1 * len / 43.9 : SR, d = i === 2 ? centred[j] : uv(deg);
      arrow(s, cx, SCY, cx + r * d[0], SCY - r * d[1], col, len < 5 && i === 0);
      if (i === 0 && col === EN) return;
      const lx = cx + (r + 0.08) * d[0], ly = SCY - (r + 0.2) * d[1], al = d[0] > 0.4 ? "left" : d[0] < -0.4 ? "right" : "center";
      T(s, w, { x: al === "left" ? lx : al === "right" ? lx - 0.8 : lx - 0.4, y: ly - 0.15, w: 0.8, h: 0.3, fontSize: 14, bold: true, color: col, align: al, valign: "middle" });
    });
    if (i === 0) T(s, "water, mother, house", { x: cx - 1.5, y: SCY + 0.12, w: 3, h: 0.3, fontSize: 14, bold: true, color: EN, align: "center" });
    T(s, cap, { x: px, y: 5.75, w: 3.8, h: 0.45, fontSize: 16, color: C.accent6, align: "center", valign: "middle" });
    if (i < 2) rightArrow(s, px + 3.86, SCY - 0.13);
  });
  foot(s, "Schematic angles; raw lengths to scale");

  // 8 Rotation
  s = addSlide("Content", "Rotating the space", "Turn Nepali until the words line up");
  const turned = (w) => rot(unstretched(w), 100);
  const leftOf = (p) => (p[0] > 0.5 ? "l" : "r");
  const both = (a, b) => [{ text: a, options: { color: NE } }, { text: " + " }, { text: b, options: { color: EN } }];
  const pA = spacePanel(s, { cx: 2.6, cy: 4.4, rx: 1.95, ry: 1.95, label: "Nepali", color: NE });
  DIAG_WORDS.forEach((w) => plotWord(s, pA, turned(w), w.ne, NE, leftOf(turned(w))));
  mapArrow(s, 4.7, 4.4, 0.8, "W");
  const pB = spacePanel(s, { cx: 7.6, cy: 4.4, rx: 1.95, ry: 1.95, label: both("Nepali", "English"), color: C.text2 });
  DIAG_WORDS.forEach((w) => {
    const out = w.x < 0 ? -1 : 1; // English on the outer side of the pair
    plotWord(s, pB, unstretched(w), w.ne, NE, out < 0 ? "r" : "l");
    plotWord(s, pB, [w.x + 0.04 * out, w.y], w.en, EN, out < 0 ? "l" : "r");
  });
  card(s, 9.95, 2.9, 2.78, 2.9, "example");
  T(s, both("विद्यालय", "school"), { x: 9.95, y: 3.15, w: 2.78, h: 0.4, fontSize: 18, bold: true, align: "center", color: C.accent6 });
  T(s, "−0.01", { x: 9.95, y: 3.65, w: 2.78, h: 0.55, fontSize: 24, fontFace: "+mj-lt", color: C.accent6, align: "center", valign: "middle" });
  T(s, "↓", { x: 9.95, y: 4.15, w: 2.78, h: 0.35, fontSize: 18, color: C.accent6, align: "center", valign: "middle" });
  T(s, "0.62", { x: 9.95, y: 4.5, w: 2.78, h: 0.65, fontSize: 34, ...HEAD, align: "center", valign: "middle" });
  T(s, "similarity", { x: 9.95, y: 5.2, w: 2.78, h: 0.35, fontSize: 15, color: C.accent6, align: "center" });
  foot(s, "Schematic positions; measured similarity. Diagram after Ruder (2019), Agirre & Artetxe [7]");

  // 9 Stretch
  s = addSlide("Content", "Stretching the space", "Least squares also stretches and shrinks");
  const pC = spacePanel(s, { cx: 2.2, cy: 3.95, rx: 1.5, ry: 1.5, label: "Nepali", color: NE });
  DIAG_WORDS.forEach((w) => plotWord(s, pC, turned(w), w.ne, NE, leftOf(turned(w))));
  mapArrow(s, 3.85, 3.95, 0.75, "W_{f}");
  spacePanel(s, { cx: 6.6, cy: 3.95, rx: 1.45 * SX, ry: 1.45 * SY, label: "Turned and stretched", color: NE });
  const pD0 = { cx: 6.6, cy: 3.95, rx: 1.45, ry: 1.45 };
  DIAG_WORDS.forEach((w) => plotWord(s, pD0, stretch(unstretched(w), SX, SY), w.ne, NE, w.x < 0 ? "r" : "l"));
  mapArrow(s, 8.6, 3.95, 0.75, "rescale", 14);
  const pE = spacePanel(s, { cx: 11.1, cy: 3.95, rx: 1.6, ry: 1.6, label: both("Nepali", "English"), color: C.text2 }, true);
  DIAG_WORDS.forEach((w) => {
    const out = w.x < 0 ? -1 : 1, q = { ...pE, rx: 1.5 };
    plotWord(s, q, stretch(unstretched(w), SX, SY), w.ne, NE, out < 0 ? "r" : "l");
    plotWord(s, q, [w.x + 0.05 * out, w.y], w.en, EN, out < 0 ? "l" : "r");
  });
  [["Fitted from scratch", ""], ["Most directions shrink", ""], ["विद्यालय + school: ", "0.62 → 0.72"]].forEach(([a, b], i) =>
    T(s, [{ text: a }, ...(b ? [{ text: b, options: { bold: true, color: C.text2 } }] : [])],
      { x: [0.3, 4.6, 9.1][i], y: 5.75, w: [3.8, 4, 4][i], h: 0.4, fontSize: 17, color: C.accent6, align: "center", valign: "middle" }));
  foot(s, "Schematic positions; measured similarity");

  // 10 Math
  s = addSlide("Content", "The math", "Closed-form solutions and one simple score");
  [["Rotate", "W = UV^{T}    from    X^{T}Y = UΣV^{T}", "Keeps all distances"],
    ["Stretch", "W_{f} = (X^{T}X + λI)^{−1} X^{T}Y", "Ridge, one map per direction"],
    ["Search", "2 cos(W_{f}x, y) − r_{T}(W_{f}x) − r_{S}(y)", "Demotes “hub” words"]].forEach(([lab, f, ex], i) => {
    const y = 2.1 + i * 1.45;
    card(s, L, y, W, 1.2, "formula " + (i + 1));
    T(s, lab, { x: L + 0.35, y, w: 1.6, h: 1.2, fontSize: 18, ...HEAD, color: NE, valign: "middle" });
    T(s, rich(f), { x: 2.7, y, w: 6.2, h: 1.2, fontSize: 24, fontFace: "+mj-lt", color: C.text2, valign: "middle" });
    T(s, ex, { x: 9.2, y, w: 3.3, h: 1.2, fontSize: 16, color: C.accent6, valign: "middle" });
  });

  // 11 Cost
  s = addSlide("Content", "Running time", "Refinement dominates training");
  [["LuSigma", "O(nd^{2} + d^{3})", "Fit the map", "under 1 second", EN], ["LuSearch", "O(m^{2}d)", "Each refinement", "most of 85 seconds", NE], ["LuTimer", "O(Vd)", "Translate a word", "milliseconds", EN]].forEach(([ic, b, lab, t, col], i) => {
    const x = L + i * (3.9 + 0.215);
    card(s, x, 2.1, 3.9, 4.1, "cost " + (i + 1));
    iconCircle(s, ic, x + 1.55, 2.45, 0.8, col);
    T(s, rich(b), { x, y: 3.5, w: 3.9, h: 0.8, fontSize: 32, ...HEAD, align: "center", valign: "middle" });
    T(s, lab, { x, y: 4.45, w: 3.9, h: 0.45, fontSize: 19, bold: true, align: "center" });
    T(s, t, { x, y: 5.0, w: 3.9, h: 0.4, fontSize: 17, color: C.accent6, align: "center" });
  });
  foot(s, "n = pairs,  d = 300 dimensions,  m = 15,000 frequent words,  V = 200,000 candidates");

  // 12 Code
  s = addSlide("Content", "Code", "Python, NumPy and SciPy");
  [["core/", "Model and search"], ["train.py", "Fits the maps"], ["evaluate.py", "Scores unseen words"], ["translate.py", "Translates a word"], ["web/", "Browser demo"]].forEach(([f, d], i) => {
    const y = 2.1 + i * 0.84;
    T(s, f, { x: L, y, w: 4, h: 0.38, fontSize: 18, ...HEAD });
    T(s, d, { x: L, y: y + 0.36, w: 4, h: 0.35, fontSize: 16, color: C.accent6 });
  });
  box(s, 5.0, 2.1, 7.73, 4.1, C.text2, "code panel");
  const code = [["W = procrustes(pairs)", "rotate", 0], ["for _ in range(3):", "refine", 0], ["pairs += mutual_neighbours(W)", "", 1], ["W = procrustes(pairs)", "", 1],
    ["Wf = solve(XᵀX + λI, XᵀY)", "stretch", 0], ["Wb = solve(YᵀY + λI, YᵀX)", "", 0]];
  code.forEach(([c, cm, ind], i) => {
    const y = 2.4 + i * 0.58;
    T(s, c, { x: 5.4 + ind * 0.55, y, w: 5.4, h: 0.5, fontSize: 20, fontFace: "+mj-lt", color: C.background2, valign: "middle" });
    if (cm) T(s, cm, { x: 10.6, y, w: 1.8, h: 0.5, fontSize: 16, italic: true, color: C.accent4, align: "right", valign: "middle" });
  });
  foot(s, "Simplified from core/nn_core.py");

  // 13 Results
  s = addSlide("Content", "Results", "The right word is in the top five for 77% and 80%");
  const cats = ["Rotation", "Least squares", "+ Re-ranker", "As shown*"];
  const chartOpts = (title) => ({
    barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [NE, EN],
    showTitle: true, title, titleFontSize: 17, titleColor: C.text2, titleFontFace: "+mj-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0", dataLabelFontSize: 14, dataLabelColor: C.text1, dataLabelFontFace: "+mn-lt",
    valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 100, valGridLine: { style: "none" },
    catAxisLabelFontSize: 14, catAxisLabelColor: C.accent6, catAxisLabelFontFace: "+mn-lt", catGridLine: { style: "none" },
    catAxisLineShow: true, catAxisLineColor: H.accent3,
    showLegend: true, legendPos: "b", legendFontSize: 14, legendFontFace: "+mn-lt", legendColor: C.accent6,
  });
  [["First answer right (%)", [40.2, 41.8, 52.5, 56.4], [55.8, 56.2, 58.9, 59.3]], ["In the top five (%)", [65.4, 68.4, 75.7, 76.8], [73.3, 74.9, 79.3, 79.6]]].forEach(([t, a, b], i) => {
    const x = L + i * 6.19;
    card(s, x, 2.0, 5.94, 4.45, "chart card");
    s.addChart(pres.charts.BAR, [{ name: "Nepali → English", labels: cats, values: a }, { name: "English → Nepali", labels: cats, values: b }],
      Object.assign({ x: x + 0.1, y: 2.1, w: 5.74, h: 4.25, objectName: "chart " + t, altText: t + " by model, both directions" }, chartOpts(t)));
  });
  foot(s, "752 unseen pairs, ±3–4 points     *word forms merged");

  // 14 Design choices
  s = addSlide("Content", "What made the difference", "The steps around the map, and the data");
  const eff = [["Re-ranker", 9.5, H.accent1], ["Refinement", 4.2, H.accent1], ["4× more pairs", 2.8, H.accent3], ["Least squares", 1.5, H.accent3],
    ["Neural network", 1.4, H.accent3], ["fastText vectors", -9.1, H.dk2]].reverse();
  card(s, L, 2.0, 8.3, 4.45, "chart card");
  s.addChart(pres.charts.BAR, [{ name: "Change", labels: eff.map((e) => e[0]), values: eff.map((e) => e[1]) }], {
    x: L + 0.1, y: 2.1, w: 8.1, h: 4.25, objectName: "design choice chart", altText: "Change in first-answer accuracy for each design choice, Nepali to English",
    barDir: "bar", barGapWidthPct: 45, chartColors: eff.map((e) => e[2]), invertedColors: [H.dk2], showTitle: false,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.0;−0.0", dataLabelFontSize: 14, dataLabelColor: C.text1, dataLabelFontFace: "+mn-lt",
    valAxisHidden: true, valAxisMinVal: -12, valAxisMaxVal: 12, valGridLine: { style: "none" },
    catAxisLabelPos: "low", catAxisLabelFontSize: 15, catAxisLabelColor: C.text1, catAxisLabelFontFace: "+mn-lt", catGridLine: { style: "none" },
    catAxisLineShow: true, catAxisLineColor: H.accent3, showLegend: false,
  });
  [[NE, "Around the map", "Big gains"], [C.accent3, "The map, more pairs", "Small gains"], [C.text2, "Other vectors", "Big loss"]].forEach(([col, h, b], i) => {
    const y = 2.45 + i * 1.3;
    s.addShape(pres.shapes.OVAL, { x: 9.3, y: y + 0.1, w: 0.24, h: 0.24, fill: { color: col }, line: { type: "none" }, objectName: "key" });
    T(s, h, { x: 9.75, y, w: 3, h: 0.42, fontSize: 18, ...HEAD, valign: "middle" });
    T(s, b, { x: 9.75, y: y + 0.42, w: 3, h: 0.35, fontSize: 16, color: C.accent6 });
  });
  foot(s, "Points of first-answer accuracy, Nepali → English; not measured on the test split");

  // 15 Examples
  s = addSlide("Content", "Examples", "Usually right; otherwise close");
  const hdr = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 }, fontSize: 16, fontFace: "+mj-lt", valign: "middle" } });
  const rowsT = [[hdr("Input"), hdr("Top three answers"), hdr("Confidence")]];
  [["पानी", "water", NE, EN, "**water**, rainwater, seawater", "high"], ["खोप", "vaccine", NE, EN, "**vaccine**, immunization, inoculation", "medium"],
    ["पश्चिम", "west", NE, EN, "south, east, **west**", "medium"], ["river", "", EN, NE, "**नदी**, खोला, कालीगण्डकी", "high"], ["mother", "", EN, NE, "**आमा**, छोरी, श्रीमान", "high"]].forEach(([q, g, qc, ac, a, conf]) => {
    const o = { fontSize: 18, valign: "middle", color: C.accent6, fill: { color: C.background1 } };
    rowsT.push([{ text: [{ text: q, options: { bold: true, color: qc } }, ...(g ? [{ text: "   " + g, options: { color: C.accent6, fontSize: 15 } }] : [])], options: o },
      { text: rich(a, { color: C.accent6 }, { color: ac }), options: o }, { text: conf, options: o }]);
  });
  s.addTable(rowsT, { x: L, y: 2.1, w: W, colW: [3.4, 6.53, 2.2], rowH: 0.68, margin: [0.06, 0.2, 0.06, 0.2], border: { type: "solid", pt: 1, color: H.line }, objectName: "example table" });
  foot(s, "Coloured: the dictionary translation");

  // 16 Errors
  s = addSlide("Content", "What the errors show", "Most misses are near misses");
  [[[{ text: "पश्चिम → south" }], "Related words get mixed up", NE], [[{ text: "65%" }], "Best case for a rotation", EN],
    [[{ text: "62% → 38%" }], "Common words vs rare words", NE], [[{ text: "36 of 100" }], "Misses were good synonyms", EN]].forEach(([b, t, col], i) => {
    const x = L + (i % 2) * 6.19, y = 2.1 + Math.floor(i / 2) * 2.2;
    card(s, x, y, 5.94, 1.95, "error card " + (i + 1));
    T(s, b, { x, y: y + 0.3, w: 5.94, h: 0.75, fontSize: 32, ...HEAD, color: col, align: "center", valign: "middle" });
    T(s, t, { x, y: y + 1.15, w: 5.94, h: 0.4, fontSize: 18, color: C.accent6, align: "center" });
  });
  foot(s, "Percentages: first answer right");

  // 17 Limits
  s = addSlide("Content", "Limits", "What it can't do, and how to read the numbers");
  [["LuTriangleAlert", "The system", NE, ["Single words only", "No vector, no translation", "Verbs: infinitives only"]],
    ["LuScale", "The numbers", EN, ["Dictionary needs a second check", "Test set scored more than once", "Synonyms count as errors"]]].forEach(([ic, h, col, items], i) => {
    const x = L + i * 6.19;
    card(s, x, 2.1, 5.94, 4.1, h);
    iconCircle(s, ic, x + 0.45, 2.5, 0.8, col);
    T(s, h, { x: x + 1.5, y: 2.5, w: 4, h: 0.8, fontSize: 22, ...HEAD, valign: "middle" });
    T(s, items.map((t, j) => ({ text: t, options: { bullet: { indent: 18 }, breakLine: j < 2 } })), { x: x + 0.5, y: 3.65, w: 5, h: 2.3, fontSize: 20, paraSpaceAfter: 14 });
  });

  // 18 Conclusions
  s = addSlide("Content Dark", "Conclusions", "The idea works; the data sets the limit");
  [["77% · 80%", "in the top five"], ["56% · 59%", "first answer right"], ["10–30%", "my guess for first answer right"]].forEach(([n, t], i) => {
    const y = 2.2 + i * 1.5;
    T(s, n, { x: L, y, w: 4.2, h: 0.7, fontSize: 38, ...HEAD, color: i === 2 ? C.accent3 : C.background1, valign: "middle" });
    T(s, t, { x: L, y: y + 0.7, w: 4.2, h: 0.4, fontSize: 16, color: C.background2 });
  });
  ["One map translates unseen words", "Refining and re-ranking help most", "The vectors matter more than the map"].forEach((t, i) => {
    const y = 2.3 + i * 1.5;
    numCircle(s, i + 1, 5.2, y, 0.6, C.accent1, 18);
    T(s, t, { x: 6.1, y, w: 6.6, h: 0.6, fontSize: 22, bold: true, color: C.background1, valign: "middle" });
  });
  T(s, "Nepali → English · English → Nepali", { x: L, y: 6.55, w: 6, h: 0.3, fontSize: 12, color: C.background2 });

  // 19 Live demo: inputs only, expected answers are in the notes
  s = addSlide("Content", "Try it live", "Guess first, then let the model answer");
  [["हिमाल", "सपना", "विद्यालयमा"], ["friend", "tiger", "mountain"]].forEach((ws, r) => ws.forEach((w, i) => {
    const x = L + i * 4.165, y = 2.1 + r * 1.75;
    bubble(s, x, y, 3.8, 1.15, r ? EN : NE, "try " + w, !!r);
    T(s, w, { x, y, w: 3.8, h: 1.15, fontSize: 32, bold: true, color: C.background1, align: "center", valign: "middle" });
  }));
  card(s, L, 5.65, W, 0.8, "demo link");
  T(s, [{ text: "Your word?   ", options: { bold: true, color: C.text2 } }, { text: "127.0.0.1:8000", options: { hyperlink: { url: "http://127.0.0.1:8000" } } }],
    { x: L, y: 5.65, w: W, h: 0.8, fontSize: 20, align: "center", valign: "middle" });

  // 20 References
  s = addSlide("Content", "References", null);
  [["Data set", "Lamsal, 300-Dimensional Word Embeddings for Nepali Language, IEEE DataPort"],
    ["Linear map", "Mikolov et al., Exploiting Similarities among Languages for Machine Translation, 2013"],
    ["Procrustes", "Schönemann, A Generalized Solution of the Orthogonal Procrustes Problem, 1966"],
    ["Orthogonal map", "Xing et al., Normalized Word Embedding and Orthogonal Transform, NAACL 2015"],
    ["CSLS", "Conneau et al., Word Translation Without Parallel Data, ICLR 2018"],
    ["fastText", "Grave et al., Learning Word Vectors for 157 Languages, LREC 2018"],
    ["Diagrams", "Ruder, Unsupervised Cross-lingual Representation Learning, ruder.io, 2019"]].forEach(([t, r], i) => {
    const y = 1.85 + i * 0.68;
    numCircle(s, i + 1, L, y, 0.42, C.accent2, 13);
    T(s, t, { x: L + 0.65, y, w: 1.8, h: 0.42, fontSize: 15, bold: true, color: NE, valign: "middle" });
    T(s, r, { x: L + 2.5, y, w: W - 2.5, h: 0.42, fontSize: 15, valign: "middle" });
  });

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
}
build().catch((e) => { console.error(e); process.exit(1); });
