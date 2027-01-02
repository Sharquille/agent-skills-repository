---
name: chapter-lab-builder
description: >-
  Builds a small hands-on lab with real machines: break-and-fix cases on a few tiny
  Docker machines, with hints, a check and an explanation, plus an optional EVE-NG map.
  Works from a finished study chapter (chapter-study-kit) or from a subject such as card
  payments or DNS, settles with a few questions what to build, for whom and where it
  runs, and proves that every case fails before the repair and passes after it. Use when
  the learner finished a chapter of Security+, networking, Linux or another technical
  course, says chapter lab, docker lab, build me a lab, hands-on practice or
  /chapter-lab-builder, or wants an existing lab repaired or extended. Do not use for
  notes (chapter-study-kit), quizzing (chapter-competency-loop), practice in a web page
  without real machines (practice-playground), or drawing an existing EVE-NG lab
  (eve-ng-topology).
# --- provenance ---
category: productivity
source: self-authored (this repository); script and case format distilled from the author's earlier labs
author: Sharquille Andrew
license: MIT
retrieved: 2026-12-27
---

# Chapter lab builder

One finished chapter, or one subject, becomes one **small lab**: at most 5 machines and
512 MB of memory, usually far less. The learner gets a complaint, finds the cause, repairs
it, and gets proof. `assets/template/` is a working lab with one case, so start
from a copy and change it.

## First: agree what to build

Read `references/scoping.md`. It says what you can find out yourself, which questions are
left, and how to sum up the plan in six lines.

- **A chapter with a ready kit, or a repair:** ask nothing. Say in two sentences what you
  will build and where it runs, and start.
- **A subject without a chapter:** ask at most four questions in one go, show the six
  lines, and wait for a yes. Then `references/subject-labs.md` takes the place of steps 1
  and 4, and of everything about sections and the exam in step 3.

Done when you can say who it is for, what they can do afterwards, and what isn't in it.

## 1. Read the chapter

The kit is **read-only**. For chapter N, read in `Chapter-Kits/Chapter-NN/<section>/`:
`state.json`, the Core notes (`*-Study-Notes.md`), above all their **TEST MOVE** lines,
and `practice-plan.md`. Read the kit's `hub.json` for the exam, and `objectives.md`
for the exam topics. A kit may have no exam or no list of topics. Then leave out what
the table in step 3 calls optional. A chapter without a kit? Offer to make one with
chapter-study-kit first: without checked notes, a case has nothing to stand on.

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
- **Docker, with a map for EVE-NG as an extra**, when the path between machines is the
  subject: firewalls, screened subnets, routing. Every case must work without EVE-NG,
  unless it needs a real router's commands. Read `references/eve-ng.md` first.
- **Docker with a real Cisco switch** when the chapter is about Cisco's commands. Read
  "A case on a Cisco switch" in `references/setups.md`.
- **No lab** when nothing in the chapter can be done on a machine (mobile device
  policy, radio, physical security). Say so, name the skill that fits better,
  and stop. A made-up lab wastes the learner's evening.

## 3. Write the cases

Copy the template to `~/development/<course>-labs/chNN-<subject>/`, never into the
kit, `~/Documents` or `~/Desktop`. Replace the example's case, `machines`, `files/`,
`README.md` and `reading.md` with your own. Leave `lab.sh` unchanged: `check_lab.py`
compares it with the template. A fault in it is repaired in the template first.

Copy `assets/page/` into the `<course>-labs` folder too, if it isn't there or is
older: `page.sh` and `page/`. It is one page for all labs: a chapter, its cases,
one task at a time, the check, what happened, other ways to do it, the next case. It keeps the progress, and
finds new labs by itself. It reads only the parts of `case.md` below, and shows bold,
code, lists, links and tables. The `README.md` in the `<course>-labs` folder gives it
its title: `# <Course> labs`, then what the labs are and how to start `./page.sh`.

| File | What to write |
| --- | --- |
| `machines` | One line per machine. Chapter N uses addresses in `10.N.x.0/24`. If another course has those already, add 100 to N |
| `Dockerfile` | One target per kind of machine, all `FROM base`. Keep the template's pinned Alpine image. Alpine packages for the lab are fetched while the image is built, and nothing after that. For each program that the learner uses, add its `-doc` package too, so `man` opens its manual. BusyBox programs need none: there `man` shows their short help |
| `files/<image>.sh` | Puts that machine's services, or a router's firewall rules, in their first state. It must be safe to run twice |
| `cases/<n>-<slug>/case.md` | `sections: 3.1, 3.2`, `objectives: 1.4 Hashing; 1.4 Salting` (optional without an exam), `new exam:` (step 4), then Complaint, Your job, Hints, Afterwards, Ways. If the learner reads a recording of network traffic, also `recording: client wire.pcap`, the machine and the file: then the page gets a button that opens it in Wireshark |
| `cases/<n>-<slug>/break.sh` | Puts the fault in. Random answers go in `.answer` |
| `cases/<n>-<slug>/check.sh` | One `want "<what must be true>" <command>` per line |
| `cases/<n>-<slug>/solve.sh` | The repair from the steps, and `answer=` |
| `cases/<n>-<slug>/shortcut.sh` | A repair that looks right but isn't. `./lab.sh test` proves that the check refuses it |
| `cases/<n>-<slug>/play.txt` | What the learner types, taken word for word from the steps and hints, and what must then appear. `scripts/play.py` types it: see step 5 |
| `match.md` | Optional, for a chapter with words that look alike. One per line: `- **Word**: what it means`, at least six, in one lab per chapter. The page makes matching questions of them, like those on the exam, and the chapter's page counts the words that were right in two rounds. Words that no case explains can be read there too. A meaning must fit only one word of the list, and not contain it |
| `subnets.md` | Optional, for a chapter about dividing networks. The method in at most 300 words, for somebody who has never done it. With this file the page gets **Practise subnets**: six new questions each time, with the steps when an answer is wrong. `assets/subnets.md` is a finished one |
| `exam.json` | Optional, one for the whole course, in the `<course>-labs` folder itself. Tasks in the style of an exam's hands-on questions, done on the page without a machine: a drawing with a device to choose for each place (`drawing`, `rows`), firewall rules (`rules`), a log (`lines`), steps to put in order (`steps`), and lists (`rows`). Copy `assets/exam.json`, which has each kind. Firewall rules are judged by the test traffic in `allow` and `deny`, so any correct set counts. `"next": false` hides every `reading.md` on the page, for a learner who takes only this exam. Check it with `node page/exam.js exam.json`. Own stories only, never questions from a real exam |
| `practice-exam.json` | Optional, one for the whole course, next to `exam.json`. A practice exam with a clock: as many questions and minutes as the real one, divided over its domains in the same way. Copy `assets/practice-exam.json`. `tasks` have the form of those in `exam.json`, with one `topic`; `questions` have `right` and `wrong` answers, a `why` that also says what is wrong with the closest wrong answer, and `lines` for a log. The page mixes the order. Check it with `node page/timed.js practice-exam.json`, and have another model take it without the answers: where it differs, the question or the answer is wrong. Own questions only, and none that is already in the notes |
| `reading.md` | Optional. What the next exam adds to this chapter: see step 4 |
| `README.md` | What the learner can do afterwards, how to start, the table of cases, and which sections have no case. Under "What it needs", name only what every learner must have, and not the server that you happen to use. An extra, such as a map for EVE-NG, gets one sentence elsewhere: what somebody without it misses, and that every case still works |

`lab.sh` runs these scripts where Docker is, not inside a machine. That can be a Mac, so
use only what every system has there, and do the rest (`shuf`, `date -d`) with `on`:

- `on <machine> '<command>'` runs a command on a machine, as root. A file that it makes
  belongs to root, so give it to the right user, or the learner meets another fault than yours.
- When the case asks a question, `break.sh` picks a random answer and writes it to
  `.answer`. The last step ends with `./lab.sh check ADDRESS`, one word in capitals for
  what is asked. `check.sh` compares: `want "The right address" test "$answer" = "$(cat .answer)"`.
- `solve.sh` does what the steps say, and sets `answer=`, empty if there is no question.

Three to five cases, easiest first, or two if the chapter has only two decisions. Each case:

- comes from a TEST MOVE line, and names its section and exam topic. In a lab about a
  subject it has a `source:` line instead;
- opens with a **complaint** in the words of a colleague or customer, which may be wrong;
- never names the cause before the learner could have seen it: not in the title, the text or an earlier step;
- says in every step which machine or window it is for, and puts the command at
  the end of the line, after a colon. Write `./lab.sh`: the learner sees the full
  path, on a line of its own;
- has one thing to do per step, because the page opens one step at a time. The first sentence
  is what to do, in at most 100 characters: "Find what starts that program again." The page
  shows it as the step's headline, and later as its name in the list of finished steps. After it
  comes why, and then how: never open with the background or with what a program is.
  The command comes last, so what must happen after it, such as `exit`, goes at the start of
  the next step. A sentence that starts with "Without the page," is only for the Terminal, and the page leaves it out.
  The step with the last change in `nano` says how to save and leave. The last step is the check, and only that one: the page puts its button there;
- has the full command at the end of every step, also in one that repeats an earlier step.
  The learner doesn't see it at first: a command with a space in it stays hidden until they
  click **Show what to type**, or type `./lab.sh show 3`, and that counts as help. So the text
  in front of it must be enough to write the command alone: which program, which file, what
  each unknown option does, and what to look for in the answer. Write out in full what nobody can
  guess: how a value is written (`-subj "/O=Lab/CN=NAME"`), a pattern, quotation marks, which parts are written as one. When any text, name or number will do, say "in your own words" or "choose one": otherwise people think that they must guess yours. For a step that repeats an earlier one,
  "as in task 2" is enough. Read each step without its command. "Find out what is wrong" leaves people
  lost, and nobody should have to look anything up elsewhere;
- leaves to the learner what they found: the command has a word in capitals there (NAME,
  PORT, GROUP), the step says so with "in place of NAME", and a hint leads to the answer. While the
  command is hidden, those three words are hidden too, so the sentence must also read well without them;
- gives a line for a file its own step, after the step that opens the file. Only a step that
  asks the learner to think has no command;
- has at least two hints: `1. Task 3: ...`. A hint explains what people misread, or what to
  do when it didn't work. It doesn't repeat the command. The page shows it at its own task,
  and in the Terminal it is `./lab.sh hint 3`. Give full
  paths for files that the learner changes or deletes: somebody will type them on their
  own computer;
- checks the **result** from the user's side, plus one line that catches the shortcut (switching the protection off, copying the old key). It looks at the thing itself, not at a name or comment that anyone can change;
- ends with what it proves, "In a real job" and, if there is an exam, "On the exam";
- has two to four `## Ways` to do it, from step by step to the most efficient, so the learner
  can compare them with what they typed. The page and `./lab.sh ways` show them only when the
  case is solved. Each has a name after `###`, a line that says **when** it is the better
  choice (one file or thousands, by hand or in a script, no editor), and a list with its
  commands. The first way is that of the steps. A short command isn't always better: say what
  a fast way misses or risks. Say what a cryptic piece does. The first line names the machine,
  and so does each line where it changes: `- On **pc**, ...` or `- On your own computer, ...`;
- shows the messages in Wireshark where they help to find the cause. The last line of `break.sh`,
  `record pc cable.pcap`, keeps what passes that machine's network card while the learner works.
  Put the task after a test that failed, when something is there to see: a PC without an address
  sends nothing. One task opens it with `./lab.sh wireshark`, and the next has a filter of one
  word, or without spaces (`tcp.port==80`), says which rows to look at, and asks one question
  that the rows answer. Wireshark gets a copy, so a task after the repair opens it again. It runs
  on the learner's own computer, and somebody without it can read the file with `tcpdump`. A case
  about settings needs no recording.

Write for a beginner: short sentences, one new term at a time, and the machine's
name in each step. Use the words that people in the field use, and explain each one the
first time: a homemade word has to be unlearned later. A finished lab in the same `<course>-labs` folder is a
good example, if there is one.

**Safety.** Only made-up people, data and companies, and no case that looks like a real
situation at the learner's work. Attacks are recordings, log
lines or harmless commands aimed at the lab's own machines; never working
malware. No secrets from the learner's computer. `lab.sh` gives the networks no
way in or out and limits each machine, so don't publish ports or add rights
beyond `+router`, `+address` (this machine may change its own address and routes) and `+cisco`.

## 4. Write the reading

`references/security-plus-new-exam.md` says what SY0-801 asks, what each chapter's
reading covers, and the numbers for `new exam:` lines. Without a next version of
the exam, leave out `reading.md`, those lines, and the word `read` in the lab's `README.md`.

- Search the notes first. Leave out what they already explain.
- Say at the top that this is **not on your exam**, with the dates.
- One `## ` part for each topic, with a line `New exam: 4.5`. Tie it to a case, and
  end with a small *Try it* question and its answer.
- At most 700 words, in your own words. Never copy CompTIA's list.
- End with `## Sources`. Look up every fact that isn't in the objectives, on the
  maker's or a government's page, and link it.

The learner opens it with `./lab.sh read`.

## 5. Prove it

All three must pass. Run them again after every change. `./lab.sh test 2` plays only case 2,
and labs of different chapters can be tested at the same time:

```bash
./lab.sh test
```

```bash
python3 <this skill>/scripts/check_lab.py <lab> --kit <Chapter-Kits>
```

```bash
python3 <this skill>/scripts/play.py <lab>
```

`lab.sh test` runs your own repair, so it can pass while the page's words are wrong.
`play.py` is the learner: it types each `play.txt` in a real terminal, on a copy. It fails
if a command isn't in `case.md`, if one in `case.md` was never typed, or if something
else appears. After that it does the case again in each of the ways, and each must solve it.
A way with an editor or a question needs its own lines, after `way <name>`. Wireshark itself
never opens: `filter` asks `tshark`, which comes with it. The top of the script explains the
lines of `play.txt`. In each one:

- prove **every claim** of the text, also the fault itself. If a program "comes back
  after a minute", end it, write `minute`, and look for it;
- after the repair, wait again if something could undo it;
- type what the learner sees, not what you know: take names and numbers from the output.

When a test fails, find out first which of the two is wrong, the lab or the test. A search for
`63` also finds a card number with 63 in it.

After a change to the page itself, run `python3 -B tests/test_page.py` in this skill, `tests/test_subnets.py` for its subnet questions, `tests/test_exam.py` for its exam-style tasks, and `tests/test_timed.py` for its practice exam.

Then read each case as a beginner, next to what `play.py` saw. The tests don't see what
stops a beginner. Look for:

- a message or question that the text doesn't mention;
- a command that waits, because the lab has no internet;
- a list that opens in a viewer and wants `q`;
- output that seems to say the opposite, such as a rule that looks wide open;
- a hint that would also fit a harmless line;
- an error message that comes from your `break.sh`, and not from the fault;
- something that only works after a case has started, and fails without a word before that;
- a solved task that can be spoiled by clicking or typing once more.

Look at one case on the page too, in a narrow window. Playing a case changes the
learner's `.progress`, and the page keeps words and cases done without help in
`.progress.page`. So put those files aside before you start, and put them back
afterwards. If there were none, delete the ones that you made.

`lab.sh` uses the Docker on this computer. Without it, it uses the server `eve-ng`
over SSH, or `LAB_SERVER`. Ask before you install anything anywhere.

Test what the learner gets: if they download or clone the lab, do the last round on such a
copy in an empty folder, and in each place where you say that it runs.

Done when the test says every case fails before the repair and passes after it,
the checker is satisfied, and each case was solved once by hand.

## 6. Hand it over

End with `./lab.sh stop`. Then tell the learner, in plain words:

- the one command to open the page, with the full path (`page.sh`, and `page.sh stop`),
  and that the same works without it, with `lab.sh`;
- where the lab runs: this computer, a server, or EVE-NG (`./lab.sh where`);
- what they can do afterwards that they couldn't before;
- which sections have no case, and why, or what you left out of a subject;
- for an exam: that `read` shows what the next one adds, and that it isn't on theirs;
- anything you didn't test, such as an EVE-NG file that nobody imported yet.

Don't write to the kit's study log, commit, or publish unless they ask.
