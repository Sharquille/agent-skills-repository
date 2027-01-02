"""The page for all chapter labs. page.sh starts it; it needs only Python itself.

It listens on this computer only. It reads the labs next to it, and the only
programs it starts are their lab.sh files, with one of the ACTIONS below, and on a
Mac the Terminal, on one of the lab's machines. It also closes those Terminal windows
when nobody uses them any more, and never another one. lab.sh itself can open Wireshark, and
the screen of a Windows machine in the browser.
"""
import json, os, re, shlex, signal, subprocess, sys, tempfile, threading, time, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
LABS = HERE.parent
FILES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"), "/page.js": ("page.js", "text/javascript"),
         "/subnets.js": ("subnets.js", "text/javascript"), "/exam.js": ("exam.js", "text/javascript"), "/timed.js": ("timed.js", "text/javascript"), "/practice.js": ("practice.js", "text/javascript"),
         **{f"/fonts/{name}.woff2": (f"fonts/{name}.woff2", "font/woff2") for name in ("newsreader", "newsreader-italic", "karla", "jetbrainsmono")}}
ACTIONS = {"case": 300, "hint": 30, "show": 30, "check": 90, "stop": 60, "where": 20, "wireshark": 60, "screen": 60}  # seconds each may take
FIRST = int(os.environ.get("LABS_PORT", 8111))  # the tests use their own, so they never answer a page that is open
PORTS = range(FIRST, FIRST + 9)
IDLE = int(os.environ.get("LABS_IDLE", 8 * 3600))  # like the labs: nobody uses it, so it stops
SERVER = f"LAB_SERVER={os.environ['LAB_SERVER']} " if os.environ.get("LAB_SERVER") else ""  # so that every command says it too
PROGRESS = ["open", "hints", "started", "solved", "needed", "times"]  # after the case's number, see note() in lab.sh

# The end of the script in each Terminal window. The Terminal keeps a window open when its shell
# has ended, so the window closes itself. That needs no permission, and only works from inside it.
CLOSE = """
"${SHELL:-/bin/zsh}" -l
this=$(osascript -e "tell application \\"Terminal\\" to id of every window whose tty of tab 1 is \\"$(tty)\\"")
(
	trap '' HUP
	for try in 1 2 3 4 5 6 7 8 9; do
		sleep 0.5
		kill -0 $PPID || { osascript -e "tell application \\"Terminal\\" to if (count tabs of window id $this) is 1 then close window id $this"; break; }
	done
) </dev/null >/dev/null 2>&1 &
"""

used = time.monotonic()
busy = {}  # one thing at a time in each lab
guard = threading.Lock()


def labs():
    return sorted((f.parent for f in LABS.glob("*/lab.sh")), key=lambda lab: lab.name)


def parts(text):
    """A page's title and its ## parts."""
    head, *rest = re.split(r"^## ", text, flags=re.M)
    title = re.search(r"^# (.+)$", head, re.M)
    return title[1] if title else "", head, {p.partition("\n")[0].strip(): p.partition("\n")[2].strip() for p in rest}


def progress(lab):
    file, found = lab / ".progress", {}
    for line in file.read_text().splitlines() if file.is_file() else []:
        words = line.split()
        if len(words) == 7 and all(w.isdigit() for w in words[:2] + words[3:]) and re.fullmatch(r"c?\d+(,c?\d+)*", words[2]):
            found[int(words[0])] = {**dict(zip(PROGRESS, (int(w) if w.isdigit() else 0 for w in words[1:]))), "hints": [n for n in words[2].split(",") if n != "0"]}
    return found


def kept(lab, right=(), missed=()):
    """What .progress doesn't say: the cases that were solved without help at least once, and for
    each word in how many rounds it was right at the first try, and whether it was missed the last time."""
    file, done = lab / ".progress.page", progress(lab)
    with guard:
        try:
            old = json.loads(file.read_text())
        except (OSError, ValueError):
            old = {"alone": [], "words": {}}
        alone = {n for n, one in done.items() if n in old["alone"] or one["times"] and not one["needed"]}
        words = {**old["words"], **{w: [old["words"].get(w, [0])[0] + (w in right), int(w in missed)] for w in [*right, *missed]}}
        new = {"alone": sorted(alone), "words": words}
        if new != old:
            fresh = lab / ".progress.page.new"
            fresh.write_text(json.dumps(new))
            fresh.replace(file)
    return new


def case(lab, folder, done):
    title, head, part = parts((folder / "case.md").read_text())
    number = int(folder.name.split("-")[0])
    state = done.get(number, {**dict.fromkeys(PROGRESS, 0), "hints": []})
    command = SERVER + str(lab / "lab.sh").replace(str(Path.home()), "~", 1)
    say = lambda name: part.get(name, "").replace("./lab.sh", command)
    job = say("Your job").replace("in this window", "in the Terminal")
    # Each hint belongs to a task. The page gets the text of those that the learner asked for.
    hints = [{"task": int(h[2]), "text": h[3].strip() if h[1] in state["hints"] else ""} for h in re.finditer(r"^(\d+)\. Task (\d+): (.*(?:\n(?!\d+\. ).*)*)", say("Hints"), re.M)]
    # Every case has numbered steps, and the last one is the check, for which the page has a button.
    steps = [" ".join(s.split()) for s in re.findall(r"^\d+\. (.+)$", job, re.M)]
    brief = "\n\n".join(p for p in re.split(r"\n\s*\n", re.sub(r"^\d+\. .+$", "\n", job, flags=re.M)) if p.strip())
    last = re.match(r"(.*?):? `[^`]*lab\.sh check ?([^`]*)`$", steps[-1]) if steps else None
    if last:
        steps[-1] = re.sub(f",? in place of {re.escape(last[2])}$", "", last[1]) + "."
    # A command that the learner should try alone first stays here until they ask for it, see show in lab.sh.
    hidden = []
    for n, step in enumerate(steps, 1):
        whole = re.search(r": `([^`]+ [^`]*)`$", step)
        if whole and not whole[1].startswith(command) and f"c{n}" not in state["hints"]:
            hidden.append(n)
            steps[n - 1] = re.sub(r",? in place of [A-Z]+( and [A-Z]+)?", "", step[:whole.start()])
            steps[n - 1] += "?" if re.search(r"(^|[.?!] )(What|Which|Whose|Who|Where|Why|How|Do|Does|Did|Is|Are|Has) [^.?!]*$", steps[n - 1]) else "."
    notes = re.search(r"^sections: (.+)$", head, re.M)
    page = {**state, "number": number, "title": title, "complaint": say("Complaint"), "brief": brief, "steps": steps, "hidden": hidden, "asks": last[2] if last else "", "notes": notes[1] if notes else "",
            "hints": hints, "recording": bool(re.search(r"^recording: ", head, re.M))}
    if state["times"]:  # what the case was about would give it away before that
        topics = re.search(r"^objectives: (.+)$", head, re.M)
        page["topics"] = topics[1].split("; ") if topics else []
    if state["times"] and not state["open"]:
        page["afterwards"] = say("Afterwards")
        page["ways"] = []
        for way in re.split(r"^### ", say("Ways"), flags=re.M)[1:]:  # its name, when to use it, and its commands
            name, when, commands = (part.strip() for part in re.split(r"\n\s*\n", way, maxsplit=2))
            page["ways"].append({"name": name, "when": when, "steps": re.findall(r"^- (.+)$", commands, re.M)})
    return page


def match(lab):
    """The words of this chapter and what they mean, one per line: - **Word**: meaning"""
    file = lab / "match.md"
    return re.findall(r"^- \*\*(.+?)\*\*: (.+)$", file.read_text(), re.M) if file.is_file() else []


def exam(name="exam.json"):
    """The tasks in the style of an exam, for the whole course. They need no machines."""
    try:
        return json.loads((LABS / name).read_text())
    except (OSError, ValueError):
        return None


def everything():
    found, tasks = [], exam()
    following = not tasks or tasks.get("next", True)  # exam.json can say that the next exam is no subject here
    for lab in labs():
        title, head, _ = parts((lab / "README.md").read_text())
        done = progress(lab)
        folders = [f.parent for f in lab.glob("cases/*/case.md")]
        machines = lab / "Dockerfile"
        about = [line for line in head.splitlines() if line and not line.startswith("#")]
        found.append({"name": lab.name, "title": title, "about": about[0] if about else "", "reading": following and (lab / "reading.md").is_file(), "match": match(lab), "kept": kept(lab),
                      "subnets": (lab / "subnets.md").read_text() if (lab / "subnets.md").is_file() else "",
                      "cisco": (lab / "files/switch.py").is_file(),
                      "manuals": re.findall(r"\b(?:mandoc|git-doc|openssl-doc)\b", machines.read_text()) if machines.is_file() else [],
                      "cases": [case(lab, f, done) for f in sorted(folders, key=lambda f: int(f.name.split("-")[0]))]})
    timed = exam("practice-exam.json")  # the page asks for its questions only when they are needed
    readme = LABS / "README.md"
    return {"title": parts(readme.read_text())[0] if readme.is_file() else LABS.name, "labs": found, "exam": tasks, "practice": timed and {"minutes": timed["minutes"], "count": len(timed["tasks"]) + len(timed["questions"])}, "terminal": sys.platform == "darwin",
            "version": max((HERE / name).stat().st_mtime for name, _ in FILES.values()),  # a tab that is still open loads a newer page by itself
            "start": SERVER + str(LABS / "page.sh").replace(str(Path.home()), "~", 1)}


def run(lab, action, value):
    """Runs lab.sh and gives back what it said. It gets no keyboard, and is ended if it takes too long."""
    words = [str(lab / "lab.sh"), action] + ([value] if value else [])
    with subprocess.Popen(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True) as child:
        try:
            said = child.communicate(timeout=ACTIONS[action])[0]
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate()
            return {"ok": False, "said": "That took too long, so I stopped waiting. Is the server on?", "checks": []}
    said = said.decode(errors="replace")[-4000:]
    checks = [{"ok": m[1] == "ok", "words": m[2]} for m in re.finditer(r"^  (ok|not yet) +(.+?)\r?$", said, re.M)]
    return {"ok": child.returncode == 0, "said": said.strip(), "checks": checks}


def terminal(lab, machine):
    """Opens a new Terminal window on that machine. After `exit`, the learner is back on the Mac in it."""
    file, path = tempfile.mkstemp(prefix=f"lab-window-{FIRST}-", suffix=".command")  # the number tells tidy() which are its own
    server = f"export LAB_SERVER={shlex.quote(os.environ['LAB_SERVER'])}\n" if SERVER else ""  # a new window doesn't know it
    with os.fdopen(file, "w") as script:
        script.write(f'#!/bin/sh\nrm -f "$0"\ncd\nclear\n{server}{shlex.quote(str(lab / "lab.sh"))} shell {machine}{CLOSE}')
    os.chmod(path, 0o700)
    done = subprocess.run(["open", "-a", "Terminal", path], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20)
    return {"ok": done.returncode == 0, "said": done.stderr.strip() or "The Terminal is open.", "checks": []}


def tidy():
    """Ends the shell in each window of terminal() that is back at the Mac and has nothing running. Then the window closes itself."""
    old = None
    for _ in range(10):  # the machine has only just gone, so a window may need a moment to get back
        said = subprocess.run(["ps", "-xwwo", "pid=,ppid=,command="], capture_output=True, text=True, errors="replace").stdout
        programs = [line.split(None, 2) for line in said.splitlines()]
        windows = {pid for pid, _, command in programs if re.fullmatch(rf"/bin/sh .*/lab-window-{FIRST}-\w+\.command", command)}
        old = windows if old is None else old & windows  # not one that was opened since
        if not old:
            return
        busy_ones = {parent for _, parent, _ in programs}
        for pid, parent, command in programs:
            if parent in old and pid not in busy_ones and re.fullmatch(r"\S+ -l", command):
                os.kill(int(pid), signal.SIGHUP)
        time.sleep(0.5)


class Page(BaseHTTPRequestHandler):
    timeout = 20  # for a browser that goes silent in the middle of a request

    def log_message(self, *_):
        pass

    def answer(self, body, kind="application/json", code=200):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        for name, value in {
            "Content-Type": kind + "; charset=utf-8", "Content-Length": len(body), "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src data:; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
        }.items():
            self.send_header(name, str(value))
        self.end_headers()
        self.wfile.write(body)

    def wrong(self, code, words):
        self.close_connection = True
        self.answer({"error": words}, code=code)

    def ours(self):
        """Another website must not reach this page through the learner's browser."""
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def lab(self, name):
        return next((lab for lab in labs() if lab.name == name), None)

    def do_GET(self):
        global used
        if not self.ours():
            return self.wrong(403, "This page is only for this computer.")
        url = urlparse(self.path)
        if url.path in FILES:
            used = time.monotonic()
            name, kind = FILES[url.path]
            return self.answer((HERE / name).read_bytes(), kind)
        if url.path == "/api/hello":
            return self.answer({"labs": str(LABS)})
        if url.path == "/api/labs":  # the page asks this every few seconds, so it doesn't count as use
            return self.answer(everything())
        if url.path == "/api/practice" and exam("practice-exam.json"):
            used = time.monotonic()
            return self.answer(exam("practice-exam.json"))
        if url.path == "/api/reading":
            lab = self.lab(parse_qs(url.query).get("lab", [""])[0])
            if lab and (lab / "reading.md").is_file():
                used = time.monotonic()
                return self.answer({"text": (lab / "reading.md").read_text()})
        self.wrong(404, "There is nothing here.")

    def do_POST(self):
        global used
        if not self.ours() or self.headers.get("Origin") != "http://" + self.headers["Host"]:
            return self.wrong(403, "This page is only for this computer.")
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or int(length) > 2000:
            return self.wrong(400, "That is too much.")
        try:
            asked = json.loads(self.rfile.read(int(length)))
            name, action, value = (str(asked.get(key, "")) for key in ("lab", "action", "value"))
        except (ValueError, AttributeError):
            return self.wrong(400, "I don't understand that.")
        if action != "where":  # the page asks that by itself, so it isn't use
            used = time.monotonic()
        if self.path == "/api/quit":
            if busy:
                return self.wrong(409, "A lab is still busy. Try again in a moment.")
            self.answer({"ok": True})
            return threading.Thread(target=self.server.shutdown).start()
        lab = self.lab(name)
        if self.path == "/api/words" and lab:  # a round of matching words, as it was at the first try
            right, missed, known = asked.get("right"), asked.get("missed"), [word for word, _ in match(lab)]
            if not (isinstance(right, list) and isinstance(missed, list) and all(word in known for word in right + missed)):
                return self.wrong(400, "That can't be right.")
            return self.answer(kept(lab, right, missed))
        if self.path == "/api/do" and lab and action == "terminal" and sys.platform == "darwin":
            if value not in re.findall(r"^([a-z][a-z0-9-]*)\s", (lab / "machines").read_text(), re.M):
                return self.wrong(400, "This lab has no such machine.")
            return self.answer(terminal(lab, value))
        if self.path != "/api/do" or not lab or action not in ACTIONS:
            return self.wrong(404, "There is nothing here.")
        value = value.strip() if action in ("case", "check", "hint", "show") else ""
        if len(value) > 100 or not value.isprintable() or (action in ("hint", "show") and not re.fullmatch("[0-9]*", value)) or (action == "case" and not (value.isdecimal() and list(lab.glob(f"cases/{int(value)}-*/case.md")))):
            return self.wrong(400, "That can't be right.")
        if action == "where":  # it only looks, so it may happen beside something else
            return self.answer(run(lab, action, ""))
        if action in ("hint", "show", "check"):  # a page that is behind must not check another case
            started = {number: one["started"] for number, one in progress(lab).items()}
            if started and str(max(started, key=started.get)) != str(asked.get("case")):
                return self.wrong(409, "Another case of this lab was started. Open that one, or start this one again.")
        with guard:
            if name in busy:
                return self.wrong(409, "This lab is still busy. Try again in a moment.")
            busy[name] = action
        try:
            said = run(lab, action, value)
        finally:
            del busy[name]
        if action in ("case", "stop") and said["ok"] and sys.platform == "darwin":
            threading.Thread(target=tidy, daemon=True).start()
        self.answer(said)


def newest():
    """When the learner last did something in the Terminal."""
    return max((f.stat().st_mtime for f in LABS.glob("*/.progress")), default=0)


def serve(port):
    server = ThreadingHTTPServer(("127.0.0.1", port), Page)
    server.daemon_threads = True

    def watch():
        global used
        seen = newest()
        while True:
            time.sleep(min(30, IDLE / 4))
            now = newest()
            if now != seen:
                seen, used = now, time.monotonic()
            if not busy and time.monotonic() - used > IDLE:
                return server.shutdown()

    threading.Thread(target=watch, daemon=True).start()
    server.serve_forever()


def ask(port, path, data=None):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data, {"Origin": f"http://127.0.0.1:{port}"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=2) as said:
            return json.load(said)
    except (OSError, ValueError):
        return None


def ours(port):
    """Another course may have its own page, at another port."""
    return (ask(port, "/api/hello") or {}).get("labs") == str(LABS)


def main(words):
    if words[:1] == ["serve"]:
        return serve(int(words[1]))
    port = next(filter(ours, PORTS), None)
    if words == ["stop"]:
        if port and not ask(port, "/api/quit", b"{}"):
            raise SystemExit("A lab is still busy. Try again in a moment.")
        return print("The page has stopped. Labs that are on stay on." if port else "The page isn't running.")
    if words not in ([], ["--no-open"]):
        raise SystemExit("Type page.sh to open the page, or page.sh stop to stop it.")
    log = HERE / ".log"
    for port in [port] if port else PORTS:
        if ours(port):
            break
        with log.open("w") as out:
            child = subprocess.Popen([sys.executable, __file__, "serve", str(port)], stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True)
        for _ in range(100):
            if child.poll() is not None or ours(port):
                break
            time.sleep(0.05)
        if ours(port):
            break
        child.kill()  # another program has this port, so try the next one
    else:
        raise SystemExit("The page doesn't start:\n" + log.read_text()[-1000:])
    print(f"The page is at http://127.0.0.1:{port}\nIt stops by itself after 8 hours without use. To stop it now, add: stop")
    if not words:
        webbrowser.open(f"http://127.0.0.1:{port}")


if __name__ == "__main__":
    main(sys.argv[1:])
