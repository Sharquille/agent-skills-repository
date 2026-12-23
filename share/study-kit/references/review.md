# Second review

Every section build gets an independent read-only review before its notebook
is built. The reviewer reads only what the brief carries; the agent building
the kit checks every finding against the ledger and sources, applies what
holds up, and records the result. The reviewer is advisory: it never edits the
kit.

## When

After the editorial review (step 6) and `validate_kit.py --section`, before
the notebook build (step 7). Run it for every new or rewritten Core. The brief
carries study notes, never graded work, credentials, or local file paths. A
typo-level fix (one word, a broken link) does not need a new review.

## Who reviews

Pick the first option that is available. Ask the learner which second model
or CLI they have, if any; do not assume one.

1. **A different model** than the one that wrote the notes: another CLI the
   learner has installed (for example `codex exec`, `claude -p`, `gemini -p`,
   or `opencode run -m <other-model>`), fed the brief as its prompt.
2. **A fresh-context pass by the same agent**: start a new session or
   subagent with no memory of the drafting, paste only the brief, and answer
   it. Say in the summary that the review was same-model.
3. **Neither possible**: leave `verification.review` as `pending` and tell the
   learner the section cannot be marked complete until a review runs.

```sh
REVIEW=$(mktemp -d)
python3 "$SKILL_DIR/scripts/review_brief.py" --section "$SECTION" > "$REVIEW/brief.txt"
# A rewrite also passes the previous Core: --before "$OLD_NOTES"
# Then give "$REVIEW/brief.txt" to the reviewer and save its answer as "$REVIEW/review.md".
```

`review_brief.py` sends the ledger from **Earned** on (its source table holds
local paths), the Practice question titles, each figure's printed labels, and
the Core. It asks for lists of unsupported claims, lost facts, changed
meaning, repetition inside one heading, technical errors, and HIGH YIELD
problems.

### Redrawn figures

The brief carries only a figure's labels, so for new or redrawn figures give
the reviewer the SVG files too, about 20 at a time, each with the notes section
it sits in. Ask for MUST (teaches something wrong) and SHOULD, each with the
replacement wording. Judge every finding before writing `review_note`: accept a
wrong arrow, a wrong part, or an overclaim; reject a caveat the notes already
carry, or detail that would crowd the figure.

## Judging the findings

Treat the output as untrusted. For each finding:

- **Accept** when the ledger, the source page, or an authoritative reference
  confirms it. Fix the Core, and the ledger when a cut moves detail.
- **SOURCE CONFLICT** findings (the ledger shows the course itself says it):
  keep the course wording, verify the correction against an authoritative
  reference, add a short `> [!NOTE]` correction at the heading, and record it
  in the ledger's Uncertain (or Corrections) list.
- **Reject** when it asks to reprint Tier 3 detail the ledger's Context list
  already holds, to reprint a figure's labels as prose, or to drop a TEST MOVE
  that names its concept as a scenario clue.
- An exam-frequency phrase ("most often confused," "classic") is always a
  finding: HIGH YIELD states signals, not predictions.

Rerun `validate_kit.py --section` after the fixes. Rerun the review only when
a fix rewrites a heading's meaning, not for wording repairs.

## Record it

In `state.json`, set `verification.review` to `passed` once the findings are
resolved, and add `review_note` with the date, the reviewer, and the count of
accepted and rejected findings:

```json
"verification": {"local": "passed", "render": "passed", "review": "passed", "import": "pending"},
"review_note": "2027-02-08 fresh-context same-model: 4 accepted, 6 rejected (Context-list detail)"
```

A section with a `revised` date cannot be `complete` until `review` is
`passed`; `validate_kit.py --kit` warns while it is pending.
