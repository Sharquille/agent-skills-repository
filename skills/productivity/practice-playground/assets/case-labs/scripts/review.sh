#!/bin/bash
# Read-only Sol accuracy review of one module. Reviews can run in parallel.
# Usage from the lab folder: ORCH=<agent-orchestra>/scripts OUT=<scratch dir> bash scripts/review.sh modules/mod3.js rev-3
cd "$(dirname "$0")/.." || exit 1
: "${ORCH:?set ORCH}" "${OUT:?set OUT to a scratch folder}"
"$ORCH/orchestra-agent.sh" consult --model sol --reasoning high --cd . -- "Read-only accuracy review of a case-file training lab for [who the learner is]. Review $1 (lessons, exercises, lab, arena). content.js holds the shared constants and the already-reviewed Module 1 for style. Ground truth: the files in sources/ (official rules; the fact sheet labels each fact's source and confidence, and SECONDARY facts must tell the learner to confirm them). Check every rule, requirement, time limit and term against those sources; recompute every deadline with the source's counting rule and any condition-specific clock; confirm each multiple-choice item has exactly one defensible answer with accurate reasons; check that each case file states every fact its keyed answer depends on; check lab answers (code, decision, deadline, evidence) and worked examples; flag anything stated as fact that the sources don't support. Report only real errors, highest severity first, each with file, id and exact replacement text. Max 15." > "$OUT/$2.md" 2>/dev/null
echo "review $2 exit=$?" >> drafts/run.log
