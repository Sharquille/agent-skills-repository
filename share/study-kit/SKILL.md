---
name: study-kit
description: >-
  Builds an expanding chapter study kit for any course from the learner's own
  sources: local OCR from the original PDF, PowerPoint, or screenshots, a
  source ledger, Mermaid concept and sort maps, Core notes, a Markdown
  Practice.md self-test bank, and one printable notebook PDF per section
  (GoodNotes, Notability, or any PDF app) plus a course-map notebook. On first
  use it asks where the learner keeps study work and creates any folders that
  do not exist yet. Use when the learner sends a chapter or section PDF,
  lecture slides, quiz notes, or notebook screenshots, asks to expand a
  course's overall map, or wants kit notebooks rebuilt or restyled. Do not use
  to write graded homework, essays, or discussion posts.
license: MIT
---

# Study kit

Workflow version: **1.2.0** (shareable edition, from chapter-study-kit 3.1.0).

Turn one **section** of a course into a kit: maps + Core notes, a `Practice.md`
for self-test, and one notebook PDF that holds the maps and Core. Grow the
overall course map only with concepts supported by supplied sources. The kit
folder stays light: no textbook PDFs, no screenshot dumps, no copied slide
decks.

`SKILL_DIR` is the folder that holds this `SKILL.md`. Resolve it once per
session (it is wherever the learner installed the skill, for example
`~/.config/opencode/skills/study-kit` or `~/.claude/skills/study-kit`) and run
scripts from `$SKILL_DIR/scripts/`; never fetch them from the network.

## Requirements

- macOS with Swift (Vision OCR) and Google Chrome at the default path.
- `python3` 3.10+ with the `markdown` package for the notebook builder
  (`brew install python` then `python3 -m pip install markdown`). Check with
  `python3 -c "import markdown"`; a Homebrew upgrade to a new Python version
  leaves the package behind, so run the install again after one. The
  validator, scaffolder, setup, and PPTX extractor are stdlib only and also
  run on 3.9.
- Network only for a notebook build: Chrome loads a pinned, integrity-checked
  Mermaid, and KaTeX when Core has math, from jsDelivr. Notes, maps, and
  sources never leave the computer.

Not on macOS: OCR and the notebook build will not run. Read PDFs that already
contain text directly, say which steps were skipped, and stop before step 7.

## Non-negotiables

- Never write graded posts, essays, or homework for submission; teach the
  method on a different example. Do not copy other students' work.
- Never guess a folder. Paths come from the saved settings (step 0) or from
  the learner.
- Create a missing folder only after the learner agrees to the exact path.
  Never delete, move, or overwrite the learner's existing files to make room.
- Read PDFs, PowerPoints, and screenshots **in place** (Downloads, Desktop,
  chat). Never copy them into the kit, which holds only maps, notes, ledger,
  extracted text, and the kit contract files.
- A map node, Core heading, or trap needs ledger evidence from this section's
  sources. Never seed from a syllabus preview or prior knowledge.
- Quiz why and Retrieval prose stay on disk; the notebook prints maps and Core
  only. `Practice.md` stays in the learner's Markdown app.
- One course per Chapter-Kits folder and per notebook.
- Notebook pages carry no student IDs, emails, credentials, or personal
  filenames.
- Kits with `"sources_only": true` in `hub.json` (the default) use no web
  research and no CURRENT EXAM callouts. Other kits may research relevance on
  the web, pinned to the exam version studied
  ([references/relevance-research.md](references/relevance-research.md)).
- Coverage is what the sources supplied; understanding is what the learner has
  shown. Never infer mastery from a finished kit or invent attempts, scores,
  or dates.

## Workflow

```text
- [ ] 0. Settings: study folder known, course kit exists (ask, then create)
- [ ] 1. Check batch state, register original sources, and wait if collecting
- [ ] 2. Extract locally by format; verify every page/image/slide
- [ ] 3. Write ledger.md (earned / not earned / relevance tiers)
- [ ] 4. Chapter maps
- [ ] 5. Expand overall map (backup first)
- [ ] 6. Editorial review + Practice outcome plan + Core notes + figures + second review
- [ ] 7. validate_kit.py --kit, then the notebook PDF
- [ ] 8. Chapter README + filing
```

### 0. Settings and folders

```sh
python3 "$SKILL_DIR/scripts/setup_kit.py" show
```

**Not set up yet:** ask the learner, in one message:

1. Which folder should hold their study work? (Suggest `~/Documents/Study`;
   use their answer, not the suggestion, when they give one.)
2. What should the top folder in their notebook app be called (their school
   name, for example), and which term is this (for example `2027 Spring`)?
   Both are optional labels for filing.
3. Is this for graded school courses (sources only, the default) or self-study
   and certifications (web research allowed)?

Run `init` without `--create` first. It prints which folders do not exist yet;
show that list to the learner, and only after they agree rerun with
`--create`:

```sh
python3 "$SKILL_DIR/scripts/setup_kit.py" init --study-root "<folder>" --school "<name>" --term "<term>"
python3 "$SKILL_DIR/scripts/setup_kit.py" init --study-root "<folder>" --school "<name>" --term "<term>" --create
```

Add `--allow-web` instead of the default when the learner chose self-study.
The settings live in `~/.config/study-kit/config.json`; to move the study
folder later, rerun `init` with the new path.

**New course:** ask for a short course code (the folder name, for example
`BIO-101`), a title, and pick the profile from
[references/course-profiles.md](references/course-profiles.md) (`quantitative`,
`technical`, `security`, or `general`); confirm the profile with the learner.
Then plan, confirm the missing paths, and create:

```sh
python3 "$SKILL_DIR/scripts/setup_kit.py" course --code BIO-101 --title "Biology" --profile technical
python3 "$SKILL_DIR/scripts/setup_kit.py" course --code BIO-101 --title "Biology" --profile technical --create
KIT=$(python3 "$SKILL_DIR/scripts/setup_kit.py" where --code BIO-101)
```

That writes `hub.json`, `README.md`, `SOURCES.md`, and an empty
`overall-flow.mmd` (plus `.prev`) and never overwrites an existing file. An
existing kit just needs `where`.

### 1. Register sources and batch state

Section folder: `Chapter-NN/<section>/` (example: `Chapter-01/1.1/`). Scaffold
a new section in the collecting state:

```sh
python3 "$SKILL_DIR/scripts/new_section.py" --kit "$KIT" --section 3.2 --week 3 --title "Measures of Variation"
```

It writes `state.json`, the `ledger.md` source table, and the
`practice-plan.md` header only, and refuses an existing folder. Ask the
learner which week of their course the section belongs to; never derive it
from the chapter number. The notebook files under that week.

A `security` kit also keeps `objectives.md`, the exam objective items mapped
to sections, and `acronyms.md`, the official acronym list with the sections
that use each.

Record each original path in the ledger source table and any matching slides
in `SOURCES.md`. Register course files the learner already has on disk for the
same topic too; a Downloads drop is not the only source. Use current course
slides for course emphasis and textbook captures for supplied explanations
and examples. Check actual section coverage and edition. Record conflicts and
gaps instead of silently resolving them.

Batch state follows
[references/source-and-batch-contract.md](references/source-and-batch-contract.md).
"More coming" or "wait" means collecting: record receipt and gaps, but do not
replace notes, maps, or published notebooks. On "go" mark ready for this
batch; mark coverage partial if material is still missing. Never infer full
chapter coverage from permission to process a batch. The notebook builder
refuses a collecting section.

### 2. Extract locally

The contract's extraction routes cover PDF, PPTX, legacy PPT, and screenshots.
The bundled OCR uses macOS Vision and accepts **PDF only**. Run once per
registered PDF, writing to a temporary text file before promotion:

```sh
if swift "$SKILL_DIR/scripts/ocr_pdf.swift" "$ORIGINAL_PDF" 3 > "$SECTION/ocr-$SOURCE_ID.pending.txt"; then
  mv "$SECTION/ocr-$SOURCE_ID.pending.txt" "$SECTION/ocr-$SOURCE_ID.txt"
else
  echo "Extraction failed; retain the previous verified text and inspect the source."
fi
```

For a `.pptx`, run `python3 "$SKILL_DIR/scripts/extract_pptx.py" "$ORIGINAL_PPTX"`
through the same pending-then-promote pattern. It omits chart labels, image
text, and speaker notes; inspect those slides before maps or notes.
`SOURCE_ID` is a stable unique ID from the ledger. An extractor error means
stop dependent authoring. A successful exit still needs visual checks of
formulas, signs, units, tables, figures, and official answers. Never
reconstruct illegible source content from prior knowledge. Tell the learner
what was extracted and which pages, if any, remain unresolved.

### 3. Ledger

Write `$SECTION/ledger.md` before any map or notes:

- **Earned:** definitions, worked examples, official quiz answers,
  source-taught traps, and lecture-objective items the sources actually teach.
  Each claim references a source ID, page/image/slide, and a short supporting
  excerpt or observation.
- **Uncertain:** unreadable material, contradictory sources, unavailable
  originals, and checklist objectives with no body in the sources. Do not
  invent the missing procedure from general knowledge.
- **Not earned:** later sections, syllabus previews, anything the source only
  names for later.
- **Relevance:** tag each earned item Tier 1 (tested: an objective line, an
  official quiz answer, or a source-taught trap; name the match), Tier 2
  (supporting: a Tier 1 explanation needs it), or Tier 3 (context). Tier 3
  items go in a **Context** list and stay out of Core. Rules:
  [references/notes-contract.md](references/notes-contract.md#relevance-first).

Relevance research ranks Tier 1 items and marks the heaviest **HIGH YIELD**.
When the kit is not sources-only and sets `"relevance_research": "web"` and
`"exam"` in `hub.json`, check the current objectives for the pinned exam
version when the network is available, and record them in the kit's
`relevance.md`. Read
[references/relevance-research.md](references/relevance-research.md) first.
Set `state.json` `revised` to the date whenever Core is rewritten.

Screenshots earn ledger entries and map nodes as a textbook page does. When
the lecture lists module or section objectives, that list is the coverage
spine. Do not invent traps the source does not contain.

### 4. Chapter maps

Read [references/visual-language.md](references/visual-language.md) first: it
owns the palette, one job per map, earned course-language labels, and parallel
forks. LR = left-to-right concept map. TD = top-down quiz-sort.

Name files so the notebook builder can find them: `*-concept-map.mmd`,
`*-decision-flow.mmd`, optional extra `*-flow.mmd`. At least one LR and one
TD. Add a worked-example map when the ledger has one, an extra legend flow for
each earned contrast, and `*-error-flow.mmd` when the source teaches mixups.

**Where each map lands in the section notebook:** the concept map opens page 1
under the title. Each hub of a large one (4+ hubs, 20+ edges) opens its Core
section, matched by letter (`B. LAN` → `B. Local area networks`) or by every
hub word being in the section title; an unmatched hub prints on its own page.
Legend flows follow page 1. TD sort maps come last, first with their end boxes
empty, then complete. The builder prints every map with solid hubs and white
leaves; keep the pale `classDef` lines in the `.mmd` files.

### 5. Expand overall map

Read [references/expanding-map.md](references/expanding-map.md) and follow it.
Build `overall-flow.candidate.mmd` first. Validate against the untouched live
file before backing up and replacing it. Preserve old nodes, labels, and edges.

### 6. Notes + Practice.md

Read [references/notes-contract.md](references/notes-contract.md),
[references/practice-planning.md](references/practice-planning.md), and
[references/overwhelm-scaffold.md](references/overwhelm-scaffold.md) first; they
own the detail. Order:

1. Map first. Then one canonical `*Study-Notes.md`: numbered, portable GFM
   alerts only. Start with the first section heading, never with a note about
   the kit or the ledger. Core follows the lecture's objective spine, with level-2
   source sections and level-3 idea headings. It prints Tier 1 items and what
   they depend on, and says each fact once: a visual wherever an idea has
   structure, prose only for the reason the visual cannot show, and
   definitions in margin TERMS boxes beside first use. Each heading follows
   the notes contract's explanation order. Notation-heavy sections open with a
   Symbols table; math is `$...$`. Every formula gets Read it aloud / Use it
   when / Don't use it when. Worked examples use Situation / Given / Steps /
   Answer / Check, and every number is given or produced by a visible step.
   The kit's profile adds its own rules
   ([references/course-profiles.md](references/course-profiles.md)).
2. **Figures:** follow the Figures section of
   [references/visual-language.md](references/visual-language.md). One idea
   per figure, drawn as a scene with `scripts/svg_scene.py` and
   `scripts/svg_figure.py`, saved beside the notes, embedded as
   `![idea](file.svg)`; one `> [!TIP]` **SKETCH:** or **RECALL:** margin
   prompt per level-2 group. Run `scripts/check_figures.py "$SECTION"` for
   overlapping, faint, tiny, or cut-off labels, then look at each figure.
3. **Quiz why** (disk only) explains why official answers are right. If the
   ledger has no official quiz, omit it; never synthesize one.
4. Write `$SECTION/practice-plan.md` before `Practice.md`: atomic
   source-backed decisions, `Q_min = A + H = <A> + <H> = <total>`, and a role
   for each item (**foundation**, **discriminate**, **transfer**).
5. `$SECTION/Practice.md`: folded `[!question]-` callouts with the full
   question in the title and `**Answer:**`, `**Why:**`, `**Review:**` in the
   body. New wording of earned Core ideas only; no official stems or homework.
6. Run the editorial review in the notes contract, then check the section:

   ```sh
   python3 "$SKILL_DIR/scripts/validate_kit.py" --section "$SECTION"
   ```

7. **Second review:** follow [references/review.md](references/review.md),
   check each finding against the ledger and sources, apply what holds up,
   rerun the section check, and record `verification.review` in `state.json`.
8. **Rewrites:** snapshot the section folder before rewriting an existing
   Core, stamp `revised` from the shell (`date +%F`), and run
   `scripts/audit_rewrite.py --before <snapshot> --after <section>`; it must
   pass before the second review.

### 7. Notebook PDF

```sh
python3 "$SKILL_DIR/scripts/validate_kit.py" --kit "$KIT"
python3 "$SKILL_DIR/scripts/validate_kit.py" --sources "$KIT/SOURCES.md"
python3 "$SKILL_DIR/scripts/build_section_pdf.py" --kit "$KIT" --section 3.2
```

Warnings do not block publishing; report them. Each section becomes one PDF in
its week's `Work/` folder beside the kit
(`<COURSE>/Week-NN_.../Work/<COURSE>_<section>_<Title>_GoodNotes.pdf`). When
no week folder exists, the builder creates `Week-NN_Notebooks/Work/`. When
`overall-flow.mmd` or `hub.json` is newer than it, the run also rebuilds
`<COURSE>/00-Course-Guide/<COURSE>_Course-Overview_GoodNotes.pdf`. Pass `--downloads` only when the learner asks for a
copy in Downloads.

Notebook order: title and concept map → legend maps → Core with its figures and
a ruled writing margin → each sort map empty, then complete → scratch pages
when the kit has them
([references/course-profiles.md](references/course-profiles.md#blank-pages)).
Exam numbers, short Builds on lines, and HIGH YIELD print as one small tag line
under the heading; the HIGH YIELD reason stays in the notes file.

The build stops, and leaves the previous PDF in place, when a diagram or
equation fails to draw, a figure label is cut off by its edge, or a page prints
blank. It warns when a heading, a label, or a TEST MOVE is stranded at a page
edge, or a figure label is wider than its box: fix those before release, then
look at every page.

After a build that passed, set `verification.local` and `verification.render`
to `passed` in `state.json`. Whether it reads well in the learner's notebook
app is `verification.import`: report it pending until they confirm. When they
say it reads well, set `import` to `passed` and `status` to `complete`; the
validator rejects `complete` while any check is not `passed`.

### 8. Filing

Keep `Chapter-Kits/README.md` with the study order (Map → Core Notes →
Retrieval sort maps → Practice.md). Write `Chapter-NN/README.md` (sections
present, earned vs not earned). Delete leftover `ocr-*.pending.txt` and
`overall-flow.candidate.mmd` after promotion.

```text
<study folder>/
  <COURSE>/
    Chapter-Kits/
      hub.json              # course name, profile, notebook filing labels
      README.md  SOURCES.md  overall-flow.mmd  overall-flow.prev.mmd
      Chapter-NN/README.md
      Chapter-NN/<section>/ # state.json, ledger, maps, notes, Practice.md, extracted text
    Week-NN_.../Work/<COURSE>_<section>_<Title>_GoodNotes.pdf
    00-Course-Guide/<COURSE>_Course-Overview_GoodNotes.pdf
```

Optional: an Anki deck. `hub.json` `"anki"` is `"none"` by default; set it to
`"full"` or `"light"` only when the learner keeps Anki decks under
`<COURSE>/_study/anki/`.

## Done

- New nodes exist only on the earned overall map plus that section's maps.
- The second review ran, its findings were checked and resolved, and
  `state.json` records the result (or the summary says it is pending).
- Local checks and the notebook render check passed; the in-app check is
  reported separately.
- Notes are source-grounded, editorially reviewed, and follow the lecture
  checklist. `Practice.md` is tap-to-reveal transfer, not the book quiz.
- Status is complete only per step 7. Complete does not mean mastered.
- The summary names each notebook PDF's path and suggested notebook-app
  folder (`<school> → <term> → <course> → Week NN`).

## Examples

**Learner:** "help me study chapter 1.2" + PDFs, first time
→ `setup_kit.py show` says not set up. Ask for the study folder, labels, and
sources-only choice; show the missing folders; create them on yes. Ask for
the course code, title, and week; confirm the profile; create the kit. Then
OCR in place, ledger, maps, notes, Practice.md, second review, notebook.

**Learner:** "here is 1.3" for an existing course
→ `setup_kit.py where --code <COURSE>`, scaffold 1.3, and run the workflow.

**Learner:** "move my study folder to the external drive"
→ Rerun `init` with the new path. Tell the learner to move their existing
course folders there themselves; never move them automatically.

**Learner:** "the notebook layout needs a wider margin"
→ Change the style in `build_section_pdf.py`, run the tests, then rebuild
without `--section`.
