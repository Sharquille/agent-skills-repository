// The page for all chapter labs. It shows what server.py says, and never builds HTML
// from text: every word goes in with textContent.
"use strict";
const $ = (id) => document.getElementById(id);
const HOURS = 3600, AGAIN_AFTER = 21 * 24 * HOURS, MANY_HINTS = 2;
let course = null, place = [], on = {}, doing = null, result = null, reading = {}, drawn = "", lost = false, answer = "", game = null, subs = null;

function make(tag, about = {}, ...inside) {
  const made = document.createElement(tag);
  for (const [name, value] of Object.entries(about)) {
    if (name.startsWith("on")) made.addEventListener(name.slice(2), value);
    else if (value === true) made.setAttribute(name, "");
    else if (value !== false && value != null) made.setAttribute(name, value);
  }
  made.append(...inside.filter((part) => part != null && part !== false));
  return made;
}

// The small part of Markdown that the labs use.
function words(text) {
  return text.split(/(`[^`]+`|\*\*.+?\*\*|\*[^*\s][^*]*\*|\[[^\]]+\]\(https?:[^)\s]+\))/).map((part) => {
    if (/^`.+`$/.test(part)) return make("code", {}, part.slice(1, -1));
    if (/^\*\*.+\*\*$/.test(part)) return make("strong", {}, ...words(part.slice(2, -2)));
    if (/^\*.+\*$/.test(part)) return make("em", {}, ...words(part.slice(1, -1)));
    const link = part.match(/^\[(.+)\]\((https?:.+)\)$/);
    return link ? make("a", { href: link[2], target: "_blank", rel: "noreferrer" }, link[1]) : part;
  });
}
const COMMAND = /^(.*): `([^`]+)`$/s; // at the end of a line, it gets a box of its own, with a button
function box(command) {
  const machine = command.match(/lab\.sh shell ([a-z0-9-]+)$/);
  return make("div", { class: "command" }, make("code", {}, command), make("div", {},
    machine && course.terminal && opener(place[0], machine[1]), on[place[0]] && /lab\.sh wireshark$/.test(command) && shark(place[0]),
    on[place[0]] && /lab\.sh screen$/.test(command) && screen(place[0]),
    make("button", { type: "button", "aria-label": "Copy the command " + command, onclick: () => copy(command) }, "Copy")));
}
function line(text) {
  const command = text.match(COMMAND);
  return command ? [...words(command[1] + ":"), box(command[2])] : words(text);
}
// A task: what to do stands out, and below it is how. With the mouse, each click gets a line of its own.
const SENTENCE = /(?:`[^`]*`|\*\*.+?\*\*|[^`*])+?(?:[.?!]\)?(?= |$)|:?$)/gs;
function task(text, mouse) {
  const command = text.match(COMMAND), [what, ...how] = (command ? command[1] + ":" : text).match(SENTENCE).map((one) => one.trim());
  return [make("p", { class: "what" }, ...words(what)), how.length > 0 && (mouse ? make("ul", {}, ...how.join("\n").replaceAll("?\n", "? ").split("\n").map((one) => make("li", {}, ...words(one)))) : make("p", {}, ...words(how.join(" ")))), command && box(command[2])];
}
function prose(text) {
  return text.split(/\n\s*\n/).filter((block) => block.trim()).map((block) => {
    const lines = block.trim().split("\n");
    if (/^## /.test(block)) return make("h3", {}, ...words(block.slice(3)));
    if (/^# /.test(block)) return make("h2", {}, ...words(block.slice(2)));
    if (lines.every((l) => /^- /.test(l))) return make("ul", {}, ...lines.map((l) => make("li", {}, ...line(l.slice(2)))));
    if (lines.every((l) => /^\d+\. /.test(l))) return make("ol", {}, ...lines.map((l) => make("li", {}, ...line(l.replace(/^\d+\. /, "")))));
    if (lines.every((l) => /^\|/.test(l))) {
      const rows = lines.filter((l) => !/^[|\s:-]+$/.test(l)).map((l) => l.replace(/^\||\|$/g, "").split("|"));
      return make("table", {}, ...rows.map((row, n) => make("tr", {}, ...row.map((cell) => make(n ? "td" : "th", {}, ...words(cell.trim()))))));
    }
    return make("p", {}, ...line(lines.join(" ")));
  });
}
// A new Terminal window, already on that machine.
const opener = (lab, machine) => make("button", { type: "button", "data-key": `terminal ${lab} ${machine}`, onclick: () => openApp(lab, "terminal", machine) }, "Open the Terminal");
const shark = (lab) => make("button", { type: "button", disabled: Boolean(doing), "data-key": "wireshark " + lab, onclick: () => openApp(lab, "wireshark") }, "Open in Wireshark");
const screen = (lab) => make("button", { type: "button", disabled: Boolean(doing), "data-key": "screen " + lab, onclick: () => openApp(lab, "screen") }, "Open Windows");
async function openApp(lab, action, value = "") {
  let said;
  if (action !== "terminal") { doing = { lab, action }; result = null; draw(); } // it has to fetch something first
  try { said = await call("api/do", { lab, action, value }); } catch (problem) { said = { ok: false, said: problem.message }; }
  if (action !== "terminal") doing = null;
  if (!said.ok && !lost) result = { lab, action, ok: false, said: said.said, checks: [] };
  draw();
}
async function copy(text) {
  try { await navigator.clipboard.writeText(text); } catch {
    const box = make("textarea", {}, text); // when the browser doesn't allow the first way
    document.body.append(box); box.select(); document.execCommand("copy"); box.remove();
  }
  const item = course.labs.find((lab) => lab.name === place[0])?.cases.find((one) => String(one.number) === place[1]);
  $("copied").textContent = item && onWindows(item) ? "Copied. In Windows, paste it with Command and V." : "Copied. Paste it in the Terminal.";
  $("copied").hidden = false;
  clearTimeout(copy.timer);
  copy.timer = setTimeout(() => { $("copied").hidden = true; }, 2500);
}

const onWindows = (item) => /lab\.sh screen`$/.test(item.steps[0]);
const now = () => Date.now() / 1000;
const day = (seconds) => new Date(seconds * 1000).toLocaleDateString("en-GB", { day: "numeric", month: "long" });
const count = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
const all = () => course.labs.flatMap((lab) => lab.cases.map((item) => ({ lab, item })));
const solved = (item) => item.times > 0;
const help = (n) => (n ? `with help ${n === 1 ? "once" : n === 2 ? "twice" : n + " times"}` : "without help");
const short = (lab) => lab.title.split(":")[0];
const go = (...to) => { location.hash = to.join("/"); };
function next() { // the case that is open, or else the first one that was never solved
  const open = all().filter(({ item }) => item.open && !solved(item)).sort((a, b) => b.item.started - a.item.started);
  return open[0] || all().find(({ item }) => !solved(item));
}
function again() {
  return all().filter(({ item }) => solved(item) && !item.open && (item.needed >= MANY_HINTS || now() - item.solved > AGAIN_AFTER))
    .sort((a, b) => b.item.needed - a.item.needed || a.item.solved - b.item.solved);
}

async function call(path, data) {
  let said;
  try {
    said = await fetch(path, data && { method: "POST", body: JSON.stringify(data) });
  } catch {
    lost = true;
    draw();
    throw new Error("The page has stopped.");
  }
  const body = await said.json();
  if (!said.ok) throw new Error(body.error);
  return body;
}
async function refresh() {
  const before = course, said = await call("api/labs");
  if (before && said.start !== before.start) { // another course has this address now
    lost = true;
    return draw();
  }
  if (before && said.version !== before.version) return location.reload();
  course = said;
  lost = false;
  for (const lab of course.labs) { // a case that was started in the Terminal
    const started = Math.max(...lab.cases.map((item) => item.started));
    const old = before && before.labs.find((l) => l.name === lab.name);
    if (now() - started < 8 * HOURS && started && (!old || started !== Math.max(...old.cases.map((item) => item.started))) && doing?.lab !== lab.name) look(lab.name);
  }
  draw();
}
async function look(name) { // is this lab on, and where?
  try {
    const { ok, said } = await call("api/do", { lab: name, action: "where" });
    if (doing?.lab === name) return;
    on[name] = ok && said.includes("machines are running") && { eve: said.includes("EVE-NG."), place: (said.match(/runs on (.+), with/) || [])[1] };
    draw();
  } catch { /* busy or gone: the next look will tell */ }
}
async function act(lab, action, value = "") {
  if (doing) return;
  const from = location.hash;
  doing = { lab: lab.name, action };
  result = null;
  draw();
  try {
    const said = await call("api/do", { lab: lab.name, action, value: String(value), case: place[1] });
    if (["case", "hint", "show"].includes(action) ? !said.ok : true) result = { lab: lab.name, action, ...said };
    if (action === "stop" && said.ok) { on[lab.name] = false; result = null; }
  } catch (problem) {
    result = { lab: lab.name, action, ok: false, said: problem.message, checks: [] };
  }
  doing = null;
  await refresh().catch(() => {});
  if (!["hint", "show", "stop"].includes(action) && !lost) await look(lab.name);
  if (action === "case") for (const name of Object.keys(on)) if (on[name] && name !== lab.name) look(name); // Windows stops the others
  if (location.hash !== from) return; // the learner has gone on already
  if (action === "show") document.querySelector("#path .command button")?.focus({ preventScroll: true });
  // What is new must be in sight.
  if (action === "case") scrollTo(0, 0);
  else if (action === "check" && document.querySelector(".after")) document.querySelector(".checks, .after").scrollIntoView({ block: "start" });
  else document.querySelector(action === "check" ? "#path .checks, .trouble" : action === "show" ? "#path .command, .trouble" : "#hints > :last-child, .trouble")?.scrollIntoView({ block: "center" });
}

// The page
function home() {
  const todo = next(), done = all().filter(({ item }) => solved(item)).length, repeat = again();
  const page = [make("h2", {}, done ? "Your progress" : "Start here")];
  if (!done) page.push(...prose("Each case starts with a complaint. You find out what is wrong, and repair it.\n\n1. Read the complaint, and press **Start this case**.\n2. Do the tasks, one at a time. The first line says what to do, and below it is which program to use. Type the command yourself in the **Terminal**, next to this window." + (course.terminal ? " **Open the Terminal** opens it on the right machine. When you start another case, old windows close by themselves." : "") + "\n3. Try it yourself first: a wrong command can't break anything outside the lab. Stuck? Many tasks have a hint, and **Show what to type** gives the full command. Both count as help.\n4. Press **Check my work**. Then the page explains what happened, shows other ways to do it, and opens the next case."));
  else page.push(make("p", {}, `You solved ${done} of ${count(all().length, "case")}.`));
  if (todo) page.push(make("div", { class: "buttons" }, make("button", { type: "button", class: "go", onclick: () => (todo.item.open || todo.lab.cases.some(solved) ? go(todo.lab.name, todo.item.number) : go(todo.lab.name)) },
    `${todo.item.open ? "Carry on with" : done ? "Next:" : "Start with"} ${short(todo.lab)}${todo.item.open || todo.lab.cases.some(solved) ? `, case ${todo.item.number}` : ""}`)));
  else page.push(make("p", {}, make("strong", {}, "Every case is solved.")));
  if (done) {
    page.push(make("h3", {}, "Do again"));
    page.push(make("p", {}, repeat.length ? "You needed help twice or more for these, or solved them more than three weeks ago. Try them again with less help." : "Nothing yet. A case comes back here if you needed help twice or more, or after three weeks."));
    if (repeat.length) page.push(make("ul", { class: "again" }, ...repeat.map(({ lab, item }) => make("li", {},
      make("div", {}, make("strong", {}, item.title), make("small", {}, `${short(lab)}, case ${item.number}. Solved on ${day(item.solved)} ${help(item.needed)}.`),
        item.topics.length > 0 && make("small", {}, "Exam topics: " + item.topics.join(", "))),
      make("button", { type: "button", "aria-label": "Open " + item.title, onclick: () => go(lab.name, item.number) }, "Open")))));
  }
  return page;
}
function working(lab) {
  const saying = { case: "Setting up. The first time takes a minute.", check: "Checking your work.", hint: "Getting the hint.", show: "Getting the command.", stop: "Stopping the lab.", wireshark: "Getting the recording. Wireshark opens in a moment.", screen: "Windows opens in a new tab in a moment." };
  return doing && doing.lab === lab.name && make("p", { class: "working", role: "status" }, saying[doing.action]);
}
// The step the learner is at. It is only for the eye, so the browser keeps it, for this attempt.
function steps(lab, item) {
  const key = `${course.start} ${lab.name}/${item.number}`;
  let kept = {};
  try { kept = JSON.parse(localStorage.getItem(key)) || {}; } catch { /* nothing kept */ }
  if (kept.started !== item.started) kept = { started: item.started, at: 0, open: 0 };
  return { ...kept, to(at, open) {
    localStorage.setItem(key, JSON.stringify({ started: item.started, at, open }));
    draw();
    const now = document.querySelector("#path [aria-expanded=true]");
    now?.focus({ preventScroll: true });
    now?.closest("li").scrollIntoView({ block: "nearest" });
  } };
}
// Wireshark has no button in the bar before the task that needs it.
const reached = (lab, item) => !item.open || steps(lab, item).at >= item.steps.findIndex((step) => /lab\.sh wireshark`$/.test(step));
const first = (text) => text.replace(COMMAND, "$1").match(SENTENCE)[0].replace(/[`*]|\.$/g, "");
// A task that is still to come has only its number: its words could give the answer away.
// The page checks from outside, so the learner can stay on the machine. Only EVE-NG's
// machines stay on when the next case starts, so there it says to leave.
const stay = (lab, text) => (on[lab.name].eve ? text : text.replace(/ Without the page,[^.]*\./, "").replace(/Type `exit`[^.]*\. (?:Then )?(\w)/, (_, letter) => letter.toUpperCase()));
function path(lab, item, reply) {
  const { at, open, to } = steps(lab, item), last = item.steps.length - 1;
  return make("ol", { id: "path" }, ...item.steps.map((step, n) => {
    const top = make("h4", {}, make("button", { type: "button", "aria-expanded": String(n === open), "data-key": "step " + n, onclick: () => to(at, n) },
      make("span", {}, n === open ? `Task ${n + 1} of ${last + 1}` : n === last ? "Check your work" : n > at ? `Task ${n + 1}` : first(step))));
    const box = make("li", { class: (n < at ? "done" : n > at ? "later" : "") + (n === open ? " open" : "") }, top);
    if (n !== open) return box;
    const check = () => act(lab, "check", item.asks ? answer : "");
    const hints = item.hints.filter((hint) => hint.task === n + 1), shown = hints.filter((hint) => hint.text);
    const more = shown.length < hints.length && make("button", { type: "button", "data-key": "hint", disabled: Boolean(doing), onclick: () => act(lab, "hint", String(n + 1)) }, `Hint ${shown.length + 1} of ${hints.length}`);
    const show = item.hidden.includes(n + 1) && make("button", { type: "button", "data-key": "show", disabled: Boolean(doing), onclick: () => act(lab, "show", String(n + 1)) }, "Show what to type");
    box.append(make("div", { class: "body" }, ...task(n === last ? stay(lab, step) : step, onWindows(item)).filter(Boolean),
      shown.length > 0 && make("ul", { id: "hints" }, ...shown.map((hint) => make("li", {}, ...line(hint.text)))),
      n < last && make("div", { class: "buttons" }, make("button", { type: "button", class: "go", "data-key": "done", onclick: () => to(Math.max(at, n + 1), n + 1) }, "Done, next task"), show, more),
      n === last && make("div", { class: "buttons" },
        item.asks && make("label", {}, `Your answer (${item.asks})`, make("input", { id: "answer", autocomplete: "off", autocapitalize: "off", spellcheck: "false", maxlength: 100, value: answer,
          oninput: (event) => { answer = event.target.value; }, onkeydown: (event) => { if (event.key === "Enter") check(); } })),
        make("button", { type: "button", class: "go", "data-key": "check", disabled: Boolean(doing), onclick: check }, "Check my work"), more),
      ...(n === last ? reply : [])));
    return box;
  }));
}
let way = ""; // the one that is open, or "lookup"
function ways(lab, item) {
  return make("ul", { class: "ways" }, ...item.ways.map(({ name, when, steps }, n) => {
    const key = `way ${lab.name}/${item.number} ${n}`, open = way === key;
    return make("li", {}, make("h4", {}, make("button", { type: "button", "aria-expanded": String(open), "data-key": key, onclick: () => { way = open ? "" : key; draw(); } }, make("span", {}, name))),
      make("p", {}, ...words(when)), open && make("ul", {}, ...steps.map((step) => make("li", {}, ...line(step)))));
  }));
}
const CISCO = `A Cisco switch or router explains itself. Try it at any prompt.

1. Type a question mark, without Enter. You get every word that you can type here: \`?\`
2. To see what can come after a word, type a space and a question mark behind it: \`show ip ?\`
3. To find a word that you half remember, leave out the space: \`sh?\`
4. Press the Tab key, and it finishes the word for you.

After the list, the words that you typed are still there. Finish the line, or delete it with Ctrl and U.

Does it stop at \`--More--\`? The space bar shows the next part, and \`q\` ends it.

This doesn't count as help.`;
function lookup(lab, item) {
  const open = way === "lookup", prompt = `\`${item.steps[0].match(/shell ([a-z0-9-]+)`$/)[1]}:~#\``;
  const two = lab.manuals.includes("openssl-doc") ? ["openssl req", "openssl-req"] : lab.manuals.includes("git-doc") && ["git log", "git-log"];
  return make("ul", { class: "ways" }, make("li", {}, make("h4", {}, make("button", { type: "button", "aria-expanded": String(open), "data-key": "lookup", onclick: () => { way = open ? "" : "lookup"; draw(); } }, make("span", {}, "How do I look up a command?"))),
    open && make("div", {}, ...prose(lab.cisco ? CISCO : `Most programs have a manual. Try it once with \`ssh\`. Type this in the Terminal, where the line starts with ${prompt}.

1. Open the manual. Type this, and press Enter: \`man ssh\`
2. Read on with the arrow keys.
3. Find a word in it, such as "port". Type a slash and the word, and press Enter. The line with that word moves to the top: \`/port\`
4. Press \`n\` to go to the next place with that word.
5. Press \`q\` to close the manual. The line starts with ${prompt} again.

For another program, type its name in place of \`ssh\`.${two ? ` \`${two[0]}\` is two words, so put a dash between them: \`man ${two[1]}\`` : ""}

Small programs, such as \`grep\`, only have a short text. You see it at once, and there is nothing to close.

This doesn't count as help.`))));
}
function casePage(lab, item) {
  const button = (say, action, value, about = {}) => make("button", { type: "button", disabled: Boolean(doing), onclick: () => act(lab, action, value), ...about }, say);
  // The lab holds one case at a time: the one that was started last.
  const here = on[lab.name] && item.open && lab.cases.every((other) => other.started <= item.started);
  const mine = result && result.lab === lab.name && result;
  const trouble = mine && !mine.ok && !mine.checks.length && make("p", { class: "trouble", role: "alert" }, mine.said);
  const page = [make("p", { class: "where" }, make("a", { href: "#" + lab.name }, lab.title), `. Case ${item.number} of ${lab.cases.length}`), make("h2", {}, item.title), make("blockquote", {}, ...prose(item.complaint))];

  if (solved(item) && !item.open) { // what happened, and where to go from here
    const then = lab.cases.find((one) => !solved(one));
    page.push(working(lab), trouble);
    if (mine?.action === "check" && mine.checks.length) page.push(checks(mine.checks));
    page.push(make("div", { class: "after" }, make("h3", {}, `Solved, ${help(item.needed)}`), ...prose(item.afterwards), item.topics.length > 0 && make("p", { class: "where" }, "Exam topics: " + item.topics.join(", "))));
    if (item.ways.length) page.push(make("h3", {}, "Ways to do it"), make("p", {}, "Compare them with what you did. " + (item.needed ? "Then do this case again without help: that proves you can do it alone." : "To try one, do this case again.")), ways(lab, item));
    page.push(make("div", { class: "buttons" },
      make("button", { type: "button", class: "go", onclick: () => { go(lab.name, ...(then ? [then.number] : [])); if (!then && on[lab.name] && !on[lab.name].eve) act(lab, "stop"); } }, then ? `Next: case ${then.number}, ${then.title}` : `Finish ${short(lab)}`),
      button("Do this case again", "case", item.number), on[lab.name] && button("Stop the lab", "stop")));
    return page;
  }
  if (item.brief) page.push(make("div", { class: "note" }, ...prose(item.brief)));
  if (!here) {
    const other = on[lab.name] && lab.cases.find((one) => one !== item && one.open && !solved(one) && one.started > item.started);
    const others = Object.keys(on).filter((name) => on[name] && !on[name].eve && name !== lab.name && (onWindows(item) || onWindows(course.labs.find((one) => one.name === name).cases[0])));
    page.push(others.length > 0 && make("p", {}, `Windows needs the server for itself. So this stops ${others.map((name) => short(course.labs.find((one) => one.name === name))).join(" and ")}, and a case that is open there starts from the beginning next time.`), other && make("p", {}, `This stops case ${other.number}, which you haven't finished.`), make("p", {}, `${count(item.steps.length, "task")}. Course ${item.notes.includes(",") ? "sections" : "section"} ${item.notes}.`),
      make("div", { class: "buttons" }, button(item.open ? "Start this case again" : "Start this case", "case", item.number, { class: "go" })),
      item.open && make("p", { class: "where" }, "The machines of this case are off. It starts from the beginning."), working(lab), trouble);
    return page;
  }
  const checking = doing?.action === "check" || mine?.action === "check";
  const reply = !checking ? [] : [working(lab), trouble, mine?.checks.length > 0 && make("p", {}, mine.ok ? "Everything is as it should be:" : "Each line says what must be true at the end. Something is still missing where it says Not yet:"), mine?.checks.length > 0 && checks(mine.checks), mine?.checks.length > 0 && !mine.ok && make("p", {}, "Click a task above to read it again. Many have their own hints."),
    mine?.checks.length > 0 && !mine.ok && make("div", {}, ...line((onWindows(item) ? "Did you close the tab with Windows? Then open it again: " : "Is the Terminal back at your own computer? Then go to the machine again first: ") + item.steps[0].match(/`[^`]*`$/)))];
  page.push(make("h3", {}, "Your tasks"), path(lab, item, reply));
  if (!checking) page.push(working(lab), trouble);
  if (lab.cisco || lab.manuals.length) page.push(lookup(lab, item));
  page.push(make("div", { class: "buttons" }, button("Start again", "case", item.number), button("Stop the lab", "stop")));
  return page;
}
let meanings = false; // is the list of words open?
// What these labs can tell about the learner. It locks nothing.
function ready(lab, after) {
  if (!lab.kept) return []; // page.sh was started before this was here
  const terms = lab.match.map(([word]) => word), cases = lab.cases.map((item) => item.number);
  const state = (what, all, left, name) => ({ ok: !left.length, words: `${all.length - left.length} of ${all.length} ${what}.` + (left.length && left.length < 5 ? ` Still to go: ${left.map(name).join(", ")}.` : "") });
  const rounds = (word) => lab.kept.words[word]?.[0] || 0, once = terms.filter((word) => rounds(word) === 1).length;
  const known = state("words right in two rounds", terms, terms.filter((word) => rounds(word) < 2), (word) => word);
  if (once) known.words += ` Right once so far: ${once}.`;
  const list = [
    terms.length > 0 && known,
    state("cases solved", cases, lab.cases.filter((item) => !solved(item)), (item) => `case ${item.number}`),
    state("cases solved without help", cases, cases.filter((number) => !lab.kept.alone.includes(number)), (number) => `case ${number}`)].filter(Boolean);
  return [make("h3", {}, after ? "Ready for the next chapter?" : `Finished with ${short(lab)}?`), checks(list),
    make("p", {}, list.every((one) => one.ok) ? "Yes, you are." : "You can go on at any time. This only shows how far you are."),
    terms.length > 0 && make("details", { class: "method", open: meanings, ontoggle: (event) => { meanings = event.target.open; } }, make("summary", {}, "The words of this chapter"),
      make("ul", {}, ...lab.match.map(([word, meaning]) => make("li", {}, ...words(`**${word}**: ${meaning}`)))))];
}
function chapterPage(lab) {
  const todo = lab.cases.filter((item) => item.open && !solved(item)).sort((a, b) => b.started - a.started)[0] || lab.cases.find((item) => !solved(item)), repeat = again().filter((one) => one.lab === lab);
  const page = [make("h2", {}, lab.title)];
  const after = course.labs[course.labs.indexOf(lab) + 1], elsewhere = next();
  if (todo) {
    page.push(make("p", {}, ...words(lab.about)));
    page.push(make("div", { class: "buttons" }, make("button", { type: "button", class: "go", onclick: () => go(lab.name, todo.number) }, `${todo.open ? "Carry on with" : lab.cases.some(solved) ? "Next:" : "Start with"} case ${todo.number}`), lab.match.length > 0 && make("button", { type: "button", onclick: () => go(lab.name, "match") }, "Match the words"), lab.subnets && make("button", { type: "button", onclick: () => go(lab.name, "subnets") }, "Practise subnets")));
  } else {
    page.push(make("div", { class: "after" }, make("h3", {}, `${short(lab)} is finished`), make("p", {}, ...words(lab.about.replace(/^After this lab you can/, "You can now"))),
      repeat.length > 0 && make("p", {}, `Worth doing again: ${repeat.map(({ item }) => `case ${item.number}`).join(", ")}.`)));
    page.push(make("div", { class: "buttons" }, elsewhere && make("button", { type: "button", class: "go", onclick: () => go((after && after.cases.some((item) => !solved(item)) ? after : elsewhere.lab).name) }, `Next: ${short(after && after.cases.some((item) => !solved(item)) ? after : elsewhere.lab)}`),
      lab.match.length > 0 && make("button", { type: "button", onclick: () => go(lab.name, "match") }, "Match the words"), lab.subnets && make("button", { type: "button", onclick: () => go(lab.name, "subnets") }, "Practise subnets"), lab.reading && make("button", { type: "button", onclick: () => go(lab.name, "read") }, "Read what the next exam adds")));
  }
  page.push(...ready(lab, after));
  page.push(make("h3", {}, "The cases"), make("ul", { class: "again" }, ...lab.cases.map((item) => make("li", {}, make("div", {}, make("strong", {}, `${item.number}. ${item.title}`),
    make("small", {}, item.open && !solved(item) ? "Started" : solved(item) ? `Solved on ${day(item.solved)}, ${help(item.needed)}` : `${count(item.steps.length, "task")}.${item.notes && ` Course ${item.notes.includes(",") ? "sections" : "section"} ${item.notes}`}`)),
    make("button", { type: "button", "aria-label": "Open " + item.title, onclick: () => go(lab.name, item.number) }, "Open")))));
  return page;
}
function checks(list) {
  return make("ul", { class: "checks", role: "status" }, ...list.map((one) => make("li", { class: one.ok ? "ok" : "" }, make("b", {}, one.ok ? "OK" : "Not yet"), one.words)));
}
function readingPage(lab) {
  if (reading[lab.name]) return prose(reading[lab.name]);
  call("api/reading?lab=" + encodeURIComponent(lab.name)).then(({ text }) => { reading[lab.name] = text; draw(); }).catch(() => {});
  return [make("p", {}, "One moment.")];
}
// Like the exam's questions that ask for the right word at each description. The words that were
// missed the last time come first, and then those that were right least often.
const mix = (list) => list.map((one) => [Math.random(), one]).sort(([a], [b]) => a - b).map(([, one]) => one);
function newGame(lab) {
  const [right, missed] = [0, 1].map((n) => (word) => lab.kept?.words[word]?.[n] || 0);
  const pairs = mix(mix(lab.match).sort(([a], [b]) => missed(b) - missed(a) || right(a) - right(b)).slice(0, 6));
  game = { lab: lab.name, pairs, words: pairs.map(([word]) => word).sort(), chosen: pairs.map(() => ""), checked: false };
}
function checkWords(lab) {
  if (!game.sent) { // only the first try tells what the learner knew
    const [right, missed] = [true, false].map((ok) => game.pairs.filter(([word], n) => (game.chosen[n] === word) === ok).map(([word]) => word));
    call("api/words", { lab: lab.name, right, missed }).then(refresh).catch(() => {});
  }
  game.checked = game.sent = true;
  draw();
}
function matchPage(lab) {
  if (game?.lab !== lab.name) newGame(lab);
  const right = game.pairs.filter(([word], n) => game.chosen[n] === word).length, done = game.checked && right === game.pairs.length;
  return [make("p", { class: "where" }, make("a", { href: "#" + lab.name }, lab.title)), make("h2", {}, "Match the words"), make("p", {}, "Choose the right word for each description. Every word fits once. Your first try counts, and words that you miss come back first. New to these words? Read them first, on the chapter's page." + (lab.cases.some((one) => one.notes) ? " The exam has questions like this." : "")),
    make("ol", { class: "match" }, ...game.pairs.map(([word, meaning], n) => {
      const ok = game.chosen[n] === word;
      return make("li", {}, make("label", {}, make("span", {}, ...words(meaning)), make("select", { disabled: done, "data-key": "match " + n, onchange: (event) => { game.chosen[n] = event.target.value; game.checked = false; draw(); } },
        make("option", { value: "" }, "Choose"), ...game.words.map((one) => make("option", { value: one, selected: game.chosen[n] === one }, one)))),
        game.checked && make("b", { class: ok ? "ok" : "" }, ok ? "OK" : "Not yet"));
    })),
    game.checked && make("p", { role: "status" }, done ? "All right." : `${right} of ${game.pairs.length} are right. Change the others, and check again.`),
    make("div", { class: "buttons" }, done ? make("button", { type: "button", class: "go", "data-key": "match go", onclick: () => { newGame(lab); draw(); scrollTo(0, 0); } }, "Six more words")
      : make("button", { type: "button", class: "go", "data-key": "match go", disabled: game.chosen.includes(""), onclick: () => checkWords(lab) }, "Check my answers"),
      done && make("button", { type: "button", onclick: () => go(lab.name) }, "Back to " + short(lab)))];
}
// A round of subnet questions. Nothing is saved, and the answers stay while the page redraws.
function newSubs(lab, level) {
  const questions = Subnets.round(level);
  subs = { lab: lab.name, level, questions, method: subs?.method === true, typed: questions.map(() => ""), checked: false, shown: questions.map(() => false) };
}
function subnetsPage(lab) {
  if (subs?.lab !== lab.name) newSubs(lab, "easy");
  const filled = () => subs.typed.every((text) => text.trim() !== "");
  const check = () => { if (!filled()) return; subs.checked = true; subs.shown = subs.questions.map(() => false); draw(); };
  const another = (level) => { newSubs(lab, level); draw(); scrollTo(0, 0); };
  const right = subs.questions.map((question, n) => Subnets.right(question, subs.typed[n]));
  const rightCount = right.filter(Boolean).length, done = subs.checked && rightCount === subs.questions.length;
  return [make("p", { class: "where" }, make("a", { href: "#" + lab.name }, lab.title)), make("h2", {}, "Practise subnets"),
    make("details", { class: "method", open: subs.method, ontoggle: (event) => { subs.method = event.target.open; } }, make("summary", {}, "How do I calculate this?"), ...prose(lab.subnets.replace(/^# .+\n/, ""))),
    make("ol", { class: "subnets" }, ...subs.questions.map((question, n) => {
      const ok = subs.checked && right[n], wrong = subs.checked && !right[n];
      return make("li", {}, make("label", {}, question.ask, make("small", {}, question.label),
          make("input", { value: subs.typed[n], autocomplete: "off", autocapitalize: "off", spellcheck: "false", "data-key": "subnet answer " + n, disabled: done,
            oninput: (event) => { subs.typed[n] = event.target.value; if (subs.checked) { subs.checked = false; subs.shown = subs.questions.map(() => false); } draw(); },
            onkeydown: (event) => { if (event.key === "Enter") check(); } })),
        subs.checked && make("b", { class: ok ? "ok" : "" }, ok ? "OK" : "Not yet"),
        wrong && make("button", { type: "button", "data-key": "subnet how " + n, onclick: () => { subs.shown[n] = !subs.shown[n]; draw(); } }, subs.shown[n] ? "Hide how" : "Show how"),
        wrong && subs.shown[n] && make("ol", { class: "how" }, ...question.how.map((step) => make("li", {}, step))));
    })),
    subs.checked && make("p", { role: "status" }, done ? "All six are right." : `${rightCount} of ${subs.questions.length} are right. Change the others, and check again.`),
    make("div", { class: "buttons" },
      done && make("button", { type: "button", class: "go", "data-key": "subnet again", onclick: () => another(subs.level) }, "Six new questions"),
      done && make("button", { type: "button", "data-key": "subnet level", onclick: () => another(subs.level === "easy" ? "hard" : "easy") }, subs.level === "easy" ? "Six harder ones" : "Six easier ones"),
      !done && make("button", { type: "button", class: "go", "data-key": "subnet check", disabled: !filled(), onclick: check }, "Check my answers"))];
}
function chapters(lab, item) {
  return course.labs.flatMap((one) => {
    const done = one.cases.filter(solved).length, open = one === lab;
    const [, number = "", name] = one.title.match(/^Chapter (\d+):? (.+)$/) || [, , one.title];
    const top = make("button", { type: "button", class: "chapter" + (done === one.cases.length ? " done" : ""), "aria-expanded": String(open), "aria-current": open && !place[1] && "page", "aria-label": `${one.title}, ${done} of ${one.cases.length} solved`, "data-key": one.name, onclick: () => go(one.name) }, make("b", {}, number), make("span", {}, name[0].toUpperCase() + name.slice(1)), make("small", {}, `${done}/${one.cases.length}`));
    if (!open) return [top];
    return [top, make("ul", {}, ...one.cases.map((c) => make("li", {}, make("button", { type: "button", "data-key": `${one.name}/${c.number}`, class: "case" + (solved(c) ? " done" : c.open ? " started" : ""),
      "aria-current": c === item && "page", onclick: () => go(one.name, c.number) }, make("span", {}, c.title), make("small", {}, solved(c) ? "solved" : c.open ? "started" : "")))),
      one.match.length > 0 && make("li", {}, make("button", { type: "button", "data-key": one.name + "/match", class: "reading", "aria-current": place[1] === "match" && "page", onclick: () => go(one.name, "match") }, "Match the words")),
      one.subnets && make("li", {}, make("button", { type: "button", "data-key": one.name + "/subnets", class: "reading", "aria-current": place[1] === "subnets" && "page", onclick: () => go(one.name, "subnets") }, "Practise subnets")),
      one.reading && make("li", {}, make("button", { type: "button", "data-key": one.name + "/read", class: "reading", "aria-current": place[1] === "read" && "page", onclick: () => go(one.name, "read") }, "Reading: the next exam")))];
  });
}
function onNow() {
  return Object.entries(on).filter(([, state]) => state).map(([name, state]) => {
    const lab = course.labs.find((one) => one.name === name), item = lab.cases.reduce((a, b) => (b.started > a.started ? b : a));
    return make("p", {}, make("span", {}, "On now: ", make("a", { href: `#${name}/${item.number}` }, `${short(lab)}, case ${item.number}`), state.eve ? ", in EVE-NG" : `, on ${state.place}`),
      onWindows(item) ? screen(name) : course.terminal && opener(name, item.steps[0].match(/shell ([a-z0-9-]+)`$/)[1]), item.recording && reached(lab, item) && shark(name),
      state.eve ? "To stop it, go to EVE-NG: More actions, Stop all nodes." : make("button", { type: "button", disabled: Boolean(doing), "data-key": "stop " + name, onclick: () => act(lab, "stop") }, "Stop"));
  });
}
function draw() {
  if (lost) {
    const start = course ? course.start : "page.sh";
    drawn = "";
    $("on").replaceChildren();
    $("main").replaceChildren(make("h2", {}, "This page has stopped"), make("p", {}, ...line("Your progress is saved. To open the page again, type this in the Terminal: `" + start + "`")));
    return;
  }
  if (!course) return;
  const lab = course.labs.find((one) => one.name === place[0]), item = lab && lab.cases.find((one) => String(one.number) === place[1]);
  const state = JSON.stringify([course, place, on, doing, result, way, game, subs, reading[place[0]], item && steps(lab, item)]);
  if (state === drawn) return; // so that a click or selected text isn't lost every few seconds
  drawn = state;
  const old = document.activeElement, key = old?.dataset?.key || old?.id, at = old?.selectionStart;
  $("title").replaceChildren(...course.title.split(/(?= \S+$)/).map((part) => make("span", {}, part)));
  const done = all().filter((one) => solved(one.item)).length;
  $("bar").max = all().length; $("bar").value = done;
  $("count").textContent = `${done} of ${all().length} solved`;
  $("on").replaceChildren(...onNow());
  $("chapters").replaceChildren(...chapters(lab, item));
  $("main").replaceChildren(...(item ? casePage(lab, item) : lab && place[1] === "read" ? readingPage(lab) : lab && place[1] === "match" && lab.match.length ? matchPage(lab) : lab && place[1] === "subnets" && lab.subnets ? subnetsPage(lab) : lab ? chapterPage(lab) : home()).filter(Boolean));
  document.title = (item ? item.title : lab ? short(lab) : "Progress") + " - " + course.title;
  const same = key && ([...document.querySelectorAll("[data-key]")].find((one) => one.dataset.key === key) || $(key));
  if (same) { same.focus({ preventScroll: true }); if (typeof at === "number" && same.setSelectionRange) same.setSelectionRange(at, at); }
}
function move() {
  place = location.hash.slice(1).split("/");
  if (!place[0]) place = [];
  result = null; answer = ""; game = null; subs = null; meanings = false;
  draw();
  scrollTo(0, 0);
}
addEventListener("hashchange", move);
function lookAgain() { // a lab may have been stopped in the Terminal
  if (document.hidden || doing) return;
  refresh().catch(() => {});
  for (const name of Object.keys(on)) if (on[name]) look(name);
}
document.addEventListener("visibilitychange", lookAgain);
addEventListener("focus", lookAgain);
setInterval(lookAgain, 30000);
setInterval(() => { if (!document.hidden && !doing) refresh().catch(() => {}); }, 5000);
place = location.hash.slice(1).split("/").filter(Boolean);
refresh().catch(() => {});
