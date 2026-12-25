import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(loaded)
    return loaded


week = module("study_week", SKILLS / "continue-study-week/scripts/study_week.py")


class WeekTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.term = self.root / "2027-Winter"

    def run_it(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = week.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def begin(self, *extra):
        return self.run_it("start", "--term", self.term, "--first", "2027-01-13", "--last", "2027-04-22",
                           "--finals", "2027-04-12", "--course", "BU-110=Business", "--course", "MA-235=Statistics", *extra)

    def test_plan_reproduces_the_fall_2026_folders(self):
        names = [week.folder_name(w) for w in week.plan_weeks(date(2026, 9, 9), date(2026, 12, 17), date(2026, 12, 7))]
        self.assertEqual(len(names), 14)
        self.assertEqual(names[0], "Week-01_2026-09-09_to_2026-09-13")
        self.assertEqual(names[8], "Week-09_2026-11-02_to_2026-11-08")
        self.assertEqual(names[-1], "Weeks-14-15_Finals_2026-12-07_to_2026-12-17")

    def test_start_shows_the_plan_first_and_never_overwrites_a_term(self):
        code, out, _ = self.begin()
        self.assertEqual(code, 0)
        self.assertIn("Would create", out)
        self.assertFalse(self.term.exists())
        self.assertEqual(self.begin("--write")[0], 0)
        config = json.loads((self.term / "deadlines.config.json").read_text())
        self.assertEqual(config["calendar"], "Monroe University - Winter 2027")
        code, _, err = self.begin("--write")
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)

    def test_open_is_repeatable_and_keeps_your_files(self):
        self.begin("--write")
        self.assertEqual(self.run_it("open", "--root", self.root, "--today", "2027-01-20")[0], 0)
        folder = self.term / "BU-110" / "Week-02_2027-01-18_to_2027-01-24"
        self.assertTrue((folder / "Work" / "prompts").is_dir())
        (folder / "Work" / "README.md").write_text("mine")
        _, out, _ = self.run_it("open", "--root", self.root, "--today", "2027-01-20")
        self.assertEqual(out.count("already open"), 2)
        self.assertEqual((folder / "Work" / "README.md").read_text(), "mine")

    def test_a_moved_date_does_not_make_a_second_folder(self):
        self.begin("--write")
        self.run_it("open", "--root", self.root, "--week", 2, "--today", "2027-01-20")
        data = json.loads((self.term / "term.json").read_text())
        data["weeks"][1]["end"] = "2027-01-23"
        (self.term / "term.json").write_text(json.dumps(data))
        self.run_it("open", "--root", self.root, "--week", 2, "--today", "2027-01-20")
        self.assertEqual(len(list((self.term / "BU-110").glob("Week-02_*"))), 1)

    def test_status_shows_what_is_due_and_what_slipped(self):
        self.begin("--write")
        for number in (1, 2):
            self.run_it("open", "--root", self.root, "--week", number, "--today", "2027-01-20")
        one = self.term / "BU-110" / "Week-01_2027-01-13_to_2027-01-17"
        two = self.term / "BU-110" / "Week-02_2027-01-18_to_2027-01-24"
        (one / "deadlines.json").write_text(json.dumps({"course": "BU-110", "items": [
            {"id": "a", "title": "Replies", "due": "2027-01-17 18:00", "zone": "AST"},
            {"id": "b", "title": "Intro post", "due": "2027-01-15 18:00", "zone": "AST", "status": "done"}]}))
        (two / "deadlines.json").write_text(json.dumps({"course": "BU-110", "items": [
            {"id": "c", "title": "Essay", "due": "2027-01-24 17:00", "zone": "EST"}]}))
        (two / "Work" / "prompts" / "essay.png").write_text("x")
        state = self.term / "BU-110/Chapter-Kits/Chapter-01/1.1/state.json"
        state.parent.mkdir(parents=True)
        state.write_text('{"week": 2, "status": "ready"}')
        code, out, _ = self.run_it("status", "--root", self.root, "--today", "2027-01-20")
        self.assertEqual(code, 0)
        self.assertIn("Winter 2027, week 2: Mon 18 Jan to Sun 24 Jan (4 days left)", out)
        self.assertIn("PAST DUE, not marked done: Replies (Sun 17 Jan 18:00)", out)
        self.assertIn("due Sun 24 Jan 18:00: Essay", out)  # 5 PM in New York is 6 PM in Dominica
        self.assertIn("captured: 1 prompts, 0 materials", out)
        self.assertIn("notes: 1.1 ready", out)
        self.assertNotIn("Intro post", out)

    def test_problems_are_reported_not_hidden(self):
        self.assertIn("no current or coming term", self.run_it("status", "--root", self.root)[2])
        self.begin("--write")
        self.assertIn("this term is over", self.run_it("status", "--term", self.term, "--today", "2027-05-01")[2])
        self.run_it("open", "--root", self.root, "--week", 1, "--today", "2027-01-14")
        (self.term / "BU-110/Week-01_2027-01-13_to_2027-01-17/deadlines.json").write_text('{"items": [{"title": "x"}]}')
        code, _, err = self.run_it("status", "--root", self.root, "--today", "2027-01-14")
        self.assertEqual(code, 1)
        self.assertIn("deadlines.json", err)
        data = json.loads((self.term / "term.json").read_text())
        data["weeks"][2]["start"] = data["weeks"][1]["start"]
        (self.term / "term.json").write_text(json.dumps(data))
        self.assertIn("overlaps", self.run_it("status", "--root", self.root, "--today", "2027-01-14")[2])

    def test_finals_that_start_midweek_keep_the_calendar_numbering(self):
        weeks = week.plan_weeks(date(2026, 10, 19), date(2026, 11, 8), date(2026, 10, 28))
        self.assertEqual([week.folder_name(w) for w in weeks],
                         ["Week-01_2026-10-19_to_2026-10-25", "Weeks-02-03_Finals_2026-10-26_to_2026-11-08"])

    def test_status_finds_a_deadline_filed_under_the_next_week_once(self):
        self.begin("--write")
        for number in (2, 3):
            self.run_it("open", "--root", self.root, "--week", number, "--today", "2027-01-20")
        three = self.term / "BU-110" / "Week-03_2027-01-25_to_2027-01-31"
        (three / "deadlines.json").write_text(json.dumps({"course": "BU-110", "items": [
            {"id": "a", "title": "Quiz 1", "due": "2027-01-24 23:00", "zone": "AST"},
            {"id": "b", "title": "Quiz 2", "due": "2027-01-31 23:00", "zone": "AST"}]}))
        _, out, _ = self.run_it("status", "--root", self.root, "--today", "2027-01-20")
        self.assertIn("due Sun 24 Jan 23:00: Quiz 1", out)
        self.assertNotIn("Quiz 2", out)
        data = json.loads((self.term / "term.json").read_text())  # split one folder's range: still listed once
        three.rename(three.with_name("Weeks-03-04_2027-01-25_to_2027-02-07"))
        out = self.run_it("status", "--root", self.root, "--week", len(data["weeks"]) - 1, "--today", "2027-01-20")[1]
        self.assertEqual(out.count("Quiz 1"), 1)

    def test_damaged_files_are_named_and_an_old_term_does_not_block_a_new_one(self):
        self.begin("--write")
        self.run_it("open", "--root", self.root, "--week", 2, "--today", "2027-01-20")
        old = self.root / "2026-Fall" / "term.json"
        old.parent.mkdir()
        old.write_text("{")
        code, _, err = self.run_it("status", "--root", self.root, "--today", "2027-01-20")
        self.assertEqual(code, 0)
        self.assertIn("2026-Fall", err)
        state = self.term / "BU-110/Chapter-Kits/Chapter-01/1.1/state.json"
        state.parent.mkdir(parents=True)
        state.write_text("null")
        code, _, err = self.run_it("status", "--root", self.root, "--today", "2027-01-20")
        self.assertEqual(code, 1)
        self.assertIn("state.json", err)

    def test_an_opened_week_works_with_the_neighbouring_skills(self):
        self.begin("--write")
        self.run_it("open", "--root", self.root, "--week", 2, "--today", "2027-01-20")
        self.run_it("open", "--root", self.root, "--week", 15, "--today", "2027-01-20")
        course = self.term / "BU-110"
        sync = module("sync_deadlines", SKILLS / "study-deadlines/scripts/sync_deadlines.py")
        for folder in course.glob("Week*"):
            (folder / "deadlines.json").write_text('{"course": "BU-110", "items": []}')
        self.assertEqual(len(sync.find_files(self.term)), 2)
        self.assertEqual(sync.ZONES, week.ZONES)
        new_kit = module("new_kit", SKILLS / "chapter-study-kit/scripts/new_kit.py")
        validate_kit = sys.modules["validate_kit"]
        kit = new_kit.start(course, "BU-110 Business", "Business", "2027 Winter", "general")
        (course / "Week-02_2027-01-18_to_2027-01-24/Materials/slides.pptx").write_text("x")
        errors = [e for e in validate_kit.check_kit(kit) if "README" in e or "COURSE.md" in e]
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
