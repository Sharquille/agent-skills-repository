#!/usr/bin/env python3
"""Read-only checks for source links, overall-map preservation, and kit filing."""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

HUB_KEYS = ("title", "prefix", "goodnotes_root", "goodnotes_term", "goodnotes_course")
PREFIX_BY_COURSE = {
    "MA-235": "Statistics",
    "EN-221": "English",
    "IT-100": "IT",
    "LA-122": "Communication",
    "ComptiaSec+": "SecurityPlus",
}
# How a course is tested decides what its notes must carry (references/course-profiles.md).
PROFILES = {"quantitative", "technical", "security", "general"}
EXPLAINED = re.compile(r"\*\*(?:Why[^*]*|Builds on|Read [^*]*aloud)[:*]")
# A reason line; two on one heading usually say the same thing twice.
REASON_LINE = re.compile(r"\*\*(?:Why[^*]*|Builds on)[:*]")
# A margin glossary: a TIP whose body starts with **TERMS:** and lists "- **IdP**: meaning".
TERMS_BOX = re.compile(r"(?m)^>[ \t]?\[!TIP\][ \t]*\n>[ \t]?\*\*TERMS:\*\*[ \t]*\n((?:>[ \t]?- .+\n?)+)")
TERM_ITEM = re.compile(r"^>[ \t]?- \*\*([^*]+)\*\*")
TERMS_PER_BOX = 6
# Say it once (references/notes-contract.md): a Builds-on tag points back; it does not re-explain.
BUILDS_ON_LINE = re.compile(r"(?m)^\*{1,2}Builds on[^\n]*")
BUILDS_ON_WORDS = 25
# Two sentences in one heading that share this share of their content words say the same thing.
SENTENCE_OVERLAP = 0.6
CONTENT_WORD = re.compile(r"[a-z]{4,}")
MIN_CONTENT_WORDS = 6  # shorter sentences share words by chance
# A HIGH YIELD line names its signal; pointing at "the table" or a broken fragment names nothing.
VAGUE_HIGH_YIELD = re.compile(r"(?i)\bsource-teach\b|\b(?:the|two) (?:tables?|figure|\w+ row|\w+ column)\b[^.;]*\b(?:shows?|draws?|states?|applies|carry|carries)\b")
OBJECTIVE_NUMBER = re.compile(r"\b([1-5]\.\d)\b")
# relevance.md "## Objective verbs": | 2.5 | Explain ... |
OBJECTIVE_VERB_ROW = re.compile(r"(?m)^\|\s*([1-5]\.\d)\s*\|\s*([^|]+?)\s*\|")
# Relevance highlights and cited web additions (references/relevance-research.md).
HIGH_YIELD = re.compile(r"(?m)^>[ \t]?\[!IMPORTANT\][ \t]*\n>[ \t]?\*\*HIGH YIELD:\*\*[ \t]*(.+)$")
CURRENT_EXAM = re.compile(r"\*\*CURRENT EXAM \((W\d{3})\):\*\*")
# | W001 | A | SY0-701 | title | ... : the third cell is the exam version the source covers.
WEB_SOURCE_ROW = re.compile(r"(?m)^\|\s*(W\d{3})\s*\|\s*[ABCD]\s*\|\s*([^|]+?)\s*\|")
ANY_VERSION = "any"
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RESEARCH_MODES = {"off", "web"}
# hub.json "blank_pages": redraw pages plus scratch pads, either one alone, or neither.
BLANK_MODES = {"all", "redraw", "scratch", "none"}
# University work is graded on the course's own material: no web research there.
SOURCES_ONLY_ROOT = "Monroe-University"
OBJECTIVE_ROW = re.compile(r"^\|\s*(\d\.\d)\s*\|")
OBJECTIVE_STATUSES = {"covered", "covered elsewhere", "later module", "gap"}
SKIP_NAMES = {".DS_Store", "README.md"}
STATUSES = {"collecting", "ready", "complete"}
COVERAGES = {"partial", "full"}
# "import" is the on-iPad check: the user confirms the notebook reads well in GoodNotes.
VERIFICATIONS = ("local", "render", "import")
# A section written under the relevance workflow (it has a revised date) also needs
# its Sol review resolved before it is complete (references/sol-review.md).
REVIEWED = "review"
CHECK_RESULTS = {"pending", "passed", "failed"}
# A page or slide the extractor could not read (ocr_pdf.swift, extract_pptx.py).
UNREAD = re.compile(r"(?m)^\[LOOK: ((?:page|slide) \d+)")
SOURCE_ROW = re.compile(r"^\|\s*S\d+\s*\|", re.M)
OUTCOME_ROW = re.compile(r"^\| (?:\d+[a-z]?) \|")
# A Practice item that names where something was taught (deck, slide, figure, page)
# tests memory of the source, not understanding. Review pointers are exempt.
SOURCE_LOCATOR = re.compile(
    r"\b(?:PP\d+|slides?\s+\d+|(?:the|this|these|that)\s+(?:slides?|deck|lecture|textbook|handout|figure)"
    r"|on\s+this\s+deck|fig(?:ure|\.)?\s*\d+(?:-\d+)?|page\s+\d+|printed\s+(?:example|answer|key|list)"
    r"|according\s+to\s+the)\b", re.I)


# Figures: an SVG beside the notes, embedded with a Markdown image line.
FIGURE_LINE = re.compile(r"(?m)^!\[([^\]]*)\]\(<?([^)>]+\.svg)>?\)[ \t]*$")
# The map palette (references/visual-language.md) plus the notebook's neutral inks.
FIGURE_COLORS = {
    "#1F3A5F", "#EEF3F8", "#8FA8BE", "#24313F", "#EFE9FA", "#9B8AB8", "#3E3357",
    "#F8F4FD", "#B9A9D1", "#4A3D63", "#E7F4EC", "#6FA98A", "#2F4F3C", "#F3FAF6",
    "#93C2A8", "#37543F", "#FBEFE3", "#C98F5A", "#5C4023", "#FEF8F1", "#DBAC7E",
    "#654626", "#FFFFFF", "#1F2933", "#5B6B7A", "#C9D3DD",
    "#26785A", "#6A4FB0", "#C2541B", "#F4C542",  # svg_scene.py solids and its amber highlight
}
FIGURE_FORBIDDEN = re.compile(
    r"<script|<foreignObject|<image\b|<iframe|\bon[a-z]+\s*=|javascript:|@import"
    r"|(?:xlink:)?href\s*=\s*\"(?!#)|url\(\s*(?!#)", re.I)
# Paint attributes must be palette hex; named colours (red, white) bypass the hex check.
FIGURE_PAINT = re.compile(r'\b(?:fill|stroke|stop-color|color)\s*[=:]\s*"?([^";\s>]+)')
PAINT_OK = {"none", "transparent", "inherit", "currentcolor"}
# A multi-digit, decimal, or percent value in a figure must come from the notes or ledger.
FIGURE_NUMBER = re.compile(r"\d+(?:[.,]\d+)?%?")
# A label's text, including bold <tspan> runs such as a callout's course term.
FIGURE_LABEL = re.compile(r"<text\b[^>]*>(.*?)</text>", re.S)


def check_figures(folder: Path, notes: Path) -> list[str]:
    """Figures are safe, accessible, on-palette SVGs whose numbers the sources supply."""
    errors = []
    notes_text = notes.read_text()
    ledger = folder / "ledger.md"
    evidence = notes_text + (ledger.read_text() if ledger.is_file() else "")
    referenced = {}
    for alt, name in FIGURE_LINE.findall(notes_text):
        if "/" in name or "\\" in name:
            errors.append(f"figure {name} must sit beside the notes, not in another folder")
            continue
        if not alt.strip():
            errors.append(f"figure {name} needs alt text in its Markdown image line")
        referenced[name] = alt
    for name in referenced:
        if not (folder / name).is_file():
            errors.append(f"figure {name} is referenced but missing")
    for svg_path in sorted(folder.glob("*.svg")):
        name = svg_path.name
        if name not in referenced:
            errors.append(f"figure {name} is not referenced from the notes")
        svg = svg_path.read_text()
        if FIGURE_FORBIDDEN.search(svg):
            errors.append(f"figure {name} has a script, external link, or embedded image")
        if not re.search(r'<svg[^>]*\brole="img"', svg) or not re.search(r'<svg[^>]*\baria-label="[^"]+"', svg):
            errors.append(f"figure {name} needs role=\"img\" and an aria-label on <svg>")
        odd = sorted({c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", svg)} - FIGURE_COLORS)
        named = sorted({v for v in FIGURE_PAINT.findall(svg) if not v.startswith(("#", "url(#")) and v.lower() not in PAINT_OK})
        if odd or named:
            errors.append(f"figure {name} uses colours outside the palette: {', '.join(odd + named)}")
        labels = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", x)) for x in FIGURE_LABEL.findall(svg))
        for number in sorted(set(FIGURE_NUMBER.findall(labels))):
            digits = re.sub(r"\D", "", number)
            if (len(digits) >= 2 or "%" in number or "." in number) and number not in evidence:
                errors.append(f"figure {name} shows {number}, which the notes and ledger do not")
    return errors


# Worked examples: every number is given or produced by a visible step (notes-contract.md).
WORKED_START = re.compile(r"(?m)^\*\*Worked example:\s*(.+?)\*\*\s*$")
WORKED_PARTS = ("Situation", "Given", "Steps", "Answer", "Check")
WORKED_LABELS = re.compile(
    r"\b(?:Examples?|Figures?|Fig\.?|Tables?|Core|Chapters?|Sections?|Q|formulas?)\s*\(?\d+(?:[-.]\d+)*[a-z]?\)?"
    r"|\(\d+\)|^\s*\d+\.\s", re.I | re.M)
WORKED_NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])")
# 2 is the halving in a midpoint or average and the exponent in a square.
WORKED_CONSTANTS = {0.0, 1.0, 2.0, 100.0}


def worked_numbers(text: str) -> list[str]:
    return WORKED_NUMBER.findall(WORKED_LABELS.sub(" ", text))


def check_worked_examples(notes_text: str) -> list[str]:
    """Each worked example has its five parts and no number from nowhere."""
    errors = []
    starts = list(WORKED_START.finditer(notes_text))
    for i, start in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(notes_text)
        # The example ends at the next heading, its TEST MOVE, or a figure line.
        heading = re.search(r"(?m)^(?:#|\*\*TEST MOVE:\*\*|!\[)", notes_text[start.end():end])
        block = notes_text[start.end():start.end() + heading.start()] if heading else notes_text[start.end():end]
        title = start.group(1).strip()
        marks = {part: re.search(rf"(?m)^\*\*{part}:\*\*", block) for part in WORKED_PARTS}
        missing = [part for part, m in marks.items() if not m]
        if missing:
            errors.append(f"Worked example: {title}: needs {', '.join(missing)}")
            continue
        pos = [marks[part].start() for part in WORKED_PARTS]
        if pos != sorted(pos):
            errors.append(f"Worked example: {title}: parts must run Situation, Given, Steps, Answer, Check")
            continue
        piece = {part: block[pos[k]:pos[k + 1] if k + 1 < len(pos) else len(block)]
                 for k, part in enumerate(WORKED_PARTS)}
        known = set(WORKED_CONSTANTS) | {float(n) for n in worked_numbers(piece["Situation"] + piece["Given"])}
        unexplained = []
        steps = re.split(r"(?m)^\s*\d+\.\s", piece["Steps"].split("**", 2)[-1])
        for step in steps:
            parts = re.split(r"=|≈|\\approx", step)  # what follows is produced by the step
            unexplained += [n for n in worked_numbers(parts[0]) if float(n) not in known]
            for later in parts[1:]:
                known |= {float(n) for n in worked_numbers(later)}
        unexplained += [n for n in worked_numbers(piece["Answer"]) if float(n) not in known]
        # A check may recompute: its inputs are traced like a step's, its results are new.
        check = re.split(r"=|≈|\\approx", piece["Check"])
        unexplained += [n for n in worked_numbers(check[0]) if float(n) not in known]
        for i, later in enumerate(check[1:], 1):
            head = re.split(r"[,.;]\s|\$\s", later, maxsplit=1)
            known |= {float(n) for n in worked_numbers(head[0])}
            if len(head) > 1:
                unexplained += [n for n in worked_numbers(head[1]) if float(n) not in known]
        for number in dict.fromkeys(unexplained):
            errors.append(f"Worked example: {title}: {number} appears with no source; "
                          "add it to Given or show the step that produces it")
    return errors


def missing_links(path: Path) -> list[str]:
    missing = []
    for target in re.findall(r'\]\((<[^>]+>|[^)]+)\)', path.read_text()):
        target = target.strip('<>')
        parsed = urlsplit(target)
        if parsed.scheme or not parsed.path:
            continue
        if not (path.parent / unquote(parsed.path)).exists():
            missing.append(target)
    return missing


def map_statements(path: Path) -> set[str]:
    """Conservative preservation check, not a general Mermaid parser.

    The skill uses one node or edge per line; edits to labels also need review.
    Whitespace inside a label remains significant.
    """
    statements = set()
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith(('%%', 'flowchart ', 'classDef ', 'class ', 'linkStyle ')):
            continue
        statements.add(line.rstrip(';'))
    return statements


def check_map(previous: Path, candidate: Path) -> list[str]:
    return sorted(map_statements(previous) - map_statements(candidate))


def map_direction(path: Path) -> str | None:
    for line in path.read_text().splitlines():
        match = re.match(r"\s*(?:flowchart|graph)\s+(LR|RL|TD|TB|BT)\b", line)
        if match:
            return match.group(1)
    return None


def section_folders(kit: Path) -> list[Path]:
    found = []
    for chapter in sorted(kit.glob("Chapter-*")):
        if not chapter.is_dir():
            continue
        for folder in sorted(chapter.iterdir()):
            if folder.is_dir() and re.match(r"^\d+(\.\d+)*$", folder.name):
                found.append(folder)
    return found


def week_folders(course: Path) -> list[Path]:
    return sorted(p for p in course.iterdir()
                  if p.is_dir() and re.match(r"^Weeks?-?\d", p.name))


def real_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return [p for p in folder.iterdir() if p.is_file() and p.name not in SKIP_NAMES]


def check_practice(practice: Path, plan: Path) -> list[str]:
    """Reconcile eligible folded questions with the source-outcome plan."""
    errors = []
    text = practice.read_text()
    blocks = re.split(r'(?=^> \[!question\]- Q\d+\.)', text, flags=re.M)
    cards = [block for block in blocks if block.startswith('> [!question]- Q')]
    ids = [int(re.match(r'> \[!question\]- Q(\d+)\.', block).group(1)) for block in cards]
    if ids != list(range(1, len(ids) + 1)):
        errors.append('question IDs must be consecutive from Q01')
    for number, block in zip(ids, cards):
        for marker in ('**Answer:**', '**Why:**', '**Review:**'):
            if marker not in block:
                errors.append(f'Q{number:02d} needs {marker}')
        locator = SOURCE_LOCATOR.search(block.split('**Review:**')[0])
        if locator:
            errors.append(f'Q{number:02d} cites the source ("{locator.group(0)}"); '
                          'ask about the idea in a situation instead')

    planned = plan.read_text()
    match = re.search(r'Q_min\s*=\s*A\s*\+\s*H\s*=\s*(\d+)\s*\+\s*(\d+)\s*=\s*(\d+)', planned)
    if not match:
        return errors + ['practice-plan.md needs Q_min = A + H = integers']
    outcomes, flagged, minimum = map(int, match.groups())
    if minimum != outcomes + flagged:
        errors.append('practice-plan.md arithmetic does not reconcile')
    rows = []
    for line in planned.splitlines():
        if not OUTCOME_ROW.match(line):
            continue
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        if len(cells) != 6:
            errors.append(f'practice-plan.md malformed outcome row: {line}')
            continue
        rows.append(cells)
    if len(rows) != outcomes:
        errors.append(f'practice-plan.md lists {len(rows)} outcomes, expected {outcomes}'
                      + ('; outcome rows must start with a numeric ID such as "| 1 |" or "| 2a |"'
                         if not rows else ''))
    risk_rows = sum(reason not in {'—', '-', ''} for _, _, _, reason, _, _ in rows)
    if risk_rows != flagged:
        errors.append(f'practice-plan.md flags {risk_rows} outcomes, expected {flagged}')
    mapped = []
    for outcome, _, _, reason, primary, extra in rows:
        first = re.findall(r'Q\d+', primary)
        additional = re.findall(r'Q\d+', extra)
        if len(first) != 1:
            errors.append(f'outcome {outcome} needs one primary item')
        if reason not in {'—', '-', ''} and not additional:
            errors.append(f'flagged outcome {outcome} needs a varied extra item')
        mapped.extend(int(item[1:]) for item in first + additional)
    if sorted(mapped) != sorted(ids):
        errors.append('practice-plan.md must map each question ID exactly once')
    if len(ids) < minimum:
        errors.append(f'Practice.md has {len(ids)} questions, below planned minimum {minimum}')
    return errors


def check_state(state_path: Path) -> list[str]:
    try:
        state = json.loads(state_path.read_text())
    except json.JSONDecodeError:
        return ["state.json is not valid JSON"]
    if not isinstance(state, dict):
        return ["state.json must be an object"]
    errors = []
    week = state.get("week")
    if isinstance(week, bool) or not isinstance(week, int) or week < 1:
        errors.append("state.json needs a positive integer week")
    if state.get("status") not in STATUSES:
        errors.append(f"state.json status must be one of {', '.join(sorted(STATUSES))}")
    if state.get("coverage") not in COVERAGES:
        errors.append(f"state.json coverage must be one of {', '.join(sorted(COVERAGES))}")
    revised = state.get("revised")
    if revised is not None and not (isinstance(revised, str) and ISO_DATE.match(revised)):
        errors.append("state.json revised must be a YYYY-MM-DD date")
    title = state.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("state.json needs a short human title for the GoodNotes route")
    verification = state.get("verification")
    if state.get("status") == "complete" and not (
            isinstance(verification, dict)
            and all(verification.get(key) == "passed" for key in VERIFICATIONS)):
        errors.append("state.json complete needs verification local, render, and import all passed")
    if (state.get("status") == "complete" and "revised" in state
            and not (isinstance(verification, dict) and verification.get(REVIEWED) == "passed")):
        errors.append("state.json complete needs verification review passed (Sol review, references/sol-review.md)")
    return errors


def section_core(notes: Path) -> str:
    return re.split(r"(?im)^#\s+.*\b(?:quiz why|retrieval)\s*$", notes.read_text())[0]


def objective_verbs(kit: Path) -> dict[str, str]:
    """Each objective's official verb, from the kit's relevance.md Objective verbs table."""
    path = kit / "relevance.md"
    if not path.is_file():
        return {}
    text = path.read_text()
    section = re.search(r"(?ms)^## Objective verbs\s*$(.*?)(?=^## |\Z)", text)
    return dict(OBJECTIVE_VERB_ROW.findall(section.group(1))) if section else {}


def sentences(block: str) -> list[set[str]]:
    """Content-word sets for each prose sentence; callouts, tables, figures, and TEST MOVE are left out."""
    prose = "\n".join(line for line in block.splitlines()
                      if line.strip() and not line.lstrip().startswith((">", "|", "!", "#", "**TEST MOVE", "*SY0", "*Builds")))
    parts = re.split(r"(?<=[.!?])\s+|\n+(?:[-*]|\d+\.)\s+", prose)
    words = [set(CONTENT_WORD.findall(part.lower())) for part in parts]
    return [w for w in words if len(w) >= MIN_CONTENT_WORDS]


def say_once_warnings(blocks: list[str], number, verbs: dict[str, str]) -> list[str]:
    """What a rewrite most often leaves behind: re-explaining tags, doubled sentences, vague or wrong highlights."""
    warnings = []
    long_tags = [number(b) for b in blocks
                 if any(len(m.group().split()) > BUILDS_ON_WORDS for m in BUILDS_ON_LINE.finditer(b))]
    if long_tags:
        warnings.append(f"headings {', '.join(long_tags)} have a Builds on line over {BUILDS_ON_WORDS} words; "
                        "make it a pointer (*Builds on 4.1 Core 7.*) and keep any reason in one sentence")
    doubled = []
    for b in blocks:
        sets = sentences(b)
        if any(a and c and len(a & c) / min(len(a), len(c)) >= SENTENCE_OVERLAP
               for i, a in enumerate(sets) for c in sets[i + 1:]):
            doubled.append(number(b))
    if doubled:
        warnings.append(f"headings {', '.join(doubled)} state a sentence twice; keep one")
    for b in blocks:
        for line in HIGH_YIELD.findall(b):
            if VAGUE_HIGH_YIELD.search(line):
                warnings.append(f"heading {number(b)}: HIGH YIELD points at a table or figure instead of naming the signal")
            if "scenario-style" in line and verbs:
                head = line.split("scenario-style")[0]
                with_clause = re.search(r"\bwith ([1-5]\.\d)$", head.rstrip(", "))
                claimed = [with_clause.group(1)] if with_clause else OBJECTIVE_NUMBER.findall(head)
                wrong = [o for o in claimed if o in verbs and not verbs[o].lower().startswith("given a scenario")]
                if wrong:
                    warnings.append(f"heading {number(b)}: HIGH YIELD calls {', '.join(wrong)} scenario-style, but "
                                    + "; ".join(f"{o} is \"{verbs[o]}\"" for o in wrong))
    return warnings


def profile_warnings(folder: Path, profile: str | None) -> list[str]:
    """What the course profile expects the Core to carry; advisory for older kits."""
    notes = [p for p in folder.glob("*.md") if p.name.lower().endswith("study-notes.md")]
    if len(notes) != 1 or profile not in PROFILES:
        return []
    core = section_core(notes[0])
    warnings = []
    blocks = re.split(r"(?m)^(?=### \d+[a-z]?\. )", core)[1:]
    number = lambda b: re.match(r"### (\d+[a-z]?)\.", b).group(1)
    if profile == "quantitative":
        bare = [number(b) for b in blocks
                if "**TEST MOVE:**" in b and not EXPLAINED.search(b) and "**Worked example:" not in b]
        if bare:
            warnings.append(f"headings {', '.join(bare)} need a Why it works / Builds on / Read it aloud line")
    repeated = [number(b) for b in blocks if len(REASON_LINE.findall(b)) > 1]
    if repeated:
        warnings.append(f"headings {', '.join(repeated)} have more than one Why / Builds on line; keep the one that adds a reason")
    try:
        rewritten = "revised" in json.loads((folder / "state.json").read_text())
    except (OSError, json.JSONDecodeError, TypeError):
        rewritten = False
    if rewritten:  # notes written under the relevance workflow (2.14+); older kits are not held to it yet
        warnings += say_once_warnings(blocks, number, objective_verbs(folder.parent.parent))
    flagged = len(HIGH_YIELD.findall(core))
    if blocks and flagged * 2 > len(blocks):
        warnings.append(f"{flagged} of {len(blocks)} headings are HIGH YIELD; keep it to about a third")
    crowded = sum(len(m.group(1).strip().splitlines()) > TERMS_PER_BOX for m in TERMS_BOX.finditer(core))
    if crowded:
        warnings.append(f"{crowded} TERMS boxes hold more than {TERMS_PER_BOX} terms; split them by heading")
    if profile == "quantitative" and "$" in core and "**Symbols" not in core:
        warnings.append("Core uses math but has no Symbols table")
    if profile in {"technical", "security"} and "**Abbreviations**" not in core and not TERMS_BOX.search(core):
        warnings.append("Core has no margin TERMS boxes")
    return warnings


def figure_size_warnings(folder: Path) -> list[str]:
    """A figure scales to the notes column (about 470 wide); a label that prints under 8 is unreadable on iPad."""
    warnings = []
    for svg_path in sorted(folder.glob("*.svg")):
        svg = svg_path.read_text()
        width = re.search(r'<svg[^>]*viewBox="[\d.]+ [\d.]+ ([\d.]+) ', svg)
        sizes = [float(s) for s in re.findall(r'<text[^>]*font-size="([\d.]+)"[^>]*>\s*(?:<tspan[^>]*>\s*)?[^<\s]', svg)]
        sizes += [float(s) for s in re.findall(r'<tspan[^>]*font-size="([\d.]+)"[^>]*>\s*[^<\s]', svg)]
        if not width or not sizes:
            continue
        scale = min(1.0, 470 / float(width.group(1)))
        if min(sizes) * scale < 8:
            warnings.append(f"figure {svg_path.name}: smallest label prints at {min(sizes) * scale:.1f}; "
                            "draw on a 470-wide viewBox with labels 10 or larger")
    return warnings


MAP_EDGE = re.compile(r"^\s*([A-Za-z_][\w]*)\s*(-->|---|-\.->|-\.-|==>)\s*(?:\|[^|]*\|\s*)?([A-Za-z_][\w]*)\s*;?\s*$")
LR_CHAIN_MAX = 4


def map_layout_warnings(folder: Path) -> list[str]:
    """Catch the two layouts that printed badly (4.1 HTTPS map, Nov 2026).

    A long left-to-right chain prints as a thin strip across a portrait page,
    and a second starting node means a second job bolted onto the map.
    """
    warnings = []
    for path in sorted(folder.glob("*.mmd")):
        solid, incoming, nodes = {}, set(), set()
        for line in path.read_text().splitlines():
            match = MAP_EDGE.match(line)
            if not match:
                continue
            a, kind, b = match.groups()
            nodes |= {a, b}
            incoming.add(b)
            if kind in {"-->", "---", "==>"}:
                solid.setdefault(a, []).append(b)
        if not nodes:
            continue
        roots = sorted(nodes - incoming)
        if len(roots) > 1:
            warnings.append(f"map {path.name}: {len(roots)} starting nodes ({', '.join(roots)}); "
                            "one job per map: hang every idea off one root or split the map")

        def longest(node: str, seen: frozenset) -> int:
            nxt = [n for n in solid.get(node, []) if n not in seen]
            return 1 + max((longest(n, seen | {n}) for n in nxt), default=0)

        if map_direction(path) == "LR" and roots and not path.stem.lower().endswith("concept-map"):
            chain = max(longest(r, frozenset({r})) for r in roots)
            if chain > LR_CHAIN_MAX:
                warnings.append(f"map {path.name}: a {chain}-step chain in flowchart LR prints as a thin strip; "
                                "draw ordered steps flowchart TD")
    return warnings


ACRONYM_ROW = re.compile(r"^\|\s*([A-Za-z0-9][A-Za-z0-9&/.+\- ]*?)\s*\|([^|]+)\|([^|]*)\|\s*$")


def read_acronyms(kit: Path) -> list[tuple[str, str, str]]:
    """acronyms.md rows: (short form, spelled out, Where cell); the exam's official list."""
    path = kit / "acronyms.md"
    if not path.is_file():
        return []
    rows = [ACRONYM_ROW.match(line) for line in path.read_text().splitlines()]
    return [(m.group(1), m.group(2).strip(), m.group(3).strip()) for m in rows
            if m and m.group(1) != "Acronym"]


def acronyms_in(core: str, names: set[str]) -> set[str]:
    return {n for n in names if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", core)}


def abbreviation_forms(core: str) -> set[str]:
    """Short forms the Core defines: margin TERMS entries, or a legacy **Abbreviations** table.

    "CSO, CISO" counts as two in either place.
    """
    firsts = [m.group(1) for box in TERMS_BOX.finditer(core)
              for m in map(TERM_ITEM.match, box.group(1).splitlines()) if m]
    table = re.search(r"\*\*Abbreviations\*\*\s*\n((?:\s*\|.*\n?)+)", core)
    if table:
        firsts += [line.strip().strip("|").split("|")[0] for line in table.group(1).splitlines()[2:]]
    return {f.strip() for first in firsts for f in first.split(",") if f.strip()}


def acronym_index(folders: list[Path], names: set[str]) -> dict[str, list[str]]:
    """Which sections' Core uses each official acronym."""
    where: dict[str, list[str]] = {n: [] for n in names}
    for folder in folders:
        notes = [p for p in folder.glob("*.md") if p.name.lower().endswith("study-notes.md")]
        if len(notes) == 1:
            for n in acronyms_in(section_core(notes[0]), names):
                where[n].append(folder.name)
    return where


def acronym_warnings(kit: Path, folders: list[Path]) -> list[str]:
    """A security kit spells out every official exam acronym where a section uses it."""
    rows = read_acronyms(kit)
    if not rows:
        return ["security profile: add acronyms.md (the exam's official acronym list) and run acronym_map.py"]
    names = {r[0] for r in rows}
    warnings = []
    for folder in folders:
        notes = [p for p in folder.glob("*.md") if p.name.lower().endswith("study-notes.md")]
        if len(notes) != 1:
            continue
        core = section_core(notes[0])
        missing = sorted(acronyms_in(core, names) - abbreviation_forms(core))
        if missing:
            rel = folder.relative_to(kit).as_posix()
            warnings.append(f"{rel}: official acronyms without a TERMS entry: {', '.join(missing)}")
    index = acronym_index(folders, names)
    stale = sorted({r[0] for r in rows if r[2] != ", ".join(index[r[0]]) and not (r[2] == "later module"
                                                                               and not index[r[0]])})
    if stale:
        warnings.append(f"acronyms.md Where is stale for {len(stale)} acronyms; run acronym_map.py --kit")
    return warnings


def check_objectives(kit: Path, folders: list[Path]) -> list[str]:
    """A security kit maps every tested objective item to the notes (objectives.md)."""
    path = kit / "objectives.md"
    if not path.is_file():
        return ["security profile needs objectives.md mapping exam objective items to sections"]
    known = {f.name for f in folders}
    errors, rows = [], 0
    for line in path.read_text().splitlines():
        if not OBJECTIVE_ROW.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows += 1
        if len(cells) != 5:
            errors.append(f"objectives.md malformed row: {line}")
            continue
        _, item, _, status, where = cells
        if status not in OBJECTIVE_STATUSES:
            errors.append(f"objectives.md {item}: status must be one of {', '.join(sorted(OBJECTIVE_STATUSES))}")
        if status in {"covered", "covered elsewhere"}:
            missing = [s for s in re.findall(r"\d+\.\d+", where) if s not in known]
            if not re.findall(r"\d+\.\d+", where) or missing:
                errors.append(f"objectives.md {item}: Where must name sections on hand")
    if not rows:
        errors.append("objectives.md has no objective rows")
    return errors


def check_section(folder: Path) -> list[str]:
    """Per-section filing contract; usable while other sections still collect."""
    errors: list[str] = []
    if not (folder / "ledger.md").is_file():
        errors.append("missing ledger.md")
    state_path = folder / "state.json"
    if not state_path.is_file():
        errors.append("missing state.json")
    else:
        errors += check_state(state_path)
    practice = folder / "Practice.md"
    plan = folder / "practice-plan.md"
    if not practice.is_file():
        errors.append("missing Practice.md")
    elif "[!question]-" not in practice.read_text():
        errors.append("Practice.md needs folded [!question]- callouts")
    if not plan.is_file():
        errors.append("missing practice-plan.md")
    elif practice.is_file():
        errors += check_practice(practice, plan)
    notes = [p for p in folder.glob("*.md") if p.name.lower().endswith("study-notes.md")]
    if len(notes) != 1:
        errors.append("need exactly one *Study-Notes.md")
    else:
        errors += check_figures(folder, notes[0])
        errors += check_worked_examples(notes[0].read_text())
    concept = sorted(folder.glob("*-concept-map.mmd"))
    sort_maps = sorted(folder.glob("*-decision-flow.mmd"))
    if not concept:
        errors.append("missing *-concept-map.mmd")
    if not sort_maps:
        errors.append("missing *-decision-flow.mmd")
    for path in concept:
        if map_direction(path) != "LR":
            errors.append(f"{path.name} must be flowchart LR (concept map)")
    for path in sort_maps + sorted(folder.glob("*-error-flow.mmd")):
        if map_direction(path) not in {"TD", "TB"}:
            errors.append(f"{path.name} must be flowchart TD (quiz sort)")
    for pending in folder.glob("ocr-*.pending.txt"):
        errors.append(f"leftover pending OCR: {pending.name}")
    for text in sorted(folder.glob("ocr-*.txt")):
        unread = UNREAD.findall(text.read_text(errors="replace"))
        if unread:
            errors.append(f"{text.name}: {', '.join(unread)} not viewed; replace each [LOOK: ...] line "
                          "with what it shows")
    return errors


def check_relevance_research(kit: Path, folders: list[Path], hub: dict) -> list[str]:
    """Web research is opt-in, pinned to the studied exam, cited, and locked off for Monroe University kits."""
    errors = []
    mode, exam = hub.get("relevance_research"), hub.get("exam")
    if mode is not None and mode not in RESEARCH_MODES:
        errors.append(f"hub.json relevance_research must be one of {', '.join(sorted(RESEARCH_MODES))}")
    relevance = kit / "relevance.md"
    versions = dict(WEB_SOURCE_ROW.findall(relevance.read_text())) if relevance.is_file() else {}
    web_ids = set(versions)
    cited = {}
    for folder in folders:
        notes = [p for p in folder.glob("*.md") if p.name.lower().endswith("study-notes.md")]
        if len(notes) == 1:
            for wid in CURRENT_EXAM.findall(notes[0].read_text()):
                cited.setdefault(wid, folder.relative_to(kit).as_posix())
    if SOURCES_ONLY_ROOT in kit.resolve().parts:
        if mode == "web":
            errors.append("Monroe University kits are sources-only; relevance_research cannot be web")
        if web_ids:
            errors.append("Monroe University kits are sources-only; relevance.md cannot list web sources")
        errors += [f"{where}: CURRENT EXAM callout in a sources-only Monroe University kit" for where in cited.values()]
        return errors
    if mode == "web" and not (isinstance(exam, str) and exam.strip()):
        errors.append("hub.json relevance_research web needs exam, the version studied (for example SY0-701)")
    if cited and mode != "web":
        errors.append("CURRENT EXAM callouts need hub.json relevance_research set to web")
    for wid, where in sorted(cited.items()):
        if wid not in web_ids:
            errors.append(f"{where}: CURRENT EXAM cites {wid}, which relevance.md does not list")
        elif versions[wid] not in {exam, ANY_VERSION}:
            errors.append(f"{where}: CURRENT EXAM cites {wid}, which covers {versions[wid]}, not the studied {exam}")
    return errors


def sibling_prefixes(kit: Path) -> dict[str, str]:
    """Course folder -> notebook prefix for the other kits in the same term."""
    found = {}
    for hub in sorted(kit.parent.parent.glob("*/Chapter-Kits/hub.json")):
        try:
            prefix = json.loads(hub.read_text()).get("prefix")
        except (OSError, json.JSONDecodeError, AttributeError):
            continue
        if hub.parent != kit and isinstance(prefix, str) and prefix.strip():
            found[hub.parent.parent.name] = prefix.strip()
    return found


def closed_term(kit: Path) -> str | None:
    """The date in hub.json "term_closed": the term is over and its sources live in the archive."""
    try:
        closed = json.loads((kit / "hub.json").read_text()).get("term_closed")
    except (OSError, json.JSONDecodeError, AttributeError):
        return None
    return closed if isinstance(closed, str) and ISO_DATE.match(closed) else None


def check_kit(kit: Path) -> list[str]:
    """Filing contract every model must pass before building notebooks.

    Catches the Stats-vs-IT misses: missing hub.json, study-order README,
    COURSE/week pointers, leftover pending/candidate files, and thin sections.
    """
    kit = kit.resolve()
    course = kit.parent
    errors: list[str] = []

    hub_path = kit / "hub.json"
    if not hub_path.is_file():
        errors.append("Missing hub.json; every course needs its own course name and GoodNotes route")
    else:
        try:
            data = json.loads(hub_path.read_text())
        except json.JSONDecodeError as error:
            errors.append(f"hub.json is not JSON: {error}")
            data = {}
        if data and (not isinstance(data, dict) or any(
                not isinstance(data.get(key), str) or not data[key].strip()
                for key in HUB_KEYS)):
            errors.append("hub.json needs nonempty " + ", ".join(HUB_KEYS))
        if isinstance(data, dict) and data.get("profile") not in PROFILES:
            errors.append("hub.json needs a profile: " + ", ".join(sorted(PROFILES)))
        if isinstance(data, dict):
            prefix = str(data.get("prefix", "")).strip()
            expected = PREFIX_BY_COURSE.get(course.name)
            if expected and prefix != expected:
                errors.append(
                    f"hub.json prefix {prefix!r} does not match {course.name} ({expected})")
            for other_course, other_prefix in {**PREFIX_BY_COURSE, **sibling_prefixes(kit)}.items():
                if other_course != course.name and prefix and prefix == other_prefix:
                    errors.append(
                        f"hub.json prefix {prefix!r} belongs to {other_course}, not {course.name}")

    readme = kit / "README.md"
    if not readme.is_file():
        errors.append("Missing Chapter-Kits/README.md")
    else:
        text = readme.read_text()
        for marker, names in (("Map", ("Map",)), ("Practice.md", ("Practice.md",)),
                              ("sort maps", ("ort map", "Retrieval"))):  # Retrieval: the name before 3.0
            if not any(name in text for name in names):
                errors.append(f"Chapter-Kits/README.md must name {marker} in the study order")

    sources = kit / "SOURCES.md"
    if not sources.is_file():
        errors.append("Missing SOURCES.md")
    else:
        if not closed_term(kit):  # a closed term's sources moved to its archive; kit_warnings counts them
            errors += ["Missing source: " + p for p in missing_links(sources)]

    if not (kit / "overall-flow.mmd").is_file():
        errors.append("Missing overall-flow.mmd")
    if not (kit / "overall-flow.prev.mmd").is_file():
        errors.append("Missing overall-flow.prev.mmd")
    if (kit / "overall-flow.candidate.mmd").exists():
        errors.append("Leftover overall-flow.candidate.mmd; delete after promote")

    folders = section_folders(kit)
    section_set = set(folders)
    for pending in kit.rglob("ocr-*.pending.txt"):
        if pending.parent not in section_set:
            errors.append(f"Leftover pending OCR: {pending.relative_to(kit)}")
    if not folders:
        errors.append("No Chapter-NN/<section>/ folders")
    seen_chapters = set()
    for folder in folders:
        rel = folder.relative_to(kit).as_posix()
        errors += [f"{rel}: {problem}" for problem in check_section(folder)]
        chapter = folder.parent
        if chapter not in seen_chapters:
            seen_chapters.add(chapter)
            if not (chapter / "README.md").is_file():
                errors.append(f"{chapter.relative_to(kit).as_posix()}: missing README.md")

    try:
        hub = json.loads(hub_path.read_text()) if hub_path.is_file() else {}
        hub_profile = hub.get("profile")
    except (json.JSONDecodeError, AttributeError):
        hub, hub_profile = {}, None
    errors += check_relevance_research(kit, folders, hub if isinstance(hub, dict) else {})
    if isinstance(hub, dict) and "term_closed" in hub:
        if not closed_term(kit):
            errors.append("hub.json term_closed must be a YYYY-MM-DD date")
        if not isinstance(hub.get("archive"), str) or not hub["archive"].strip():
            errors.append("hub.json term_closed needs archive, where the term's sources and notebooks went")
    blank = hub.get("blank_pages") if isinstance(hub, dict) else None
    if blank is not None and blank not in BLANK_MODES:
        errors.append(f"hub.json blank_pages must be one of {', '.join(sorted(BLANK_MODES))}")
    if hub_profile == "security":
        errors += check_objectives(kit, folders)

    course_md = course / "COURSE.md"
    if course_md.is_file() and "Chapter-Kits" not in course_md.read_text():
        errors.append("COURSE.md must point at Chapter-Kits")

    for week in week_folders(course):
        materials = week / "Materials"
        if not real_files(materials):
            continue
        for sub, label in ((materials, "Materials/README.md"), (week / "Work", "Work/README.md")):
            readme_path = sub / "README.md"
            if not readme_path.is_file() or "Chapter-Kits" not in readme_path.read_text():
                errors.append(f"{week.name}/{label} must exist and point at Chapter-Kits")

    return errors


CORE_TOPIC = re.compile(r"(?m)^#{2,3}\s+(\d+)\.\s")


def anki_warnings(kit: Path, folders: list[Path], mode: str) -> list[str]:
    """A built section's Core topics should reach its chapter's Anki deck (anki-study-sync).

    hub.json "anki": "full" (default) wants every numbered Core topic in the deck, as an
    active or deliberately retired objective; "light" only wants the chapter to have a deck;
    "none" skips the check.
    """
    if mode == "none":
        return []
    anki = kit.parent / "_study" / "anki"
    warnings = []
    for folder in folders:
        try:
            state = json.loads((folder / "state.json").read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(state, dict) or state.get("status") not in ("ready", "complete"):
            continue
        chapter = re.sub(r"\D", "", folder.parent.name)
        rel = folder.relative_to(kit).as_posix()
        manifests = sorted(anki.glob(f"*-ch{int(chapter):02d}.json")) if chapter and anki.is_dir() else []
        if not manifests:
            warnings.append(f"{rel}: no Anki deck for this chapter yet; run anki-study-sync (chapter-kit source)")
            continue
        if mode != "full":
            continue
        listed = set()
        for manifest in manifests:
            try:
                data = json.loads(manifest.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            listed.update(str(o) for o in data.get("objectives", []) + data.get("retired_objectives", []))
        notes = sorted(folder.glob("*Study-Notes.md"))
        if not notes:
            continue
        topics = sorted({int(n) for n in CORE_TOPIC.findall(section_core(notes[0]))})
        missing = [n for n in topics if not any(o.startswith(f"{folder.name} Core {n} ") for o in listed)]
        if missing:
            warnings.append(f"{rel}: Core topics {', '.join(map(str, missing))} are not in the chapter's "
                            "Anki deck; run anki-study-sync (chapter-kit source)")
    return warnings


def deck_quality_warnings(kit: Path, mode: str) -> list[str]:
    """Course-wide Anki deck hygiene from anki-study-sync: source-tagged fronts and overlaps.

    Keeps "one card per idea" enforced on every kit check, not just remembered: a new
    chapter's cards must not repeat a term or method an earlier chapter already carded.
    Skipped with a note when the sibling anki-study-sync scripts aren't installed beside
    this skill.
    """
    anki = kit.parent / "_study" / "anki"
    if mode == "none" or not anki.is_dir():
        return []
    scripts = Path(__file__).resolve().parents[2] / "anki-study-sync" / "scripts"
    if not (scripts / "anki_quality.py").is_file():
        return ["Anki deck overlap check skipped: anki-study-sync is not installed beside this skill"]
    import importlib.util
    spec = importlib.util.spec_from_file_location("anki_quality", scripts / "anki_quality.py")
    quality = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(quality)
    decks, warnings = {}, []
    for manifest in sorted(anki.glob("*.json")):
        try:
            cards = json.loads(manifest.read_text()).get("cards", [])
        except (OSError, json.JSONDecodeError, AttributeError):
            continue
        decks[manifest.name] = cards
        warnings += [f"Anki {manifest.name}: {e}" for e in quality.quality_errors(cards)]
    acronyms_md = kit / "acronyms.md"
    official = quality.official_acronyms(acronyms_md.read_text()) if acronyms_md.is_file() else frozenset()
    overlaps = quality.overlap_warnings(decks, official)
    if overlaps:
        warnings.append(f"Anki decks: {len(overlaps)} course-wide overlap(s), e.g. {overlaps[0]}; "
                        "run lint_anki_quality.py --strict-overlap and subject_report.py")
    return warnings


def section_warnings(folder: Path, profile: str | None = None) -> list[str]:
    """Advice for one section; a rewritten section must have none (SKILL.md, step 6)."""
    if profile is None:
        try:
            profile = json.loads((folder.resolve().parent.parent / "hub.json").read_text()).get("profile")
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
        if not isinstance(profile, str):  # check_kit reports a broken hub.json
            profile = None
    warnings = []
    try:
        state = json.loads((folder / "state.json").read_text())
    except (OSError, json.JSONDecodeError):
        state = {}
    verification = state.get("verification") if isinstance(state, dict) else None
    if (isinstance(state, dict) and "revised" in state
            and not (isinstance(verification, dict) and verification.get(REVIEWED) == "passed")):
        warnings.append("Sol review pending (references/sol-review.md)")
    return warnings + profile_warnings(folder, profile) + figure_size_warnings(folder) + map_layout_warnings(folder)


def kit_warnings(kit: Path) -> list[str]:
    """Advisory gaps that do not block a legacy kit from publishing."""
    kit = kit.resolve()
    warnings = []
    if closed_term(kit) and (kit / "SOURCES.md").is_file():
        moved = missing_links(kit / "SOURCES.md")
        if moved:
            warnings.append(f"term closed {closed_term(kit)}: {len(moved)} source links point to files now in the "
                            "archive (hub.json archive); fetch the originals before rewriting any notes")
    try:
        profile = json.loads((kit / "hub.json").read_text()).get("profile")
    except (OSError, json.JSONDecodeError, AttributeError):
        profile = None
    if profile == "security":
        warnings += acronym_warnings(kit, section_folders(kit))
    try:
        anki_mode = json.loads((kit / "hub.json").read_text()).get("anki", "full")
    except (OSError, json.JSONDecodeError, AttributeError):
        anki_mode = "full"
    warnings += anki_warnings(kit, section_folders(kit), anki_mode)
    warnings += deck_quality_warnings(kit, anki_mode)
    for folder in section_folders(kit):
        rel = folder.relative_to(kit).as_posix()
        warnings += [f"{rel}: {w}" for w in section_warnings(folder, profile)]
        ledger = folder / "ledger.md"
        if ledger.is_file() and not SOURCE_ROW.search(ledger.read_text()):
            warnings.append(
                f"{rel}: ledger.md has no source table rows "
                "(| S001 | ...); claims are legacy/unverified until sources are recorded")
        try:
            state = json.loads((folder / "state.json").read_text())
        except (OSError, json.JSONDecodeError):
            continue  # check_kit already reports a missing or broken state.json
        verification = state.get("verification") if isinstance(state, dict) else None
        odd = [key for key in VERIFICATIONS
               if not isinstance(verification, dict) or verification.get(key) not in CHECK_RESULTS]
        if odd:
            warnings.append(f"{rel}: state.json verification {', '.join(odd)} should be "
                            "pending, passed, or failed")
    return warnings


def section_order(name: str) -> tuple[int, ...]:
    return tuple(int(part) for part in name.split("."))


def kit_status(kit: Path) -> list[str]:
    """Where the kit stands: how many sections are done, and which checks still wait on which sections."""
    counts: dict[str, int] = {}
    waiting: dict[str, list[str]] = {}
    names = {"local": "local check", "render": "notebook check", REVIEWED: "Sol review", "import": "iPad check"}
    for folder in section_folders(kit):
        try:
            state = json.loads((folder / "state.json").read_text())
            status, checks = state.get("status"), state.get("verification") or {}
            wanted = [key for key in names if key != REVIEWED or "revised" in state]
            left = [key for key in wanted if checks.get(key) != "passed"]
        except (OSError, json.JSONDecodeError, AttributeError):
            continue  # check_kit reports a missing or broken state.json
        counts[str(status)] = counts.get(str(status), 0) + 1
        for key in left:
            waiting.setdefault(key, []).append(folder.name)
    lines = ["status: " + (", ".join(f"{n} {status}" for status, n in sorted(counts.items())) or "no sections yet")]
    total = sum(counts.values())
    for key, label in names.items():
        found = sorted(waiting.get(key, []), key=section_order)
        if found:
            lines.append(f"waiting on {label}: " + (f"all {total} sections" if len(found) == total and total > 3
                                                    else ", ".join(found)))
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kit", type=Path, help="Chapter-Kits folder; run the full filing contract")
    parser.add_argument("--section", type=Path,
                        help="One Chapter-NN/<section> folder; check it alone")
    parser.add_argument("--sources", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    if bool(args.previous) != bool(args.candidate):
        parser.error("--previous and --candidate are required together")
    if not (args.kit or args.section or args.sources or args.previous):
        parser.error("supply --kit, --section, --sources, or a map pair")
    errors = []
    warnings = []
    if args.kit:
        errors += check_kit(args.kit)
        warnings += kit_warnings(args.kit)
        for line in kit_status(args.kit.resolve()):
            print(line)
    if args.section:
        if not args.section.is_dir():
            parser.error(f"{args.section} is not a folder")
        errors += [f"{args.section.name}: {problem}" for problem in check_section(args.section)]
        warnings += [f"{args.section.name}: {warning}" for warning in section_warnings(args.section)]
    if args.sources:
        errors += ["Missing source: " + p for p in missing_links(args.sources)]
    if args.previous:
        errors += ["Removed or changed map statement: " + s
                   for s in check_map(args.previous, args.candidate)]
    for warning in warnings:
        print("warning: " + warning)
    for error in errors:
        print(error)
    if errors:
        raise SystemExit(1)
    print("Local checks passed; source grounding and visual rendering still require review.")


if __name__ == "__main__":
    main()
