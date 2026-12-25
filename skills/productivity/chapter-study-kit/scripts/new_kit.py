#!/usr/bin/env python3
"""Start a new course's Chapter-Kits folder, so the first section can be scaffolded.

Writes only the course-level contract files: hub.json, README.md, SOURCES.md, and an
overall map holding nothing but its root. It earns no map nodes, writes no notes, and
refuses a course that already has a kit. Add sections with new_section.py.
"""
import argparse
import json
from pathlib import Path

import validate_kit

README = """# {course} chapter kit

**Study order:** notebook Map, then Core Notes, then the sort maps at the back (fill in the
empty boxes, turn the page to check), then each section's `Practice.md` in Obsidian Reading
view. Coming back: closed-book first, then check.

Each section is one notebook PDF, `<COURSE>_<section>_<Title>_GoodNotes.pdf`, in its week's
`Work/` folder. The course map is in `00-Course-Guide/`.

Sources: [`SOURCES.md`](SOURCES.md). This folder holds maps, notes, Practice.md, ledgers, and
extracted text only: no textbook PDFs, screenshots, or copied decks.
"""

SOURCES = """# {course} sources

Links are relative to this file. Originals stay where they are; none are copied here.

| Kit section | Original file | Notes |
| --- | --- | --- |
"""

MAP = """flowchart LR
classDef root fill:#1F3A5F,stroke:#1F3A5F,color:#FFFFFF,font-weight:bold,font-size:18px
S["{label}"]:::root
"""


def start(course: Path, title: str, prefix: str, term: str, profile: str, root: str = "Monroe University",
          anki: str = "full", exam: str = "") -> Path:
    course = course.expanduser().resolve()
    if not course.is_dir():
        raise ValueError(f"{course} is not a course folder; open the term's folders first")
    kit = course / "Chapter-Kits"
    if kit.exists():
        raise ValueError(f"{kit} already exists; add sections with new_section.py")
    if profile not in validate_kit.PROFILES:
        raise ValueError("profile must be one of " + ", ".join(sorted(validate_kit.PROFILES)))
    if not all(value.strip() for value in (title, prefix, term, root)):
        raise ValueError("title, prefix, term, and root must not be empty")
    if '"' in title:
        raise ValueError("title must not contain a double quote")
    expected = validate_kit.PREFIX_BY_COURSE.get(course.name, prefix.strip())
    if prefix.strip() != expected:
        raise ValueError(f"{course.name} uses the prefix {expected!r}")
    taken = {**validate_kit.PREFIX_BY_COURSE, **validate_kit.sibling_prefixes(kit)}
    owner = next((name for name, used in taken.items() if used == prefix.strip() and name != course.name), None)
    if owner:
        raise ValueError(f"prefix {prefix!r} already belongs to {owner}")
    hub = {"title": f"{title.strip()} study kit", "prefix": prefix.strip(), "goodnotes_root": root.strip(),
           "goodnotes_term": term.strip(), "goodnotes_course": title.strip(), "profile": profile, "anki": anki}
    if exam:
        hub["exam"] = exam
    kit.mkdir()
    (kit / "hub.json").write_text(json.dumps(hub, indent=2, ensure_ascii=False) + "\n")
    (kit / "README.md").write_text(README.format(course=title.strip()))
    (kit / "SOURCES.md").write_text(SOURCES.format(course=title.strip()))
    for name in ("overall-flow.mmd", "overall-flow.prev.mmd"):
        (kit / name).write_text(MAP.format(label=title.strip()))
    return kit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course", type=Path, required=True, help="course folder, e.g. .../2027-Winter/BU-110")
    parser.add_argument("--title", required=True, help="GoodNotes course name, e.g. 'BU-110 Business'")
    parser.add_argument("--prefix", required=True, help="short name no other course uses, e.g. Business")
    parser.add_argument("--term", required=True, help="GoodNotes term folder, e.g. '2027 Winter'")
    parser.add_argument("--profile", required=True, choices=sorted(validate_kit.PROFILES),
                        help="how the course is tested (references/course-profiles.md)")
    parser.add_argument("--root", default="Monroe University", help="GoodNotes top folder")
    parser.add_argument("--anki", choices=("full", "light", "none"), default="full",
                        help="light for writing and presentation courses")
    parser.add_argument("--exam", default="", help="exam version studied, e.g. SY0-701")
    args = parser.parse_args()
    try:
        kit = start(args.course, args.title, args.prefix, args.term, args.profile, args.root, args.anki, args.exam)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Not started: {error}\n")
    print(f"Created {kit}. Next: new_section.py for the first section.")
    course_md = kit.parent / "COURSE.md"
    if not course_md.is_file() or "Chapter-Kits" not in course_md.read_text():
        print("COURSE.md must point at Chapter-Kits before the kit check passes.")
    if args.profile == "security":
        print("A security kit also needs objectives.md and acronyms.md (references/course-profiles.md).")


if __name__ == "__main__":
    main()
