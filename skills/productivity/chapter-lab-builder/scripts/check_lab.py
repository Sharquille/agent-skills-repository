#!/usr/bin/env python3
"""Check a chapter lab before the learner gets it.

  check_lab.py ~/development/<course>-labs/ch03-crypto --kit <Chapter-Kits>

It checks size, safety and structure, that each case comes from the kit or has a public
source, and that the page for all labs is there.
While the kit follows an exam that has a successor (see NEXT), it also checks the
reading page and the "new exam:" lines.
`./lab.sh test` proves that the cases work. Both must pass.
"""
import argparse, ipaddress, json, re
from pathlib import Path

MOST_MACHINES, MOST_MEMORY, MOST_WINDOWS, MOST_CISCO = 5, 512, 5000, 900  # MB
PARTS = ["Complaint", "Your job", "Hints", "Afterwards", "Ways"]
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
            cables = dict(w.split("=", 1) for w in rest if "=" in w and not w.startswith("via="))
            try:  # these words end up in commands
                right = all(re.fullmatch(r"[a-z][a-z0-9-]*", w) for w in (name, image, *cables)) and memory.isdecimal()
                [ipaddress.IPv4Address(w.split("=", 1)[1]) for w in rest if "=" in w]
            except ValueError:
                right = False
            if not right or any("=" not in w and w not in ("+router", "+address", "+windows", "+cisco", "+ipv6", "+slaac") for w in rest):
                raise SystemExit(f"WRONG: I don't understand this line in machines: {line}")
            yield name, image, int(memory), cables, [w for w in rest if w[0] == "+" or w.startswith("via=")]


def topics(kit):
    """The exam topics in the kit's list, such as {"1.4": {"hashing", ...}}. Its lines look like
    | 1.4 | Hashing | 3.1 |. A kit without the list gives {}."""
    found, page = {}, kit / "objectives.md"
    for line in page.read_text().splitlines() if page.is_file() else []:
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 4 and re.fullmatch(r"\d\.\d+", cells[1]):
            found.setdefault(cells[1], set()).add(cells[2].rstrip(" †").lower())
    return found


def new_topics(exam):
    """The topics of the exam's successor, such as {"4.5": "identity and access"}, or {}."""
    page = NEXT.get(exam)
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
    windows = boxes[0][0] if "+windows" in boxes[0][4] else None  # then its cases are clicks, not commands
    need(all("+windows" not in b[4] for b in boxes[1:]), "a machine with Windows must be the first, and the only one")
    cisco = [b for b in boxes if "+cisco" in b[4]]
    most = MOST_MACHINES + (len(cisco) == 2)  # a router and a switch together leave too few computers
    need(len(boxes) <= most, f"{len(boxes)} machines; the most is {most}")
    need(all(b[2] <= MOST_CISCO for b in cisco), f"a Cisco machine gets at most {MOST_CISCO} MB")
    need(not cisco or (lab / "files/switch.py").read_bytes() == (SKILL / "assets/cisco/switch.py").read_bytes(), "files/switch.py differs from the skill's version")
    memory = sum(b[2] for b in boxes if b[0] != windows and b not in cisco)
    need(memory <= MOST_MEMORY and (not windows or boxes[0][2] <= MOST_WINDOWS), f"{memory} MB of memory; the most is {MOST_MEMORY}, and {MOST_WINDOWS} for Windows")
    addresses = [a for b in boxes for a in b[3].values()]
    need(len(addresses) == len(set(addresses)), "two machines have the same address")
    for a in addresses:
        need(ipaddress.ip_address(a).is_private, f"{a} is a real internet address")

    # Labs of two courses can run at the same time, and lab.sh knows them by the folder's name.
    nets = {a.rpartition(".")[0] for a in addresses}
    for other in lab.parent.parent.glob("*/*/machines"):
        if other.parent != lab and (other.parent / "lab.sh").is_file():
            need(other.parent.name != lab.name, f"{other.parent} has the same name; choose another")
            both = nets & {a.rpartition(".")[0] for b in machines(other.parent) for a in b[3].values()}
            need(not both, f"{other.parent} uses the same network: {', '.join(sorted(both))}.x")

    build = (lab / "Dockerfile").read_text()
    stages = dict(reversed(m) for m in re.findall(r"^FROM (\S+) AS (\S+)$", build, re.M))
    need(len(stages) == len(re.findall(r"^FROM ", build, re.M)), "each FROM in the Dockerfile needs a name: FROM ... AS ...")
    for image in {b[1] for b in boxes}:
        need(image in stages, f"the Dockerfile has no target called {image}")
    for start in set(stages.values()) - set(stages):
        need("@sha256:" in start, f"{start} isn't pinned with @sha256:")

    cases = sorted((lab / "cases").iterdir(), key=lambda c: int(c.name.split("-")[0]))
    need([int(c.name.split("-")[0]) for c in cases] == list(range(1, len(cases) + 1)), "the cases aren't numbered 1, 2, 3")
    exam = json.loads((kit / "hub.json").read_text()).get("exam") if kit else None
    known, new = topics(kit) if kit else {}, new_topics(exam)
    if new and any(other.parent != lab for other in lab.parent.glob(lab.name.split("-")[0] + "-*/reading.md")):
        need(not (lab / "reading.md").exists(), "another lab of this chapter has the reading.md already")
    elif new:
        check_reading(lab, new, need)
    elif kit:
        need(not (lab / "reading.md").exists(), "reading.md is only for an exam that has a successor; remove it")
    if exam and not known:
        notes.append("the kit has no list of exam topics (objectives.md); check the objectives: lines against the official list")
    readme = (lab / "README.md").read_text()
    for case in cases:
        text = (case / "case.md").read_text()
        say = lambda ok, words: need(ok, f"{case.name}: {words}")
        for file in ["check.sh", "solve.sh"] + ["play.txt"] * (not windows):
            say((case / file).is_file(), f"{file} is missing")
        say(re.findall(r"^## (.+)$", text, re.M) == PARTS, "the parts must be " + ", ".join(PARTS))
        hints = re.findall(r"^(\d+)\. (?:Task (\d+): )?(.*)$", text.split("## Hints")[-1].split("## ")[0], re.M)
        say(len(hints) >= 2 and [n for n, *_ in hints] == [str(n + 1) for n in range(len(hints))], "needs at least two hints, numbered from 1")
        steps = re.findall(r"^\d+\. (.+)$", text.split("## Your job")[-1].split("\n## ")[0], re.M)
        helped = [int(task or 0) for _, task, _ in hints]
        say(helped == sorted(helped) and all(0 < task <= len(steps) for task in helped), "every hint must say its task, in the order of the tasks, as in: 1. Task 2: ...")
        command = re.compile(r": `[^`]+`$")
        alone = [n for n, step in enumerate(steps, 1) if not command.search(step)]
        only = [n for n in alone if n not in helped or any(int(task or 0) == n and command.search(words) for _, task, words in hints)]
        say(windows or not only, f"a task needs its full command at the end, after a colon, and not only in a hint: {only}. If it only asks to think, give it a hint without a command")
        # The learner sees a command only after a click, so the text must say which program it is.
        for n, step in enumerate(steps, 1):
            whole = command.search(step)
            words = re.sub(r"^(\w+=\S+ )+", "", whole[0][3:-1]).split() if whole else []
            if len(words) > 1 and re.fullmatch(r"[a-z][\w-]*", words[0]) and words[0] not in ("for", "return") and words[1] != "=":
                before = step[:whole.start()]
                say(f"`{words[0]}" in before or re.search(r"[Aa]s in task \d|[Ss]till as |in the same way|once more|[Tt]ry |same ", before),
                    f"task {n} must name its program, {words[0]}, because its command stays hidden until the learner asks for it")
            if whole and " " in whole[0][3:-1] and "./lab.sh" not in whole[0]:
                say(not re.search(r"\b(type|write|use|add) (this|the following)\b|\bfor example$", step[:whole.start()], re.I),
                    f"task {n} points at something that stays hidden until the learner asks for it: name its parts, or say that they may choose")
        found = re.split(r"^### ", text.partition("\n## Ways\n")[2], flags=re.M)[1:]
        say(len(found) >= 2, "Ways needs at least two ways to do it, each with its name after ###")
        for way in found:
            name, *rest = re.split(r"\n\s*\n", way.strip())
            lines = rest[1].splitlines() if len(rest) == 2 else []
            say(lines and re.match(r"- On (\*\*\w+\*\*|your own computer), ", lines[0]) and all(l.startswith("- ") for l in lines) and re.search(r": `[^`]+`$", rest[1], re.M),
                f"the way '{name}' needs a line that says when to use it, and then a list with its commands. The first one says where: - On **pc**, ...")
        recording = re.search(r"^recording: (\S+) \S+$", text, re.M)
        say(recording[1] in {b[0] for b in boxes} if recording else ".pcap" not in text and "\nrecording:" not in text,
            "a case with a recording needs a line for Wireshark with the machine and the file, such as 'recording: client wire.pcap'")
        title = re.search(r"^# (.+)$", text, re.M)
        say(title and f"| {case.name.split('-')[0]}. {title[1]} |" in readme, "its title isn't in the table of README.md, as | 1. Title |")
        say(all("Ctrl+X" in " ".join(steps[n:n + 3]) for n, step in enumerate(steps) if re.search(r"`[^`]*\bnano ", step)) and (not re.search(r"`[^`]*\bnano ", text) or "Ctrl+X" in text), "nano is used, but not how to save and leave it: Ctrl+O and Enter, then Ctrl+X")
        say(not windows or steps[0].endswith(": `./lab.sh screen`"), "the first task opens Windows, and ends with `./lab.sh screen`")
        say(steps and [n for n, step in enumerate(steps) if "`./lab.sh check" in step] == [len(steps) - 1] and steps[-1].endswith("`"), "only the last step of Your job must be the check, and end with its command")
        # A lab about a subject has no chapter and no exam. Its cases name a public page instead.
        source = re.search(r"^source: (.+)$", text, re.M)
        for field in ["**In a real job:**"] + ["**On the exam:**"] * bool(exam or not (kit or source)):
            say(field in text, f"has no {field}")
        if source and not kit:
            say(re.fullmatch(r"https://[^\s/]+\.[^\s]+", source[1]), "source: must be the address of a public page, https://...")
            say(source[1] in text.partition("\n## Afterwards\n")[2], "must link its source under Afterwards")
            say(not re.search(r"^(sections|objectives|new exam): ", text, re.M), "has a source: line, so leave out sections:, objectives: and new exam:")
            continue
        sections = re.search(r"^sections: (.+)$", text, re.M)
        objectives = re.search(r"^objectives: (.+)$", text, re.M)
        say(sections, "needs a sections: line")
        say(objectives or (kit and not exam), "needs an objectives: line")
        if new:
            later = re.search(r"^new exam: (.+)$", text, re.M)
            say(later and set(later[1].split(", ")) <= set(new), "needs a line 'new exam: 4.5' with topics that exist")
        if not kit:
            continue
        for section in sections[1].split(", ") if sections else []:
            state = kit / f"Chapter-{int(section.split('.')[0]):02}" / section / "state.json"
            say(state.is_file() and json.loads(state.read_text())["status"] == "ready", f"section {section} isn't ready in the kit")
        for objective in objectives[1].split("; ") if objectives and known else []:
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
