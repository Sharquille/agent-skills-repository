---
name: chapter-lab-builder
description: >-
  Builds a small hands-on security lab for one finished study chapter: three to
  five break-and-fix cases on a few tiny Docker machines, with hints, a check
  and an explanation, plus an EVE-NG file when the chapter is about networks.
  Reads the chapter from a chapter-study-kit Chapter-Kits folder and proves that
  every case fails before the repair and passes after it. Use when the learner
  finished a Security+ or other technical chapter and wants a lab for it, says
  chapter lab, docker lab, hands-on practice or /chapter-lab-builder with a
  chapter number, or wants an existing chapter lab repaired or extended.
  Do not use for the notes themselves (chapter-study-kit), quizzing
  (chapter-competency-loop), practice in a web page without real machines
  (practice-playground), or drawing an existing EVE-NG lab (eve-ng-topology).
# --- provenance ---
category: productivity
source: self-authored (this repository); script and case format distilled from the author's earlier labs
author: Sharquille Andrew
license: MIT
retrieved: 2026-12-27
---

# Chapter lab builder

One finished chapter becomes one **small lab**: at most 5 machines and 512 MB of
memory, usually far less. The learner gets a complaint, finds the cause, repairs
it, and gets proof. `assets/template/` is a working lab with one case, so start
from a copy and change it.

## 1. Read the chapter

The kit is **read-only**. For chapter N, read in `Chapter-Kits/Chapter-NN/<section>/`:
`state.json`, the Core notes (above all the **TEST MOVE** lines), and
`practice-plan.md`. Read the kit's `hub.json` for the exam version and
`objectives.md` for the exam topics.

For Security+, also read the decision in the kit's `relevance.md`: which version of
the exam comes first. Cases train **that** version. What the next version adds goes
only into `reading.md` (step 4), never into the kit.

Done when you can name, for each section, one decision the learner must be able
to make with their hands. Skip sections whose status isn't `ready`, and say so.

## 2. Find out where it runs, and choose the form

Look before you choose: `scripts/find_setup.sh` shows what this computer and the
learner's server have, such as Docker, EVE-NG, GNS3 or a program for virtual
machines. `references/setups.md` says which place to use, and which were tried.

For Security+, read `references/security-plus-chapters.md`: it says per chapter
what a lab can teach and which form fits. In general:

- **Docker** by default.
- **Docker and EVE-NG** when the path between machines is the subject: firewalls,
  screened subnets, VPN, switches, routing. Read `references/eve-ng.md` first.
- **No lab** when nothing in the chapter can be done on a machine (mobile device
  policy, radio, physical security). Say so, name the skill that fits better,
  and stop. A made-up lab wastes the learner's evening.

## 3. Write the cases

Copy the template to `~/development/<course>-labs/chNN-<subject>/`, never into the
kit, `~/Documents` or `~/Desktop`. Leave `lab.sh` unchanged: `check_lab.py`
compares it with the template. A fault in it is repaired in the template first.

Copy `assets/page/` into the `<course>-labs` folder too, if it isn't there or is
older: `page.sh` and `page/`. It is one page for all labs: a chapter, its cases,
one task at a time, the check, what happened, the next case. It keeps the progress. It finds new labs by itself, so there is nothing to write for it. It reads
only the parts of `case.md` below, and shows bold, code, lists, links and tables. The
course's `README.md` gives it its title.

| File | What to write |
| --- | --- |
| `machines` | One line per machine. Chapter N uses addresses in `10.N.x.0/24` |
| `Dockerfile` | One target per kind of machine, on the base image that is there |
| `files/<image>.sh` | Puts that machine's services, or a router's firewall rules, in their first state. It must be safe to run twice |
| `cases/<n>-<slug>/case.md` | `sections:`, `objectives:`, `new exam:`, then Complaint, Your job, Hints, Afterwards |
| `cases/<n>-<slug>/break.sh` | Puts the fault in. Random answers go in `.answer` |
| `cases/<n>-<slug>/check.sh` | One `want "<what must be true>" <command>` per line |
| `cases/<n>-<slug>/solve.sh` | The repair from the hints, and `answer=` |
| `reading.md` | What the next exam adds to this chapter: see step 4 |
| `README.md` | What the learner can do afterwards, how to start, the table of cases, and which sections have no case |

Three to five cases, easiest first. Each case:

- comes from a TEST MOVE line, and names its section and exam topic;
- opens with a **complaint** in the words of a colleague or customer, which may be wrong;
- never names the cause before the hints do;
- says in every step which machine or window it is for, and puts the command at
  the end of the line, after a colon. Write `./lab.sh`: the learner sees the full
  path, on a line of its own;
- has one thing to do per step, because the page opens one step at a time. The last
  step is the check, and only that one: the page puts its button there;
- has hints from a gentle question to the full command, so nobody gets stuck;
- checks the **result** from the user's side, plus one line that catches the shortcut (switching the protection off, copying the old key);
- ends with what it proves, "In a real job" and "On the exam".

Write for a beginner: short sentences, one new term at a time, and the machine's
name in each step. A finished lab in the same `<course>-labs` folder is a
good example, if there is one.

**Safety.** Only made-up people, data and companies. Attacks are recordings, log
lines or harmless commands aimed at the lab's own machines; never working
malware. No secrets from the learner's computer. `lab.sh` gives the networks no
way in or out and limits each machine, so don't publish ports or add rights
beyond `+router`.

## 4. Write the reading

`references/security-plus-new-exam.md` says what SY0-801 asks, what each chapter's
reading covers, and the numbers for `new exam:` lines. Without a next version of
the exam, leave out `reading.md` and those lines.

- Search the notes first. Leave out what they already explain.
- Say at the top that this is **not on your exam**, with the dates.
- One `## ` part for each topic, with a line `New exam: 4.5`. Tie it to a case, and
  end with a small *Try it* question and its answer.
- At most 700 words, in your own words. Never copy CompTIA's list.
- End with `## Sources`. Look up every fact that isn't in the objectives, on the
  maker's or a government's page, and link it.

The learner opens it with `./lab.sh read`.

## 5. Prove it

Both must pass. Run them again after every change. `./lab.sh test 2` plays only case 2,
and labs of different chapters can be tested at the same time:

```bash
./lab.sh test
```

```bash
python3 <this skill>/scripts/check_lab.py <lab> --kit <Chapter-Kits>
```

After a change to the page itself, run `python3 -B tests/test_page.py` in this skill.

Then be the learner: start each case, open the terminal, and type the hints word
for word. Look at one case on the page too, in a narrow window. Afterwards delete the
`.progress` files that your own test made, and never the learner's. The tests don't see what stops a beginner. Look for:

- a message or question that the text doesn't mention;
- a command that waits, because the lab has no internet;
- a list that opens in a viewer and wants `q`;
- output that seems to say the opposite, such as a rule that looks wide open;
- a hint that would also fit a harmless line.

`lab.sh` uses the Docker on this computer. Without it, it uses the server `eve-ng`
over SSH, or `LAB_SERVER`. Ask before you install anything anywhere.

Done when the test says every case fails before the repair and passes after it,
the checker is satisfied, and each case was solved once by hand.

## 6. Hand it over

End with `./lab.sh stop`. Then tell the learner, in plain words:

- the one command to open the page, with the full path (`page.sh`, and `page.sh stop`),
  and that the same works without it, with `lab.sh`;
- where the lab runs: this computer, a server, or EVE-NG (`./lab.sh where`);
- what they can do afterwards that they couldn't before;
- which sections have no case, and why;
- that `read` shows what the next exam adds, and that it isn't on theirs;
- anything you didn't test, such as an EVE-NG file that nobody imported yet.

Don't write to the kit's study log, commit, or publish unless they ask.
