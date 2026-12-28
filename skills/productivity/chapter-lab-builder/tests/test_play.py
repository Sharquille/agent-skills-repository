"""python3 -B tests/test_play.py: does the player see what is wrong with a case? It needs no Docker."""
import subprocess, sys, tempfile, unittest
from pathlib import Path

PLAY = Path(__file__).parents[1] / "scripts" / "play.py"
# A stand-in for lab.sh. Its machine is a shell with the same kind of prompt.
LAB = """#!/bin/sh
case $1 in
case) rm -f broken ;;
wireshark) echo 1MOyoQIABAAAAAAAAAAAAP//AAABAAAAAAAAAAAAAAAqAAAAKgAAAP///////wIAAAAAAQgGAAEIAAYEAAECAAAAAAEKAQABAAAAAAAACgEAAg== | base64 -d >recording; open -a Wireshark recording; echo It is open ;;
shell) PS1='box:~# ' exec sh ;;
check) [ "$2" = 42 ] && [ ! -e broken ] && echo Solved || echo Not yet ;;
where) echo "Its machines aren't running." ;;
esac
"""
CASE = """# A case

## Complaint

Words.

## Your job

1. Go to the box: `./lab.sh shell box`
2. Look: `echo number 42`
3. Type `exit`, and give the number in place of NUMBER: `./lab.sh check NUMBER`

## Hints

1. Look closer.

## Afterwards

Never type `rm this`.

## Ways

### By hand

When there is one.

- On **box**, look: `echo number 42`

### In one go

When there are many.

- On **box**, look twice: `echo number 42; echo number 42`
"""
GOOD = r"""> ./lab.sh shell box
> echo number 42
< number (?P<NUMBER>\d+)
> exit
> ./lab.sh check {NUMBER}
< Solved
"""


class Play(unittest.TestCase):
    def play(self, script, case=CASE):
        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder) / "ch01-test" / "cases" / "1-a"
            place.mkdir(parents=True)
            (place / "case.md").write_text(case)
            (place / "play.txt").write_text(script)
            (place.parents[1] / "machines").write_text("# machine\nbox box 64 lan=10.1.0.2\n")
            lab = place.parents[1] / "lab.sh"
            lab.write_text(LAB)
            lab.chmod(0o755)
            done = subprocess.run([sys.executable, "-B", PLAY, lab.parent], capture_output=True, text=True, timeout=60)
            return done.returncode, done.stdout + done.stderr

    def test_a_good_case(self): self.assertEqual(self.play(GOOD)[0], 0)

    def test_a_command_that_the_page_does_not_give(self):
        ended, said = self.play(GOOD.replace("> exit", "> echo secret\n> exit"))
        self.assertEqual(ended, 1)
        self.assertIn("never tells you to type: echo secret", said)

    def test_a_command_that_nobody_tried(self):
        ended, said = self.play(GOOD, CASE.replace("1. Look closer.", "1. Look closer: `echo again and again`"))
        self.assertEqual(ended, 1)
        self.assertIn("nobody tried this command from case.md: echo again and again", said)

    def test_does_the_case_again_in_every_way(self):
        ended, said = self.play(GOOD, CASE.replace("42; echo number 42`", "42; touch broken`"))
        self.assertEqual(ended, 1)
        self.assertIn("in the way 'In one go': expected: Solved", said)
        self.assertNotIn("By hand", said)  # that one was typed already

    def test_a_way_that_was_typed_with_a_word_filled_in(self):
        # A second time, this command would break the case. So it passes only if nobody types it again.
        case = CASE.replace("2. Look: `echo", "2. Type `mkdir NAME || touch broken`, and look: `echo").replace("**, look: `echo number 42`", "**, look: `mkdir once || touch broken`")
        ended, said = self.play(GOOD.replace("> exit", "work NAME = echo once\n> mkdir {NAME} || touch broken\n> exit"), case)
        self.assertEqual(ended, 0, said)

    def test_a_way_with_its_own_lines(self):
        more = "way In one go\nwindow box\n> echo number 42; echo number 42\n"
        self.assertEqual(self.play(GOOD + more)[0], 0)
        self.assertIn("expected: seven", self.play(GOOD + more + "< seven\n")[1])
        self.assertIn("a way that case.md doesn't have: By foot", self.play(GOOD + "way By foot\n> exit\n")[1])

    def test_wireshark_never_opens(self):
        ended, said = self.play(GOOD + "way In one go\n> ./lab.sh wireshark\n< It is open\nfilter arp\n< Sender IP address: 10.1.0.1\nfilter tcp\n! Sender\n", CASE + "- `./lab.sh wireshark`, `arp` and `tcp`\n")
        self.assertEqual((ended, "in the way" in said), (1, False), said)  # only the command that nobody typed is left

    def test_something_else_appears(self):
        ended, said = self.play(GOOD.replace("< Solved", "! Solved"))
        self.assertEqual(ended, 1)
        self.assertIn("should not appear: Solved", said)


unittest.main()
