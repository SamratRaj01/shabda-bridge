# Vector-Space Diagrams Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add three diagram slides (scale, rotate, stretch) in the style of Ruder's "Mapping visualisation" figure, using our Nepali and English words.

**Architecture:** Native, editable PowerPoint shapes drawn in `report/build_slides.js`, after the Algorithm slide. One set of 2-D points is transformed by code, so the pictures really are a rotation and a stretch. Positions are schematic; every printed number is measured.

**Tech Stack:** existing pptxgenjs builder; LibreOffice + pdftoppm for rendering.

**Spec:** user request, 2026-12-08: "show examples like this for rotation, and we are also scaling the vector space so i want a similar diagram example with it", with https://www.ruder.io/unsupervised-cross-lingual-learning/ (image `mapping_visualisation.png`: source circle, arrow W, target circle where each source word lands beside its translation).

## Global Constraints

- Redraw in our style; do not paste Ruder's image. Credit on the rotation slide: "Diagram style after S. Ruder (2019), from slides by E. Agirre & M. Artetxe".
- Nepali = crimson (`NE`), English = blue (`EN`), existing fonts and "Content" master; text at least 12 pt.
- Six word pairs per diagram, 7 at most, so it stays uncluttered (user, 2026-12-08).
- Each slide says "Schematic positions; measured numbers" and has speaker notes.
- Existing 16 slides keep their content; only page numbers shift. Deck becomes 19 slides.
- The folder is not a git repository: back up instead of committing.

## The slides

"Scaling" happens at two places in our pipeline, so each gets its own slide:

| New # | Title | Picture | Measured numbers shown |
|---|---|---|---|
| 7 | Scaling the vectors | 3 panels: raw arrows drawn to scale → unit circle, off-centre cloud → centred on the unit circle | length of पानी 43.9 vs water 2.6; after: both 1 |
| 8 | Rotating the space | Ruder-style: Nepali circle → **W** → shared circle with both languages | cosine घर–house −0.04 → 0.61 |
| 9 | Stretching the space | shared circle → **W_f** → ellipse (different stretch per direction) → back to unit circle, pairs closer | stretch factors 1.82 to 0.01; cosine घर–house 0.61 → 0.69 |

घर–house is in the test split, so the model never trained on it.

## Review Focus

- Labels collide or leave the circle: every label readable (Tasks 2–4 render check).
- Slide 9 read as "W, then stretch": W_f is fitted afresh, not W times a stretch; the caption says so (Task 4).
- "Rotation" taken literally: an orthogonal W may include a mirror flip; say so in the notes (Task 3).
- Manual PowerPoint edits lost on rebuild: compare against a backup first (Task 1).
- Devanagari broken in PowerPoint: user opens the final file once (Task 5).

---

### Task 1: Reproducible build and measured numbers

**Files:**
- Create: `scripts/diagram_numbers.py`, `results/diagram_numbers.txt`
- Backup: `report/CS680_Project2_Slides.{pptx,pdf}` to `report/backup_2026-12-08/`

- [ ] **Step 1:** Copy both deck files and `build_slides.js` to the backup folder.
- [ ] **Step 2:** In a scratch folder, `npm install pptxgenjs react react-dom react-icons sharp`. Build the unmodified script to a scratch file. Expected: 16 slides with the same text and notes as the backup. If not, stop and ask the user.
- [ ] **Step 3:** Write `scripts/diagram_numbers.py`: load `cache/` and `models/current/` and print raw lengths, cosines before / after W / after W_f for the words below, and the largest and smallest singular values of W and W_f. Use the same `normalize` and vocabulary sizes as `core/nn_core.py` (100k Nepali, 200k English). Read only; run no evaluation.
- [ ] **Step 4:** Run it, save the output. Expected: the numbers in the table above, singular values of W all 1.00.

### Task 2: Drawing helpers and "Scaling the vectors"

**Files:** Modify `report/build_slides.js` (helpers after `numCircle`; slide after Algorithm, before "7 Math")

**Interfaces (used by Tasks 3–4):**
- `DIAG_WORDS`: array of `{ne, en, x, y}`, x and y inside the unit circle, y up
- `rot([x, y], deg)`, `stretch([x, y], sx, sy)` → `[x, y]`
- `spacePanel(slide, {cx, cy, rx, ry, label, color})`: outlined ellipse and heading, in inches
- `plotWord(slide, panel, [x, y], text, color, side)`: 0.14 in dot and 14 pt label; `side` is "l" or "r"

`DIAG_WORDS` values: नदी/river (−.15, −.75), पानी/water (.2, −.5), घर/house (.6, .25), विद्यालय/school (.25, .7), आमा/mother (−.6, .15), छोरी/daughter (−.7, −.2). Nudge by up to 0.1 only to separate labels.

- [ ] **Step 1:** Add the helpers.
- [ ] **Step 2:** Add slide 7, kicker "Both languages are put on the same scale before they are compared". Panel captions: "1 · Raw: Nepali vectors are much longer" / "2 · Unit length: only direction matters" / "3 · Mean-centred, then unit length again". Panel 1 arrows use the measured lengths of पानी, घर, water and house.
- [ ] **Step 3:** Build, render, view slide 7. Expected: no overlaps; Nepali arrows clearly longer.

### Task 3: "Rotating the space"

- [ ] **Step 1:** Add slide 8, kicker "One rotation W moves every Nepali word next to its English translation". Left circle: Nepali words at `rot(p, 130)`. Right circle: Nepali words at `p`, English words at `p` plus a 0.09 offset. Arrow labelled W between them.
- [ ] **Step 2:** Add captions: "Distances between Nepali words do not change", the cosine callout ("घर–house, a word pair never used in training"), the credit and the notes.
- [ ] **Step 3:** Build, render, view. Expected: the left pattern is recognisably the right one turned; each pair adjacent.

### Task 4: "Stretching the space"

- [ ] **Step 1:** Add slide 9, kicker "Least squares may also stretch or shrink each direction, which a rotation cannot". Panels: the shared circle from Task 3; an ellipse with Nepali words at `stretch(p, 1.25, 0.6)`; a unit circle with pairs 0.05 apart.
- [ ] **Step 2:** Add captions: "W_f is fitted afresh on the dictionary and the pairs W found", "Mapped vectors are rescaled to length 1", the stretch factors and the cosine callout.
- [ ] **Step 3:** Build, render, view. Expected: ellipse visibly not a circle; pairs closer than on slide 8.

### Task 5: Final deck

- [ ] **Step 1:** Add Ruder (2019) to References as item 7, tightening row spacing to fit.
- [ ] **Step 2:** Build the final `.pptx` and PDF into `report/`. Check: 19 slides, notes on every new slide, all pages viewed, old slides unchanged apart from numbers and References.
- [ ] **Step 3:** Record as R28 in `PROGRESS.md`. Ask the user to open the deck in PowerPoint once to check the Nepali text.
