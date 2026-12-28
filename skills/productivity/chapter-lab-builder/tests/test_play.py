"""python3 -B tests/test_play.py: does the player see what is wrong with a case? It needs no Docker."""
import subprocess, sys, tempfile, unittest
from pathlib import Path

PLAY = Path(__file__).parents[1] / "scripts" / "play.py"
# A stand-in for lab.sh. Its machine is a shell with the same kind of prompt.
LAB = """#!/bin/sh
case $1 in
shell) PS1='box:~# ' exec sh ;;
check) [ "$2" = 42 ] && echo Solved || echo Not yet ;;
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

    def test_something_else_appears(self):
        ended, said = self.play(GOOD.replace("< Solved", "! Solved"))
        self.assertEqual(ended, 1)
        self.assertIn("should not appear: Solved", said)


unittest.main()
