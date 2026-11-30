# Case-lab variant (Dispute Desk)

The third engine in this skill. Use it when the learner must **apply a
rulebook to cases**. The lab gives them a case file. They pick the code,
decide whether to act or accept, set the deadline, choose the evidence and
write the response. Card disputes, claims handling, compliance reviews and
complaints desks fit this variant. No code runs, so nothing is pasted back.

```text
CASE=$SKILL_DIR/assets/case-labs        # engine.js, styles.css, shell.html, build.py, validate.js, briefs/, scripts/
EXAMPLE=$CASE/example                   # Dispute Desk's content.js, modules/ and briefs (local only, git-ignored)
```

## What the learner gets

| Section | What it does |
|---|---|
| Command Center | Level and XP, readiness, proficiency band, competencies by tier, what to do next |
| Diagnostic | One question per module; it recommends a path |
| Modules | Lessons with sections in this order: What it is, How to think about it, a key-rules table with sources, a worked case, a self-check, a failure case and a checkpoint |
| Challenge Arena | Classify, calculate the deadline, act or accept, pick the evidence, spot the mistake, plus generated date and ratio variants |
| Review | The same spaced repetition as the other engines |
| Case labs | Six steps: task, worked example, case file, decision, written response, then score and review |
| Reference | Stage and time-limit tables, the code lists and a glossary |
| Final assessment | Proficiency tiles, the "desk-ready" requirements and a 20-question exam |

## Scoring

| Part | Weight | How |
|---|---|---|
| Code | 25% | Exact match with the keyed code |
| Decision | 20% | Act or accept |
| Deadline | 15% | Exact date earns full marks. An earlier date earns 50%. A later date is a critical failure |
| Evidence | 20% | (correct picks − wrong picks) ÷ number of correct items |
| Response | 20% | Graded by AI through `sample` against the lab's `points`; self-ticked when AI isn't available |

A full card number (or the domain's equivalent sensitive identifier) in the
response is also a critical failure. Mastery needs 85% with no critical
failure and no revealed answer. Gold is 95%, Silver 85%, Bronze 70%.
Readiness bands: Foundation under 40, Developing 40 to 69, Proficient 70 to
89, Expert 90 and over.

## Rules this variant adds

1. **Ground truth comes first.** Cut the official rulebook into
   `sources/*.txt`, one file per area (a macOS PDFKit script extracts a
   large PDF). Write a fact sheet for everything else. Label each fact with
   its source and a confidence level. A SECONDARY fact always carries
   "confirm in the current guide".
2. **Say what was not found.** If a law or document a learner might expect
   doesn't exist in the sources, the fact sheet says so. The lab tells the
   learner to follow the relevant internal policy instead and never invents
   one.
3. **The case file states every fact the answer depends on.** That means the
   date each clock starts from, who received what, which record links to
   which transaction, and that no bar applies (such as an earlier
   acceptance). Sol found this gap in most drafted labs.
4. **Teach the narrow rule, not the slogan.** Rules about sensitive data say
   where they apply, for example "never in emails or case notes". Don't
   write "never anywhere" when the rulebook allows the data in a specific
   document.
5. **Exercise dates are labelled honestly.** When a time frame is secondary,
   the scorer calls it the "exercise deadline" and the decision screen says
   where to confirm it. It never says the case "would be lost".
6. **Keep the issuer-facing draft separate from internal notes.** When a lab
   also scores an internal action (an escalation or a risk note), the task
   asks for two labelled entries in the response field.
7. **All cases are synthetic.** Organizations, people, reference numbers and
   amounts are made up. Never use the learner's real employer or customers.

## Workflow

1. **Scope** the modules and tiers, then write `sources/` and the fact sheet.
2. **Copy the engine** into a new folder under `~/local-apps`. Fill the
   `[lab-key]` in `engine.js` and the `[...]` placeholders in
   `shell.html`, `build.py` and `briefs/common.txt`, then rewrite the
   domain hooks (listed below).
3. **Write `content.js` by hand.** It holds TIERS, COMPS, LEVELS, the code
   lists, DIAG, EX, GEN, MODULES (with Module 1 complete and the rest as
   planned stubs), LABS.lab1, ARENA and GLOSSARY. Every lab starts with the
   task in one sentence, three start steps and an easier worked case.
4. **Draft Modules 2 to N** with `scripts/draft.sh`. It sends one sealed
   OpenCode request per module, in sequence, attaching `content.js` and only
   that module's source excerpts. Each draft is a single `REG(N, {...})`
   call. Copy the block from `REG(` to the last `);` into `modules/modN.js`.
5. **Validate**: `node validate.js modules/*.js` checks lesson fields, exercise
   rules, lab fields, codes against the right list, decision values, dates in
   yyyy-mm-dd, a mix of right and wrong evidence, three start steps and no
   full card numbers.
6. **Sol reviews each module.** Run `scripts/review.sh` once per module.
   Reviews can run in parallel. Apply the exact replacement text with a
   script that fails unless each anchor matches exactly once. Re-validate
   after each module.
7. **Build, self-test, sweep.** Wrap `dist/[lab].html` in a doctype and
   viewport, serve it, open `#selftest`, then visit every route at desktop
   and at 375 px. Check overflow with `documentElement.clientWidth`, not
   `innerWidth`, which misreports in the preview pane.
8. **Publish** with the standard capabilities and report what Sol corrected
   and which facts are secondary.

## Domain hooks in `engine.js`

The engine still reads as Dispute Desk in these places. Rewrite them for
the new domain:

| Hook | What to change |
|---|---|
| `KEY` | The new localStorage key |
| `vHome` hero and sources notice | Subject line and where the rules come from |
| `codeOptions`, `codeLabel` | Map `l.network` to the new code lists (Dispute Desk uses `VISA_CONDITIONS` and `MC_CODES`) |
| `scoreCase` late-date message | The consequence of a missed deadline under the new rules |
| The decision screen in `vLab` | The labels for act and accept, and the deadline-counting hint |
| `vRef` | Stage and time-limit tables and the code-list tables |
| `ACH` | Achievements tied to networks |
| The self-test check for "every lab answer uses a code from its network's list" | Keep it; it depends on `codeOptions` |

## Errors

| Symptom | Fix |
|---|---|
| A module's draft ran without its sources | macOS bash 3.2 has no `declare -A`; use the `src()` case function in `draft.sh` |
| Two OpenCode drafts failed with "database is locked" | Run them in sequence; only Sol reviews run in parallel |
| A replacement script hits two matches | Anchor on the indentation or the following text; a label often appears in both a fact row and an option |
| An automated sweep produced a table with gaps or wrong clocks | Don't publish it. Teach those rules in the lessons Sol reviewed |
| The sweep reports overflow on every page | It measured `innerWidth`; use `documentElement.clientWidth` |
