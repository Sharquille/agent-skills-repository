"""Tests for the page of all labs: python3 tests/test_page.py (needs no Docker)."""
import json, os, shutil, subprocess, sys, tempfile, time, unittest, urllib.error, urllib.request
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "assets/page"
CASE = """# The door

sections: 1.1
objectives: 4.5 Rules
new exam: 4.1

## Complaint

"It is open."

## Your job

Doors can be shut.

1. Look, in this window: `./lab.sh shell door`
2. Give the number, in place of NUMBER: `./lab.sh check NUMBER`

## Hints

1. Task 1: First hint.
2. Task 2: Second hint: `ls`

## Afterwards

THE CAUSE

## Ways

### By hand

When it is **one** door.

- On **door**, look: `ls -l`
- Then shut it: `./lab.sh shell door`

### ALL DOORS

When there are many.

- On **door**: `shut *`
"""
FAKE = """#!/bin/sh
cd "$(dirname "$0")"
printf '%s\\n' "$@" >said
case $1 in
check) [ "$2" = 7 ] && echo "  ok       It is shut" || { echo "  not yet  It is shut"; exit 1; } ;;
hint) sleep 1 ;;
esac
"""


class PageTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.folder)
        shutil.copytree(PAGE, self.folder, dirs_exist_ok=True)
        self.lab = self.folder / "ch01-door"
        (self.lab / "cases/1-the-door").mkdir(parents=True)
        (self.lab / "cases/1-the-door/case.md").write_text(CASE)
        (self.lab / "README.md").write_text("# Chapter 1: doors\n\nAfter this you can shut one.\n")
        (self.lab / "lab.sh").write_text(FAKE)
        (self.lab / "lab.sh").chmod(0o755)
        self.start()

    def start(self, **more):
        said = self.page("--no-open", **more)
        self.address = said.split("http://")[1].split()[0]
        self.addCleanup(self.page, "stop")

    def page(self, *words, **more):
        return subprocess.run([self.folder / "page.sh", *words], capture_output=True, text=True, check=True, timeout=20, env={**os.environ, "LABS_PORT": "8191", **more}).stdout

    def ask(self, path, data=None, **headers):
        """The answer as (code, body)."""
        body = data if isinstance(data, (bytes, type(None))) else json.dumps(data).encode()
        request = urllib.request.Request(f"http://{self.address}{path}", body, {"Origin": f"http://{self.address}", **headers})
        try:
            with urllib.request.urlopen(request, timeout=10) as said:
                return said.status, said.read()
        except urllib.error.HTTPError as said:
            with said:
                return said.code, said.read()

    def do(self, action, value="", lab="ch01-door", case="1", **headers):
        code, body = self.ask("/api/do", {"lab": lab, "action": action, "value": value, "case": case}, **headers)
        return code, json.loads(body)

    def case(self):
        return json.loads(self.ask("/api/labs")[1])["labs"][0]["cases"][0]

    def test_shows_nothing_too_early(self):
        everything = self.ask("/api/labs")[1].decode()
        for secret in ("THE CAUSE", "First hint", "4.5 Rules", "By hand", "ALL DOORS", "ls -l"):
            self.assertNotIn(secret, everything)
        case = self.case()
        self.assertEqual((case["asks"], case["hints"]), ("NUMBER", [{"task": 1, "text": ""}, {"task": 2, "text": ""}]))
        self.assertEqual(case["steps"], [f"Look, in the Terminal: `{self.lab}/lab.sh shell door`", "Give the number."])
        self.assertEqual((case["brief"], case["notes"]), ("Doors can be shut.", "1.1"))

        (self.lab / ".progress").write_text("1 1 1 100 0 0 0\n")
        self.assertEqual(self.case()["hints"], [{"task": 1, "text": "First hint."}, {"task": 2, "text": ""}])
        (self.lab / ".progress").write_text("1 1 2 100 0 0 0\n")  # only the one for the second task
        self.assertEqual([hint["text"] for hint in self.case()["hints"]], ["", "Second hint: `ls`"])
        (self.lab / ".progress").write_text("1 1 2,1 100 0 0 0\n")
        self.assertEqual([hint["text"] for hint in self.case()["hints"]], ["First hint.", "Second hint: `ls`"])
        self.assertNotIn("afterwards", self.case())
        self.assertTrue(self.do("hint", "2")[1]["ok"])
        self.assertEqual((self.lab / "said").read_text(), "hint\n2\n")  # it asks for that task
        (self.lab / ".progress").write_text("1 0 1 100 200 1 1\nnonsense\n")
        self.assertEqual((self.case()["afterwards"], self.case()["topics"]), ("THE CAUSE", ["4.5 Rules"]))
        self.assertEqual(self.case()["ways"], [{"name": "By hand", "when": "When it is **one** door.", "steps": ["On **door**, look: `ls -l`", f"Then shut it: `{self.lab}/lab.sh shell door`"]},
                                               {"name": "ALL DOORS", "when": "When there are many.", "steps": ["On **door**: `shut *`"]}])
        (self.lab / ".progress").write_text("1 1 0 300 200 1 1\n")  # the learner plays it again
        self.assertNotIn("afterwards", self.case())
        self.assertNotIn("ways", self.case())

    def test_keeps_a_command_back_until_the_learner_asks(self):
        file = self.lab / "cases/1-the-door/case.md"
        file.write_text(CASE.replace("2. Give the number, in", "2. Shut it with `shut`, and its name in place of NAME: `shut -v NAME`\n3. Look at the `lamp`: `lamp`\n4. Give the number, in"))
        shutil.copy(PAGE.parent / "template/lab.sh", self.lab / "lab.sh")
        (self.lab / "machines").write_text("door door 16 lan=10.1.0.10\n")
        bin = self.folder / "bin"
        bin.mkdir()
        (bin / "docker").write_text("#!/bin/sh\n")
        (bin / "docker").chmod(0o755)
        self.page("stop")
        self.start(PATH=f"{bin}:/usr/bin:/bin:/usr/sbin:/sbin", PYTHON=sys.executable)
        (self.lab / ".progress").write_text("1 1 0 100 0 0 0\n")
        (self.lab / ".now").write_text("1 0\n")
        self.assertNotIn("shut -v", self.ask("/api/labs")[1].decode())
        self.assertEqual((self.case()["hidden"], self.case()["steps"][1:3]), ([2], ["Shut it with `shut`, and its name.", "Look at the `lamp`: `lamp`"]))
        self.assertFalse(self.do("show", "1")[1]["ok"])  # that one isn't hidden
        self.assertFalse(self.do("show", "")[1]["ok"])
        self.assertEqual(self.do("show", "x")[0], 400)
        for _ in range(2):  # twice is still one time help
            said = self.do("show", "2")[1]
            self.assertIn("in place of NAME:\n     shut -v NAME", said["said"])
            self.assertEqual((self.lab / ".progress").read_text(), "1 1 c2 100 0 0 0\n")
        self.assertEqual((self.case()["hidden"], self.case()["steps"][1]), ([], "Shut it with `shut`, and its name in place of NAME: `shut -v NAME`"))
        self.assertTrue(self.do("hint", "1")[1]["ok"])
        self.assertEqual((self.lab / ".progress").read_text(), "1 1 c2,1 100 0 0 0\n")
        self.assertEqual(self.case()["hints"][0]["text"], "First hint.")

    def test_tells_a_tab_that_the_page_is_newer(self):
        version = lambda: json.loads(self.ask("/api/labs")[1])["version"]
        old = version()
        self.assertEqual(version(), old)
        os.utime(self.folder / "page/page.js", (old + 9, old + 9))
        self.assertNotEqual(version(), old)

    def test_says_when_the_machines_have_manuals(self):
        manuals = lambda: json.loads(self.ask("/api/labs")[1])["labs"][0]["manuals"]
        self.assertEqual(manuals(), [])
        (self.lab / "Dockerfile").write_text("FROM alpine\nRUN apk add nano\n")
        self.assertEqual(manuals(), [])
        shutil.copy(PAGE.parent / "template/Dockerfile", self.lab)
        self.assertIn("mandoc", manuals())
        with (self.lab / "Dockerfile").open("a") as file:
            file.write("RUN apk add git-doc\n")
        self.assertIn("git-doc", manuals())  # so the page shows how to look up a command of two words

    def test_finds_the_words_to_match(self):
        self.assertEqual(json.loads(self.ask("/api/labs")[1])["labs"][0]["match"], [])
        (self.lab / "match.md").write_text("# Words\n\n- **Lock**: keeps a door shut\n- **Hinge**: lets it `turn`\n")
        self.assertEqual(json.loads(self.ask("/api/labs")[1])["labs"][0]["match"], [["Lock", "keeps a door shut"], ["Hinge", "lets it `turn`"]])

    def test_remembers_words_and_cases_done_without_help(self):
        (self.lab / "match.md").write_text("- **Lock**: keeps a door shut\n- **Hinge**: lets it turn\n")
        kept = lambda: json.loads(self.ask("/api/labs")[1])["labs"][0]["kept"]
        play = lambda right, missed: self.ask("/api/words", {"lab": "ch01-door", "right": right, "missed": missed})[0]
        self.assertEqual(kept(), {"alone": [], "words": {}})
        self.assertFalse((self.lab / ".progress.page").exists())  # looking writes nothing
        self.assertEqual((play(["Lock"], ["Hinge"]), play(["Lock", "Hinge"], [])), (200, 200))
        self.assertEqual(kept()["words"], {"Lock": [2, 0], "Hinge": [1, 0]})
        play([], ["Lock"])
        self.assertEqual(kept()["words"]["Lock"], [2, 1])  # it was right in two rounds, and comes back first
        for right in (["Window"], "Lock", None, [["Lock"]]):
            self.assertEqual(play(right, []), 400)

        (self.lab / ".progress").write_text("1 0 3 100 200 1 1\n")
        self.assertEqual(kept()["alone"], [])
        (self.lab / ".progress").write_text("1 0 0 300 400 0 2\n")
        self.assertEqual(kept()["alone"], [1])
        (self.lab / ".progress").write_text("1 0 3 500 600 1 3\n")  # with help this time: once is enough
        self.assertEqual((kept()["alone"], kept()["words"]["Hinge"]), ([1], [1, 0]))
        (self.lab / ".progress").unlink()  # the learner starts afresh
        self.assertEqual(kept()["alone"], [])

    def test_has_subnets_to_practise_where_the_lab_explains_them(self):
        self.assertEqual(json.loads(self.ask("/api/labs")[1])["labs"][0]["subnets"], "")
        (self.lab / "subnets.md").write_text("# Practise subnets\n\nCount in steps.\n")
        self.assertIn("Count in steps.", json.loads(self.ask("/api/labs")[1])["labs"][0]["subnets"])

    def test_sends_the_practice_exam_only_when_asked(self):
        self.assertEqual((self.ask("/api/practice")[0], json.loads(self.ask("/api/labs")[1])["practice"]), (404, None))
        example = (PAGE.parent / "practice-exam.json").read_text()
        (self.folder / "practice-exam.json").write_text(example)
        self.assertEqual(json.loads(self.ask("/api/labs")[1])["practice"], {"minutes": 5, "count": 4})
        self.assertEqual(json.loads(self.ask("/api/practice")[1]), json.loads(example))
        for name in ("timed.js", "practice.js"):
            self.assertEqual(self.ask("/" + name)[0], 200)

    def test_has_exam_tasks_and_can_leave_the_next_exam_out(self):
        (self.lab / "reading.md").write_text("# The next exam\n")
        said = json.loads(self.ask("/api/labs")[1])
        self.assertEqual((said["exam"], said["labs"][0]["reading"]), (None, True))
        example = json.loads((PAGE.parent / "exam.json").read_text())
        (self.folder / "exam.json").write_text(json.dumps({**example, "next": False}))
        said = json.loads(self.ask("/api/labs")[1])
        self.assertEqual((said["exam"]["tasks"], said["labs"][0]["reading"]), (example["tasks"], False))
        (self.folder / "exam.json").write_text("{")  # a mistake in the file doesn't stop the page
        self.assertEqual(self.ask("/api/labs")[0], 200)
        self.assertIn(b"const Exam", self.ask("/exam.js")[1])

    def test_wireshark_gets_the_recording_of_the_case_that_is_on(self):
        self.assertFalse(self.case()["recording"])
        shutil.copy(PAGE.parent / "template/lab.sh", self.lab / "lab.sh")
        bin = self.folder / "bin"
        bin.mkdir()
        (bin / "docker").write_text('#!/bin/sh\ncase "$*" in "ps -q") echo 7 ;; ps) ;; inspect*) echo door ch01-door-door:1 7 ;; "exec 7 cat door.pcap") printf "a\\nb\\r\\0c" ;; *) exit 1 ;; esac\n')
        (bin / "open").write_text(f'#!/bin/sh\n[ "$1 $2" = "-a Wireshark" ] && [ ! -e "{self.folder}/none" ] && cp "$3" "{self.folder}/opened"\n')
        for name in ("docker", "open"):
            (bin / name).chmod(0o755)
        self.page("stop")
        self.start(PATH=f"{bin}:/usr/bin:/bin:/usr/sbin:/sbin", PYTHON=sys.executable)
        self.assertIn("no recording", self.do("wireshark")[1]["said"])
        file = self.lab / "cases/1-the-door/case.md"
        file.write_text(CASE.replace("new exam:", "recording: door door.pcap\nnew exam:"))
        (self.lab / ".progress").write_text("1 1 0 100 0 0 0\n")
        self.assertTrue(self.case()["recording"])
        said = self.do("wireshark", "; ls")[1]
        self.assertEqual((said["ok"], said["said"]), (True, "The recording is open in Wireshark."))
        self.assertEqual((self.folder / "opened").read_bytes(), b"a\nb\r\0c")
        (self.folder / "none").touch()  # a computer without Wireshark
        said = self.do("wireshark")[1]
        self.assertFalse(said["ok"])
        self.assertEqual(Path(said["said"].split("with it: ")[1].splitlines()[0]).read_bytes(), b"a\nb\r\0c")

    def test_opens_the_screen_of_windows(self):
        shutil.copy(PAGE.parent / "template/lab.sh", self.lab / "lab.sh")
        bin = self.folder / "bin"
        bin.mkdir()
        (bin / "docker").write_text("#!/bin/sh\nexit 1\n")  # so the lab is on a server
        (bin / "open").write_text(f'#!/bin/sh\necho "$1" >"{self.folder}/opened"\n')
        (bin / "ssh").write_text(f'''#!/bin/sh
case "$*" in
*127.0.0.1:8121:*) exit 255 ;; # another program has that port
*-L*) echo "$*" >"{self.folder}/tunnel" ;;
*) cat "{self.folder}/socket" ;;
esac
''')
        for name in ("docker", "open", "ssh"):
            (bin / name).chmod(0o755)
        (self.lab / "machines").write_text("windows windows 4700 lan=10.9.0.10 +windows\n")
        self.page("stop")
        self.start(PATH=f"{bin}:/usr/bin:/bin:/usr/sbin:/sbin", PYTHON=sys.executable)
        self.assertFalse(self.do("screen")[1]["ok"])  # the lab isn't on
        self.assertFalse((self.folder / "opened").exists())
        (self.folder / "socket").write_text("/home/me/screen.sock\n")
        said = self.do("screen", "; ls")[1]
        self.assertEqual((said["ok"], said["said"].splitlines()[-1]), (True, "Windows opens in your browser, at http://127.0.0.1:8122/"))
        self.assertEqual((self.folder / "opened").read_text(), "http://127.0.0.1:8122/\n")
        self.assertIn("-L 127.0.0.1:8122:/home/me/screen.sock eve-ng sleep 20", (self.folder / "tunnel").read_text())
        said = subprocess.run([self.lab / "lab.sh"], capture_output=True, text=True).stdout
        self.assertRegex(said, r"\n  screen +open Windows in your browser\n")

    def test_runs_only_lab_commands(self):
        self.assertEqual(self.do("check", "7"), (200, {"ok": True, "said": "ok       It is shut", "checks": [{"ok": True, "words": "It is shut"}]}))
        self.assertFalse(self.do("check", "8")[1]["ok"])
        self.do("check", "$(touch gone); 'x'")
        self.assertEqual((self.lab / "said").read_text(), "check\n$(touch gone); 'x'\n")
        self.assertFalse((self.lab / "gone").exists())
        (self.lab / "said").unlink()
        for action, value, lab in [("remove", "", "ch01-door"), ("shell", "door", "ch01-door"), ("case", "2", "ch01-door"), ("hint", "x", "ch01-door"), ("case", "*", "ch01-door"),
                                   ("check", "a\nb", "ch01-door"), ("check", "a" * 101, "ch01-door"), ("check", "7", "../ch01-door"), ("check", "7", "")]:
            self.assertIn(self.do(action, value, lab)[0], (400, 404), (action, value, lab))
        self.assertFalse((self.lab / "said").exists())

    def test_checks_only_the_case_that_is_on(self):
        (self.lab / ".progress").write_text("1 1 0 100 0 0 0\n2 1 0 200 0 0 0\n")  # case 2 was started later
        self.assertEqual(self.do("check", "7", case="1")[0], 409)
        self.assertFalse((self.lab / "said").exists())
        self.assertEqual(self.do("check", "7", case="2")[0], 200)

    def test_every_command_names_the_server(self):
        self.page("stop")
        self.start(LAB_SERVER="box")
        self.assertIn(f"`LAB_SERVER=box {self.lab}/lab.sh shell door`", self.case()["steps"][0])

    @unittest.skipUnless(sys.platform == "darwin", "only a Mac has this button")
    def test_opens_the_terminal_on_a_machine(self):
        self.page("stop")
        (self.folder / "open").write_text(f'#!/bin/sh\necho "$1 $2" >"{self.folder}/opened"; cp "$3" "{self.folder}/window"; rm "$3"\n')  # no real window in a test
        (self.folder / "osascript").write_text("#!/bin/sh\n")
        for name in ("open", "osascript"):
            (self.folder / name).chmod(0o755)
        self.start(PATH=f"{self.folder}:{os.environ['PATH']}", LAB_SERVER="box")
        (self.lab / "machines").write_text("# machine\ndoor door 64 lan=10.1.0.2\n")
        for wrong in ("", "window", "door; ls", "machine", "#"):
            self.assertEqual(self.do("terminal", wrong)[0], 400, wrong)
        self.assertFalse((self.folder / "opened").exists())
        self.assertTrue(self.do("terminal", "door")[1]["ok"])
        self.assertEqual((self.folder / "opened").read_text(), "-a Terminal\n")
        self.assertEqual(self.do("terminal", "door", Origin="http://example.com")[0], 403)
        subprocess.run([self.folder / "window"], env={**os.environ, "PATH": f"{self.folder}:{os.environ['PATH']}", "SHELL": "/usr/bin/true", "TERM": "dumb"}, stdout=subprocess.DEVNULL, check=True, timeout=10)
        self.assertEqual((self.lab / "said").read_text(), "shell\ndoor\n")
        self.assertFalse((self.folder / "window").exists())  # it cleans itself up

    @unittest.skipUnless(sys.platform == "darwin", "only a Mac has this button")
    def test_closes_only_windows_that_nobody_uses(self):
        self.page("stop")
        for name, does in {"open": f'echo "$3" >"{self.folder}/opened"', "osascript": f'case $2 in *close*) echo "$2" >>"{self.folder}/closed" ;; *) echo 7 ;; esac'}.items():
            (self.folder / name).write_text(f"#!/bin/sh\n{does}\n")
            (self.folder / name).chmod(0o755)
        path = f"{self.folder}:{os.environ['PATH']}"
        self.start(PATH=path)
        (self.lab / "machines").write_text("# machine\ndoor door 64 lan=10.1.0.2\n")
        (self.lab / "lab.sh").write_text('#!/bin/sh\ncd "$(dirname "$0")"\n[ "$1" = shell ] && [ -e on ] && exec sleep 60\nexit 0\n')

        def window(typed="", port="8191"):
            """What the Terminal does: a shell that runs the script. The program `script` is its screen and keyboard."""
            self.assertTrue(self.do("terminal", "door")[1]["ok"])
            command = (self.folder / "opened").read_text().strip().replace("-8191-", f"-{port}-")
            Path(command.replace(f"-{port}-", "-8191-")).rename(command)
            child = subprocess.Popen(["script", "-q", "/dev/null", "/bin/sh", "-c", f"'{command}'; exit"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                     env={**os.environ, "PATH": path, "SHELL": "/bin/sh", "TERM": "dumb"})
            self.addCleanup(lambda: (child.kill(), child.wait(), child.stdin.close()))
            time.sleep(0.7)
            child.stdin.write(typed.encode())
            child.stdin.flush()
            return child
        open_ones = lambda *all: [child.poll() is None for child in all]

        idle, working, of_another_page = window(), window("sleep 60\r"), window(port="8100")
        (self.lab / "on").touch()
        inside = window()
        time.sleep(0.3)
        self.assertEqual(open_ones(idle, working, inside, of_another_page), [True] * 4)
        self.assertTrue(self.do("case", "1")[1]["ok"])
        time.sleep(2)
        self.assertEqual(open_ones(idle, working, inside, of_another_page), [False, True, True, True])
        self.assertEqual((self.folder / "closed").read_text(), 'tell application "Terminal" to if (count tabs of window id 7) is 1 then close window id 7\n')

    def test_uses_its_own_address(self):
        self.assertEqual(self.address, "127.0.0.1:8191")  # and not that of the learner's page

    def test_other_websites_stay_out(self):
        self.assertEqual(self.do("check", "7", Origin="http://example.com")[0], 403)
        self.assertEqual(self.do("check", "7", Host="example.com")[0], 403)
        self.assertEqual(self.ask("/api/labs", Host="example.com:8111")[0], 403)
        self.assertEqual(self.ask("/api/quit", b"{}", Origin="null")[0], 403)
        self.assertEqual(self.ask("/api/do", b"x" * 3000)[0], 400)
        self.assertEqual(self.ask("/api/do", b"[1]")[0], 400)
        for path in ("/server.py", "/../page.sh", "/.log", "/api/reading?lab=../x"):
            self.assertEqual(self.ask(path)[0], 404)
        self.assertFalse((self.lab / "said").exists())

    def test_one_thing_at_a_time(self):
        first = subprocess.Popen(["curl", "-s", "-H", f"Origin: http://{self.address}", "-d", '{"lab":"ch01-door","action":"hint"}', f"http://{self.address}/api/do"], stdout=subprocess.DEVNULL)
        time.sleep(0.4)
        self.assertEqual(self.do("check", "7")[0], 409)
        self.assertEqual(self.do("where")[0], 200)
        self.assertEqual(self.ask("/api/quit", b"{}")[0], 409)
        first.wait(10)
        self.assertEqual(self.do("check", "7")[0], 200)

    def test_starts_once_and_stops(self):
        self.assertIn(self.address, self.page("--no-open"))
        self.assertIn("has stopped", self.page("stop"))
        self.assertIn("isn't running", self.page("stop"))
        self.start(LABS_IDLE="1")
        for _ in range(30):  # looking at the page isn't use, or a forgotten tab would keep it on for ever
            try:
                self.ask("/api/labs")
                self.do("where")
            except OSError:
                return
            time.sleep(0.2)
        self.fail("it doesn't stop by itself")


if __name__ == "__main__":
    unittest.main()
