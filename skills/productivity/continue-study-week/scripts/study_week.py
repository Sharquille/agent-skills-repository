#!/usr/bin/env python3
"""Set up a Monroe term once, open its week folders, and show where the current week stands.

  study_week.py start  --term DIR --first DATE --last DATE [--finals DATE] --course "BU-110=Business" [--write]
  study_week.py open   [--root DIR | --term DIR] [--week N]
  study_week.py status [--root DIR | --term DIR] [--week N]

The term's courses and weeks live in <term>/term.json. Nothing here deletes, moves, or
rewrites a file that already exists. Dates are YYYY-MM-DD.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = ZoneInfo("America/Dominica")
MONROE = Path.home() / "Documents/Education/Monroe-University"
# Same readings as study-deadlines: Blackboard's AST has no daylight time; EST means New York clock time.
ZONES = {"AST": "America/Puerto_Rico", "EST": "America/New_York", "EDT": "America/New_York",
         "ET": "America/New_York", "UTC": "UTC"}
TERM_DIR = re.compile(r"^(\d{4})-(Winter|Spring|Summer|Fall)$")
COURSE = re.compile(r"^[A-Z]{2,4}-\d{3}[A-Z]?$")

COURSE_MD = """# {code} · {title}

- Instructor, section, contact:
- Live sessions or office hours (with time zone):
- Grade weights:
- Required book and edition:

Fill these in from the current syllabus. Blackboard wins when they disagree.

Notes, maps, and notebooks: `Chapter-Kits/`. Syllabus and course-wide rules: `00-Course-Guide/`.
"""
MATERIALS_MD = """# Week {label} materials

This week's Blackboard files, with their downloaded names. Notes made from them: [`Chapter-Kits/`](../../Chapter-Kits/).
"""
WORK_MD = """# Week {label} work

Captured prompts go in `prompts/`. Notes and maps: [`Chapter-Kits/`](../../Chapter-Kits/).
"""


def plan_weeks(first: date, last: date, finals: date | None = None) -> list[dict]:
    """Week 1 runs from the first day to its Sunday, then Monday to Sunday. Finals are one folder of whole weeks."""
    if not first < last:
        raise ValueError("the last day must be after the first day")
    if finals:
        finals -= timedelta(days=finals.weekday())
    if finals and not first < finals <= last:
        raise ValueError("finals must start inside the term, after its first week")
    weeks, day, number = [], first, 1
    stop = finals - timedelta(days=1) if finals else last
    while day <= stop:
        end = min(day + timedelta(days=6 - day.weekday()), stop)
        weeks.append({"week": number, "start": day.isoformat(), "end": end.isoformat()})
        day, number = end + timedelta(days=1), number + 1
    if finals:
        final = {"week": number, "name": "Finals", "start": finals.isoformat(), "end": last.isoformat()}
        through = number + (last - finals).days // 7
        if through > number:
            final["through"] = through
        weeks.append(final)
    return weeks


def folder_name(week: dict) -> str:
    number, through = week["week"], week.get("through", week["week"])
    head = f"Weeks-{number:02d}-{through:02d}" if through > number else f"Week-{number:02d}"
    return "_".join([head, *([week["name"]] if week.get("name") else []), f"{week['start']}_to_{week['end']}"])


def label(week: dict) -> str:
    through = week.get("through", week["week"])
    return f"{week['week']}-{through}" if through > week["week"] else str(week["week"])


def load(term: Path) -> dict:
    """term.json, checked: the weeks may be edited by hand when the school moves a date."""
    path = term / "term.json"
    try:
        data = json.loads(path.read_text())
        courses, weeks = data["courses"], data["weeks"]
        if not courses or not all(COURSE.match(code) for code in courses):
            raise ValueError("courses must be codes like BU-110")
        last_day, last_number = None, 0
        for week in weeks:
            start, end = date.fromisoformat(week["start"]), date.fromisoformat(week["end"])
            if start > end or (last_day and start <= last_day) or week["week"] <= last_number:
                raise ValueError(f"week {week['week']} overlaps or is out of order")
            if week.get("name") and not re.fullmatch(r"[A-Za-z]+", week["name"]):
                raise ValueError(f"week {week['week']}: name must be one word")
            week["start"], week["end"] = start.isoformat(), end.isoformat()
            last_day, last_number = end, week.get("through", week["week"])
        if not weeks:
            raise ValueError("no weeks")
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from None
    return data


def find_term(root: Path, today: date) -> Path:
    """The term running today, else the next one to start."""
    terms = []
    for path in root.glob("*/term.json"):
        try:
            terms.append((load(path.parent), path.parent))
        except ValueError as error:
            print(f"warning: skipped {error}", file=sys.stderr)
    ahead = sorted((data["weeks"][0]["start"], folder) for data, folder in terms
                   if data["weeks"][-1]["end"] >= today.isoformat())
    if not ahead:
        raise ValueError(f"no current or coming term under {root}; set one up with start")
    return ahead[0][1]


def pick_week(weeks: list[dict], today: date, number: int | None = None) -> dict:
    if number is not None:
        found = [week for week in weeks if week["week"] <= number <= week.get("through", week["week"])]
        if not found:
            raise ValueError(f"no week {number} in term.json")
        return found[0]
    ahead = [week for week in weeks if week["end"] >= today.isoformat()]
    if not ahead:
        raise ValueError("this term is over; close it with chapter-study-kit's closing-a-term guide")
    return ahead[0]


def write_new(path: Path, text: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x") as file:
            file.write(text)
    except FileExistsError:
        return False
    return True


def start(term: Path, courses: dict[str, str], weeks: list[dict]) -> None:
    match = TERM_DIR.match(term.name)
    if not match:
        raise ValueError("name the term folder like 2027-Winter")
    data = {"title": f"{match.group(2)} {match.group(1)}", "courses": courses, "weeks": weeks}
    if not write_new(term / "term.json", json.dumps(data, indent=2, ensure_ascii=False) + "\n"):
        raise ValueError(f"{term / 'term.json'} already exists; edit it to change a course or a date")
    write_new(term / "deadlines.config.json", json.dumps(
        {"calendar": f"Monroe University - {data['title']}", "alert_times": ["09:00", "16:00"],
         "target_time": "16:00"}, indent=2) + "\n")
    add_courses(term, courses)


def add_courses(term: Path, courses: dict[str, str]) -> None:
    for code, title in courses.items():
        write_new(term / code / "COURSE.md", COURSE_MD.format(code=code, title=title))
        (term / code / "00-Course-Guide").mkdir(exist_ok=True)


def existing_folder(course: Path, week: dict) -> Path:
    """The week's folder. One already on disk wins, so a moved date never makes a second."""
    for folder in sorted(course.glob("Week*")):
        match = re.match(r"^Weeks?-(\d+)(?:-(\d+))?_", folder.name)
        if match and folder.is_dir() and int(match.group(1)) <= week["week"] <= int(match.group(2) or match.group(1)):
            return folder
    return course / folder_name(week)


def open_week(term: Path, data: dict, week: dict) -> list[tuple[Path, bool]]:
    add_courses(term, data["courses"])
    opened = []
    for code in data["courses"]:
        folder = existing_folder(term / code, week)
        opened.append((folder, not folder.exists()))
        (folder / "Work" / "prompts").mkdir(parents=True, exist_ok=True)
        write_new(folder / "Materials" / "README.md", MATERIALS_MD.format(label=label(week)))
        write_new(folder / "Work" / "README.md", WORK_MD.format(label=label(week)))
    return opened


def files_in(folder: Path) -> int:
    if not folder.is_dir():
        return 0
    return sum(1 for p in folder.rglob("*") if p.is_file() and p.name != "README.md" and not p.name.startswith("."))


def deadlines(folder: Path) -> list[tuple[datetime, dict]]:
    """Items not marked done, earliest first. An unreadable file stops the report rather than hiding work."""
    path = folder / "deadlines.json"
    if not path.is_file():
        return []
    try:
        found = []
        for item in json.loads(path.read_text()).get("items") or []:
            if item.get("status", "open") == "done":
                continue
            if not item["title"]:
                raise ValueError("an item has no title")
            zone = ZoneInfo(ZONES.get(item["zone"].upper(), item["zone"]))
            found.append((datetime.strptime(item["due"], "%Y-%m-%d %H:%M").replace(tzinfo=zone), item))
    except (KeyError, TypeError, AttributeError, ValueError, OSError) as error:
        raise ValueError(f"{path}: {error!r}") from None
    return sorted(found, key=lambda pair: pair[0])


def sections(course: Path, week: dict) -> list[str]:
    found = []
    for path in sorted(course.glob("Chapter-Kits/Chapter-*/*/state.json")):
        try:
            state = json.loads(path.read_text())
            number, status = int(state.get("week") or 0), state.get("status", "unknown")
        except (TypeError, AttributeError, ValueError, OSError) as error:
            raise ValueError(f"{path}: {error!r}") from None
        if week["week"] <= number <= week.get("through", week["week"]):
            found.append(f"{path.parent.name} {status}")
    return found


def day_text(value: date) -> str:
    return f"{value:%a} {value.day} {value:%b}"


def report(term: Path, data: dict, week: dict, now: datetime) -> list[str]:
    begins, ends = date.fromisoformat(week["start"]), date.fromisoformat(week["end"])
    today = now.astimezone(HERE).date()
    if today < begins:
        when = f"starts in {(begins - today).days} days"
    elif today > ends:
        when = "finished"
    else:
        left = (ends - today).days
        when = "last day" if not left else f"{left} day{'s' if left > 1 else ''} left"
    lines = [f"{data['title']}, week {label(week)}: {day_text(begins)} to {day_text(ends)} ({when})"]
    for code in data["courses"]:
        course = term / code
        folder = existing_folder(course, week)
        lines += ["", f"{code} {data['courses'][code]}"]
        if not folder.is_dir():
            lines.append("  not opened yet")
        else:
            lines.append(f"  captured: {files_in(folder / 'Work' / 'prompts')} prompts, "
                         f"{files_in(folder / 'Materials')} materials")
        built = sections(course, week)
        if built:
            lines.append("  notes: " + ", ".join(built))
        items = {existing_folder(course, other): other["week"] > week["week"] for other in reversed(data["weeks"])}
        # An item filed under a coming week counts only if it is due before this one ends.
        found = [(due.astimezone(HERE), item) for path, later in items.items() for due, item in deadlines(path)
                 if not later or due.astimezone(HERE).date() <= ends]
        for due, item in sorted(found, key=lambda pair: pair[0]):
            clock = f"{day_text(due)} {due:%H:%M}"
            if due < now:
                lines.append(f"  PAST DUE, not marked done: {item['title']} ({clock})")
            else:
                lines.append(f"  due {clock}: {item['title']}")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    first = commands.add_parser("start", help="set up a new term (prints the plan unless --write)")
    first.add_argument("--term", type=Path, required=True)
    first.add_argument("--first", type=date.fromisoformat, required=True)
    first.add_argument("--last", type=date.fromisoformat, required=True)
    first.add_argument("--finals", type=date.fromisoformat)
    first.add_argument("--course", action="append", required=True, metavar="CODE=TITLE")
    first.add_argument("--write", action="store_true")
    for name, text in (("open", "create the week's folders in every course"), ("status", "show the week")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--root", type=Path, default=MONROE, help="folder that holds the terms")
        sub.add_argument("--term", type=Path, help="one term folder; default is the current or next term")
        sub.add_argument("--week", type=int)
        sub.add_argument("--today", type=date.fromisoformat, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        if args.command == "start":
            term = args.term.expanduser().resolve()
            courses = {}
            for text in args.course:
                code, _, title = (part.strip() for part in text.partition("="))
                if not COURSE.match(code) or not title or code in courses:
                    raise ValueError(f"write each course once, like \"BU-110=Business\", not {text!r}")
                courses[code] = title
            if not term.parent.is_dir():
                raise ValueError(f"{term.parent} does not exist")
            weeks = plan_weeks(args.first, args.last, args.finals)
            if args.write:
                start(term, courses, weeks)
            print(f"{'Created' if args.write else 'Would create'} {term} for {', '.join(courses)}")
            print("\n".join(f"  {folder_name(week)}" for week in weeks))
            if not args.write:
                print("Check these dates against the school's calendar, then run again with --write.")
            return 0
        now = datetime.now(HERE)
        if args.today:
            now = datetime(args.today.year, args.today.month, args.today.day, 12, tzinfo=HERE)
        term = args.term.expanduser().resolve() if args.term else find_term(args.root.expanduser(), now.date())
        data = load(term)
        week = pick_week(data["weeks"], now.date(), args.week)
        if args.command == "open":
            for folder, new in open_week(term, data, week):
                print(f"{'opened' if new else 'already open'}  {folder}")
            return 0
        print("\n".join(report(term, data, week, now)))
        return 0
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
