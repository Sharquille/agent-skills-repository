---
name: continue-study-week
description: >-
  Set up a new Monroe term and open or check its study weeks. Creates the term
  and course folders from the school calendar, opens each week's Materials and
  Work folders in every course, and shows what is captured, due, or slipped.
  Use when the learner says open week N, continue the week, what's due this
  week, set up the new semester, or adds a course to the term. Do not use to
  build notes from sources (chapter-study-kit), send due dates to Reminders and
  Calendar (study-deadlines), coach a graded assignment (assignment-workspace),
  or close a finished term (chapter-study-kit's closing-a-term guide).
# --- provenance ---
category: productivity
source: self-authored (this repository); replaces the Fall 2026 Cursor skill of the same name
author: Sharquille Andrew
license: MIT
retrieved: 2026-12-25
---

# Continue study week

Workflow version: **2.0.0**

```text
SKILL_DIR=/Users/sharquilleandrew/Documents/development/github-local/agent-skills-repository/skills/productivity/continue-study-week
MONROE=/Users/sharquilleandrew/Documents/Education/Monroe-University
```

`scripts/study_week.py` needs only Python 3.9+. It never deletes, moves, or
rewrites a file that already exists.

## Non-negotiables

- Term dates and courses come from the school's calendar and the learner's
  registration. Never guess them; ask for the calendar if it isn't on disk.
- Blackboard and the current syllabus win over anything saved from an older term.
- Do not git-init Monroe-University. Do not copy or submit another student's work.

## Set up a term (once)

Run it without `--write` first, compare the printed weeks with the school's
online weekly calendar, then add `--write`:

```sh
python3 "$SKILL_DIR/scripts/study_week.py" start --term "$MONROE/<YEAR>-<Season>" \
  --first <YYYY-MM-DD> --finals <YYYY-MM-DD> --last <YYYY-MM-DD> \
  --course "BU-110=Business Basics" --course "<CODE>=<Title>"
```

It writes `term.json` (courses and weeks), `deadlines.config.json`, and each
course's `COURSE.md` and `00-Course-Guide/`. Fill `COURSE.md` from the syllabus.
When a date moves, a course is added, or the school skips a week, edit
`term.json` (renumber the weeks after a skipped one); the next `open` adds
whatever is missing. Start a course's notes with chapter-study-kit's
`new_kit.py` when its first chapter arrives.

## Each week

```sh
python3 "$SKILL_DIR/scripts/study_week.py" open
python3 "$SKILL_DIR/scripts/study_week.py" status
```

Both use the current week, or the next one between weeks; `--week N` picks
another. After `open`:

1. Put this week's Blackboard files in `Materials/` and screenshots of prompts in
   `Work/prompts/`. Ask for any prompt that is missing; never infer one.
2. Send the due dates on those prompts through `study-deadlines` in the same
   session.
3. Route the rest: sources to `chapter-study-kit`, graded work to
   `assignment-workspace`, "test me" to `chapter-competency-loop`.

`status` prints, for each course, what is captured, which sections have notes,
what is due in Dominica time, and what slipped from earlier weeks. Tell the
learner the nearest deadline first. An item shown as past due may only be
unmarked: ask, then set its `status` to `done` in that week's `deadlines.json`.

## Tests

```sh
cd "$SKILL_DIR" && python3 -m unittest discover -s tests
```
