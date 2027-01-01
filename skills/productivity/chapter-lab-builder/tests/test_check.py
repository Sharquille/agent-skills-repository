"""Tests for check_lab.py: python3 tests/test_check.py (needs no Docker)."""
import shutil, sys, tempfile, unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import check_lab

SOURCE = "https://example.com/report"


class CheckTest(unittest.TestCase):
    def setUp(self):
        labs = Path(tempfile.mkdtemp()).resolve() / "web-labs"
        self.addCleanup(shutil.rmtree, labs.parent)
        self.lab = labs / "quiet-site"
        shutil.copytree(SKILL / "assets/template", self.lab)
        shutil.copytree(SKILL / "assets/page", labs, dirs_exist_ok=True)
        readme = self.lab / "README.md"
        readme.write_text(readme.read_text().replace("# Chapter 0: the example", "# The quiet site"))
        self.case = self.lab / "cases/1-example/case.md"
        self.course = self.case.read_text()

    def subject(self, head=f"source: {SOURCE}", link=f"It [happened]({SOURCE})."):
        """The template's case as one about a subject: a source, and no section or exam."""
        text = self.course.replace("sections: 5.8\nobjectives: 4.4 Alerting and monitoring\nnew exam: 4.4", head)
        before, _, after = text.partition("**On the exam:**")
        return before + link + "\n\n## Ways" + after.partition("## Ways")[2]

    def wrong(self, text):
        self.case.write_text(text)
        return check_lab.check(self.lab)[0]

    def test_a_case_comes_from_a_course_or_from_a_source(self):
        self.assertEqual(self.wrong(self.course), [])
        self.assertEqual(self.wrong(self.subject()), [])

    def test_a_case_without_either_is_refused(self):
        said = "\n".join(self.wrong(self.subject(head="", link="")))
        for missing in ("sections: line", "objectives: line", "On the exam"):
            self.assertIn(missing, said)

    def test_a_source_is_a_public_page_that_the_learner_sees_afterwards(self):
        self.assertIn("address of a public page", self.wrong(self.subject(head="source: a colleague told me"))[0])
        self.assertIn("link its source", self.wrong(self.subject(link=""))[0])

    def test_a_cisco_switch_runs_the_skills_own_program(self):
        machines = self.lab / "machines"
        machines.write_text(machines.read_text() + "sw1 server 900 lan=10.0.0.30 +cisco\n")
        program = self.lab / "files/switch.py"
        program.write_text("something else")
        self.assertIn("switch.py differs", self.wrong(self.course)[0])
        shutil.copy(SKILL / "assets/cisco/switch.py", program)
        self.assertEqual(self.wrong(self.course), [])

    def test_a_router_and_a_switch_make_room_for_a_sixth_machine(self):
        machines = self.lab / "machines"
        start = machines.read_text()
        shutil.copy(SKILL / "assets/cisco/switch.py", self.lab / "files/switch.py")
        here = sum(1 for line in start.splitlines() if line.strip() and line[0] != "#")
        more = "".join(f"m{n} server 32 lan=10.0.0.{40 + n}\n" for n in range(6 - here - 1))
        cisco = "sw1 server 900 lan=10.0.0.30 +cisco\n"
        machines.write_text(start + more + cisco)
        self.assertIn("6 machines; the most is 5", self.wrong(self.course))
        machines.write_text(start + more[more.index("\n") + 1:] + cisco + "r1 server 700 lan=10.0.0.31 +cisco\n")
        self.assertEqual(self.wrong(self.course), [])

    def test_a_task_may_not_point_at_what_is_hidden(self):
        start = "## Your job\n"
        for words, fine in (("type this filter", False), ("write some text, for example", False), ("write a greeting in your own words", True)):
            said = self.wrong(self.course.replace(start, f"{start}\n1. Use `echo`, and {words}: `echo hello you`\n", 1))
            self.assertEqual(any("points at something" in one for one in said), not fine, words)

    def test_a_subject_has_no_exam(self):
        self.assertIn("leave out sections:", self.wrong(self.subject(head=f"source: {SOURCE}\nobjectives: 4.4 Monitoring"))[0])


if __name__ == "__main__":
    unittest.main()
