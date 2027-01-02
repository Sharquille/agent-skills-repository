// Draws the practice exam, with the helpers of page.js. The browser keeps the answers, so closing the page
// loses nothing, but the clock goes on.
"use strict";
let questions = null, timed = { running: null, last: null, done: [] }, sure = false, shown = "mistakes", asking = false;
const KEPT = () => `${course.start} practice exam`;
function keepTimed() { try { localStorage.setItem(KEPT(), JSON.stringify(timed)); } catch { /* only until the page closes */ } }
function readTimed() { try { timed = { running: null, last: null, done: [], ...JSON.parse(localStorage.getItem(KEPT())) }; } catch { /* nothing yet */ } }
async function getQuestions() {
  if (asking) return;
  asking = true;
  try { questions = await call("api/practice"); draw(); } catch { /* the page says that it has stopped */ }
  asking = false;
}
const left = () => course.practice.minutes * 60 - Math.floor(now() - timed.running.since);
const clock = (seconds) => [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60].map((n, place) => (place ? String(n).padStart(2, "0") : n)).join(":");
function timeUp() { // also gets the questions when they are needed, and throws away what doesn't fit them
  if (!timeUp.read) { readTimed(); timeUp.read = true; }
  if (!course.practice || (!timed.running && place[0] !== "practice")) return;
  if (!questions) return void getQuestions();
  if (timed.running && !Timed.fits(questions, timed.running)) { timed.running = null; keepTimed(); }
  if (timed.last && !Timed.fits(questions, timed.last)) { timed.last = null; keepTimed(); }
  if (timed.running && left() <= 0) finishTimed(true);
}
function finishTimed(late = false) {
  timed.last = { ...Timed.result(questions, timed.running, now()), late };
  const { when, percent, seconds } = timed.last;
  timed.done = [...timed.done, { when: late ? timed.running.since + questions.minutes * 60 : when, percent, seconds }];
  timed.running = null; sure = false; shown = "mistakes";
  keepTimed();
}
setInterval(() => {
  if (!course?.practice || !timed.running || lost) return;
  if (left() <= 0) return draw();
  const text = clock(left());
  for (const one of document.querySelectorAll(".clock")) { one.textContent = text; one.classList.toggle("soon", left() < 300); }
}, 1000);
addEventListener("storage", (event) => { if (course && event.key === KEPT()) { readTimed(); draw(); } }); // the exam in another tab

function timedLink() {
  if (!course.practice) return [];
  const best = Math.max(...timed.done.map((one) => one.percent));
  return [make("button", { type: "button", class: "chapter", "data-key": "practice", "aria-current": place[0] === "practice" && "page", onclick: () => go("practice") }, make("b", {}, ""), make("span", {}, "Practice exam"),
    timed.running ? make("small", { class: "clock" }, clock(Math.max(left(), 0))) : make("small", {}, timed.done.length ? `${best}%` : ""))];
}
const sitting = () => { const run = timed.running, all = Object.fromEntries(Timed.all(questions).map((one) => [one.id, one])); return { run, list: run.order.map((id) => all[id]) }; };
function turn(to) { timed.running.at = to; sure = false; keepTimed(); draw(); scrollTo(0, 0); }
function timedNumbers() {
  const { run, list } = sitting(), have = list.filter((one) => Timed.answered(one, run.answers[one.id])).length;
  return [make("p", { class: "where" }, `${have} of ${list.length} answered`), make("ol", { class: "numbers" }, ...list.map((one, n) => {
    const full = Timed.answered(one, run.answers[one.id]), flag = run.flags.includes(one.id);
    return make("li", {}, make("button", { type: "button", "data-key": "number " + n, class: (full ? "full" : "") + (flag ? " flag" : ""), "aria-current": n === run.at && "step",
      "aria-label": `Question ${n + 1}, ${full ? "answered" : "no answer yet"}${flag ? ", flagged" : ""}`, onclick: () => turn(n) }, String(n + 1)));
  })), make("p", { class: "where" }, "Dark: answered. Dot: flagged."), make("button", { type: "button", "data-key": "practice end", onclick: () => { sure = true; draw(); scrollTo(0, 0); } }, "Finish the exam")];
}
function timedPage() {
  if (!questions) return [make("p", { class: "working", role: "status" }, "Getting the questions.")];
  return timed.running ? timedQuestion() : place[1] === "review" && timed.last ? timedReview() : timedStart();
}
function timedQuestion() {
  const { run, list } = sitting(), one = list[run.at], answer = run.answers[one.id], flag = run.flags.includes(one.id), last = run.at === list.length - 1;
  const change = (how) => { how(); keepTimed(); draw(); };
  const open = list.filter((each) => !Timed.answered(each, run.answers[each.id])).length;
  const top = make("div", { class: "sitting" }, make("span", {}, `Question ${run.at + 1} of ${list.length}`), make("span", { class: "clock" + (left() < 300 ? " soon" : ""), role: "timer", "aria-label": "Time left" }, clock(left())),
    make("button", { type: "button", "data-key": "flag", "aria-pressed": String(flag), onclick: () => change(() => { run.flags = flag ? run.flags.filter((id) => id !== one.id) : [...run.flags, one.id]; }) }, flag ? "Flagged" : "Flag for later"));
  if (sure) return [top, make("div", { class: "after" }, make("h3", {}, "Finish the exam?"),
    make("p", {}, open ? `${count(open, "question")} ${open === 1 ? "has" : "have"} no answer yet, and ${open === 1 ? "counts" : "count"} as wrong.` : "Every question has an answer.", run.flags.length > 0 && ` You flagged ${run.flags.length}.`),
    make("div", { class: "buttons" }, make("button", { type: "button", class: "go", onclick: () => { finishTimed(); draw(); scrollTo(0, 0); } }, "Finish, and show my result"), make("button", { type: "button", onclick: () => { sure = false; draw(); } }, "Go on with the exam"),
      make("button", { type: "button", onclick: () => { timed.running = null; sure = false; keepTimed(); draw(); scrollTo(0, 0); } }, "Stop without a result")))];
  return [top, ...(one.task ? [make("h2", {}, one.task.title), ...taskParts(one.task, answer, {}, change, false)] : [timedChoices(one, run, change)]),
    make("div", { class: "buttons" }, make("button", { type: "button", class: "go", "data-key": "practice next", onclick: () => { if (last) { sure = true; draw(); scrollTo(0, 0); } else turn(run.at + 1); } }, last ? "Finish the exam" : "Next"),
      make("button", { type: "button", "data-key": "practice back", disabled: run.at === 0, onclick: () => turn(run.at - 1) }, "Back"))];
}
const exhibit = (one) => one.lines && make("pre", { class: "exhibit", tabindex: "0" }, one.lines.join("\n"));
function timedChoices(one, run, change) {
  const answer = run.answers[one.id], many = one.right.length > 1;
  const choose = (n, on) => change(() => { run.answers[one.id] = many ? (on ? [...answer, n] : answer.filter((m) => m !== n)) : [n]; });
  return make("fieldset", { class: "choices" }, make("legend", { class: "what" }, one.ask), exhibit(one), ...run.mix[one.id].map((n) =>
    make("label", {}, make("input", { type: many ? "checkbox" : "radio", name: "choice", checked: answer.includes(n), disabled: many && !answer.includes(n) && answer.length === one.right.length, "data-key": `choice ${one.id} ${n}`, onchange: (event) => choose(n, event.target.checked) }), make("span", {}, Timed.options(one)[n]))));
}
const nice = (points) => String(Math.round(points * 10) / 10);
function timedStart() {
  const last = timed.last, page = [];
  if (last) {
    const wrong = Timed.all(questions).filter((one) => last.got[one.id] < 1), sections = {};
    for (const one of wrong) for (const section of one.sections.split(", ").slice(0, 1)) sections[section] = (sections[section] || 0) + 1;
    const again = Object.entries(sections).sort(([a, x], [b, y]) => y - x || a.localeCompare(b, "en", { numeric: true }));
    page.push(make("h2", {}, `Your result: ${last.percent}%`),
      make("p", {}, `${last.late ? "The time is up. " : ""}You had ${nice(last.right)} of ${last.of} right, in ${minutes(last.seconds)}. `, last.percent >= questions.aim ? `That is the level to aim for. Hold on to it until your exam.` : `Aim for ${questions.aim}% before you book your exam.`),
      make("ul", { class: "domains" }, ...Object.entries(questions.domains).map(([key, name]) => { const [right, of] = last.domains[key], part = Math.floor(right / of * 100);
        return make("li", {}, make("span", {}, name), make("b", {}, `${part}%`), make("progress", { value: right, max: of, "aria-label": `${name}: ${nice(right)} of ${of} right` })); })),
      again.length > 0 && make("p", {}, make("strong", {}, "Read these sections again: "), again.map(([section, n]) => (n > 1 ? `${section} (${n} questions)` : section)).join(", ") + "."),
      make("div", { class: "buttons" }, make("button", { type: "button", class: "go", onclick: () => { shown = wrong.length ? "mistakes" : "all"; go("practice", "review"); } }, wrong.length ? "Look at my mistakes" : "Look at the answers")),
      make("p", { class: "where" }, "The real exam gives 100 to 900 points, and you pass with 750. CompTIA doesn't say how many right answers that is, so no practice exam can promise a pass."),
      make("h3", {}, "Do it again"));
  } else page.push(make("h2", {}, "Practice exam"));
  page.push(make("p", {}, `${course.practice.count} questions in ${questions.minutes} minutes, like ${questions.exam}. The first ${questions.tasks.length} are hands-on tasks, and you may keep those for the end. All questions were written for this page. None comes from the real exam.`),
    make("ul", {}, ...["You can skip a question, flag it and come back.", "The clock can't be paused. It also goes on when you close this page.", "A question without an answer counts as wrong, so always choose something.", "You see the right answers after the exam."].map((one) => make("li", {}, one))),
    make("p", {}, last ? "You know these questions now, so a second result is always better than it should be. Read the sections first, and wait a week or two." : "Put your notes away, and take the time in one go. The first result tells you most, because later you know the questions."),
    make("div", { class: "buttons" }, make("button", { type: "button", class: last ? "" : "go", "data-key": "practice start", onclick: () => { timed.running = Timed.start(questions, now()); sure = false; keepTimed(); if (place[1]) go("practice"); else draw(); scrollTo(0, 0); } }, `Start the ${questions.minutes} minutes`)));
  if (timed.done.length > 1) page.push(make("h3", {}, "Your results"), make("ul", { class: "again" }, ...timed.done.map((one) => make("li", {}, make("div", {}, make("strong", {}, `${one.percent}%`), make("small", {}, `${day(one.when)}, in ${minutes(one.seconds)}`))))));
  return page;
}
function timedReview() {
  const last = timed.last, all = Object.fromEntries(Timed.all(questions).map((one) => [one.id, one])), list = last.order.map((id, n) => ({ one: all[id], n })), wrong = list.filter(({ one }) => last.got[one.id] < 1), flagged = list.filter(({ one }) => last.flags.includes(one.id));
  const sets = { mistakes: wrong, flagged, all: list }, names = { mistakes: "Mistakes", flagged: "Flagged", all: "All" };
  return [make("p", { class: "where" }, make("a", { href: "#practice" }, "Practice exam")), make("h2", {}, "The answers"),
    make("div", { class: "buttons" }, ...Object.entries(sets).map(([key, set]) => make("button", { type: "button", "data-key": "show " + key, "aria-pressed": String(shown === key), disabled: !set.length, onclick: () => { shown = key; draw(); } }, `${names[key]} (${set.length})`))),
    make("ul", { class: "answers" }, ...sets[shown].map(({ one, n }) => make("li", {}, make("p", { class: "where" }, `Question ${n + 1}. ${one.task ? `${nice(last.got[one.id] * Exam.marks(one.task, last.answers[one.id]).length)} of ${Exam.marks(one.task, last.answers[one.id]).length} parts right` : last.got[one.id] ? "Right" : last.answers[one.id].length ? "Wrong" : "No answer"}`),
      ...(one.task ? [make("h3", {}, one.task.title), ...taskParts(one.task, last.answers[one.id], Object.fromEntries(Exam.marks(one.task, last.answers[one.id]).map((mark) => [mark.key, mark])), () => {}, true, true)] : timedAnswer(one, last)),
      make("p", { class: "where" }, `Exam topic ${one.topic}. Course ${one.sections.includes(",") ? "sections" : "section"} ${one.sections}.`))))];
}
function timedAnswer(one, last) {
  return [make("p", { class: "what" }, one.ask), exhibit(one), make("ul", { class: "given" }, ...last.mix[one.id].map((n) => { const right = n < one.right.length, mine = last.answers[one.id].includes(n);
    return make("li", { class: right ? "right" : mine ? "wrong" : "" }, make("span", {}, Timed.options(one)[n]), (right || mine) && make("b", {}, right ? (mine ? "Right, your answer" : "Right answer") : "Your answer")); })), make("p", {}, one.why)].filter(Boolean);
}
