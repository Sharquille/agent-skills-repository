/* node validate.js modules/modN.js ... : loads content.js + drafts in a sandbox and checks case-lab module structure. */
const fs = require("fs"), vm = require("vm"), path = require("path");
const ctx = { console }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname, "content.js"), "utf8") + "\nthis.__ = { MODULES, EX, LABS, ARENA, COMPS, VISA_CONDITIONS, MC_CODES };", ctx);
const baseArena = new Set(ctx.__.ARENA.map(a => a.id));
const PAN = /\b(?:\d[ -]?){13,19}\b/;
let bad = 0; const err = (w, m) => { bad++; console.log(`  ✗ ${w}: ${m}`); };
const checkEx = (id, x, COMPS) => {
  if (!COMPS[x.comp]) err("ex " + id, "unknown comp " + x.comp);
  if (x.type === "mc" && (x.opts.length !== 4 || x.opts.filter(o => o[1]).length !== 1)) err("ex " + id, "mc needs 4 options, exactly one correct");
  if (x.type === "multi" && !(x.opts.filter(o => o[1]).length >= 2 && x.opts.some(o => !o[1]))) err("ex " + id, "multi needs 2+ correct and a wrong option");
  if (x.type === "fill" && (!x.answers || !x.answers.length || !/▢/.test(x.code || ""))) err("ex " + id, "fill needs answers and ▢");
  if (x.opts) x.opts.forEach(o => { if (!o[2]) err("ex " + id, "option without reason: " + o[0]); });
  if (PAN.test(JSON.stringify(x))) err("ex " + id, "looks like a full card number");
};
for (const file of process.argv.slice(2)) {
  console.log(file);
  const before = new Set(Object.keys(ctx.__.EX)); const arenaBefore = ctx.__.ARENA.length;
  try { vm.runInContext(fs.readFileSync(file, "utf8"), ctx, { filename: file }); } catch (e) { err(file, "does not run: " + e.message); continue; }
  const { MODULES, EX, LABS, ARENA, COMPS, VISA_CONDITIONS, MC_CODES } = ctx.__;
  const n = +(/mod(\d+)/.exec(file) || [])[1]; const m = MODULES.find(x => x.id === n);
  if (!m || m.planned) { err(file, "REG did not replace the planned module"); continue; }
  const all = Object.assign({}, EX); ARENA.forEach(a => all[a.id] = a);
  (m.lessons || []).forEach(l => { const w = "lesson " + l.id;
    for (const k of ["id", "title", "tier", "comp", "mins", "concept", "model", "facts", "example", "micro", "failure", "deeper", "check"]) if (l[k] == null) err(w, "missing " + k);
    if (l.example && !(l.example.case && Array.isArray(l.example.steps) && l.example.outcome)) err(w, "example needs case, steps, outcome");
    if (l.failure && !(l.failure.case && l.failure.what)) err(w, "failure needs case and what");
    if (!COMPS[l.comp]) err(w, "unknown comp " + l.comp);
    [l.micro, ...(l.check || [])].forEach(id => { if (!all[id]) err(w, "missing exercise " + id); }); });
  if ((m.lessons || []).length < 2) err(file, "fewer than 2 lessons");
  for (const [id, x] of Object.entries(EX)) if (!before.has(id)) checkEx(id, x, COMPS);
  ARENA.slice(arenaBefore).forEach(a => { if (baseArena.has(a.id)) err("arena " + a.id, "duplicate id"); if (!a.kind) err("arena " + a.id, "no kind"); checkEx(a.id, a, COMPS); });
  const l = LABS[m.lab]; if (!l) { err(file, "no lab"); continue; }
  for (const k of ["title", "network", "comps", "task", "start", "example", "caseText", "answer", "points", "review", "goals"]) if (l[k] == null) err("lab", "missing " + k);
  const codes = (l.network === "Mastercard" ? MC_CODES : VISA_CONDITIONS).map(c => c.code);
  if (!codes.includes(l.answer.code)) err("lab", `answer code ${l.answer.code} not in ${l.network} list`);
  if (l.example && l.example.answer && !codes.includes(l.example.answer.code)) err("lab", `example code ${l.example.answer.code} not in ${l.network} list`);
  if (!["respond", "accept"].includes(l.answer.decision)) err("lab", "decision must be respond or accept");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(l.answer.deadline)) err("lab", "deadline must be YYYY-MM-DD");
  const ev = l.answer.evidence || []; if (!(ev.some(e => e[1]) && ev.some(e => !e[1]))) err("lab", "evidence needs right and wrong items");
  if ((l.start || []).length !== 3) err("lab", "start needs exactly 3 steps");
  if (PAN.test(JSON.stringify(l))) err("lab", "looks like a full card number");
}
console.log(bad ? `${bad} problem(s)` : "all checks passed");
process.exit(bad ? 1 : 0);
