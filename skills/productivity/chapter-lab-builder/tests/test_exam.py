#!/usr/bin/env python3
"""Tests for the exam-style tasks, with the example in assets/exam.json. Needs node."""
import copy, json, subprocess, unittest
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FILE, EXAMPLE = ASSETS / "page/page/exam.js", ASSETS / "exam.json"
EXAM = json.loads(EXAMPLE.read_text())


def node(code, value):
    return json.loads(subprocess.run(["node", "-e", f"const E = require(process.argv[1]), v = JSON.parse(process.argv[2]); console.log(JSON.stringify({code}));", str(FILE), json.dumps(value)],
                                     capture_output=True, text=True, check=True).stdout)


def task(slug):
    return next(one for one in EXAM["tasks"] if one["slug"] == slug)


def right(one, answers):
    return [mark["ok"] for mark in node("E.marks(v[0], v[1])", [one, answers])]


def rules(*lines):
    return {"chosen": {}, "rules": [dict(zip(("action", "from", "to", "service"), line)) for line in lines]}


class ExamTest(unittest.TestCase):
    def test_the_example_is_sound(self):
        self.assertEqual(node("E.problems(v)", EXAM), [])

    def test_finds_mistakes_in_a_task(self):
        bad = copy.deepcopy(EXAM)
        bad["tasks"][0]["rows"][0]["asks"][0]["answer"] = "Router"
        bad["tasks"][1]["rules"]["solution"].reverse()
        bad["tasks"][2]["slug"] = "order"
        said = "\n".join(node("E.problems(v)", bad))
        for words in ('"Router" isn\'t in its list', "Write the rules: its own solution is wrong", "same slug"):
            self.assertIn(words, said)

    def test_the_order_of_the_rules_counts(self):
        deny, web, rest = task("rules")["rules"]["solution"]
        self.assertEqual(right(task("rules"), rules(deny, web, rest)), [True, True, True])
        self.assertEqual(right(task("rules"), rules(web, deny, rest)), [True, False, True])
        self.assertEqual(right(task("rules"), rules(rest, deny, web)), [False, True, True])
        self.assertEqual(right(task("rules"), rules(deny, web)), [True, True, False])  # what no rule names goes through

    def test_marks_each_part(self):
        self.assertEqual(right(task("drawing"), {"chosen": {"0 0": "Firewall", "1 0": "Load balancer"}}), [True, False])
        spraying = {"0 0": "Password spraying"}
        for marked, ok in (([2, 1], True), ([1], False), ([0, 1, 2], False)):
            self.assertEqual(right(task("log"), {"chosen": spraying, "marked": marked}), [ok, True])
        self.assertEqual(right(task("order"), {"chosen": {}, "order": [0, 2, 1]}), [True, False, False])

    def test_starts_empty_and_mixed(self):
        for one in EXAM["tasks"]:
            start = node("E.blank(v)", one)
            self.assertFalse(all(right(one, start)), one["slug"])
            if one["slug"] != "order":
                self.assertFalse(node("E.filled(v[0], v[1])", [one, start]), one["slug"])
        half = rules(task("rules")["rules"]["solution"][0], ["Allow", "Any", "", ""])
        self.assertFalse(node("E.filled(v[0], v[1])", [task("rules"), half]))


if __name__ == "__main__":
    unittest.main()
