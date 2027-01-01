#!/usr/bin/env python3
"""Plays a lab the way a learner does: play.py <lab folder> [case]

Each case has a play.txt with what the learner types and what must then appear. This
types it in a real terminal, on a copy of the lab, so the learner's progress stays as it is.
It fails if a command isn't in case.md, because then the learner can't know it, and if a
command in case.md is never typed, because then nobody knows whether it works.

After that it does the case again in each of the Ways of case.md, and each must solve it. It
types their commands in order, on the machine that the text names: "On **pc**, ...", or "On
your own computer, ...". It skips a way if the learner's part above has typed all of it already.

Wireshark doesn't open. tshark, which comes with it, shows what the learner would see.

  > command        type it. {NAME} is something found earlier; case.md has NAME there
  & answer         answer a question, such as a password or y
  < pattern        the last output must match. (?P<NAME>...) keeps a part of it
  ! pattern        the last output must not match
  when pattern => NAME text     if the last output matches, NAME is that text from now on
  unless pattern => NAME text   the same, if it doesn't match
  screen command   for less and top: open it, look, and leave with q
  nano command | file      open the file in nano. Then, one per line:
    - pattern              delete the line that matches
    = pattern => text      put this text in its place
    + text                 add this line at the end
  work NAME = command      work something out on this computer, as the learner does in their head
  window name      go to another Terminal window
  run command      for a program that goes on by itself, such as tcpdump: type it, and don't wait
  stop             press Ctrl+C. After run, the last output is all that the program showed
  unplug           press Ctrl+], which ends the console cable of a Cisco machine
  minute           wait until the next full minute is over, for what cron must, or mustn't, start
  filter text      type this in Wireshark's filter bar, for the recording that was opened last
  known words      words in case.md that look like a command, but aren't one to type
  find pattern     for the Ways: keeps (?P<NAME>...) from any output that matches
  way name         what follows is that way, for one that needs more than typing its commands
"""
import fcntl, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time
from pathlib import Path

CISCO = r"(^|\n)\w+(\([\w-]+\))?[>#]|RETURN to get started[.!]|\[yes/no\]:|\[confirm\]|\]\?"  # its messages can come after the prompt
READY = re.compile(rf"(mac\$|[a-z][a-z0-9]*:\S*[#$]|assword: ?|sername: ?|\[y/n\]:?) ?$|({CISCO})\s*(\*\w{{3}} [^\n]*%[^\n]*(\n[^\n>#]+)*\s*)*$")
OPENED = re.compile(r"\n[^\n]*\S")  # something came after the command itself, so the program has the keys
TSHARK = shutil.which("tshark") or "/Applications/Wireshark.app/Contents/MacOS/tshark"
CODES = re.compile(r"\x1b\][^\x07]*\x07|\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[()][A-Z0-9]|\x1b[=>78]|[\x00\x07\x0e\x0f]")


class Window:
    def __init__(self, folder):
        self.child, self.file = pty.fork()
        if not self.child:
            signal.signal(signal.SIGINT, signal.SIG_DFL)  # a script started with & ignores Ctrl+C, and so would the learner's programs
            os.chdir(folder)
            os.execve("/bin/sh", ["sh"], {**os.environ, "PATH": f"{folder.parent}/bin:{os.environ['PATH']}", "PS1": "mac$ ", "TERM": "xterm", "HISTFILE": "/dev/null"})
        fcntl.ioctl(self.file, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 400, 0, 0))  # wide, so nothing wraps
        self.read(READY, 5)

    def read(self, until=None, most=90, quiet=1.0):
        """Reads until the pattern is at the end, or without one until nothing comes for a moment."""
        data, end, last = b"", time.time() + most, time.time()
        while time.time() < end:
            if select.select([self.file], [], [], 0.15)[0]:
                try: data += os.read(self.file, 65536)
                except OSError: break
                last = time.time()
            elif until and until.search(self.text(data)): return self.text(data)
            elif not until and time.time() - last > quiet: return self.text(data)
        if until: raise TimeoutError(self.text(data)[-600:])
        return self.text(data)

    def text(self, data): return CODES.sub("", data.decode(errors="replace")).replace("\r", "")
    def keys(self, keys): os.write(self.file, keys.encode())

    def type(self, line):
        self.keys(line + "\r")
        time.sleep(0.2)
        said = self.read(READY)
        first, _, rest = said.partition("\n")
        return said if not line and first.strip() else rest  # without the line itself


def commands(text):
    """The commands of the steps and hints: what stands alone at the end, or has a space in it."""
    text = re.sub(r"\n## (Complaint|Afterwards)\n.*?(?=\n## |\Z)", "", text, flags=re.S)
    found = re.findall(r": `([^`\n]+)`$", text, re.M)
    return dict.fromkeys(found + [c for c in re.findall(r"`([^`\n]+)`", text) if re.match(r"(\./|[a-z][\w.-]+ )", c)])


def ways(text, script):
    """What to type for each way, as lines of play.txt: [(name, lines, commands)]. No commands: it has its own lines."""
    first, *own = re.split(r"^way (.+)\n", script, flags=re.M)
    own = dict(zip(own[::2], own[1::2]))
    keys = set(re.findall(r"\?P<([A-Z]+)>", script)) | set(re.findall(r"^work ([A-Z]+) =", script, re.M))
    asks = re.search(r"lab\.sh check ([A-Z]+)`", text)
    check = ["window 1", "> ./lab.sh check" + (f" {{{asks[1]}}}" if asks else ""), "< Solved"]
    found = []
    for way in re.split(r"^### ", text.partition("\n## Ways\n")[2].partition("\n## ")[0], flags=re.M)[1:]:
        name, steps, lines = way.partition("\n")[0].strip(), re.findall(r"^- (.+)$", way, re.M), []
        commands = [(re.match(r"On (?:\*\*(\w+)\*\*|your own computer)", step), re.search(r": `([^`]+)`$", step)) for step in steps]
        same = [command[1] for _, command in commands if command]
        if name in own: lines, same = own.pop(name).splitlines(), []
        else:
            for machine, command in commands:
                if machine: lines += [f"window {machine[1] or 1}"]
                if command: lines += ["> " + re.sub(r"\b[A-Z]+\b", lambda m: "{%s}" % m[0] if m[0] in keys else m[0], command[1])]
        found.append((name, lines + check, same))
    if own: raise ValueError(f"play.txt has a way that case.md doesn't have: {', '.join(own)}")
    return first.splitlines(), found


def play(lab, case):
    text = (case / "case.md").read_text()
    script, others = ways(text, (case / "play.txt").read_text())
    machines = re.findall(r"^([a-z]\w*)\s", (lab / "machines").read_text(), re.M)
    finds = [line[5:] for line in script if line.startswith("find ")]
    windows, name, found, typed, sent, problems, said, edit, now = {}, "1", {}, set(), set(), [], "", None, ""
    quoted = set(re.findall(r"`([^`\n]+)`", text))

    def start():
        """The case from the beginning, with new windows."""
        nonlocal name, said, edit
        end()
        name, edit, windows["1"] = "1", None, Window(lab)
        said = windows["1"].type(f"./lab.sh case {case.name.split('-')[0]}")
    def end():
        for window in windows.values():
            for group in {os.tcgetpgrp(window.file), window.child}: os.killpg(group, signal.SIGKILL)  # a ssh that is still open too
            os.close(window.file); os.waitpid(window.child, 0)
        windows.clear()

    def fill(line): return re.sub(r"\{([A-Z]+)\}", lambda m: found.get(m[1], m[0]), line)
    def plain(line): return re.sub(r"\{([A-Z]+)\}", r"\1", line)
    def allowed(line):
        typed.add(plain(line))
        if not now: sent.update((plain(line), fill(line)))
        if plain(line) not in quoted | {"exit"}: problems.append(f"case.md never tells you to type: {plain(line)}")
        return fill(line)
    def lines():
        """The learner's part, and then each way that isn't the same as what was typed there."""
        yield from script
        for way, own, same in others:
            if not same or not sent.issuperset(same): yield from ["way " + way, *own]
    def close():
        nonlocal edit, said
        if edit is not None:
            window.keys("\x0f"); window.read(quiet=0.4)
            window.keys("\r"); window.read(quiet=0.4)
            window.keys("\x18"); said, edit = window.read(READY, 15), None

    try:
        start()
        for line in lines():
            if not line.strip() or line.startswith(("#", "find ")): continue
            what, _, rest = line.strip().partition(" ")
            window = windows[name]
            if edit is not None and what in "-=+":
                pattern, _, new = rest.partition(" => ")
                typed.add(plain(rest if what == "+" else new))
                at = len(edit) if what == "+" else next((n for n, l in enumerate(edit) if re.search(pattern, l)), None)
                if at is None: raise ValueError(f"no line in the file matches: {pattern}")
                window.keys("\x1b[1;5H"); window.keys("\x1b\\")  # to the first line
                window.read(quiet=0.3, most=2)
                for _ in range(at): window.keys("\x1b[B")
                if what != "+": window.keys("\x0b")
                if what != "-":
                    # A line keeps the spaces or tabs in front, as a learner would.
                    new = fill(rest if what == "+" else re.match(r"\s*", edit[at])[0] + new)
                    window.keys(new + "\r")
                    if not now: sent.add(new.strip())
                window.read(quiet=0.4, most=5)
                edit[at:at + (what != "+")] = [] if what == "-" else [new]
                continue
            close()
            if what == "way":
                if problems: break  # a fault in one makes the next ones fail too
                now = rest
                start()
            elif what == ">":
                said = window.type(allowed(rest))
                for pattern in finds if now else []:
                    match = re.search(pattern, said, re.M)
                    if match: found.update(match.groupdict())
            elif what == "&": said = window.type(fill(rest))
            elif what == "screen":
                window.keys(allowed(rest) + "\r"); said = window.read(OPENED, 30) + window.read()
                window.keys("q"); window.read(READY, 10)
            elif what == "nano":
                command, _, file = rest.rpartition(" | ")
                command = allowed(command)
                window.type("clear")
                edit = window.type(f"cat {file} 2>/dev/null").split("\n")[:-1]
                window.keys(command + "\r"); window.read(OPENED, 30); window.read()
            elif what == "<":
                match = re.search(fill(rest), said, re.M)
                if match: found.update({k: v for k, v in match.groupdict().items() if v})
                else: problems.append(f"expected: {fill(rest)}\n      but it said: {said.strip()[-500:]}")
            elif what == "!":
                if re.search(fill(rest), said, re.M): problems.append(f"should not appear: {fill(rest)}\n      in: {said.strip()[-300:]}")
            elif what == "work":
                key, _, command = rest.partition(" = ")
                found[key] = subprocess.run(["sh", "-c", fill(command)], capture_output=True, text=True, timeout=10).stdout.strip()
            elif what == "window":
                name = rest
                if name not in windows:
                    windows[name] = Window(lab)
                    if name in machines and "RETURN to get" in windows[name].type(f"./lab.sh shell {name}"): windows[name].type("")
            elif what in ("when", "unless"):
                pattern, _, new = rest.partition(" => ")
                if bool(re.search(fill(pattern), said, re.M)) == (what == "when"):
                    key, _, value = new.partition(" ")
                    found[key] = fill(value)
            elif what == "unplug": window.keys("\x1d"); said = window.read(READY, 15)
            elif what == "run": window.keys(allowed(rest) + "\r"); window.read(OPENED, 30)
            elif what == "stop": said = window.read(); window.keys("\x03"); said += window.read(READY, 15)  # first what is still coming
            elif what == "minute": time.sleep(64 - time.time() % 60)
            elif what == "filter":
                done = subprocess.run([TSHARK, "-r", lab.parent / "recording", "-V", "-Y", allowed(rest)], capture_output=True, text=True, timeout=30)
                said = done.stdout + done.stderr
            elif what == "known": typed.add(rest)
            else: raise ValueError(f"play.txt has a line I don't know: {line}")
        if not problems: now, problems = "", [f"nobody tried this command from case.md: {c}" for c in commands(text) if not any(c in t for t in typed | sent)]
    except (TimeoutError, ValueError, FileNotFoundError) as problem:
        problems.append(f"stuck at: {line.strip()}\n      {problem}")
    finally:
        end()
    return [f"in the way '{now}': {p}" if now else p for p in problems]


def main():
    if len(sys.argv) not in (2, 3): sys.exit(__doc__)
    source = Path(sys.argv[1]).resolve()
    where = subprocess.run([source / "lab.sh", "where"], capture_output=True, text=True).stdout
    if "are running" in where: sys.exit("Somebody is using this lab. Stop it first.")
    bad = 0
    with tempfile.TemporaryDirectory() as folder:
        lab = Path(folder) / source.name  # the same name, because the images and machines have it too
        shutil.copytree(source, lab, ignore=shutil.ignore_patterns(".progress*", ".now*", ".answer", ".lock"))
        fake = Path(folder) / "bin/open"  # lab.sh opens Wireshark with it, and a test must not
        fake.parent.mkdir()
        fake.write_text(f'#!/bin/sh\nexec cp "$3" "{folder}/recording"\n')
        fake.chmod(0o755)
        try:
            for case in sorted((lab / "cases").glob(f"{sys.argv[2]}-*" if len(sys.argv) == 3 else "*")):
                problems = play(lab, case) if (case / "play.txt").exists() else ["there is no play.txt"]
                print(f"{'WRONG' if problems else 'fine '}  {source.name} {case.name}", *(f"  - {p}" for p in problems), sep="\n", flush=True)
                bad += bool(problems)
        finally:
            subprocess.run([lab / "lab.sh", "stop"], capture_output=True)
    sys.exit(bool(bad))


main()
