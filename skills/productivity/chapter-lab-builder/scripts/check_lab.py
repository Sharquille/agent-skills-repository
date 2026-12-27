#!/usr/bin/env python3
"""Check a chapter lab before the learner gets it.

  check_lab.py ~/development/<course>-labs/ch03-crypto --kit <Chapter-Kits>

It checks size, safety and structure, that each case comes from the kit, and that the
page for all labs is there.
While the kit follows an exam that has a successor (see NEXT), it also checks the
reading page and the "new exam:" lines.
`./lab.sh test` proves that the cases work. Both must pass.
"""
import argparse, ipaddress, json, re
from pathlib import Path

MOST_MACHINES, MOST_MEMORY = 5, 512  # MB
PARTS = ["Complaint", "Your job", "Hints", "Afterwards"]
SKILL = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL / "assets/template"
NEXT = {"SY0-701": SKILL / "references/security-plus-new-exam.md"}  # exam: what its successor asks
MOST_WORDS = 700  # in the reading, about four minutes


def machines(lab):
    """The machines file as (name, image, MB, {cable: address}, words after that)."""
    for line in (lab / "machines").read_text().splitlines():
        words = line.split("#")[0].split()
        if words:
            name, image, memory, *rest = words
            cables = dict(w.split("=") for w in rest if "=" in w and not w.startswith("via="))
            yield name, image, int(memory), cables, [w for w in rest if w[0] == "+" or w.startswith("via=")]


def topics(kit):
    """The exam topics in the kit's list, such as {"1.4": {"hashing", ...}}."""
    found = {}
    for line in (kit / "objectives.md").read_text().splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 4 and re.fullmatch(r"\d\.\d+", cells[1]):
            found.setdefault(cells[1], set()).add(cells[2].lower())
    return found


def new_topics(kit):
    """The topics of the exam's successor, such as {"4.5": "identity and access"}, or {}."""
    page = kit and NEXT.get(json.loads((kit / "hub.json").read_text()).get("exam"))
    return dict(re.findall(r"^\| (\d\.\d) \| ([^|]+?) \|", page.read_text(), re.M)) if page else {}


def check_reading(lab, new, need):
    """The reading page is only for topics that the learner's own exam doesn't have."""
    page = lab / "reading.md"
    if not page.is_file():
        return need(False, "reading.md is missing: what the next exam adds to this chapter")
    text = page.read_text()
    need("not on your exam" in text.split("\n## ")[0], "reading.md must say at the top that this is not on your exam")
    need(len(text.split()) <= MOST_WORDS, f"reading.md has {len(text.split())} words; the most is {MOST_WORDS}")
    for part in text.split("\n## ")[1:]:
        title, _, body = part.partition("\n")
        numbers = re.findall(r"\d\.\d", (re.search(r"^New exam: (.+)$", body, re.M) or ["", ""])[1])
        need(title == "Sources" or (numbers and set(numbers) <= set(new)), f"reading.md, '{title}': needs a line 'New exam: 4.5' with a topic that exists")
    need("\n## Sources" in text, "reading.md has no Sources")


def check(lab, kit=None):
    wrong, notes = [], []
    need = lambda ok, words: ok or wrong.append(words)

    need(re.fullmatch(r"[a-z0-9-]+", lab.name), f"{lab.name}: use small letters, digits and dashes in the folder's name")
    for synced in ("Documents", "Desktop"):
        need(Path.home() / synced not in lab.parents, f"{lab} is in a folder that iCloud syncs")
    need((lab / "lab.sh").read_bytes() == (TEMPLATE / "lab.sh").read_bytes(), "lab.sh differs from the skill's version")
    page = SKILL / "assets/page"
    for file in ("page.sh", "page/server.py", "page/index.html", "page/page.js", "page/style.css"):
        copy = lab.parent / file
        need(copy.is_file() and copy.read_bytes() == (page / file).read_bytes(), f"{file} next to the labs is missing, or differs from the skill's version")
    need("the example" not in (lab / "README.md").read_text(), "README.md is still the example")

    boxes = list(machines(lab))
    need(len(boxes) <= MOST_MACHINES, f"{len(boxes)} machines; the most is {MOST_MACHINES}")
    memory = sum(b[2] for b in boxes)
    need(memory <= MOST_MEMORY, f"{memory} MB of memory; the most is {MOST_MEMORY}")
    addresses = [a for b in boxes for a in b[3].values()]
    need(len(addresses) == len(set(addresses)), "two machines have the same address")
    for a in addresses:
        need(ipaddress.ip_address(a).is_private, f"{a} is a real internet address")

    build = (lab / "Dockerfile").read_text()
    stages = dict(reversed(m) for m in re.findall(r"^FROM (\S+) AS (\S+)$", build, re.M))
    need(len(stages) == len(re.findall(r"^FROM ", build, re.M)), "each FROM in the Dockerfile needs a name: FROM ... AS ...")
    for image in {b[1] for b in boxes}:
        need(image in stages, f"the Dockerfile has no target called {image}")
    for start in set(stages.values()) - set(stages):
        need("@sha256:" in start, f"{start} isn't pinned with @sha256:")

    cases = sorted((lab / "cases").iterdir(), key=lambda c: int(c.name.split("-")[0]))
    need([int(c.name.split("-")[0]) for c in cases] == list(range(1, len(cases) + 1)), "the cases aren't numbered 1, 2, 3")
    known, new = topics(kit) if kit else {}, new_topics(kit)
    if new:
        check_reading(lab, new, need)
    for case in cases:
        text = (case / "case.md").read_text()
        say = lambda ok, words: need(ok, f"{case.name}: {words}")
        for file in ("check.sh", "solve.sh"):
            say((case / file).is_file(), f"{file} is missing")
        say(re.findall(r"^## (.+)$", text, re.M) == PARTS, "the parts must be " + ", ".join(PARTS))
        hints = re.findall(r"^(\d+)\. ", text.split("## Hints")[-1].split("## ")[0], re.M)
        say(len(hints) >= 2 and hints == [str(n + 1) for n in range(len(hints))], "needs at least two hints, numbered from 1")
        steps = re.findall(r"^\d+\. (.+)$", text.split("## Your job")[-1].split("\n## ")[0], re.M)
        say(steps and [n for n, step in enumerate(steps) if "`./lab.sh check" in step] == [len(steps) - 1] and steps[-1].endswith("`"), "only the last step of Your job must be the check, and end with its command")
        for field in ("**In a real job:**", "**On the exam:**"):
            say(field in text, f"has no {field}")
        sections = re.search(r"^sections: (.+)$", text, re.M)
        objectives = re.search(r"^objectives: (.+)$", text, re.M)
        say(sections and objectives, "needs a sections: and an objectives: line")
        if new:
            later = re.search(r"^new exam: (.+)$", text, re.M)
            say(later and set(later[1].split(", ")) <= set(new), "needs a line 'new exam: 4.5' with topics that exist")
        if not (kit and sections and objectives):
            continue
        for section in sections[1].split(", "):
            state = kit / f"Chapter-{int(section.split('.')[0]):02}" / section / "state.json"
            say(state.is_file() and json.loads(state.read_text())["status"] == "ready", f"section {section} isn't ready in the kit")
        for objective in objectives[1].split("; "):
            number, _, item = objective.partition(" ")
            if item.lower() not in known.get(number, ()):
                notes.append(f"{case.name}: '{objective}' isn't in the kit's objectives.md; check it against the official list")
    return wrong, notes


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Check a chapter lab.")
    ap.add_argument("lab", type=Path)
    ap.add_argument("--kit", type=Path, help="the course's Chapter-Kits folder")
    args = ap.parse_args()
    wrong, notes = check(args.lab.resolve(), args.kit)
    for line in notes:
        print("note:", line)
    for line in wrong:
        print("WRONG:", line)
    if wrong:
        raise SystemExit(1)
    print("The lab's size, safety and structure are fine.")
