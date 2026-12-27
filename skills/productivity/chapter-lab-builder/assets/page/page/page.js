// The page for all chapter labs. It shows what server.py says, and never builds HTML
// from text: every word goes in with textContent.
"use strict";
const $ = (id) => document.getElementById(id);
const HOURS = 3600, AGAIN_AFTER = 21 * 24 * HOURS, MANY_HINTS = 2;
let course = null, place = [], on = {}, doing = null, result = null, reading = {}, drawn = "", lost = false, answer = "";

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
function line(text) { // a command at the end of a line gets a box of its own, with a button
  const command = text.match(/^(.*): `([^`]+)`$/s);
  if (!command) return words(text);
  return [...words(command[1] + ":"), make("div", { class: "command" }, make("code", {}, command[2]),
    make("button", { type: "button", "aria-label": "Copy the command " + command[2], onclick: () => copy(command[2]) }, "Copy"))];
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
async function copy(text) {
  try { await navigator.clipboard.writeText(text); } catch {
    const box = make("textarea", {}, text); // when the browser doesn't allow the first way
    document.body.append(box); box.select(); document.execCommand("copy"); box.remove();
  }
  $("copied").hidden = false;
  clearTimeout(copy.timer);
  copy.timer = setTimeout(() => { $("copied").hidden = true; }, 2500);
}

const now = () => Date.now() / 1000;
const day = (seconds) => new Date(seconds * 1000).toLocaleDateString("en-GB", { day: "numeric", month: "long" });
const count = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
const all = () => course.labs.flatMap((lab) => lab.cases.map((item) => ({ lab, item })));
const solved = (item) => item.times > 0;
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
  const before = course;
  course = await call("api/labs");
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
  doing = { lab: lab.name, action };
  result = null;
  draw();
  try {
    const said = await call("api/do", { lab: lab.name, action, value: String(value) });
    if (action === "case" || action === "hint" ? !said.ok : true) result = { lab: lab.name, action, ...said };
    if (action === "stop" && said.ok) { on[lab.name] = false; result = null; }
  } catch (problem) {
    result = { lab: lab.name, action, ok: false, said: problem.message, checks: [] };
  }
  doing = null;
  await refresh().catch(() => {});
  if (action !== "hint" && action !== "stop" && !lost) await look(lab.name);
  const reply = document.querySelector(".after"); // what is new must be in sight
  if (action === "check" && reply) (document.querySelector(".checks") || reply).scrollIntoView({ block: "start" });
  else if (action === "case") scrollTo(0, 0);
  else [...document.querySelectorAll("main .buttons")].at(-1)?.scrollIntoView({ block: "end" });
}

// The page
function home() {
  const todo = next(), done = all().filter(({ item }) => solved(item)).length, repeat = again();
  const page = [make("h2", {}, done ? "Your progress" : "Start here")];
  if (!done) page.push(...prose("Something is wrong in every case. You look at the evidence, repair it, and the lab checks your work.\n\nThis page tells you what to do. You type the commands in the **Terminal**. On a Mac: press Command and Space, type *Terminal*, and press Enter. Keep it next to this window."));
  else page.push(make("p", {}, `You solved ${done} of ${count(all().length, "case")}.`));
  if (todo) page.push(make("div", { class: "buttons" }, make("button", { type: "button", class: "go", onclick: () => go(todo.lab.name, todo.item.number) },
    `${todo.item.open ? "Carry on with" : done ? "Next:" : "Start with"} ${short(todo.lab)}, case ${todo.item.number}`)));
  else page.push(make("p", {}, make("strong", {}, "Every case is solved.")));
  if (done) {
    page.push(make("h3", {}, "Do again"));
    page.push(make("p", {}, repeat.length ? `These needed ${MANY_HINTS} hints or more, or are more than three weeks ago.` : `Nothing yet. A case comes here if it needed ${MANY_HINTS} hints or more, or after three weeks.`));
    if (repeat.length) page.push(make("ul", { class: "again" }, ...repeat.map(({ lab, item }) => make("li", {},
      make("div", {}, make("strong", {}, item.title), make("small", {}, `${short(lab)}, case ${item.number}. Solved on ${day(item.solved)} with ${count(item.needed, "hint")}.`),
        make("small", {}, "Exam topics: " + item.topics.join(", "))),
      make("button", { type: "button", "aria-label": "Open " + item.title, onclick: () => go(lab.name, item.number) }, "Open")))));
  }
  return page;
}
function working(lab) {
  const saying = { case: "Setting up. The first time takes a minute.", check: "Checking your work.", hint: "Getting the hint.", stop: "Stopping the lab." };
  return doing && doing.lab === lab.name && make("p", { class: "working", role: "status" }, saying[doing.action]);
}
function casePage(lab, item) {
  const button = (say, action, value, about = {}) => make("button", { type: "button", disabled: Boolean(doing), onclick: () => act(lab, action, value), ...about }, say);
  // The lab holds one case at a time: the one that was started last.
  const here = on[lab.name] && item.open && lab.cases.every((other) => other.started <= item.started);
  const finished = solved(item) && !item.open, mine = result && result.lab === lab.name && result;
  const page = [make("p", { class: "where" }, `${lab.title}. Case ${item.number} of ${lab.cases.length}`), make("h2", {}, item.title), make("blockquote", {}, ...prose(item.complaint))];
  const trouble = mine && !mine.ok && !mine.checks.length && make("p", { class: "trouble", role: "alert" }, mine.said);

  if (finished) {
    const after = all(), at = after.findIndex((one) => one.item === item), then = after.slice(at + 1).find((one) => !solved(one.item)) || next();
    page.push(working(lab), trouble);
    if (mine?.action === "check" && mine.checks.length) page.push(checks(mine.checks));
    page.push(make("div", { class: "after" }, make("h3", {}, `Solved, with ${item.needed ? count(item.needed, "hint") : "no hints"}`), ...prose(item.afterwards), make("p", { class: "where" }, "Exam topics: " + item.topics.join(", "))));
    page.push(make("div", { class: "buttons" },
      then && make("button", { type: "button", class: "go", onclick: () => go(then.lab.name, then.item.number) }, `Next: ${short(then.lab)}, case ${then.item.number}`),
      button("Do this case again", "case", item.number), on[lab.name] && button("Stop the lab", "stop")));
    return page;
  }
  if (!here) page.push(make("div", { class: "buttons" }, button(item.open ? "Start this case again" : "Start this case", "case", item.number, { class: "go" })),
    make("p", { class: "where" }, item.open ? "The machines of this case are off. It starts from the beginning." : "This starts the machines. Then do the steps below."));
  page.push(!here && working(lab), !here && trouble);
  page.push(make("h3", {}, "Your job"), make("div", { class: here ? "" : "off" }, ...prose(item.job)));
  if (!here) return page;

  if (item.hints.length) page.push(make("h3", {}, "Hints"), make("ol", {}, ...item.hints.map((hint) => make("li", {}, ...line(hint)))));
  const box = item.asks && make("label", {}, `Your answer, in place of ${item.asks}`, make("input", { id: "answer", autocomplete: "off", autocapitalize: "off", spellcheck: "false", maxlength: 100, value: answer,
    oninput: (event) => { answer = event.target.value; }, onkeydown: (event) => { if (event.key === "Enter") act(lab, "check", answer); } }));
  page.push(make("h3", {}, "Did it work?"), working(lab), trouble);
  if (mine?.checks.length) page.push(checks(mine.checks), !mine.ok && make("p", {}, "Not solved yet. You can go on where you were."));
  page.push(make("div", { class: "buttons" }, box, make("button", { type: "button", class: "go", disabled: Boolean(doing), onclick: () => act(lab, "check", item.asks ? answer : "") }, "Check my work"),
    button(item.hints.length < item.of ? `Hint ${item.hints.length + 1} of ${item.of}` : "No more hints", "hint", "", item.hints.length < item.of ? {} : { disabled: true }),
    button("Start again", "case", item.number), button("Stop the lab", "stop")));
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
function chapters(lab, item) {
  return course.labs.flatMap((one) => {
    const done = one.cases.filter(solved).length, open = one === lab;
    const top = make("button", { type: "button", class: "chapter" + (done === one.cases.length ? " done" : ""), "aria-expanded": String(open), "data-key": one.name,
      onclick: () => (open ? go() : go(one.name, (one.cases.find((c) => !solved(c)) || one.cases[0]).number)) }, make("span", {}, one.title), make("span", {}, `${done} of ${one.cases.length}`), make("progress", { max: one.cases.length, value: done, "aria-hidden": "true" }));
    if (!open) return [top];
    return [top, make("ul", {}, ...one.cases.map((c) => make("li", {}, make("button", { type: "button", "data-key": `${one.name}/${c.number}`, class: "case" + (solved(c) ? " done" : c.open ? " started" : ""),
      "aria-current": c === item && "page", onclick: () => go(one.name, c.number) }, make("span", {}, c.title), make("small", {}, solved(c) ? "solved" : c.open ? "started" : "")))),
      one.reading && make("li", {}, make("button", { type: "button", "data-key": one.name + "/read", class: "reading", "aria-current": place[1] === "read" && "page", onclick: () => go(one.name, "read") }, "Reading: the next exam")))];
  });
}
function onNow() {
  return Object.entries(on).filter(([, state]) => state).map(([name, state]) => {
    const lab = course.labs.find((one) => one.name === name), item = lab.cases.reduce((a, b) => (b.started > a.started ? b : a));
    return make("p", {}, make("span", {}, "On now: ", make("a", { href: `#${name}/${item.number}` }, `${short(lab)}, case ${item.number}`), state.eve ? ", in EVE-NG" : `, on ${state.place}`),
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
  const state = JSON.stringify([course, place, on, doing, result, reading[place[0]]]);
  if (state === drawn) return; // so that a click or selected text isn't lost every few seconds
  drawn = state;
  const old = document.activeElement, key = old?.dataset?.key || old?.id, at = old?.selectionStart;
  $("title").textContent = course.title;
  const done = all().filter((one) => solved(one.item)).length;
  $("bar").max = all().length; $("bar").value = done;
  $("count").textContent = `${done} of ${all().length} solved`;
  $("on").replaceChildren(...onNow());
  $("chapters").replaceChildren(...chapters(lab, item));
  $("main").replaceChildren(...(item ? casePage(lab, item) : lab && place[1] === "read" ? readingPage(lab) : home()).filter(Boolean));
  document.title = (item ? item.title : lab && place[1] === "read" ? "Reading" : "Progress") + " - " + course.title;
  const same = key && ([...document.querySelectorAll("[data-key]")].find((one) => one.dataset.key === key) || $(key));
  if (same) { same.focus({ preventScroll: true }); if (same.id === "answer") same.setSelectionRange(at, at); }
}
function move() {
  place = location.hash.slice(1).split("/");
  if (!place[0]) place = [];
  result = null; answer = "";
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
