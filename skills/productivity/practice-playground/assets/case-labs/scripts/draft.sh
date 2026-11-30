#!/bin/bash
# Draft modules with one sealed OpenCode request each, in sequence (OpenCode lanes share one SQLite state).
# Usage from the lab folder: ORCH=<agent-orchestra>/scripts MODS="2 3 4" bash scripts/draft.sh
# Edit src() so each module gets only the source excerpts it needs. macOS bash 3.2 has no associative arrays.
cd "$(dirname "$0")/.." || exit 1
: "${ORCH:?set ORCH to the agent-orchestra scripts folder}"
MODEL=${MODEL:-opencode-go/kimi-k3.1-pro}
src() { case $1 in
  2) echo "sources/part-a.txt";;
  *) echo "sources/facts.txt";;
esac; }
mkdir -p drafts; : > drafts/run.log
for n in ${MODS:?set MODS, e.g. MODS="2 3 4"}; do
  args=(--model "$MODEL" --sealed --timeout 900 --file content.js)
  for f in $(src "$n"); do args+=(--file "$f"); done
  "$ORCH/consult-opencode.sh" "${args[@]}" -- "$(cat briefs/common.txt)

$(cat "briefs/mod$n.txt")" > "drafts/mod$n.js" 2> "drafts/mod$n.err"
  echo "mod$n exit=$? bytes=$(wc -c < "drafts/mod$n.js")" >> drafts/run.log
done
cat drafts/run.log
