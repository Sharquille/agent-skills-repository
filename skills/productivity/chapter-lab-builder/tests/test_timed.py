#!/usr/bin/env python3
"""Tests for the practice exam, with the example in assets/practice-exam.json. Needs node."""
import copy, json, subprocess, unittest
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FILE = ASSETS / "page/page/timed.js"
EXAM = json.loads((ASSETS / "practice-exam.json").read_text())


def node(code, value):
    return json.loads(subprocess.run(["node", "-e", f"const T = require(process.argv[1]), v = JSON.parse(process.argv[2]); console.log(JSON.stringify({code}));", str(FILE), json.dumps(value)],
                                     capture_output=True, text=True, check=True).stdout)


def result(change=None, now=160):
    """The result of somebody who has everything right, except for the change."""
    sitting = node("T.start(v, 100)", EXAM)
    sitting["answers"] = {"log": {"chosen": {"0 0": "Password spraying"}, "marked": [1, 2]}, "q01": [0], "q02": [1, 0], "q03": [0], **(change or {})}
    return node("T.result(v[0], v[1], v[2])", [EXAM, sitting, now])


class TimedTest(unittest.TestCase):
    def test_the_example_is_sound(self):
        self.assertEqual(node("T.problems(v)", EXAM), [])

    def test_finds_mistakes_in_a_question(self):
        bad = copy.deepcopy(EXAM)
        bad["questions"][0]["wrong"][0] = "A firewall"
        bad["questions"][1]["ask"] = "Which two?"
        bad["questions"][2].update(id="q01", topic="9.1")
        said = "\n".join(node("T.problems(v)", bad))
        for words in ("same id", "q01: has an answer twice", "q02: must say how many", "q01: has no topic"):
            self.assertIn(words, said)

    def test_starts_empty_with_the_tasks_first(self):
        sitting = node("T.start(v, 100)", EXAM)
        self.assertEqual((sitting["order"][0], sorted(sitting["order"])), ("log", ["log", "q01", "q02", "q03"]))
        self.assertEqual(sorted(sitting["mix"]["q02"]), [0, 1, 2, 3, 4])
        self.assertEqual(node("T.all(v[0]).filter((one) => T.answered(one, v[1].answers[one.id])).length", [EXAM, sitting]), 0)
        self.assertEqual(node("T.result(v[0], v[1], 100).right", [EXAM, sitting]), 0)

    def test_counts_what_is_right(self):
        said = result()
        self.assertEqual((said["percent"], said["seconds"], said["domains"]), (100, 60, {"1": [2, 2], "2": [2, 2]}))
        self.assertEqual(result({"q02": [0]})["right"], 3)  # half of a question is nothing
        self.assertEqual(result({"q02": [0, 2]})["right"], 3)
        self.assertEqual(result({"log": {"chosen": {}, "marked": [1, 2]}})["got"]["log"], 0.5)  # half of a task is half
        self.assertEqual(result(now=9999)["seconds"], 300)  # no more than the time of the exam

    def test_knows_an_exam_that_has_changed(self):
        sitting, other = node("T.start(v, 100)", EXAM), copy.deepcopy(EXAM)
        self.assertTrue(node("T.fits(v[0], v[1])", [EXAM, sitting]))
        other["questions"].pop()
        self.assertFalse(node("T.fits(v[0], v[1])", [other, sitting]))


if __name__ == "__main__":
    unittest.main()
