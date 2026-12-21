#!/usr/bin/env python3
"""Remember where this learner keeps study work, and lay out missing folders.

The skill never guesses a path. On first use it asks the learner for a study
folder and saves it here; every later run reads it back.

  setup_kit.py show
      Print the saved settings, or say none exist yet.
  setup_kit.py init --study-root PATH [--school NAME] [--term NAME] [--create]
      Save the study folder. Without --create, list what is missing and stop.
  setup_kit.py course --code CODE --title TITLE --profile PROFILE [--create]
      Plan <study-root>/<CODE>/Chapter-Kits with its contract files. Without
      --create, list what is missing and stop. Existing files are never touched.
  setup_kit.py where --code CODE
      Print the Chapter-Kits path for a course (for KIT=$(...)).

Settings live in ~/.config/study-kit/config.json (STUDY_KIT_CONFIG overrides).
Stdlib only; Python 3.9 or later.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

PROFILES = ("quantitative", "technical", "security", "general")
CODE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._+-]*$")

README = """# {title} chapter kits

Study order for each section:

1. **Map**: the concept map and legend flows.
2. **Core Notes**: the section's `*Study-Notes.md`.
3. **Retrieval**: redraw each sort map from memory, then check it.
4. **Practice.md**: tap-to-reveal questions in Obsidian or any Markdown app.

Notebook PDFs are named `<COURSE>_<section>_<Title>_GoodNotes.pdf` and filed
in the week's `Work/` folder. They open in any PDF or notes app.
"""

SOURCES = """# Sources

Original PDFs, slides, and screenshots stay where they are. List each one here
as a Markdown link to its location.

| ID | Source | Covers |
| --- | --- | --- |
"""

OVERALL = "flowchart LR\n"


def config_path() -> Path:
    override = os.environ.get("STUDY_KIT_CONFIG")
    return Path(override).expanduser() if override else Path.home() / ".config" / "study-kit" / "config.json"


def load() -> dict | None:
    path = config_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        sys.exit(f"{path} is not valid JSON ({error}); fix or delete it, then rerun init")
    if not isinstance(data, dict) or not data.get("study_root"):
        sys.exit(f"{path} has no study_root; rerun init")
    return data


def require() -> dict:
    data = load()
    if data is None:
        sys.exit("No study folder saved yet. Ask the learner where to keep study work, then run:\n"
                 "  setup_kit.py init --study-root <folder> --create")
    return data


def missing(paths: list[Path]) -> list[Path]:
    return [p for p in paths if not p.exists()]


def report(todo: list[Path], create: bool) -> None:
    if not todo:
        print("Everything already exists; nothing to create.")
        return
    print(("Creating:" if create else "Missing (rerun with --create after the learner agrees):"))
    for path in todo:
        print(f"  {path}")


def cmd_show(_: argparse.Namespace) -> None:
    data = load()
    if data is None:
        print(f"Not set up. No settings at {config_path()}.")
        return
    print(json.dumps(data, indent=2))
    root = Path(data["study_root"])
    print(f"study_root {'exists' if root.is_dir() else 'DOES NOT EXIST'}: {root}")


def cmd_init(args: argparse.Namespace) -> None:
    root = Path(args.study_root).expanduser().resolve()
    if root.exists() and not root.is_dir():
        sys.exit(f"{root} exists and is not a folder")
    previous = load() or {}
    data = {
        "study_root": str(root),
        "school": args.school or previous.get("school") or root.name,
        "term": args.term if args.term is not None else previous.get("term", ""),
        "sources_only": args.sources_only if args.sources_only is not None
        else previous.get("sources_only", True),
    }
    todo = missing([root])
    report(todo, args.create)
    if todo and not args.create:
        sys.exit(2)
    root.mkdir(parents=True, exist_ok=True)
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")
    print(f"Saved {path}")


def kit_for(data: dict, code: str) -> Path:
    if not CODE.match(code) or code in {".", ".."}:
        sys.exit(f"course code {code!r} must be letters, digits, spaces, or . _ + -")
    return Path(data["study_root"]) / code / "Chapter-Kits"


def cmd_where(args: argparse.Namespace) -> None:
    print(kit_for(require(), args.code))


def cmd_course(args: argparse.Namespace) -> None:
    data = require()
    root = Path(data["study_root"])
    if not root.is_dir():
        sys.exit(f"study folder {root} does not exist; rerun init with --create")
    kit = kit_for(data, args.code)
    prefix = args.prefix or re.sub(r"[^A-Za-z0-9]+", "", args.code) or "Course"
    hub = {
        "title": args.title,
        "prefix": prefix,
        "profile": args.profile,
        "goodnotes_root": data.get("school") or root.name,
        "goodnotes_term": data.get("term") or "Current term",
        "goodnotes_course": f"{args.code} {args.title}",
        "sources_only": bool(data.get("sources_only", True)),
        "anki": "none",
    }
    files = {
        kit / "hub.json": json.dumps(hub, indent=2) + "\n",
        kit / "README.md": README.format(title=args.title),
        kit / "SOURCES.md": SOURCES,
        kit / "overall-flow.mmd": OVERALL,
        kit / "overall-flow.prev.mmd": OVERALL,
    }
    todo = missing([kit.parent, kit, kit.parent / "00-Course-Guide", *files])
    report(todo, args.create)
    if todo and not args.create:
        sys.exit(2)
    (kit.parent / "00-Course-Guide").mkdir(parents=True, exist_ok=True)
    kit.mkdir(parents=True, exist_ok=True)
    for path, text in files.items():
        if not path.exists():
            path.write_text(text)
    print(f"KIT={kit}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Remember the study folder and lay out missing kit folders.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show").set_defaults(run=cmd_show)

    init = sub.add_parser("init")
    init.add_argument("--study-root", required=True)
    init.add_argument("--school", help="top folder name in the notebook app (default: study folder name)")
    init.add_argument("--term", help="term label for notebook filing, e.g. 2027 Spring")
    web = init.add_mutually_exclusive_group()
    web.add_argument("--sources-only", dest="sources_only", action="store_true", default=None,
                     help="new kits use only the learner's own sources (default)")
    web.add_argument("--allow-web", dest="sources_only", action="store_false",
                     help="new kits may research exam relevance on the web")
    init.add_argument("--create", action="store_true")
    init.set_defaults(run=cmd_init)

    course = sub.add_parser("course")
    course.add_argument("--code", required=True, help="course folder name, e.g. BIO-101")
    course.add_argument("--title", required=True)
    course.add_argument("--profile", required=True, choices=PROFILES)
    course.add_argument("--prefix", help="short course label (default: code without punctuation)")
    course.add_argument("--create", action="store_true")
    course.set_defaults(run=cmd_course)

    where = sub.add_parser("where")
    where.add_argument("--code", required=True)
    where.set_defaults(run=cmd_where)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
