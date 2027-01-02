// The tasks in exam.json, in the style of an exam's hands-on questions: what is right, and why.
// This file draws nothing. To check an exam.json: node page/exam.js exam.json
"use strict";
const Exam = (() => {
  const PARTS = ["action", "from", "to", "service"];
  const asks = (task) => (task.rows || []).flatMap((row, r) => row.asks.map((ask, a) => ({ ...ask, key: `${r} ${a}`, row })));
  const options = (task, ask) => (Array.isArray(ask.options) ? ask.options : task.lists[ask.options]);
  const shuffled = (list) => list.map((one) => [Math.random(), one]).sort(([a], [b]) => a - b).map(([, one]) => one);

  function blank(task) {
    const answers = { chosen: {} };
    if (task.lines) answers.marked = [];
    if (task.rules) answers.rules = Array.from({ length: task.rules.count }, () => Object.fromEntries(PARTS.map((part) => [part, ""])));
    if (task.steps) {
      const right = task.steps.map((_, n) => n);
      do answers.order = shuffled(right); while (answers.order.filter((n, at) => n === at).length > 1); // never half done already
    }
    return answers;
  }
  function solution(task) {
    const answers = { chosen: Object.fromEntries(asks(task).map((ask) => [ask.key, ask.answer])) };
    if (task.lines) answers.marked = [...task.marked];
    if (task.rules) answers.rules = task.rules.solution.map((rule) => Object.fromEntries(PARTS.map((part, n) => [part, rule[n]])));
    if (task.steps) answers.order = task.steps.map((_, n) => n);
    return answers;
  }
  const empty = (rule) => PARTS.every((part) => !rule[part]), whole = (rule) => PARTS.every((part) => rule[part]);
  function filled(task, answers) {
    return asks(task).every((ask) => answers.chosen[ask.key]) && (!task.lines || answers.marked.length > 0) &&
      (!task.rules || (answers.rules.some(whole) && answers.rules.every((rule) => whole(rule) || empty(rule))));
  }
  // Like a firewall: from top to bottom, and the first rule that fits decides.
  function passes(task, rules, [from, to, service]) {
    const fits = (said, one) => { const who = task.rules.groups[said] || [said]; return who.includes("*") || who.includes(one); };
    const rule = rules.find((one) => whole(one) && fits(one.from, from) && fits(one.to, to) && fits(one.service, service));
    return rule ? rule.action === "Allow" : true; // the task says so: what no rule names goes through
  }
  function marks(task, answers) {
    const found = [];
    if (task.lines) found.push({ key: "lines", name: "The lines", ok: answers.marked.length === task.marked.length && task.marked.every((n) => answers.marked.includes(n)), why: task.linesWhy });
    if (task.rules) task.rules.wants.forEach((want, n) => found.push({ key: "want " + n, name: want.name, why: want.why,
      ok: want.allow.every((packet) => passes(task, answers.rules, packet)) && want.deny.every((packet) => !passes(task, answers.rules, packet)) }));
    if (task.steps) answers.order.forEach((n, at) => found.push({ key: "step " + n, name: task.steps[n].name, ok: n === at, why: task.steps[n].why }));
    for (const ask of asks(task)) found.push({ key: ask.key, name: ask.label, ok: answers.chosen[ask.key] === ask.answer, why: ask.why, answer: ask.answer });
    return found;
  }
  function problems(exam) {
    const found = [], say = (task, text) => found.push(`${task.title}: ${text}`);
    for (const task of exam.tasks) {
      for (const part of ["slug", "title", "about", "job", "sections", "topics"]) if (!task[part]?.length) say(task, `has no ${part}`);
      for (const ask of asks(task)) {
        const list = options(task, ask) || [];
        if (!list.includes(ask.answer)) say(task, `"${ask.answer}" isn't in its list`);
        if (new Set(list).size !== list.length) say(task, `a list has "${ask.label}" twice`);
      }
      if (task.rules) for (const rule of task.rules.solution) PARTS.forEach((part, n) => { if (!["Allow", "Deny", ...task.rules.hosts, ...task.rules.services].includes(rule[n])) say(task, `"${rule[n]}" isn't in the list for ${part}`); });
      const right = marks(task, solution(task));
      if (!filled(task, solution(task))) say(task, "its solution isn't complete");
      for (const mark of right) { if (!mark.ok) say(task, `its own solution is wrong at "${mark.name}"`); if (!mark.why) say(task, `"${mark.name}" has no why`); }
      if (marks(task, blank(task)).every((mark) => mark.ok)) say(task, "is right before anyone did something");
    }
    if (new Set(exam.tasks.map((task) => task.slug)).size !== exam.tasks.length) found.push("Two tasks have the same slug");
    return found;
  }
  return { PARTS, options, blank, solution, filled, marks, passes, problems };
})();
if (typeof module !== "undefined") {
  module.exports = Exam;
  if (require.main === module) {
    const exam = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8")), found = Exam.problems(exam);
    console.log(found.length ? found.join("\n") : `${exam.tasks.length} tasks, and each solution gets full marks.`);
    process.exitCode = found.length ? 1 : 0;
  }
}
